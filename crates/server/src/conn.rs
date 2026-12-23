//! One task per client connection: HTTP health check or WebSocket, hello, then pumping messages.
use crate::{
    claim::{self, Claim, HostId, Side},
    config::TrustProxy,
    door::Door,
    hub::{Hub, RoomHandle, Slot},
    room::{Out, RoomMsg, Seat, encode},
    rules::RoomOptions,
    util::{self, Bucket},
};
use futures_util::{SinkExt, StreamExt, stream::SplitSink};
use std::{
    net::IpAddr,
    sync::Arc,
    time::{Duration, Instant},
};
use tokio::{
    io::AsyncWriteExt,
    net::TcpStream,
    sync::{Notify, mpsc, oneshot},
    time::timeout,
};
use tokio_tungstenite::{
    WebSocketStream,
    tungstenite::{
        Message, Utf8Bytes,
        protocol::{CloseFrame, WebSocketConfig, frame::coding::CloseCode},
    },
};
use tt_core::protocol::*;

/// For each step before a client is signed in.
const HANDSHAKE: Duration = Duration::from_secs(5);
const WRITE_STALL: Duration = Duration::from_secs(10);

/// `peer` is what the door makes of the address the connection comes from; nothing else is to look at that.
pub async fn handle(hub: Arc<Hub>, tcp: TcpStream, peer: IpAddr, door: Arc<Door>) {
    let _alive = hub.alive_guard();
    let Some(_socket) = hub.admit_socket(peer, door.sockets_per_ip(&hub.cfg)) else { return };
    // Nobody is told anything before they have said hello, so a shutdown need not wait for them.
    let mut shutdown = hub.shutdown.subscribe();
    let welcome = tokio::select! {
        w = welcome(&hub, tcp, peer, &door) => w,
        _ = shutdown.wait_for(|s| *s) => return,
    };
    if let Some((ws, ip, _slot)) = welcome {
        session(hub, ws, ip, door).await;
    }
}

/// Answer plain HTTP, or turn the connection into a WebSocket.
async fn welcome(hub: &Arc<Hub>, mut tcp: TcpStream, peer: IpAddr, door: &Door) -> Option<(Ws, IpAddr, Slot)> {
    let _ = tcp.set_nodelay(true);
    let head = timeout(HANDSHAKE, peek_head(&tcp)).await.ok()??;
    if !header(&head, "upgrade").is_some_and(|v| v.eq_ignore_ascii_case("websocket")) {
        let _ = timeout(HANDSHAKE, plain_http(hub, &mut tcp, &head)).await;
        return None;
    }
    // Our game says nothing like this, but every page that somebody on this computer looks at can try to connect here.
    if hub.cfg.at_home && header(&head, "origin").is_some_and(|o| o.to_ascii_lowercase().starts_with("http")) {
        let _ = timeout(HANDSHAKE, respond(&mut tcp, &head, "403 Forbidden", "text/plain", "Not for web pages\n")).await;
        return None;
    }
    let ip = client_ip(door.trust(&hub.cfg), &head, peer);
    let slot = match hub.admit(ip, door.connections_per_ip(&hub.cfg)) {
        Ok(s) => s,
        Err(why) => {
            tracing::warn!(%ip, why, "connection refused");
            let _ = timeout(HANDSHAKE, respond(&mut tcp, &head, "503 Service Unavailable", "text/plain", why)).await;
            return None;
        }
    };
    let max = hub.cfg.max_message;
    let ws_cfg = WebSocketConfig::default().max_message_size(Some(max)).max_frame_size(Some(max)).read_buffer_size(8 * 1024);
    match timeout(HANDSHAKE, tokio_tungstenite::accept_async_with_config(tcp, Some(ws_cfg))).await {
        Ok(Ok(ws)) => return Some((ws, ip, slot)),
        Ok(Err(error)) => tracing::debug!(%ip, %error, "bad websocket handshake"),
        Err(_) => {}
    }
    None
}

// ------------------------------------------------------------------------ http

/// Look at the request head without consuming it.
async fn peek_head(tcp: &TcpStream) -> Option<String> {
    let mut buf = vec![0u8; 8192];
    let mut pause = Duration::from_millis(5);
    loop {
        let n = tcp.peek(&mut buf).await.ok()?;
        if n == 0 {
            return None;
        }
        if buf[..n].windows(4).any(|w| w == b"\r\n\r\n") {
            return Some(String::from_utf8_lossy(&buf[..n]).into_owned());
        }
        if n == buf.len() {
            return None;
        }
        // Peeking at a head that is not all there returns at once, so look less and less often.
        tokio::time::sleep(pause).await;
        pause = (pause * 2).min(Duration::from_millis(200));
    }
}

fn header<'a>(head: &'a str, name: &str) -> Option<&'a str> {
    head.lines().skip(1).take_while(|l| !l.is_empty()).find_map(|l| {
        let (k, v) = l.split_once(':')?;
        k.trim().eq_ignore_ascii_case(name).then(|| v.trim())
    })
}

/// Only the header our own proxy sets counts: a client can send all the others itself.
fn client_ip(trust: TrustProxy, head: &str, peer: IpAddr) -> IpAddr {
    let fwd = match trust {
        TrustProxy::No => None,
        TrustProxy::Fly => header(head, "fly-client-ip"),
        // The last entry is the one our proxy added.
        TrustProxy::Xff => header(head, "x-forwarded-for").and_then(|v| v.rsplit(',').next()),
    };
    fwd.and_then(|v| v.trim().parse().ok()).unwrap_or(peer)
}

async fn plain_http(hub: &Hub, tcp: &mut TcpStream, head: &str) -> std::io::Result<()> {
    let path = head.split_whitespace().nth(1).unwrap_or("/");
    match path.split('?').next().unwrap_or("/") {
        "/health" => {
            let (connections, rooms) = hub.counts();
            let body = serde_json::json!({ "status": "ok", "version": env!("CARGO_PKG_VERSION"), "protocol": PROTOCOL_VERSION, "connections": connections, "rooms": rooms });
            respond(tcp, head, "200 OK", "application/json", &body.to_string()).await
        }
        "/" => respond(tcp, head, "200 OK", "text/plain", "Tusk & Tide server. Point the game at this address to play.\n").await,
        _ => respond(tcp, head, "404 Not Found", "text/plain", "Not found\n").await,
    }
}

async fn respond(tcp: &mut TcpStream, head: &str, status: &str, kind: &str, body: &str) -> std::io::Result<()> {
    // Consume what was peeked, so closing the socket does not reset the connection.
    let mut sink = vec![0u8; head.len()];
    let _ = tcp.try_read(&mut sink);
    let r = format!("HTTP/1.1 {status}\r\nContent-Type: {kind}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}", body.len());
    tcp.write_all(r.as_bytes()).await?;
    tcp.shutdown().await
}

// --------------------------------------------------------------------- session

type Ws = WebSocketStream<TcpStream>;

/// Drain the queue to the socket; pings keep the connection and its proxies awake.
async fn writer(mut sink: SplitSink<Ws, Message>, mut rx: mpsc::Receiver<Utf8Bytes>, every: Duration, dead: Arc<Notify>) {
    let mut ping = tokio::time::interval_at(tokio::time::Instant::now() + every, every);
    loop {
        let m = tokio::select! {
            m = rx.recv() => match m { Some(t) => Message::Text(t), None => break },
            _ = ping.tick() => Message::Ping(Default::default()),
        };
        // An empty text frame is the internal signal to finish.
        if matches!(&m, Message::Text(t) if t.is_empty()) {
            break;
        }
        if !matches!(timeout(WRITE_STALL, sink.send(m)).await, Ok(Ok(()))) {
            dead.notify_one();
            return;
        }
    }
    let bye = CloseFrame { code: CloseCode::Away, reason: "bye".into() };
    let _ = timeout(Duration::from_secs(2), sink.send(Message::Close(Some(bye)))).await;
}

struct Session {
    hub: Arc<Hub>,
    out: Out,
    id: PlayerId,
    name: String,
    token_hash: String,
    ip: IpAddr,
    /// In a game at home: from the computer it runs on.
    local: bool,
    door: Arc<Door>,
}

async fn session(hub: Arc<Hub>, ws: Ws, ip: IpAddr, door: Arc<Door>) {
    let (sink, mut stream) = ws.split();
    let (tx, rx) = mpsc::channel(hub.cfg.send_queue.max(8));
    let out = Out { conn: hub.next_conn_id(), tx, kill: Arc::new(Notify::new()) };
    let writer = tokio::spawn(writer(sink, rx, hub.cfg.heartbeat, out.kill.clone()));

    let mut shutdown = hub.shutdown.subscribe();
    let mut knock = None;
    let hello = timeout(HANDSHAKE, async {
        while let Some(Ok(m)) = stream.next().await {
            match m {
                Message::Text(t) if knock.is_none() => match serde_json::from_str(&t) {
                    Ok(ClientMsg::Knock { nonce, party }) => {
                        let (k, answer) = Knock::new(&hub, &door, nonce, party)?;
                        out.send_msg(&answer);
                        knock = Some(k);
                    }
                    _ => return Some(t),
                },
                Message::Text(t) => return Some(t),
                Message::Ping(_) | Message::Pong(_) => {}
                _ => return None,
            }
        }
        None
    });
    let hello = tokio::select! {
        h = hello => h.ok().flatten(),
        _ = shutdown.wait_for(|s| *s) => None,
    };

    let known = hello.as_deref().map(|h| {
        let (name, how) = check_hello(h)?;
        let (seat, token) = match how {
            Way::Token(token) => (None, token),
            // To make somebody new of whoever fails would be just what a stranger in between hopes for.
            Way::Claim { key, proof, token } => {
                let k = knock.filter(|k| k.holds(&key, &proof)).ok_or((claim::WRONG.0, claim::WRONG.1.to_string()))?;
                (hub.claim(&k.room, &key, &out), token)
            }
        };
        Ok((name, seat.unwrap_or_else(|| hub.sign_in(token, door.is_home(), &out))))
    });
    let me = match known {
        None => None,
        Some(Err((code, message))) => {
            out.error(code, message);
            None
        }
        Some(Ok((name, w))) => {
            out.send_msg(&ServerMsg::Welcome { player: w.id, token: w.token, version: PROTOCOL_VERSION, resumed: w.room.is_some() });
            let local = hub.cfg.at_home && door.is_main() && ip.is_loopback();
            tracing::info!(%ip, player = w.id, %name, resumed = w.room.is_some(), "signed in");
            if let Some(room) = &w.room {
                // Shown before anything else is asked for: otherwise the old room could turn up after a new one that was
                // asked for in the same breath, and the client would take the old one for the place where it is.
                let (done, shown) = oneshot::channel();
                let _ = room.tx.send(RoomMsg::Resume { id: w.id, out: out.clone(), local, done }).await;
                let _ = shown.await;
            }
            Some(Session { hub: hub.clone(), out: out.clone(), id: w.id, name, token_hash: w.token_hash, ip, local, door })
        }
    };

    if let Some(me) = me {
        me.door.signed_in(out.conn, me.ip, me.id);
        me.pump(&mut stream).await;
        me.door.gone(out.conn);
        if let Some(room) = hub.sign_out(me.id, out.conn) {
            let _ = room.tx.send(RoomMsg::Gone { id: me.id, conn: out.conn }).await;
        }
        tracing::info!(player = me.id, "signed out");
    }
    // Let queued words (such as the reason for a kick) out before closing.
    let abort = writer.abort_handle();
    let _ = out.tx.try_send(Utf8Bytes::default());
    if timeout(Duration::from_secs(3), writer).await.is_err() {
        abort.abort();
    }
}

/// Somebody at the door who has asked which party this is.
struct Knock {
    host: HostId,
    room: String,
    party: Option<String>,
    friends_nonce: String,
    hosts_nonce: String,
}
impl Knock {
    /// Also the answer: which party this is, and proof of it. `None`: the way they have come is closed.
    fn new(hub: &Hub, door: &Door, friends_nonce: String, party: Option<String>) -> Option<(Knock, ServerMsg)> {
        // Whoever comes back may have a seat in a room that the host has left.
        let room = door.leads_to().map(|led| party.and_then(|p| hub.room_of_party(&p)).unwrap_or(led)).unwrap_or_default();
        // Without a home there is no room either, and so nothing is ever signed or accepted.
        let host = if door.is_home() { door.host()? } else { HostId::default() };
        let key = hub.party_key(&room);
        let mut k = Knock { host, room, party: key.as_deref().and_then(claim::public), friends_nonce, hosts_nonce: util::new_id() };
        let proof = key.and_then(|key| k.about()?.sign(Side::Host, &key));
        if proof.is_none() {
            k.party = None; // they have sent nonsense
        }
        let answer = ServerMsg::Door { party: k.party.clone(), nonce: k.hosts_nonce.clone(), proof: proof.unwrap_or_default() };
        Some((k, answer))
    }
    fn about(&self) -> Option<Claim<'_>> {
        Some(Claim { host: &self.host, party: self.party.as_deref()?, friends_nonce: &self.friends_nonce, hosts_nonce: &self.hosts_nonce })
    }
    fn holds(&self, key: &str, proof: &str) -> bool {
        self.about().is_some_and(|c| c.holds(Side::Friend, key, proof))
    }
}

fn no_room(code: &str) -> (&'static str, String) {
    ("no_such_room", format!("There is no room {code}."))
}

enum Way {
    Token(Option<String>),
    /// `token`: what counts if the key opens nothing.
    Claim {
        key: String,
        proof: String,
        token: Option<String>,
    },
}

/// The version is checked before the rest of the message is understood, so that an old client gets
/// a useful answer whatever else has changed.
fn check_hello(text: &str) -> Result<(String, Way), (&'static str, String)> {
    let bad = || ("bad_hello", "The first message must be a hello.".to_string());
    let v: serde_json::Value = serde_json::from_str(text).map_err(|_| bad())?;
    if v["t"] != "hello" && v["t"] != "claim" {
        return Err(bad());
    }
    let theirs = v["version"].as_u64().ok_or_else(bad)?;
    if theirs != u64::from(PROTOCOL_VERSION) {
        let who = if theirs < u64::from(PROTOCOL_VERSION) {
            "Your game is older than this server. Please update the game."
        } else {
            "Your game is newer than this server. The server needs an update."
        };
        return Err(("version_mismatch", format!("{who} (game protocol {theirs}, server {PROTOCOL_VERSION})")));
    }
    let sound = |t: &String| t.len() <= 128;
    match serde_json::from_value(v) {
        Ok(ClientMsg::Hello { name, token, .. }) => Ok((util::clean_name(&name), Way::Token(token.filter(sound)))),
        Ok(ClientMsg::Claim { name, key, proof, token, .. }) => Ok((util::clean_name(&name), Way::Claim { key, proof, token: token.filter(sound) })),
        _ => Err(bad()),
    }
}

impl Session {
    async fn pump(&self, stream: &mut futures_util::stream::SplitStream<Ws>) {
        let rate = self.hub.cfg.messages_per_sec;
        let (mut all, mut chat) = (Bucket::new(rate, rate * 2.0), Bucket::new(1.0, 5.0));
        let (mut rooms, mut boards) = (Bucket::new(0.5, 6.0), Bucket::new(2.0, 20.0));
        let mut strikes = 0.0f32;
        let mut last_scold: Option<Instant> = None;
        let mut shutdown = self.hub.shutdown.subscribe();
        let silence = self.hub.cfg.heartbeat * 3;
        loop {
            let m = tokio::select! {
                m = timeout(silence, stream.next()) => m,
                _ = self.out.kill.notified() => return,
                () = async { drop(shutdown.wait_for(|s| *s).await) } => {
                    self.out.error("server_restarting", "The server is restarting. You will be reconnected.");
                    return;
                }
            };
            let text = match m {
                Ok(Some(Ok(Message::Text(t)))) => t,
                Ok(Some(Ok(Message::Ping(_) | Message::Pong(_)))) => {
                    if all.take() {
                        continue;
                    } else {
                        strikes += 1.0;
                        if strikes > 100.0 { return } else { continue }
                    }
                }
                Ok(Some(Ok(Message::Binary(_)))) => Utf8Bytes::from_static("binary"),
                Ok(Some(Err(error))) => {
                    tracing::debug!(player = self.id, %error, "connection error");
                    return;
                }
                Ok(Some(Ok(_)) | None) | Err(_) => return,
            };
            let problem = if !all.take() {
                Some(("rate_limited", "Slow down a little."))
            } else {
                match serde_json::from_str::<ClientMsg>(&text) {
                    Err(_) => {
                        strikes += 9.0; // eleven unreadable messages and you are out
                        Some(("bad_message", "The server did not understand that."))
                    }
                    Ok(m) => {
                        let bucket = match &m {
                            ClientMsg::Chat { .. } | ClientMsg::Emote { .. } | ClientMsg::Ping { .. } => Some(&mut chat),
                            ClientMsg::CreateRoom { .. } | ClientMsg::JoinRoom { .. } | ClientMsg::QuickPlay { .. } | ClientMsg::ListRooms => Some(&mut rooms),
                            ClientMsg::GetDaily { .. } | ClientMsg::GetWeekly { .. } => Some(&mut boards),
                            _ => None,
                        };
                        if bucket.is_none_or(Bucket::take) {
                            strikes = (strikes - 0.2).max(0.0);
                            self.message(m).await;
                            None
                        } else {
                            Some(("rate_limited", "Slow down a little."))
                        }
                    }
                }
            };
            // Its screen waits for an answer to every one of these.
            let waiting = problem.is_some() && (text.contains("\"get_daily\"") || text.contains("\"get_weekly\""));
            if let Some((code, message)) = problem {
                strikes += 1.0;
                if strikes > 100.0 {
                    tracing::warn!(player = self.id, "too many bad messages; disconnecting");
                    self.out.error("kicked", "Too many bad messages.");
                    return;
                }
                if last_scold.is_none_or(|t| t.elapsed() > Duration::from_millis(500)) {
                    last_scold = Some(Instant::now());
                    self.out.error(code, message);
                    // Whatever was dropped, the client's screen should match the game again.
                    if let Some(room) = self.hub.room_of(self.id) {
                        let _ = room.tx.send(RoomMsg::Show { id: self.id }).await;
                    }
                } else if waiting {
                    self.out.error(code, message);
                }
            }
        }
    }

    /// Where guests of a game at somebody's home are led to; "" while the host has no room.
    fn host_room(&self) -> Option<String> {
        self.door.leads_to().map(|code| if self.hub.room(&code).is_some() { code } else { String::new() })
    }

    fn seat(&self, climber: Climber) -> Seat {
        let mut s = Seat::new(self.id, self.name.clone(), climber, self.token_hash.clone(), Some(self.out.clone()));
        s.local = self.local;
        s
    }

    async fn message(&self, m: ClientMsg) {
        match m {
            ClientMsg::Heartbeat | ClientMsg::Hello { .. } => {}
            ClientMsg::ListRooms => {
                let here = self.host_room();
                // Others in the house may have rooms of their own here, which are none of a guest's business.
                let rooms = if here.is_some() { vec![] } else { self.hub.public_rooms() };
                self.out.send_msg(&ServerMsg::Rooms { rooms, here });
            }
            ClientMsg::SeatKey { key } => {
                if self.hub.cfg.at_home
                    && claim::is_key(&key)
                    && let Some(room) = self.hub.set_key(self.id, &key)
                {
                    let _ = room.tx.send(RoomMsg::Key { id: self.id, key }).await;
                }
            }
            // The rooms in a friend's game are the friend's: strangers must not crowd out the run saved there.
            ClientMsg::CreateRoom { .. } if self.door.is_home() => self.out.error("not_here", "Only the host can open a room here."),
            ClientMsg::CreateRoom { class, extinction, seed, public, mode, modifiers, endless, bond, loadout, story } => {
                let climber = Climber { class, bond, loadout, story };
                self.create(self.seat(climber), RoomOptions { extinction, seed, public, mode, modifiers, endless }).await;
            }
            ClientMsg::JoinRoom { code, class, bond, loadout, story } => {
                let climber = Climber { class, bond, loadout, story };
                let code = util::clean_code(&code);
                let joined = if self.host_room().is_some_and(|here| here != code) { Err(no_room(&code)) } else { self.join(&code, self.seat(climber)).await };
                if let Err((code, message)) = joined {
                    self.out.error(code, message);
                }
            }
            ClientMsg::QuickPlay { class, bond, loadout, story } => {
                let climber = Climber { class, bond, loadout, story };
                if let Some(code) = self.host_room() {
                    let joined = match code.as_str() {
                        code if !code.is_empty() => self.join(code, self.seat(climber)).await,
                        _ => Err(("no_such_room", "The host has no room open right now.".into())),
                    };
                    if let Err((code, message)) = joined {
                        self.out.error(code, message);
                    }
                    return;
                }
                let current = self.hub.room_of(self.id).map(|r| crate::hub::lock(&r.meta).info.code.clone());
                // Strange rules are for those who have seen them: Custom rooms are only on the list.
                for r in self.hub.public_rooms().into_iter().filter(|r| r.mode != Mode::Custom && Some(&r.code) != current.as_ref()).take(10) {
                    if self.join(&r.code, self.seat(climber.clone())).await.is_ok() {
                        return;
                    }
                }
                self.create(self.seat(climber), RoomOptions { public: true, ..RoomOptions::default() }).await;
            }
            ClientMsg::GetDaily { date } => self.board(Mode::Daily, &date, ("bad_date", "There is no leaderboard for that day.")),
            ClientMsg::GetWeekly { week } => self.board(Mode::Weekly, &week, ("bad_week", "There is no leaderboard for that week.")),
            ClientMsg::RemovePlayer { player } => match self.hub.room_of(self.id) {
                Some(room) => drop(room.tx.send(RoomMsg::Remove { by: self.id, id: player }).await),
                None => self.out.error("not_in_room", "You are not in a room."),
            },
            ClientMsg::LeaveRoom => {
                // `Left` is the last word on the old room, so wait until it has fallen silent.
                self.leave_behind(self.hub.room_of(self.id)).await;
                self.out.send_msg(&ServerMsg::Left);
            }
            m => match self.hub.room_of(self.id) {
                Some(room) => {
                    let _ = room.tx.send(RoomMsg::Client { id: self.id, msg: m }).await;
                }
                None => self.out.error("not_in_room", "You are not in a room."),
            },
        }
    }

    fn board(&self, mode: Mode, period: &str, unknown: (&str, &str)) {
        match self.hub.boards(mode).map(|b| b.show(period, &self.token_hash, util::unix_now())) {
            None => self.out.error("not_offered", "Only online servers keep a leaderboard."),
            Some(Some(m)) => self.out.send(encode(&m)),
            Some(None) => self.out.error(unknown.0, unknown.1),
        }
    }

    async fn create(&self, seat: Seat, opts: RoomOptions) {
        let (ip, idle) = self.door.opener(self.ip, &self.hub.cfg);
        match self.hub.create_room(opts, seat, ip, idle) {
            Ok((_, old)) => self.leave_behind(old).await,
            Err(m) => self.out.error("server_full", m),
        }
    }

    async fn join(&self, code: &str, seat: Seat) -> Result<(), (&'static str, String)> {
        let gone = || no_room(code);
        let room = self.hub.room(code).ok_or_else(gone)?;
        let (reply, answer) = oneshot::channel();
        room.tx.send(RoomMsg::Join { seat, reply }).await.map_err(|_| gone())?;
        answer.await.map_err(|_| gone())??;
        let old = self.hub.seat(self.id, code);
        self.leave_behind(old).await;
        Ok(())
    }

    async fn leave_behind(&self, old: Option<RoomHandle>) {
        if let Some(old) = old {
            let (done, left) = oneshot::channel();
            let _ = old.tx.send(RoomMsg::Leave { id: self.id, done }).await;
            let _ = left.await;
        }
    }
}
