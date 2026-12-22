//! Finding games on the same network: a host calls out over UDP, a join screen listens.
//! Knows nothing about Godot. Everything heard is somebody else's word: check it, cap it, never answer it.
use serde::{Deserialize, Serialize};
use socket2::{Domain, Protocol, Socket, Type};
use std::{
    collections::{BTreeMap, HashMap},
    io,
    net::{IpAddr, Ipv4Addr, SocketAddr, SocketAddrV4, UdpSocket},
    sync::{
        Arc, Condvar, Mutex, OnceLock, PoisonError,
        atomic::{AtomicBool, Ordering},
        mpsc,
    },
    time::{Duration, Instant},
};
use tt_core::protocol::{MAX_PLAYERS, Mode, PROTOCOL_VERSION};
use tt_server::util::{self, Bucket};

/// Hosts call out to this UDP port, next to the game's own TCP port.
pub const LAN_PORT: u16 = tt_server::DEFAULT_PORT + 1;
const MAGIC: &str = "tusk-and-tide";
/// Version of the packet, not of the game's protocol.
const FORMAT: u32 = 1;
const MAX_PACKET: usize = 512;
const EVERY: Duration = Duration::from_secs(2);
/// At most this often, however fast the lobby changes.
const PAUSE: Duration = Duration::from_millis(300);
/// A game not heard of for this long is gone (three calls may get lost).
const GONE: Duration = Duration::from_secs(7);
const MAX_GAMES: usize = 32;
const MAX_GAMES_PER_HOST: usize = 4;
const MAX_SOURCES: usize = 64;

/// What a host says about its game.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Notice {
    pub port: u16,
    pub code: String,
    pub host: String,
    pub players: u32,
    pub act: i32,
    pub floor: i32,
    pub extinction: i32,
    pub started: bool,
    pub daily: bool,
    #[serde(default)]
    pub mode: Mode,
}

#[derive(Serialize, Deserialize)]
struct Packet {
    magic: String,
    v: u32,
    protocol: u32,
    /// Tells games apart, also when one is heard over several networks.
    id: String,
    /// `None`: this game is no longer open.
    game: Option<Notice>,
}

/// A game heard on the network, for the join screen.
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct LanGame {
    pub id: String,
    /// Ready for `connect_to`.
    pub address: String,
    pub code: String,
    pub host: String,
    pub players: u32,
    pub max_players: u32,
    pub act: i32,
    pub floor: i32,
    pub extinction: i32,
    pub started: bool,
    pub daily: bool,
    pub mode: Mode,
    /// Same protocol as ours; otherwise one of the two games needs an update.
    pub compatible: bool,
}

/// This copy of the game, so that it does not find itself.
fn my_id() -> &'static str {
    static ID: OnceLock<String> = OnceLock::new();
    ID.get_or_init(|| util::random_letters(12))
}

// ------------------------------------------------------------------ interfaces

#[derive(Clone, Copy, Debug, PartialEq)]
struct Net {
    ip: Ipv4Addr,
    mask: Ipv4Addr,
}
impl Net {
    fn contains(self, ip: Ipv4Addr) -> bool {
        self.ip.to_bits() & self.mask.to_bits() == ip.to_bits() & self.mask.to_bits()
    }
    fn broadcast(self) -> Ipv4Addr {
        Ipv4Addr::from_bits(self.ip.to_bits() | !self.mask.to_bits())
    }
}

/// Every IPv4 network this computer is on; loopback too, for two copies on one computer. Point-to-point links have nobody to call to.
fn networks() -> Vec<Net> {
    let all = if_addrs::get_if_addrs().unwrap_or_default();
    all.into_iter()
        .filter_map(|i| match i.addr {
            if_addrs::IfAddr::V4(a) => Some(Net { ip: a.ip, mask: a.netmask }),
            if_addrs::IfAddr::V6(_) => None,
        })
        .filter(|n| n.mask.to_bits().count_ones() <= 30 && !n.mask.is_unspecified())
        .collect()
}

// --------------------------------------------------------------------- hosting

#[derive(Default)]
struct Board {
    notice: Option<Notice>,
    changed: bool,
    stop: bool,
}

/// Calls out while it lives and has something to say. Dropping it says goodbye.
pub struct Announcer {
    board: Arc<(Mutex<Board>, Condvar)>,
    thread: Option<std::thread::JoinHandle<()>>,
}

impl Announcer {
    pub fn start() -> io::Result<Announcer> {
        Self::start_on(LAN_PORT, my_id().to_string())
    }

    fn start_on(port: u16, id: String) -> io::Result<Announcer> {
        let board = Arc::new((Mutex::new(Board::default()), Condvar::new()));
        let b = board.clone();
        let thread = std::thread::Builder::new().name("tt-lan-host".into()).spawn(move || announce(&b, port, &id))?;
        Ok(Announcer { board, thread: Some(thread) })
    }

    /// What to say from now on; `None` = nothing.
    pub fn set(&self, notice: Option<Notice>) {
        let mut b = self.board.0.lock().unwrap_or_else(PoisonError::into_inner);
        if b.notice != notice {
            (b.notice, b.changed) = (notice, true);
            self.board.1.notify_one();
        }
    }
}

impl Drop for Announcer {
    fn drop(&mut self) {
        self.board.0.lock().unwrap_or_else(PoisonError::into_inner).stop = true;
        self.board.1.notify_one();
        if let Some(t) = self.thread.take() {
            let _ = t.join();
        }
    }
}

fn announce(board: &(Mutex<Board>, Condvar), port: u16, id: &str) {
    let mut said_something = false;
    loop {
        let (notice, stop) = {
            let mut b = board.0.lock().unwrap_or_else(PoisonError::into_inner);
            b.changed = false;
            (b.notice.clone().filter(|_| !b.stop), b.stop)
        };
        if notice.is_some() || said_something {
            said_something = notice.is_some();
            let p = Packet { magic: MAGIC.into(), v: FORMAT, protocol: PROTOCOL_VERSION, id: id.into(), game: notice };
            call_out(&serde_json::to_vec(&p).unwrap_or_default(), port);
        }
        if stop {
            return;
        }
        let b = board.0.lock().unwrap_or_else(PoisonError::into_inner);
        let (b, _) = board.1.wait_timeout_while(b, EVERY, |b| !b.changed && !b.stop).unwrap_or_else(PoisonError::into_inner);
        let hurry = b.stop;
        drop(b);
        if !hurry {
            std::thread::sleep(PAUSE);
        }
    }
}

/// Once per network, from our address there: the system would pick only one of them. Networks come and go, so look anew each time.
fn call_out(bytes: &[u8], port: u16) {
    for n in networks() {
        // A network that is down is no news.
        let _ = UdpSocket::bind((n.ip, 0)).and_then(|s| {
            s.set_broadcast(true)?;
            s.send_to(bytes, (n.broadcast(), port))
        });
    }
}

// ------------------------------------------------------------------- listening

/// Hears hosts while it lives.
pub struct Listener {
    /// The whole list, whenever it changes.
    pub rx: mpsc::Receiver<Vec<LanGame>>,
    stop: Arc<AtomicBool>,
}

impl Listener {
    pub fn start() -> io::Result<Listener> {
        Self::start_on(LAN_PORT, my_id().to_string())
    }

    fn start_on(port: u16, me: String) -> io::Result<Listener> {
        let s = Socket::new(Domain::IPV4, Type::DGRAM, Some(Protocol::UDP))?;
        // Two copies on one computer both want to hear.
        s.set_reuse_address(true)?;
        #[cfg(all(unix, not(target_os = "linux")))]
        s.set_reuse_port(true)?;
        s.bind(&SocketAddr::from((Ipv4Addr::UNSPECIFIED, port)).into())?;
        let s: UdpSocket = s.into();
        s.set_read_timeout(Some(Duration::from_millis(400)))?;
        let (tx, rx) = mpsc::channel();
        let stop = Arc::new(AtomicBool::new(false));
        let stopped = stop.clone();
        std::thread::Builder::new().name("tt-lan-join".into()).spawn(move || listen(&s, &tx, &stopped, me))?;
        Ok(Listener { rx, stop })
    }
}

impl Drop for Listener {
    fn drop(&mut self) {
        self.stop.store(true, Ordering::Relaxed);
    }
}

fn listen(s: &UdpSocket, tx: &mpsc::Sender<Vec<LanGame>>, stop: &AtomicBool, me: String) {
    let mut ears = Ears::new(me);
    let mut told = vec![];
    // One byte more than allowed shows that a packet is too long.
    let mut buf = [0u8; MAX_PACKET + 1];
    let mut looked: Option<Instant> = None;
    while !stop.load(Ordering::Relaxed) {
        if looked.is_none_or(|t| t.elapsed() > Duration::from_secs(5)) {
            ears.nets = networks();
            looked = Some(Instant::now());
        }
        match s.recv_from(&mut buf) {
            Ok((n, SocketAddr::V4(from))) => {
                if !ears.hear(&buf[..n], from, Instant::now()) {
                    // Somebody is shouting. The system drops what does not fit meanwhile.
                    std::thread::sleep(Duration::from_millis(5));
                }
            }
            Ok(_) => {}
            Err(e) if matches!(e.kind(), io::ErrorKind::WouldBlock | io::ErrorKind::TimedOut | io::ErrorKind::Interrupted) => {}
            // Windows reports packets that are too long as errors, among others.
            Err(_) => std::thread::sleep(Duration::from_millis(50)),
        }
        let now = ears.games(Instant::now());
        if now != told {
            if tx.send(now.clone()).is_err() {
                return;
            }
            told = now;
        }
    }
}

struct Heard {
    from: Ipv4Addr,
    at: Instant,
    game: LanGame,
}

/// What has been heard, apart from sockets and clocks.
struct Ears {
    me: String,
    nets: Vec<Net>,
    heard: BTreeMap<String, Heard>,
    sources: HashMap<Ipv4Addr, (Bucket, Instant)>,
}

impl Ears {
    fn new(me: String) -> Ears {
        Ears { me, nets: vec![], heard: BTreeMap::new(), sources: HashMap::new() }
    }

    /// False if the packet came too fast to be looked at.
    fn hear(&mut self, bytes: &[u8], from: SocketAddrV4, now: Instant) -> bool {
        let ip = *from.ip();
        // Neighbours only: nobody on the internet has a game on this network.
        if !self.nets.iter().any(|n| n.contains(ip)) {
            return true;
        }
        if !self.sources.contains_key(&ip) {
            self.sources.retain(|_, (_, at)| now.duration_since(*at) < GONE);
            if self.sources.len() >= MAX_SOURCES {
                return false;
            }
        }
        let (bucket, at) = self.sources.entry(ip).or_insert_with(|| (Bucket::new(4.0, 12.0), now));
        *at = now;
        if !bucket.take() {
            return false;
        }
        let Some((id, game)) = read(bytes, ip) else { return true };
        if id == self.me {
            return true;
        }
        if let Some(h) = self.heard.get_mut(&id) {
            // The first address stays: it works, and nobody else can redirect or close the game.
            if h.from == ip {
                match game {
                    Some(game) => (h.game, h.at) = (game, now),
                    None => drop(self.heard.remove(&id)),
                }
            }
        } else if let Some(game) = game {
            self.forget(now);
            if self.heard.len() < MAX_GAMES && self.heard.values().filter(|h| h.from == ip).count() < MAX_GAMES_PER_HOST {
                self.heard.insert(id, Heard { from: ip, at: now, game });
            }
        }
        true
    }

    fn forget(&mut self, now: Instant) {
        self.heard.retain(|_, h| now.duration_since(h.at) < GONE);
    }

    /// Joinable ones first, waiting lobbies before runs.
    fn games(&mut self, now: Instant) -> Vec<LanGame> {
        self.forget(now);
        let mut v: Vec<LanGame> = self.heard.values().map(|h| h.game.clone()).collect();
        v.sort_by_key(|g| (!g.compatible || g.players >= g.max_players, g.started));
        v
    }
}

/// The game in a packet, cleaned; `None` if this is not one of ours or makes no sense.
fn read(bytes: &[u8], from: Ipv4Addr) -> Option<(String, Option<LanGame>)> {
    if bytes.len() > MAX_PACKET {
        return None;
    }
    let p: Packet = serde_json::from_slice(bytes).ok()?;
    if p.magic != MAGIC || p.v != FORMAT || p.id.len() != 12 || !p.id.bytes().all(|b| b.is_ascii_uppercase()) {
        return None;
    }
    let Some(n) = p.game else { return Some((p.id, None)) };
    let max_players = MAX_PLAYERS as u32;
    let sane = n.port != 0
        && n.code.len() == 5
        && n.code.bytes().all(|b| b.is_ascii_uppercase())
        && (1..=max_players).contains(&n.players)
        && (0..=9).contains(&n.act)
        && (0..=999).contains(&n.floor)
        && (0..=15).contains(&n.extinction);
    sane.then(|| {
        let game = LanGame {
            id: p.id.clone(),
            address: SocketAddr::new(IpAddr::V4(from), n.port).to_string(),
            code: n.code,
            host: util::clean_name(&n.host),
            players: n.players,
            max_players,
            act: n.act,
            floor: n.floor,
            extinction: n.extinction,
            started: n.started,
            daily: n.daily,
            mode: n.mode,
            compatible: p.protocol == PROTOCOL_VERSION,
        };
        (p.id, Some(game))
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn notice() -> Notice {
        Notice {
            port: 7777,
            code: "ABCDE".into(),
            host: "Pip".into(),
            players: 1,
            act: 0,
            floor: 0,
            extinction: 0,
            started: false,
            daily: false,
            mode: Mode::Standard,
        }
    }
    fn packet(id: &str, f: impl FnOnce(&mut Packet)) -> Vec<u8> {
        let mut p = Packet { magic: MAGIC.into(), v: FORMAT, protocol: PROTOCOL_VERSION, id: id.into(), game: Some(notice()) };
        f(&mut p);
        serde_json::to_vec(&p).unwrap()
    }
    fn ears() -> Ears {
        let mut e = Ears::new("MEMEMEMEMEME".into());
        e.nets = vec![Net { ip: [192, 168, 1, 2].into(), mask: [255, 255, 255, 0].into() }, Net { ip: [10, 0, 0, 2].into(), mask: [255, 0, 0, 0].into() }];
        e
    }
    fn at(ip: [u8; 4]) -> SocketAddrV4 {
        SocketAddrV4::new(ip.into(), 5000)
    }
    const A: &str = "AAAAAAAAAAAA";

    #[test]
    fn only_sound_packets_are_believed() {
        let from = Ipv4Addr::new(192, 168, 1, 5);
        let ok = |b: &[u8]| matches!(read(b, from), Some((_, Some(_))));
        assert!(ok(&packet(A, |_| {})));
        type Spoil = fn(&mut Packet);
        let spoilt: [Spoil; 11] = [
            |p| p.magic = "other-game".into(),
            |p| p.v = 2,
            |p| p.id = "short".into(),
            |p| p.id = "[b]AAAAAAAAA".into(),
            |p| p.game.as_mut().unwrap().port = 0,
            |p| p.game.as_mut().unwrap().code = "../..".into(),
            |p| p.game.as_mut().unwrap().code = "ABCDEF".into(),
            |p| p.game.as_mut().unwrap().players = 0,
            |p| p.game.as_mut().unwrap().players = 5,
            |p| p.game.as_mut().unwrap().floor = -1,
            |p| p.game.as_mut().unwrap().extinction = 99,
        ];
        for (i, f) in spoilt.into_iter().enumerate() {
            assert!(!ok(&packet(A, f)), "{i}");
        }
        for junk in [&b""[..], b"{}", b"null", &[0xff; 40], &[b'['; MAX_PACKET]] {
            assert!(read(junk, from).is_none());
        }
        assert!(!ok(&packet(A, |p| p.game.as_mut().unwrap().host = "x".repeat(600))), "too long");

        let (_, g) = read(&packet(A, |p| (p.protocol, p.game.as_mut().unwrap().host) = (99, "[url]\u{202e}Eve\n[/url]".into())), from).unwrap();
        let g = g.unwrap();
        assert_eq!((g.address.as_str(), g.host.as_str(), g.compatible), ("192.168.1.5:7777", "urlEve /url", false));
        // The largest honest packet fits: names have at most 20 characters of 4 bytes.
        assert!(packet(A, |p| p.game.as_mut().unwrap().host = "\u{1F9AD}".repeat(20)).len() < MAX_PACKET);
    }

    #[test]
    fn games_come_and_go() {
        let (mut e, t) = (ears(), Instant::now());
        let hear = |e: &mut Ears, b: &[u8], ip, t| e.hear(b, at(ip), t);
        hear(&mut e, &packet(A, |_| {}), [192, 168, 1, 5], t);
        hear(&mut e, &packet("MEMEMEMEMEME", |_| {}), [192, 168, 1, 2], t);
        hear(&mut e, &packet("BBBBBBBBBBBB", |_| {}), [8, 8, 8, 8], t); // from the internet
        assert_eq!(e.games(t).len(), 1);
        // The same game over a second network, and an impostor: the first address stays.
        hear(&mut e, &packet(A, |p| p.game.as_mut().unwrap().players = 3), [10, 0, 0, 5], t);
        hear(&mut e, &packet(A, |p| p.game = None), [192, 168, 1, 66], t);
        assert_eq!((e.games(t)[0].address.as_str(), e.games(t)[0].players), ("192.168.1.5:7777", 1));
        // News, then silence.
        hear(&mut e, &packet(A, |p| p.game.as_mut().unwrap().players = 2), [192, 168, 1, 5], t + Duration::from_secs(5));
        assert_eq!(e.games(t + Duration::from_secs(8))[0].players, 2);
        assert!(e.games(t + Duration::from_secs(13)).is_empty());
        // A goodbye works at once.
        hear(&mut e, &packet(A, |_| {}), [192, 168, 1, 5], t);
        hear(&mut e, &packet(A, |p| p.game = None), [192, 168, 1, 5], t);
        assert!(e.games(t).is_empty());
    }

    #[test]
    fn a_flood_is_ignored_and_does_not_drown_others() {
        let (mut e, t) = (ears(), Instant::now());
        let mut heard = 0;
        for i in 0..1000u32 {
            let id: String = format!("{i:012}").bytes().map(|b| (b - b'0' + b'A') as char).collect();
            heard += u32::from(e.hear(&packet(&id, |_| {}), at([192, 168, 1, 66]), t));
        }
        assert!(heard < 20, "{heard}");
        assert_eq!(e.games(t).len(), MAX_GAMES_PER_HOST);
        assert!(e.hear(&packet(A, |_| {}), at([192, 168, 1, 5]), t));
        assert!(e.games(t).iter().any(|g| g.id == A));
        // Many made-up addresses: bounded.
        for i in 0..2000u32 {
            e.hear(&packet(A, |_| {}), at((0x0A00_0100 + i).to_be_bytes()), t);
        }
        assert!(e.sources.len() <= MAX_SOURCES);
    }

    /// Real sockets, on every network this computer has (at least loopback).
    #[test]
    fn a_host_is_found_updated_and_forgotten() {
        // A free port; the listener shares it with a second one, as two copies of the game would.
        let port = UdpSocket::bind("0.0.0.0:0").unwrap().local_addr().unwrap().port();
        let a = Listener::start_on(port, "MEMEMEMEMEME".into()).unwrap();
        let b = Listener::start_on(port, "YOUYOUYOUYOU".into()).unwrap();
        let itself = Listener::start_on(port, A.into()).unwrap();
        let host = Announcer::start_on(port, A.into()).unwrap();
        let next = |l: &Listener| l.rx.recv_timeout(Duration::from_secs(6)).expect("news");
        std::thread::sleep(Duration::from_millis(400));
        assert!(a.rx.try_recv().is_err(), "nothing is announced before there is a room");
        host.set(Some(notice()));
        for l in [&a, &b] {
            let g = next(l);
            assert_eq!((g.len(), g[0].host.as_str(), g[0].code.as_str(), g[0].compatible), (1, "Pip", "ABCDE", true));
            assert!(g[0].address.ends_with(":7777"));
        }
        host.set(Some(Notice { players: 2, started: true, floor: 3, act: 1, ..notice() }));
        assert_eq!((next(&a)[0].players, next(&b)[0].floor), (2, 3));
        drop(host);
        assert!(next(&a).is_empty() && next(&b).is_empty(), "a goodbye is heard at once");
        assert!(itself.rx.try_recv().is_err(), "nobody finds their own game");
    }

    #[test]
    fn networks_have_somebody_to_call() {
        let n = Net { ip: [172, 16, 5, 4].into(), mask: [255, 255, 240, 0].into() };
        assert_eq!(n.broadcast(), Ipv4Addr::new(172, 16, 15, 255));
        assert!(n.contains([172, 16, 0, 9].into()) && !n.contains([172, 16, 16, 1].into()));
        assert!(!networks().is_empty());
    }
}
