//! Content schema: every card, status, relic, potion, enemy, encounter and event is DATA in
//! `content/**.ron`, expressed in this vocabulary. Rules text is generated from it, so text can
//! never disagree with behaviour. RON `implicit_some` is enabled.
use serde::{Deserialize, Serialize};

pub type Id = String;

macro_rules! data { ($($i:item)*) => { $(#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)] $i)* } }
macro_rules! tag { ($($i:item)*) => { $(#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord, Serialize, Deserialize)] $i)* } }

tag! {
    pub enum Class { Dino, Seal, Hyrax, Ptero }
    /// Which pool a card/relic/potion is drawn from.
    pub enum Pool { Dino, Seal, Hyrax, Neutral, Status, Curse, Ptero }
    pub enum CardKind { Attack, Skill, Power, Status, Curse }
    pub enum Rarity { Starter, Common, Uncommon, Rare, Boss, Shop, Event, Special }
    pub enum Keyword { Exhaust, Ethereal, Innate, Retain, Unplayable }
    pub enum Pile { Hand, Draw, Discard, Exhaust }
    pub enum Cost { E(i32), X, None }
    /// What the player must pick when playing a card or using a potion.
    /// `Ally` = another living player, `Player` = any living player including self.
    pub enum Targeting { None, Enemy, Ally, Player }
    pub enum StatusKind { Buff, Debuff }
    pub enum Decay {
        /// Never changes by itself.
        None,
        /// Lose 1 stack at the end of the owner's turn.
        TurnEnd,
        /// Lose 1 stack at the start of the owner's turn.
        TurnStart,
        /// Removed entirely at the end of the owner's turn.
        ClearTurnEnd,
        /// Removed entirely at the start of the owner's turn.
        ClearTurnStart,
    }
    pub enum Tier { Easy, Normal, Elite, Boss, Event }
    pub enum Intent { Attack, AttackBuff, AttackDebuff, AttackDefend, Defend, DefendBuff, Buff, Debuff, Summon, Sleep, Unknown }
}

data! {
    /// Selects combatants, relative to the acting unit ("me"). For an enemy, "foes" are players.
    pub enum Who {
        Me,
        /// The unit picked when the card/potion was played. For enemy moves: every living player
        /// (enemy attacks hit the whole party) unless the effect says otherwise.
        Target,
        /// In a hook: the other unit involved (attacker for Attacked, victim for DamageDealt...).
        Source,
        AllFoes, RandomFoe, LowestHpFoe, HighestHpFoe,
        /// Including me.
        AllAllies,
        OtherAllies, RandomAlly, LowestHpAlly,
    }

    /// An integer computed when the effect resolves.
    pub enum Amount {
        N(i32),
        /// Energy spent on an X-cost card.
        X,
        /// Stacks of the status that owns this hook (1 for relics/cards).
        Stacks,
        /// In a hook: the triggering number (damage dealt, block gained, stacks applied...).
        Trigger,
        StatusOf(Who, Id),
        BlockOf(Who),
        HpLostOf(Who),
        /// Number of living units selected.
        CountOf(Who),
        CardsInPile(Pile),
        /// Cards in a pile matching a filter.
        CardsMatching(Pile, CardFilter),
        CardsPlayedThisTurn,
        AttacksPlayedThisTurn,
        SkillsPlayedThisTurn,
        /// Cards drawn this turn on top of the opening hand.
        CardsDrawnThisTurn,
        /// Cards discarded by effects this turn (the end-of-turn discard does not count).
        CardsDiscardedThisTurn,
        /// Times this very card instance was played this combat (before this play).
        TimesPlayed,
        /// Unblocked damage dealt by the previous Damage effect of this card/hook.
        LastDamage,
        /// Cards affected (discarded, exhausted, drawn) by the previous card-moving effect.
        LastCards,
        Energy,
        Turn,
        Add(Vec<Amount>),
        Mul(Box<Amount>, i32),
        /// Integer division, rounding down.
        Div(Box<Amount>, i32),
    }

    pub enum CardFilter {
        Any,
        Kind(CardKind),
        Id(Id),
        Pool(Pool),
        CostAtMost(i32),
        /// Cards carrying this `tags` entry, e.g. "egg", "claw", "fish".
        Tag(String),
        Upgradable,
        Not(Box<CardFilter>),
    }

    pub enum Pick {
        /// Player chooses exactly n (or all, when fewer).
        Choose(i32),
        /// Player chooses between 0 and n.
        UpTo(i32),
        Random(i32),
        All,
    }

    pub enum Cond {
        HpBelowPct(Who, i32),
        Has(Who, Id),
        StatusAtLeast(Who, Id, i32),
        HasBlock(Who),
        IntendsAttack(Who),
        /// Did the last Damage effect kill?
        Killed,
        AtLeast(Amount, i32),
        HandEmpty,
        Chance(i32),
        /// Trigger subject card matches (CardPlayed, CardDrawn, CardExhausted, ...).
        CardIs(CardFilter),
        /// Triggering status id (StatusGained hooks).
        StatusIs(Id),
        /// At least n players in the run (living or not).
        Party(i32),
        Not(Box<Cond>),
        All(Vec<Cond>),
        Any(Vec<Cond>),
    }

    pub enum Effect {
        /// Attack damage: affected by Might, Exposed, Weary, Block etc. `times` = separate hits.
        Damage { amount: Amount, #[serde(default = "one")] times: Amount, #[serde(default = "target")] to: Who },
        /// Flat damage: ignores modifiers, still blocked.
        RawDamage { amount: Amount, #[serde(default = "target")] to: Who },
        /// HP loss: ignores block and modifiers.
        LoseHp { amount: Amount, #[serde(default = "me")] to: Who },
        Heal { amount: Amount, #[serde(default = "me")] to: Who },
        Block { amount: Amount, #[serde(default = "me")] to: Who },
        /// Negative amounts allowed for statuses with `can_go_negative`.
        Apply { status: Id, amount: Amount, #[serde(default = "target")] to: Who },
        Remove { status: Id, #[serde(default = "me")] to: Who },
        /// Removes `count` random (or all when None) debuffs.
        Cleanse { #[serde(default)] count: Option<i32>, #[serde(default = "me")] to: Who },
        /// Multiply the stacks of a status.
        MultiplyStatus { status: Id, by: i32, #[serde(default = "target")] to: Who },
        Draw { amount: Amount, #[serde(default = "me")] to: Who },
        Energy { amount: Amount, #[serde(default = "me")] to: Who },
        /// Create new copies. For enemies `to` defaults to Me: pass AllFoes to shove junk at players.
        AddCard { card: Id, pile: Pile, #[serde(default = "one")] count: Amount, #[serde(default)] upgraded: bool, #[serde(default = "me")] to: Who },
        /// Create random cards matching the filter, `Special` ones included, each rolled separately.
        /// For families made in fights: `AddRandom(from: Tag("shiny"), pile: Hand)`.
        AddRandom { from: CardFilter, pile: Pile, #[serde(default = "one")] count: Amount, #[serde(default)] upgraded: bool, #[serde(default = "me")] to: Who },
        /// Player picks 1 of `options` random cards from a pool; it goes to hand and costs 0 this turn when `free`.
        Discover { pool: Pool, #[serde(default)] kind: Option<CardKind>, #[serde(default = "three")] options: i32, #[serde(default)] free: bool },
        Discard { pick: Pick, #[serde(default = "any")] filter: CardFilter },
        Exhaust { pick: Pick, #[serde(default = "hand")] from: Pile, #[serde(default = "any")] filter: CardFilter },
        /// Move cards between piles (e.g. return from discard to hand). `to: Draw` puts on top.
        Move { pick: Pick, from: Pile, to: Pile, #[serde(default = "any")] filter: CardFilter },
        UpgradeCards { pick: Pick, #[serde(default = "hand")] from: Pile, #[serde(default = "any")] filter: CardFilter },
        /// Copy cards from `from` into hand.
        Duplicate { pick: Pick, #[serde(default = "hand")] from: Pile, #[serde(default = "any")] filter: CardFilter },
        /// Adjust cost for the turn (or whole combat).
        ModifyCost { pick: Pick, by: i32, #[serde(default = "hand")] from: Pile, #[serde(default = "any")] filter: CardFilter, #[serde(default)] combat: bool },
        /// Play the top n cards of the draw pile at random targets.
        PlayTop { count: Amount, #[serde(default)] exhaust: bool },
        /// The next n cards matching the filter this turn are played twice.
        Echo { count: Amount, #[serde(default = "any")] filter: CardFilter },
        /// This card instance costs `by` more (or less) this turn, or this combat.
        CostSelf { by: i32, #[serde(default)] combat: bool },
        /// This card instance: permanently (for the combat) raise its Damage/Block numbers.
        GrowSelf { amount: i32 },
        /// Transform this card instance into another card (egg hatching), staying in its pile.
        TransformSelf { into: Id },
        ExhaustSelf,
        EndTurn,
        GainGold { amount: Amount },
        /// Enemies only.
        Summon { enemy: Id, #[serde(default = "one")] count: Amount },
        /// Enemies only: leave combat / die.
        Flee,
        Die,
        StealGold { amount: Amount },
        /// Enemies only: take random cards from each selected player's draw and discard piles. They come
        /// back to hand when the thief dies, and are gone for the fight if it flees.
        StealCards { #[serde(default = "one")] count: Amount, #[serde(default = "all_foes")] to: Who },
        If { cond: Cond, then: Vec<Effect>, #[serde(default)] otherwise: Vec<Effect> },
        Repeat { times: Amount, effects: Vec<Effect> },
    }
}

tag! {
    pub enum Trigger {
        CombatStart, CombatEnd,
        /// Owner's turn.
        TurnStart, TurnEnd,
        /// Start of the turn, after drawing.
        AfterDraw,
        /// The owner played a card / a specific kind. Filter with `Cond::CardIs`.
        CardPlayed,
        CardDrawn, CardDiscarded, CardExhausted,
        /// Draw pile reshuffled.
        Shuffled,
        /// The owner's attack dealt unblocked damage (Trigger = amount, Source = victim). Once per hit.
        DamageDealt,
        /// The owner was hit by an attack (Trigger = unblocked damage, Source = attacker), even if fully blocked.
        Attacked,
        /// The owner lost HP from any source.
        HpLost,
        BlockGained,
        BlockBroken,
        Healed,
        /// The owner received a status.
        StatusGained,
        /// The owner applied a status to someone (Source = receiver).
        StatusApplied,
        EnemyDied,
        /// This unit died. Enemies: split, revenge...
        Died,
        AllyDowned,
        /// Any player used a potion.
        PotionUsed,
        // --- Card hooks (CardDef.hooks) only ---
        /// This card is in hand when the turn ends (before discarding).
        InHandTurnEnd,
        /// This card itself was drawn / discarded (by an effect) / exhausted.
        ThisDrawn, ThisDiscarded, ThisExhausted,
        // --- Relic hooks only, outside combat (use `run` effects) ---
        RoomEntered, RestTaken, ShopEntered, CardAdded, ChestOpened, GoldGained,
    }
}

data! {
    pub struct Hook {
        pub on: Trigger,
        #[serde(default)] pub when: Option<Cond>,
        /// Fire only every n-th time (counter shown on the icon). On enemies, HpLost, Attacked and BlockBroken
        /// count to n per player: write it as `{every:n}` in the text.
        #[serde(default)] pub every: Option<i32>,
        #[serde(default)] pub once_per_turn: bool,
        #[serde(default)] pub once_per_combat: bool,
        #[serde(default)] pub effects: Vec<Effect>,
        /// Run-level effects (relics outside combat).
        #[serde(default)] pub run: Vec<RunEffect>,
    }

    /// Passive rule changes; values are per stack for statuses unless noted.
    pub enum Modifier {
        /// Added to each hit the owner deals.
        DamageDealt(i32),
        /// Percent change (not multiplied by stacks): Weary = -25, etc.
        DamageDealtPct(i32),
        DamageTaken(i32),
        DamageTakenPct(i32),
        BlockGained(i32),
        BlockGainedPct(i32),
        /// Cap damage of each hit received to this number.
        DamageTakenCap(i32),
        /// Block is not lost at turn start (value: max kept, 0 = all).
        KeepBlock(i32),
        EnergyPerTurn(i32),
        DrawPerTurn(i32),
        /// Extra cards on turn 1.
        OpeningDraw(i32),
        CardCost(CardFilter, i32),
        /// Every card the owner draws costs this much more (negative: less) for the turn, and uses up 1 stack.
        /// Statuses only.
        DrawnCost(i32),
        /// Extra damage per hit only for cards matching.
        CardDamage(CardFilter, i32),
        /// Venom (or any) application bonus: +n each time the owner applies the status.
        StatusBonus(Id, i32),
        /// Consume 1 stack to ignore a debuff.
        BlocksDebuff,
        /// Consume 1 stack to negate an unblocked hit.
        NegatesHit,
        /// Unit skips its turn (enemy) — consumed by the status' decay.
        Stunned,
        CantPlay(CardFilter),
        /// Hand is retained at end of turn.
        RetainHand,
        // run-level (relics)
        PotionSlots(i32), CardRewardChoices(i32), ShopDiscountPct(i32), RestHealPct(i32), GoldPct(i32),
        /// Boss relic drawbacks etc.
        NoRest, NoSmith, NoGold, NoPotions,
    }

    pub struct Upgrade {
        /// Every field given REPLACES the base value.
        #[serde(default)] pub cost: Option<Cost>,
        #[serde(default)] pub effects: Option<Vec<Effect>>,
        #[serde(default)] pub keywords: Option<Vec<Keyword>>,
        #[serde(default)] pub hooks: Option<Vec<Hook>>,
        #[serde(default)] pub targeting: Option<Targeting>,
        /// Can be upgraded repeatedly: each level adds this to damage.
        #[serde(default)] pub endless: Option<i32>,
    }

    /// Declarative card/relic art, composed by tools/art. See DESIGN.md "Art vocabulary".
    pub struct Art { pub motif: String, #[serde(default)] pub bg: String, #[serde(default)] pub fx: String }

    pub struct CardDef {
        pub id: Id,
        pub name: String,
        pub pool: Pool,
        pub kind: CardKind,
        pub rarity: Rarity,
        pub cost: Cost,
        #[serde(default = "no_targeting")] pub targeting: Targeting,
        #[serde(default)] pub keywords: Vec<Keyword>,
        #[serde(default)] pub tags: Vec<String>,
        pub effects: Vec<Effect>,
        #[serde(default)] pub hooks: Vec<Hook>,
        #[serde(default)] pub upgrade: Option<Upgrade>,
        pub art: Art,
        /// Only offered in runs with 2+ players.
        #[serde(default)] pub coop_only: bool,
        /// Bond with the picker's class needed before this is offered: 0 = always, up to 5.
        #[serde(default)] pub unlock: i32,
        /// Overrides generated rules text; use only when generated text would be unreadable.
        #[serde(default)] pub text: Option<String>,
        #[serde(default)] pub text_upgraded: Option<String>,
        #[serde(default)] pub flavor: Option<String>,
    }

    pub struct StatusDef {
        pub id: Id,
        pub name: String,
        pub kind: StatusKind,
        #[serde(default = "no_decay")] pub decay: Decay,
        /// Only one status of a group can be on a unit (e.g. "tide").
        #[serde(default)] pub group: Option<String>,
        /// Does the number mean anything? false = on/off, stacks capped at 1.
        #[serde(default = "yes")] pub stacks: bool,
        #[serde(default)] pub can_go_negative: bool,
        /// More stacks than this are lost. `{max}` in the text is replaced by it.
        #[serde(default)] pub max: Option<i32>,
        #[serde(default)] pub modifiers: Vec<Modifier>,
        #[serde(default)] pub hooks: Vec<Hook>,
        /// Tooltip. `{n}` is replaced by the stacks.
        pub text: String,
        /// Icon: a motif + tint, e.g. "fang green".
        pub icon: String,
    }

    pub struct RelicDef {
        pub id: Id,
        pub name: String,
        pub pool: Pool,
        pub rarity: Rarity,
        #[serde(default)] pub modifiers: Vec<Modifier>,
        #[serde(default)] pub hooks: Vec<Hook>,
        #[serde(default)] pub on_pickup: Vec<RunEffect>,
        pub text: String,
        pub flavor: String,
        /// Short visual description used by tools/art: "cracked amber with mosquito".
        pub icon: String,
        #[serde(default)] pub coop_only: bool,
        /// See `CardDef::unlock`.
        #[serde(default)] pub unlock: i32,
    }

    pub struct PotionDef {
        pub id: Id,
        pub name: String,
        pub pool: Pool,
        pub rarity: Rarity,
        #[serde(default = "no_targeting")] pub targeting: Targeting,
        pub effects: Vec<Effect>,
        pub text: String,
        /// "shape colour": shapes round|tall|flask|jar|shell|horn.
        pub icon: String,
        /// See `CardDef::unlock`.
        #[serde(default)] pub unlock: i32,
    }

    pub struct Move { pub id: Id, pub name: String, pub intent: Intent, pub effects: Vec<Effect> }

    pub enum Ai {
        /// Repeats this list forever.
        Cycle(Vec<Id>),
        /// Plays `first` in order, then `then`.
        Open(Vec<Id>, Box<Ai>),
        /// (move, weight, max times in a row).
        Weighted(Vec<(Id, i32, i32)>),
        /// First entry whose condition holds is used.
        Switch(Vec<(Cond, Ai)>, Box<Ai>),
        /// When HP first drops below pct: interrupt, do `transition` next, then use the new ai.
        Phases { start: Box<Ai>, phases: Vec<Phase> },
    }
    pub struct Phase {
        pub below_pct: i32,
        pub transition: Id,
        pub ai: Ai,
        /// Sprite from the transition move onwards, when it differs from the enemy's id.
        #[serde(default)] pub sprite: Option<Id>,
    }

    pub struct EnemyDef {
        pub id: Id,
        pub name: String,
        /// Solo HP range; the engine scales with party size and Extinction level.
        pub hp: (i32, i32),
        #[serde(default)] pub start: Vec<(Id, i32)>,
        #[serde(default)] pub hooks: Vec<Hook>,
        pub moves: Vec<Move>,
        pub ai: Ai,
        /// Bestiary blurb.
        pub lore: String,
    }

    pub struct EncounterDef {
        pub id: Id,
        pub name: String,
        /// 1..=4
        pub act: i32,
        pub tier: Tier,
        pub enemies: Vec<Id>,
        #[serde(default)] pub weight: Option<i32>,
        /// Region id (see `model::REGIONS`). None = the original region of the act.
        #[serde(default)] pub region: Option<String>,
    }

    pub enum RunCond {
        GoldAtLeast(i32), HpAtLeast(i32), HasRelic(Id), HasPotion, HasCard(CardFilter), IsClass(Class), Party(i32),
        /// Room for a potion, and allowed to carry one.
        PotionSlot,
        All(Vec<RunCond>),
    }

    pub enum RunEffect {
        Gold(i32),
        Hp(i32),
        /// Percent of max HP, may be negative.
        HpPct(i32),
        MaxHp(i32),
        AddCard(Id),
        /// Pick 1 of 3 (or skip) from the player's class pool, or given pool/rarity.
        CardReward { #[serde(default)] pool: Option<Pool>, #[serde(default)] rarity: Option<Rarity>, #[serde(default)] upgraded: bool },
        RandomCard { #[serde(default)] pool: Option<Pool>, #[serde(default)] rarity: Option<Rarity> },
        RemoveCards(i32),
        UpgradeCards(i32),
        UpgradeRandom(i32),
        TransformCards(i32),
        DuplicateCard,
        Relic(Id),
        RandomRelic(Option<Rarity>),
        LoseRelic(Id),
        Potion(Id),
        RandomPotion,
        LosePotions,
        /// Whole party enters this fight afterwards (any player choosing it is enough).
        Fight { encounter: Id, #[serde(default)] rewards: Vec<RunEffect> },
        Page(Id),
        /// One weighted branch is rolled.
        Roll(Vec<(i32, String, Vec<RunEffect>)>),
        If(RunCond, Vec<RunEffect>),
        /// Applies to every player rather than just the chooser.
        Party(Vec<RunEffect>),
    }

    pub struct EventOption {
        pub label: String,
        /// Mechanical summary shown under the label, e.g. "Lose 7 HP. Gain a relic."
        pub hint: String,
        #[serde(default)] pub requires: Option<RunCond>,
        #[serde(default)] pub effects: Vec<RunEffect>,
        pub result: String,
    }
    pub struct EventPage { pub id: Id, pub text: String, pub options: Vec<EventOption> }
    pub struct EventDef {
        pub id: Id,
        pub name: String,
        /// Empty = any act. 0 = run-start blessing.
        #[serde(default)] pub acts: Vec<i32>,
        /// Region id. None = any region of its acts.
        #[serde(default)] pub region: Option<String>,
        #[serde(default)] pub requires: Option<RunCond>,
        /// First page is the entry page.
        pub pages: Vec<EventPage>,
        /// Scene art hint: "bg subject", see DESIGN.md.
        pub art: String,
    }
}

impl Trigger {
    /// Set off by the other side: happens more often the more of them there are.
    pub fn by_foes(self) -> bool { matches!(self, Trigger::HpLost | Trigger::Attacked | Trigger::BlockBroken) }
}

impl Amount {
    /// Taken from damage or another event rather than written in the data.
    pub fn derived(&self) -> bool {
        match self {
            Amount::LastDamage | Amount::Trigger => true,
            Amount::Add(v) => v.iter().any(Amount::derived),
            Amount::Mul(x, _) | Amount::Div(x, _) => x.derived(),
            _ => false,
        }
    }
}

fn one() -> Amount { Amount::N(1) }
fn three() -> i32 { 3 }
fn all_foes() -> Who { Who::AllFoes }
fn target() -> Who { Who::Target }
fn me() -> Who { Who::Me }
fn any() -> CardFilter { CardFilter::Any }
fn hand() -> Pile { Pile::Hand }
fn yes() -> bool { true }
fn no_targeting() -> Targeting { Targeting::None }
fn no_decay() -> Decay { Decay::None }
