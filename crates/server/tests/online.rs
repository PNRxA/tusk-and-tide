//! Guests who come through Lilypad: the real thing on both sides, all on this computer.
use futures_util::{SinkExt, StreamExt};
use lilypad::{Code, HostOptions, Hosting, JoinOptions, Joining, Lilypad};
use std::{
    io::{BufRead, BufReader},
    net::SocketAddr,
    process::{Child, Command, Stdio},
    sync::{Arc, Mutex},
    time::{Duration, Instant},
};
use tokio::net::TcpStream;
use tokio_tungstenite::{
    MaybeTlsStream, WebSocketStream, connect_async,
    tungstenite::{self, Message, client::IntoClientRequest},
};
use tt_core::{protocol::*, schema::Class};
use tt_server::{Config, Embedded, GuestDoor, Server, TrustProxy, Who};

const PATIENCE: Duration = Duration::from_secs(20);

/// On a port that is free for both TCP and UDP.
async fn lilypad_server() -> lilypad_server::Server {
    for _ in 0..20 {
        let c = lilypad_server::Config::new(([127, 0, 0, 1], 0).into(), iroh_base::SecretKey::generate());
        if let Ok(s) = lilypad_server::Server::start(c).await {
            return s;
        }
    }
    panic!("no port is free");
}
fn lily(s: &lilypad_server::Server) -> Lilypad {
    let config = lilypad::Config { server: s.address("127.0.0.1"), game: "tusk-and-tide".into(), version: PROTOCOL_VERSION.to_string() };
    Lilypad::new(config).unwrap()
}
fn who(lily: &Lilypad) -> Who {
    let peers = lily.peers();
    Arc::new(move |from| peers.guest_ip(from))
}
async fn host(lily: &Lilypad, door: &GuestDoor) -> (Hosting, Code) {
    let hosting = lily.host(door.addr(), HostOptions { max_guests: 8, ..Default::default() });
    let code = tokio::time::timeout(PATIENCE, hosting.online()).await.unwrap().unwrap();
    (hosting, code)
}
async fn join(lily: &Lilypad, code: Code) -> (Joining, SocketAddr) {
    let j = lily.join(&code.to_string(), JoinOptions::default()).unwrap();
    let addr = tokio::time::timeout(PATIENCE, j.connected()).await.unwrap().unwrap();
    (j, addr)
}

struct Player {
    ws: WebSocketStream<MaybeTlsStream<TcpStream>>,
}
impl Player {
    /// `None`: turned away because there are too many already. `forwarded` goes into the headers of a proxy.
    async fn enter(addr: SocketAddr, forwarded: Option<&str>) -> Option<Player> {
        let mut request = format!("ws://{addr}/").into_client_request().unwrap();
        for name in ["x-forwarded-for", "fly-client-ip"] {
            if let Some(ip) = forwarded {
                request.headers_mut().insert(name, ip.parse().unwrap());
            }
        }
        let ws = match connect_async(request).await {
            Ok((ws, _)) => ws,
            Err(tungstenite::Error::Http(r)) if r.status() == 503 => return None,
            Err(e) => panic!("{e}"),
        };
        let mut p = Player { ws };
        p.send(ClientMsg::Hello { version: PROTOCOL_VERSION, name: "Pip".into(), token: None }).await;
        p.until(|m| matches!(m, ServerMsg::Welcome { .. })).await;
        Some(p)
    }
    async fn send(&mut self, m: ClientMsg) {
        self.ws.send(Message::text(serde_json::to_string(&m).unwrap())).await.unwrap();
    }
    async fn until(&mut self, f: impl Fn(&ServerMsg) -> bool) -> ServerMsg {
        let look = async {
            loop {
                if let Message::Text(t) = self.ws.next().await.expect("still open").unwrap() {
                    let m = serde_json::from_str(&t).unwrap();
                    if f(&m) {
                        return m;
                    }
                }
            }
        };
        tokio::time::timeout(PATIENCE, look).await.expect("in time")
    }
    async fn create(&mut self) {
        let (mode, modifiers, story) = (Mode::Standard, vec![], StoryProgress::default());
        let (class, loadout) = (Class::Dino, String::new());
        self.send(ClientMsg::CreateRoom { class, extinction: 0, seed: None, public: false, mode, modifiers, endless: false, bond: 0, loadout, story }).await;
    }
    async fn quick_play(&mut self) {
        self.send(ClientMsg::QuickPlay { class: Class::Seal, bond: 0, loadout: String::new(), story: StoryProgress::default() }).await;
    }
    async fn lobby(&mut self) -> LobbyView {
        match self.until(|m| matches!(m, ServerMsg::Lobby { .. })).await {
            ServerMsg::Lobby { lobby } => lobby,
            _ => unreachable!(),
        }
    }
    async fn error(&mut self) -> String {
        match self.until(|m| matches!(m, ServerMsg::Error { .. })).await {
            ServerMsg::Error { code, .. } => code,
            _ => unreachable!(),
        }
    }
    async fn here(&mut self) -> Option<String> {
        self.send(ClientMsg::ListRooms).await;
        match self.until(|m| matches!(m, ServerMsg::Rooms { .. })).await {
            ServerMsg::Rooms { here, .. } => here,
            _ => unreachable!(),
        }
    }
}

/// As many as are let in at once.
async fn fill(addr: SocketAddr, forwarded: impl Fn(usize) -> Option<String>) -> Vec<Player> {
    let mut all = vec![];
    while let Some(p) = Player::enter(addr, forwarded(all.len()).as_deref()).await {
        all.push(p);
        assert!(all.len() < 40, "there is no limit");
    }
    all
}

#[tokio::test(flavor = "multi_thread")]
async fn guests_get_nothing_that_is_for_the_player_at_home() {
    let (pad, dir) = (lilypad_server().await, tempfile::tempdir().unwrap());
    let home = Embedded::start("127.0.0.1:0".parse().unwrap(), dir.path()).unwrap();
    let mut owner = Player::enter(home.addr(), None).await.unwrap();
    let (ours, theirs) = (lily(&pad), lily(&pad));
    let door = home.open_guests(who(&ours)).unwrap();
    let (_hosting, code) = host(&ours, &door).await;
    let (_a, a) = join(&theirs, code).await;
    let (_b, b) = join(&theirs, code).await;

    let mut ana = Player::enter(a, None).await.unwrap();
    // Somebody on this computer who has found the port: not through Lilypad, and no better off for it.
    let mut stranger = Player::enter(door.addr(), None).await.unwrap();
    for p in [&mut ana, &mut stranger] {
        assert_eq!(p.here().await.as_deref(), Some(""), "the host has no room yet");
        p.create().await;
        assert_eq!(p.error().await, "not_here");
        p.quick_play().await;
        assert_eq!(p.error().await, "no_such_room");
    }

    owner.create().await;
    let room = owner.lobby().await.code;
    door.lead_to(&room);
    assert_eq!(ana.here().await, Some(room.clone()), "though it is a private one");
    ana.quick_play().await;
    assert_eq!(ana.lobby().await.code, room);
    assert_eq!(owner.here().await, None, "at home nobody has to be led anywhere");

    // One guest after the other: what one takes is not missing for the next, nor for the owner.
    let of_ana = fill(a, |_| None).await;
    let of_stranger = fill(door.addr(), |_| Some("127.0.0.1".into())).await;
    assert_eq!((of_ana.len() + 1, of_stranger.len() + 1), (4, 4));
    let of_ben = fill(b, |i| Some(format!("203.0.113.{i}"))).await;
    assert_eq!(of_ben.len(), 4, "whatever a guest says about its address");
    let of_owner = fill(home.addr(), |_| None).await;
    assert!(of_owner.len() > 10, "{}", of_owner.len());
}

#[tokio::test(flavor = "multi_thread")]
async fn a_dedicated_server_counts_guests_one_by_one_behind_a_proxy_too() {
    let pad = lilypad_server().await;
    let cfg = Config { max_connections_per_ip: 2, trust_proxy: TrustProxy::Xff, ..Config::default() };
    let server = Server::bind("127.0.0.1:0".parse().unwrap(), cfg).await.unwrap();
    let addr = server.local_addr().unwrap();
    let (ours, theirs) = (lily(&pad), lily(&pad));
    let door = server.open_guests(who(&ours)).unwrap();
    let running = tokio::spawn(server.run(std::future::pending()));
    let (hosting, code) = host(&ours, &door).await;
    let (_a, a) = join(&theirs, code).await;
    let (_b, b) = join(&theirs, code).await;

    let header = |i: usize| Some(format!("203.0.113.{i}"));
    let (mut of_a, of_b) = (fill(a, header).await, fill(b, header).await);
    let of_stranger = fill(door.addr(), header).await;
    assert_eq!((of_a.len(), of_b.len(), of_stranger.len()), (2, 2, 2), "their headers are not believed");
    // Nor that they are at this computer, where there are no limits.
    let (_c, c) = join(&theirs, code).await;
    assert_eq!(fill(c, |_| Some("127.0.0.1".into())).await.len(), 2);
    for i in 0..5 {
        assert!(Player::enter(addr, header(i).as_deref()).await.is_some(), "those of our proxy are");
    }
    // Here nobody is the host, and everybody may open a room.
    assert_eq!(of_a[0].here().await, None);
    of_a[0].create().await;
    of_a[0].lobby().await;
    drop(hosting);
    running.abort();
}

/// The server as a program, with everything it has said so far.
struct Program {
    child: Child,
    said: Arc<Mutex<String>>,
}
impl Program {
    fn start(dir: &std::path::Path, address: &str, log: &str) -> Program {
        let mut child = Command::new(env!("CARGO_BIN_EXE_tt-server"))
            .args(["--bind", "127.0.0.1", "--port", "0", "--data-dir"])
            .arg(dir)
            .env("LILYPAD_SERVER", address)
            .env("RUST_LOG", log)
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        let said = Arc::new(Mutex::new(String::new()));
        let (out, all) = (child.stdout.take().unwrap(), said.clone());
        std::thread::spawn(move || {
            for line in BufReader::new(out).lines().map_while(Result::ok) {
                *all.lock().unwrap() += &(line + "\n");
            }
        });
        Program { child, said }
    }
    /// The rest of the line after `what`.
    async fn says(&self, what: &str) -> String {
        let start = Instant::now();
        loop {
            let said = self.said.lock().unwrap().clone();
            if let Some(rest) = said.split_once(what).and_then(|(_, r)| r.split_once('\n')) {
                return rest.0.trim().to_string();
            }
            assert!(start.elapsed() < PATIENCE, "it never said {what:?}:\n{said}");
            tokio::time::sleep(Duration::from_millis(20)).await;
        }
    }
}
impl Drop for Program {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn the_program_keeps_its_code_and_its_secrets() {
    let (pad, dir) = (lilypad_server().await, tempfile::tempdir().unwrap());
    let address = pad.address("127.0.0.1").to_string();
    let first = Program::start(dir.path(), &address, "info");
    let code = first.says("join with the code ").await;
    let (_j, addr) = join(&lily(&pad), code.parse().unwrap()).await;
    assert!(Player::enter(addr, None).await.is_some());
    let secret = address.split_once('/').unwrap().1;
    let said = first.said.lock().unwrap().to_lowercase();
    assert!(!said.contains(secret) && !said.contains(&address), "{said}");
    drop(first);
    assert_eq!(Program::start(dir.path(), &address, "info").says("join with the code ").await, code);
}

#[tokio::test(flavor = "multi_thread")]
async fn the_program_starts_without_lilypad() {
    let dir = || tempfile::tempdir().unwrap();
    let (home, other) = (dir(), dir());
    let off = Program::start(home.path(), " ", "info");
    off.says("listening").await;
    let pad = lilypad_server().await;
    let address = pad.address("127.0.0.1").to_string();
    pad.shut_down().await;
    for (address, complaint) in [(address.as_str(), "nobody new can join with a code"), ("nonsense!", "nobody can join with a code")] {
        let p = Program::start(other.path(), address, "info");
        let line = p.says("listening").await;
        p.says(complaint).await;
        let port = line.split("127.0.0.1:").nth(1).unwrap_or_else(|| panic!("{line}")).split(' ').next().unwrap();
        assert!(Player::enter(format!("127.0.0.1:{port}").parse().unwrap(), None).await.is_some());
    }
    assert!(!off.said.lock().unwrap().contains("join with a code"));
}
