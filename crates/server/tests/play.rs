//! Real servers, real sockets, bots that know only the public protocol.
use futures_util::{SinkExt, StreamExt};
use serde_json::Value;
use std::{path::Path, time::Duration};
use tokio::{
    io::{AsyncReadExt, AsyncWriteExt},
    net::TcpStream,
    time::{Instant, timeout},
};
use tokio_tungstenite::{
    MaybeTlsStream, WebSocketStream, connect_async,
    tungstenite::{Message, client::IntoClientRequest},
};
use tt_core::{protocol::*, schema::*};
use tt_server::{Config, Embedded, TrustProxy, delete_saved_rooms, saved_runs};

fn server(cfg: Config) -> Embedded {
    Embedded::start_with("127.0.0.1:0".parse().unwrap(), cfg).unwrap()
}
fn on_disk(dir: &Path) -> Config {
    Config { data_dir: Some(dir.into()), ..Config::default() }
}

/// What a host may choose.
#[derive(Default)]
struct Rules {
    extinction: i32,
    seed: Option<String>,
    public: bool,
    mode: Mode,
    modifiers: Vec<Id>,
    endless: bool,
}
fn create(class: Class, bond: i32, f: impl FnOnce(&mut Rules)) -> ClientMsg {
    let mut r = Rules::default();
    f(&mut r);
    let Rules { extinction, seed, public, mode, modifiers, endless } = r;
    ClientMsg::CreateRoom { class, extinction, seed, public, mode, modifiers, endless, bond, loadout: String::new(), story: StoryProgress::default() }
}
fn join_room(code: String, class: Class, bond: i32) -> ClientMsg {
    ClientMsg::JoinRoom { code, class, bond, loadout: String::new(), story: StoryProgress::default() }
}
fn quick_play(class: Class, bond: i32) -> ClientMsg {
    ClientMsg::QuickPlay { class, bond, loadout: String::new(), story: StoryProgress::default() }
}
fn set_class(class: Class, bond: i32) -> ClientMsg {
    ClientMsg::SetClass { class, bond, loadout: String::new(), story: StoryProgress::default() }
}

struct Bot {
    ws: WebSocketStream<MaybeTlsStream<TcpStream>>,
    id: PlayerId,
    token: String,
    resumed: bool,
    lobby: Option<LobbyView>,
    view: Option<GameView>,
    events: Vec<GameEvent>,
    /// Every message other than lobbies and updates.
    log: Vec<ServerMsg>,
}

impl Bot {
    async fn new(s: &Embedded, name: &str) -> Bot {
        Bot::with_token(s, name, None).await
    }
    async fn with_token(s: &Embedded, name: &str, token: Option<String>) -> Bot {
        let (ws, _) = connect_async(format!("ws://{}", s.addr())).await.unwrap();
        let mut b = Bot { ws, id: 0, token: String::new(), resumed: false, lobby: None, view: None, events: vec![], log: vec![] };
        b.send(ClientMsg::Hello { version: PROTOCOL_VERSION, name: name.into(), token }).await;
        match b.recv().await {
            Some(ServerMsg::Welcome { player, token, resumed, version }) => {
                assert_eq!(version, PROTOCOL_VERSION);
                (b.id, b.token, b.resumed) = (player, token, resumed);
            }
            m => panic!("expected a welcome, got {m:?}"),
        }
        b
    }
    async fn send(&mut self, m: ClientMsg) {
        self.ws.send(Message::text(serde_json::to_string(&m).unwrap())).await.unwrap();
    }
    async fn cmd(&mut self, cmd: Command) {
        self.send(ClientMsg::Cmd { cmd }).await;
    }
    /// Next protocol message; `None` once the connection is closed.
    async fn recv(&mut self) -> Option<ServerMsg> {
        loop {
            match timeout(Duration::from_secs(20), self.ws.next()).await.expect("the server went quiet") {
                Some(Ok(Message::Text(t))) => {
                    let m: ServerMsg = serde_json::from_str(&t).unwrap_or_else(|e| panic!("{e}: {t}"));
                    match &m {
                        ServerMsg::Lobby { lobby } => (self.lobby, self.view) = (Some(lobby.clone()), None),
                        ServerMsg::Update { events, view, .. } => {
                            self.view = Some(*view.clone());
                            self.events.extend(events.iter().cloned());
                        }
                        _ => self.log.push(m.clone()),
                    }
                    return Some(m);
                }
                Some(Ok(Message::Ping(_) | Message::Pong(_))) => {}
                Some(Ok(Message::Close(_)) | Err(_)) | None => return None,
                Some(Ok(m)) => panic!("unexpected frame {m:?}"),
            }
        }
    }
    async fn until(&mut self, what: &str, mut f: impl FnMut(&Bot, &ServerMsg) -> bool) {
        let end = Instant::now() + Duration::from_secs(20);
        while Instant::now() < end {
            let m = self.recv().await.unwrap_or_else(|| panic!("closed while waiting for {what}; log: {:?}", self.log));
            if f(self, &m) {
                return;
            }
        }
        panic!("timed out waiting for {what}");
    }
    async fn error(&mut self, code: &str) {
        self.until(code, |_, m| matches!(m, ServerMsg::Error { code: c, .. } if c == code)).await;
    }
    async fn create(&mut self, class: Class, seed: &str, public: bool) -> String {
        self.send(create(class, 5, |r| (r.extinction, r.seed, r.public, r.mode) = (0, Some(seed.into()), public, Mode::Standard))).await;
        self.until("lobby", |_, m| matches!(m, ServerMsg::Lobby { .. })).await;
        self.lobby.as_ref().unwrap().code.clone()
    }
    async fn ready(&mut self) {
        self.send(ClientMsg::SetReady { ready: true }).await;
    }
    async fn in_run(&mut self) {
        self.until("the run", |b, _| b.view.is_some()).await;
    }
    async fn run_with(s: &Embedded, name: &str, class: Class, seed: &str) -> (Bot, String) {
        let mut b = Bot::new(s, name).await;
        let code = b.create(class, seed, false).await;
        b.ready().await;
        b.in_run().await;
        (b, code)
    }
    async fn join(s: &Embedded, name: &str, class: Class, code: &str) -> Bot {
        let mut b = Bot::new(s, name).await;
        b.send(join_room(code.to_lowercase(), class, 5)).await;
        b.until("the room", |b, _| b.view.is_some() || b.lobby.is_some()).await;
        b
    }
    fn v(&self) -> &GameView {
        self.view.as_ref().expect("in a run")
    }
    fn i_am_ready(&self) -> bool {
        self.v().players.iter().any(|p| p.id == self.id && p.ready)
    }

    /// A simple but sincere player. `None` = nothing to do but wait.
    fn think(&self) -> Option<Command> {
        let v = self.v();
        if let Some(c) = &v.me.choice {
            return Some(Command::Choose { picks: (0..c.max.min(c.options.len() as i32).max(c.min) as u32).collect() });
        }
        if self.i_am_ready() {
            return None;
        }
        Some(match &v.room {
            RoomView::Map => Command::VoteNode { node: v.map.options[self.id as usize % v.map.options.len()] },
            RoomView::Combat { combat } if !combat.allies.iter().any(|a| a.alive && a.player == Some(self.id)) => return None,
            RoomView::Combat { combat } => {
                let foe = combat.enemies.iter().filter(|e| e.alive).min_by_key(|e| e.hp).map(|e| e.id);
                let friend = combat.allies.iter().find(|a| a.alive && a.id != combat.me).map(|a| a.id);
                combat
                    .hand
                    .iter()
                    .filter(|c| c.playable)
                    .find_map(|c| {
                        let target = match c.targeting {
                            Targeting::None => None,
                            Targeting::Enemy => Some(foe?),
                            Targeting::Ally => Some(friend?),
                            Targeting::Player => Some(combat.me),
                        };
                        Some(Command::PlayCard { card: c.uid, target })
                    })
                    .unwrap_or(Command::EndTurn { ready: true })
            }
            RoomView::Rewards { rewards, .. } if !rewards.is_empty() && !matches!(&rewards[0], RewardView::Potion { .. }) => Command::TakeReward { index: 0 },
            RoomView::Rest { actions, taken: false } if actions.iter().any(|a| a.enabled) => {
                Command::Rest { action: actions.iter().find(|a| a.enabled).unwrap().action.clone() }
            }
            RoomView::Event { options, done: false, .. } if options.iter().any(|o| o.enabled) => {
                Command::PickEventOption { index: options.iter().rposition(|o| o.enabled).unwrap() as u32 }
            }
            RoomView::Treasure { opened: false, .. } => Command::OpenChest,
            // Nobody rests before the end, or a run would stop at the first crossroads.
            RoomView::Toll { .. } => Command::VoteToll { index: 0 },
            RoomView::Over { .. } => return None,
            _ => Command::Proceed,
        })
    }

    /// Play until the condition holds, the run is over, or the time is up.
    async fn play(&mut self, mut enough: impl FnMut(&Bot) -> bool) {
        let end = Instant::now() + Duration::from_secs(60);
        let mut refused = 0;
        loop {
            if enough(self) || matches!(self.v().room, RoomView::Over { .. }) {
                return;
            }
            assert!(Instant::now() < end, "play timed out on floor {} in {:?}", self.v().floor, std::mem::discriminant(&self.v().room));
            if let Some(c) = self.think() {
                let c = if refused > 3 {
                    if matches!(self.v().room, RoomView::Combat { .. }) { Command::EndTurn { ready: true } } else { Command::Proceed }
                } else {
                    c
                };
                let before = self.events.len();
                self.cmd(c.clone()).await;
                // Friends' updates look like answers too. A request that is always refused marks the place
                // where the server is done with our command, and everything before it has been seen.
                self.send(set_class(Class::Dino, 5)).await;
                refused += 1;
                let mut scolded = false;
                loop {
                    match self.recv().await.expect("still connected") {
                        // After a refusal comes the unchanged state.
                        ServerMsg::Update { .. } if !scolded => refused = 0,
                        ServerMsg::Error { code, .. } if code == "already_started" => break,
                        ServerMsg::Error { code, message } => {
                            assert_ne!(code, "internal");
                            scolded = true;
                            assert!(refused < 8, "stuck: {code} {message} after {c:?}");
                        }
                        _ => {}
                    }
                }
                // Accepted or refused, never swallowed: a card that vanishes without a word would be a bug.
                if let (Command::PlayCard { card, .. }, false) = (&c, scolded) {
                    let played = |e: &GameEvent| matches!(e, GameEvent::CardPlayed { player, card: x, .. } if *player == self.id && x.uid == *card);
                    assert!(self.events[before..].iter().any(played), "{c:?} was neither played nor refused");
                }
            } else {
                self.until("an update", |_, m| matches!(m, ServerMsg::Update { .. })).await;
            }
        }
    }
    async fn wait_for(&mut self, what: &str, f: impl Fn(&GameView) -> bool) {
        if self.view.as_ref().is_some_and(&f) {
            return;
        }
        self.until(what, |b, _| b.view.as_ref().is_some_and(&f)).await;
    }
}

/// Fast bots need a looser speed limit.
fn fast(mut c: Config) -> Config {
    c.messages_per_sec = 100_000.0;
    c
}

fn connected(v: &GameView, id: PlayerId) -> Option<bool> {
    v.players.iter().find(|p| p.id == id).map(|p| p.connected)
}

#[tokio::test(flavor = "multi_thread")]
async fn a_solo_run_can_be_played() {
    let s = server(fast(Config::default()));
    let (mut b, code) = Bot::run_with(&s, "Pip", Class::Hyrax, "solo").await;
    assert_eq!((b.v().code.as_str(), b.v().seed.as_str()), (code.as_str(), "SOLO"));
    b.play(|b| b.v().floor >= 5).await;
    println!("floor {}, {} events", b.v().floor, b.events.len());
    assert!(b.events.iter().any(|e| matches!(e, GameEvent::CardPlayed { .. })));
    assert!(b.v().floor >= 1);
}

#[tokio::test(flavor = "multi_thread")]
async fn four_bots_play_to_the_end_and_go_again() {
    let s = server(fast(Config::default()));
    let mut host = Bot::new(&s, "Rexa").await;
    let code = host.create(Class::Dino, "party", true).await;
    let mut bots = vec![host];
    for (n, c) in [("Marlow", Class::Seal), ("Pip", Class::Hyrax), ("Pop", Class::Hyrax)] {
        bots.push(Bot::join(&s, n, c, &code).await);
    }
    // Room for four, not five.
    let mut fifth = Bot::new(&s, "Fifth").await;
    fifth.send(join_room(code.clone(), Class::Dino, 5)).await;
    fifth.error("room_full").await;

    for b in &mut bots {
        b.ready().await;
    }
    let games: Vec<_> = bots
        .into_iter()
        .map(|mut b| {
            tokio::spawn(async move {
                b.in_run().await;
                assert_eq!(b.v().players.len(), 4);
                b.play(|_| false).await;
                b
            })
        })
        .collect();
    let mut bots = vec![];
    for g in games {
        bots.push(g.await.unwrap());
    }
    let RoomView::Over { summary, victory, .. } = &bots[0].v().room else { panic!("not over") };
    println!("four bots: victory={victory}, floors={}, score={}", summary.floors, summary.score);
    assert_eq!(summary.players.len(), 4);
    assert!(summary.floors >= 1);

    bots[1].send(ClientMsg::ReturnToLobby).await;
    for b in &mut bots {
        b.until("the lobby", |b, _| b.lobby.is_some() && b.view.is_none()).await;
        assert_eq!(b.lobby.as_ref().unwrap().players.len(), 4);
        b.ready().await;
    }
    for b in &mut bots {
        b.wait_for("a second run", |v| v.floor == 0).await;
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn joining_in_the_middle_of_a_fight() {
    let s = server(fast(Config::default()));
    let (mut a, code) = Bot::run_with(&s, "Rexa", Class::Dino, "dropin").await;
    a.play(|b| matches!(b.v().room, RoomView::Combat { .. })).await;
    let mut b = Bot::join(&s, "Marlow", Class::Seal, &code).await;
    assert_eq!(b.v().players.len(), 2);
    let floor = a.v().floor;
    a.wait_for("the friend", |v| v.players.len() == 2).await;
    assert!(a.log.iter().any(|m| matches!(m, ServerMsg::Presence { what, name, .. } if what == "joined" && name == "Marlow")));
    // Both play on, and both get somewhere.
    let t = tokio::spawn(async move {
        b.play(|b| b.v().floor > floor + 1).await;
        b
    });
    a.play(|b| b.v().floor > floor + 1).await;
    let b = t.await.unwrap();
    assert!(b.events.iter().any(|e| matches!(e, GameEvent::CardPlayed { player, .. } if *player == b.id)), "the joiner played cards");
}

#[tokio::test(flavor = "multi_thread")]
async fn reconnecting_resumes_the_seat_and_nobody_waits() {
    let s = server(fast(Config::default()));
    let (mut a, code) = Bot::run_with(&s, "Rexa", Class::Dino, "drop").await;
    let mut b = Bot::join(&s, "Marlow", Class::Seal, &code).await;
    a.wait_for("both", |v| v.players.len() == 2).await;
    let (id, token) = (b.id, b.token.clone());
    let floor = a.v().floor;
    b.ws.close(None).await.unwrap();
    drop(b);
    a.wait_for("the drop", |v| connected(v, id) == Some(false)).await;
    a.play(|b| b.v().floor > floor + 1).await; // the empty seat holds nobody up

    let mut b = Bot::with_token(&s, "Marlow", Some(token.clone())).await;
    assert!(b.resumed && b.id == id);
    b.in_run().await;
    assert_eq!(connected(b.v(), id), Some(true));
    a.wait_for("the return", |v| connected(v, id) == Some(true)).await;

    // The same token twice: the newer connection wins.
    let mut b2 = Bot::with_token(&s, "Marlow", Some(token)).await;
    b.error("replaced").await;
    assert!(b.recv().await.is_none());
    b2.in_run().await;

    // Leaving gives the seat up.
    b2.send(ClientMsg::LeaveRoom).await;
    b2.until("left", |_, m| matches!(m, ServerMsg::Left)).await;
    a.wait_for("the empty seat to go", |v| v.players.len() == 1).await;
}

#[tokio::test(flavor = "multi_thread")]
async fn runs_survive_a_server_restart() {
    let dir = tempfile::tempdir().unwrap();
    let s = server(fast(on_disk(dir.path())));
    let (mut a, code) = Bot::run_with(&s, "Pip", Class::Hyrax, "restart").await;
    a.play(|b| matches!(b.v().room, RoomView::Combat { .. })).await;
    let b = Bot::join(&s, "Rexa", Class::Dino, &code).await;
    a.wait_for("both", |v| v.players.len() == 2).await;
    let (ta, tb) = (a.token.clone(), b.token.clone());
    assert!(
        tokio::task::spawn_blocking({
            let d = dir.path().to_owned();
            move || Embedded::start_with("127.0.0.1:0".parse().unwrap(), on_disk(&d)).is_err()
        })
        .await
        .unwrap(),
        "the data dir is locked"
    );
    tokio::task::spawn_blocking(move || s.stop()).await.unwrap();
    a.error("server_restarting").await;
    let before = a.v().clone();

    let saves = saved_runs(dir.path());
    assert_eq!((saves.len(), saves[0].code.as_str(), saves[0].floor), (1, code.as_str(), before.floor));
    assert_eq!(saves[0].seats.len(), 2);
    let raw = std::fs::read_to_string(dir.path().join(format!("rooms/{code}.json"))).unwrap();
    assert!(!raw.contains(&ta), "tokens are not stored in the clear");

    // A broken neighbour does not stop the rest from loading.
    std::fs::write(dir.path().join("rooms/WRONG.json"), "{ nope").unwrap();
    let s = server(fast(on_disk(dir.path())));
    assert!(dir.path().join("rooms/WRONG.json.bad").exists());
    let mut a = Bot::with_token(&s, "Pip", Some(ta)).await;
    assert!(a.resumed);
    a.in_run().await;
    assert_eq!((a.v().floor, &a.v().seed, &a.v().map, &a.v().me.deck), (before.floor, &before.seed, &before.map, &before.me.deck));
    let mut b = Bot::with_token(&s, "Rexa", Some(tb)).await;
    b.in_run().await;
    a.wait_for("both back", |v| v.players.iter().all(|p| p.connected)).await;
    // New players never get an old player's id.
    assert!(Bot::new(&s, "New").await.id > a.id.max(b.id));
}

#[tokio::test(flavor = "multi_thread")]
async fn quick_play_finds_public_rooms_and_the_list_shows_them() {
    let s = server(Config::default());
    let mut hidden = Bot::new(&s, "Hidden").await;
    hidden.create(Class::Dino, "x", false).await;
    let mut a = Bot::new(&s, "A").await;
    a.send(quick_play(Class::Dino, 5)).await;
    a.until("lobby", |b, _| b.lobby.is_some()).await;
    let code = a.lobby.as_ref().unwrap().code.clone();
    let mut b = Bot::new(&s, "B").await;
    b.send(ClientMsg::ListRooms).await;
    b.until("rooms", |_, m| matches!(m, ServerMsg::Rooms { .. })).await;
    let ServerMsg::Rooms { rooms, here: None } = b.log.last().unwrap() else { unreachable!() };
    assert_eq!(rooms.iter().map(|r| (r.code.as_str(), r.host.as_str(), r.players)).collect::<Vec<_>>(), [(code.as_str(), "A", 1)]);
    b.send(quick_play(Class::Seal, 5)).await;
    b.until("lobby", |b, _| b.lobby.is_some()).await;
    assert_eq!(b.lobby.as_ref().unwrap().code, code);

    // Lobby rules: only the host sets the level, chat is cleaned, the host role moves on.
    b.send(ClientMsg::SetExtinction { level: 3 }).await;
    b.error("not_host").await;
    b.send(ClientMsg::Chat { text: "hi\u{202e}\n there".into() }).await;
    a.until("chat", |_, m| matches!(m, ServerMsg::Chat { text, name, .. } if text == "hi there" && name == "B")).await;
    a.send(ClientMsg::SetExtinction { level: 99 }).await;
    b.until("level", |b, _| b.lobby.as_ref().is_some_and(|l| l.extinction == 15)).await;
    a.send(ClientMsg::LeaveRoom).await;
    let me = b.id;
    b.until("host", |b, _| b.lobby.as_ref().is_some_and(|l| l.host == me && l.players.len() == 1)).await;
}

#[tokio::test(flavor = "multi_thread")]
async fn an_idle_player_does_not_stall_the_party() {
    let s = server(fast(Config { afk_timeout: Duration::from_millis(600), ..Config::default() }));
    let (mut a, code) = Bot::run_with(&s, "Awake", Class::Dino, "afk").await;
    let mut b = Bot::join(&s, "Asleep", Class::Seal, &code).await;
    a.wait_for("both", |v| v.players.len() == 2).await;
    let sleeper = tokio::spawn(async move { while b.recv().await.is_some() {} });
    let floor = a.v().floor;
    a.play(|b| b.v().floor > floor + 1).await;
    assert!(a.log.iter().any(|m| matches!(m, ServerMsg::TurnTimer { waiting_for, .. } if !waiting_for.is_empty())), "there was a warning");
    sleeper.abort();
}

#[tokio::test(flavor = "multi_thread")]
async fn an_engine_crash_is_undone() {
    let s = server(fast(Config { chaos: true, ..Config::default() }));
    let (mut a, _) = Bot::run_with(&s, "Chaos", Class::Dino, "chaos").await;
    a.play(|b| b.v().floor >= 1).await;
    let before = a.v().clone();
    for _ in 0..3 {
        a.cmd(Command::UsePotion { slot: 666, target: None }).await;
        a.error("internal").await;
        a.until("the undone state", |_, m| matches!(m, ServerMsg::Update { .. })).await;
        assert_eq!(a.v(), &before);
    }
    a.play(|b| b.v().floor > before.floor).await;
}

async fn raw(s: &Embedded, first: &str) -> (Option<Value>, bool) {
    let (mut ws, _) = connect_async(format!("ws://{}", s.addr())).await.unwrap();
    ws.send(Message::text(first)).await.unwrap();
    let mut got = None;
    loop {
        match timeout(Duration::from_secs(5), ws.next()).await {
            Ok(Some(Ok(Message::Text(t)))) => got = serde_json::from_str(&t).ok(),
            Ok(Some(Ok(Message::Ping(_)))) => {}
            Ok(_) => return (got, true),
            Err(_) => return (got, false),
        }
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn bad_input_is_survived() {
    let s = server(Config::default());
    let (e, closed) = raw(&s, r#"{"t":"hello","version":999,"shiny":true}"#).await;
    let e = e.unwrap();
    assert!(closed && e["code"] == "version_mismatch" && e["message"].as_str().unwrap().contains("999"), "{e}");
    let nameless = format!(r#"{{"t":"hello","version":{PROTOCOL_VERSION},"name":5}}"#);
    for junk in ["", "{", "[]", "null", r#"{"t":"leave_room"}"#, &nameless] {
        let (e, closed) = raw(&s, junk).await;
        assert!(closed && e.unwrap()["code"] == "bad_hello", "{junk}");
    }

    let mut a = Bot::new(&s, "Mallory").await;
    a.cmd(Command::Proceed).await;
    a.error("not_in_room").await;
    a.send(join_room("../..".into(), Class::Dino, 5)).await;
    a.error("no_such_room").await;
    a.create(Class::Dino, "x", false).await;
    a.cmd(Command::Proceed).await;
    a.error("not_started").await;
    a.ready().await;
    a.in_run().await;
    for c in [
        Command::PlayCard { card: u32::MAX, target: Some(u32::MAX) },
        Command::Choose { picks: vec![u32::MAX; 1000] },
        Command::VoteNode { node: u32::MAX },
        Command::TakeReward { index: u32::MAX },
        Command::BuyItem { index: u32::MAX },
        Command::GivePotion { slot: u32::MAX, to: u32::MAX },
        Command::DiscardPotion { slot: u32::MAX },
        Command::PickEventOption { index: u32::MAX },
        Command::Rest { action: RestAction::Mend { to: u32::MAX } },
    ] {
        a.cmd(c.clone()).await;
        a.until("a refusal", |_, m| {
            assert!(!matches!(m, ServerMsg::Update { .. }), "{c:?} was accepted");
            matches!(m, ServerMsg::Error { code, .. } if code != "internal")
        })
        .await;
        // The unchanged state follows, so that a screen that hid something too early can show it again.
        let before = a.v().clone();
        assert!(matches!(a.recv().await, Some(ServerMsg::Update { events, view, .. }) if events.is_empty() && *view == before), "{c:?}");
    }
    // Garbage earns a scolding, then the door.
    a.ws.send(Message::text("{{{")).await.unwrap();
    a.error("bad_message").await;
    a.ws.send(Message::binary(vec![0u8; 64])).await.unwrap();
    for _ in 0..20 {
        let _ = a.ws.send(Message::text("[".repeat(5000))).await;
    }
    a.error("kicked").await;

    // Oversized frames end the connection, not the server.
    let mut b = Bot::new(&s, "Big").await;
    let _ = b.ws.send(Message::text("x".repeat(1 << 20))).await;
    while b.recv().await.is_some() {}

    // Floods are limited.
    let mut c = Bot::new(&s, "Flood").await;
    for _ in 0..20 {
        c.send(ClientMsg::ListRooms).await;
    }
    c.error("rate_limited").await;
    assert!(Bot::new(&s, "Fine").await.id > 0);
}

#[tokio::test(flavor = "multi_thread")]
async fn health_and_connection_caps() {
    let s = server(Config { max_connections_per_ip: 2, ..Config::default() });
    let get = |path: &'static str| {
        let addr = s.addr();
        async move {
            let mut t = TcpStream::connect(addr).await.unwrap();
            t.write_all(format!("GET {path} HTTP/1.1\r\nHost: x\r\n\r\n").as_bytes()).await.unwrap();
            let mut out = String::new();
            t.read_to_string(&mut out).await.unwrap();
            out
        }
    };
    let _a = Bot::new(&s, "A").await;
    let b = Bot::new(&s, "B").await;
    assert!(connect_async(format!("ws://{}", s.addr())).await.is_err(), "third connection refused");
    let h = get("/health").await;
    assert!(h.starts_with("HTTP/1.1 200") && h.contains(r#""status":"ok""#) && h.contains(r#""connections":2"#), "{h}");
    assert!(get("/nope").await.starts_with("HTTP/1.1 404"));
    drop(b);
    tokio::time::sleep(Duration::from_millis(300)).await;
    Bot::new(&s, "C").await;
}

/// A client that never reads must not hold up its room.
#[tokio::test(flavor = "multi_thread")]
async fn a_stuck_client_is_dropped() {
    // Pings are far off, so only the full queue can give it away.
    let s = server(fast(Config { send_queue: 8, heartbeat: Duration::from_secs(300), ..Config::default() }));
    let (mut a, code) = Bot::run_with(&s, "Lively", Class::Dino, "stuck").await;
    a.play(|b| matches!(b.v().room, RoomView::Map)).await;
    let stuck = Bot::join(&s, "Stuck", Class::Seal, &code).await;
    let id = stuck.id;
    a.wait_for("both", |v| v.players.len() == 2).await;
    // Changing one's vote over and over makes updates that `stuck` never reads.
    let mut votes = 0;
    while connected(a.v(), id) == Some(true) && matches!(a.v().room, RoomView::Map) {
        assert!(votes < 5000, "never dropped");
        let node = a.v().map.options[votes % a.v().map.options.len()];
        votes += 1;
        a.cmd(Command::VoteNode { node }).await;
        a.until("an answer", |_, m| matches!(m, ServerMsg::Update { .. })).await;
    }
    println!("dropped after {votes} updates of {} bytes", serde_json::to_string(a.v()).unwrap().len());
    // With the stuck client gone the vote carries, and the game goes on.
    a.wait_for("the drop", |v| connected(v, id) == Some(false)).await;
    let floor = a.v().floor;
    a.play(|b| b.v().floor > floor).await;
    drop(stuck);
}

#[tokio::test(flavor = "multi_thread")]
async fn the_dev_boost_stays_out_of_public_rooms() {
    let boost = "hp=500,might=4".parse().unwrap();
    let s = server(Config { dev_boost: Some(boost), ..Config::default() });
    let hp = |b: &Bot| b.v().players.iter().find(|p| p.id == b.id).unwrap().max_hp;
    let (mut a, code) = Bot::run_with(&s, "Ann", Class::Dino, "BOOST").await;
    assert!(hp(&a) >= 500);
    let late = Bot::join(&s, "Lee", Class::Seal, &code).await;
    assert!(hp(&late) >= 500);
    a.send(ClientMsg::SetPublic { public: true }).await;
    a.error("dev_boost").await;
    let mut p = Bot::new(&s, "Pam").await;
    p.create(Class::Dino, "BOOST", true).await;
    p.ready().await;
    p.in_run().await;
    assert!(hp(&p) < 200);
}

/// Signing in, giving the old seat back and joining somebody else, all in one breath.
#[tokio::test(flavor = "multi_thread")]
async fn left_is_the_last_word_of_the_old_room() {
    let s = server(fast(Config::default()));
    let (mut a, old) = Bot::run_with(&s, "Pip", Class::Hyrax, "old").await;
    let _friend = Bot::join(&s, "Rexa", Class::Dino, &old).await;
    let mut host = Bot::new(&s, "Marlow").await;
    let code = host.create(Class::Seal, "new", false).await;
    for _ in 0..20 {
        a = Bot::with_token(&s, "Pip", Some(a.token.clone())).await;
        a.send(ClientMsg::LeaveRoom).await;
        a.send(join_room(code.clone(), Class::Hyrax, 5)).await;
        a.until("left", |_, m| matches!(m, ServerMsg::Left)).await;
        a.until("the new room", |_, m| {
            assert!(!matches!(m, ServerMsg::Update { .. }), "the old room spoke after Left");
            matches!(m, ServerMsg::Lobby { .. })
        })
        .await;
        a.send(join_room(old.clone(), Class::Hyrax, 5)).await;
        a.in_run().await;
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn saved_rooms_know_whose_they_are_and_can_be_deleted() {
    let dir = tempfile::tempdir().unwrap();
    let s = server(on_disk(dir.path()));
    let (a, code) = Bot::run_with(&s, "Pip", Class::Hyrax, "mine").await;
    assert!(delete_saved_rooms(dir.path(), |_| true).is_err(), "the server is still using them");
    tokio::task::spawn_blocking(move || s.stop()).await.unwrap();
    let saves = saved_runs(dir.path());
    assert!(saves[0].seats_token(&a.token) && !saves[0].seats_token("somebody else"));
    delete_saved_rooms(dir.path(), |r| r.code != code).unwrap();
    assert_eq!(saved_runs(dir.path()).len(), 1);
    delete_saved_rooms(dir.path(), |_| true).unwrap();
    assert!(saved_runs(dir.path()).is_empty());
}

async fn stop(s: Embedded) {
    tokio::task::spawn_blocking(move || s.stop()).await.unwrap();
}

#[tokio::test(flavor = "multi_thread")]
async fn abandoned_rooms_make_way_for_players() {
    let s = server(fast(Config { max_rooms: 6, ..Config::default() }));
    // Somebody's real run, paused.
    let (mut real, _) = Bot::run_with(&s, "Real", Class::Dino, "real").await;
    real.play(|b| b.v().floor >= 2).await;
    let token = real.token.clone();
    drop(real);
    // Somebody waiting in a lobby.
    let mut waiting = Bot::new(&s, "Waiting").await;
    let code = waiting.create(Class::Seal, "wait", false).await;
    for _ in 0..20 {
        drop(Bot::run_with(&s, "Litter", Class::Dino, "litter").await);
    }
    drop(Bot::run_with(&s, "New", Class::Hyrax, "new").await);
    assert!(Bot::with_token(&s, "Real", Some(token)).await.resumed, "a run with progress outlives the litter");
    drop(Bot::join(&s, "Friend", Class::Dino, &code).await);
}

#[tokio::test(flavor = "multi_thread")]
async fn one_address_only_crowds_out_itself_and_rooms_in_use_stay() {
    let s = server(Config { max_rooms: 3, max_idle_rooms_per_ip: 1, ..Config::default() });
    let mut tokens = vec![];
    for _ in 0..3 {
        let (b, _) = Bot::run_with(&s, "Litter", Class::Dino, "litter").await;
        tokens.push(b.token.clone());
        drop(b);
        tokio::time::sleep(Duration::from_millis(100)).await;
    }
    let mut resumed = 0;
    let mut bots = vec![];
    for t in tokens {
        let b = Bot::with_token(&s, "Litter", Some(t)).await;
        resumed += usize::from(b.resumed);
        bots.push(b);
    }
    assert_eq!(resumed, 1, "only the newest is left");
    bots.retain(|b| b.resumed);
    for _ in 0..2 {
        bots.push(Bot::run_with(&s, "Busy", Class::Seal, "busy").await.0);
    }
    let mut late = Bot::new(&s, "Late").await;
    late.send(create(Class::Dino, 5, |r| (r.extinction, r.seed, r.public, r.mode) = (0, None, false, Mode::Standard))).await;
    late.error("server_full").await;
}

#[tokio::test(flavor = "multi_thread")]
async fn a_run_that_barely_began_is_not_kept_long() {
    let s = server(fast(Config { fresh_ttl: Duration::ZERO, ..Config::default() }));
    let (mut a, _) = Bot::run_with(&s, "Far", Class::Dino, "far").await;
    a.play(|b| b.v().floor >= 2).await;
    let (b, _) = Bot::run_with(&s, "Fresh", Class::Dino, "fresh").await;
    let tokens = (a.token.clone(), b.token.clone());
    drop((a, b));
    tokio::time::sleep(Duration::from_millis(1500)).await;
    assert!(Bot::with_token(&s, "Far", Some(tokens.0)).await.resumed);
    assert!(!Bot::with_token(&s, "Fresh", Some(tokens.1)).await.resumed);
}

#[tokio::test(flavor = "multi_thread")]
async fn leaving_a_lan_run_while_a_friend_is_away_ends_it() {
    let dir = tempfile::tempdir().unwrap();
    let s = server(Config::embedded(dir.path().into()));
    let (mut host, code) = Bot::run_with(&s, "Host", Class::Dino, "lan").await;
    let friend = Bot::join(&s, "Friend", Class::Seal, &code).await;
    let id = friend.id;
    host.wait_for("both", |v| v.players.len() == 2).await;
    drop(friend);
    host.wait_for("the drop", |v| connected(v, id) == Some(false)).await;
    // Starting another run leaves the old one behind just the same.
    host.create(Class::Hyrax, "next", false).await;
    let files = || std::fs::read_dir(dir.path().join("rooms")).unwrap().flatten().filter(|f| f.path().extension().is_some_and(|x| x == "json")).count();
    // The old room tidies up on its own task, just after the host is let go.
    let old = dir.path().join(format!("rooms/{code}.json"));
    for _ in 0..100 {
        if !old.exists() {
            break;
        }
        tokio::time::sleep(Duration::from_millis(50)).await;
    }
    assert!(!old.exists());
    host.send(ClientMsg::LeaveRoom).await;
    host.until("left", |_, m| matches!(m, ServerMsg::Left)).await;
    stop(s).await;
    assert_eq!((saved_runs(dir.path()).len(), files()), (0, 0));
}

/// Two in a fight; the second has ended the turn and the first has not when the server restarts.
async fn restart_in_a_fight(grace: Duration) -> (tempfile::TempDir, Embedded, Bot, String, i32) {
    let dir = tempfile::tempdir().unwrap();
    let cfg = || fast(Config { restart_grace: grace, ..on_disk(dir.path()) });
    let s = server(cfg());
    let (mut a, code) = Bot::run_with(&s, "Slow", Class::Dino, "restart").await;
    let mut b = Bot::join(&s, "Quick", Class::Seal, &code).await;
    a.wait_for("both", |v| v.players.len() == 2).await;
    let t = tokio::spawn(async move {
        b.play(|b| matches!(b.v().room, RoomView::Combat { .. })).await;
        b
    });
    a.play(|b| matches!(b.v().room, RoomView::Combat { .. })).await;
    let mut b = t.await.unwrap();
    b.cmd(Command::EndTurn { ready: true }).await;
    b.wait_for("being ready", |v| turn(v).is_some() && v.players.iter().any(|p| p.name == "Quick" && p.ready)).await;
    let before = turn(b.v()).unwrap();
    stop(s).await;
    let s = server(cfg());
    let b = Bot::with_token(&s, "Quick", Some(b.token.clone())).await;
    (dir, s, b, a.token.clone(), before)
}
fn turn(v: &GameView) -> Option<i32> {
    match &v.room {
        RoomView::Combat { combat } => Some(combat.turn),
        _ => None,
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn a_restart_does_not_end_anybodys_turn() {
    for _ in 0..12 {
        let (_dir, s, mut b, slow, before) = restart_in_a_fight(Duration::from_secs(30)).await;
        b.in_run().await;
        assert_eq!(turn(b.v()), Some(before), "the quick one came back first");
        let mut a = Bot::with_token(&s, "Slow", Some(slow)).await;
        a.in_run().await;
        assert_eq!(turn(a.v()), Some(before), "nothing happened while the slow one was away");
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn after_a_restart_nobody_waits_forever() {
    let (_dir, _s, mut b, _, before) = restart_in_a_fight(Duration::from_secs(2)).await;
    b.in_run().await;
    assert_eq!(turn(b.v()), Some(before));
    b.wait_for("the party to go on", |v| turn(v) != Some(before)).await;
}

#[tokio::test(flavor = "multi_thread")]
async fn only_the_proxys_own_header_is_believed() {
    let dial = |s: &Embedded, headers: Vec<(&'static str, String)>| {
        let mut r = format!("ws://{}", s.addr()).into_client_request().unwrap();
        for (k, v) in headers {
            r.headers_mut().append(k, v.parse().unwrap());
        }
        async move { connect_async(r).await.map(|c| c.0) }
    };
    let xff = |i: u32, real: &str| vec![("fly-client-ip", format!("10.0.0.{i}")), ("x-forwarded-for", format!("10.1.0.{i}, {real}"))];
    let fly = |i: u32, real: &str| vec![("fly-client-ip", real.to_string()), ("x-forwarded-for", format!("10.0.0.{i}"))];
    for (trust, n) in [(TrustProxy::Xff, 0), (TrustProxy::Fly, 1), (TrustProxy::No, 2)] {
        let s = server(Config { max_connections_per_ip: 2, trust_proxy: trust, ..Config::default() });
        let h = |i: u32, real: &str| if n == 1 { fly(i, real) } else { xff(i, real) };
        let mut open = vec![];
        for i in 0..10 {
            open.extend(dial(&s, h(i, "203.0.113.9")).await.ok());
        }
        assert_eq!(open.len(), 2, "{trust:?}");
        assert_eq!(dial(&s, h(0, "203.0.113.10")).await.is_ok(), n != 2, "{trust:?}");
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn silent_sockets_are_counted_and_do_not_hold_up_a_shutdown() {
    let s = server(Config { max_connections_per_ip: 2, ..Config::default() });
    let mut open = vec![];
    for i in 0..60 {
        let mut t = TcpStream::connect(s.addr()).await.unwrap();
        if i % 2 == 0 {
            let _ = t.write_all(b"GET / HTTP/1.1\r\nHost").await;
        }
        open.push(t);
    }
    tokio::time::sleep(Duration::from_millis(200)).await;
    let mut alive = 0;
    for t in &mut open {
        alive += usize::from(timeout(Duration::from_millis(5), t.read_u8()).await.is_err());
    }
    assert!((2..=10).contains(&alive), "{alive} sockets still open");
    let t = Instant::now();
    stop(s).await;
    assert!(t.elapsed() < Duration::from_secs(1), "stopping took {:?}", t.elapsed());

    // The same once the WebSocket stands but nobody has said hello.
    let s = server(Config::default());
    let _ws = connect_async(format!("ws://{}", s.addr())).await.unwrap();
    let t = Instant::now();
    stop(s).await;
    assert!(t.elapsed() < Duration::from_secs(1), "stopping took {:?}", t.elapsed());
}

#[tokio::test(flavor = "multi_thread")]
async fn an_idle_player_still_gets_the_spoils() {
    let s = server(fast(Config { afk_timeout: Duration::from_millis(2500), ..Config::default() }));
    let (mut a, code) = Bot::run_with(&s, "Awake", Class::Dino, "spoils").await;
    let mut b = Bot::join(&s, "Asleep", Class::Seal, &code).await;
    a.wait_for("both", |v| v.players.len() == 2).await;
    let spoils = |b: &Bot| matches!(&b.v().room, RoomView::Rewards { rewards, .. } if rewards.len() > 1);
    let t = tokio::spawn(async move {
        b.play(spoils).await;
        b
    });
    a.play(spoils).await;
    let mut b = t.await.unwrap();
    let RoomView::Rewards { rewards, .. } = b.v().room.clone() else { panic!("no rewards") };
    let due: i32 = rewards.iter().map(|r| if let RewardView::Gold { amount } = r { *amount } else { 0 }).sum();
    let mine = |v: &GameView| v.players.iter().find(|p| p.name == "Asleep").unwrap().clone();
    let before = mine(b.v());
    let relics = rewards.iter().filter(|r| matches!(r, RewardView::Relic { .. })).count();
    assert!(due > 0);
    a.cmd(Command::Proceed).await;
    b.wait_for("the party to move on", |v| !matches!(v.room, RoomView::Rewards { .. })).await;
    let after = mine(b.v());
    assert_eq!((after.gold - before.gold, after.relics.len() - before.relics.len()), (due, relics));
}

/// The party does not wait for a newcomer who is still choosing cards, so nobody chooses for them either.
#[tokio::test(flavor = "multi_thread")]
async fn a_newcomer_may_choose_in_peace() {
    let s = server(fast(Config { afk_timeout: Duration::from_millis(500), ..Config::default() }));
    let (mut a, code) = Bot::run_with(&s, "Ann", Class::Dino, "peace").await;
    a.play(|b| b.v().floor >= 3 && matches!(b.v().room, RoomView::Map)).await;
    let mut late = Bot::join(&s, "Late", Class::Seal, &code).await;
    late.wait_for("a choice", |v| v.me.choice.is_some()).await;
    let choice = late.v().me.choice.clone();
    let node = a.v().map.options[0];
    a.cmd(Command::VoteNode { node }).await;
    late.wait_for("the party to move on", |v| !matches!(v.room, RoomView::Map)).await;
    let end = Instant::now() + Duration::from_secs(2);
    while let Ok(m) = tokio::time::timeout_at(end, late.recv()).await {
        assert!(!matches!(m, Some(ServerMsg::TurnTimer { waiting_for, .. }) if waiting_for.contains(&late.id)), "nobody waits for the newcomer");
        assert_eq!(late.v().me.choice, choice);
    }
}

/// Everyone still standing is gone, and the one who fell watches: the fight must come to an end.
#[tokio::test(flavor = "multi_thread")]
async fn a_fight_left_to_the_fallen_goes_on() {
    fn fell(v: &mut Value, id: PlayerId) {
        match v {
            Value::Object(o) => {
                if o.get("player") == Some(&id.into()) && o.contains_key("statuses") {
                    o.insert("hp".into(), 0.into());
                    o.insert("alive".into(), false.into());
                }
                o.values_mut().for_each(|v| fell(v, id));
            }
            Value::Array(a) => a.iter_mut().for_each(|v| fell(v, id)),
            _ => {}
        }
    }
    let dir = tempfile::tempdir().unwrap();
    let cfg = || fast(Config { restart_grace: Duration::ZERO, abandoned_round: Duration::from_millis(200), ..on_disk(dir.path()) });
    let s = server(cfg());
    let (mut a, code) = Bot::run_with(&s, "Gone", Class::Dino, "fallen").await;
    let mut b = Bot::join(&s, "Fallen", Class::Seal, &code).await;
    a.wait_for("both", |v| v.players.len() == 2).await;
    let t = tokio::spawn(async move {
        b.play(|b| turn(b.v()).is_some()).await;
        b
    });
    a.play(|b| turn(b.v()).is_some()).await;
    let b = t.await.unwrap();
    stop(s).await;
    let path = dir.path().join(format!("rooms/{code}.json"));
    let mut file: Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    fell(&mut file, b.id);
    std::fs::write(&path, file.to_string()).unwrap();

    let s = server(cfg());
    let mut b = Bot::with_token(&s, "Fallen", Some(b.token.clone())).await;
    b.in_run().await;
    let before = turn(b.v()).expect("still in the fight");
    b.wait_for("the next rounds", |v| turn(v).is_none_or(|t| t > before + 1)).await;
}

/// Every accepted play says so, for every class, however odd the moment.
#[test]
fn an_accepted_card_is_always_reported() {
    use rand::SeedableRng;
    use tt_core::{bot, model::CLASSES, run::*};
    let plays: Vec<_> = CLASSES
        .into_iter()
        .map(|class| {
            std::thread::spawn(move || {
                let (mut plays, mut refused) = (0, 0);
                for seed in 0..4 {
                    let mut run = Run::new(RunConfig::new("ABCDE", &format!("PLAYS{seed}"), 0, Mode::Standard));
                    let mut rng = SeedableRng::seed_from_u64(seed);
                    run.add_player(1, "One", class);
                    run.dev_boost(1, 300, 2);
                    for _ in 0..700 {
                        if run.is_over() {
                            break;
                        }
                        let cmd = bot::greedy(&run, 1, &mut rng);
                        let card = if let Command::PlayCard { card, .. } = cmd { Some(card) } else { None };
                        match (run.apply(1, cmd), card) {
                            (Ok(ev), Some(uid)) => {
                                plays += 1;
                                let said = |e: &GameEvent| matches!(e, GameEvent::CardPlayed { player: 1, card, .. } if card.uid == uid);
                                assert!(ev.iter().any(said), "{class:?}, seed {seed}: card {uid} played in silence");
                            }
                            (Err(_), Some(_)) => refused += 1,
                            _ => {}
                        }
                    }
                }
                (class, plays, refused)
            })
        })
        .collect();
    for t in plays {
        let (class, plays, refused) = t.join().unwrap();
        println!("{class:?}: {plays} plays, {refused} refused");
        assert!(plays > 200);
    }
}

// ------------------------------------------------------------- daily and bond

type Board = (Vec<DailyEntry>, Vec<DailyEntry>, Option<DailyEntry>);

impl Bot {
    /// Start today's climb; returns its room and date.
    async fn daily(&mut self, class: Class) -> (String, String) {
        self.lobby = None;
        self.send(create(class, 0, |r| (r.extinction, r.seed, r.public, r.mode) = (7, None, false, Mode::Daily))).await;
        self.until("lobby", |b, _| b.lobby.is_some()).await;
        self.ready().await;
        self.in_run().await;
        (self.v().code.clone(), self.v().seed.strip_prefix("DAILY-").unwrap().to_string())
    }
    /// End the run the quick way: never play a card.
    async fn lose(&mut self) {
        while !matches!(self.v().room, RoomView::Over { .. }) {
            match self.think() {
                Some(Command::PlayCard { .. }) => self.cmd(Command::EndTurn { ready: true }).await,
                Some(c) => self.cmd(c).await,
                None => {}
            }
            self.until("an update", |_, m| matches!(m, ServerMsg::Update { .. })).await;
        }
    }
    async fn board(&mut self, date: &str) -> Board {
        self.send(ClientMsg::GetDaily { date: date.into() }).await;
        self.until("the board", |_, m| matches!(m, ServerMsg::Daily { .. })).await;
        let Some(ServerMsg::Daily { solo, party, mine, .. }) = self.log.pop() else { unreachable!() };
        (solo, party, mine)
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn a_daily_climb_is_ranked_once_and_remembered() {
    let dir = tempfile::tempdir().unwrap();
    let s = server(fast(on_disk(dir.path())));
    let mut a = Bot::new(&s, "[b]Ann").await;
    let (_, date) = a.daily(Class::Ptero).await;
    assert_eq!(a.board(&date).await, (vec![], vec![], None));
    a.lose().await;
    let (solo, party, mine) = a.board(&date).await;
    let RoomView::Over { summary, .. } = a.v().room.clone() else { unreachable!() };
    assert_eq!((solo.len(), party.len(), solo[0].rank, solo[0].score, solo[0].floors), (1, 0, 1, summary.score, summary.floors));
    assert_eq!(solo[0].players, [DailyPlayer { name: "bAnn".into(), class: Class::Ptero }]);
    assert_eq!(mine.as_ref(), Some(&solo[0]));

    // Walking away and coming back does not make a new person, so the second attempt does not count.
    a.send(ClientMsg::LeaveRoom).await;
    a.until("left", |_, m| matches!(m, ServerMsg::Left)).await;
    let token = a.token.clone();
    a.ws.close(None).await.unwrap();
    while a.recv().await.is_some() {}
    tokio::time::sleep(Duration::from_millis(300)).await;
    let mut a = Bot::with_token(&s, "Ann", Some(token.clone())).await;
    assert_eq!(a.token, token);
    a.daily(Class::Dino).await;
    a.lose().await;
    assert_eq!(a.board(&date).await, (solo.clone(), vec![], mine.clone()));

    // A friend who helped and left makes it a party's climb. Ann has had her turn: it counts for Ben.
    let mut b = Bot::new(&s, "Ben").await;
    let (code, _) = b.daily(Class::Seal).await;
    let mut c = Bot::join(&s, "Cat", Class::Hyrax, &code).await;
    c.send(ClientMsg::LeaveRoom).await;
    c.until("left", |_, m| matches!(m, ServerMsg::Left)).await;
    b.wait_for("Cat to go", |v| v.players.len() == 1).await;
    b.lose().await;
    let (now, party, his) = b.board("").await;
    assert_eq!((now.len(), party.len()), (1, 1));
    assert_eq!(party[0].players.iter().map(|p| p.name.as_str()).collect::<Vec<_>>(), ["Ben", "Cat"]);
    assert_eq!(his.as_ref(), Some(&party[0]));
    assert_eq!(c.board(&date).await.2, None, "leaving is not finishing");

    // Not a day.
    c.send(ClientMsg::GetDaily { date: "../rooms/ABCDE".into() }).await;
    c.error("bad_date").await;

    // On disk without tokens, and back after a restart.
    stop(s).await;
    let file = std::fs::read_to_string(dir.path().join(format!("daily/{date}.json"))).unwrap();
    assert!(!file.contains(&token));
    let s = server(fast(on_disk(dir.path())));
    let mut a = Bot::with_token(&s, "Ann", Some(token)).await;
    assert_eq!(a.board(&date).await, (solo, party, mine));
}

/// Somebody who leaves a daily run and comes back is one climber, even after closing the game in between.
#[tokio::test(flavor = "multi_thread")]
async fn a_climber_who_came_back_is_listed_once() {
    let s = server(fast(Config::default()));
    let mut a = Bot::new(&s, "Ann").await;
    let (code, date) = a.daily(Class::Dino).await;
    let mut b = Bot::join(&s, "Ben", Class::Seal, &code).await;
    for restart in [false, true] {
        b.send(ClientMsg::LeaveRoom).await;
        b.until("left", |_, m| matches!(m, ServerMsg::Left)).await;
        a.until("Ben to go", |b, _| b.view.as_ref().is_some_and(|v| v.players.len() == 1)).await;
        if restart {
            let token = b.token.clone();
            b.ws.close(None).await.unwrap();
            while b.recv().await.is_some() {}
            tokio::time::sleep(Duration::from_millis(300)).await;
            b = Bot::with_token(&s, "Ben", Some(token.clone())).await;
            assert_eq!(b.token, token);
        }
        b.view = None;
        b.send(join_room(code.clone(), Class::Seal, 5)).await;
        b.in_run().await;
        a.wait_for("Ben again", |v| v.players.len() == 2).await;
    }
    // A real helper still counts.
    let mut c = Bot::join(&s, "Cat", Class::Hyrax, &code).await;
    c.send(ClientMsg::LeaveRoom).await;
    c.until("left", |_, m| matches!(m, ServerMsg::Left)).await;
    let ben = tokio::spawn(async move { b.play(|_| false).await });
    a.play(|_| false).await;
    ben.await.unwrap();
    let (_, party, _) = a.board(&date).await;
    assert_eq!(party[0].players.iter().map(|p| p.name.as_str()).collect::<Vec<_>>(), ["Ann", "Ben", "Cat"]);
    // Tokens are ours to make: a made-up one is not taken over.
    assert_ne!(Bot::with_token(&s, "Eve", Some("1234".into())).await.token, "1234");
}

/// A leaderboard screen waits for its answer, so there is always one, however fast it asks.
#[tokio::test(flavor = "multi_thread")]
async fn every_question_about_the_board_is_answered() {
    let s = server(Config::default());
    let mut a = Bot::new(&s, "Ann").await;
    for _ in 0..80 {
        a.send(ClientMsg::GetDaily { date: String::new() }).await;
    }
    let (mut boards, mut refusals) = (0, 0);
    while boards + refusals < 80 {
        match a.recv().await.expect("still connected") {
            ServerMsg::Daily { .. } => boards += 1,
            ServerMsg::Error { code, .. } if code == "rate_limited" => refusals += 1,
            m => panic!("{m:?}"),
        }
    }
    println!("{boards} boards, {refusals} refusals");
    assert!(boards >= 15 && refusals > 0, "two weeks of paging are fine, more is not");
}

#[tokio::test(flavor = "multi_thread")]
async fn a_board_the_disk_refused_is_written_later() {
    let dir = tempfile::tempdir().unwrap();
    let s = server(fast(Config { daily_retry: Duration::from_millis(200), ..on_disk(dir.path()) }));
    let daily = dir.path().join("daily");
    std::fs::remove_dir(&daily).unwrap();
    std::fs::write(&daily, "in the way").unwrap();
    let mut a = Bot::new(&s, "Ann").await;
    let (_, date) = a.daily(Class::Dino).await;
    a.lose().await;
    assert_eq!(a.board(&date).await.0.len(), 1);
    tokio::time::sleep(Duration::from_millis(500)).await;
    std::fs::remove_file(&daily).unwrap();
    std::fs::create_dir(&daily).unwrap();
    // Without another result and without a shutdown.
    let end = Instant::now() + Duration::from_secs(10);
    while !daily.join(format!("{date}.json")).exists() {
        assert!(Instant::now() < end, "never written");
        tokio::time::sleep(Duration::from_millis(50)).await;
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn no_leaderboard_at_home_or_for_boosted_runs() {
    let dir = tempfile::tempdir().unwrap();
    let home = server(fast(Config::embedded(dir.path().into())));
    let mut a = Bot::new(&home, "Ann").await;
    a.send(ClientMsg::GetDaily { date: String::new() }).await;
    a.error("not_offered").await;
    let (_, _) = a.daily(Class::Dino).await;
    a.lose().await;
    assert!(!dir.path().join("daily").exists());

    let s = server(fast(Config { dev_boost: Some("hp=1".parse().unwrap()), ..Config::default() }));
    let mut b = Bot::new(&s, "Ben").await;
    let (_, date) = b.daily(Class::Dino).await;
    b.lose().await;
    assert_eq!(b.board(&date).await, (vec![], vec![], None));
}

/// The Bond that clients bring along reaches the rules, within its bounds, and survives a restart.
#[tokio::test(flavor = "multi_thread")]
async fn bond_reaches_the_run() {
    let dir = tempfile::tempdir().unwrap();
    let s = server(fast(on_disk(dir.path())));
    let mut a = Bot::new(&s, "Ann").await;
    a.send(create(Class::Dino, 4, |r| (r.extinction, r.seed, r.public, r.mode) = (0, None, true, Mode::Standard))).await;
    a.until("lobby", |b, _| b.lobby.is_some()).await;
    let code = a.lobby.as_ref().unwrap().code.clone();
    a.send(set_class(Class::Ptero, -3)).await;
    a.until("the class", |b, _| b.lobby.as_ref().is_some_and(|l| l.players[0].class == Class::Ptero)).await;
    let mut b = Bot::new(&s, "Ben").await;
    b.send(quick_play(Class::Seal, 2)).await;
    b.until("lobby", |b, _| b.lobby.is_some()).await;
    // An older kind of message without a Bond means everything.
    let mut c = Bot::new(&s, "Cat").await;
    c.ws.send(Message::text(format!(r#"{{"t":"join_room","code":"{code}","class":"Dino"}}"#))).await.unwrap();
    c.until("lobby", |b, _| b.lobby.is_some()).await;
    for x in [&mut a, &mut b, &mut c] {
        x.ready().await;
    }
    a.in_run().await;
    let mut d = Bot::new(&s, "Dan").await;
    d.send(join_room(code.clone(), Class::Hyrax, 99)).await;
    d.in_run().await;
    stop(s).await;
    let file: Value = serde_json::from_slice(&std::fs::read(dir.path().join(format!("rooms/{code}.json"))).unwrap()).unwrap();
    let bonds = |v: &Value| v.as_array().unwrap().iter().map(|p| p["bond"].as_i64().unwrap()).collect::<Vec<_>>();
    assert_eq!((bonds(&file["run"]["players"]), bonds(&file["header"]["seats"])), (vec![0, 2, 5, 5], vec![0, 2, 5, 5]));
}

// --------------------------------------------------------------- ways to play

impl Bot {
    fn l(&self) -> &LobbyView {
        self.lobby.as_ref().expect("in a lobby")
    }
    async fn lobby(&mut self, what: &str, f: impl Fn(&LobbyView) -> bool) {
        if self.view.is_none() && self.lobby.as_ref().is_some_and(&f) {
            return;
        }
        self.until(what, |b, _| b.view.is_none() && b.lobby.as_ref().is_some_and(&f)).await;
    }
    async fn raw(&mut self, json: Value) {
        self.ws.send(Message::text(json.to_string())).await.unwrap();
    }
    fn my_seat(&self) -> &LobbyPlayer {
        self.l().players.iter().find(|p| p.id == self.id).unwrap()
    }
    fn my_summary(&self) -> &PlayerSummary {
        self.v().players.iter().find(|p| p.id == self.id).unwrap()
    }
}

/// Modifiers that go together, and one of the tolls.
fn some_modifiers() -> (Vec<Id>, Id) {
    let db = tt_core::content::content();
    let ids: Vec<Id> = db.modifiers.keys().cloned().collect();
    let legal = tt_core::modes::legal(db, &ids);
    (legal.into_iter().take(3).collect(), db.modifiers.values().find(|m| m.toll).expect("a toll").id.clone())
}

#[tokio::test(flavor = "multi_thread")]
async fn the_rules_of_a_custom_climb_are_agreed_on() {
    let s = server(fast(Config::default()));
    let (ids, toll) = some_modifiers();
    let mut host = Bot::new(&s, "Host").await;
    host.send(create(Class::Dino, 5, |r| (r.mode, r.modifiers) = (Mode::Custom, vec![ids[0].clone()]))).await;
    host.lobby("a lobby", |l| l.mode == Mode::Custom && l.modifiers.len() == 1).await;
    let code = host.l().code.clone();
    let mut guest = Bot::join(&s, "Guest", Class::Seal, &code).await;
    assert_eq!(guest.l().modifiers[0].id, ids[0], "a guest sees them at once");

    // Whatever a host sends, what the lobby says is sane and is what will be played.
    guest.ready().await;
    host.lobby("a ready guest", |l| l.players.iter().any(|p| p.ready)).await;
    let mut asked = vec!["nonsense".to_string(), toll.clone(), "x".repeat(2000)];
    asked.extend(ids.iter().chain(&ids).cloned());
    host.send(ClientMsg::SetRules { modifiers: asked, endless: true, seed: Some("[b] my seed".into()) }).await;
    host.lobby("the rules", |l| l.modifiers.len() == ids.len()).await;
    let l = host.l().clone();
    assert_eq!(l.modifiers.iter().map(|m| &m.id).collect::<Vec<_>>(), ids.iter().collect::<Vec<_>>());
    assert!(l.endless && l.seed.as_deref() == Some("BMYSEED") && l.score_pct == tt_core::modes::score_pct(tt_core::content::content(), &ids));
    assert!(l.players.iter().all(|p| !p.ready), "everybody has to agree again");

    // Pressed before the new rules can have been read.
    guest.lobby("the rules", |l| l.modifiers.len() == ids.len()).await;
    guest.ready().await;
    guest.error("rules_changed").await;
    host.ready().await;
    host.lobby("a ready host", |l| l.players.iter().any(|p| p.ready)).await;
    assert!(host.view.is_none());
    // The same rules once more change nothing, so nobody has to agree again.
    host.send(ClientMsg::SetRules { modifiers: ids.clone(), endless: true, seed: Some("BMYSEED".into()) }).await;
    host.until("an answer", |_, m| matches!(m, ServerMsg::Lobby { .. })).await;
    assert!(host.my_seat().ready);
    host.send(ClientMsg::SetExtinction { level: 99 }).await;
    host.lobby("Extinction", |l| l.extinction == 15 && l.players.iter().all(|p| !p.ready)).await;

    guest.send(ClientMsg::SetRules { modifiers: vec![], endless: false, seed: None }).await;
    guest.error("not_host").await;
    tokio::time::sleep(Duration::from_millis(600)).await;
    for b in [&mut host, &mut guest] {
        b.ready().await;
    }
    for b in [&mut host, &mut guest] {
        b.in_run().await;
        assert_eq!((b.v().mode, b.v().extinction, b.v().endless, b.v().seed.as_str(), &b.v().twists), (Mode::Custom, 15, true, "BMYSEED", &l.modifiers));
    }
    // Too late now.
    host.send(ClientMsg::SetRules { modifiers: vec![], endless: false, seed: None }).await;
    host.error("already_started").await;
}

#[tokio::test(flavor = "multi_thread")]
async fn only_custom_has_rules_and_shared_climbs_fix_everything() {
    let s = server(fast(Config::default()));
    let (ids, _) = some_modifiers();
    let ask = |mode| create(Class::Seal, 5, |r| (r.mode, r.modifiers, r.endless, r.extinction, r.seed) = (mode, ids.clone(), true, 4, Some("MINE".into())));
    for mode in [Mode::Standard, Mode::Endless, Mode::Daily, Mode::Weekly] {
        let mut b = Bot::new(&s, "Ann").await;
        b.send(ask(mode)).await;
        b.lobby("the lobby", |l| l.mode == mode).await;
        let l = b.l().clone();
        assert_eq!((l.endless, l.daily), (mode == Mode::Endless, mode == Mode::Daily));
        b.send(ClientMsg::SetRules { modifiers: ids.clone(), endless: true, seed: None }).await;
        b.error("not_custom").await;
        if mode.shared() {
            assert!(l.seed.is_none() && !l.modifiers.is_empty());
            b.send(ClientMsg::SetExtinction { level: 2 }).await;
            b.error("fixed_rules").await;
        } else {
            assert_eq!((l.extinction, l.seed.as_deref(), l.modifiers.len(), l.score_pct), (4, Some("MINE"), 0, 100));
        }
        b.ready().await;
        b.in_run().await;
        let v = b.v();
        assert_eq!((v.mode, v.extinction, v.endless, &v.twists), (mode, l.extinction, l.endless, &l.modifiers), "played as shown");
    }
}

/// Quick play is for people who have not read any rules.
#[tokio::test(flavor = "multi_thread")]
async fn quick_play_does_not_end_in_a_custom_room() {
    let s = server(Config::default());
    let mut host = Bot::new(&s, "Host").await;
    host.send(create(Class::Dino, 5, |r| (r.mode, r.public) = (Mode::Custom, true))).await;
    host.lobby("a lobby", |_| true).await;
    let mut b = Bot::new(&s, "Hasty").await;
    b.send(ClientMsg::ListRooms).await;
    b.until("rooms", |_, m| matches!(m, ServerMsg::Rooms { rooms, .. } if rooms.len() == 1 && rooms[0].mode == Mode::Custom)).await;
    b.send(quick_play(Class::Seal, 5)).await;
    b.lobby("another room", |_| true).await;
    assert!(b.l().code != host.l().code && b.l().mode == Mode::Standard);
}

/// Ill-formed and oversized wishes: refused or trimmed, and the server lives on.
#[tokio::test(flavor = "multi_thread")]
async fn hostile_wishes_are_trimmed() {
    use serde_json::json;
    let s = server(fast(Config::default()));
    let mut b = Bot::new(&s, "Mallory").await;
    for bad in [
        json!({ "t": "create_room", "class": "Dino", "public": false, "mode": "Chess" }),
        json!({ "t": "create_room", "class": "Dino", "public": false, "modifiers": "all" }),
        json!({ "t": "create_room", "class": "Dino", "public": false, "modifiers": [1, 2] }),
        json!({ "t": "create_room", "class": "Dino", "public": false, "story": 5 }),
        json!({ "t": "create_room", "class": "Dino", "public": false, "story": { "chapter": 1e99 } }),
        json!({ "t": "create_room", "class": "Unicorn", "public": false }),
    ] {
        b.raw(bad).await;
        b.error("bad_message").await;
        tokio::time::sleep(Duration::from_millis(510)).await; // it scolds no more than twice a second
    }
    let flags: Vec<String> = (0..900).map(|i| format!("flag{i}")).chain(["[b]".into(), "x".repeat(500)]).collect();
    let story = json!({ "chapter": 2_000_000_000, "flags": flags, "keepsake": true, "alt": true });
    b.raw(json!({ "t": "create_room", "class": "Mammoth", "public": false, "mode": "Custom", "extinction": -5, "bond": -9, "loadout": "z".repeat(300), "story": story })).await;
    b.lobby("a lobby all the same", |_| true).await;
    assert_eq!((b.l().extinction, b.my_seat().loadout.as_str(), b.my_seat().class), (0, "mammoth_classic", Class::Mammoth));
    b.send(ClientMsg::SetRules { modifiers: vec!["a".into(); 3000], endless: false, seed: Some("?".repeat(500)) }).await;
    b.until("an answer", |_, m| matches!(m, ServerMsg::Lobby { .. })).await;
    assert!(b.l().modifiers.is_empty() && b.l().seed.is_none());
    b.ready().await;
    b.in_run().await;
    let story = &b.v().me.story;
    assert!(story.chapter == 5 && story.flags.len() <= 48 && story.flags.iter().all(|f| f.starts_with("flag")), "{story:?}");
    for c in [Command::VoteToll { index: 0 }, Command::VoteRest, Command::VoteToll { index: u32::MAX }] {
        b.cmd(c).await;
        b.error("not_now").await;
    }
}

/// What the next run in the same room should know has changed with the last one.
#[tokio::test(flavor = "multi_thread")]
async fn a_rematch_goes_by_what_is_brought_now() {
    let s = server(fast(Config::default()));
    let db = tt_core::content::content();
    let other = db.loadouts_of(Class::Dino).into_iter().next_back().unwrap().clone();
    let mut b = Bot::new(&s, "Ann").await;
    let bring = |loadout: &str, chapter: i32| ClientMsg::SetClass {
        class: Class::Dino,
        bond: 5,
        loadout: loadout.into(),
        story: StoryProgress { chapter, flags: vec![format!("seen_{chapter}")], ..StoryProgress::default() },
    };
    b.send(create(Class::Dino, 0, |r| r.mode = Mode::Endless)).await;
    b.lobby("a lobby", |_| true).await;
    b.ready().await;
    b.in_run().await;
    assert_eq!((b.my_summary().loadout.as_str(), b.v().me.story.chapter), ("dino_classic", 0));
    b.lose().await;
    b.send(ClientMsg::ReturnToLobby).await;
    b.lobby("the lobby", |l| l.mode == Mode::Endless && l.endless).await;
    b.send(bring(&other.id, 2)).await;
    b.lobby("the loadout", |l| l.players[0].loadout == other.id).await;
    b.ready().await;
    b.in_run().await;
    assert_eq!((b.my_summary().loadout.as_str(), b.v().me.story.chapter, b.v().me.story.flags.clone()), (other.id.as_str(), 2, vec!["seen_2".to_string()]));
}

impl Bot {
    async fn weekly(&mut self, class: Class) -> String {
        self.lobby = None;
        self.send(create(class, 0, |r| r.mode = Mode::Weekly)).await;
        self.lobby("lobby", |l| l.mode == Mode::Weekly).await;
        self.ready().await;
        self.in_run().await;
        self.v().seed.strip_prefix("WEEKLY-").unwrap().to_string()
    }
    async fn week(&mut self, week: &str) -> Board {
        self.send(ClientMsg::GetWeekly { week: week.into() }).await;
        self.until("the board", |_, m| matches!(m, ServerMsg::Weekly { .. })).await;
        let Some(ServerMsg::Weekly { solo, party, mine, .. }) = self.log.pop() else { unreachable!() };
        (solo, party, mine)
    }
    fn score(&self) -> i32 {
        let RoomView::Over { summary, .. } = &self.v().room else { panic!("not over") };
        summary.score
    }
}

#[tokio::test(flavor = "multi_thread")]
async fn the_best_weekly_climb_counts() {
    let dir = tempfile::tempdir().unwrap();
    let s = server(fast(on_disk(dir.path())));
    let mut a = Bot::new(&s, "Ann").await;
    let week = a.weekly(Class::Dino).await;
    assert_eq!(a.week("").await, (vec![], vec![], None));
    a.lose().await;
    let mut best = a.score();
    assert_eq!(a.week(&week).await.2.unwrap().score, best);
    // Again in the same room, trying harder; the week stays what it was.
    for _ in 0..2 {
        a.send(ClientMsg::ReturnToLobby).await;
        a.lobby("the lobby", |l| l.mode == Mode::Weekly && !l.modifiers.is_empty()).await;
        a.ready().await;
        a.in_run().await;
        a.play(|_| false).await;
        best = best.max(a.score());
        let (solo, party, mine) = a.week(&week).await;
        assert_eq!((solo.len(), party.len(), solo[0].score, mine.unwrap().score), (1, 0, best, best));
    }
    // With a friend it is another board.
    let mut b = Bot::new(&s, "Ben").await;
    b.weekly(Class::Seal).await;
    let code = b.v().code.clone();
    let mut c = Bot::join(&s, "Cat", Class::Hyrax, &code).await;
    c.send(ClientMsg::LeaveRoom).await;
    b.wait_for("Cat to go", |v| v.players.len() == 1).await;
    b.lose().await;
    let (solo, party, mine) = b.week("").await;
    assert_eq!((solo.len(), party.len(), mine.unwrap().players.len()), (1, 1, 2));
    // Who climbs both ways hears of both.
    b.send(ClientMsg::LeaveRoom).await;
    b.weekly(Class::Seal).await;
    b.lose().await;
    b.send(ClientMsg::GetWeekly { week: String::new() }).await;
    let board = loop {
        let Some(Ok(Message::Text(t))) = b.ws.next().await else { panic!("no board") };
        let m: Value = serde_json::from_str(&t).unwrap();
        if m["t"] == "weekly" {
            break m;
        }
    };
    let size = |k: &str| board[k]["players"].as_array().map(Vec::len);
    assert_eq!((size("mine_solo"), size("mine_party")), (Some(1), Some(2)), "{board}");
    assert_eq!(b.board("").await, (vec![], vec![], None), "nothing to do with the day");

    for bad in ["../rooms/ABCDE", "2020-W01", "2026-12-31", "2999-W01"] {
        b.send(ClientMsg::GetWeekly { week: bad.into() }).await;
        b.error("bad_week").await;
    }
    let token = a.token.clone();
    stop(s).await;
    let file = std::fs::read_to_string(dir.path().join(format!("weekly/{week}.json"))).unwrap();
    assert!(!file.contains(&token));
    let s = server(fast(on_disk(dir.path())));
    let mut a = Bot::with_token(&s, "Ann", Some(token)).await;
    assert_eq!(a.week(&week).await.2.unwrap().score, best);

    let home = tempfile::tempdir().unwrap();
    let h = server(fast(Config::embedded(home.path().into())));
    let mut b = Bot::new(&h, "Home").await;
    b.weekly(Class::Dino).await;
    b.lose().await;
    b.send(ClientMsg::GetWeekly { week: String::new() }).await;
    b.error("not_offered").await;
    assert!(!home.path().join("weekly").exists());
}

/// Rewrite a saved room while no server runs.
fn doctor(dir: &Path, code: &str, f: impl FnOnce(&mut Value)) {
    let path = dir.join(format!("rooms/{code}.json"));
    let mut file: Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    f(&mut file);
    std::fs::write(&path, file.to_string()).unwrap();
}

#[tokio::test(flavor = "multi_thread")]
async fn rooms_of_every_kind_survive_a_restart() {
    let dir = tempfile::tempdir().unwrap();
    let s = server(fast(on_disk(dir.path())));
    let (ids, _) = some_modifiers();
    let mut host = Bot::new(&s, "Host").await;
    host.send(create(Class::Dino, 3, |r| (r.mode, r.modifiers, r.endless, r.extinction) = (Mode::Custom, ids.clone(), true, 2))).await;
    host.lobby("a lobby", |_| true).await;
    let story = StoryProgress { chapter: 2, flags: vec!["kind".into()], keepsake: false, alt: false };
    host.send(ClientMsg::SetClass { class: Class::Ptero, bond: 3, loadout: String::new(), story: story.clone() }).await;
    host.lobby("the class", |l| l.players[0].class == Class::Ptero).await;
    let before = host.l().clone();
    let token = host.token.clone();
    stop(s).await;
    let s = server(fast(on_disk(dir.path())));
    let mut host = Bot::with_token(&s, "Host", Some(token.clone())).await;
    host.lobby("the lobby", |_| true).await;
    assert_eq!(host.l(), &before);
    host.ready().await;
    host.in_run().await;
    assert_eq!((host.v().twists.len(), &host.v().me.story), (ids.len(), &story));
    let before = host.v().clone();
    stop(s).await;
    let h = saved_runs(dir.path()).remove(0);
    assert_eq!((h.mode, h.daily, h.modifiers, h.endless, h.loop_), (Mode::Custom, false, ids, true, 0));
    let s = server(fast(on_disk(dir.path())));
    let mut host = Bot::with_token(&s, "Host", Some(token.clone())).await;
    host.in_run().await;
    assert_eq!(host.v(), &before);
    stop(s).await;

    // As a server from before all this wrote it.
    doctor(dir.path(), &h.code, |file| {
        let header = file["header"].as_object_mut().unwrap();
        for k in ["mode", "modifiers", "endless", "loop"] {
            header.remove(k);
        }
        header.insert("daily".into(), true.into());
        let seat = header["seats"][0].as_object_mut().unwrap();
        seat.remove("loadout");
        seat.remove("story");
        file["run"] = Value::Null;
    });
    let s = server(fast(on_disk(dir.path())));
    let mut host = Bot::with_token(&s, "Host", Some(token)).await;
    host.lobby("an old lobby", |l| l.daily && l.mode == Mode::Daily && !l.endless).await;
}

/// Three in a room of this kind, put there by way of the save. The first two are back, the third is not yet.
async fn gathered(dir: &Path, mode: Mode, cfg: impl Fn() -> Config, room: Value, page: Option<&str>) -> (Embedded, Bot, Bot, String) {
    let s = server(cfg());
    let mut a = Bot::new(&s, "Ann").await;
    a.send(create(Class::Dino, 5, |r| (r.mode, r.seed) = (mode, Some("COUNCIL".into())))).await;
    a.lobby("a lobby", |_| true).await;
    let code = a.l().code.clone();
    let mut b = Bot::join(&s, "Ben", Class::Seal, &code).await;
    let mut c = Bot::join(&s, "Cat", Class::Hyrax, &code).await;
    for x in [&mut a, &mut b, &mut c] {
        x.ready().await;
    }
    a.in_run().await;
    let tokens = [a, b, c].map(|x| x.token.clone());
    stop(s).await;
    doctor(dir, &code, |file| {
        let run = &mut file["run"];
        run["room"] = room;
        run["floor"] = 3.into();
        if run["room"].get("Toll").is_some() {
            run["act"] = 4.into();
        }
        for p in run["players"].as_array_mut().unwrap() {
            p["choices"] = Value::Array(vec![]);
            p["here"]["page"] = page.into();
            p["here"]["vote"] = Value::Null;
            p["here"]["done"] = false.into();
        }
    });
    let s = server(cfg());
    let [ta, tb, tc] = tokens;
    let mut a = Bot::with_token(&s, "Ann", Some(ta)).await;
    let mut b = Bot::with_token(&s, "Ben", Some(tb)).await;
    a.in_run().await;
    b.in_run().await;
    (s, a, b, tc)
}
fn council(v: &GameView) -> Option<&CouncilView> {
    match &v.room {
        RoomView::Event { council, .. } => council.as_ref(),
        _ => None,
    }
}
fn some_council(vote: bool) -> (Value, String) {
    let db = tt_core::content::content();
    let e = db
        .events
        .values()
        .find(|e| matches!(&e.council, Some(Council::Vote { .. }) if vote) || matches!(&e.council, Some(Council::Secret { .. }) if !vote))
        .expect("a council");
    (serde_json::json!({ "Event": e.id }), e.pages[0].id.clone())
}

#[tokio::test(flavor = "multi_thread")]
async fn a_council_outlasts_a_lost_line() {
    for vote in [true, false] {
        let dir = tempfile::tempdir().unwrap();
        let (room, page) = some_council(vote);
        let cfg = || fast(on_disk(dir.path()));
        let (s, mut a, mut b, cat) = gathered(dir.path(), Mode::Standard, cfg, room, Some(&page)).await;
        let mut c = Bot::with_token(&s, "Cat", Some(cat.clone())).await;
        c.in_run().await;
        assert_eq!(council(a.v()).unwrap().kind, if vote { "vote" } else { "secret" });

        a.cmd(Command::PickEventOption { index: 99 }).await;
        a.error("bad_pick").await;
        a.cmd(Command::PickEventOption { index: 0 }).await;
        b.wait_for("Ann's vote", |v| council(v).is_some_and(|c| c.voted.len() == 1)).await;
        let seen = council(b.v()).unwrap();
        assert!(seen.reveal.is_empty() && seen.mine.is_none() && seen.winner.is_none(), "nobody is told what others chose");
        // Changing one's mind.
        a.cmd(Command::PickEventOption { index: 1 }).await;
        a.wait_for("the new vote", |v| council(v).is_some_and(|c| c.mine == Some(1))).await;
        // Ann's line drops after voting: her vote is still there when she is back.
        let token = a.token.clone();
        drop(a);
        b.wait_for("the drop", |v| v.players.iter().any(|p| !p.connected)).await;
        let mut a = Bot::with_token(&s, "Ann", Some(token)).await;
        a.in_run().await;
        assert_eq!(council(a.v()).unwrap().mine, Some(1));
        // Cat's drops before voting: nobody waits.
        drop(c);
        b.wait_for("the drop", |v| v.players.iter().any(|p| !p.connected)).await;
        b.cmd(Command::PickEventOption { index: 1 }).await;
        for x in [&mut a, &mut b] {
            x.wait_for("the decision", |v| council(v).is_some_and(|c| !c.reveal.is_empty())).await;
            let c = council(x.v()).unwrap();
            assert_eq!((c.reveal.len(), c.winner), (2, vote.then_some(1)));
        }
        assert!(b.events.iter().any(|e| matches!(e, GameEvent::CouncilDecided { .. })));
        // Cat finds it decided, and is not asked any more.
        let mut c = Bot::with_token(&s, "Cat", Some(cat)).await;
        c.in_run().await;
        assert_eq!(council(c.v()).unwrap().reveal.len(), 2);
        c.cmd(Command::PickEventOption { index: 0 }).await;
        c.until("a refusal", |_, m| matches!(m, ServerMsg::Error { code, .. } if code != "internal")).await;
        let games = [a, b, c].map(|mut x| {
            tokio::spawn(async move {
                x.play(|b| !matches!(b.v().room, RoomView::Event { .. })).await;
            })
        });
        for g in games {
            g.await.unwrap();
        }
    }
}

/// Somebody who fell asleep votes in the end, and nobody else is hurried.
#[tokio::test(flavor = "multi_thread")]
async fn an_idle_councillor_is_voted_for() {
    let dir = tempfile::tempdir().unwrap();
    let (room, page) = some_council(true);
    let cfg = || fast(Config { afk_timeout: Duration::from_millis(1500), restart_grace: Duration::ZERO, ..on_disk(dir.path()) });
    let (_s, mut a, mut b, _) = gathered(dir.path(), Mode::Standard, cfg, room, Some(&page)).await;
    a.cmd(Command::PickEventOption { index: 0 }).await;
    let ben = b.id;
    a.until("a warning", |_, m| matches!(m, ServerMsg::TurnTimer { waiting_for, .. } if *waiting_for == [ben])).await;
    b.wait_for("the decision", |v| council(v).is_some_and(|c| c.reveal.len() == 2)).await;
}

fn tolls() -> Value {
    let ids: Vec<Id> = tt_core::content::content().modifiers.values().filter(|m| m.toll && !m.party_only).map(|m| m.id.clone()).take(3).collect();
    serde_json::json!({ "Toll": ids })
}

#[tokio::test(flavor = "multi_thread")]
async fn the_party_pays_a_toll_or_rests() {
    for rest in [false, true] {
        let dir = tempfile::tempdir().unwrap();
        let (s, mut a, mut b, cat) = gathered(dir.path(), Mode::Endless, || fast(on_disk(dir.path())), tolls(), None).await;
        let mut c = Bot::with_token(&s, "Cat", Some(cat.clone())).await;
        c.in_run().await;
        assert!(matches!(&a.v().room, RoomView::Toll { next: 1, options, votes, rest } if !options.is_empty() && votes.is_empty() && rest.is_empty()));
        a.cmd(Command::VoteToll { index: 77 }).await;
        a.error("bad_pick").await;
        a.cmd(Command::VoteRest).await;
        b.wait_for("Ann's wish", |v| matches!(&v.room, RoomView::Toll { rest, .. } if rest.len() == 1)).await;
        b.cmd(if rest { Command::VoteRest } else { Command::VoteToll { index: 0 } }).await;
        // Cat has a say only while she is here.
        a.wait_for("Ben's vote", |v| matches!(&v.room, RoomView::Toll { rest, votes, .. } if rest.len() + votes.len() == 2)).await;
        drop(c);
        for x in [&mut a, &mut b] {
            if rest {
                x.wait_for("the end", |v| matches!(v.room, RoomView::Over { victory: true, .. })).await;
            } else {
                x.wait_for("the next loop", |v| v.loop_ == 1 && matches!(v.room, RoomView::Map)).await;
                assert_eq!(x.v().twists.iter().filter(|t| t.toll).count(), 1);
            }
        }
        let mut c = Bot::with_token(&s, "Cat", Some(cat)).await;
        c.in_run().await;
        assert_eq!((c.v().loop_, matches!(c.v().room, RoomView::Over { .. })), (i32::from(!rest), rest));
        if !rest {
            stop(s).await;
            assert_eq!(saved_runs(dir.path())[0].loop_, 1);
        }
    }
}

/// An idle player goes along with the others; alone against a wish to climb on, sleep is not a wish to stop.
#[tokio::test(flavor = "multi_thread")]
async fn an_idle_player_follows_at_the_crossroads() {
    for rest in [false, true] {
        let dir = tempfile::tempdir().unwrap();
        let cfg = || fast(Config { afk_timeout: Duration::from_millis(1000), restart_grace: Duration::ZERO, ..on_disk(dir.path()) });
        let (_s, mut a, mut b, _) = gathered(dir.path(), Mode::Endless, cfg, tolls(), None).await;
        a.cmd(if rest { Command::VoteRest } else { Command::VoteToll { index: 1 } }).await;
        let wanted = tolls()["Toll"][1].clone();
        b.wait_for("the party to go on", |v| !matches!(v.room, RoomView::Toll { .. })).await;
        match rest {
            true => assert!(matches!(b.v().room, RoomView::Over { victory: true, .. })),
            false => assert!(b.v().twists.iter().any(|t| wanted == t.id.as_str())),
        }
    }
}
