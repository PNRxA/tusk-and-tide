//! Shared registry: who is connected, which rooms exist. Locks are short and never held across awaits.
use crate::{
    boards::{self, Boards, Kind},
    config::Config,
    room::{self, Meta, Out, RoomMsg, Seat},
    rules::RoomOptions,
    store::Store,
    util,
};
use std::{
    collections::HashMap,
    net::IpAddr,
    sync::{
        Arc, Mutex, MutexGuard, PoisonError,
        atomic::{AtomicU64, Ordering},
    },
};
use tokio::sync::{Notify, mpsc, watch};
use tt_core::protocol::{Mode, PlayerId, RoomInfo};

#[derive(Clone)]
pub struct RoomHandle {
    pub tx: mpsc::Sender<RoomMsg>,
    pub meta: Arc<Mutex<Meta>>,
}

struct Identity {
    token_hash: String,
    /// Their public key for the party they have a seat in, see `claim`.
    key: Option<String>,
    /// The live connection, if any.
    out: Option<Out>,
    /// Room in which this player has a seat.
    room: Option<String>,
}

#[derive(Default)]
struct State {
    last_id: PlayerId,
    by_token: HashMap<String, PlayerId>,
    players: HashMap<PlayerId, Identity>,
    rooms: HashMap<String, RoomHandle>,
    per_ip: HashMap<IpAddr, usize>,
    connections: usize,
    /// Every open socket, including those that have not said what they want yet.
    sockets: usize,
    sockets_per_peer: HashMap<IpAddr, usize>,
}

/// Sockets allowed beyond the connection limits, for health checks and for telling people that the server is full.
const SPARE_SOCKETS: usize = 64;
const SPARE_SOCKETS_PER_PEER: usize = 8;

/// Undoes an admission when dropped.
pub struct Slot(Option<Box<dyn FnOnce() + Send>>);
impl Drop for Slot {
    fn drop(&mut self) {
        if let Some(f) = self.0.take() {
            f();
        }
    }
}

fn count_down(m: &mut HashMap<IpAddr, usize>, ip: IpAddr) {
    if let Some(n) = m.get_mut(&ip) {
        *n -= 1;
        if *n == 0 {
            m.remove(&ip);
        }
    }
}

pub struct Hub {
    pub cfg: Config,
    pub store: Store,
    /// `None` = not offered.
    pub daily: Option<Boards>,
    pub weekly: Option<Boards>,
    /// A leaderboard has something to write.
    board_news: Notify,
    state: Mutex<State>,
    conn_ids: AtomicU64,
    pub shutdown: watch::Sender<bool>,
    /// Every room and connection task holds a clone of this sender; when all are gone the server has drained.
    alive: Mutex<Option<mpsc::Sender<()>>>,
}

pub fn lock<T>(m: &Mutex<T>) -> MutexGuard<'_, T> {
    m.lock().unwrap_or_else(PoisonError::into_inner)
}

pub struct Welcome {
    pub id: PlayerId,
    pub token: String,
    pub token_hash: String,
    /// Seat to take again.
    pub room: Option<RoomHandle>,
}

impl Hub {
    /// Returns the hub and a receiver that closes once everything has shut down.
    pub fn new(cfg: Config) -> std::io::Result<(Arc<Hub>, mpsc::Receiver<()>)> {
        let store = Store::open(cfg.data_dir.as_deref())?;
        let board = |kind| cfg.daily_board.then(|| Boards::open(kind, cfg.data_dir.as_deref(), util::unix_now())).transpose();
        let (daily, weekly) = (board(Kind::Daily)?, board(Kind::Weekly)?);
        let (alive, drained) = mpsc::channel(1);
        let hub = Arc::new(Hub {
            cfg,
            store,
            daily,
            weekly,
            board_news: Notify::new(),
            state: Default::default(),
            conn_ids: AtomicU64::new(1),
            shutdown: watch::channel(false).0,
            alive: Mutex::new(Some(alive)),
        });
        if hub.daily.is_some() {
            tokio::spawn(hub.clone().keep_boards());
        }
        hub.restore();
        Ok((hub, drained))
    }

    /// Bring saved rooms back. Must run inside a tokio runtime.
    fn restore(self: &Arc<Self>) {
        let mut n = 0;
        for (header, run) in self.store.load_all() {
            let code = header.code.clone();
            if util::unix_now().saturating_sub(header.saved_at) > room::unfinished_ttl(&self.cfg, header.act, header.floor).as_secs() || header.seats.is_empty()
            {
                self.store.delete(&code);
                continue;
            }
            let seats = header.seats.clone();
            match room::restore(header, run, &self.cfg) {
                Ok(r) => {
                    let handle = self.spawn_room(r);
                    let mut st = lock(&self.state);
                    st.rooms.insert(code.clone(), handle);
                    for s in seats {
                        st.last_id = st.last_id.max(s.id);
                        st.by_token.insert(s.token_hash.clone(), s.id);
                        st.players.insert(s.id, Identity { token_hash: s.token_hash, key: s.key, out: None, room: Some(code.clone()) });
                    }
                    n += 1;
                }
                Err(error) => {
                    tracing::warn!(%code, %error, "saved run does not load; set aside");
                    self.store.quarantine(&code);
                }
            }
        }
        if n > 0 {
            tracing::info!(rooms = n, "restored saved rooms");
        }
    }

    pub fn alive_guard(&self) -> Option<mpsc::Sender<()>> {
        lock(&self.alive).clone()
    }

    pub fn begin_shutdown(&self) {
        lock(&self.alive).take();
        self.shutdown.send_replace(true);
    }

    fn spawn_room(self: &Arc<Self>, r: room::Room) -> RoomHandle {
        let (tx, rx) = mpsc::channel(256);
        let handle = RoomHandle { tx, meta: r.meta.clone() };
        let (hub, code, guard) = (self.clone(), r.code.clone(), self.alive_guard());
        tokio::spawn(async move {
            let _guard = guard;
            let task = tokio::spawn(room::run(r, hub.clone(), rx));
            // A bug in the actor itself ends that room only.
            if let Err(e) = task.await {
                tracing::error!(%code, %e, "room task died");
                hub.close_room(&code, false);
            }
        });
        handle
    }

    // ------------------------------------------------------------ connections

    /// A new socket, before anything is known about it. `None` = too many already.
    /// `limit`: connections allowed per address; `None` behind a proxy, where everybody has the same one.
    pub fn admit_socket(self: &Arc<Self>, peer: IpAddr, limit: Option<usize>) -> Option<Slot> {
        let peer = util::ip_key(peer);
        let mut st = lock(&self.state);
        if st.sockets >= self.cfg.max_connections + SPARE_SOCKETS {
            return None;
        }
        let n = st.sockets_per_peer.entry(peer).or_default();
        if limit.is_some_and(|l| *n >= l + SPARE_SOCKETS_PER_PEER) {
            return None;
        }
        *n += 1;
        st.sockets += 1;
        let hub = self.clone();
        Some(Slot(Some(Box::new(move || {
            let mut st = lock(&hub.state);
            st.sockets -= 1;
            count_down(&mut st.sockets_per_peer, peer);
        }))))
    }

    /// Somebody who wants to play.
    pub fn admit(self: &Arc<Self>, ip: IpAddr, limit: usize) -> Result<Slot, &'static str> {
        let ip = util::ip_key(ip);
        let mut st = lock(&self.state);
        if st.connections >= self.cfg.max_connections {
            return Err("server full");
        }
        if st.per_ip.get(&ip).is_some_and(|n| *n >= limit) {
            return Err("too many connections from this address");
        }
        *st.per_ip.entry(ip).or_default() += 1;
        st.connections += 1;
        let hub = self.clone();
        Ok(Slot(Some(Box::new(move || {
            let mut st = lock(&hub.state);
            st.connections -= 1;
            count_down(&mut st.per_ip, ip);
        }))))
    }

    pub fn next_conn_id(&self) -> u64 {
        self.conn_ids.fetch_add(1, Ordering::Relaxed)
    }

    /// Resume the identity behind `token`, or make a new one. Idle identities are forgotten, but whoever comes back with a
    /// token stays the same person: a run and a daily board can tell.
    /// `key_only`: a token opens no seat that has a key. It may have been read on the way, or by whoever had the host's address in
    /// another network.
    pub fn sign_in(&self, mut token: Option<String>, key_only: bool, out: &Out) -> Welcome {
        let mut st = lock(&self.state);
        let known = |t: &String| st.by_token.get(&util::hash_token(t)).and_then(|id| st.players.get(id));
        if key_only && token.as_ref().and_then(known).is_some_and(|p| p.key.is_some()) {
            token = None;
        }
        if let Some(token) = &token {
            let token_hash = util::hash_token(token);
            if let Some(&id) = st.by_token.get(&token_hash) {
                let room_code = st.players.get_mut(&id).and_then(|p| {
                    if let Some(old) = p.out.replace(out.clone()) {
                        old.kick("replaced", "You connected from somewhere else.");
                    }
                    p.room.clone()
                });
                let room = room_code.and_then(|c| st.rooms.get(&c).cloned());
                return Welcome { id, token: token.clone(), token_hash, room };
            }
        }
        let token = token.filter(|t| util::is_token(t)).unwrap_or_else(util::new_token);
        let token_hash = util::hash_token(&token);
        st.last_id += 1;
        let id = st.last_id;
        st.by_token.insert(token_hash.clone(), id);
        st.players.insert(id, Identity { token_hash: token_hash.clone(), key: None, out: Some(out.clone()), room: None });
        Welcome { id, token, token_hash, room: None }
    }

    /// The private key of the party in this room.
    pub fn party_key(&self, code: &str) -> Option<String> {
        lock(&self.state).rooms.get(code).map(|r| lock(&r.meta).party.private.clone())
    }
    /// The room of the party with this name.
    pub fn room_of_party(&self, name: &str) -> Option<String> {
        lock(&self.state).rooms.iter().find(|(_, r)| lock(&r.meta).party.name == name).map(|(code, _)| code.clone())
    }

    /// From now on this player's seat opens to `key`, see `claim`. A key that another seat in the party has is refused: whoever
    /// has it should come in with it, and nobody can take it away from them by naming it.
    pub fn set_key(&self, id: PlayerId, key: &str) -> Option<RoomHandle> {
        let mut st = lock(&self.state);
        let code = st.players.get(&id)?.room.clone()?;
        if st.players.iter().any(|(i, p)| *i != id && p.room.as_ref() == Some(&code) && p.key.as_deref() == Some(key)) {
            return None;
        }
        st.players.get_mut(&id)?.key = Some(key.into());
        st.rooms.get(&code).cloned()
    }

    /// Give a seat in room `code` to this connection: the one that opens to `key`, whose owner has proven to be here. The rest is as with a
    /// token.
    pub fn claim(&self, code: &str, key: &str, out: &Out) -> Option<Welcome> {
        let mut st = lock(&self.state);
        let room = st.rooms.get(code).cloned()?;
        let mut seated = st.players.iter().filter(|(_, p)| p.room.as_deref() == Some(code));
        let id = *seated.find(|(_, p)| p.key.as_deref() == Some(key))?.0;
        let p = st.players.get_mut(&id)?;
        if let Some(old) = p.out.replace(out.clone()) {
            old.kick("replaced", "You connected from somewhere else.");
        }
        Some(Welcome { id, token: String::new(), token_hash: p.token_hash.clone(), room: Some(room) })
    }

    pub fn sign_out(&self, id: PlayerId, conn: u64) -> Option<RoomHandle> {
        let mut st = lock(&self.state);
        let p = st.players.get_mut(&id)?;
        if p.out.as_ref().is_some_and(|o| o.conn != conn) {
            return None; // already replaced by a newer connection
        }
        p.out = None;
        let room = p.room.clone();
        forget_if_idle(&mut st, id);
        room.and_then(|c| st.rooms.get(&c).cloned())
    }

    // ------------------------------------------------------------------ rooms

    pub fn room(&self, code: &str) -> Option<RoomHandle> {
        lock(&self.state).rooms.get(code).cloned()
    }

    /// The room this player is seated in.
    pub fn room_of(&self, id: PlayerId) -> Option<RoomHandle> {
        let st = lock(&self.state);
        st.rooms.get(st.players.get(&id)?.room.as_ref()?).cloned()
    }

    pub fn is_seated(&self, id: PlayerId, code: &str) -> bool {
        lock(&self.state).players.get(&id).is_some_and(|p| p.room.as_deref() == Some(code))
    }

    /// Record a new seat; returns the room left behind, if it is a different one.
    pub fn seat(&self, id: PlayerId, code: &str) -> Option<RoomHandle> {
        let mut st = lock(&self.state);
        let p = st.players.get_mut(&id)?;
        if p.room.as_deref() != Some(code) {
            p.key = None; // it was for the party before
        }
        let old = p.room.replace(code.to_string())?;
        if old == code { None } else { st.rooms.get(&old).cloned() }
    }

    pub fn unseat(&self, id: PlayerId, code: &str) {
        let mut st = lock(&self.state);
        if let Some(p) = st.players.get_mut(&id).filter(|p| p.room.as_deref() == Some(code)) {
            (p.room, p.key) = (None, None);
        }
        forget_if_idle(&mut st, id);
    }

    /// Close the least valuable of the rooms nobody is in, if there are `max` or more rooms like it:
    /// least progress first, then the longest empty. False if there are too many and none can go.
    fn make_space(st: &State, max: usize, idle_only: bool, among: impl Fn(&Meta) -> bool) -> bool {
        let mut n = 0;
        let mut victims = vec![];
        for r in st.rooms.values() {
            let m = lock(&r.meta);
            if m.closing || !among(&m) || idle_only && m.connected > 0 {
                continue;
            }
            n += 1;
            if m.connected == 0 {
                victims.push(((m.info.act, m.info.floor, m.empty_since), r));
            }
        }
        if n < max {
            return true;
        }
        let Some((_, r)) = victims.into_iter().min_by_key(|(k, _)| *k) else { return false };
        // The room itself has the last word: somebody may be on their way in.
        lock(&r.meta).closing = true;
        let ok = r.tx.try_send(RoomMsg::Evict).is_ok();
        if !ok {
            lock(&r.meta).closing = false;
        }
        ok
    }

    /// Returns the new room and the one the player was in before (send it a `Leave`).
    /// `idle`: rooms with nobody in them that `ip` may have.
    pub fn create_room(self: &Arc<Self>, opts: RoomOptions, first: Seat, ip: IpAddr, idle: usize) -> Result<(RoomHandle, Option<RoomHandle>), &'static str> {
        let id = first.id;
        let mut st = lock(&self.state);
        let owner = Some(util::ip_key(ip));
        // Whoever opens rooms and walks away from them only ever loses their own.
        Self::make_space(&st, idle, true, |m| m.opened_by == owner);
        if !Self::make_space(&st, self.cfg.max_rooms, false, |_| true) {
            return Err("The server is full of rooms right now. Try again soon.");
        }
        let code = loop {
            let c = util::random_letters(5);
            if !st.rooms.contains_key(&c) {
                break c;
            }
        };
        let r = room::Room::new(code.clone(), opts, first);
        lock(&r.meta).opened_by = owner;
        let handle = self.spawn_room(r);
        st.rooms.insert(code.clone(), handle.clone());
        drop(st);
        let old = self.seat(id, &code);
        tracing::info!(%code, player = id, "room created");
        Ok((handle, old))
    }

    /// Forget a room. `delete` also removes its save.
    pub fn close_room(&self, code: &str, delete: bool) {
        let mut st = lock(&self.state);
        st.rooms.remove(code);
        let seated: Vec<PlayerId> = st.players.iter().filter(|(_, p)| p.room.as_deref() == Some(code)).map(|(i, _)| *i).collect();
        for id in seated {
            if let Some(p) = st.players.get_mut(&id) {
                (p.room, p.key) = (None, None);
                if let Some(o) = &p.out {
                    o.send_msg(&tt_core::protocol::ServerMsg::Left);
                }
            }
            forget_if_idle(&mut st, id);
        }
        drop(st);
        if delete {
            self.store.delete(code);
        }
        tracing::info!(%code, delete, "room closed");
    }

    pub fn boards(&self, mode: Mode) -> Option<&Boards> {
        match mode {
            Mode::Daily => self.daily.as_ref(),
            Mode::Weekly => self.weekly.as_ref(),
            _ => None,
        }
    }

    /// A Daily or Weekly Climb is over: enter it on its board.
    pub fn record(&self, mode: Mode, period: &str, r: boards::Result) {
        let score = r.score;
        if self.boards(mode).is_some_and(|b| b.record(period, r, util::unix_now())) {
            tracing::info!(period, score, "result recorded");
            self.board_news.notify_one();
        }
    }

    /// Blocks on the disk. False if something could not be written.
    pub fn write_boards(&self) -> bool {
        // Both, even when the first one fails.
        let done = [&self.daily, &self.weekly].map(|b| b.as_ref().is_none_or(Boards::write));
        done == [true, true]
    }

    /// Writes the leaderboards whenever there is news, again and again if the disk refuses. `Server::run` does it once more at the end.
    async fn keep_boards(self: Arc<Self>) {
        let mut shutdown = self.shutdown.subscribe();
        let work = async {
            loop {
                self.board_news.notified().await;
                loop {
                    let hub = self.clone();
                    if tokio::task::spawn_blocking(move || hub.write_boards()).await.unwrap_or(false) {
                        break;
                    }
                    tokio::time::sleep(self.cfg.daily_retry).await;
                }
            }
        };
        tokio::select! {
            () = work => {}
            _ = shutdown.wait_for(|s| *s) => {}
        }
    }

    /// Public rooms somebody is actually in, waiting lobbies first.
    pub fn public_rooms(&self) -> Vec<RoomInfo> {
        let handles: Vec<RoomHandle> = lock(&self.state).rooms.values().cloned().collect();
        let mut v: Vec<RoomInfo> = handles.iter().filter_map(|h| lock(&h.meta).listing()).collect();
        v.sort_by(|a, b| (a.started, b.players, &a.code).cmp(&(b.started, a.players, &b.code)));
        v.truncate(100);
        v
    }

    pub fn counts(&self) -> (usize, usize) {
        let st = lock(&self.state);
        (st.connections, st.rooms.len())
    }
}

/// Identities without a seat or a connection carry nothing worth keeping.
fn forget_if_idle(st: &mut State, id: PlayerId) {
    if st.players.get(&id).is_some_and(|p| p.out.is_none() && p.room.is_none())
        && let Some(p) = st.players.remove(&id)
    {
        st.by_token.remove(&p.token_hash);
    }
}
