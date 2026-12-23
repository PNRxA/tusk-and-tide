//! One actor task per room: lobby, then run. It owns the engine; nothing else touches it.
use crate::{
    boards, claim,
    config::Config,
    engine::{Events, Fault, Game, auto_command},
    hub::{Hub, lock},
    rules::{self, RoomOptions},
    store::{Departed, RoomHeader, SAVE_FORMAT, SavedSeat},
    util,
};
use serde::Serialize;
use std::{
    net::IpAddr,
    sync::{Arc, Mutex},
    time::{Duration, Instant},
};
use tokio::sync::{Notify, mpsc, oneshot};
use tokio_tungstenite::tungstenite::Utf8Bytes;
use tt_core::{protocol::*, schema::Id};

/// A client's outgoing queue. Never blocks: a client that cannot keep up is dropped and may reconnect.
#[derive(Clone)]
pub struct Out {
    pub conn: u64,
    pub tx: mpsc::Sender<Utf8Bytes>,
    pub kill: Arc<Notify>,
}
impl Out {
    pub fn send(&self, frame: Utf8Bytes) {
        if let Err(mpsc::error::TrySendError::Full(_)) = self.tx.try_send(frame) {
            tracing::info!(conn = self.conn, "client too slow; dropping it");
            self.kill.notify_one();
        }
    }
    pub fn send_msg(&self, m: &ServerMsg) {
        self.send(encode(m));
    }
    pub fn error(&self, code: &str, message: impl Into<String>) {
        self.send_msg(&ServerMsg::Error { code: code.into(), message: message.into() });
    }
    /// Say why, then close.
    pub fn kick(&self, code: &str, message: &str) {
        self.error(code, message);
        self.kill.notify_one();
    }
}

pub fn encode(m: &impl Serialize) -> Utf8Bytes {
    serde_json::to_string(m).expect("protocol messages always serialise").into()
}

type Refusal = (&'static str, String);

pub enum RoomMsg {
    /// Take a seat, or take one's old seat again.
    Join {
        seat: Seat,
        reply: oneshot::Sender<Result<(), Refusal>>,
    },
    Resume {
        id: PlayerId,
        out: Out,
        /// See `Seat::local`.
        local: bool,
        /// Dropped once the player has been shown the room.
        done: oneshot::Sender<()>,
    },
    /// Give up a seat; `done` is dropped once the room will send this player nothing more.
    Leave {
        id: PlayerId,
        done: oneshot::Sender<()>,
    },
    /// Take the seat of `id` away, which is for the owner of a game at home to say.
    Remove {
        by: PlayerId,
        id: PlayerId,
    },
    /// The player's public key for this party, see `claim`.
    Key {
        id: PlayerId,
        key: String,
    },
    /// Friends can join with this online code now.
    Online {
        code: String,
    },
    /// The server needs the space. Ignored if somebody is here.
    Evict,
    /// Send the current state once more, to a client whose request was dropped.
    Show {
        id: PlayerId,
    },
    /// A connection ended.
    Gone {
        id: PlayerId,
        conn: u64,
    },
    Client {
        id: PlayerId,
        msg: ClientMsg,
    },
}

pub struct Seat {
    pub id: PlayerId,
    pub name: String,
    /// Class, Bond, loadout and story, as the client says, within bounds.
    pub climber: Climber,
    pub token_hash: String,
    pub key: Option<String>,
    /// In a game at home: connected from the computer it runs on.
    pub local: bool,
    pub out: Option<Out>,
    pub ready: bool,
    pub last_action: Instant,
    pub gone_since: Instant,
    /// Was here before a restart; not called absent before this.
    expected: Option<Instant>,
}
impl Seat {
    pub fn new(id: PlayerId, name: String, climber: Climber, token_hash: String, out: Option<Out>) -> Seat {
        Seat {
            id,
            name,
            climber: rules::clean_climber(climber),
            token_hash,
            key: None,
            local: false,
            out,
            ready: false,
            last_action: Instant::now(),
            gone_since: Instant::now(),
            expected: None,
        }
    }
}

/// The key pair of a party, see `claim`.
pub struct Party {
    pub private: String,
    /// The public half.
    pub name: String,
}
impl Party {
    /// The party with this private key, or a new one.
    fn of(private: &str) -> Party {
        match claim::public(private) {
            Some(name) => Party { private: private.into(), name },
            None => Party::of(&claim::new_key()),
        }
    }
}

/// What the hub may read without asking the room.
pub struct Meta {
    pub info: RoomInfo,
    pub public: bool,
    pub connected: u32,
    pub over: bool,
    pub party: Party,
    /// Address of whoever opened the room; unknown after a restart.
    pub opened_by: Option<IpAddr>,
    pub empty_since: Instant,
    /// The hub has asked this room to go.
    pub closing: bool,
}
impl Meta {
    /// The entry for the public list; `None` = not listed.
    pub fn listing(&self) -> Option<RoomInfo> {
        (self.public && self.connected > 0 && !self.over && self.info.players < self.info.max_players).then(|| self.info.clone())
    }
}

pub struct Room {
    pub code: String,
    pub meta: Arc<Mutex<Meta>>,
    opts: RoomOptions,
    /// Seed of the day or week whose rules the lobby shows; what is played is what was shown.
    period: Option<String>,
    /// When the host last changed what is about to be played.
    rules_changed: Option<Instant>,
    host: PlayerId,
    /// A game at home: the player on whose computer it runs, for as long as they have a seat. They are the host whatever becomes of their
    /// connection, and the run is theirs to end.
    owner: Option<PlayerId>,
    /// The online code that leads here, "" for none.
    online: String,
    seats: Vec<Seat>,
    game: Option<Game>,
    /// Set once the room runs. Results are entered there.
    hub: Option<Arc<Hub>>,
    /// Last good serialised run: what gets saved, and what a crash rolls back to.
    snapshot: Option<String>,
    seq: u64,
    act: i32,
    floor: i32,
    loop_: i32,
    over: bool,
    boosted: bool,
    /// A finished run has been offered to the leaderboard.
    recorded: bool,
    /// Climbers of this daily or weekly run who have left it.
    departed: Vec<Departed>,
    /// Connected players the party is waiting for.
    holdups: Vec<PlayerId>,
    holdup_since: Instant,
    warned: Vec<PlayerId>,
    last_round: Instant,
    empty_since: Instant,
    /// The last player here left on purpose.
    deserted: bool,
    dirty: bool,
}

/// Somebody who says "ready" this soon after the host has changed the rules cannot have read them.
const RULES_READ: Duration = Duration::from_millis(500);

/// How long an unfinished run is kept with nobody here. One that has barely begun is no great loss.
pub fn unfinished_ttl(cfg: &Config, act: i32, floor: i32) -> Duration {
    if act <= 1 && floor <= 1 { cfg.fresh_ttl.min(cfg.room_ttl) } else { cfg.room_ttl }
}

pub fn restore(h: RoomHeader, run: Option<String>, cfg: &Config) -> Result<Room, String> {
    // Clients come back by themselves for some minutes. After longer than that nobody is on the way.
    let recent = util::unix_now().saturating_sub(h.saved_at) < 600;
    let expected = |s: &SavedSeat| (recent && s.connected).then(|| Instant::now() + cfg.restart_grace);
    let game = run.as_deref().map(Game::load).transpose()?;
    let seats: Vec<Seat> = h
        .seats
        .into_iter()
        .map(|s| Seat {
            expected: expected(&s),
            key: s.key,
            ..Seat::new(s.id, s.name, Climber { class: s.class, bond: s.bond, loadout: s.loadout, story: s.story }, s.token_hash, None)
        })
        .collect();
    let mode = if h.daily { Mode::Daily } else { h.mode };
    let opts = RoomOptions { extinction: h.extinction, seed: h.seed, public: h.public, mode, modifiers: h.modifiers, endless: h.endless };
    let mut r = Room::with_seats(h.code, opts.cleaned(), h.host, seats);
    (r.act, r.floor, r.loop_) = (h.act, h.floor, h.loop_);
    r.over = game.as_ref().is_some_and(Game::is_over);
    // The day or week that is being climbed may be over by now.
    if let Some(g) = game.as_ref().filter(|_| r.opts.mode.shared()) {
        r.period = Some(g.seed().into());
    }
    r.game = game;
    r.boosted = h.boosted;
    r.departed = h.departed;
    r.snapshot = run;
    r.dirty = !claim::is_key(&h.party_key);
    if !r.dirty {
        lock(&r.meta).party = Party::of(&h.party_key);
    }
    r.owner = h.owner.filter(|id| cfg.at_home && r.seat(*id).is_some());
    r.move_host();
    r.publish_meta();
    Ok(r)
}

impl Room {
    pub fn new(code: String, opts: RoomOptions, first: Seat) -> Room {
        let (id, local) = (first.id, first.local);
        let mut r = Room::with_seats(code, opts.cleaned(), id, vec![first]);
        r.owner = local.then_some(id);
        r
    }

    fn with_seats(code: String, opts: RoomOptions, host: PlayerId, seats: Vec<Seat>) -> Room {
        let info = RoomInfo {
            code: code.clone(),
            host: String::new(),
            players: 0,
            max_players: MAX_PLAYERS as u32,
            act: 0,
            floor: 0,
            extinction: 0,
            started: false,
            mode: opts.mode,
        };
        let now = Instant::now();
        let r = Room {
            code,
            meta: Arc::new(Mutex::new(Meta {
                info,
                public: false,
                connected: 0,
                over: false,
                party: Party::of(""),
                opened_by: None,
                empty_since: now,
                closing: false,
            })),
            period: opts.period(util::unix_now()),
            rules_changed: None,
            opts,
            host,
            owner: None,
            online: String::new(),
            seats,
            game: None,
            snapshot: None,
            seq: 0,
            act: 0,
            floor: 0,
            loop_: 0,
            over: false,
            boosted: false,
            recorded: false,
            hub: None,
            departed: vec![],
            holdups: vec![],
            holdup_since: now,
            warned: vec![],
            last_round: now,
            empty_since: now,
            deserted: false,
            dirty: true,
        };
        r.publish_meta();
        r
    }

    fn publish_meta(&self) {
        let mut m = lock(&self.meta);
        m.public = self.opts.public;
        m.over = self.over;
        m.empty_since = self.empty_since;
        m.connected = self.seats.iter().filter(|s| s.out.is_some()).count() as u32;
        m.info.host = self.seat(self.host).map(|s| s.name.clone()).unwrap_or_default();
        m.info.players = self.seats.len() as u32;
        m.info.act = self.act;
        m.info.floor = self.floor;
        m.info.extinction = self.rules().0;
        m.info.mode = self.opts.mode;
        m.info.started = self.game.is_some();
    }

    fn seat(&self, id: PlayerId) -> Option<&Seat> {
        self.seats.iter().find(|s| s.id == id)
    }
    fn seat_mut(&mut self, id: PlayerId) -> Option<&mut Seat> {
        self.seats.iter_mut().find(|s| s.id == id)
    }
    fn anyone_here(&self) -> bool {
        self.seats.iter().any(|s| s.out.is_some())
    }
    fn tell(&self, id: PlayerId, m: &ServerMsg) {
        if let Some(o) = self.seat(id).and_then(|s| s.out.as_ref()) {
            o.send_msg(m);
        }
    }
    fn refuse(&self, id: PlayerId, code: &str, message: impl Into<String>) {
        self.tell(id, &ServerMsg::Error { code: code.into(), message: message.into() });
    }
    fn broadcast(&self, m: &ServerMsg) {
        self.broadcast_except(None, m);
    }
    fn broadcast_except(&self, skip: Option<PlayerId>, m: &ServerMsg) {
        let frame = encode(m);
        for s in self.seats.iter().filter(|s| Some(s.id) != skip) {
            if let Some(o) = &s.out {
                o.send(frame.clone());
            }
        }
    }
    fn presence(&self, id: PlayerId, name: &str, what: &str) {
        self.broadcast_except(Some(id), &ServerMsg::Presence { player: id, name: name.into(), what: what.into() });
    }

    // ------------------------------------------------------------------ lobby

    /// Extinction and modifiers of the run to come.
    fn rules(&self) -> (i32, Vec<Id>) {
        let c = self.opts.run(&self.code, self.period.as_deref().unwrap_or(""));
        (c.extinction, c.modifiers)
    }

    fn lobby_view(&self) -> LobbyView {
        let (extinction, modifiers) = self.rules();
        let shared = self.opts.mode.shared();
        LobbyView {
            code: self.code.clone(),
            host: self.host,
            players: self.seats.iter().map(|s| rules::lobby_player(s.id, &s.name, &s.climber, shared, s.ready, s.out.is_some())).collect(),
            extinction,
            public: self.opts.public,
            daily: self.opts.mode == Mode::Daily,
            seed: self.opts.seed.clone(),
            mode: self.opts.mode,
            score_pct: rules::score_pct(&modifiers),
            modifiers: rules::views(&modifiers),
            endless: self.opts.endless,
        }
    }

    /// The host has changed what will be played, so everybody has to agree again.
    fn rules_changed(&mut self) {
        self.rules_changed = Some(Instant::now());
        for s in &mut self.seats {
            s.ready = false;
        }
        self.lobby_changed();
    }

    fn lobby_changed(&mut self) {
        self.dirty = true;
        self.broadcast(&ServerMsg::Lobby { lobby: self.lobby_view() });
    }

    fn start_if_ready(&mut self, cfg: &Config) {
        let mut here = self.seats.iter().filter(|s| s.out.is_some()).peekable();
        if self.game.is_some() || here.peek().is_none() || !here.all(|s| s.ready) {
            return;
        }
        let seed = self.period.clone().unwrap_or_else(|| util::random_letters(8));
        let run = self.opts.run(&self.code, &seed);
        let seed = run.seed.clone();
        let players: Vec<_> = self.seats.iter().map(|s| (s.id, s.name.clone(), s.climber.clone())).collect();
        match Game::start(run, &players) {
            Ok((g, ev)) => {
                tracing::info!(code = %self.code, %seed, players = players.len(), mode = ?self.opts.mode, "run started");
                self.game = Some(g);
                self.over = false;
                self.recorded = false;
                self.departed.clear();
                self.boosted = cfg.dev_boost.is_some() && !self.opts.public;
                for (id, ..) in &players {
                    self.boost(*id, cfg);
                }
                for s in &mut self.seats {
                    s.last_action = Instant::now();
                }
                let ev = self.sync_connected(ev);
                self.changed(ev);
            }
            Err(_) => {
                for s in &mut self.seats {
                    s.ready = false;
                }
                self.broadcast(&ServerMsg::Error { code: "internal".into(), message: "The run could not be started. Try another seed.".into() });
                self.lobby_changed();
            }
        }
    }

    // -------------------------------------------------------------------- run

    fn boost(&mut self, id: PlayerId, cfg: &Config) {
        if let (true, Some(b), Some(g)) = (self.boosted, cfg.dev_boost, &mut self.game) {
            tracing::warn!(code = %self.code, player = id, ?b, "dev boost applied");
            g.boost(id, b);
        }
    }

    /// Run an engine operation; a crash restores the last snapshot.
    fn engine(&mut self, f: impl FnOnce(&mut Game) -> Result<Events, Fault>) -> Result<Events, Fault> {
        let Some(g) = &mut self.game else { return Ok(vec![]) };
        let r = f(g);
        if matches!(r, Err(Fault::Crashed)) {
            match self.snapshot.as_deref().map(Game::load) {
                Some(Ok(old)) => {
                    tracing::warn!(code = %self.code, "rolled the run back to its last good state");
                    self.game = Some(old);
                }
                other => tracing::error!(code = %self.code, loaded = other.is_some(), "no snapshot to roll back to"),
            }
        }
        r
    }

    /// Make the engine's idea of who is connected match reality. While nobody is here the run is
    /// simply paused: the engine is only told about absences once somebody is back to notice.
    fn sync_connected(&mut self, mut ev: Events) -> Events {
        if !self.anyone_here() {
            return ev;
        }
        let mut states: Vec<(PlayerId, bool)> = self.seats.iter().map(|s| (s.id, s.out.is_some() || s.expected.is_some())).collect();
        states.sort_by_key(|s| !s.1); // arrivals first, so the engine never sees an empty party
        for (id, on) in states {
            ev.extend(self.engine(|g| g.set_connected(id, on)).unwrap_or_default());
        }
        ev
    }

    /// The run changed: snapshot it and send everyone their view.
    fn changed(&mut self, events: Events) {
        let Some(g) = &self.game else { return };
        self.over = g.is_over();
        if let Ok(s) = g.save() {
            self.snapshot = Some(s);
            self.dirty = true;
        }
        // Before anybody hears of the end, and asks for the board.
        self.record();
        let Some(g) = &self.game else { return };
        self.seq += 1;
        let mut seen: Option<Box<GameView>> = None;
        for s in &self.seats {
            let Some(out) = &s.out else { continue };
            match g.view(s.id) {
                Ok(view) => {
                    let m = ServerMsg::Update { seq: self.seq, events: events.clone(), view: Box::new(view) };
                    out.send(encode(&m));
                    if let ServerMsg::Update { view, .. } = m {
                        seen = Some(view);
                    }
                }
                Err(_) => out.error("internal", "Something went wrong drawing this room."),
            }
        }
        if let Some(v) = seen {
            (self.act, self.floor, self.loop_) = (v.act, v.floor, v.loop_);
            self.note_holdups();
        }
    }

    fn send_view(&self, id: PlayerId) {
        let Some(g) = &self.game else { return };
        match g.view(id) {
            Ok(view) => self.tell(id, &ServerMsg::Update { seq: self.seq, events: vec![], view: Box::new(view) }),
            Err(_) => self.refuse(id, "internal", "Something went wrong drawing this room."),
        }
    }

    fn command(&mut self, id: PlayerId, cmd: Command, chaos: bool) {
        if self.game.is_none() {
            return self.refuse(id, "not_started", "The run has not started yet.");
        }
        let boom = chaos && matches!(cmd, Command::UsePotion { slot: 666, .. });
        match self.engine(|g| if boom { g.crash() } else { g.apply(id, cmd) }) {
            Ok(ev) => self.changed(ev),
            Err(Fault::Refused { code, message }) => {
                self.refuse(id, &code, message);
                // The sender may have put a choice or a card away already: show it again.
                self.send_view(id);
            }
            Err(Fault::Crashed) => {
                self.refuse(id, "internal", "That broke something, so it was undone. Try something else.");
                self.changed(vec![]);
            }
        }
    }

    // -------------------------------------------------------------------- afk

    fn note_holdups(&mut self) {
        // Somebody expected back after a restart counts as here for the engine, but cannot be hurried.
        let here = |id: &PlayerId| self.seat(*id).is_some_and(|s| s.out.is_some());
        let late: Vec<PlayerId> = self.game.as_ref().map(Game::holdups).unwrap_or_default().into_iter().filter(here).collect();
        if self.holdups.is_empty() && !late.is_empty() {
            self.holdup_since = Instant::now();
        }
        self.holdups = late;
        self.calm_timer();
    }

    /// Withdraw warnings for players who are no longer holding anyone up.
    fn calm_timer(&mut self) {
        let before = self.warned.len();
        let holdups = std::mem::take(&mut self.holdups);
        self.warned.retain(|id| holdups.contains(id));
        self.holdups = holdups;
        if before > 0 && self.warned.is_empty() {
            self.broadcast(&ServerMsg::TurnTimer { waiting_for: vec![], seconds: 0 });
        }
    }

    fn idle_for(&self, id: PlayerId) -> Duration {
        self.seat(id).map_or(Duration::ZERO, |s| s.last_action.max(self.holdup_since).elapsed())
    }

    fn check_afk(&mut self, cfg: &Config) {
        if cfg.afk_timeout.is_zero() || self.holdups.is_empty() {
            return;
        }
        let warn_at = cfg.afk_timeout.saturating_sub(Duration::from_secs(30));
        let late: Vec<PlayerId> = self.holdups.iter().copied().filter(|p| self.idle_for(*p) >= cfg.afk_timeout).collect();
        let warn: Vec<PlayerId> = self.holdups.iter().copied().filter(|p| self.idle_for(*p) >= warn_at).collect();
        if late.is_empty() && !warn.is_empty() && warn != self.warned {
            let left = warn.iter().map(|p| cfg.afk_timeout.saturating_sub(self.idle_for(*p))).min().unwrap_or_default();
            self.broadcast(&ServerMsg::TurnTimer { waiting_for: warn.clone(), seconds: left.as_secs_f32().ceil() as u32 });
            self.warned = warn;
        }
        for id in late {
            self.act_for(id);
            if let Some(s) = self.seat_mut(id) {
                s.last_action = Instant::now();
            }
        }
    }

    fn act_for(&mut self, id: PlayerId) {
        tracing::info!(code = %self.code, player = id, "acting for an idle player");
        let mut all = vec![];
        let mut leave = 0;
        // Enough for all the picks of somebody who joined late.
        for _ in 0..40 {
            let Some(Ok(v)) = self.game.as_ref().map(|g| g.view(id)) else { break };
            if v.players.iter().any(|p| p.id == id && p.ready) && v.me.choice.is_none() {
                break;
            }
            let kind = std::mem::discriminant(&v.room);
            let floor = v.floor;
            let Some(cmd) = auto_command(&v, leave) else { break };
            let taking = if let Command::TakeReward { index } = cmd { Some(index as usize) } else { None };
            let council = matches!(v.room, RoomView::Event { council: Some(_), .. });
            let done = match cmd {
                Command::EndTurn { .. } | Command::Proceed | Command::VoteNode { .. } | Command::VoteToll { .. } | Command::VoteRest => true,
                Command::PickEventOption { .. } => council,
                _ => false,
            };
            match self.engine(|g| g.apply(id, cmd)) {
                Ok(ev) => all.extend(ev),
                Err(Fault::Refused { .. }) if taking.is_some() => leave = taking.map_or(leave, |i| i + 1),
                Err(_) => break,
            }
            let moved = self.game.as_ref().and_then(|g| g.view(id).ok()).is_none_or(|v| std::mem::discriminant(&v.room) != kind || v.floor != floor);
            if done || moved {
                break;
            }
        }
        self.changed(all);
    }

    // --------------------------------------------------------------- messages

    fn join(&mut self, seat: Seat, cfg: &Config) -> Result<(), Refusal> {
        let id = seat.id;
        if self.seat(id).is_some() {
            if let Some(out) = seat.out {
                self.resume(id, out, seat.local);
            }
            return Ok(());
        }
        if self.seats.len() >= MAX_PLAYERS {
            return Err(("room_full", "That party is full.".into()));
        }
        if self.over {
            return Err(("run_over", "That run is already over.".into()));
        }
        let (name, climber, hash) = (seat.name.clone(), seat.climber.clone(), seat.token_hash.clone());
        let local = seat.local;
        self.seats.push(seat);
        self.deserted = false;
        self.own(id, local);
        if self.game.is_some() {
            match self.engine(|g| g.add_player(id, &name, &climber)) {
                Ok(ev) => {
                    self.departed.retain(|d| d.token_hash != hash); // back again
                    self.boost(id, cfg);
                    self.presence(id, &name, "joined");
                    let ev = self.sync_connected(ev);
                    self.changed(ev);
                }
                Err(f) => {
                    self.seats.retain(|s| s.id != id);
                    self.owner = self.owner.filter(|o| *o != id);
                    self.move_host();
                    return Err(match f {
                        Fault::Refused { code: _, message } => ("cannot_join", message),
                        Fault::Crashed => ("internal", "Joining that run failed.".into()),
                    });
                }
            }
        } else {
            self.presence(id, &name, "joined");
            self.lobby_changed();
        }
        Ok(())
    }

    /// The first to come from this computer is the owner, and hosts again if somebody else has in the meantime.
    fn own(&mut self, id: PlayerId, local: bool) {
        if local && self.owner.is_none() {
            self.owner = Some(id);
        }
        if self.owner == Some(id) && self.host != id {
            self.host = id;
            self.dirty = true;
        }
    }

    fn resume(&mut self, id: PlayerId, out: Out, local: bool) {
        let Some(s) = self.seat_mut(id) else {
            // The seat went away in the meantime.
            return out.send_msg(&ServerMsg::Left);
        };
        let was_gone = s.out.replace(out).is_none();
        s.last_action = Instant::now();
        s.expected = None;
        let name = s.name.clone();
        self.deserted = false;
        self.own(id, local);
        if was_gone {
            self.presence(id, &name, "reconnected");
        }
        if self.game.is_none() {
            self.lobby_changed();
        } else if was_gone {
            let ev = self.sync_connected(vec![]);
            self.changed(ev);
        } else {
            self.send_view(id);
        }
    }

    fn gone(&mut self, id: PlayerId, conn: u64, cfg: &Config) {
        let Some(s) = self.seat_mut(id) else { return };
        if s.out.as_ref().is_none_or(|o| o.conn != conn) {
            return;
        }
        s.out = None;
        s.gone_since = Instant::now();
        self.dirty = true;
        let Some(s) = self.seat(id) else { return };
        let name = s.name.clone();
        self.presence(id, &name, "disconnected");
        self.move_host();
        if !self.anyone_here() {
            self.empty_since = Instant::now();
            self.holdups.clear();
            self.warned.clear();
        } else if self.game.is_some() {
            let ev = self.sync_connected(vec![]);
            self.changed(ev);
        } else {
            self.lobby_changed();
            self.start_if_ready(cfg);
        }
    }

    fn leave(&mut self, id: PlayerId, hub: &Hub) {
        let Some(i) = self.seats.iter().position(|s| s.id == id) else { return };
        let seat = self.seats.remove(i);
        self.owner = self.owner.filter(|o| *o != id);
        hub.unseat(id, &self.code);
        if self.opts.mode.shared() && self.game.is_some() && !self.over && self.departed.len() < MAX_PLAYERS {
            let player = DailyPlayer { name: seat.name.clone(), class: seat.climber.class };
            self.departed.push(Departed { player, token_hash: seat.token_hash.clone() });
        }
        self.broadcast(&ServerMsg::Presence { player: id, name: seat.name, what: "left".into() });
        self.move_host();
        if self.seats.is_empty() {
            return; // the actor loop closes the room
        }
        // While the owner still has a seat they are only away for a moment, or about to save and quit.
        if !self.anyone_here() && self.owner.is_some() {
            self.empty_since = Instant::now();
        } else if !self.anyone_here() {
            self.empty_since = Instant::now();
            self.deserted = true;
            if hub.cfg.close_when_deserted {
                for s in std::mem::take(&mut self.seats) {
                    hub.unseat(s.id, &self.code);
                }
                return;
            }
        }
        if self.game.is_some() {
            let ev = self.engine(|g| g.remove_player(id)).unwrap_or_default();
            self.changed(ev);
        } else {
            self.lobby_changed();
            self.start_if_ready(&hub.cfg);
        }
    }

    /// Members of a party at home hear its lasting name, to find their seat again wherever it is next.
    fn name_party(&self, id: PlayerId, cfg: &Config) {
        if cfg.at_home {
            self.tell(id, &ServerMsg::Party { party: lock(&self.meta).party.name.clone(), code: self.online.clone() });
        }
    }

    fn remove(&mut self, by: PlayerId, id: PlayerId, hub: &Hub) {
        if self.owner != Some(by) || by == id {
            return self.refuse(by, "not_host", "Only the host can take somebody out of the party.");
        }
        let Some(out) = self.seat(id).map(|s| s.out.clone()) else { return };
        self.leave(id, hub);
        if let Some(out) = out {
            out.error("removed", "The host has taken you out of the party.");
            out.send_msg(&ServerMsg::Left);
        }
    }

    /// Keep the host a connected player where possible. A game at home has one host only.
    fn move_host(&mut self) {
        if let Some(owner) = self.owner {
            self.host = owner;
            return;
        }
        if self.seat(self.host).is_some_and(|s| s.out.is_some()) {
            return;
        }
        if let Some(s) = self.seats.iter().find(|s| s.out.is_some()).or(if self.seat(self.host).is_some() { None } else { self.seats.first() }) {
            self.host = s.id;
        }
    }

    fn client(&mut self, id: PlayerId, msg: ClientMsg, cfg: &Config) {
        let Some(seat) = self.seat_mut(id) else { return };
        let name = seat.name.clone();
        let is_host = self.host == id;
        let in_lobby = self.game.is_none();
        match msg {
            ClientMsg::Cmd { cmd } => {
                if let Some(s) = self.seat_mut(id) {
                    s.last_action = Instant::now();
                }
                if self.warned.contains(&id) {
                    self.warned.retain(|w| *w != id);
                    if self.warned.is_empty() {
                        self.broadcast(&ServerMsg::TurnTimer { waiting_for: vec![], seconds: 0 });
                    }
                }
                self.command(id, cmd, cfg.chaos);
            }
            ClientMsg::Chat { text } => {
                let text = util::clean_chat(&text);
                if !text.is_empty() {
                    self.broadcast(&ServerMsg::Chat { from: id, name, text });
                }
            }
            ClientMsg::Emote { emote } if util::EMOTES.contains(&emote.as_str()) => self.broadcast(&ServerMsg::Emote { from: id, emote }),
            ClientMsg::Emote { .. } => self.refuse(id, "unknown_emote", "There is no such emote."),
            ClientMsg::Ping { unit, node } => self.broadcast(&ServerMsg::Ping { from: id, unit, node }),
            ClientMsg::SetClass { class, bond, loadout, story } if in_lobby => {
                if let Some(s) = self.seat_mut(id) {
                    s.climber = rules::clean_climber(Climber { class, bond, loadout, story });
                }
                self.lobby_changed();
            }
            ClientMsg::SetReady { ready: true } if in_lobby && !is_host && self.rules_changed.is_some_and(|t| t.elapsed() < RULES_READ) => {
                self.refuse(id, "rules_changed", "The host has just changed the rules. Have a look first.");
                self.tell(id, &ServerMsg::Lobby { lobby: self.lobby_view() });
            }
            ClientMsg::SetReady { ready } if in_lobby => {
                if let Some(s) = self.seat_mut(id) {
                    s.ready = ready;
                }
                self.lobby_changed();
                self.start_if_ready(cfg);
            }
            ClientMsg::SetExtinction { .. } | ClientMsg::SetPublic { .. } | ClientMsg::SetRules { .. } if !is_host => {
                self.refuse(id, "not_host", "Only the host can change that.")
            }
            ClientMsg::SetExtinction { .. } if in_lobby && self.opts.mode.shared() => {
                self.refuse(id, "fixed_rules", "Everybody climbs this one at the same Extinction.");
            }
            ClientMsg::SetRules { .. } if in_lobby && self.opts.mode != Mode::Custom => {
                self.refuse(id, "not_custom", "Only a Custom climb has rules to choose.");
            }
            ClientMsg::SetExtinction { level } if in_lobby => self.set_options(RoomOptions { extinction: level, ..self.opts.clone() }),
            ClientMsg::SetRules { modifiers, endless, seed } if in_lobby => self.set_options(RoomOptions { modifiers, endless, seed, ..self.opts.clone() }),
            ClientMsg::SetPublic { public: true } if self.boosted => self.refuse(id, "dev_boost", "Boosted test runs stay private."),
            // Works mid-run too: open the door to strangers, or close it.
            ClientMsg::SetPublic { public } => {
                self.opts.public = public;
                self.dirty = true;
                if in_lobby {
                    self.lobby_changed();
                }
            }
            ClientMsg::ReturnToLobby if in_lobby => {}
            ClientMsg::ReturnToLobby if self.over => {
                self.game = None;
                self.snapshot = None;
                self.over = false;
                self.boosted = false;
                self.holdups.clear();
                (self.act, self.floor, self.loop_) = (0, 0, 0);
                // A fixed seed or the daily has been played; the next run rolls a new one. The week can be tried again.
                self.opts.seed = None;
                if self.opts.mode == Mode::Daily {
                    self.opts.mode = Mode::Standard;
                }
                self.period = self.opts.period(util::unix_now());
                self.rules_changed = None;
                for s in &mut self.seats {
                    s.ready = false;
                }
                self.lobby_changed();
            }
            ClientMsg::ReturnToLobby => self.refuse(id, "run_not_over", "The run is not over yet."),
            _ => self.refuse(id, "already_started", "The run has already started."),
        }
    }

    fn set_options(&mut self, opts: RoomOptions) {
        let opts = opts.cleaned();
        if opts == self.opts {
            return self.lobby_changed(); // an answer all the same
        }
        self.opts = opts;
        self.rules_changed();
    }

    /// Once a Daily or Weekly Climb is over, enter it on the leaderboard. Doing so again after a restart changes nothing.
    fn record(&mut self) {
        let Some(hub) = self.hub.clone() else { return };
        if !self.over || std::mem::replace(&mut self.recorded, true) || self.boosted || hub.boards(self.opts.mode).is_none() {
            return;
        }
        let Some(Ok(v)) = self.game.as_ref().zip(self.seats.first()).map(|(g, s)| g.view(s.id)) else { return };
        let RoomView::Over { victory, summary: s, .. } = v.room else { return };
        let Some(period) = util::period_of_seed(&s.seed).filter(|_| s.mode == self.opts.mode) else { return };
        let identities = s.players.iter().filter_map(|p| self.seat(p.id)).map(|s| s.token_hash.clone()).collect();
        // Somebody who helped and left makes it a party's result all the same.
        let players =
            s.players.iter().map(|p| DailyPlayer { name: p.name.clone(), class: p.class }).chain(self.departed.iter().map(|d| d.player.clone())).collect();
        hub.record(s.mode, period, boards::Result { score: s.score, floors: s.floors, victory, players, identities });
    }

    /// Once a second. Returns false when the room should close.
    fn tick(&mut self, hub: &Hub) -> bool {
        let cfg = &hub.cfg;
        if self.game.is_none() {
            let expired: Vec<PlayerId> =
                self.seats.iter().filter(|s| s.out.is_none() && s.gone_since.elapsed() >= cfg.lobby_grace && Some(s.id) != self.owner).map(|s| s.id).collect();
            for id in expired {
                self.leave(id, hub);
            }
            // Midnight: another day, other rules.
            let period = self.opts.period(util::unix_now());
            if period != self.period && !self.seats.is_empty() {
                self.period = period;
                self.rules_changed();
            }
        } else if !self.anyone_here() {
            let ttl = match self.over {
                true => cfg.finished_ttl,
                false if self.deserted => cfg.deserted_ttl.min(unfinished_ttl(cfg, self.act, self.floor)),
                false => unfinished_ttl(cfg, self.act, self.floor),
            };
            if self.empty_since.elapsed() >= ttl {
                return false;
            }
        }
        let now = Instant::now();
        let mut given_up = false;
        for s in &mut self.seats {
            given_up |= s.expected.take_if(|t| *t <= now).is_some();
        }
        if given_up && self.game.is_some() && self.anyone_here() {
            let ev = self.sync_connected(vec![]);
            self.changed(ev);
        }
        if self.last_round.elapsed() >= cfg.abandoned_round && self.game.is_some() && self.anyone_here() {
            self.last_round = now;
            let ev = self.engine(Game::tick).unwrap_or_default();
            if !ev.is_empty() {
                self.changed(ev);
            }
        }
        self.check_afk(cfg);
        !self.seats.is_empty()
    }

    fn header(&self) -> RoomHeader {
        RoomHeader {
            format: SAVE_FORMAT,
            code: self.code.clone(),
            party_key: lock(&self.meta).party.private.clone(),
            host: self.host,
            owner: self.owner,
            public: self.opts.public,
            daily: self.opts.mode == Mode::Daily,
            mode: self.opts.mode,
            modifiers: self.opts.modifiers.clone(),
            endless: self.opts.endless,
            extinction: self.opts.extinction,
            seed: self.opts.seed.clone(),
            saved_at: util::unix_now(),
            act: self.act,
            floor: self.floor,
            loop_: self.loop_,
            over: self.over,
            started: self.game.is_some(),
            boosted: self.boosted,
            departed: self.departed.clone(),
            seats: self
                .seats
                .iter()
                .map(|s| SavedSeat {
                    id: s.id,
                    name: s.name.clone(),
                    class: s.climber.class,
                    bond: s.climber.bond,
                    loadout: s.climber.loadout.clone(),
                    story: s.climber.story.clone(),
                    token_hash: s.token_hash.clone(),
                    key: s.key.clone(),
                    connected: s.out.is_some(),
                })
                .collect(),
        }
    }

    async fn save(&mut self, hub: &Arc<Hub>) {
        if !std::mem::take(&mut self.dirty) || hub.cfg.data_dir.is_none() {
            return;
        }
        let (header, run, hub, code) = (self.header(), self.snapshot.clone(), hub.clone(), self.code.clone());
        let done = tokio::task::spawn_blocking(move || hub.store.save(&header, run.as_deref())).await;
        match done {
            Ok(Ok(())) => {}
            Ok(Err(error)) => {
                tracing::error!(%code, %error, "could not save the room");
                self.dirty = true;
            }
            Err(error) => tracing::error!(%code, %error, "save task failed"),
        }
    }
}

pub async fn run(mut room: Room, hub: Arc<Hub>, mut rx: mpsc::Receiver<RoomMsg>) {
    let afk = hub.cfg.afk_timeout;
    let period = if afk.is_zero() { Duration::from_secs(1) } else { afk.clamp(Duration::from_millis(100), Duration::from_secs(1)) };
    let mut tick = tokio::time::interval(period);
    tick.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Delay);
    let mut shutdown = hub.shutdown.subscribe();
    if room.game.is_none() && room.anyone_here() {
        room.lobby_changed();
    }
    room.hub = Some(hub.clone());
    room.record();
    loop {
        tokio::select! {
            biased; // or the goodbyes of a shutdown would be taken for people walking out of a fight
            () = async { drop(shutdown.wait_for(|s| *s).await) } => {
                // Remember who is here now, and when that was.
                room.dirty |= room.anyone_here();
                room.save(&hub).await;
                return;
            }
            _ = tick.tick() => {
                let keep = room.tick(&hub);
                room.publish_meta();
                if !keep {
                    return hub.close_room(&room.code, true);
                }
                room.save(&hub).await;
            }
            m = rx.recv() => {
                match m {
                    None => break,
                    Some(RoomMsg::Join { seat, reply }) => { let id = seat.id; let r = room.join(seat, &hub.cfg); room.name_party(id, &hub.cfg); let _ = reply.send(r); }
                    Some(RoomMsg::Resume { id, out, local, done }) => { room.resume(id, out, local); room.name_party(id, &hub.cfg); drop(done); }
                    Some(RoomMsg::Leave { id, done }) => { room.leave(id, &hub); drop(done); }
                    Some(RoomMsg::Remove { by, id }) => room.remove(by, id, &hub),
                    Some(RoomMsg::Key { id, key }) => if let Some(s) = room.seat_mut(id) && s.key.as_ref() != Some(&key) {
                        s.key = Some(key);
                        room.dirty = true;
                    }
                    Some(RoomMsg::Online { code }) => {
                        room.online = code;
                        room.seats.iter().for_each(|s| room.name_party(s.id, &hub.cfg));
                    }
                    Some(RoomMsg::Show { id }) => room.send_view(id),
                    Some(RoomMsg::Evict) if room.anyone_here() => lock(&room.meta).closing = false,
                    Some(RoomMsg::Evict) => {
                        tracing::info!(code = %room.code, "closed to make space");
                        return hub.close_room(&room.code, true);
                    }
                    Some(RoomMsg::Gone { .. }) if *hub.shutdown.borrow() => {}
                    Some(RoomMsg::Gone { id, conn }) => room.gone(id, conn, &hub.cfg),
                    Some(RoomMsg::Client { id, msg }) => room.client(id, msg, &hub.cfg),
                }
                room.publish_meta();
                if room.seats.is_empty() {
                    return hub.close_room(&room.code, true);
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use tt_core::schema::Class;

    fn seat(id: PlayerId) -> (Seat, mpsc::Receiver<Utf8Bytes>) {
        let (tx, rx) = mpsc::channel(64);
        (Seat::new(id, format!("P{id}"), Climber::new(Class::Dino), format!("hash{id}"), Some(Out { conn: id.into(), tx, kill: Default::default() })), rx)
    }

    #[test]
    fn the_run_after_a_daily_is_an_ordinary_one() {
        let (first, _rx) = seat(1);
        let mut r = Room::new("ABCDE".into(), RoomOptions { mode: Mode::Daily, ..RoomOptions::default() }, first);
        let cfg = Config::default();
        r.client(1, ClientMsg::SetReady { ready: true }, &cfg);
        assert!(r.game.is_some());
        r.over = true;
        r.client(1, ClientMsg::ReturnToLobby, &cfg);
        assert!(!r.lobby_view().daily);
    }

    /// The room list tells the Extinction of the climb under way, also once a restart found another week.
    #[test]
    fn a_restored_weekly_keeps_its_own_week() {
        let header = |mode: Mode| -> RoomHeader {
            let (first, _rx) = seat(1);
            let r = Room::new("ABCDE".into(), RoomOptions { mode, ..RoomOptions::default() }, first);
            r.header()
        };
        let extinctions: Vec<i32> = (1..=20)
            .map(|week| {
                let seed = format!("WEEKLY-2024-W{week:02}");
                let cfg = tt_core::run::RunConfig::new("ABCDE", &seed, 0, Mode::Weekly).settle(tt_core::content::content());
                let extinction = cfg.extinction;
                let (game, _) = Game::start(cfg, &[(1, "P1".into(), Climber::new(Class::Dino))]).unwrap();
                let r = restore(header(Mode::Weekly), Some(game.save().unwrap()), &Config::default()).unwrap();
                assert_eq!((lock(&r.meta).info.extinction, r.period.as_deref()), (extinction, Some(seed.as_str())));
                extinction
            })
            .collect();
        assert!(extinctions.iter().any(|e| *e != extinctions[0]), "weeks differ, or this shows nothing");
        // A lobby is about the week that has begun.
        assert_eq!(restore(header(Mode::Weekly), None, &Config::default()).unwrap().period, Some(util::weekly_seed(util::unix_now())));
    }

    /// What a run unlocked is told in the lobby, and the next run in the same room goes by it.
    #[test]
    fn a_grown_bond_counts_for_the_next_run() {
        let (mut first, _rx) = seat(1);
        first.climber.bond = 0;
        let mut r = Room::new("ABCDE".into(), RoomOptions::default(), first);
        let cfg = Config::default();
        let bond = |r: &Room| serde_json::from_str::<serde_json::Value>(r.snapshot.as_ref().unwrap()).unwrap()["players"][0]["bond"].clone();
        r.client(1, ClientMsg::SetReady { ready: true }, &cfg);
        assert_eq!(bond(&r), 0);
        r.over = true;
        r.client(1, ClientMsg::ReturnToLobby, &cfg);
        r.client(1, ClientMsg::SetClass { class: Class::Dino, bond: 1, loadout: String::new(), story: StoryProgress::default() }, &cfg);
        r.client(1, ClientMsg::SetReady { ready: true }, &cfg);
        assert_eq!(bond(&r), 1);
    }

    #[test]
    fn climbers_who_left_load_from_older_saves() {
        let old: Vec<Departed> = serde_json::from_str(r#"[{"name":"Cat","class":"Hyrax"}]"#).unwrap();
        assert_eq!((old[0].player.name.as_str(), old[0].token_hash.as_str()), ("Cat", ""));
        let new = Departed { token_hash: "h".into(), ..old[0].clone() };
        assert_eq!(serde_json::to_string(&new).unwrap(), r#"{"name":"Cat","class":"Hyrax","token_hash":"h"}"#);
    }
}
