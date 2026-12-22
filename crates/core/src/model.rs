//! Serialisable state shared by the run and combat layers.
use crate::{content::Content, protocol::*, schema::*};
use rand::{Rng, SeedableRng, seq::SliceRandom};
use rand_chacha::ChaCha8Rng;
use serde::{Deserialize, Serialize};
use std::collections::VecDeque;

pub type Rand = ChaCha8Rng;
pub const HAND_MAX: usize = 10;
/// Numbers are clamped to this so hostile or runaway maths can never overflow.
pub const BIG: i32 = 99_999;

/// Independent random stream derived from the run seed and a label.
pub fn stream(seed: &str, label: &str) -> Rand {
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    for b in seed.bytes().chain([0xff]).chain(label.bytes()) {
        h = (h ^ u64::from(b)).wrapping_mul(0x0000_0100_0000_01b3);
    }
    Rand::seed_from_u64(h)
}

pub fn pick<'a, T>(rng: &mut Rand, v: &'a [T]) -> Option<&'a T> {
    if v.is_empty() { None } else { v.get(rng.random_range(0..v.len())) }
}
/// Up to `n` distinct elements, in random order.
pub fn sample<T: Clone>(rng: &mut Rand, v: &[T], n: usize) -> Vec<T> {
    let mut v = v.to_vec();
    v.shuffle(rng);
    v.truncate(n);
    v
}
/// Index drawn by weight; None when all weights are zero.
pub fn weighted(rng: &mut Rand, w: &[i32]) -> Option<usize> {
    let total: i64 = w.iter().map(|x| i64::from((*x).max(0))).sum();
    if total <= 0 { return None; }
    let mut r = rng.random_range(0..total);
    for (i, x) in w.iter().enumerate() {
        r -= i64::from((*x).max(0));
        if r < 0 { return Some(i); }
    }
    None
}
pub fn percent(rng: &mut Rand, pct: i32) -> bool { rng.random_range(0..100) < pct }

pub fn class_pool(c: Class) -> Pool { match c { Class::Dino => Pool::Dino, Class::Seal => Pool::Seal, Class::Hyrax => Pool::Hyrax, Class::Ptero => Pool::Ptero, Class::Mammoth => Pool::Mammoth } }
pub fn class_hp(c: Class) -> i32 { match c { Class::Dino => 80, Class::Seal => 72, Class::Hyrax => 75, Class::Ptero => 60, Class::Mammoth => 92 } }
pub fn class_sprite(c: Class) -> &'static str { match c { Class::Dino => "dino", Class::Seal => "seal", Class::Hyrax => "hyrax", Class::Ptero => "ptero", Class::Mammoth => "mammoth" } }

/// Every hero, in the order they are listed.
pub const CLASSES: [Class; 5] = [Class::Dino, Class::Seal, Class::Hyrax, Class::Ptero, Class::Mammoth];

/// (act, id, name). The first of each act is the original one, where content without a region belongs.
pub const REGIONS: [(i32, &str, &str); 8] = [
    (1, "fernwild", "Fernwild"), (1, "saltmarsh", "The Saltmarsh"),
    (2, "frostbite", "Frostbite Shelf"), (2, "trench", "The Sunless Trench"),
    (3, "emberpeak", "Emberpeak"), (3, "boneyard", "The Boneyard"),
    (4, "long_night", "The Long Night"), (4, "hollow_star", "The Hollow Star"),
];
pub fn home_region(act: i32) -> &'static str { REGIONS.iter().find(|r| r.0 == act.clamp(1, 4)).map_or("", |r| r.1) }
/// The act a region belongs to. In a loop it can be climbed as another one.
pub fn region_act(id: &str) -> i32 { REGIONS.iter().find(|r| r.1 == id).map_or(1, |r| r.0) }
pub fn region_name(id: &str) -> &'static str { REGIONS.iter().find(|r| r.1 == id).map_or("", |r| r.2) }
impl EncounterDef {
    pub fn region(&self) -> &str { self.region.as_deref().unwrap_or(home_region(self.act)) }
}

fn zero(n: &i32) -> bool { *n == 0 }
fn no(b: &bool) -> bool { !*b }

/// Bookkeeping for `every`, `once_per_turn` and `once_per_combat`.
#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct HookState { pub count: i32, pub turn: bool, pub combat: bool }

/// A card instance, in a deck or in combat.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Card {
    pub uid: CardUid,
    pub id: Id,
    #[serde(default, skip_serializing_if = "zero")] pub up: i32,
    #[serde(default, skip_serializing_if = "zero")] pub cost_turn: i32,
    #[serde(default, skip_serializing_if = "zero")] pub cost_combat: i32,
    #[serde(default, skip_serializing_if = "no")] pub free: bool,
    #[serde(default, skip_serializing_if = "zero")] pub grow: i32,
    #[serde(default, skip_serializing_if = "zero")] pub played: i32,
    /// Energy an X card was played with, while it resolves: what it costs as far as rules about costs go.
    #[serde(default, skip_serializing_if = "Option::is_none")] pub paid: Option<i32>,
    /// Exhausts once it has finished resolving.
    #[serde(default, skip_serializing_if = "no")] pub doomed: bool,
    /// A memory of a card played last turn: gone once it has resolved.
    #[serde(default, skip_serializing_if = "no")] pub ghost: bool,
    #[serde(default, skip_serializing_if = "Vec::is_empty")] pub hooks: Vec<HookState>,
}

/// A card definition with the instance's upgrade applied.
#[derive(Clone, Copy)]
pub struct Face {
    pub def: &'static CardDef,
    pub cost: Cost,
    pub effects: &'static [Effect],
    pub keywords: &'static [Keyword],
    pub hooks: &'static [Hook],
    pub targeting: Targeting,
    /// Extra damage from repeated upgrades.
    pub bonus: i32,
}

pub fn face(def: &'static CardDef, up: i32) -> Face {
    let u = if up > 0 { def.upgrade.as_ref() } else { None };
    Face {
        def,
        cost: u.and_then(|u| u.cost).unwrap_or(def.cost),
        effects: u.and_then(|u| u.effects.as_deref()).unwrap_or(&def.effects),
        keywords: u.and_then(|u| u.keywords.as_deref()).unwrap_or(&def.keywords),
        hooks: u.and_then(|u| u.hooks.as_deref()).unwrap_or(&def.hooks),
        targeting: u.and_then(|u| u.targeting).unwrap_or(def.targeting),
        bonus: u.and_then(|u| u.endless).unwrap_or(0).saturating_mul(up.min(999)),
    }
}

impl Card {
    pub fn new(uid: CardUid, id: &str, up: i32) -> Card {
        Card { uid, id: id.into(), up, cost_turn: 0, cost_combat: 0, free: false, paid: None, grow: 0, played: 0, doomed: false, ghost: false, hooks: vec![] }
    }
    pub fn face(&self, db: &'static Content) -> Option<Face> { db.cards.get(&self.id).map(|d| face(d, self.up)) }
    pub fn upgradable(&self, db: &'static Content) -> bool {
        db.cards.get(&self.id).and_then(|d| d.upgrade.as_ref()).is_some_and(|u| self.up == 0 || (u.endless.is_some() && self.up < 99))
    }
    /// Cost ignoring other units' and relics' modifiers.
    pub fn own_cost(&self, db: &'static Content) -> Option<i32> {
        match self.face(db)?.cost {
            Cost::E(_) if self.free => Some(0),
            Cost::E(n) => Some((n + self.cost_turn + self.cost_combat).max(0)),
            Cost::X => self.paid,
            Cost::None => None,
        }
    }
    pub fn matches(&self, db: &'static Content, f: &CardFilter) -> bool {
        let Some(d) = db.cards.get(&self.id) else { return false };
        match f {
            CardFilter::Any => true,
            CardFilter::Kind(k) => d.kind == *k,
            CardFilter::Id(id) => self.id == *id,
            CardFilter::Pool(p) => d.pool == *p,
            CardFilter::CostAtMost(n) => self.own_cost(db).is_some_and(|c| c <= *n),
            CardFilter::CostAtLeast(n) => self.own_cost(db).is_some_and(|c| c >= *n),
            CardFilter::Tag(t) => d.tags.contains(t),
            CardFilter::Upgradable => self.upgradable(db),
            CardFilter::Not(f) => !self.matches(db, f),
        }
    }
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Relic { pub id: Id, #[serde(default)] pub hooks: Vec<HookState> }

/// A decision outside the flow of a fight.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum RunChoice {
    /// `reward` = index in the reward list this came from; skipping puts it back.
    Cards { cards: Vec<Card>, from_reward: bool },
    Relics { relics: Vec<Id> },
    Remove { n: i32, paid: Option<i32> },
    Upgrade { n: i32, smith: bool },
    Transform { n: i32 },
    Duplicate,
    /// No free slot for this one: leave it, or another, behind.
    Potion { id: Id },
    /// Not a question: effects that wait for the deck choices before them.
    Then(Vec<RunEffect>),
}
impl RunChoice {
    /// Picks cards from the deck.
    pub fn of_deck(&self) -> bool { matches!(self, RunChoice::Remove { .. } | RunChoice::Upgrade { .. } | RunChoice::Transform { .. } | RunChoice::Duplicate) }
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Reward { Gold(i32), Card(Vec<Card>), Relic(Id), Potion(Id) }

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Goods { Card(Card), Relic(Id), Potion(Id) }
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Stock { pub goods: Goods, pub price: i32, pub sale: bool, pub sold: bool }

/// A player's private state in the current room.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Here {
    /// Pressed Proceed.
    pub done: bool,
    pub vote: Option<u32>,
    pub rewards: Vec<Reward>,
    pub stock: Vec<Stock>,
    pub removal_used: bool,
    pub rested: bool,
    /// Event page id; None once an option ended the event.
    pub page: Option<Id>,
    /// This player's own event instead of the room's: a chapter of their story.
    #[serde(default, skip_serializing_if = "Option::is_none")] pub chapter: Option<Id>,
    /// Won with chapters 1-4 told: show the epilogue.
    #[serde(default, skip_serializing_if = "no")] pub ending: bool,
    /// Text shown after the last option.
    pub result: Option<String>,
    pub opened: bool,
    pub chest_gold: i32,
    pub chest_relic: Option<Id>,
}

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Tally { pub damage_dealt: i32, pub damage_taken: i32, pub block_gained: i32, pub cards_played: i32, pub healing: i32 }

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Player {
    pub id: PlayerId,
    pub name: String,
    pub class: Class,
    /// Bond level: which cards, relics and potions may be offered. Never lowers what is already owned.
    #[serde(default = "crate::bond::everything")] pub bond: i32,
    /// Loadout id. Empty in old saves: the classic.
    #[serde(default)] pub loadout: Id,
    #[serde(default)] pub story: StoryProgress,
    /// (loop, act) of every chapter told in this run.
    #[serde(default)] pub told: Vec<(i32, i32)>,
    /// The run's modifiers and tolls, for their `Rule::Hero` parts.
    #[serde(default, skip_serializing_if = "Vec::is_empty")] pub rules: Vec<Id>,
    pub connected: bool,
    pub hp: i32,
    pub max_hp: i32,
    pub gold: i32,
    pub deck: Vec<Card>,
    pub relics: Vec<Relic>,
    pub potions: Vec<Option<Id>>,
    pub choices: VecDeque<RunChoice>,
    /// Questions asked so far, to number them.
    #[serde(default)] pub questions: u32,
    /// Dropped in and still picking their catch-up rewards: nobody waits for them.
    pub catching_up: bool,
    pub removals: i32,
    pub lifts: i32,
    pub potion_chance: i32,
    /// Added to the rare chance; grows with every common seen.
    pub rare_pity: i32,
    pub here: Here,
    pub tally: Tally,
    /// Rewards, shops, events.
    pub rng: Rand,
    /// Shuffles and random card picks in combat.
    pub draw_rng: Rand,
}

impl Player {
    pub fn new(id: PlayerId, name: &str, class: Class, seat: u32, seed: &str) -> Player {
        let hp = class_hp(class);
        Player {
            id, name: name.chars().take(24).collect(), class, bond: crate::bond::MAX, loadout: Id::new(), story: StoryProgress::default(), told: vec![], rules: vec![], connected: true, hp, max_hp: hp, gold: 99,
            deck: vec![], relics: vec![], potions: vec![None; 3], choices: VecDeque::new(), questions: 0, catching_up: false,
            removals: 0, lifts: 0, potion_chance: 40, rare_pity: -5, here: Here::default(), tally: Tally::default(),
            rng: stream(seed, &format!("player{seat}")), draw_rng: stream(seed, &format!("draw{seat}")),
        }
    }
    pub fn modifiers(&self, db: &'static Content) -> impl Iterator<Item = &'static Modifier> + use<'_> {
        let rules = self.rules.iter().filter_map(|r| db.modifiers.get(r)).flat_map(|d| d.rules.iter()).filter_map(|r| match r { Rule::Hero(m) => Some(m), _ => None });
        self.relics.iter().filter_map(|r| db.relics.get(&r.id)).flat_map(|d| d.modifiers.iter()).chain(rules)
    }
    /// Sum of one numeric relic modifier.
    pub fn sum(&self, db: &'static Content, f: impl Fn(&Modifier) -> Option<i32>) -> i32 { self.modifiers(db).filter_map(f).sum() }
    pub fn has_mod(&self, db: &'static Content, m: &Modifier) -> bool { self.modifiers(db).any(|x| x == m) }
    /// Gain or lose gold, returning the real change. Never goes below zero.
    pub fn add_gold(&mut self, db: &'static Content, n: i32) -> i32 {
        let n = if n > 0 {
            if self.has_mod(db, &Modifier::NoGold) { return 0; }
            let pct = self.sum(db, |m| match m { Modifier::GoldPct(p) => Some(*p), _ => None });
            (i64::from(n) * i64::from((100 + pct).max(0)) / 100) as i32
        } else { n };
        let now = self.gold.saturating_add(n).clamp(0, BIG);
        let delta = now - self.gold;
        self.gold = now;
        delta
    }
    /// Drop the front choice; what comes next is a new question.
    pub fn next_question(&mut self) -> Option<RunChoice> { self.questions += 1; self.choices.pop_front() }
    pub fn has_relic(&self, id: &str) -> bool { self.relics.iter().any(|r| r.id == id) }
}

impl Content {
    /// The loadouts of a hero, the classic first.
    pub fn loadouts_of(&self, class: Class) -> Vec<&LoadoutDef> {
        let mut v: Vec<&LoadoutDef> = self.loadouts.values().filter(|l| l.class == class).collect();
        v.sort_by_key(|l| l.bond);
        v
    }
    /// What this player starts with: the loadout asked for, or the classic when it is unknown, locked or another hero's.
    pub fn loadout(&self, class: Class, id: &str, bond: i32) -> Option<&LoadoutDef> {
        let all = self.loadouts_of(class);
        all.iter().find(|l| l.id == id && l.bond <= bond).or(all.first()).copied()
    }
    pub fn story_of(&self, class: Class) -> Option<&StoryDef> { self.stories.values().find(|s| s.class == Some(class)) }
}
