//! Playing with friends anywhere, with a code instead of an address, through Lilypad.
//! Knows nothing about Godot, so it is tested on its own.
//!
//! Whoever joins is connected to a port on their own computer, but the server behind it is somebody else's. That address
//! is different every time and means nothing to anybody: it must not be shown, saved or used as a name for the server.
use lilypad::{Code, Error, HostId, HostOptions, HostStatus, Hosting, JoinOptions, JoinStatus, Joining, Lilypad, Peer, Route, ServerAddr};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    io,
    path::PathBuf,
    sync::{Arc, Mutex, MutexGuard, OnceLock, PoisonError, Weak},
    time::Duration,
};
use tt_core::protocol::{MAX_PLAYERS, PROTOCOL_VERSION};
use tt_server::{Embedded, GuestDoor, Who, claim};

/// How Lilypad tells games apart. Never to be changed.
const GAME: &str = "tusk-and-tide";
/// Connections that Lilypad lets in, seated or not. Twice as many as there are seats: one that broke off without a word counts for half a
/// minute more, and whoever wants to come back must not find it in the way. How many may play is up to the room.
const MAX_GUESTS: usize = 2 * (MAX_PLAYERS - 1);
/// Environment variable at run time, and at build time for the server that comes with a release.
const VARIABLE: &str = "LILYPAD_SERVER";
/// What a game joined by code is called wherever an address of a server is expected, as in `lilypad:7K3M-QX9D`. What we keep for its
/// server is filed under the host's public key instead, which nobody else can have.
const SCHEME: &str = "lilypad:";
const NEEDS_UPDATE: &str = "Your friend's game is newer than yours. Update your game to join.";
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
            Error::NotUsed => "online_not_used",
            Error::TimedOut => "online_timeout",
            Error::CodeIsPermanent => "online_code_permanent",
            Error::ServerTooOld => "online_server_too_old",
            Error::ServerCannotHide => "online_server_cannot_hide",
            _ => "online_failed",
        };
        let text = match &e {
            // Our versions are numbers. Lilypad puts words there when ours is too old for this host, whatever its number.
            Error::VersionMismatch { host } if host.parse::<u32>().is_err() => NEEDS_UPDATE.into(),
            e => e.to_string(),
        };
        Problem { code, text }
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
    /// Lilypad keeps this library in memory from here on, so never call it in the editor: it could not load a new build any more.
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
    hosting: Arc<Hosting>, // nobody else keeps it
    door: GuestDoor,
    room: String,
    relay_only: bool,
}

impl Hosted {
    /// `relay_only`: nobody gets to see anybody's internet address. Lilypad tells the guests' games to do their part, and gives
    /// no code if its server is too old for that.
    pub fn open(server: &Embedded, lily: &Lilypad, relay_only: bool) -> io::Result<Hosted> {
        let peers = lily.peers();
        let who: Who = Arc::new(move |from| peers.get(from).map(|p| p.stand_in_ip()));
        let us: Arc<OnceLock<Weak<Hosting>>> = Arc::default();
        let host = us.clone();
        let door = server.open_guests(who, Arc::new(move || Some(*host.get()?.upgrade()?.host_id()?.as_bytes())))?;
        let hosting = Arc::new(lily.host(door.addr(), HostOptions { max_guests: MAX_GUESTS, relay_only, ..Default::default() }));
        let _ = us.set(Arc::downgrade(&hosting));
        Ok(Hosted { hosting, door, room: String::new(), relay_only })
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

    /// `{status, code, open, error, error_code, guests: [{id, player, route, ping}], max_guests, relay_only}`
    pub fn info(&self) -> Value {
        let (status, problem) = match self.hosting.status() {
            HostStatus::Starting => ("starting", None),
            HostStatus::Online => ("online", None),
            HostStatus::Retrying(e) => ("retrying", Some(Problem::from(e))),
            HostStatus::Failed(e) => ("failed", Some(Problem::from(e))),
        };
        // Of no use to anybody once hosting has failed.
        let code = self.hosting.code().filter(|_| status != "failed").map_or(String::new(), |code| code.to_string());
        let guests: Vec<Value> = self.hosting.peers().iter().map(|p| self.guest(p)).collect();
        self.door.known_as(&code);
        let (error_code, error) = problem.map_or(("", String::new()), |p| (p.code, p.text));
        json!({ "status": status, "code": code, "open": self.hosting.is_open(), "error": error, "error_code": error_code, "guests": guests, "max_guests": MAX_PLAYERS - 1, "relay_only": self.relay_only })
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
    /// The one that leads there now: as it was typed, or what the host has told us since.
    code: Code,
    hide: bool,
    joining: Joining,
}

impl Joined {
    /// `hide`: our own wish to keep our internet address from the host. If the host hides everybody, so does this side in any case.
    pub fn start(lily: &Lilypad, code: Code, hide: bool) -> Result<Joined, Problem> {
        Ok(Joined { code, hide, joining: lily.join(&code.to_string(), JoinOptions { relay_only: hide })? })
    }
    /// What `connect_to` takes to come back.
    pub fn name(&self) -> String {
        format!("{SCHEME}{}", self.code)
    }
    /// The host says that the game has this code now. True if that is news. Nothing hangs on whether it is true: the code is only for
    /// joining anew, and whom that leads to shows then.
    pub fn moved(&mut self, code: &str) -> bool {
        let Ok(c) = parse_code(code) else { return false };
        std::mem::replace(&mut self.code, c) != c
    }
    /// Where to connect to and who is there, once there is a way. The address is for the link and nobody else.
    pub fn way(&self) -> Option<(String, HostId)> {
        // It is one host for as long as this lives.
        self.joining.url().zip(self.joining.host_id())
    }
    /// It is over, and trying the same way again is pointless.
    pub fn ended(&self) -> Option<Problem> {
        match self.joining.status() {
            JoinStatus::Ended(e) => Some(e.into()),
            _ => None,
        }
    }
    /// `{status, code, route, ping, relay_only, hide}`. `relay_only`: the host hides everybody, which is known once the Lilypad server
    /// has answered. `hide` is our own wish.
    pub fn info(&self) -> Value {
        let (status, r, ping) = match self.joining.status() {
            JoinStatus::Connecting => ("connecting", "", 0),
            JoinStatus::Connected { route: r, ping, .. } => ("connected", route(r), millis(ping)),
            JoinStatus::Ended(_) => ("ended", "", 0),
        };
        json!({ "status": status, "code": self.code.to_string(), "route": r, "ping": ping, "relay_only": self.joining.relay_only() == Some(true), "hide": self.hide })
    }
}

/// So many parties are remembered.
const MAX_KEYS: usize = 200;
/// Parties that one server may name before we stop listening. A host goes from one to the next now and then.
const MAX_PARTIES: usize = 8;

/// Our private keys for the parties we have a seat in, by the lasting name of the party: a game at a friend's home has another code every
/// time. They are never sent to anybody, see `tt_server::claim`.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Keys(Vec<PartyKey>); // the one used last at the end

#[derive(Clone, PartialEq, Serialize, Deserialize)]
struct PartyKey {
    party: String,
    key: String,
}
impl std::fmt::Debug for PartyKey {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        f.write_str("PartyKey(..)")
    }
}

impl Keys {
    pub fn of(&self, party: &str) -> Option<&str> {
        self.0.iter().find(|k| k.party == party).map(|k| k.key.as_str())
    }
    fn put(&mut self, party: &str, key: &str) {
        self.0.retain(|k| k.party != party);
        self.0.push(PartyKey { party: party.into(), key: key.into() });
        self.0.drain(..self.0.len().saturating_sub(MAX_KEYS));
    }
    /// What can be read of them, and whether that is all.
    fn read(bytes: &[u8]) -> (Keys, bool) {
        let Ok(all) = serde_json::from_slice::<Vec<Value>>(bytes) else { return (Keys::default(), false) };
        let n = all.len();
        let mut keys: Vec<PartyKey> = all.into_iter().filter_map(|k| serde_json::from_value(k).ok()).collect();
        keys.retain(|k| claim::is_key(&k.party) && claim::is_key(&k.key));
        let sound = keys.len() == n;
        (Keys(keys), sound)
    }
}

/// The keys as we use them, and the file they are kept in. The link has a share in them, so that it can always come back.
pub struct KeyFile {
    path: PathBuf,
    keys: Arc<Mutex<Keys>>,
    /// The parties that the present server has named.
    named: Vec<String>,
}

impl KeyFile {
    pub fn at(path: PathBuf) -> KeyFile {
        KeyFile { path, keys: Arc::default(), named: vec![] }
    }
    /// Another server from now on.
    pub fn next_server(&mut self) {
        self.named.clear();
    }
    /// For a new link: whatever is in the file by now.
    pub fn share(&self) -> Arc<Mutex<Keys>> {
        if let Err(e) = self.merge(|_| {}) {
            tell(&e);
        }
        self.keys.clone()
    }
    /// We have a seat in this party: our public key for it, for the server. `None` if that cannot be a party, or this server has named too many.
    pub fn seated(&mut self, party: &str) -> Option<String> {
        if !claim::is_key(party) || !self.named.iter().any(|p| p == party) && self.named.len() >= MAX_PARTIES {
            return None;
        }
        if !self.named.iter().any(|p| p == party) {
            self.named.push(party.into());
        }
        let touch = |keys: &mut Keys| {
            let key = keys.of(party).map_or_else(claim::new_key, String::from);
            keys.put(party, &key);
        };
        // Without the file they are good for as long as the game runs.
        if let Err(e) = self.merge(touch) {
            tell(&e);
            touch(&mut lock(&self.keys));
        }
        claim::public(lock(&self.keys).of(party)?)
    }

    /// The file is the truth, as another copy of the game may use it as well; beside it counts what has not got there. It is only written if
    /// it could be read: otherwise all the other keys in it would be lost.
    fn merge(&self, change: impl Fn(&mut Keys)) -> io::Result<()> {
        let mut file = match std::fs::read(&self.path) {
            Ok(bytes) => {
                let (keys, sound) = Keys::read(&bytes);
                if !sound {
                    // What a later version or an accident has left there is not ours to throw away.
                    std::fs::copy(&self.path, self.path.with_extension("json.bad"))?;
                }
                keys
            }
            Err(e) if e.kind() == io::ErrorKind::NotFound => Keys::default(),
            Err(e) => return Err(e),
        };
        let before = file.clone();
        let mut ours = lock(&self.keys);
        for k in &ours.0 {
            if file.of(&k.party).is_none() {
                file.put(&k.party, &k.key);
            }
        }
        change(&mut file);
        if file != before {
            if let Some(dir) = self.path.parent() {
                std::fs::create_dir_all(dir)?;
            }
            tt_server::write_atomic(&self.path, &serde_json::to_vec(&file.0)?)?;
        }
        *ours = file;
        Ok(())
    }
}
fn tell(e: &io::Error) {
    #[cfg(not(test))]
    godot::global::godot_warn!("the seats in friends' games: {e}");
    #[cfg(test)]
    eprintln!("{e}");
}
fn lock<T>(m: &Mutex<T>) -> MutexGuard<'_, T> {
    m.lock().unwrap_or_else(PoisonError::into_inner)
}

/// What the link needs to find an old seat in a game joined with a code.
pub struct Return {
    /// Whom we are connected to: see `Claim::host`.
    pub host: claim::HostId,
    pub keys: Arc<Mutex<Keys>>,
    /// The party we have been in on this way to the host.
    pub party: Option<String>,
}

impl Return {
    pub fn to(host: HostId, keys: Arc<Mutex<Keys>>) -> Return {
        Return { host: *host.as_bytes(), keys, party: None }
    }
}
/// What the token for a host is filed under.
pub fn file_name(host: HostId) -> String {
    format!("{SCHEME}{host}")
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
    use std::{collections::BTreeMap, time::Instant};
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
            Host::open(pad, dir, token, false)
        }
        fn relay_only(pad: &Pad) -> Host {
            Host::open(pad, Arc::new(tempfile::tempdir().unwrap()), None, true)
        }
        fn open(pad: &Pad, dir: Arc<tempfile::TempDir>, token: Option<String>, relay_only: bool) -> Host {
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
            let mut hosted = Hosted::open(&server, online.at(pad.at.clone(), &PROTOCOL_VERSION.to_string()).unwrap(), relay_only).unwrap();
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
    fn there(j: &Joined) -> (String, HostId) {
        until("a way there", || {
            assert_eq!(j.ended(), None);
            j.way()
        })
    }
    fn way(j: &Joined) -> String {
        there(j).0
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
        assert_eq!(first.name(), format!("lilypad:{}", host.code), "called by the code as it is shown, however it was typed");
        let (url, id) = there(&first);
        let name = file_name(id);
        assert!(!tokens.contains_key(&name) && !name.contains("127.0.0.1") && !name.contains(&host.code));
        let link = Link::open(url, "Ana".into(), tokens.get(&name).cloned()).unwrap();
        let (token, resumed) = connected(&link);
        assert!(!resumed);
        tokens.insert(name, token);
        let l = enter(&link);
        assert_eq!((l.code, l.players.len()), (host.room.clone(), 2));
        until("guest listed", || (host.hosted.info()["guests"].as_array().unwrap().len() == 1).then_some(()));
        let me = l.players.iter().find(|p| p.name == "Ana").unwrap().id;
        assert_eq!(host.hosted.info()["guests"][0]["player"], me, "the host can tell who is who");
        assert!(matches!(first.info()["route"].as_str().unwrap(), "direct" | "relayed"));
        drop((link, first));

        // Later: another port, the same host and so the same seat.
        let again = pad.join(&mut online, code_in(&format!("LILYPAD:{}", host.code)).unwrap());
        let (url, id) = there(&again);
        let link = Link::open(url, "Ana".into(), tokens.get(&file_name(id)).cloned()).unwrap();
        assert!(connected(&link).1, "the seat is found by the host");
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
        keys: KeyFile,
        _dir: tempfile::TempDir,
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
            let dir = tempfile::tempdir().unwrap();
            Friend { name, class, online: Online::default(), keys: KeyFile::at(dir.path().join("seats.json")), _dir: dir, tokens: BTreeMap::new(), now: None }
        }
        fn join(&mut self, pad: &Pad, code: &str) -> Result<(), String> {
            self.now = None;
            let way = pad.join(&mut self.online, code);
            let (url, host) = there(&way);
            let file = file_name(host);
            let link = Link::open_home(url, self.name.into(), self.tokens.get(&file).cloned(), Return::to(host, self.keys.share())).unwrap();
            let (id, token, resumed) = wait(&link, |e| match e {
                Event::Connected { player, token, resumed } => {
                    if !token.is_empty() {
                        self.tokens.insert(file.clone(), token.clone());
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
            let key = self.keys.seated(&party).unwrap();
            s.link.send(ClientMsg::SeatKey { key });
            // Until it has been heard.
            s.link.send(ClientMsg::ListRooms);
            message(&s.link, |m| matches!(m, ServerMsg::Rooms { .. }).then_some(()));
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
        // The token of the seat is not filed under the new host, from where it would be sent.
        assert!(!ana.tokens.contains_key(&file_name(there(&ana.sitting().way).1)));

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
            let (url, host) = s.way.way().unwrap();
            s.link = Link::open_home(url, self.name.into(), None, Return::to(host, self.keys.share())).unwrap();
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
        assert_eq!(ana.reconnect(), (ids.0, true), "through the connection she has had all along");
        host.chat("Still here?", &[&ana, &ben]);

        // The way there is lost as well: back with the new code, which nobody had to type.
        let name = ana.sitting().way.name();
        assert_eq!((name.clone(), ana.sitting().way.info()["code"].as_str().unwrap()), (format!("lilypad:{}", host.code), host.code.as_str()));
        ana.join(&pad, &name).unwrap();
        assert!(ana.sitting().resumed && ana.sitting().id == ids.0);
        // Whoever was away when the code changed asks the host for it, as on another day.
        ben.now = None;
        host.another_code();
        ben.join(&pad, &host.code).unwrap();
        assert!(ben.sitting().resumed && ben.sitting().id == ids.1);
    }

    #[test]
    fn neither_a_save_nor_a_token_opens_a_seat() {
        let pad = Pad::start();
        let (host, mut ana, _ben) = party(&pad);
        let (id, token) = (ana.sitting().id, ana.sitting().token.clone());
        // Somebody may have read it when she was here over the network, or have the address that her friend had there.
        let thief = Link::open(way(&ana.sitting().way), "Ana".into(), Some(token.clone())).unwrap();
        assert!(!connected(&thief).1, "a token opens nothing for guests");
        let key = lock(&ana.keys.keys).of(&ana.keys.named[0]).unwrap().to_string();
        let (dir, own) = host.close();
        ana.now = None;
        let files = std::fs::read_dir(dir.path().join("rooms")).unwrap().map(|f| f.unwrap().path());
        let file = files.into_iter().find(|p| p.extension().is_some_and(|e| e == "json")).unwrap();
        let save = std::fs::read_to_string(&file).unwrap();
        assert!(!save.contains(&token) && !save.contains(&key) && save.contains(&claim::public(&key).unwrap()));

        // With everything that the save says about her.
        let host = Host::at(&pad, dir, own);
        let header = serde_json::from_str::<Value>(&save).unwrap()["header"].clone();
        let seat = header["seats"].as_array().unwrap().iter().find(|s| s["id"] == id).unwrap().clone();
        for secret in ["key", "token_hash"] {
            let mut ben = Friend::new("Not Ana", Class::Seal);
            let party = claim::public(header["party_key"].as_str().unwrap()).unwrap();
            lock(&ben.keys.keys).put(&party, seat[secret].as_str().unwrap());
            ben.keys.merge(|_| {}).unwrap();
            ben.join(&pad, &host.code).unwrap();
            assert!(!ben.sitting().resumed, "{secret}");
            // Nor by saying whose seat it is.
            let j = &ben.sitting().way;
            let wrong = pad.claim(j, there(j).1.as_bytes(), &claim::new_key(), seat["key"].as_str()).unwrap_err();
            assert_eq!(wrong, "online_wrong_party");
        }
        ana.join(&pad, &host.code).unwrap();
        assert!(ana.sitting().resumed && ana.sitting().id == id);
    }

    #[test]
    fn a_seat_is_found_in_a_room_that_the_host_has_left() {
        let pad = Pad::start();
        let (host, mut ana, _ben) = party(&pad);
        let id = ana.sitting().id;
        let (dir, token) = host.close();
        ana.now = None;
        let mut host = Host::at(&pad, dir, token);
        ana.join(&pad, &host.code).unwrap();
        ana.sit();
        // From here on she has nothing but her key.
        let (class, loadout, story, mode) = (Class::Dino, String::new(), StoryProgress::default(), tt_core::protocol::Mode::Standard);
        host.link.send(ClientMsg::CreateRoom {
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
        let room = lobby(&host.link).code;
        assert_ne!(room, host.room);
        host.hosted.lead_to(&room);
        // It is the link itself that reconnects.
        let (id_now, resumed) = {
            let s = ana.now.as_mut().unwrap();
            let (url, host) = s.way.way().unwrap();
            let mut back = Return::to(host, ana.keys.share());
            back.party = Some(ana.keys.named[0].clone());
            s.link = Link::open_home(url, "Ana".into(), None, back).unwrap();
            wait(&s.link, |e| if let Event::Connected { player, resumed, .. } = e { Some((player, resumed)) } else { None })
        };
        assert_eq!((id_now, resumed), (id, true));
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
        let second = Link::open(way(&ben.sitting().way), "Ben too".into(), None).unwrap();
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
        assert!(save["header"].as_object_mut().unwrap().remove("party_key").is_some());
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
        /// `lie`: tell friends that this is the party with that name, whatever the real host says.
        fn start(pad: &Pad, real: &str, lie: Option<String>) -> Middleman {
            use futures_util::{SinkExt, StreamExt};
            use tokio_tungstenite::{accept_async, connect_async, tungstenite::Message};
            let mut online = Online::default();
            let way = pad.join(&mut online, real);
            let url = self::way(&way);
            let heard = Arc::new(Mutex::new(vec![]));
            let notes = heard.clone();
            let listener = pad.rt.block_on(tokio::net::TcpListener::bind("127.0.0.1:0")).unwrap();
            let addr = listener.local_addr().unwrap();
            pad.rt.spawn(async move {
                while let Ok((tcp, _)) = listener.accept().await {
                    let (url, notes, lie) = (url.clone(), notes.clone(), lie.clone());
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
                                        && let Some(party) = &lie
                                        && let Ok(ServerMsg::Door { nonce, .. }) = serde_json::from_str(t)
                                    {
                                        m = Message::text(serde_json::to_string(&ServerMsg::Door { party: Some(party.clone()), nonce, proof: "ab".repeat(64) }).unwrap());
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
        let stranger = Middleman::start(&pad, &host.code, None);
        assert_eq!(ana.join(&pad, &stranger.code).unwrap_err(), "online_wrong_party");
        let heard = stranger.heard.lock().unwrap().join("\n");
        assert!(heard.contains("knock") && !heard.contains("claim") && !heard.contains("hello") && !heard.contains(&token), "{heard}");
        drop(stranger); // and with it a place at the real host's

        let liar = Middleman::start(&pad, &host.code, Some(ana.keys.named[0].clone()));
        assert_eq!(ana.join(&pad, &liar.code).unwrap_err(), "online_wrong_party");
        let heard = liar.heard.lock().unwrap().join("\n");
        assert!(!heard.contains("claim") && !heard.contains("hello") && !heard.contains(&token));

        ana.join(&pad, &host.code).unwrap();
        assert!(ana.sitting().resumed && ana.sitting().id == id, "her seat is still hers");
    }

    impl Pad {
        /// Come in with a proof about `host`, without looking at the host's own. `whose`: the public key it is said to be of, if another.
        fn claim(&self, j: &Joined, host: &claim::HostId, private: &str, whose: Option<&str>) -> Result<(u32, bool), String> {
            self.claims(&way(j), host, private, whose, 1).remove(0)
        }
        /// The same proof so many times, on a connection each.
        fn claims(&self, url: &str, host: &claim::HostId, private: &str, whose: Option<&str>, times: usize) -> Vec<Result<(u32, bool), String>> {
            use futures_util::{SinkExt, StreamExt};
            use tokio_tungstenite::{connect_async, tungstenite::Message};
            let (key, mut used) = (whose.map_or_else(|| claim::public(private).unwrap(), String::from), None);
            let mut once = async || {
                let (mut ws, _) = connect_async(url).await.unwrap();
                let mut say = async |m: Option<ClientMsg>| -> Option<ServerMsg> {
                    if let Some(m) = m {
                        ws.send(Message::text(serde_json::to_string(&m).unwrap())).await.unwrap();
                    }
                    while let Some(Ok(m)) = ws.next().await {
                        if let Message::Text(t) = m {
                            return Some(serde_json::from_str(&t).unwrap());
                        }
                    }
                    None
                };
                let friends_nonce = "a".repeat(32);
                let Some(ServerMsg::Door { party, nonce, .. }) = say(Some(ClientMsg::Knock { nonce: friends_nonce.clone(), party: None })).await else {
                    panic!("no answer")
                };
                let party = party.unwrap_or_else(|| "0".repeat(64));
                let claim = claim::Claim { host, party: &party, friends_nonce: &friends_nonce, hosts_nonce: &nonce };
                let proof = used.get_or_insert_with(|| claim.sign(claim::Side::Friend, private).unwrap()).clone();
                match say(Some(ClientMsg::Claim { version: PROTOCOL_VERSION, name: "Ana".into(), key: key.clone(), proof, token: None })).await {
                    Some(ServerMsg::Welcome { player, resumed, .. }) => Ok((player, resumed)),
                    Some(ServerMsg::Error { code, .. }) => {
                        assert!(say(None).await.is_none(), "and that is the end");
                        Err(code)
                    }
                    m => panic!("{m:?}"),
                }
            };
            self.rt.block_on(async {
                let mut all = vec![];
                for _ in 0..times {
                    all.push(once().await);
                }
                all
            })
        }
    }
    impl Friend {
        fn key(&self) -> String {
            lock(&self.keys.keys).of(&self.keys.named[0]).unwrap().to_string()
        }
    }
    fn wrong<T>() -> Result<T, String> {
        Err("online_wrong_party".into())
    }

    /// The attack itself, with three Lilypads and nothing made up.
    #[test]
    fn somebody_in_between_gets_nothing() {
        let pad = Pad::start();
        let (host, mut ana, ben) = party(&pad);
        let (id, last) = (ana.sitting().id, ben.sitting().id);
        ana.now = None;

        let mut b = Online::default();
        let inside = pad.join(&mut b, &host.code);
        let target = way(&inside).trim_start_matches("ws://").trim_end_matches('/').parse().unwrap();
        let posing = b.at(pad.at.clone(), &PROTOCOL_VERSION.to_string()).unwrap().host(target, HostOptions::default());
        let code = until("the code of the one in between", || matches!(posing.status(), HostStatus::Online).then(|| posing.code()).flatten()).to_string();

        assert_eq!(ana.join(&pad, &code), wrong(), "she sees it herself");
        // And if she did not look, the host does.
        let (mut c, key) = (Online::default(), ana.key());
        let j = pad.join(&mut c, &code);
        let (_, seen) = there(&j);
        assert!(seen != there(&inside).1 && Some(seen) == posing.host_id());
        assert_eq!(pad.claim(&j, seen.as_bytes(), &key, None), wrong());
        let mut cleo = Friend::new("Cleo", Class::Ptero);
        cleo.join(&pad, &host.code).unwrap();
        assert_eq!(cleo.sitting().id, last + 1, "nobody else has been let in");
        ana.join(&pad, &host.code).unwrap();
        assert!(ana.sitting().resumed && ana.sitting().id == id);
    }

    #[test]
    fn a_proof_is_good_once_and_for_one_host() {
        let pad = Pad::start();
        let (host, ana, _ben) = party(&pad);
        let (id, key) = (ana.sitting().id, ana.key());
        let j = pad.join(&mut Online::default(), &host.code);
        let (url, us) = there(&j);
        assert_eq!(pad.claims(&url, us.as_bytes(), &key, None, 2), [Ok((id, true)), wrong()]);
        assert_eq!(pad.claim(&j, &[0; 32], &key, None), wrong(), "a proof about nobody");
        // A key without a seat, such as that of one given up, is somebody new.
        assert!(matches!(pad.claim(&j, us.as_bytes(), &claim::new_key(), None), Ok((new, false)) if new != id));
        // By address nobody comes back like this, whatever the proof is about.
        let direct = format!("ws://127.0.0.1:{}", host.server.port());
        for about in [us.as_bytes(), &[0; 32]] {
            assert_eq!(pad.claims(&direct, about, &key, None, 1), [wrong()]);
        }
    }

    #[test]
    fn the_host_goes_offline_and_online_again() {
        let pad = Pad::start();
        let (host, mut ana, ben) = party(&pad);
        let id = ana.sitting().id;
        let (_, before) = there(&ana.sitting().way);
        let Host { link, server, hosted, mut _online, room, .. } = host;
        drop(hosted);
        assert_eq!(end_of(&ana.sitting().way).code, "online_host_gone");
        let mut hosted = Hosted::open(&server, _online.at(pad.at.clone(), &PROTOCOL_VERSION.to_string()).unwrap(), false).unwrap();
        hosted.lead_to(&room);
        let code = until("a code", || Some(hosted.info()["code"].as_str().unwrap().to_string()).filter(|c| !c.is_empty()));
        ana.join(&pad, &code).unwrap();
        assert!(ana.sitting().resumed && ana.sitting().id == id);
        assert_ne!(there(&ana.sitting().way).1, before, "though the host has another key");
        drop((link, ben));
    }

    #[test]
    fn no_server_can_make_us_forget_our_seats() {
        let dir = tempfile::tempdir().unwrap();
        let file = || KeyFile::at(dir.path().join("sub/seats.json"));
        let party = || claim::public(&claim::new_key()).unwrap();
        let mut keys = file();
        let real: Vec<String> = (0..5).map(|_| party()).collect();
        let public: Vec<String> = real
            .iter()
            .map(|p| {
                keys.next_server();
                keys.seated(p).unwrap()
            })
            .collect();
        assert_eq!(keys.seated(&real[0]), Some(public[0].clone()), "always the same one for a party");
        assert_ne!(public[0], public[1], "and no two alike");

        // A server that names one party after the other, and nonsense.
        keys.next_server();
        assert_eq!((keys.seated("nonsense"), keys.seated(&"x".repeat(1 << 20))), (None, None));
        assert_eq!((0..1000).filter(|_| keys.seated(&party()).is_some()).count(), MAX_PARTIES);
        let mut again = file();
        for (p, k) in real.iter().zip(&public) {
            again.next_server();
            assert_eq!(again.seated(p).as_ref(), Some(k));
        }
        for _ in 0..2 * MAX_KEYS {
            again.next_server();
            again.seated(&party());
        }
        assert_eq!(lock(&file().share()).0.len(), MAX_KEYS);
        assert!(!format!("{:?}", lock(&again.keys)).contains(&lock(&again.keys).0[0].key), "nothing for the log");
    }

    #[cfg(unix)]
    #[test]
    fn a_file_that_cannot_be_read_is_not_overwritten() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("seats.json");
        let party = || claim::public(&claim::new_key()).unwrap();
        let (a, b) = (party(), party());
        let of_a = KeyFile::at(path.clone()).seated(&a).unwrap();
        let good = std::fs::read(&path).unwrap();

        // For a moment it cannot be read, though it could be replaced: a link to itself is like that.
        std::fs::remove_file(&path).unwrap();
        std::os::unix::fs::symlink(&path, &path).unwrap();
        let mut keys = KeyFile::at(path.clone());
        let of_b = keys.seated(&b).unwrap();
        assert_eq!(keys.seated(&b).as_ref(), Some(&of_b), "good for now");
        assert!(path.is_symlink(), "left alone");
        std::fs::remove_file(&path).unwrap();
        std::fs::write(&path, &good).unwrap();
        assert_eq!(keys.seated(&a), Some(of_a.clone()));
        assert_eq!(KeyFile::at(path.clone()).seated(&b), Some(of_b.clone()), "and written as soon as that works");

        // One entry is damaged: the others count, and it is kept aside.
        let mut all: Vec<Value> = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
        all.insert(0, json!({ "party": 7 }));
        let damaged = serde_json::to_vec(&all).unwrap();
        std::fs::write(&path, &damaged).unwrap();
        let mut keys = KeyFile::at(path.clone());
        keys.seated(&party());
        assert_eq!((keys.seated(&a), keys.seated(&b)), (Some(of_a), Some(of_b)));
        assert_eq!(std::fs::read(path.with_extension("json.bad")).unwrap(), damaged);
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

        let party: Vec<Joined> = (0..MAX_GUESTS).map(|_| pad.join(&mut online, &host.code)).collect();
        party.iter().for_each(|j| drop(way(j)));
        assert_eq!(end_of(&pad.join(&mut online, &host.code)).code, "online_host_full");
    }

    #[test]
    fn a_relay_only_game_is_so_for_its_guests() {
        let pad = Pad::start();
        let mut host = Host::relay_only(&pad);
        assert!(host.code.len() == 9 && host.hosted.info()["relay_only"] == true, "{}", host.code);
        let mut ana = Friend::new("Ana", Class::Seal);
        ana.join(&pad, &host.code.to_lowercase().replace('-', " ")).unwrap();
        ana.sit();
        let id = ana.sitting().id;
        let hidden = |info: Value, code: &str| {
            assert_eq!((&info["code"], &info["route"]), (&json!(code), &json!("relayed")));
            assert_eq!((&info["relay_only"], &info["hide"]), (&json!(true), &json!(false)), "the host's choice, not ours");
        };
        hidden(ana.sitting().way.info(), &host.code);
        // Nor is it different when we come back.
        host.another_code();
        ana.hears_code(&host.code);
        let name = ana.sitting().way.name();
        assert_eq!(name, format!("lilypad:{}", host.code));
        ana.join(&pad, &name).unwrap();
        assert!(ana.sitting().resumed && ana.sitting().id == id);
        hidden(ana.sitting().way.info(), &host.code);
    }

    /// A server from before 0.1.5 cannot tell the guests, so there is no code to join with, and no hosting without hiding instead.
    #[test]
    fn an_old_server_cannot_hide_anybody() {
        let pad = Pad::old();
        let host = Host::start(&pad);
        let mut online = Online::default();
        let lily = online.at(pad.at.clone(), &PROTOCOL_VERSION.to_string()).unwrap();
        let hosted = Hosted::open(&host.server, lily, true).unwrap();
        until("a refusal", || (hosted.info()["status"] != "starting").then_some(()));
        // Long enough for another try.
        for _ in 0..60 {
            let info = hosted.info();
            assert_eq!((&info["status"], &info["error_code"]), (&json!("retrying"), &json!("online_server_cannot_hide")), "{info}");
            assert!(info["code"] == "" && info["relay_only"] == true && info["error"].as_str().unwrap().contains("needs an update"), "{info}");
            std::thread::sleep(Duration::from_millis(100));
        }
        drop(hosted);
        let hosted = Hosted::open(&host.server, lily, false).unwrap();
        until("a code without hiding", || (hosted.info()["status"] == "online").then_some(()));
    }

    #[test]
    fn a_game_that_is_too_old_is_told_to_update() {
        let p = Problem::from(Error::VersionMismatch { host: "newer, please update yours".into() });
        assert_eq!((p.code, p.text.as_str()), ("online_version", NEEDS_UPDATE));
        assert!(Problem::from(Error::VersionMismatch { host: "4".into() }).text.contains("(4)"));
    }

    /// Our own choice for joining says nothing about the game, ours or a friend's.
    #[test]
    fn a_guest_can_hide_alone() {
        let pad = Pad::start();
        let mut host = Host::start(&pad);
        let mut online = Online::default();
        let mut j = Joined::start(online.at(pad.at.clone(), &PROTOCOL_VERSION.to_string()).unwrap(), parse_code(&host.code).unwrap(), true).unwrap();
        let link = Link::open(way(&j), "Ana".into(), None).unwrap();
        connected(&link);
        enter(&link);
        let info = j.info();
        assert_eq!((&info["code"], &info["route"], &info["relay_only"], &info["hide"]), (&json!(host.code), &json!("relayed"), &json!(false), &json!(true)));
        // It outlasts a new code, and does not get into it.
        host.another_code();
        assert!(j.moved(&host.code) && j.name() == format!("lilypad:{}", host.code) && j.info()["hide"] == true);
        // The same game hosts afterwards, with an ordinary code.
        drop((link, j));
        let mine = Hosted::open(&host.server, online.at(pad.at.clone(), &PROTOCOL_VERSION.to_string()).unwrap(), false).unwrap();
        let code = until("a code", || mine.info()["code"].as_str().filter(|c| !c.is_empty()).map(String::from));
        assert!(code.len() == 9 && mine.info()["relay_only"] == false, "{code}");
    }

    /// Every frame with an internet address in it that this process sends to the other side of a game: iroh writes down what it sends.
    struct Listener;
    static SENT: Mutex<Vec<String>> = Mutex::new(vec![]);
    impl tracing::Subscriber for Listener {
        fn enabled(&self, m: &tracing::Metadata) -> bool {
            m.is_event() && m.target().starts_with("noq_proto") && m.fields().field("frame").is_some()
        }
        fn new_span(&self, _: &tracing::span::Attributes) -> tracing::span::Id {
            tracing::span::Id::from_u64(1)
        }
        fn record(&self, _: &tracing::span::Id, _: &tracing::span::Record) {}
        fn record_follows_from(&self, _: &tracing::span::Id, _: &tracing::span::Id) {}
        fn enter(&self, _: &tracing::span::Id) {}
        fn exit(&self, _: &tracing::span::Id) {}
        fn event(&self, e: &tracing::Event) {
            struct Frame;
            impl tracing::field::Visit for Frame {
                fn record_debug(&mut self, f: &tracing::field::Field, value: &dyn std::fmt::Debug) {
                    if f.name() == "frame" {
                        lock(&SENT).push(format!("{value:?}"));
                    }
                }
            }
            e.record(&mut Frame);
        }
    }
    /// What the friend tells of where they are, and the host, from joining until a while into the game. And the two routes.
    fn addresses_sent(pad: &Pad, host: &Host, code: Code, hide: bool) -> (Vec<String>, Vec<String>, [String; 2]) {
        lock(&SENT).clear();
        let mut online = Online::default();
        let j = Joined::start(online.at(pad.at.clone(), &PROTOCOL_VERSION.to_string()).unwrap(), code, hide).unwrap();
        let link = Link::open(way(&j), "Ana".into(), None).unwrap();
        connected(&link);
        enter(&link);
        // Long enough for either side to find out its own addresses and to try them.
        for i in 0..5 {
            std::thread::sleep(Duration::from_millis(1200));
            link.send(ClientMsg::Chat { text: i.to_string() });
        }
        message(&host.link, |m| matches!(m, ServerMsg::Chat { text, .. } if text == "4").then_some(()));
        let frames = lock(&SENT).clone();
        assert!(frames.iter().any(|f| f.starts_with("STREAM")), "the game itself is heard: {frames:?}");
        let of = |kind: &str| frames.iter().filter(|f| f.starts_with(kind)).cloned().collect::<Vec<_>>();
        // The last one comes from the Lilypad server, and tells a game what its own address looks like from outside.
        let (friends, hosts, seen) = (of("REACH_OUT"), of("ADD_IP"), of("OBSERVED_IP"));
        if host.hosted.relay_only {
            assert!(seen.is_empty() && !frames.iter().any(|f| f.contains("ADDR") || f.contains("addr")), "{frames:?}");
        }
        let guests = host.hosted.info()["guests"].clone();
        let routes = [&j.info()["route"], &guests.as_array().unwrap().last().unwrap()["route"]].map(|r| r.as_str().unwrap().to_string());
        drop((link, j));
        online.shut_down();
        until("the friend to be gone", || host.hosted.info()["guests"].as_array().unwrap().is_empty().then_some(()));
        (friends, hosts, routes)
    }

    /// The other tests send addresses all the time, so this one runs in a process of its own.
    #[test]
    fn nobodys_address_is_sent_in_a_relay_only_game() {
        const ALONE: &str = "TT_TEST_ALONE";
        if std::env::var_os(ALONE).is_none() {
            let me = "online::tests::nobodys_address_is_sent_in_a_relay_only_game";
            let out = std::process::Command::new(std::env::current_exe().unwrap()).args([me, "--exact", "--nocapture"]).env(ALONE, "1").output().unwrap();
            let said = String::from_utf8_lossy(&out.stdout).into_owned() + &String::from_utf8_lossy(&out.stderr);
            assert!(out.status.success() && said.contains("1 passed"), "{said}");
            return print!("{said}");
        }
        tracing::subscriber::set_global_default(Listener).unwrap();
        let pad = Pad::start();
        let host = Host::relay_only(&pad);
        let code = parse_code(&host.code).unwrap();
        let (friends, hosts, routes) = addresses_sent(&pad, &host, code, false);
        println!("relay only: {friends:?} {hosts:?} {routes:?}");
        assert_eq!((friends.len(), hosts.len()), (0, 0));
        assert_eq!(routes, ["relayed", "relayed"]);

        // And as it is without all this.
        let host = Host::start(&pad);
        let (_, hosts, routes) = addresses_sent(&pad, &host, parse_code(&host.code).unwrap(), false);
        println!("neither: {hosts:?} {routes:?}");
        assert!(!hosts.is_empty());
        assert_eq!(routes, ["direct", "direct"]);

        // A friend who hides in such a game does so all alone.
        let (friends, _, routes) = addresses_sent(&pad, &host, parse_code(&host.code).unwrap(), true);
        println!("only the friend: {friends:?} {routes:?}");
        assert!(friends.is_empty());
        assert_eq!(routes, ["relayed", "relayed"]);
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
