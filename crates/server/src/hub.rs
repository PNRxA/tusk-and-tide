//! Shared registry: who is connected, which rooms exist. Locks are short and never held across awaits.
use crate::{
    config::Config,
    room::{self, Meta, Out, RoomMsg, Seat},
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
use tokio::sync::{mpsc, watch};
use tt_core::protocol::{PlayerId, RoomInfo};

#[derive(Clone)]
pub struct RoomHandle {
    pub tx: mpsc::Sender<RoomMsg>,
    pub meta: Arc<Mutex<Meta>>,
}

struct Identity {
    token_hash: String,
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
}

pub struct Hub {
    pub cfg: Config,
    pub store: Store,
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
        let (alive, drained) = mpsc::channel(1);
        let hub = Arc::new(Hub {
            cfg,
            store,
            state: Default::default(),
            conn_ids: AtomicU64::new(1),
            shutdown: watch::channel(false).0,
            alive: Mutex::new(Some(alive)),
        });
        hub.restore();
        Ok((hub, drained))
    }

    /// Bring saved rooms back. Must run inside a tokio runtime.
    fn restore(self: &Arc<Self>) {
        let mut n = 0;
        for (header, run) in self.store.load_all() {
            let code = header.code.clone();
            if util::unix_now().saturating_sub(header.saved_at) > self.cfg.room_ttl.as_secs() || header.seats.is_empty() {
                self.store.delete(&code);
                continue;
            }
            let seats = header.seats.clone();
            match room::restore(header, run) {
                Ok(r) => {
                    let handle = self.spawn_room(r);
                    let mut st = lock(&self.state);
                    st.rooms.insert(code.clone(), handle);
                    for s in seats {
                        st.last_id = st.last_id.max(s.id);
                        st.by_token.insert(s.token_hash.clone(), s.id);
                        st.players.insert(s.id, Identity { token_hash: s.token_hash, out: None, room: Some(code.clone()) });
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

    pub fn admit(&self, ip: IpAddr) -> Result<(), &'static str> {
        let mut st = lock(&self.state);
        if st.connections >= self.cfg.max_connections {
            return Err("server full");
        }
        let n = st.per_ip.entry(ip).or_default();
        if *n >= self.cfg.max_connections_per_ip {
            return Err("too many connections from this address");
        }
        *n += 1;
        st.connections += 1;
        Ok(())
    }

    pub fn release(&self, ip: IpAddr) {
        let mut st = lock(&self.state);
        st.connections = st.connections.saturating_sub(1);
        if let Some(n) = st.per_ip.get_mut(&ip) {
            *n -= 1;
            if *n == 0 {
                st.per_ip.remove(&ip);
            }
        }
    }

    pub fn next_conn_id(&self) -> u64 {
        self.conn_ids.fetch_add(1, Ordering::Relaxed)
    }

    /// Resume the identity behind `token`, or make a new one.
    pub fn sign_in(&self, token: Option<String>, out: &Out) -> Welcome {
        let mut st = lock(&self.state);
        if let Some(token) = token {
            let token_hash = util::hash_token(&token);
            if let Some(&id) = st.by_token.get(&token_hash) {
                let room_code = st.players.get_mut(&id).and_then(|p| {
                    if let Some(old) = p.out.replace(out.clone()) {
                        old.kick("replaced", "You connected from somewhere else.");
                    }
                    p.room.clone()
                });
                let room = room_code.and_then(|c| st.rooms.get(&c).cloned());
                return Welcome { id, token, token_hash, room };
            }
        }
        let token = util::new_token();
        let token_hash = util::hash_token(&token);
        st.last_id += 1;
        let id = st.last_id;
        st.by_token.insert(token_hash.clone(), id);
        st.players.insert(id, Identity { token_hash: token_hash.clone(), out: Some(out.clone()), room: None });
        Welcome { id, token, token_hash, room: None }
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

    /// Record a new seat; returns the room left behind, if it is a different one.
    pub fn seat(&self, id: PlayerId, code: &str) -> Option<RoomHandle> {
        let mut st = lock(&self.state);
        let old = st.players.get_mut(&id)?.room.replace(code.to_string())?;
        if old == code { None } else { st.rooms.get(&old).cloned() }
    }

    pub fn unseat(&self, id: PlayerId, code: &str) {
        let mut st = lock(&self.state);
        if let Some(p) = st.players.get_mut(&id).filter(|p| p.room.as_deref() == Some(code)) {
            p.room = None;
        }
        forget_if_idle(&mut st, id);
    }

    /// Returns the new room and the one the player was in before (send it a `Leave`).
    pub fn create_room(self: &Arc<Self>, opts: room::RoomOptions, first: Seat) -> Result<(RoomHandle, Option<RoomHandle>), &'static str> {
        let id = first.id;
        let mut st = lock(&self.state);
        if st.rooms.len() >= self.cfg.max_rooms {
            return Err("The server is full of rooms right now. Try again soon.");
        }
        let code = loop {
            let c = util::random_letters(5);
            if !st.rooms.contains_key(&c) {
                break c;
            }
        };
        let handle = self.spawn_room(room::Room::new(code.clone(), opts, first));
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
                p.room = None;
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
