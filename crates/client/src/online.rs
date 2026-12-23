//! Playing with friends anywhere, with a code instead of an address, through Lilypad.
//! Knows nothing about Godot, so it is tested on its own.
//!
//! Whoever joins is connected to a port on their own computer, but the server behind it is somebody else's. That address
//! is different every time and means nothing to anybody: it must not be shown, saved or used as a name for the server.
use lilypad::{Code, Error, HostOptions, HostStatus, Hosting, JoinOptions, JoinStatus, Joining, Lilypad, Peer, Route, ServerAddr};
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
            Error::HostGone => "online_host_gone",
            Error::TimedOut => "online_timeout",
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

    fn guest(&self, p: &Peer) -> Value {
        // Not seated yet: not `null`, which scripts would have to check for before every comparison.
        let player = self.door.player(p.stand_in_ip(), &self.room).unwrap_or(0);
        json!({ "id": p.id.to_string(), "player": player, "route": route(p.route), "ping": millis(p.ping) })
    }

    /// `{status, code, error, error_code, guests: [{id, player, route, ping}], max_guests}`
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
        let (error_code, error) = problem.map_or(("", String::new()), |p| (p.code, p.text));
        json!({ "status": status, "code": code, "error": error, "error_code": error_code, "guests": guests, "max_guests": MAX_PLAYERS - 1 })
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
    code: Code,
    joining: Joining,
}

impl Joined {
    pub fn start(lily: &Lilypad, code: Code, relay_only: bool) -> Result<Joined, Problem> {
        Ok(Joined { code, joining: lily.join(&code.to_string(), JoinOptions { relay_only })? })
    }
    /// What this server is filed under, and what `connect_to` takes to come back.
    pub fn name(&self) -> String {
        name_of(self.code)
    }
    /// Where to connect to, once there is a way. For the link and nobody else.
    pub fn url(&self) -> Option<String> {
        self.joining.url()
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
        json!({ "status": status, "code": self.code.to_string(), "route": r, "ping": ping })
    }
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
    use std::{collections::BTreeMap, time::Instant};
    use tt_core::{
        protocol::{ClientMsg, LobbyView, ServerMsg, StoryProgress},
        schema::Class,
    };

    const PATIENCE: Duration = Duration::from_secs(20);

    struct Pad {
        rt: tokio::runtime::Runtime,
        server: Option<lilypad_server::Server>,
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
            Pad { rt, server, at }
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
        _dir: tempfile::TempDir,
    }
    impl Host {
        fn start(pad: &Pad) -> Host {
            let dir = tempfile::tempdir().unwrap();
            let server = Embedded::start("127.0.0.1:0".parse().unwrap(), dir.path()).unwrap();
            let link = Link::open(format!("ws://127.0.0.1:{}", server.port()), "Host".into(), None).unwrap();
            connected(&link);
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
            let room = lobby(&link).code;
            let mut online = Online::default();
            let mut hosted = Hosted::open(&server, online.at(pad.at.clone(), &PROTOCOL_VERSION.to_string()).unwrap(), false).unwrap();
            hosted.lead_to(&room);
            let code = until("the code", || (hosted.info()["status"] == "online").then(|| hosted.info()["code"].as_str().unwrap().to_string()));
            Host { link, server, hosted, _online: online, room, code, _dir: dir }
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
