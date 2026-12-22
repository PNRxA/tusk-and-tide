//! `TtClient`: everything the UI needs to play, online or alone.
use crate::{
    convert::{dict_of, from_variant, to_array, to_dict},
    lan::{Announcer, Listener, Notice},
    net::{Event, Link, normalise_url},
    profile_api as profile,
};
use godot::prelude::*;
use serde_json::Value;
use std::{
    collections::BTreeMap,
    net::{IpAddr, Ipv4Addr, SocketAddr, UdpSocket},
    path::PathBuf,
};
use tt_core::{protocol::*, schema::Class};
use tt_server::{DEFAULT_PORT, Embedded};

/// Token key for the server inside this game, whatever port it lands on.
const LOCAL: &str = "local";

pub fn parse_class(s: &str) -> Option<Class> {
    [("dino", Class::Dino), ("seal", Class::Seal), ("hyrax", Class::Hyrax), ("ptero", Class::Ptero)]
        .into_iter()
        .find(|(n, _)| s.eq_ignore_ascii_case(n))
        .map(|(_, c)| c)
}

/// "hyrax" -> "Hyrax"; unknown names pass through.
pub fn class_name(s: &str) -> String {
    parse_class(s).map_or_else(|| s.to_string(), |c| crate::profile::class_key(c).to_string())
}

#[derive(Clone, Copy, PartialEq)]
enum State {
    Offline,
    Connecting,
    Online,
    Reconnecting,
}

/// Connection to a Tusk & Tide server (or to one inside this game, for solo and LAN play).
/// Put one in the tree, e.g. as an autoload, and listen to its signals.
#[derive(GodotClass)]
#[class(init, base=Node)]
pub struct TtClient {
    base: Base<Node>,
    link: Option<Link>,
    /// Bumped whenever `link` is replaced, so that leftovers of an old one are ignored.
    generation: u64,
    embedded: Option<Embedded>,
    #[init(val = State::Offline)]
    state: State,
    /// Which token to use and remember.
    token_key: String,
    player: i64,
    lobby: VarDictionary,
    view: VarDictionary,
    code: String,
    latency: i64,
    /// Requests made while connecting, sent once the server has said hello.
    queued: Vec<ClientMsg>,
    /// `connect_to` was told to give up the seat kept on that server; true until the server has confirmed it.
    giving_up: bool,
    /// `leave_room` was called and not answered yet.
    leaving: bool,
    /// Class and Bond the server last heard from us.
    told: Option<(Class, i32)>,
    since_save: f64,
    /// Tells the network about our game, while it is open to it.
    announcer: Option<Announcer>,
    /// Hears about other people's.
    listener: Option<Listener>,
}

#[godot_api]
impl INode for TtClient {
    fn ready(&mut self) {
        // Networking must not stop while the game shows a pause menu.
        self.base_mut().set_process_mode(godot::classes::node::ProcessMode::ALWAYS);
    }

    fn process(&mut self, delta: f64) {
        let generation = self.generation;
        let mut events = vec![];
        if let Some(l) = &self.link {
            events.extend(l.rx.try_iter());
        }
        for e in events {
            if self.generation != generation {
                break;
            }
            self.handle(e);
        }
        // Only the newest list matters.
        if let Some(games) = self.listener.as_ref().and_then(|l| l.rx.try_iter().last()) {
            let games: VarArray = games.iter().map(|g| dict_of(g).to_variant()).collect();
            self.signals().lan_games().emit(&games);
        }
        self.since_save += delta;
        if self.since_save > 5.0 {
            self.since_save = 0.0;
            profile::save();
        }
    }

    fn exit_tree(&mut self) {
        self.close();
        self.listener = None;
        profile::save();
    }
}

impl TtClient {
    /// Say what is going on in our room to whoever listens on the network.
    fn announce(&self, notice: Option<Notice>) {
        if let Some(a) = &self.announcer {
            a.set(notice);
        }
    }
    fn lan_port(&self) -> u16 {
        self.embedded.as_ref().map_or(0, Embedded::port)
    }

    fn handle(&mut self, e: Event) {
        match e {
            Event::Connected { player, token, resumed } => {
                remember_token(&self.token_key, &token);
                self.state = State::Online;
                self.player = i64::from(player);
                if resumed {
                    profile::with(|p| p.missed_updates());
                }
                let giving_up = self.giving_up;
                let left = match (resumed, giving_up) {
                    (true, true) => {
                        // Nothing from the old room is shown; `left` follows when the server confirms.
                        self.send(ClientMsg::LeaveRoom);
                        None
                    }
                    (true, false) => None,
                    (false, true) => Some("requested"),
                    (false, false) => (!self.code.is_empty()).then_some("seat_lost"),
                };
                if !resumed {
                    (self.giving_up, self.leaving) = (false, false);
                    self.forget_room();
                }
                let queued = std::mem::take(&mut self.queued);
                let generation = self.generation;
                self.signals().connected().emit(i64::from(player), resumed && !giving_up);
                if let Some(why) = left.filter(|_| self.generation == generation) {
                    self.signals().left().emit(&GString::from(why));
                }
                if self.generation != generation {
                    return;
                }
                for m in queued {
                    self.send(m);
                }
            }
            Event::Reconnecting { attempt, delay, reason } => {
                if self.state == State::Online {
                    self.state = State::Reconnecting;
                }
                self.signals().reconnecting().emit(i64::from(attempt), delay.as_secs_f64(), &GString::from(reason.as_str()));
            }
            Event::Disconnected { code, reason } => {
                self.close();
                self.signals().disconnected().emit(&GString::from(code.as_str()), &GString::from(reason.as_str()));
            }
            Event::Latency(d) => self.latency = d.as_millis() as i64,
            Event::Message { json, typed } => self.message(&json, typed.map(|t| *t)),
        }
    }

    fn message(&mut self, json: &Value, typed: Option<ServerMsg>) {
        let tag = json["t"].as_str().unwrap_or("");
        if self.giving_up && !matches!(tag, "left" | "error" | "rooms" | "daily") {
            return; // the last words of a room nobody wants to see
        }
        match tag {
            "lobby" => {
                self.view = VarDictionary::new();
                self.lobby = dict(&json["lobby"]);
                self.code = json["lobby"]["code"].as_str().unwrap_or("").into();
                if let Some(ServerMsg::Lobby { lobby }) = typed {
                    let seat = lobby.players.iter().find(|p| i64::from(p.id) == self.player).map(|p| p.class);
                    if let Some(class) = seat {
                        let bond = bond_with(class);
                        if must_tell_bond(self.told, class, bond) {
                            self.send(ClientMsg::SetClass { class, bond });
                        }
                    }
                    self.announce(Some(Notice {
                        port: self.lan_port(),
                        host: lobby.players.iter().find(|p| p.id == lobby.host).map(|p| p.name.clone()).unwrap_or_default(),
                        players: lobby.players.len() as u32,
                        code: lobby.code,
                        act: 0,
                        floor: 0,
                        extinction: lobby.extinction,
                        started: false,
                        daily: lobby.daily,
                    }));
                }
                let d = self.lobby.clone();
                self.signals().lobby_updated().emit(&d);
            }
            "update" => {
                self.lobby = VarDictionary::new();
                self.view = dict(&json["view"]);
                self.code = json["view"]["code"].as_str().unwrap_or("").into();
                let (events, view) = (array(&json["events"]), self.view.clone());
                // The profile learns first, so that a results screen already shows this run.
                let (mut earned, mut bond) = (vec![], None);
                if let Some(ServerMsg::Update { events, view, .. }) = typed {
                    let me = view.players.iter().find(|p| p.id == view.me.id);
                    let notice = me.map(|me| Notice {
                        port: self.lan_port(),
                        code: view.code.clone(),
                        host: me.name.clone(),
                        players: view.players.len() as u32,
                        act: view.act,
                        floor: view.floor,
                        extinction: view.extinction,
                        started: true,
                        daily: view.seed.starts_with("DAILY-"),
                    });
                    // Nothing about our class is on its way during a run, so what it shows is what the server has.
                    self.told = self.told.filter(|(c, _)| me.is_some_and(|me| me.class == *c));
                    // Nobody can join a run that is over.
                    self.announce(notice.filter(|_| !matches!(view.room, RoomView::Over { .. })));
                    let runs = profile::with(|p| p.lifetime.runs);
                    earned = profile::with(|p| p.observe(&events, &view).into_iter().map(|a| profile::achievement_dict(a, p)).collect::<Vec<_>>());
                    bond = profile::with(|p| (p.lifetime.runs > runs).then(|| profile::bond_dict(p)));
                    if !earned.is_empty() || matches!(view.room, RoomView::Over { .. }) {
                        profile::save();
                    }
                }
                self.signals().game_updated().emit(&events, &view);
                if let Some(b) = bond.filter(|b| !b.is_empty()) {
                    self.signals().bond_gained().emit(&b);
                }
                for a in earned {
                    self.signals().achievement_unlocked().emit(&a);
                }
            }
            "daily" => self.signals().daily_board().emit(&dict(json)),
            "rooms" => self.signals().rooms().emit(&array(&json["rooms"])),
            "chat" => self.signals().chat().emit(int(&json["from"]), &string(&json["name"]), &string(&json["text"])),
            "emote" => self.signals().emote().emit(int(&json["from"]), &string(&json["emote"])),
            "ping" => self.signals().ping().emit(int(&json["from"]), int(&json["unit"]), int(&json["node"])),
            "presence" => self.signals().presence().emit(int(&json["player"]), &string(&json["name"]), &string(&json["what"])),
            "turn_timer" => self.signals().turn_timer().emit(&array(&json["waiting_for"]), int(&json["seconds"])),
            "left" => {
                let asked = std::mem::take(&mut self.leaving) | std::mem::take(&mut self.giving_up);
                self.forget_room();
                self.signals().left().emit(&GString::from(if asked { "requested" } else { "closed" }));
            }
            "error" => self.signals().error().emit(&string(&json["code"]), &string(&json["message"])),
            other => godot_warn!("TtClient: ignoring unknown message {other:?}"),
        }
    }

    fn forget_room(&mut self) {
        self.announce(None);
        self.lobby = VarDictionary::new();
        self.view = VarDictionary::new();
        self.code.clear();
    }

    fn fail(&mut self, code: &str, message: &str) {
        // Deferred: a signal in the middle of the caller's own function is a trap.
        self.base_mut().call_deferred("emit_signal", &["error".to_variant(), code.to_variant(), message.to_variant()]);
    }

    fn send(&mut self, m: ClientMsg) {
        match (self.state, &self.link) {
            (State::Online, Some(l)) => {
                self.told = class_and_bond(&m).or(self.told);
                l.send(m);
            }
            (State::Connecting, Some(_)) if !matches!(m, ClientMsg::Cmd { .. }) => self.queued.push(m),
            _ => self.fail("offline", "Not connected to a server."),
        }
    }

    fn cmd(&mut self, cmd: Command) {
        self.send(ClientMsg::Cmd { cmd });
    }

    fn with_class(&mut self, class: &GString, f: impl FnOnce(Class, i32) -> ClientMsg) {
        match parse_class(&class.to_string()) {
            Some(c) => self.send(f(c, bond_with(c))),
            None => self.fail("bad_class", "Choose Dino, Seal, Hyrax or Ptero."),
        }
    }

    fn close(&mut self) {
        self.generation += 1;
        self.link = None;
        self.announcer = None; // says goodbye
        self.embedded = None; // waits for the save to be written
        self.state = State::Offline;
        self.queued.clear();
        (self.giving_up, self.leaving) = (false, false);
        self.latency = 0;
        self.told = None;
        self.player = 0;
        self.forget_room();
    }

    fn open(&mut self, url: String, name: String, token_key: String) -> bool {
        self.generation += 1;
        let token = read_tokens().remove(&token_key);
        match Link::open(url, name, token) {
            Ok(l) => {
                self.link = Some(l);
                self.token_key = token_key;
                self.state = State::Connecting;
                true
            }
            Err(e) => {
                self.fail("internal", &format!("Could not start networking: {e}"));
                false
            }
        }
    }
}

fn bond_with(class: Class) -> i32 {
    profile::with(|p| p.bond(crate::profile::class_key(class)).0)
}
fn class_and_bond(m: &ClientMsg) -> Option<(Class, i32)> {
    match m {
        ClientMsg::CreateRoom { class, bond, .. }
        | ClientMsg::JoinRoom { class, bond, .. }
        | ClientMsg::QuickPlay { class, bond }
        | ClientMsg::SetClass { class, bond } => Some((*class, *bond)),
        _ => None,
    }
}
/// Back in the lobby after a run the Bond may have grown, and the next run should offer what was just unlocked.
/// When the seat still shows another class than the one last asked for, the answer to that is on its way: leave it alone.
fn must_tell_bond(told: Option<(Class, i32)>, seat: Class, bond: i32) -> bool {
    told.is_none_or(|(class, known)| class == seat && known != bond)
}

fn dict(v: &Value) -> VarDictionary {
    v.as_object().map(to_dict).unwrap_or_default()
}
fn array(v: &Value) -> VarArray {
    v.as_array().map(|a| to_array(a)).unwrap_or_default()
}
fn string(v: &Value) -> GString {
    GString::from(v.as_str().unwrap_or(""))
}
/// -1 stands for "none".
fn int(v: &Value) -> i64 {
    v.as_i64().unwrap_or(-1)
}
fn uint(i: i64) -> Option<u32> {
    u32::try_from(i).ok()
}
/// Out-of-range numbers become one the server will politely refuse.
fn index(i: i64) -> u32 {
    uint(i).unwrap_or(u32::MAX)
}

fn local_dir() -> PathBuf {
    profile::data_dir().join("local")
}
fn tokens_path() -> PathBuf {
    profile::data_dir().join("tokens.json")
}
fn read_tokens() -> BTreeMap<String, String> {
    std::fs::read(tokens_path()).ok().and_then(|b| serde_json::from_slice(&b).ok()).unwrap_or_default()
}
fn remember_token(key: &str, token: &str) {
    let mut t = read_tokens();
    if t.get(key).map(String::as_str) != Some(token) {
        t.insert(key.into(), token.into());
        let bytes = serde_json::to_vec(&t).unwrap_or_default();
        if let Err(e) = std::fs::create_dir_all(profile::data_dir()).and_then(|()| tt_server::write_atomic(&tokens_path(), &bytes)) {
            godot_warn!("could not save the session: {e}");
        }
    }
}

#[godot_api]
impl TtClient {
    // -------------------------------------------------------------- signals

    /// Signed in. `resumed`: back in the room from before; its lobby or game follows at once.
    #[signal]
    fn connected(player_id: i64, resumed: bool);
    /// The connection is over and will not be retried. Codes: unreachable, version_mismatch, replaced, kicked, bad_hello, internal.
    #[signal]
    fn disconnected(code: GString, reason: GString);
    /// The connection failed; trying again in `delay` seconds.
    #[signal]
    fn reconnecting(attempt: i64, delay: f64, reason: GString);
    /// `LobbyView`. Also arrives when the party returns to the lobby after a run.
    #[signal]
    fn lobby_updated(lobby: VarDictionary);
    /// `Array[GameEvent]` to animate, then the `GameView` that is true afterwards.
    #[signal]
    fn game_updated(events: VarArray, view: VarDictionary);
    #[signal]
    fn chat(player_id: i64, player_name: GString, text: GString);
    #[signal]
    fn emote(player_id: i64, emote: GString);
    /// A team-mate points at a unit or a map node; the other one is -1.
    #[signal]
    fn ping(player_id: i64, unit: i64, node: i64);
    /// `what`: joined, left, disconnected, reconnected. Not sent for yourself.
    #[signal]
    fn presence(player_id: i64, player_name: GString, what: GString);
    /// Answer to `list_rooms`: `Array[RoomInfo]`.
    #[signal]
    fn rooms(rooms: VarArray);
    /// You are no longer in a room. `reason`: "requested" (you left), "closed" (the server closed the room) or
    /// "seat_lost" (the connection came back, but the seat did not wait for it).
    #[signal]
    fn left(reason: GString);
    /// The server will act for `waiting_for` (player ids) in `seconds`. An empty list cancels the countdown.
    #[signal]
    fn turn_timer(waiting_for: VarArray, seconds: i64);
    /// A request was refused, or something else went wrong. The connection stays up. After a refused in-game
    /// command the server sends the current state again: `game_updated([], view)`.
    #[signal]
    fn error(code: GString, message: GString);
    /// `{id, name, description, ...}` as in `TtProfile.achievements()`.
    #[signal]
    fn achievement_unlocked(achievement: VarDictionary);
    /// Games open on the same network, after `start_lan_search()`: the whole list whenever it changes, joinable ones first.
    /// `{id, address, code, host, players, max_players, act, floor, extinction, started, daily, compatible}`.
    /// Join with `connect_to(game.address)` and `join_room(game.code, class)`.
    #[signal]
    fn lan_games(games: VarArray);
    /// Answer to `request_daily`: `{date, solo, party, mine}`.
    #[signal]
    fn daily_board(board: VarDictionary);
    /// A run has ended: `TtProfile.last_bond()`. Right after its `game_updated`.
    #[signal]
    fn bond_gained(gain: VarDictionary);

    // ----------------------------------------------------------- connection

    /// Join an online server: "play.example.com", "192.168.1.5", "ws://host:port", "wss://host".
    /// Replaces any current connection. False if the address makes no sense.
    ///
    /// A seat kept there is taken again, and its game shown at once. With `give_up_seat` it is given back
    /// instead: nothing of the old room is shown, `connected` says `resumed = false`, and `left("requested")`
    /// follows, also when there was no seat. Requests such as `join_room` may be made right away.
    #[func]
    fn connect_to(&mut self, url: GString, #[opt(default = "")] name: GString, #[opt(default = false)] give_up_seat: bool) -> bool {
        let Some(url) = normalise_url(&url.to_string()) else {
            self.fail("bad_address", "That address does not look right.");
            return false;
        };
        self.close();
        self.giving_up = give_up_seat;
        self.open(url.clone(), player_name(&name), url)
    }

    /// Start the server inside this game and connect to it. With `lan`, friends on the same network
    /// can join at `lan_address()`. A run saved earlier is resumed (`connected` with `resumed`).
    #[func]
    fn start_local(&mut self, #[opt(default = false)] lan: bool) -> bool {
        self.close();
        let dir = local_dir();
        // Runs in which only friends still have a seat cannot be continued from here.
        if let Some(token) = read_tokens().get(LOCAL)
            && let Err(e) = tt_server::delete_saved_rooms(&dir, |r| !r.seats_token(token))
        {
            godot_warn!("could not tidy up the local saves: {e}");
        }
        let result = if lan {
            let any = |port| SocketAddr::from((Ipv4Addr::UNSPECIFIED, port));
            // Another program on our port is a nuisance, not a reason to give up.
            Embedded::start(any(DEFAULT_PORT), &dir).or_else(|e| if e.kind() == std::io::ErrorKind::AddrInUse { Embedded::start(any(0), &dir) } else { Err(e) })
        } else {
            Embedded::start(SocketAddr::from((Ipv4Addr::LOCALHOST, 0)), &dir)
        };
        match result {
            Ok(s) => {
                let url = format!("ws://127.0.0.1:{}", s.port());
                self.embedded = Some(s);
                if lan {
                    // Friends can still type the address if this fails.
                    self.announcer = Announcer::start().inspect_err(|e| godot_warn!("cannot announce the game on the network: {e}")).ok();
                }
                self.open(url, player_name(&GString::new()), LOCAL.into())
            }
            Err(e) => {
                self.fail("local_server", &format!("Could not start a local game: {e}"));
                false
            }
        }
    }

    /// Solo in one call: local server, new room, start. Replaces a saved local run.
    #[func]
    fn play_solo(
        &mut self,
        class: GString,
        #[opt(default = 0)] extinction: i32,
        #[opt(default = "")] seed: GString,
        #[opt(default = false)] daily: bool,
    ) -> bool {
        if parse_class(&class.to_string()).is_none() {
            self.fail("bad_class", "Choose Dino, Seal, Hyrax or Ptero.");
            return false;
        }
        self.close();
        Self::forget_local_save();
        let ok = self.start_local(false);
        if ok {
            self.create_room(class, extinction, seed, false, daily);
            self.set_ready(true);
        }
        ok
    }

    /// The unfinished local run, for a "Continue" button: `{code, act, floor, extinction, daily, saved_at,
    /// seats: [{id, name, class}]}`, or `{}`. Resume it with `start_local()`. Only runs you have a seat in.
    #[func]
    fn local_save() -> VarDictionary {
        let tokens = read_tokens();
        let mine = |r: &tt_server::RoomHeader| tokens.get(LOCAL).is_some_and(|t| r.seats_token(t));
        let Some(mut run) = tt_server::saved_runs(&local_dir()).into_iter().find(mine) else { return VarDictionary::new() };
        run.seats.iter_mut().for_each(|s| (s.token_hash, s.connected) = (String::new(), false));
        dict_of(&run)
    }

    /// Delete everything saved by local games. Only while none is running (then it does nothing and returns
    /// false): call `disconnect_from_server()` first, or abandon the current run with `leave_room()`.
    #[func]
    fn forget_local_save() -> bool {
        tt_server::delete_saved_rooms(&local_dir(), |_| true).is_ok()
    }
    /// The old name of `forget_local_save()`.
    #[func]
    fn delete_local_save() {
        Self::forget_local_save();
    }

    /// Open a local game to the network, or close it again, without losing the run.
    /// The connection blinks: expect `connected(_, true)` followed by the current state.
    #[func]
    fn set_lan(&mut self, open: bool) -> bool {
        if self.embedded.is_none() {
            self.fail("not_local", "Only a local game can be opened to the network.");
            return false;
        }
        if self.is_lan() == open {
            return true;
        }
        let code = std::mem::take(&mut self.code);
        let ok = self.start_local(open);
        if ok {
            self.code = code; // the same room comes back in a moment
        }
        ok
    }

    /// Close the connection (and the local server). Your seat is kept: connect again to continue.
    #[func]
    fn disconnect_from_server(&mut self) {
        self.close();
    }

    /// "offline", "connecting", "online" or "reconnecting".
    #[func]
    fn state(&self) -> GString {
        GString::from(match self.state {
            State::Offline => "offline",
            State::Connecting => "connecting",
            State::Online => "online",
            State::Reconnecting => "reconnecting",
        })
    }
    #[func]
    fn is_online(&self) -> bool {
        self.state == State::Online
    }
    /// Playing on the server inside this game?
    #[func]
    fn is_local(&self) -> bool {
        self.embedded.is_some()
    }
    #[func]
    fn is_lan(&self) -> bool {
        self.embedded.as_ref().is_some_and(|e| e.addr().ip().is_unspecified())
    }
    /// What friends on the same network type to join, "192.168.1.5:7777"; "" when not open to LAN.
    #[func]
    fn lan_address(&self) -> GString {
        match &self.embedded {
            Some(e) if self.is_lan() => GString::from(format!("{}:{}", lan_ip(), e.port()).as_str()),
            _ => GString::new(),
        }
    }
    /// Everything a friend at home needs, at any time while open to LAN: `{addresses, port, code}`, else `{}`.
    /// `addresses` are ready to type, "192.168.1.5:7777", the likeliest first: a computer can be on several networks.
    #[func]
    fn lan_info(&self) -> VarDictionary {
        let Some(e) = self.embedded.as_ref().filter(|_| self.is_lan()) else { return VarDictionary::new() };
        let addresses: PackedStringArray = lan_ips().into_iter().map(|ip| GString::from(format!("{ip}:{}", e.port()).as_str())).collect();
        vdict! { "addresses" => &addresses, "port" => i64::from(e.port()), "code" => self.code.as_str() }
    }
    /// Listen for games on the same network; `lan_games` follows once there is one. Independent of any connection.
    /// False (and an `error` "lan_search") if the system does not allow it.
    #[func]
    fn start_lan_search(&mut self) -> bool {
        self.listener = None;
        match Listener::start() {
            Ok(l) => self.listener = Some(l),
            Err(e) => self.fail("lan_search", &format!("Cannot look for games on this network: {e}")),
        }
        self.listener.is_some()
    }
    #[func]
    fn stop_lan_search(&mut self) {
        self.listener = None;
    }
    #[func]
    fn is_lan_searching(&self) -> bool {
        self.listener.is_some()
    }
    /// Round trip in milliseconds.
    #[func]
    fn latency_ms(&self) -> i64 {
        self.latency
    }
    /// Your id on this server, 0 when offline.
    #[func]
    fn player_id(&self) -> i64 {
        self.player
    }
    /// The latest `GameView`, `{}` when not in a run.
    #[func]
    fn view(&self) -> VarDictionary {
        self.view.clone()
    }
    /// The latest `LobbyView`, `{}` when not in a lobby.
    #[func]
    fn lobby(&self) -> VarDictionary {
        self.lobby.clone()
    }
    /// Code of the current room, "" when not in one.
    #[func]
    fn room_code(&self) -> GString {
        GString::from(self.code.as_str())
    }

    /// Address of the online server in use, "" when offline or playing locally. Good for `connect_to`.
    #[func]
    fn server_url(&self) -> GString {
        GString::from(if self.link.is_none() || self.embedded.is_some() { "" } else { self.token_key.as_str() })
    }

    // ---------------------------------------------------------------- rooms

    /// Classes are "Dino", "Seal", "Hyrax" and "Ptero" (any case). An empty seed means random.
    #[func]
    fn create_room(
        &mut self,
        class: GString,
        #[opt(default = 0)] extinction: i32,
        #[opt(default = "")] seed: GString,
        #[opt(default = false)] public: bool,
        #[opt(default = false)] daily: bool,
    ) {
        let seed = Some(seed.to_string()).filter(|s| !s.trim().is_empty());
        self.with_class(&class, |class, bond| ClientMsg::CreateRoom { class, extinction, seed, public, daily, bond });
    }
    /// Works at any time, including in the middle of a run.
    #[func]
    fn join_room(&mut self, code: GString, class: GString) {
        self.with_class(&class, |class, bond| ClientMsg::JoinRoom { code: code.to_string(), class, bond });
    }
    #[func]
    fn quick_play(&mut self, class: GString) {
        self.with_class(&class, |class, bond| ClientMsg::QuickPlay { class, bond });
    }
    #[func]
    fn list_rooms(&mut self) {
        self.send(ClientMsg::ListRooms);
    }
    /// Ask an online server for the leaderboard of a UTC day, "2026-12-31"; "" = today. Answer: `daily_board`.
    #[func]
    fn request_daily(&mut self, #[opt(default = "")] date: GString) {
        self.send(ClientMsg::GetDaily { date: date.to_string() });
    }
    /// Give up your seat for good.
    #[func]
    fn leave_room(&mut self) {
        self.leaving = self.state == State::Online;
        self.send(ClientMsg::LeaveRoom);
    }
    /// After a run is over: everyone back to the lobby.
    #[func]
    fn return_to_lobby(&mut self) {
        self.send(ClientMsg::ReturnToLobby);
    }
    #[func]
    fn set_class(&mut self, class: GString) {
        self.with_class(&class, |class, bond| ClientMsg::SetClass { class, bond });
    }
    /// The run starts when every connected player is ready.
    #[func]
    fn set_ready(&mut self, ready: bool) {
        self.send(ClientMsg::SetReady { ready });
    }
    /// Host only.
    #[func]
    fn set_extinction(&mut self, level: i32) {
        self.send(ClientMsg::SetExtinction { level });
    }
    /// Host only; also during a run.
    #[func]
    fn set_public(&mut self, public: bool) {
        self.send(ClientMsg::SetPublic { public });
    }

    // --------------------------------------------------------------- social

    #[func]
    fn send_chat(&mut self, text: GString) {
        self.send(ClientMsg::Chat { text: text.to_string() });
    }
    /// wave, thanks, help, wow, sad, laugh, attack, defend.
    #[func]
    fn send_emote(&mut self, emote: GString) {
        self.send(ClientMsg::Emote { emote: emote.to_string() });
    }
    #[func]
    fn ping_unit(&mut self, unit: i64) {
        self.send(ClientMsg::Ping { unit: uint(unit), node: None });
    }
    #[func]
    fn ping_node(&mut self, node: i64) {
        self.send(ClientMsg::Ping { unit: None, node: uint(node) });
    }
    /// Make chat text safe to put in a RichTextLabel with BBCode.
    #[func]
    fn escape_bbcode(text: GString) -> GString {
        GString::from(text.to_string().replace('[', "[lb]").as_str())
    }

    // ------------------------------------------------------------- commands

    /// `target`: a unit id, or -1.
    #[func]
    fn play_card(&mut self, uid: i64, #[opt(default = -1)] target: i64) {
        self.cmd(Command::PlayCard { card: index(uid), target: uint(target) });
    }
    #[func]
    fn use_potion(&mut self, slot: i64, #[opt(default = -1)] target: i64) {
        self.cmd(Command::UsePotion { slot: index(slot), target: uint(target) });
    }
    #[func]
    fn discard_potion(&mut self, slot: i64) {
        self.cmd(Command::DiscardPotion { slot: index(slot) });
    }
    #[func]
    fn give_potion(&mut self, slot: i64, to_player: i64) {
        self.cmd(Command::GivePotion { slot: index(slot), to: index(to_player) });
    }
    /// Enemies act once everyone is ready; `end_turn(false)` takes it back until then.
    #[func]
    fn end_turn(&mut self, #[opt(default = true)] ready: bool) {
        self.cmd(Command::EndTurn { ready });
    }
    /// Answer `view.me.choice` with indices into its options. Any kind of int array will do; empty = skip, when allowed.
    #[func]
    fn choose(&mut self, picks: Variant) {
        let picks = from_variant(&picks).as_array().into_iter().flatten().map(|v| index(v.as_f64().map_or(-1, |f| f as i64))).collect();
        self.cmd(Command::Choose { picks });
    }
    #[func]
    fn vote_node(&mut self, node: i64) {
        self.cmd(Command::VoteNode { node: index(node) });
    }
    #[func]
    fn take_reward(&mut self, reward: i64) {
        self.cmd(Command::TakeReward { index: index(reward) });
    }
    #[func]
    fn buy_item(&mut self, item: i64) {
        self.cmd(Command::BuyItem { index: index(item) });
    }
    #[func]
    fn buy_removal(&mut self) {
        self.cmd(Command::BuyRemoval);
    }
    /// `action` exactly as given in the view's rest options: "rest", "smith", "dig", "lift" or `{"mend": {"to": id}}`.
    #[func]
    fn rest(&mut self, action: Variant) {
        match serde_json::from_value(from_variant(&action)) {
            Ok(action) => self.cmd(Command::Rest { action }),
            Err(_) => self.fail("bad_action", "There is no such thing to do here."),
        }
    }
    #[func]
    fn pick_event_option(&mut self, option: i64) {
        self.cmd(Command::PickEventOption { index: index(option) });
    }
    #[func]
    fn open_chest(&mut self) {
        self.cmd(Command::OpenChest);
    }
    /// Done here. The party moves on when everyone is.
    #[func]
    fn proceed(&mut self) {
        self.cmd(Command::Proceed);
    }
}

fn player_name(given: &GString) -> String {
    let given = given.to_string();
    if given.trim().is_empty() { profile::with(|p| p.name.clone()) } else { given }
}

/// The address of the interface that leads out. Connecting a UDP socket sends nothing.
fn lan_ip() -> IpAddr {
    let find = || {
        let s = UdpSocket::bind((Ipv4Addr::UNSPECIFIED, 0)).ok()?;
        s.connect((Ipv4Addr::new(192, 0, 2, 1), 9)).ok()?;
        Some(s.local_addr().ok()?.ip())
    };
    find().unwrap_or(Ipv4Addr::LOCALHOST.into())
}

/// `lan_ip()` first, then the other addresses of this computer that somebody could reach.
fn lan_ips() -> Vec<IpAddr> {
    let mut v = vec![lan_ip()];
    for i in if_addrs::get_if_addrs().unwrap_or_default() {
        if let IpAddr::V4(ip) = i.ip()
            && !ip.is_loopback()
            && !ip.is_link_local()
            && !v.contains(&ip.into())
        {
            v.push(ip.into());
        }
    }
    v
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_grown_bond_is_told_once() {
        use Class::{Dino, Seal};
        let mut told = class_and_bond(&ClientMsg::CreateRoom { class: Dino, extinction: 0, seed: None, public: false, daily: false, bond: 0 });
        assert_eq!(told, Some((Dino, 0)));
        assert!(!must_tell_bond(told, Dino, 0));
        // Back in the lobby after a good run.
        assert!(must_tell_bond(told, Dino, 1));
        told = class_and_bond(&ClientMsg::SetClass { class: Dino, bond: 1 });
        assert!(!must_tell_bond(told, Dino, 1), "the lobby that answers it asks for nothing more");
        // The player has just picked another class; a lobby from before that must not undo it.
        told = class_and_bond(&ClientMsg::SetClass { class: Seal, bond: 3 });
        assert!(!must_tell_bond(told, Dino, 1));
        // After a restart of the game nothing is known to have been said.
        assert!(must_tell_bond(None, Dino, 0));
    }
}
