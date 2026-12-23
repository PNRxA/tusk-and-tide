//! Wire protocol (JSON text frames) and the per-player `GameView` the client renders.
//! The server is authoritative; clients send commands and receive `Update { events, view }`.
//! Enums are externally tagged unless `#[serde(tag = "t")]`, which GDScript reads as `d.t`.
use crate::{bond::everything, schema::*};
use serde::{Deserialize, Serialize};

pub const PROTOCOL_VERSION: u32 = 3;
pub const MAX_PLAYERS: usize = 4;
pub type PlayerId = u32;
/// Combatants: players and enemies share one id space inside a combat.
pub type UnitId = u32;
/// A unique card instance.
pub type CardUid = u32;

macro_rules! wire { ($($i:item)*) => { $(#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)] $i)* } }

wire! {
    #[serde(tag = "t", rename_all = "snake_case")]
    pub enum ClientMsg {
        /// First frame. `token` resumes an earlier identity (and its seat in a room).
        Hello { version: u32, name: String, #[serde(default)] token: Option<String> },
        /// Before that, for a game joined with an online code: which party is it? Answered with `Door`. `nonce`: 32 hex digits.
        /// `party`: the one we have been in on this connection.
        Knock { nonce: String, #[serde(default)] party: Option<String> },
        /// After `Door`, in place of `Hello`: take back the seat in that party which opens to `key`, our public one, that `proof` was
        /// signed with; see `claim` in the server. If there is no such seat this is a `Hello`; if the proof is wrong, the end.
        Claim { version: u32, name: String, key: String, proof: String, #[serde(default)] token: Option<String> },
        /// The answer to `Party`: our public key for it, 64 hex digits. From now on only that opens our seat for guests with an online code.
        SeatKey { key: String },
        /// Every message with a `class` also says what this player brings: Bond with it (see `bond`), the loadout id
        /// (empty, unknown or locked = the classic) and how far that hero's story has come.
        /// `extinction`, `seed`, `modifiers` and `endless` only matter for modes that let the host choose them, see `Mode`.
        CreateRoom {
            class: Class, #[serde(default)] extinction: i32, #[serde(default)] seed: Option<String>, public: bool, #[serde(default)] mode: Mode, #[serde(default)] modifiers: Vec<Id>, #[serde(default)] endless: bool,
            #[serde(default = "everything")] bond: i32, #[serde(default)] loadout: Id, #[serde(default)] story: StoryProgress,
        },
        /// Works at any time, including mid-run (drop-in).
        JoinRoom { code: String, class: Class, #[serde(default = "everything")] bond: i32, #[serde(default)] loadout: Id, #[serde(default)] story: StoryProgress },
        /// Join any open public room or create one.
        QuickPlay { class: Class, #[serde(default = "everything")] bond: i32, #[serde(default)] loadout: Id, #[serde(default)] story: StoryProgress },
        ListRooms,
        LeaveRoom,
        /// Free the seat of a player who will not come back, or should not. Only for the player whose computer the game runs on.
        RemovePlayer { player: PlayerId },
        // lobby
        SetClass { class: Class, #[serde(default = "everything")] bond: i32, #[serde(default)] loadout: Id, #[serde(default)] story: StoryProgress },
        SetReady { ready: bool },
        SetExtinction { level: i32 },
        SetPublic { public: bool },
        /// Host, `Custom` only: the whole choice at once. The seed is empty for a random one. Everybody has to ready up again.
        SetRules { modifiers: Vec<Id>, endless: bool, #[serde(default)] seed: Option<String> },
        // social
        Chat { text: String },
        /// Emote id shown over the sender: wave, thanks, help, wow, sad, laugh, attack, defend.
        Emote { emote: String },
        /// Point at a unit or map node for team-mates.
        Ping { #[serde(default)] unit: Option<UnitId>, #[serde(default)] node: Option<u32> },
        Heartbeat,
        Cmd { cmd: Command },
        /// After a run is over: take the whole party back to the lobby to go again.
        ReturnToLobby,
        /// The best Daily Climbs of a UTC day, "2026-12-31". Works in or out of a room.
        GetDaily { date: String },
        /// The best Weekly Climbs of an ISO week, "2026-W52".
        GetWeekly { week: String },
    }

    /// In-run commands, applied by `Run::apply`.
    #[serde(tag = "c", rename_all = "snake_case")]
    pub enum Command {
        PlayCard { card: CardUid, #[serde(default)] target: Option<UnitId> },
        UsePotion { slot: u32, #[serde(default)] target: Option<UnitId> },
        DiscardPotion { slot: u32 },
        /// Give a potion to a team-mate, any time.
        GivePotion { slot: u32, to: PlayerId },
        /// Toggle: ready to end the turn. The enemy turn starts once every living connected player is ready.
        EndTurn { ready: bool },
        /// Answer `PlayerView.choice`. Indices into its options.
        Choose { picks: Vec<u32> },
        VoteNode { node: u32 },
        /// Between loops: go on, with this toll of `RoomView::Toll`.
        VoteToll { index: u32 },
        /// Between loops: stay here and win. Happens only when everybody present wants it.
        VoteRest,
        /// Take a non-card reward by index, or open a card reward (which sets `choice`).
        TakeReward { index: u32 },
        BuyItem { index: u32 },
        /// Shop card removal service.
        BuyRemoval,
        Rest { action: RestAction },
        /// In a council this is the vote. It can be changed until the last player has voted.
        PickEventOption { index: u32 },
        OpenChest,
        /// Done in this room (rewards, shop, rest, event, chest). Party moves on when all are done.
        Proceed,
    }

    #[serde(rename_all = "snake_case")]
    pub enum RestAction {
        /// Heal 30% max HP.
        Rest,
        /// Upgrade a card.
        Smith,
        /// Heal another player 30% of their max HP.
        Mend { to: PlayerId },
        /// Relic-granted or class-specific: +1 permanent random buff card etc.
        Dig,
        Lift,
    }

    #[serde(tag = "t", rename_all = "snake_case")]
    pub enum ServerMsg {
        /// `token` is empty after a `Claim` that was accepted.
        Welcome { player: PlayerId, token: String, version: u32, resumed: bool },
        /// The answer to `Knock`. `party`: the lasting name of the host's party, which is its public key, if there is one.
        /// `proof`: that it is this party, and at this host's.
        Door { #[serde(default)] party: Option<String>, nonce: String, #[serde(default)] proof: String },
        /// We have a seat in the party with this lasting name. Sent by games at home, which have another address every time.
        /// `code`: the online code that leads here now, "" if there is none. Sent again when it changes. Only good for joining anew.
        Party { party: String, #[serde(default, skip_serializing_if = "String::is_empty")] code: String },
        /// `here`: the room of the host, for guests who came to a friend's game with an online code. It need not be public. "" = none yet.
        Rooms { rooms: Vec<RoomInfo>, #[serde(default, skip_serializing_if = "Option::is_none")] here: Option<String> },
        /// Lobby state, sent on join and every change; `started` rooms get `Update`s instead.
        Lobby { lobby: LobbyView },
        /// `events` describe what just happened, in order, for animation; `view` is the state after them.
        Update { seq: u64, events: Vec<GameEvent>, view: Box<GameView> },
        Chat { from: PlayerId, name: String, text: String },
        Emote { from: PlayerId, emote: String },
        Ping { from: PlayerId, unit: Option<UnitId>, node: Option<u32> },
        /// Presence changes: joined, left, disconnected, reconnected.
        Presence { player: PlayerId, name: String, what: String },
        Left,
        /// The party is waiting for these players; the server acts for them when `seconds` runs out.
        /// Empty `waiting_for` = timer cancelled.
        TurnTimer { waiting_for: Vec<PlayerId>, seconds: u32 },
        /// Best first, at most 100 each. `mine_solo` and `mine_party` are the asker's own entries, ranked even when they
        /// are not in the list; `mine` is the better of the two. Servers from before the two only send `mine`.
        Daily { date: String, solo: Vec<DailyEntry>, party: Vec<DailyEntry>, mine: Option<DailyEntry>, #[serde(default)] mine_solo: Option<DailyEntry>, #[serde(default)] mine_party: Option<DailyEntry> },
        /// Like `Daily`. Unlimited attempts, the best one counts.
        Weekly { week: String, solo: Vec<DailyEntry>, party: Vec<DailyEntry>, mine: Option<DailyEntry>, #[serde(default)] mine_solo: Option<DailyEntry>, #[serde(default)] mine_party: Option<DailyEntry> },
        Error { code: String, message: String },
    }

    /// One finished Daily Climb. `mine.players.len() > 1` tells the party board from the solo one.
    pub struct DailyEntry { /** from 1 */ pub rank: u32, pub score: i32, pub floors: i32, pub victory: bool, pub players: Vec<DailyPlayer> }
    pub struct DailyPlayer { pub name: String, pub class: Class }
    pub struct RoomInfo { pub code: String, pub host: String, pub players: u32, pub max_players: u32, pub act: i32, pub floor: i32, pub extinction: i32, pub started: bool, #[serde(default)] pub mode: Mode }
    pub struct LobbyView { pub code: String, pub host: PlayerId, pub players: Vec<LobbyPlayer>, pub extinction: i32, pub public: bool, /** `mode` is Daily */ pub daily: bool, pub seed: Option<String>,
        #[serde(default)] pub mode: Mode, /** all rules of the run to come, in every mode that has them */ #[serde(default)] pub modifiers: Vec<TwistView>, #[serde(default)] pub endless: bool, /** what the score is multiplied by */ #[serde(default)] pub score_pct: i32 }
    pub struct LobbyPlayer { pub id: PlayerId, pub name: String, pub class: Class, pub ready: bool, pub connected: bool, /** loadout id */ #[serde(default)] pub loadout: Id, #[serde(default)] pub title: Option<String>, /** wears the other colours: sprite `{id}_alt` */ #[serde(default)] pub alt: bool }

    // ---------------------------------------------------------------- views

    pub struct GameView {
        pub code: String,
        pub seed: String,
        pub act: i32,
        pub act_name: String,
        /// Region id: fernwild, saltmarsh, frostbite, trench, emberpeak, boneyard, long_night, hollow_star.
        #[serde(default)] pub region: String,
        /// Total floors climbed in the run.
        pub floor: i32,
        pub extinction: i32,
        pub boss: String,
        /// This client's full private state.
        pub me: PlayerView,
        /// Everyone in seat order, including me.
        pub players: Vec<PlayerSummary>,
        pub map: MapView,
        pub room: RoomView,
        /// Active modifiers and tolls, in the order they came.
        #[serde(default)] pub twists: Vec<TwistView>,
        #[serde(default)] pub mode: Mode,
        /// Endless, by mode or by the switch in Custom.
        #[serde(default)] pub endless: bool,
        /// Times the whole mountain has been climbed: 0 at first.
        #[serde(default, rename = "loop")] pub loop_: i32,
        /// What the score is multiplied by.
        #[serde(default)] pub score_pct: i32,
    }
    pub struct TwistView {
        #[serde(default)] pub id: Id, pub name: String, pub text: String, #[serde(default)] pub score_pct: i32, #[serde(default)] pub toll: bool,
        /** times taken */ #[serde(default)] pub count: i32,
    }

    pub struct PlayerSummary {
        pub id: PlayerId, pub name: String, pub class: Class,
        pub hp: i32, pub max_hp: i32, pub gold: i32,
        /// Loadout id.
        #[serde(default)] pub loadout: Id,
        /// Earned at the end of the hero's story.
        #[serde(default)] pub title: Option<String>,
        /// Wears the other colours: sprite `{id}_alt`.
        #[serde(default)] pub alt: bool,
        pub connected: bool,
        /// Finished with the current room / ready to end turn / voted.
        pub ready: bool,
        pub relics: Vec<RelicView>,
        pub potions: Vec<Option<Id>>,
        pub deck_size: i32,
        /// Deck contents for the "inspect ally" screen.
        pub deck: Vec<CardView>,
    }

    pub struct PlayerView {
        pub id: PlayerId,
        pub deck: Vec<CardView>,
        /// Fixed length = potion slots.
        pub potions: Vec<Option<PotionView>>,
        /// A pending decision that must be answered with `Command::Choose` before anything else.
        pub choice: Option<ChoiceView>,
        /// Cards the player may reach by shops' removal etc.
        pub removal_cost: i32,
        /// How far this player's story has come, chapters finished in this run included.
        #[serde(default)] pub story: StoryProgress,
    }

    /// Everything needed to draw a card; numbers already include current modifiers.
    pub struct CardView {
        pub uid: CardUid, pub id: Id, pub name: String,
        pub pool: Pool, pub kind: CardKind, pub rarity: Rarity,
        pub upgrades: i32,
        /// -1 = X, -2 = no cost shown.
        pub cost: i32, pub base_cost: i32,
        /// BBCode: numbers wrapped [b]..[/b], raised numbers [up]..[/up], lowered [down]..[/down],
        /// keywords/statuses [kw=id]Name[/kw] (id is a status id or keyword).
        pub text: String,
        pub keywords: Vec<Keyword>,
        pub targeting: Targeting,
        pub playable: bool,
        /// Why not, when unplayable ("Not enough energy").
        pub why: Option<String>,
        pub flavor: Option<String>,
        /// Hint: condition bonus currently active -> gold glow.
        pub glow: bool,
        /// Card families shown on the type line: "bite", "egg", "fish"...
        #[serde(default)] pub tags: Vec<String>,
        /// The hero a duo card goes with.
        #[serde(default)] pub duo: Option<Class>,
        /// Cards in my hand that are aimed at an enemy: what they would do to each one, as things stand. Enemies without an entry
        /// make no difference to the card. Older hosts do not send it.
        #[serde(default, skip_serializing_if = "Vec::is_empty")] pub aimed: Vec<AimedView>,
    }
    pub struct AimedView {
        pub unit: UnitId,
        /// The card's text against this enemy; left out when it is the same as `CardView::text`.
        #[serde(default, skip_serializing_if = "Option::is_none")] pub text: Option<String>,
        /// Damage dealt to this enemy, in order; hits of one size after another are one entry.
        #[serde(default, skip_serializing_if = "Vec::is_empty")] pub hits: Vec<HitView>,
    }
    pub struct HitView { /** per hit after everyone's modifiers, before Block */ pub damage: i32, /** the same before modifiers, to colour it by */ pub base: i32, pub times: i32 }

    pub struct RelicView { pub id: Id, pub name: String, pub text: String, pub flavor: String, pub rarity: Rarity, pub counter: Option<i32>, pub used_up: bool }
    pub struct PotionView { pub id: Id, pub name: String, pub text: String, pub targeting: Targeting, pub rarity: Rarity, /** false when only usable in combat and not in one */ pub usable: bool }

    pub struct ChoiceView {
        /// Changes only when the question does: while it stays, picks made so far still mean the same.
        #[serde(default)] pub id: u32,
        pub prompt: String,
        pub options: Vec<ChoiceOption>,
        pub min: i32, pub max: i32,
    }
    #[serde(tag = "t", rename_all = "snake_case")]
    pub enum ChoiceOption { Card { card: CardView }, Relic { relic: RelicView }, Potion { potion: PotionView }, Text { label: String } }

    pub struct MapView {
        pub nodes: Vec<MapNode>,
        /// Node the party is on; None before the first pick.
        pub at: Option<u32>,
        pub visited: Vec<u32>,
        /// Nodes that may be voted for now.
        pub options: Vec<u32>,
        pub votes: Vec<(PlayerId, u32)>,
    }
    pub struct MapNode { pub id: u32, pub row: i32, pub col: i32, pub kind: NodeKind, pub next: Vec<u32> }

    #[serde(tag = "t", rename_all = "snake_case")]
    pub enum RoomView {
        /// Between rooms: vote on the map.
        Map,
        Combat { combat: Box<CombatView> },
        Rewards { rewards: Vec<RewardView>, /** after boss: moving to next act */ boss: bool },
        Shop { items: Vec<ShopItem>, removal_cost: i32, removal_available: bool },
        Rest { actions: Vec<RestOption>, taken: bool },
        /// `id` is this player's own event: a story chapter can differ from what team-mates see.
        Event {
            id: Id, name: String, art: String, text: String, options: Vec<EventOptionView>, /** options empty + done => show Proceed */ done: bool,
            /** chapter of the player's story, 1..=4 */ #[serde(default)] chapter: Option<i32>, #[serde(default)] council: Option<CouncilView>,
        },
        Treasure { opened: bool, relic: Option<RelicView>, gold: i32 },
        /// Endless, after the last boss: pick a toll and climb again as loop `next`, or rest here. Votes are open and can be changed.
        Toll { next: i32, options: Vec<TwistView>, votes: Vec<(PlayerId, u32)>, /** who wants to stay */ rest: Vec<PlayerId> },
        /// `ending`: chapter 5 of this player's story.
        Over { victory: bool, summary: RunSummary, #[serde(default)] ending: Option<EndingView> },
    }

    pub struct CouncilView {
        /// "vote" or "secret".
        pub kind: String,
        /// Who has made up their mind.
        pub voted: Vec<PlayerId>,
        /// This player's choice so far.
        pub mine: Option<u32>,
        /// Everybody's choice, once it is decided.
        pub reveal: Vec<(PlayerId, u32)>,
        /// Vote: the option that won.
        pub winner: Option<u32>,
    }
    /// The epilogue of a story; the picture is `ending_{id}.png`.
    pub struct EndingView { /** story id: dino, seal... */ pub id: Id, pub name: String, pub title: String, pub pages: Vec<String> }

    pub struct RestOption { pub action: RestAction, pub name: String, pub text: String, pub enabled: bool }
    pub struct EventOptionView { pub label: String, pub hint: String, pub enabled: bool }
    #[serde(tag = "t", rename_all = "snake_case")]
    pub enum RewardView {
        Gold { amount: i32 }, Card, Relic { relic: RelicView }, Potion { potion: PotionView },
    }
    pub struct ShopItem { pub price: i32, pub sale: bool, pub sold: bool, pub item: ChoiceOption }

    pub struct CombatView {
        pub turn: i32,
        /// "players" or "enemies".
        pub side: String,
        pub tier: Tier,
        pub encounter: String,
        /// My unit id.
        pub me: UnitId,
        pub energy: i32, pub max_energy: i32,
        pub hand: Vec<CardView>,
        /// Draw pile is sorted, never in true order.
        pub draw: Vec<CardView>, pub discard: Vec<CardView>, pub exhaust: Vec<CardView>,
        pub allies: Vec<UnitView>,
        pub enemies: Vec<UnitView>,
    }

    pub struct UnitView {
        pub id: UnitId,
        pub name: String,
        /// Enemy def id (or its current phase's sprite), or "dino" / "seal" / "hyrax" / "ptero" / "mammoth", with `_alt` in the other colours.
        pub sprite: String,
        pub player: Option<PlayerId>,
        pub hp: i32, pub max_hp: i32, pub block: i32,
        pub alive: bool,
        pub statuses: Vec<StatusView>,
        pub intent: Option<IntentView>,
        /// Players only.
        pub ready: bool, pub energy: i32, pub hand_size: i32,
    }
    pub struct StatusView { pub id: Id, pub name: String, pub kind: StatusKind, pub amount: i32, pub text: String, pub show_amount: bool }
    pub struct IntentView { pub kind: Intent, pub name: String, /** per-hit damage against ME after modifiers */ pub damage: Option<i32>, pub times: i32, pub text: String }

    pub struct RunSummary {
        pub score: i32, pub floors: i32, pub act: i32, pub enemies_slain: i32, pub elites_slain: i32, pub bosses_slain: i32,
        pub extinction: i32, pub killed_by: Option<String>, pub daily: bool, pub seed: String,
        #[serde(default)] pub mode: Mode, #[serde(default)] pub endless: bool, #[serde(default, rename = "loop")] pub loop_: i32, #[serde(default)] pub region: String,
        /// `score` includes it. `bond_score` is what counts for Bond: the same with at most 100%.
        #[serde(default)] pub score_pct: i32, #[serde(default)] pub bond_score: i32, #[serde(default)] pub modifiers: Vec<TwistView>,
        pub players: Vec<PlayerStats>,
    }
    pub struct PlayerStats { pub id: PlayerId, pub name: String, pub class: Class, pub damage_dealt: i32, pub damage_taken: i32, pub block_gained: i32, pub cards_played: i32, pub healing: i32, pub deck: Vec<CardView>, pub relics: Vec<RelicView> }

    /// Animation script. Unknown events must be ignored by the client.
    #[serde(tag = "e", rename_all = "snake_case")]
    pub enum GameEvent {
        RoomEntered { kind: NodeKind },
        ActStarted { act: i32, name: String },
        /// The mountain begins again.
        LoopStarted { #[serde(rename = "loop")] loop_: i32 },
        /// A toll was taken.
        TollTaken { id: Id, name: String },
        /// The council has decided: play the reveal.
        CouncilDecided { winner: Option<u32> },
        /// This player finished a chapter: keep `chapter` and `flags` in the profile, whatever becomes of the run.
        StoryAdvanced { player: PlayerId, class: Class, chapter: i32, flags: Vec<Id> },
        CombatStarted { encounter: String, tier: Tier },
        TurnStarted { side: String, turn: i32 },
        CardPlayed { player: PlayerId, unit: UnitId, card: Box<CardView>, target: Option<UnitId> },
        CardsDrawn { player: PlayerId, cards: Vec<CardUid> },
        CardMoved { player: PlayerId, card: CardUid, id: Id, to: Pile },
        CardAdded { player: PlayerId, id: Id, pile: Pile },
        CardTransformed { player: PlayerId, card: CardUid, into: Id },
        Shuffled { player: PlayerId },
        /// A boss enters its next phase; comes right before the `EnemyMove` of the transition, whose name it carries.
        PhaseChanged { unit: UnitId, sprite: String, name: String },
        EnemyMove { unit: UnitId, name: String, intent: Intent },
        Damage { from: Option<UnitId>, to: UnitId, amount: i32, blocked: i32, attack: bool },
        BlockGained { unit: UnitId, amount: i32 },
        BlockBroken { unit: UnitId },
        Healed { unit: UnitId, amount: i32 },
        StatusChanged { unit: UnitId, status: Id, delta: i32, now: i32 },
        /// "Blocked debuff", "Stunned", "Dodged".
        Popup { unit: UnitId, text: String },
        Died { unit: UnitId },
        Summoned { unit: UnitId, id: Id },
        Fled { unit: UnitId },
        PotionUsed { player: PlayerId, id: Id, target: Option<UnitId> },
        RelicTriggered { player: PlayerId, id: Id },
        RelicGained { player: PlayerId, id: Id },
        PotionGained { player: PlayerId, id: Id },
        /// Left behind: no free slot, or not allowed to carry potions.
        PotionLost { player: PlayerId, id: Id },
        GoldChanged { player: PlayerId, delta: i32 },
        DeckAdded { player: PlayerId, id: Id },
        DeckRemoved { player: PlayerId, id: Id },
        DeckUpgraded { player: PlayerId, id: Id },
        HpChanged { player: PlayerId, delta: i32 },
        PlayerJoined { player: PlayerId, name: String, class: Class },
        PlayerDowned { player: PlayerId },
        PlayerRevived { player: PlayerId },
        CombatWon,
        RunOver { victory: bool },
    }
}

/// `Standard`: seed and Extinction. `Daily` and `Weekly`: everything given by the date, everybody unlocked, classic loadouts,
/// no stories. `Custom`: modifiers, Extinction, seed, and Endless as a switch. `Endless`: like Standard, over and over.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub enum Mode { #[default] Standard, Daily, Weekly, Custom, Endless }
impl Mode {
    /// Same rules for everybody: no Bond, no loadouts, no stories.
    pub fn shared(self) -> bool { matches!(self, Mode::Daily | Mode::Weekly) }
}

/// How far a player's story with one hero has come. The client keeps it, the server trusts it like Bond.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct StoryProgress {
    /// Chapters finished, 0..=5.
    pub chapter: i32,
    pub flags: Vec<Id>,
    /// Carry the keepsake of chapter 4 from the start.
    pub keepsake: bool,
    /// Wear the other colours. Only after chapter 5.
    pub alt: bool,
}
impl Default for StoryProgress { fn default() -> Self { StoryProgress { chapter: 0, flags: vec![], keepsake: true, alt: false } } }

/// Who takes a seat, and what they bring along.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Climber { pub class: Class, #[serde(default = "everything")] pub bond: i32, #[serde(default)] pub loadout: Id, #[serde(default)] pub story: StoryProgress }
impl Climber {
    /// Everything unlocked, the classic loadout, no story yet.
    pub fn new(class: Class) -> Climber { Climber { class, bond: everything(), loadout: Id::new(), story: StoryProgress::default() } }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum NodeKind { Combat, Elite, Boss, Rest, Shop, Event, Treasure }
