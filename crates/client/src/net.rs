//! Background network link: one thread, one connection at a time, reconnecting with backoff.
//! Knows nothing about Godot, so it is tested on its own.
use crate::online::Return;
use futures_util::{SinkExt, StreamExt};
use serde_json::Value;
use std::{
    net::IpAddr,
    sync::{Arc, mpsc as std_mpsc},
    time::{Duration, Instant},
};
use tokio::sync::mpsc;
use tokio_tungstenite::{
    Connector, connect_async_tls_with_config,
    tungstenite::{Bytes, Message, protocol::WebSocketConfig},
};
use tt_core::protocol::*;
use tt_server::{
    claim::{Claim, Side},
    util,
};

const CONNECT_TIMEOUT: Duration = Duration::from_secs(10);
/// The server pings every 15 s; silence this long means the line is dead.
const SILENCE: Duration = Duration::from_secs(40);
const PING_EVERY: Duration = Duration::from_secs(5);
/// Tries before giving up when no connection was ever made / after losing one.
const FIRST_TRIES: u32 = 4;
const LATER_TRIES: u32 = 40;

/// What the main thread hears about.
pub enum Event {
    Connected {
        player: PlayerId,
        token: String,
        /// The seat was found by the name of its party. Its token belongs in the list of seats and must not be sent to this server.
        claimed: bool,
        resumed: bool,
    },
    /// Trying again in `delay`.
    Reconnecting {
        attempt: u32,
        delay: Duration,
        reason: String,
    },
    /// Over for good; the thread has ended.
    Disconnected {
        code: String,
        reason: String,
    },
    /// Any other server message: as JSON for scripts, and typed for the profile.
    Message {
        json: Value,
        typed: Option<Box<ServerMsg>>,
    },
    Latency(Duration),
}

pub struct Link {
    tx: mpsc::UnboundedSender<ClientMsg>,
    pub rx: std_mpsc::Receiver<Event>,
}

impl Link {
    pub fn open(url: String, name: String, token: Option<String>) -> std::io::Result<Link> {
        Self::start(url, name, token, None, tls_config())
    }
    /// To a friend's game, joined with a code: if we have a seat in the party there we get it back.
    pub fn open_home(url: String, name: String, token: Option<String>, back: Return) -> std::io::Result<Link> {
        Self::start(url, name, token, Some(back), tls_config())
    }

    fn start(url: String, name: String, token: Option<String>, back: Option<Return>, tls: Arc<rustls::ClientConfig>) -> std::io::Result<Link> {
        let (tx, orders) = mpsc::unbounded_channel();
        let (events, rx) = std_mpsc::channel();
        std::thread::Builder::new().name("tt-net".into()).spawn(move || match tokio::runtime::Builder::new_current_thread().enable_all().build() {
            Ok(rt) => rt.block_on(Worker { url, name, token, back, tls, events, orders, ever_connected: false }.run()),
            Err(e) => drop(events.send(Event::Disconnected { code: "internal".into(), reason: e.to_string() })),
        })?;
        Ok(Link { tx, rx })
    }

    /// Dropping the link closes the connection.
    pub fn send(&self, m: ClientMsg) {
        let _ = self.tx.send(m);
    }
}

pub fn tls_config() -> Arc<rustls::ClientConfig> {
    let mut roots = rustls::RootCertStore::empty();
    roots.extend(webpki_roots::TLS_SERVER_ROOTS.iter().cloned());
    tls_with_roots(roots)
}

/// ring rather than aws-lc: it builds on every platform we ship without extra tools.
#[allow(deprecated)]
fn crypto() -> Arc<rustls::crypto::CryptoProvider> {
    Arc::new(rustls::crypto::ring::default_provider())
}

fn tls_with_roots(roots: rustls::RootCertStore) -> Arc<rustls::ClientConfig> {
    let cfg = rustls::ClientConfig::builder_with_provider(crypto()).with_safe_default_protocol_versions().expect("ring supports the default TLS versions");
    Arc::new(cfg.with_root_certificates(roots).with_no_client_auth())
}

/// Accept what people actually type: `wss://x`, `https://x`, `192.168.1.5`, `play.example.com`, `host:9000`.
/// Bare names without a port get TLS; bare addresses and `localhost` get port 7777 without.
pub fn normalise_url(input: &str) -> Option<String> {
    let s = input.trim();
    let s = if s.ends_with("://") { s } else { s.trim_end_matches('/') };
    if s.is_empty() || s.contains(char::is_whitespace) {
        return None;
    }
    for (from, to) in [("ws://", "ws://"), ("wss://", "wss://"), ("http://", "ws://"), ("https://", "wss://")] {
        if s.get(..from.len()).is_some_and(|p| p.eq_ignore_ascii_case(from)) {
            let rest = &s[from.len()..];
            return (!rest.is_empty()).then(|| format!("{to}{rest}"));
        }
    }
    if s.contains("://") {
        return None;
    }
    let port = tt_server::DEFAULT_PORT;
    Some(match s.trim_matches(['[', ']']).parse::<IpAddr>() {
        Ok(IpAddr::V6(v6)) => format!("ws://[{v6}]:{port}"),
        Ok(ip) => format!("ws://{ip}:{port}"),
        Err(_) if s.eq_ignore_ascii_case("localhost") => format!("ws://localhost:{port}"),
        Err(_) if s.contains(':') => format!("ws://{s}"),
        Err(_) => format!("wss://{s}"),
    })
}

/// 0.5 s, 1, 2, 4, 8, then 15.
pub fn backoff(attempt: u32) -> Duration {
    Duration::from_millis((500u64 << attempt.saturating_sub(1).min(5)).min(15_000))
}

enum End {
    /// The game closed the link.
    Stopped,
    /// The server does not want this client back.
    Final {
        code: String,
        reason: String,
    },
    Lost(String),
}

struct Worker {
    url: String,
    name: String,
    token: Option<String>,
    back: Option<Return>,
    tls: Arc<rustls::ClientConfig>,
    events: std_mpsc::Sender<Event>,
    orders: mpsc::UnboundedReceiver<ClientMsg>,
    ever_connected: bool,
}

impl Worker {
    async fn run(mut self) {
        let mut attempt = 0;
        loop {
            let started = Instant::now();
            let reason = match self.once(&mut attempt).await {
                End::Stopped => return,
                End::Final { code, reason } => return drop(self.events.send(Event::Disconnected { code, reason })),
                End::Lost(r) => r,
            };
            // A connection that lasted counts as a fresh start.
            attempt = if started.elapsed() > Duration::from_secs(30) { 1 } else { attempt + 1 };
            if attempt >= if self.ever_connected { LATER_TRIES } else { FIRST_TRIES } {
                return drop(self.events.send(Event::Disconnected { code: "unreachable".into(), reason }));
            }
            let delay = backoff(attempt);
            if self.events.send(Event::Reconnecting { attempt, delay, reason }).is_err() {
                return;
            }
            let wake = tokio::time::sleep(delay);
            tokio::pin!(wake);
            loop {
                tokio::select! {
                    () = &mut wake => break,
                    // Orders given while offline are stale by the time we are back.
                    o = self.orders.recv() => if o.is_none() { return },
                }
            }
        }
    }

    /// The seats that we may have in this party, with what the host has to answer to prove that it knows them.
    fn claims(&self, party: Option<&str>, friends_nonce: &str, hosts_nonce: &str) -> Vec<(String, String)> {
        let (Some(back), Some(party)) = (&self.back, party) else { return vec![] };
        let claim = Claim { code: &back.code, party, friends_nonce, hosts_nonce };
        back.seats.of(party).filter_map(|t| Some((claim.proof(Side::Host, &util::hash_token(t))?, t.to_string()))).collect()
    }
    /// Sign in, with proofs for our seats in this party. If we have none here, with the token for this code, if any.
    fn answer(&self, party: Option<&str>, friends_nonce: &str, hosts_nonce: &str) -> ClientMsg {
        let (version, name) = (PROTOCOL_VERSION, self.name.clone());
        let proofs: Vec<String> = match (&self.back, party) {
            (Some(back), Some(party)) => {
                let claim = Claim { code: &back.code, party, friends_nonce, hosts_nonce };
                back.seats.of(party).filter_map(|t| claim.proof(Side::Friend, &util::hash_token(t))).collect()
            }
            _ => vec![],
        };
        if proofs.is_empty() { ClientMsg::Hello { version, name, token: self.token.clone() } } else { ClientMsg::Claim { version, name, proofs } }
    }

    /// Connect, say hello, and pump until the connection ends.
    async fn once(&mut self, attempt: &mut u32) -> End {
        let cfg = WebSocketConfig::default().max_message_size(Some(32 << 20)).max_frame_size(Some(32 << 20));
        let connecting = connect_async_tls_with_config(self.url.as_str(), Some(cfg), true, Some(Connector::Rustls(self.tls.clone())));
        let connecting = tokio::time::timeout(CONNECT_TIMEOUT, connecting);
        tokio::pin!(connecting);
        let connected = loop {
            tokio::select! {
                biased;
                // Once the game has let go of this link it must not sign in: that would throw out its successor.
                // Orders from before the hello are stale, as in `run`.
                o = self.orders.recv() => if o.is_none() { return End::Stopped },
                c = &mut connecting => break c,
            }
        };
        if self.orders.is_closed() {
            return End::Stopped;
        }
        let ws = match connected {
            Err(_) => return End::Lost("The server did not answer.".into()),
            Ok(Err(e)) => return End::Lost(friendly(&e)),
            Ok(Ok((ws, _))) => ws,
        };
        let (mut sink, mut stream) = ws.split();
        let hello = ClientMsg::Hello { version: PROTOCOL_VERSION, name: self.name.clone(), token: self.token.clone() };
        let nonce = util::new_id();
        let hello = if self.back.is_some() { ClientMsg::Knock { nonce: nonce.clone() } } else { hello };
        // The proofs that we expect in return for ours, with the token they are about.
        let mut claims: Vec<(String, String)> = vec![];
        let mut knocked = false;
        // Whose seat we are in.
        let mut me = String::new();
        if let Err(e) = sink.send(text(&hello)).await {
            return End::Lost(friendly(&e));
        }
        let mut welcomed = false;
        let mut fatal: Option<(String, String)> = None;
        let born = Instant::now();
        let mut last_heard = Instant::now();
        let mut ping = tokio::time::interval(PING_EVERY);
        loop {
            tokio::select! {
                o = self.orders.recv(), if welcomed => {
                    let Some(m) = o else {
                        let _ = tokio::time::timeout(Duration::from_millis(500), sink.close()).await;
                        return End::Stopped;
                    };
                    if let Err(e) = sink.send(text(&m)).await { return End::Lost(friendly(&e)) }
                }
                _ = ping.tick() => {
                    if last_heard.elapsed() > SILENCE { return End::Lost("The connection went quiet.".into()) }
                    if self.orders.is_closed() { return End::Stopped }
                    let stamp = (born.elapsed().as_micros() as u64).to_be_bytes();
                    if sink.send(Message::Ping(Bytes::copy_from_slice(&stamp))).await.is_err() { return End::Lost("Connection lost.".into()) }
                }
                m = stream.next() => {
                    last_heard = Instant::now();
                    match m {
                        Some(Ok(Message::Text(t))) => {
                            let Ok(json) = serde_json::from_str::<Value>(&t) else { continue };
                            let typed = serde_json::from_str::<ServerMsg>(&t).ok().map(Box::new);
                            let e = match typed.as_deref() {
                                Some(ServerMsg::Door { party, nonce: theirs }) if self.back.is_some() && !knocked => {
                                    knocked = true;
                                    claims = self.claims(party.as_deref(), &nonce, theirs);
                                    let answer = self.answer(party.as_deref(), &nonce, theirs);
                                    if let Err(e) = sink.send(text(&answer)).await { return End::Lost(friendly(&e)) }
                                    continue;
                                }
                                Some(ServerMsg::SeatProof { proof }) if !welcomed => {
                                    me = claims.iter().find(|c| c.0 == *proof).map(|c| c.1.clone()).unwrap_or_default();
                                    continue;
                                }
                                // Only somebody who knows our seat can have given it back to us.
                                Some(ServerMsg::Welcome { token, .. }) if token.is_empty() && me.is_empty() => {
                                    return End::Final { code: "online_wrong_party".into(), reason: "That game is not the one it says it is. Ask your friend for the code again.".into() };
                                }
                                Some(ServerMsg::Welcome { player, token, resumed, .. }) => {
                                    (welcomed, self.ever_connected, *attempt) = (true, true, 0);
                                    let claimed = token.is_empty();
                                    if !claimed {
                                        self.token = Some(token.clone());
                                        me = token.clone();
                                    }
                                    Event::Connected { player: *player, token: me.clone(), claimed, resumed: *resumed }
                                }
                                Some(ServerMsg::Party { party, .. }) => {
                                    if let Some(b) = &mut self.back {
                                        b.seats.add(party, &b.at, &me);
                                    }
                                    Event::Message { json, typed }
                                }
                                Some(ServerMsg::Error { code, message }) if matches!(code.as_str(), "version_mismatch" | "replaced" | "kicked" | "bad_hello") => {
                                    fatal = Some((code.clone(), message.clone()));
                                    continue;
                                }
                                _ => Event::Message { json, typed },
                            };
                            if self.events.send(e).is_err() { return End::Stopped }
                        }
                        Some(Ok(Message::Pong(p))) => {
                            if let Ok(b) = <[u8; 8]>::try_from(p.as_ref()) {
                                let sent = Duration::from_micros(u64::from_be_bytes(b));
                                let _ = self.events.send(Event::Latency(born.elapsed().saturating_sub(sent)));
                            }
                        }
                        Some(Ok(Message::Close(_))) | None => return ended(fatal, "The server closed the connection."),
                        Some(Err(e)) => return ended(fatal, &friendly(&e)),
                        Some(Ok(_)) => {}
                    }
                }
            }
        }
    }
}

fn ended(fatal: Option<(String, String)>, why: &str) -> End {
    match fatal {
        Some((code, reason)) => End::Final { code, reason },
        None => End::Lost(why.into()),
    }
}

fn text(m: &ClientMsg) -> Message {
    Message::text(serde_json::to_string(m).expect("protocol messages always serialise"))
}

fn friendly(e: &tokio_tungstenite::tungstenite::Error) -> String {
    use tokio_tungstenite::tungstenite::Error as E;
    match e {
        E::Io(e) if e.kind() == std::io::ErrorKind::ConnectionRefused => "Nobody is listening at that address.".into(),
        E::Io(e) => format!("Connection problem: {e}"),
        E::Http(r) if r.status().as_u16() == 503 => "The server is full.".into(),
        E::Http(r) => format!("That address is not a Tusk & Tide server ({}).", r.status()),
        E::Url(_) => "That address does not look right.".into(),
        E::ConnectionClosed | E::AlreadyClosed => "The server closed the connection.".into(),
        e => format!("Connection problem: {e}"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn create() -> ClientMsg {
        let c = Climber::new(tt_core::schema::Class::Hyrax);
        let (mode, story) = (Mode::Standard, c.story);
        ClientMsg::CreateRoom {
            class: c.class,
            extinction: 0,
            seed: None,
            public: false,
            mode,
            modifiers: vec![],
            endless: false,
            bond: 5,
            loadout: c.loadout,
            story,
        }
    }
    use tt_server::{Config, Embedded};

    fn wait(l: &Link, mut f: impl FnMut(&Event) -> bool) -> Event {
        let end = Instant::now() + Duration::from_secs(10);
        loop {
            let e = l.rx.recv_timeout(end.saturating_duration_since(Instant::now())).expect("event in time");
            if f(&e) {
                return e;
            }
        }
    }
    fn local(cfg: Config) -> Embedded {
        Embedded::start_with("127.0.0.1:0".parse().unwrap(), cfg).unwrap()
    }

    #[test]
    fn urls() {
        let n = |s| normalise_url(s);
        assert_eq!(n("play.example.com").unwrap(), "wss://play.example.com");
        assert_eq!(n(" HTTPS://play.example.com/ ").unwrap(), "wss://play.example.com");
        assert_eq!(n("192.168.1.5").unwrap(), "ws://192.168.1.5:7777");
        assert_eq!(n("::1").unwrap(), "ws://[::1]:7777");
        assert_eq!(n("localhost").unwrap(), "ws://localhost:7777");
        assert_eq!(n("box:9000").unwrap(), "ws://box:9000");
        assert_eq!(n("ws://box:9000/x").unwrap(), "ws://box:9000/x");
        for bad in ["", "ftp://x", "a b", "wss://"] {
            assert_eq!(n(bad), None, "{bad}");
        }
        assert_eq!(backoff(1), Duration::from_millis(500));
        assert_eq!(backoff(30), Duration::from_secs(15));
    }

    #[test]
    fn reconnects_with_its_token_after_a_server_restart() {
        let dir = tempfile::tempdir().unwrap();
        let server = local(Config::embedded(dir.path().into()));
        let addr = server.addr();
        let link = Link::open(format!("ws://{addr}"), "Pip".into(), None).unwrap();
        let Event::Connected { player, resumed, .. } = wait(&link, |e| matches!(e, Event::Connected { .. })) else { unreachable!() };
        assert!(!resumed);
        link.send(create());
        wait(&link, |e| matches!(e, Event::Message { json, .. } if json["t"] == "lobby"));
        std::thread::sleep(Duration::from_millis(1200)); // let it save
        server.stop();
        wait(&link, |e| matches!(e, Event::Reconnecting { .. }));
        let _server = Embedded::start(addr, dir.path()).unwrap();
        let Event::Connected { player: again, resumed, .. } = wait(&link, |e| matches!(e, Event::Connected { .. })) else { unreachable!() };
        assert_eq!((again, resumed), (player, true));
        wait(&link, |e| matches!(e, Event::Message { json, .. } if json["t"] == "lobby"));
    }

    /// Give up while the line is slow, sign in again on a better one: the old attempt must stay away.
    #[test]
    fn a_dropped_link_does_not_sign_in_later() {
        let server = local(Config::default());
        let upstream = server.addr();
        let (tell, told) = std_mpsc::channel();
        std::thread::spawn(move || {
            let l = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
            tell.send(l.local_addr().unwrap().port()).unwrap();
            let (mut c, _) = l.accept().unwrap();
            tell.send(0).unwrap();
            std::thread::sleep(Duration::from_millis(800));
            let mut up = std::net::TcpStream::connect(upstream).unwrap();
            let (mut c2, mut up2) = (c.try_clone().unwrap(), up.try_clone().unwrap());
            std::thread::spawn(move || std::io::copy(&mut up2, &mut c2));
            let _ = std::io::copy(&mut c, &mut up);
        });
        let slow = format!("ws://127.0.0.1:{}", told.recv().unwrap());
        let url = format!("ws://{upstream}");
        let first = Link::open(url.clone(), "Pip".into(), None).unwrap();
        let Event::Connected { token, .. } = wait(&first, |e| matches!(e, Event::Connected { .. })) else { unreachable!() };
        first.send(create());
        wait(&first, |e| matches!(e, Event::Message { json, .. } if json["t"] == "lobby"));

        let old = Link::open(slow, "Pip".into(), Some(token.clone())).unwrap();
        told.recv().unwrap(); // it is connecting
        drop(old);
        let new = Link::open(url, "Pip".into(), Some(token)).unwrap();
        wait(&new, |e| matches!(e, Event::Connected { resumed: true, .. }));
        let end = Instant::now() + Duration::from_millis(1500);
        while let Ok(e) = new.rx.recv_timeout(end.saturating_duration_since(Instant::now())) {
            assert!(!matches!(e, Event::Reconnecting { .. } | Event::Disconnected { .. }), "thrown out by the old link");
        }
    }

    #[test]
    fn gives_up_when_nobody_answers() {
        let link = Link::open("ws://127.0.0.1:1".into(), "Pip".into(), None).unwrap();
        let Event::Disconnected { code, reason } = wait(&link, |e| matches!(e, Event::Disconnected { .. })) else { unreachable!() };
        assert_eq!(code, "unreachable");
        assert!(reason.contains("Nobody"), "{reason}");
    }

    /// The real TLS path, against a TLS terminator in front of a real server.
    #[test]
    fn speaks_wss() {
        let server = local(Config::default());
        let upstream = server.addr();
        let cert = rcgen::generate_simple_self_signed(vec!["localhost".into()]).unwrap();
        let mut roots = rustls::RootCertStore::empty();
        roots.add(cert.cert.der().clone()).unwrap();
        let key = rustls::pki_types::PrivatePkcs8KeyDer::from(cert.signing_key.serialize_der());
        let tls = rustls::ServerConfig::builder_with_provider(crypto())
            .with_safe_default_protocol_versions()
            .unwrap()
            .with_no_client_auth()
            .with_single_cert(vec![cert.cert.der().clone()], key.into())
            .unwrap();
        let (tell, told) = std_mpsc::channel();
        std::thread::spawn(move || {
            let rt = tokio::runtime::Builder::new_current_thread().enable_all().build().unwrap();
            rt.block_on(async {
                let l = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
                tell.send(l.local_addr().unwrap().port()).unwrap();
                let acceptor = tokio_rustls::TlsAcceptor::from(Arc::new(tls));
                loop {
                    let Ok(mut c) = acceptor.accept(l.accept().await.unwrap().0).await else { continue };
                    let mut up = tokio::net::TcpStream::connect(upstream).await.unwrap();
                    let _ = tokio::io::copy_bidirectional(&mut c, &mut up).await;
                }
            });
        });
        let url = format!("wss://localhost:{}", told.recv().unwrap());
        // Not trusted by the public roots...
        let stranger = Link::open(url.clone(), "Pip".into(), None).unwrap();
        wait(&stranger, |e| matches!(e, Event::Reconnecting { reason, .. } if reason.contains("certificate")));
        drop(stranger);
        // ...but fine once it is.
        let link = Link::start(url, "Pip".into(), None, None, tls_with_roots(roots)).unwrap();
        wait(&link, |e| matches!(e, Event::Connected { .. }));
    }
}
