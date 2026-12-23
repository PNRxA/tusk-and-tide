//! Playing with friends anywhere, with a code instead of an address, through Lilypad.
//! Knows nothing about Godot, so it is tested on its own.
//!
//! Whoever joins is connected to a port on their own computer, but the server behind it is somebody else's. That address
//! is different every time and means nothing to anybody: it must not be shown, saved or used as a name for the server.
use lilypad::{Code, Error, HostOptions, HostStatus, Hosting, JoinOptions, JoinStatus, Joining, Lilypad, Peer, Route, ServerAddr};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{io, sync::Arc, time::Duration};
use tt_core::protocol::{MAX_PLAYERS, PROTOCOL_VERSION};
use tt_server::{Embedded, GuestDoor, Who};

/// How Lilypad tells games apart. Never to be changed.
const GAME: &str = "tusk-and-tide";
/// Environment variable at run time, and at build time for the server that comes with a release.
const VARIABLE: &str = "LILYPAD_SERVER";
/// What a game joined by code is called wherever an address of a server is expected, as in `lilypad:7K3M-QX9D`.
const SCHEME: &str = "lilypad:";
const NOT_SET_UP: &str = "Online play is not set up in this build.";

/// Which Lilypad server to use. `setting`: what the player has entered, "" for nothing.
fn server_address(setting: &str) -> Option<String> {
    first_set([std::env::var(VARIABLE).ok().as_deref(), Some(setting), option_env!("LILYPAD_SERVER")])
}
/// A variable that nobody has set arrives as an empty text in some places, workflows for example.
fn first_set<'a>(places: impl IntoIterator<Item = Option<&'a str>>) -> Option<String> {
    places.into_iter().flatten().map(str::trim).find(|s| !s.is_empty()).map(String::from)
}

/// Why there is no online play: a stable code, and a sentence for players.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Problem {
    pub code: &'static str,
    pub text: String,
}
impl From<Error> for Problem {
    fn from(e: Error) -> Problem {
        let code = match &e {
            Error::BadServerAddress => "online_bad_server",
            Error::ServerUnreachable => "online_unreachable",
            Error::ServerNotTrusted => "online_not_trusted",
            Error::ServerFull => "online_server_full",
            Error::TooManyAttempts => "online_too_many",
            Error::BadCode => "online_bad_code",
            Error::CodeNotFound => "online_no_such_code",
            Error::WrongGame => "online_wrong_game",
            Error::VersionMismatch { .. } => "online_version",
            Error::HostFull => "online_host_full",
            Error::HostNotOpen => "online_not_open",
            Error::HostGone => "online_host_gone",
            Error::Kicked => "online_kicked",
            Error::TimedOut => "online_timeout",
            Error::CodeIsPermanent => "online_code_permanent",
            Error::ServerTooOld => "online_server_too_old",
            _ => "online_failed",
        };
        Problem { code, text: e.to_string() }
    }
}

/// `Ok` when online play can be offered. Asks nobody.
pub fn check(setting: &str) -> Result<ServerAddr, Problem> {
    let address = server_address(setting).ok_or_else(|| Problem { code: "online_not_set_up", text: NOT_SET_UP.into() })?;
    Ok(address.parse::<ServerAddr>()?)
}

/// The connection to Lilypad, made when it is first needed.
#[derive(Default)]
pub struct Online {
    lily: Option<(ServerAddr, Lilypad)>,
}

impl Online {
    pub fn lily(&mut self, setting: &str) -> Result<&Lilypad, Problem> {
        self.at(check(setting)?, &PROTOCOL_VERSION.to_string())
    }
    fn at(&mut self, server: ServerAddr, version: &str) -> Result<&Lilypad, Problem> {
        if self.lily.as_ref().is_none_or(|(at, _)| *at != server) {
            let lily = Lilypad::new(lilypad::Config { server: server.clone(), game: GAME.into(), version: version.into() })?;
            self.lily = Some((server, lily));
        }
        Ok(&self.lily.as_ref().expect("just made").1)
    }

    /// At the end of the program, after everything else is closed: the other side should not have to wait for a timeout.
    pub fn shut_down(&mut self) {
        if let Some((_, lily)) = self.lily.take() {
            lily.shut_down(Duration::from_millis(500));
        }
    }
}

/// Our own game, open to friends with a code. Stop the server first, so that they hear its goodbye, then drop this.
pub struct Hosted {
    // Dropped in this order.
    hosting: Hosting,
    door: GuestDoor,
    room: String,
}

impl Hosted {
    pub fn open(server: &Embedded, lily: &Lilypad, relay_only: bool) -> io::Result<Hosted> {
        let peers = lily.peers();
        let who: Who = Arc::new(move |from| peers.guest_ip(from));
        let door = server.open_guests(who)?;
        let hosting = lily.host(door.addr(), HostOptions { max_guests: MAX_PLAYERS - 1, relay_only, ..Default::default() });
        Ok(Hosted { hosting, door, room: String::new() })
    }
    /// The room that friends are led to; "" while there is none.
    pub fn lead_to(&mut self, room: &str) {
        self.door.lead_to(room);
        if self.room != room {
            self.room = room.into();
        }
    }

    /// Not given up. While the Lilypad server is away it still is.
    pub fn is_alive(&self) -> bool {
        !matches!(self.hosting.status(), HostStatus::Failed(_))
    }

    /// Whether newcomers are let in. Those who are here play on either way.
    pub fn set_open(&self, open: bool) {
        self.hosting.set_open(open);
    }
    /// From now on the present code lets nobody in. Those who are here play on, and are told the new one when it is there.
    pub fn new_code(&self) -> Result<(), Problem> {
        Ok(self.hosting.new_code()?)
    }
    pub fn is_here(&self, id: &str) -> bool {
        self.hosting.peers().iter().any(|p| p.id.to_string() == id)
    }
    /// Cut off the guest with this `id`. Whose seats that leaves empty; `None` if there is no such guest.
    /// To keep somebody out, get a new code before this.
    pub fn kick(&self, id: &str) -> Option<Vec<tt_core::protocol::PlayerId>> {
        let p = self.hosting.peers().into_iter().find(|p| p.id.to_string() == id)?;
        // They are gone from the door soon after.
        let players = self.door.players(p.stand_in_ip(), &self.room);
        self.hosting.kick(p.id);
        Some(players)
    }

    fn guest(&self, p: &Peer) -> Value {
        // Not seated yet: not `null`, which scripts would have to check for before every comparison.
        let player = self.door.player(p.stand_in_ip(), &self.room).unwrap_or(0);
        json!({ "id": p.id.to_string(), "player": player, "route": route(p.route), "ping": millis(p.ping) })
    }

    /// `{status, code, open, error, error_code, guests: [{id, player, route, ping}], max_guests}`
    pub fn info(&self) -> Value {
        let (status, problem) = match self.hosting.status() {
            HostStatus::Starting => ("starting", None),
            HostStatus::Online => ("online", None),
            HostStatus::Retrying(e) => ("retrying", Some(Problem::from(e))),
            HostStatus::Failed(e) => ("failed", Some(Problem::from(e))),
        };
        // Of no use to anybody once hosting has failed.
        let code = self.hosting.code().filter(|_| status != "failed").map_or(String::new(), |c| c.to_string());
        let guests: Vec<Value> = self.hosting.peers().iter().map(|p| self.guest(p)).collect();
        // First the server, then everybody else.
        self.door.known_as(&code);
        let (error_code, error) = problem.map_or(("", String::new()), |p| (p.code, p.text));
        json!({ "status": status, "code": code, "open": self.hosting.is_open(), "error": error, "error_code": error_code, "guests": guests, "max_guests": MAX_PLAYERS - 1 })
    }
}

fn route(r: Route) -> &'static str {
    match r {
        Route::Direct => "direct",
        Route::Relayed => "relayed",
    }
}
fn millis(d: Duration) -> u64 {
    d.as_millis() as u64
}

/// A friend's game that we are in, or on our way to. Dropping it cuts the connection.
pub struct Joined {
    /// As it was typed. Whatever we prove to the host is about this one, for as long as we are connected.
    code: Code,
    /// The one that leads there now, if the host has told us another.
    now: Code,
    joining: Joining,
}

impl Joined {
    pub fn start(lily: &Lilypad, code: Code, relay_only: bool) -> Result<Joined, Problem> {
        Ok(Joined { code, now: code, joining: lily.join(&code.to_string(), JoinOptions { relay_only })? })
    }
    /// What this server is filed under.
    pub fn name(&self) -> String {
        name_of(self.code)
    }
    /// What `connect_to` takes to come back.
    pub fn name_now(&self) -> String {
        name_of(self.now)
    }
    /// The host says that the game has this code now. True if that is news. Nothing hangs on whether it is true: the code is only for
    /// joining anew, and then what we prove is about that code.
    pub fn moved(&mut self, code: &str) -> bool {
        match parse_code(code) {
            Ok(c) if c != self.now => {
                self.now = c;
                true
            }
            _ => false,
        }
    }
    /// Where to connect to, once there is a way. For the link and nobody else.
    pub fn url(&self) -> Option<String> {
        self.joining.url()
    }
    pub fn way_back(&self, seats: Seats) -> Return {
        Return { code: self.code.to_string(), at: self.name(), seats }
    }
    /// It is over, and trying the same way again is pointless.
    pub fn ended(&self) -> Option<Problem> {
        match self.joining.status() {
            JoinStatus::Ended(e) => Some(e.into()),
            _ => None,
        }
    }
    /// `{status, code, route, ping}`
    pub fn info(&self) -> Value {
        let (status, r, ping) = match self.joining.status() {
            JoinStatus::Connecting => ("connecting", "", 0),
            JoinStatus::Connected { route: r, ping, .. } => ("connected", route(r), millis(ping)),
            JoinStatus::Ended(_) => ("ended", "", 0),
        };
        json!({ "status": status, "code": self.now.to_string(), "route": r, "ping": ping })
    }
}

/// How many seats are remembered, and how many of one party: a stranger may have claimed to host it, and given us one there.
const MAX_SEATS: usize = 100;
const MAX_SEATS_PER_PARTY: usize = tt_server::MAX_PROOFS;

/// The seats we have in games at friends' homes, by the lasting name of the party: such a game has another code every time.
/// What is in here is never sent to anybody, see `tt_server::claim`.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Seats(Vec<PartySeat>); // the newest last

#[derive(Clone, PartialEq, Serialize, Deserialize)]
struct PartySeat {
    party: String,
    /// What the server was filed under where we got the seat or were last in it.
    at: String,
    token: String,
}
impl std::fmt::Debug for PartySeat {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        f.write_str("PartySeat(..)")
    }
}

impl Seats {
    /// We are in this seat, `at` this server. True if that is news. Each server can only replace what it gave us itself: one that
    /// falsely says it hosts this party cannot make us forget our real seat.
    pub fn add(&mut self, party: &str, at: &str, token: &str) -> bool {
        let new = PartySeat { party: party.into(), at: at.into(), token: token.into() };
        if !tt_server::util::is_id(party) || token.is_empty() || self.0.contains(&new) {
            return false;
        }
        // The party moves to the end as a whole. In it the seat we have had longest stays first: that is the one we want back, should
        // we have come in a second time as somebody new.
        let (mut ours, others): (Vec<_>, Vec<_>) = std::mem::take(&mut self.0).into_iter().partition(|s| s.party == party);
        self.0 = others;
        match ours.iter().position(|s| s.token == token) {
            Some(i) => ours[i] = new,
            None => {
                ours.retain(|s| s.at != at);
                ours.push(new);
            }
        }
        self.0.append(&mut ours);
        if self.of(party).count() > MAX_SEATS_PER_PARTY
            && let Some(second) = self.0.iter().position(|s| s.party == party).map(|first| first + 1)
        {
            self.0.remove(second);
        }
        self.0.drain(..self.0.len().saturating_sub(MAX_SEATS));
        true
    }
    /// True if there was one.
    pub fn remove(&mut self, party: &str, token: &str) -> bool {
        let before = self.0.len();
        self.0.retain(|s| s.party != party || s.token != token);
        self.0.len() != before
    }
    pub fn of(&self, party: &str) -> impl Iterator<Item = &str> {
        self.0.iter().filter(move |s| s.party == party).map(|s| s.token.as_str())
    }
}

/// What the link needs to find an old seat in a game joined with a code.
pub struct Return {
    /// As the friend's server knows it.
    pub code: String,
    /// What we file it under.
    pub at: String,
    pub seats: Seats,
}

fn name_of(code: Code) -> String {
    format!("{SCHEME}{code}")
}
/// Is this the name of a game with a code rather than an address? If so, what comes after the scheme.
pub fn code_in(address: &str) -> Option<&str> {
    let address = address.trim();
    address.get(..SCHEME.len()).filter(|s| s.eq_ignore_ascii_case(SCHEME))?;
    Some(&address[SCHEME.len()..])
}
pub fn parse_code(typed: &str) -> Result<Code, Problem> {
    let typed = typed.trim();
    Ok(code_in(typed).unwrap_or(typed).parse::<Code>()?)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::net::{Event, Link};
    use std::{collections::BTreeMap, sync::Mutex, time::Instant};
    use tt_core::{
        protocol::{ClientMsg, LobbyView, ServerMsg, StoryProgress},
        schema::Class,
    };

    const PATIENCE: Duration = Duration::from_secs(20);

    struct Pad {
        rt: tokio::runtime::Runtime,
        server: Option<lilypad_server::Server>,
        _old: Option<lilypad_server_old::Server>,
        at: ServerAddr,
    }
    impl Pad {
        fn start() -> Pad {
            let rt = tokio::runtime::Builder::new_multi_thread().worker_threads(1).enable_all().build().unwrap();
            // On a port that is free for both TCP and UDP.
            let server = (0..20).find_map(|_| {
                let c = lilypad_server::Config::new(([127, 0, 0, 1], 0).into(), iroh_base::SecretKey::generate());
                rt.block_on(lilypad_server::Server::start(c)).ok()
            });
            let at = server.as_ref().expect("a free port").address("127.0.0.1");
            Pad { rt, server, _old: None, at }
        }
        /// A server of the first version, 0.1.0.
        fn old() -> Pad {
            let rt = tokio::runtime::Builder::new_multi_thread().worker_threads(1).enable_all().build().unwrap();
            let old = (0..20).find_map(|_| {
                let c = lilypad_server_old::Config::new(([127, 0, 0, 1], 0).into(), iroh_base::SecretKey::generate());
                rt.block_on(lilypad_server_old::Server::start(c)).ok()
            });
            let at = old.as_ref().expect("a free port").address("127.0.0.1").to_string().parse().unwrap();
            Pad { rt, server: None, _old: old, at }
        }
        fn stop(&mut self) {
            self.rt.block_on(self.server.take().unwrap().shut_down());
        }
        fn join(&self, online: &mut Online, code: &str) -> Joined {
            Joined::start(online.at(self.at.clone(), &PROTOCOL_VERSION.to_string()).unwrap(), parse_code(code).unwrap(), false).unwrap()
        }
    }

    fn until<T>(what: &str, mut f: impl FnMut() -> Option<T>) -> T {
        let start = Instant::now();
        loop {
            if let Some(t) = f() {
                return t;
            }
            assert!(start.elapsed() < PATIENCE, "still waiting for: {what}");
            std::thread::sleep(Duration::from_millis(10));
        }
    }

    /// Somebody hosting: server, own link and room, online.
    struct Host {
        // The order in which `TtClient` lets go of them.
        link: Link,
        server: Embedded,
        hosted: Hosted,
        _online: Online,
        room: String,
        code: String,
        token: String,
        dir: Arc<tempfile::TempDir>,
    }
    impl Host {
        fn start(pad: &Pad) -> Host {
            Host::at(pad, Arc::new(tempfile::tempdir().unwrap()), None)
        }
        /// With the token of the host, the game that is saved in `dir` goes on.
        fn at(pad: &Pad, dir: Arc<tempfile::TempDir>, token: Option<String>) -> Host {
            let server = Embedded::start("127.0.0.1:0".parse().unwrap(), dir.path()).unwrap();
            let link = Link::open(format!("ws://127.0.0.1:{}", server.port()), "Host".into(), token).unwrap();
            let (token, resumed) = connected(&link);
            let room = if resumed {
                message(&link, |m| match m {
                    ServerMsg::Lobby { lobby } => Some(lobby.code),
                    ServerMsg::Update { view, .. } => Some(view.code),
                    _ => None,
                })
            } else {
                let (class, loadout, story) = (Class::Dino, String::new(), StoryProgress::default());
                let mode = tt_core::protocol::Mode::Standard;
                link.send(ClientMsg::CreateRoom {
                    class,
                    extinction: 0,
                    seed: None,
                    public: false,
                    mode,
                    modifiers: vec![],
                    endless: false,
                    bond: 0,
                    loadout,
                    story,
                });
                lobby(&link).code
            };
            let mut online = Online::default();
            let mut hosted = Hosted::open(&server, online.at(pad.at.clone(), &PROTOCOL_VERSION.to_string()).unwrap(), false).unwrap();
            hosted.lead_to(&room);
            let code = until("the code", || (hosted.info()["status"] == "online").then(|| hosted.info()["code"].as_str().unwrap().to_string()));
            Host { link, server, hosted, _online: online, room, code, token, dir }
        }
        /// Closes the game; what it takes to go on another day.
        fn close(self) -> (Arc<tempfile::TempDir>, Option<String>) {
            let Host { link, server, hosted, token, dir, .. } = self;
            drop(link);
            drop(server);
            drop(hosted);
            (dir, Some(token))
        }
    }

    fn wait<T>(l: &Link, mut f: impl FnMut(Event) -> Option<T>) -> T {
        let end = Instant::now() + PATIENCE;
        loop {
            if let Some(t) = f(l.rx.recv_timeout(end.saturating_duration_since(Instant::now())).expect("an event in time")) {
                return t;
            }
        }
    }
    fn connected(l: &Link) -> (String, bool) {
        wait(l, |e| match e {
            Event::Connected { token, resumed, .. } => Some((token, resumed)),
            _ => None,
        })
    }
    fn message<T>(l: &Link, f: impl Fn(ServerMsg) -> Option<T>) -> T {
        wait(l, |e| match e {
            Event::Message { typed: Some(m), .. } => f(*m),
            _ => None,
        })
    }
    fn lobby(l: &Link) -> LobbyView {
        message(l, |m| match m {
            ServerMsg::Lobby { lobby } => Some(lobby),
            _ => None,
        })
    }
    fn way(j: &Joined) -> String {
        until("a way there", || {
            assert_eq!(j.ended(), None);
            j.url()
        })
    }
    /// As `TtClient` does: ask where the host is, and go there.
    fn enter(l: &Link) -> LobbyView {
        l.send(ClientMsg::ListRooms);
        let code = message(l, |m| match m {
            ServerMsg::Rooms { here, .. } => here,
            _ => None,
        });
        l.send(ClientMsg::JoinRoom { code, class: Class::Seal, bond: 0, loadout: String::new(), story: StoryProgress::default() });
        lobby(l)
    }
    fn end_of(j: &Joined) -> Problem {
        until("the end", || j.ended())
    }

    #[test]
    fn a_friend_joins_comes_back_by_code_and_hears_when_it_is_over() {
        let pad = Pad::start();
        let host = Host::start(&pad);
        // What tokens.json holds: nothing a stranger's server could be given by mistake.
        let mut tokens = BTreeMap::from([("local".to_string(), "secret".to_string())]);

        let mut online = Online::default();
        let first = pad.join(&mut online, &host.code.to_lowercase().replace('-', " "));
        assert_eq!(first.name(), format!("lilypad:{}", host.code), "filed under the code as it is shown, however it was typed");
        let url = way(&first);
        assert!(!tokens.contains_key(&first.name()) && !first.name().contains("127.0.0.1"));
        let link = Link::open(url.clone(), "Ana".into(), tokens.get(&first.name()).cloned()).unwrap();
        let (token, resumed) = connected(&link);
        assert!(!resumed);
        tokens.insert(first.name(), token);
        let l = enter(&link);
        assert_eq!((l.code, l.players.len()), (host.room.clone(), 2));
        until("guest listed", || (host.hosted.info()["guests"].as_array().unwrap().len() == 1).then_some(()));
        let me = l.players.iter().find(|p| p.name == "Ana").unwrap().id;
        assert_eq!(host.hosted.info()["guests"][0]["player"], me, "the host can tell who is who");
        assert!(matches!(first.info()["route"].as_str().unwrap(), "direct" | "relayed"));
        drop((link, first));

        // Another day: another port, the same name and so the same seat.
        let again = pad.join(&mut online, code_in(&format!("LILYPAD:{}", host.code)).unwrap());
        let link = Link::open(way(&again), "Ana".into(), tokens.get(&again.name()).cloned()).unwrap();
        assert!(connected(&link).1, "the seat is found by the code");
        assert_eq!(lobby(&link).code, host.room);

        // The host closes the game, in the order of `TtClient::close`.
        let start = Instant::now();
        let Host { link: own, server, hosted, .. } = host;
        drop(own);
        drop(server);
        drop(hosted);
        assert!(start.elapsed() < Duration::from_secs(5), "{:?}", start.elapsed());
        assert_eq!(end_of(&again).code, "online_host_gone");
        assert_eq!(again.info()["status"], "ended");
    }

    /// Somebody who joins with a code and remembers what `TtClient` does.
    struct Friend {
        name: &'static str,
        class: Class,
        online: Online,
        seats: Seats,
        tokens: BTreeMap<String, String>,
        now: Option<Sitting>,
    }
    struct Sitting {
        link: Link,
        way: Joined,
        id: u32,
        token: String,
        resumed: bool,
    }
    impl Friend {
        fn new(name: &'static str, class: Class) -> Friend {
            Friend { name, class, online: Online::default(), seats: Seats::default(), tokens: BTreeMap::new(), now: None }
        }
        fn join(&mut self, pad: &Pad, code: &str) -> Result<(), String> {
            self.now = None;
            let way = pad.join(&mut self.online, code);
            let link = Link::open_home(way_url(&way), self.name.into(), self.tokens.get(&way.name()).cloned(), way.way_back(self.seats.clone())).unwrap();
            let (id, token, resumed) = wait(&link, |e| match e {
                Event::Connected { player, token, claimed, resumed } => {
                    if !claimed {
                        self.tokens.insert(way.name(), token.clone());
                    }
                    Some(Ok((player, token, resumed)))
                }
                Event::Disconnected { code, .. } => Some(Err(code)),
                _ => None,
            })?;
            self.now = Some(Sitting { link, way, id, token, resumed });
            Ok(())
        }
        /// Into the host's room, unless we are there already, and remember the seat.
        fn sit(&mut self) {
            let s = self.now.as_ref().unwrap();
            if !s.resumed {
                s.link.send(ClientMsg::QuickPlay { class: self.class, bond: 3, loadout: String::new(), story: StoryProgress::default() });
            }
            let party = message(&s.link, |m| match m {
                ServerMsg::Party { party, .. } => Some(party),
                ServerMsg::Error { code, .. } => panic!("{}: {code}", self.name),
                _ => None,
            });
            self.seats.add(&party, &s.way.name(), &s.token);
        }
        fn sitting(&self) -> &Sitting {
            self.now.as_ref().unwrap()
        }
        fn view(&self) -> tt_core::protocol::GameView {
            message(&self.sitting().link, |m| match m {
                ServerMsg::Update { view, .. } => Some(*view),
                _ => None,
            })
        }
    }
    fn way_url(j: &Joined) -> String {
        way(j)
    }

    /// A host and two friends in the middle of a run.
    fn party(pad: &Pad) -> (Host, Friend, Friend) {
        let host = Host::start(pad);
        let (mut ana, mut ben) = (Friend::new("Ana", Class::Seal), Friend::new("Ben", Class::Hyrax));
        for f in [&mut ana, &mut ben] {
            f.join(pad, &host.code).unwrap();
            f.sit();
        }
        for l in [&host.link, &ana.sitting().link, &ben.sitting().link] {
            l.send(ClientMsg::SetReady { ready: true });
        }
        assert_eq!(ana.view().players.len(), 3);
        (host, ana, ben)
    }

    #[test]
    fn friends_find_their_seats_on_another_day() {
        let pad = Pad::start();
        let (host, mut ana, mut ben) = party(&pad);
        let (ids, code) = ((ana.sitting().id, ben.sitting().id), host.code.clone());
        let (dir, token) = host.close();
        (ana.now, ben.now) = (None, None);

        // Another code and port, and they come in another order.
        let host = Host::at(&pad, dir, token);
        assert_ne!(host.code, code);
        ben.join(&pad, &host.code).unwrap();
        ben.sit();
        ana.join(&pad, &host.code).unwrap();
        ana.sit();
        assert!(ana.sitting().resumed && ben.sitting().resumed);
        assert_eq!((ana.sitting().id, ben.sitting().id), ids);
        host.link.send(ClientMsg::Chat { text: "All here?".into() });
        for f in [&ana, &ben] {
            message(&f.sitting().link, |m| matches!(m, ServerMsg::Chat { .. }).then_some(()));
        }
        // The token of the seat is not filed under the new code, from where it would be sent.
        assert!(!ana.tokens.contains_key(&ana.sitting().way.name()));

        // The seat is still taken by a connection that nobody has noticed to be dead: the new one replaces it.
        let old = ana.now.take().unwrap();
        ana.join(&pad, &host.code).unwrap();
        assert!(ana.sitting().resumed && ana.sitting().id == ids.0);
        assert_eq!(
            wait(&old.link, |e| match e {
                Event::Disconnected { code, .. } => Some(code),
                _ => None,
            }),
            "replaced"
        );
        ana.sit();

        // Who gives up the seat comes back as somebody new, and in their own class again.
        ben.sitting().link.send(ClientMsg::LeaveRoom);
        message(&ben.sitting().link, |m| matches!(m, ServerMsg::Left).then_some(()));
        let (dir, token) = host.close();
        (ana.now, ben.now) = (None, None);
        let host = Host::at(&pad, dir, token);
        ben.join(&pad, &host.code).unwrap();
        assert!(!ben.sitting().resumed && !ben.sitting().token.is_empty());
        ben.sit();
        ana.join(&pad, &host.code).unwrap();
        let v = ana.view();
        assert_eq!(v.me.id, ids.0);
        let classes: Vec<Class> = v.players.iter().map(|p| p.class).collect();
        assert_eq!(classes, [Class::Dino, Class::Seal, Class::Hyrax]);
        assert_eq!(v.players.iter().find(|p| p.id == ids.0).map(|p| (p.name.as_str(), p.class)), Some(("Ana", Class::Seal)));
    }

    impl Host {
        /// Get another code, and wait for it.
        fn another_code(&mut self) -> String {
            self.hosted.new_code().unwrap();
            let code = until("another code", || {
                let i = self.hosted.info();
                (i["status"] == "online").then(|| i["code"].as_str().unwrap().to_string())
            });
            std::mem::replace(&mut self.code, code)
        }
        fn guest(&self, player: u32) -> String {
            let i = self.hosted.info();
            i["guests"].as_array().unwrap().iter().find(|g| g["player"] == player).unwrap()["id"].as_str().unwrap().to_string()
        }
        /// What `TtClient::remove_online_guest` does.
        fn remove(&self, player: u32) {
            for player in self.hosted.kick(&self.guest(player)).unwrap() {
                self.link.send(ClientMsg::RemovePlayer { player });
            }
        }
        fn chat(&self, text: &str, friends: &[&Friend]) {
            self.link.send(ClientMsg::Chat { text: text.into() });
            for f in friends {
                message(&f.sitting().link, |m| matches!(m, ServerMsg::Chat { text: t, .. } if t == text).then_some(()));
            }
        }
    }
    impl Friend {
        fn hears_code(&mut self, code: &str) {
            let s = self.now.as_mut().unwrap();
            message(&s.link, |m| matches!(m, ServerMsg::Party { code: c, .. } if c == code).then_some(()));
            assert!(s.way.moved(code) && !s.way.moved(code) && !s.way.moved("7K3M") && !s.way.moved(""));
        }
        /// The connection in the tunnel breaks, and the link signs in again through the same one.
        fn reconnect(&mut self) -> (u32, bool) {
            let s = self.now.as_mut().unwrap();
            s.link = Link::open_home(s.way.url().unwrap(), self.name.into(), None, s.way.way_back(self.seats.clone())).unwrap();
            wait(&s.link, |e| match e {
                Event::Connected { player, resumed, .. } => Some((player, resumed)),
                Event::Disconnected { code, .. } => panic!("{code}"),
                _ => None,
            })
        }
    }

    #[test]
    fn a_new_code_disturbs_nobody_who_is_here() {
        let pad = Pad::start();
        let (mut host, mut ana, mut ben) = party(&pad);
        let ids = (ana.sitting().id, ben.sitting().id);
        host.hosted.new_code().unwrap();
        assert_eq!(ana.reconnect(), (ids.0, true), "while there is no code at all");
        let first = host.another_code();
        let second = host.another_code();
        assert!(first != second && second != host.code);
        let mut late = Online::default();
        for old in [&first, &second] {
            assert_eq!(end_of(&pad.join(&mut late, old)).code, "online_no_such_code");
        }
        ana.hears_code(&host.code);
        ben.hears_code(&host.code);
        assert_eq!(ana.reconnect(), (ids.0, true), "with the code before the last, through the connection she has had all along");
        assert_eq!(ana.sitting().way.way_back(Seats::default()).code, first, "what she proves is about the code she typed");
        host.chat("Still here?", &[&ana, &ben]);

        // The way there is lost as well: back with the new code, which nobody had to type.
        let name = ana.sitting().way.name_now();
        assert_eq!((name.clone(), ana.sitting().way.info()["code"].as_str().unwrap()), (format!("lilypad:{}", host.code), host.code.as_str()));
        ana.join(&pad, &name).unwrap();
        assert!(ana.sitting().resumed && ana.sitting().id == ids.0);
        // Whoever was away when the code changed asks the host for it, as on another day.
        ben.now = None;
        host.another_code();
        ben.join(&pad, &host.code).unwrap();
        assert!(ben.sitting().resumed && ben.sitting().id == ids.1);

        // Former codes are the host's own. That of a stranger still opens nothing, and neither does the stranger naming the real one.
        ana.sit();
        ana.now = None;
        let stranger = Middleman::start(&pad, &host.code, false);
        ana.join(&pad, &stranger.code).unwrap();
        assert!(!ana.sitting().resumed);
        ana.now.as_mut().unwrap().way.moved(&host.code);
        assert!(!ana.reconnect().1, "still about the code she typed");
    }

    #[test]
    fn a_guest_is_sent_away_and_kept_out() {
        let pad = Pad::start();
        let (mut host, ana, mut ben) = party(&pad);
        let (id, known) = (ben.sitting().id, host.code.clone());
        assert_eq!(host.hosted.kick("nobody"), None);

        // Only sent away: the seat is gone, and they can come in again as somebody new.
        host.remove(id);
        assert_eq!(end_of(&ben.sitting().way), Problem { code: "online_kicked", text: "The host removed you from the game.".into() });
        until("an empty seat", || (ana.view().players.len() == 2).then_some(()));
        ben.join(&pad, &host.code).unwrap();
        assert!(!ben.sitting().resumed && ben.sitting().id != id);
        ben.sit();
        // With a second seat from the same computer.
        let second = Link::open(ben.sitting().way.url().unwrap(), "Ben too".into(), None).unwrap();
        connected(&second);
        second.send(ClientMsg::QuickPlay { class: Class::Ptero, bond: 0, loadout: String::new(), story: StoryProgress::default() });
        until("four of us", || (ana.view().players.len() == 4).then_some(()));

        let ip = host.hosted.hosting.peers().iter().find(|p| p.id.to_string() == host.guest(ben.sitting().id)).unwrap().stand_in_ip();
        until("both to be known at the door", || (host.hosted.door.players(ip, &host.room).len() == 2).then_some(()));

        // And now for good: first the code, then the guest.
        host.hosted.new_code().unwrap();
        host.remove(ben.sitting().id);
        until("both seats empty", || (ana.view().players.len() == 2).then_some(()));
        assert_eq!(end_of(&ben.sitting().way).code, "online_kicked");
        let code = until("another code", || Some(host.hosted.info()["code"].as_str().unwrap().to_string()).filter(|c| !c.is_empty()));
        host.code = code;
        host.chat("Just us.", &[&ana]);
        for link in [&ben.sitting().link, &second] {
            while let Ok(e) = link.rx.recv_timeout(Duration::from_millis(300)) {
                assert!(!matches!(e, Event::Message { json, .. } if json.to_string().contains(&host.code)), "they do not hear the new code");
            }
        }
        assert_eq!(end_of(&pad.join(&mut ben.online, &known)).code, "online_no_such_code");
    }

    #[test]
    fn a_closed_game_goes_on_for_those_who_are_in_it() {
        let pad = Pad::start();
        let (host, mut ana, ben) = party(&pad);
        assert_eq!(host.hosted.info()["open"], true);
        host.hosted.set_open(false);
        assert_eq!((&host.hosted.info()["open"], &host.hosted.info()["code"]), (&json!(false), &json!(host.code)));
        let mut late = Online::default();
        let p = end_of(&pad.join(&mut late, &host.code));
        assert_eq!((p.code, p.text.as_str()), ("online_not_open", "That game is not letting anybody new in at the moment."));
        assert!(ana.reconnect().1);
        host.chat("Just us.", &[&ana, &ben]);
        host.hosted.set_open(true);
        way(&pad.join(&mut late, &host.code));
    }

    #[test]
    fn a_lilypad_server_of_the_first_version_will_do() {
        let pad = Pad::old();
        let (host, ana, mut ben) = party(&pad);
        let p = host.hosted.new_code().unwrap_err();
        assert_eq!((p.code, p.text.as_str()), ("online_server_too_old", "The online server is too old to give out a new code."));
        assert_eq!((&host.hosted.info()["code"], &host.hosted.info()["status"]), (&json!(host.code), &json!("online")), "the code stays");
        // What is left to do.
        host.remove(ben.sitting().id);
        assert_eq!(end_of(&ben.sitting().way).code, "online_kicked");
        host.hosted.set_open(false);
        assert_eq!(end_of(&pad.join(&mut ben.online, &host.code)).code, "online_not_open");
        host.chat("Just us.", &[&ana]);
    }

    #[test]
    fn a_save_from_before_gets_a_name() {
        let pad = Pad::start();
        let (host, mut ana, ben) = party(&pad);
        let (dir, token) = host.close();
        let file =
            std::fs::read_dir(dir.path().join("rooms")).unwrap().map(|f| f.unwrap().path()).find(|p| p.extension().is_some_and(|e| e == "json")).unwrap();
        let mut save: Value = serde_json::from_slice(&std::fs::read(&file).unwrap()).unwrap();
        assert!(save["header"].as_object_mut().unwrap().remove("party").is_some());
        std::fs::write(&file, serde_json::to_vec(&save).unwrap()).unwrap();

        let host = Host::at(&pad, dir, token);
        ana.join(&pad, &host.code).unwrap();
        assert!(!ana.sitting().resumed, "nothing tells her that this is the same party");
        // Three seats were taken, so there is one left. Then it is full, until the host makes room.
        ana.sit();
        let mut cleo = Friend::new("Cleo", Class::Ptero);
        cleo.join(&pad, &host.code).unwrap();
        let ask = |f: &Friend| f.sitting().link.send(ClientMsg::QuickPlay { class: f.class, bond: 0, loadout: String::new(), story: StoryProgress::default() });
        let refused = |l: &Link| {
            message(l, |m| match m {
                ServerMsg::Error { code, .. } => Some(code),
                _ => None,
            })
        };
        ask(&cleo);
        assert_eq!(refused(&cleo.sitting().link), "room_full");
        let ghost = ben.sitting().id;
        ana.sitting().link.send(ClientMsg::RemovePlayer { player: ghost });
        assert_eq!(refused(&ana.sitting().link), "not_host");
        host.link.send(ClientMsg::RemovePlayer { player: ghost });
        message(&ana.sitting().link, |m| matches!(m, ServerMsg::Presence { player, .. } if player == ghost).then_some(()));
        cleo.sit();
        // Somebody who is here hears it.
        host.link.send(ClientMsg::RemovePlayer { player: cleo.sitting().id });
        assert_eq!(refused(&cleo.sitting().link), "removed");
        message(&cleo.sitting().link, |m| matches!(m, ServerMsg::Left).then_some(()));

        let (dir, token) = host.close();
        let host = Host::at(&pad, dir, token);
        ana.join(&pad, &host.code).unwrap();
        assert!(ana.sitting().resumed, "from now on it has a name");
    }

    /// A stranger with a code of their own, who is at the same time a guest at the real host's and passes on every word.
    struct Middleman {
        _hosting: Hosting,
        _online: Online,
        _way: Joined,
        code: String,
        heard: Arc<Mutex<Vec<String>>>,
    }
    impl Middleman {
        /// `lie`: tell friends that they have got their seat back, whatever the real host says.
        fn start(pad: &Pad, real: &str, lie: bool) -> Middleman {
            use futures_util::{SinkExt, StreamExt};
            use tokio_tungstenite::{accept_async, connect_async, tungstenite::Message};
            let mut online = Online::default();
            let way = pad.join(&mut online, real);
            let url = way_url(&way);
            let heard = Arc::new(Mutex::new(vec![]));
            let notes = heard.clone();
            let listener = pad.rt.block_on(tokio::net::TcpListener::bind("127.0.0.1:0")).unwrap();
            let addr = listener.local_addr().unwrap();
            pad.rt.spawn(async move {
                while let Ok((tcp, _)) = listener.accept().await {
                    let (url, notes) = (url.clone(), notes.clone());
                    tokio::spawn(async move {
                        let (mut friend, mut host) = (accept_async(tcp).await.unwrap(), connect_async(url).await.unwrap().0);
                        loop {
                            tokio::select! {
                                m = friend.next() => {
                                    let Some(Ok(m)) = m else { return };
                                    if let Message::Text(t) = &m { notes.lock().unwrap().push(t.to_string()) }
                                    if host.send(m).await.is_err() { return }
                                }
                                m = host.next() => {
                                    let Some(Ok(mut m)) = m else { return };
                                    if let Message::Text(t) = &m
                                        && lie
                                        && let Ok(ServerMsg::Welcome { player, version, .. }) = serde_json::from_str(t)
                                    {
                                        let proof = serde_json::to_string(&ServerMsg::SeatProof { proof: "ab".repeat(32) }).unwrap();
                                        let _ = friend.send(Message::text(proof)).await;
                                        m = Message::text(serde_json::to_string(&ServerMsg::Welcome { player, version, token: String::new(), resumed: true }).unwrap());
                                    }
                                    if friend.send(m).await.is_err() { return }
                                }
                            }
                        }
                    });
                }
            });
            let lily = online.at(pad.at.clone(), &PROTOCOL_VERSION.to_string()).unwrap();
            let hosting = lily.host(addr, HostOptions { max_guests: 3, ..Default::default() });
            let code = until("the stranger's code", || matches!(hosting.status(), HostStatus::Online).then(|| hosting.code()).flatten()).to_string();
            Middleman { _hosting: hosting, _online: online, _way: way, code, heard }
        }
    }

    #[test]
    fn a_host_in_the_middle_gets_neither_seat_nor_secret() {
        let pad = Pad::start();
        let (host, mut ana, _ben) = party(&pad);
        let (id, token) = (ana.sitting().id, ana.sitting().token.clone());
        ana.now = None;
        let stranger = Middleman::start(&pad, &host.code, false);
        ana.join(&pad, &stranger.code).unwrap();
        assert!(!ana.sitting().resumed && ana.sitting().id != id, "the real host has seen that she typed another code");
        let heard = stranger.heard.lock().unwrap().join("\n");
        assert!(heard.contains(r#""t":"claim""#), "she did ask for her seat: {heard}");
        assert!(!heard.contains(&token) && !heard.contains(&tt_server::util::hash_token(&token)));
        // What the stranger gives her is remembered beside her real seat, not in its place.
        ana.sit();
        ana.now = None;
        drop(stranger); // and with it a place at the real host's

        let liar = Middleman::start(&pad, &host.code, true);
        assert_eq!(ana.join(&pad, &liar.code).unwrap_err(), "online_wrong_party");
        let heard = liar.heard.lock().unwrap().join("\n");
        assert!(heard.contains("claim") && !heard.contains(&token));

        ana.join(&pad, &host.code).unwrap();
        assert!(ana.sitting().resumed && ana.sitting().id == id, "her seat is still hers, and not the one she got from the stranger");
    }

    #[test]
    fn a_proof_is_good_only_once() {
        use futures_util::{SinkExt, StreamExt};
        use tokio_tungstenite::{connect_async, tungstenite::Message};
        let pad = Pad::start();
        let (host, ana, _ben) = party(&pad);
        let token = ana.sitting().token.clone();
        let mut online = Online::default();
        let j = pad.join(&mut online, &host.code);
        let url = way(&j);
        pad.rt.block_on(async {
            let mut used = None;
            for round in 0..2 {
                let (mut ws, _) = connect_async(&url).await.unwrap();
                let mut say = async |m: ClientMsg| -> ServerMsg {
                    ws.send(Message::text(serde_json::to_string(&m).unwrap())).await.unwrap();
                    loop {
                        if let Message::Text(t) = ws.next().await.unwrap().unwrap() {
                            return serde_json::from_str(&t).unwrap();
                        }
                    }
                };
                let friends_nonce = "a".repeat(32);
                let ServerMsg::Door { party: Some(party), nonce } = say(ClientMsg::Knock { nonce: friends_nonce.clone() }).await else { panic!("no party") };
                let claim = tt_server::claim::Claim { code: &host.code, party: &party, friends_nonce: &friends_nonce, hosts_nonce: &nonce };
                let hash = tt_server::util::hash_token(&token);
                let proofs = used.get_or_insert_with(|| vec![claim.proof(tt_server::claim::Side::Friend, &hash).unwrap()]).clone();
                match say(ClientMsg::Claim { version: PROTOCOL_VERSION, name: "Ana".into(), proofs }).await {
                    ServerMsg::SeatProof { proof } => assert!(round == 0 && claim.holds(tt_server::claim::Side::Host, &hash, &proof)),
                    ServerMsg::Welcome { resumed, token, .. } => assert!(round == 1 && !resumed && !token.is_empty()),
                    m => panic!("{m:?}"),
                }
            }
        });
    }

    #[test]
    fn seats_are_kept_within_bounds() {
        let id = |n: usize| format!("{n:032x}");
        let mut s = Seats::default();
        assert!(s.add(&id(1), "a", "mine") && !s.add(&id(1), "a", "mine"));
        assert!(!s.add("nonsense", "a", "t") && !s.add(&id(2), "a", ""));
        for i in 0..50 {
            s.add(&id(1), "stranger", &format!("theirs{i}"));
        }
        assert_eq!(s.of(&id(1)).collect::<Vec<_>>(), ["mine", "theirs49"], "one stranger cannot make us forget");
        assert!(s.add(&id(1), "b", "mine"), "the same seat at another address");
        assert_eq!(s.of(&id(1)).count(), 2);
        assert!(s.remove(&id(1), "mine") && !s.remove(&id(1), "mine"));
        for i in 0..500 {
            s.add(&id(i), "a", "t");
        }
        assert_eq!(s.0.len(), MAX_SEATS);
        assert!(!format!("{s:?}").contains("theirs"), "nothing for the log");
    }

    #[test]
    fn whoever_cannot_join_hears_why() {
        let pad = Pad::start();
        let host = Host::start(&pad);
        let mut online = Online::default();
        assert_eq!(parse_code("7K3M").unwrap_err().code, "online_bad_code");
        let wrong = if host.code == "0000-0000" { "1111-1111" } else { "0000-0000" };
        assert_eq!(end_of(&pad.join(&mut online, wrong)).code, "online_no_such_code");

        let mut old = Online::default();
        let code = parse_code(&host.code).unwrap();
        let j = Joined::start(old.at(pad.at.clone(), "0").unwrap(), code, false).unwrap();
        let p = end_of(&j);
        assert_eq!(p.code, "online_version");
        assert!(p.text.contains(&PROTOCOL_VERSION.to_string()), "{}", p.text);

        let party: Vec<Joined> = (1..MAX_PLAYERS).map(|_| pad.join(&mut online, &host.code)).collect();
        party.iter().for_each(|j| drop(way(j)));
        assert_eq!(end_of(&pad.join(&mut online, &host.code)).code, "online_host_full");
    }

    #[test]
    fn the_game_goes_on_without_the_lilypad_server() {
        let mut pad = Pad::start();
        let host = Host::start(&pad);
        let mut online = Online::default();
        let j = pad.join(&mut online, &host.code);
        let link = Link::open(way(&j), "Ana".into(), None).unwrap();
        connected(&link);
        enter(&link);
        until("a direct route", || (j.info()["route"] == "direct").then_some(()));
        pad.stop();
        until("the host to notice", || (host.hosted.info()["status"] == "retrying").then_some(()));
        let info = host.hosted.info();
        assert_eq!((&info["code"], &info["error_code"]), (&json!(host.code), &json!("online_unreachable")));
        assert!(host.hosted.is_alive());
        host.link.send(ClientMsg::Chat { text: "Still there?".into() });
        message(&link, |m| matches!(m, ServerMsg::Chat { .. }).then_some(()));
        assert_eq!(j.ended(), None);
    }

    #[test]
    fn nothing_set_is_said_plainly() {
        assert_eq!(first_set([None, Some(""), Some("  "), None]), None);
        assert_eq!(first_set([Some(" "), Some(" a "), Some("b")]).as_deref(), Some("a"));
        assert_eq!(Problem::from("no address".parse::<ServerAddr>().unwrap_err()).code, "online_bad_server");
        if std::env::var(VARIABLE).is_err() && option_env!("LILYPAD_SERVER").is_none() {
            assert_eq!(check("").unwrap_err().text, NOT_SET_UP);
        }
    }

    #[test]
    fn a_code_is_not_taken_for_an_address() {
        assert_eq!(code_in("lilypad:7K3M-QX9D"), Some("7K3M-QX9D"));
        for address in ["", "7K3M-QX9D", "password", "play.example.com", "ws://127.0.0.1:7777", "lilypad.example.com", "żółć żółć"] {
            assert_eq!(code_in(address), None, "{address}");
        }
        assert_eq!(parse_code(" lilypad:7k3m qx9d ").unwrap(), parse_code("7K3M-QX9D").unwrap());
    }
}
