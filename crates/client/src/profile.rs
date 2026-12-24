//! The local player profile: name, settings, statistics, discoveries and achievements.
//! Pure Rust (no Godot), fed with the same updates the screen gets.
use serde::{Deserialize, Serialize};
use serde_json::{Map, Value};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::{Path, PathBuf},
    time::{SystemTime, UNIX_EPOCH},
};
use tt_core::{
    bond,
    content::content,
    modes,
    protocol::*,
    schema::{Class, Id, LoadoutDef, StoryDef, Tier},
};

pub const MAX_EXTINCTION: i32 = 15;
const RUNS_KEPT: usize = 200;
/// As long as the servers keep their boards.
const WEEKS_KEPT: usize = 26;
/// Chapters of a story, the ending included.
pub const CHAPTERS: i32 = 5;

macro_rules! saved { ($($i:item)*) => { $(#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)] #[serde(default)] $i)* } }

saved! {
    pub struct Profile {
        pub name: String,
        pub settings: Map<String, Value>,
        pub classes: BTreeMap<String, ClassStats>,
        pub lifetime: Lifetime,
        /// Newest first.
        pub runs: Vec<RunRecord>,
        pub seen: Seen,
        /// Achievement id -> unix time.
        pub achievements: BTreeMap<String, u64>,
        /// Facts gathered about the run in progress.
        pub current: Tracker,
        /// What the last run did for the Bond, until the player has seen it.
        pub last_bond: Option<BondGain>,
        /// Key of the last run written to the history. `runs` has them too, but not in profiles from before that.
        pub last_recorded: String,
        /// Progress was reset at some time: runs from before may still know of it.
        pub was_reset: bool,
        /// Own results by week, "2026-W52".
        pub weeks: BTreeMap<String, WeekRecord>,
        pub custom: CustomRecord,
        /// What the Custom picker was left at.
        pub custom_rules: CustomRules,
        pub endless: EndlessRecord,
        /// Chosen loadout by class; the classic when there is none.
        pub loadouts: BTreeMap<String, String>,
        /// By class.
        pub stories: BTreeMap<String, StoryRecord>,
        /// The ending shared by all has been shown.
        pub morning_seen: bool,
        /// What the last updates brought, for the screen. Not kept.
        #[serde(skip)]
        pub news: News,
    }

    pub struct Best { pub score: i32, pub floors: i32, pub victory: bool, pub class: String, pub time: u64 }
    pub struct WeekRecord { pub attempts: i32, pub best_solo: Option<Best>, pub best_party: Option<Best> }
    /// Custom runs count for nothing but themselves and the Bond.
    pub struct CustomRecord { pub runs: i32, pub wins: i32, pub best_loop: i32, pub best: Option<CustomBest> }
    pub struct CustomBest {
        #[serde(flatten)]
        pub run: Best,
        pub score_pct: i32,
        pub modifiers: Vec<String>,
    }
    pub struct CustomRules { pub modifiers: Vec<String>, pub extinction: i32, pub endless: bool }
    pub struct EndlessRecord { /** the first victory */ pub opened_by: Option<Opener>, pub runs: i32, pub best_score: i32 }
    pub struct Opener { pub class: String, pub time: u64, pub score: i32 }

    pub struct StoryRecord {
        /// Chapters finished, 0 to 5.
        pub chapter: i32,
        pub flags: Vec<String>,
        pub keepsake_at_home: bool,
        /// Wears the other colours.
        pub alt: bool,
        /// Chapters as they were read, for the Journal.
        pub told: BTreeMap<i32, Told>,
    }
    pub struct Told { pub time: u64, pub pages: Vec<String> }

    /// Total score with a class before and after a run.
    pub struct BondGain { pub class: String, pub before: i32, pub after: i32 }

    pub struct ClassStats {
        /// Score of all runs together, which is what the Bond grows from. `None` in profiles from before there was one.
        pub total_score: Option<i32>,
        pub runs: i32,
        pub wins: i32,
        pub best_score: i32,
        pub best_floor: i32,
        /// Highest level that may be chosen.
        pub max_extinction: i32,
        /// Highest level won, -1 for none.
        #[serde(default = "minus_one")]
        pub best_win: i32,
        /// Most times the mountain was climbed in one Endless run.
        pub best_loop: i32,
    }

    pub struct Lifetime {
        pub runs: i32, pub wins: i32, pub floors: i32,
        pub enemies: i32, pub elites: i32, pub bosses: i32,
        pub damage: i64, pub block: i64, pub cards_played: i64, pub healing: i64,
        pub coop_runs: i32, pub coop_wins: i32, pub dailies: i32,
        /** different ones */ pub weeks: i32, pub councils: i32,
    }

    pub struct RunRecord {
        /// Tells runs apart, so that one seen again later is not counted again.
        pub key: String,
        pub time: u64,
        pub class: String,
        pub victory: bool,
        pub score: i32, pub floors: i32, pub act: i32, pub extinction: i32,
        pub killed_by: Option<String>,
        pub daily: bool,
        pub seed: String,
        pub party: Vec<PartyMember>,
        pub deck: Vec<DeckCard>,
        pub relics: Vec<String>,
        pub damage_dealt: i32, pub damage_taken: i32, pub block_gained: i32, pub cards_played: i32, pub healing: i32,
        pub mode: Mode,
        #[serde(rename = "loop")]
        pub loop_: i32,
        /// 0 in runs from before scores had one.
        pub score_pct: i32,
        pub modifiers: Vec<String>,
        pub loadout: String,
        pub region: String,
    }
    pub struct PartyMember { pub name: String, pub class: String }
    pub struct DeckCard { pub id: String, pub upgrades: i32 }

    pub struct Seen {
        pub cards: BTreeSet<String>,
        pub relics: BTreeSet<String>,
        pub potions: BTreeSet<String>,
        pub enemies: BTreeSet<String>,
        pub events: BTreeSet<String>,
        pub regions: BTreeSet<String>,
    }

    pub struct Tracker {
        pub key: String,
        pub unit: Option<UnitId>,
        pub tier: Option<Tier>,
        pub in_fight: bool,
        pub hp_lost: i32,
        pub cards_this_turn: i32,
        pub potions: i32,
        pub drawn_this_turn: i32,
        /// Shiny things played in this fight.
        pub shinies: i32,
        pub act: i32,
        pub fights_won: i32,
        /// The loop in which I joined.
        #[serde(rename = "loop")]
        pub loop_: i32,
        /// Seen under way, so that its end is news even if it ends just like the last one.
        pub live: bool,
        /// Somebody else was there for a while. Servers call that a party's climb, whoever is left at the end.
        pub party: bool,
        /// Began before a reset: what it knows of the story is to stay forgotten.
        pub forgotten: bool,
        /// Highest loop and Extinction from before this run beat them.
        pub loop_before: Option<i32>,
        pub extinction_before: Option<i32>,
        /// A Custom run: no feats.
        pub custom: bool,
        /// Duo cards played in this fight.
        pub duos: i32,
        /// The chapter being told, and its pages so far.
        pub telling: i32,
        pub pages: Vec<String>,
        /// Floor, turn and my HP in the fight as last seen.
        pub last_seen: Option<(i32, i32, i32)>,
        /// The connection was away: check whether something happened in the meantime.
        pub resync: bool,
        /// Units downed in this fight, by player.
        pub downed: BTreeSet<PlayerId>,
    }
}

/// What happened besides feats and Bond, in order.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct News {
    /// A run was entered in the history.
    pub run: bool,
    pub chapters: Vec<ChapterNews>,
    pub morning: bool,
    pub endless: Option<Opener>,
    pub records: Vec<RecordNews>,
}
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct ChapterNews {
    pub class: String,
    pub chapter: i32,
    pub name: String,
    pub ending: bool,
    pub title: String,
    /// Relic id.
    pub keepsake: String,
}
#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct RecordNews {
    pub kind: &'static str,
    pub class: String,
    pub value: i32,
    pub before: i32,
}

fn minus_one() -> i32 {
    -1
}

impl Seen {
    pub fn kind(&self, kind: &str) -> Option<&BTreeSet<String>> {
        Some(match kind {
            "cards" => &self.cards,
            "relics" => &self.relics,
            "potions" => &self.potions,
            "enemies" => &self.enemies,
            "events" => &self.events,
            _ => return None,
        })
    }
}

// --------------------------------------------------------------- achievements

/// How to read a lifetime total off the profile.
type Count = fn(&Profile) -> i32;

pub struct Achievement {
    pub id: &'static str,
    pub name: &'static str,
    pub description: &'static str,
    /// Lifetime goals show progress: (total so far, target).
    pub goal: Option<(Count, i32)>,
}

const fn feat(id: &'static str, name: &'static str, description: &'static str) -> Achievement {
    Achievement { id, name, description, goal: None }
}
const fn goal(id: &'static str, name: &'static str, description: &'static str, count: Count, target: i32) -> Achievement {
    Achievement { id, name, description, goal: Some((count, target)) }
}

pub static ACHIEVEMENTS: &[Achievement] = &[
    feat("first_fight", "Off the Beach", "Win a fight."),
    feat("act_2", "Out of the Woods", "Leave the Fernwild behind."),
    feat("act_3", "Sea Legs, Ice Legs", "Cross the Frostbite Shelf."),
    feat("act_4", "Thin Air", "Climb past Emberpeak."),
    feat("dawn", "Dawn", "End the Long Night."),
    feat("dino_win", "Last Rex Standing", "Win a run as Rexa."),
    feat("seal_win", "Honour. Duty. Herring.", "Win a run as Marlow."),
    feat("hyrax_win", "Technically, a Champion", "Win a run as Pip."),
    feat("ptero_win", "Now Look Who's Extinct", "Win a run as Kite."),
    feat("mammoth_win", "She Never Forgets", "Win a run as Hilda."),
    goal("all_classes", "Strange Family", "Win a run with each of the five climbers.", |p| p.classes.values().filter(|c| c.wins > 0).count() as i32, 5),
    feat("coop_win", "Better Together", "Win a run with at least one friend."),
    feat("full_party", "Four on the Spine", "Win a fight with a party of four."),
    feat("nobody_left", "Nobody Left Behind", "Win a fight while a team-mate is down."),
    feat("last_one_up", "Somebody Has To", "Win a co-op fight as the only one still standing."),
    feat("extinction_1", "It Gets Worse", "Win at Extinction 1 or higher."),
    feat("extinction_5", "Hard Winter", "Win at Extinction 5 or higher."),
    feat("extinction_10", "Mass Extinction", "Win at Extinction 10 or higher."),
    feat("extinction_15", "Sixty-Six Million Years", "Win at Extinction 15."),
    goal("daily", "Daily Constitutional", "Finish a daily run.", |p| p.lifetime.dailies, 1),
    goal("daily_7", "Regular Habits", "Finish 7 daily runs.", |p| p.lifetime.dailies, 7),
    feat("hit_50", "Small Arms, Big Plans", "Deal 50 damage with one hit."),
    feat("hit_100", "Impact Event", "Deal 100 damage with one hit."),
    feat("block_60", "Blubber Fortress", "Have 60 Block at once."),
    feat("clean_elite", "Untouchable", "Beat an elite without losing HP."),
    feat("clean_boss", "Not a Scratch", "Beat a boss without losing HP."),
    feat("cards_15", "Busy Paws", "Play 15 cards in one turn."),
    feat("venom_30", "Slow Acting", "Get 30 Venom on one enemy."),
    feat("colony_15", "Cousins, Everywhere", "Have a Colony of 15."),
    feat("might_12", "Apex Predator", "Have 12 Might."),
    feat("potions_3", "Drink Your Greens", "Use 3 potions in one fight."),
    feat("close_call", "By a Whisker", "Win a fight with 3 HP or less."),
    feat("relics_20", "Magpie", "Hold 20 relics at once."),
    feat("rich", "Dragon-ish", "Hold 500 gold at once."),
    feat("small_deck", "Travelling Light", "Win with 15 cards or fewer."),
    feat("big_deck", "Prepared for Anything", "Win with 40 cards or more."),
    feat("altitude_10", "Service Ceiling", "Have 10 Altitude."),
    feat("shiny_5", "Finders Keepers", "Play 5 shiny things in one fight."),
    feat("draw_15", "Second Wind", "Draw 15 cards in one turn."),
    feat("trench_boss", "Lights On", "Beat the boss of the Sunless Trench."),
    goal("regions", "Well Travelled", "Set foot in all eight regions.", |p| p.seen.regions.len() as i32, tt_core::model::REGIONS.len() as i32),
    goal("bond_5", "Best Friends", "Reach Bond 5 with a climber.", |p| p.bonds().max().unwrap_or(0), bond::MAX),
    goal("bond_all", "One of the Family", "Reach Bond 2 with all five climbers.", |p| p.bonds().filter(|b| *b >= 2).count() as i32, 5),
    feat("hollow_star", "Somebody Had to Knock", "Win a run inside the Hollow Star."),
    feat("loadout_win", "Dressed for the Occasion", "Win with a loadout other than the classic."),
    feat("duo_3", "In Harmony", "Play 3 duo cards in one fight."),
    feat("wool_15", "Cable Knit", "Have 15 Wool."),
    goal("weekly", "Weekend Plans", "Finish a weekly run.", |p| p.lifetime.weeks, 1),
    goal("weekly_5", "Standing Appointment", "Finish weekly runs in 5 different weeks.", |p| p.lifetime.weeks, 5),
    feat("loop_1", "Once More, With Feeling", "Reach loop 1 of an Endless climb."),
    feat("loop_3", "Round the Mountain", "Reach loop 3 of an Endless climb."),
    feat("loop_5", "The Mountain Knows Your Name", "Reach loop 5 of an Endless climb."),
    feat("tolls_5", "Paid in Full", "Carry 5 tolls at once."),
    feat("rest_here", "Here Will Do", "End an Endless climb by resting."),
    goal("council_5", "Any Other Business", "Take part in 5 councils.", |p| p.lifetime.councils, 5),
    feat("outvoted", "Loyal Opposition", "Be outvoted in a council."),
    goal("story_1", "Page One", "Finish a chapter of a climber's story.", |p| p.stories.values().map(|s| s.chapter).max().unwrap_or(0), 1),
    goal("story_end", "And Then?", "Finish a climber's story.", Profile::stories_told, 1),
    goal("morning", "Morning", "Finish all five stories.", Profile::stories_told, 5),
    goal("runs_25", "Old Hand", "Finish 25 runs.", |p| p.lifetime.runs, 25),
    goal("enemies_500", "Food Chain", "Defeat 500 enemies.", |p| p.lifetime.enemies, 500),
    goal("bosses_25", "Giant Problems", "Defeat 25 bosses.", |p| p.lifetime.bosses, 25),
    goal("cards_150", "Card Shark", "Discover 150 cards.", |p| p.seen.cards.len() as i32, 150),
    goal("enemies_50", "Naturalist", "Meet 50 kinds of enemy.", |p| p.seen.enemies.len() as i32, 50),
    goal("events_25", "Wanderer", "Come across 25 different events.", |p| p.seen.events.len() as i32, 25),
];

// -------------------------------------------------------------------- updates

pub fn now() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |d| d.as_secs())
}

pub fn class_key(c: Class) -> &'static str {
    match c {
        Class::Dino => "Dino",
        Class::Seal => "Seal",
        Class::Hyrax => "Hyrax",
        Class::Ptero => "Ptero",
        Class::Mammoth => "Mammoth",
    }
}

fn stacks(u: &UnitView, id: &str) -> i32 {
    u.statuses.iter().filter(|s| s.id == id).map(|s| s.amount).sum()
}

/// My HP when the last enemy went down. Relics that heal at the end of a fight have already done so in
/// `view`, and they do it before `CombatWon`: take back whatever came after the final death.
fn hp_at_last_blow(events: &[GameEvent], won_at: usize, view: &GameView, my_unit: Option<UnitId>) -> i32 {
    let blow = events[..won_at].iter().rposition(|e| matches!(e, GameEvent::Died { .. } | GameEvent::Fled { .. })).unwrap_or(won_at);
    let gained: i32 = events[blow..]
        .iter()
        .map(|e| match e {
            GameEvent::Healed { unit, amount } if Some(*unit) == my_unit => *amount,
            GameEvent::HpChanged { player, delta } if *player == view.me.id => *delta,
            _ => 0,
        })
        .sum();
    view.players.iter().find(|p| p.id == view.me.id).map_or(0, |p| p.hp - gained)
}

impl Profile {
    /// Bond level and total score with a class.
    pub fn bond(&self, class: &str) -> (i32, i32) {
        let score = self.classes.get(class).and_then(|c| c.total_score).unwrap_or(0);
        (bond::level_for(score), score)
    }
    fn bonds(&self) -> impl Iterator<Item = i32> {
        tt_core::model::CLASSES.into_iter().map(|c| self.bond(class_key(c)).0)
    }

    /// The loadout this player starts with: the chosen one, unless it is gone or out of reach.
    pub fn loadout(&self, class: Class) -> Option<&'static LoadoutDef> {
        let key = class_key(class);
        content().loadout(class, self.loadouts.get(key).map_or("", String::as_str), self.bond(key).0)
    }
    /// False if this class has no such loadout, or not yet.
    pub fn set_loadout(&mut self, class: Class, id: &str) -> bool {
        let key = class_key(class);
        let ok = content().loadout(class, id, self.bond(key).0).is_some_and(|l| l.id == id);
        if ok {
            self.loadouts.insert(key.into(), id.into());
        }
        ok
    }

    pub fn story(&self, class: Class) -> StoryRecord {
        self.stories.get(class_key(class)).cloned().unwrap_or_default()
    }
    pub fn story_mut(&mut self, class: Class) -> &mut StoryRecord {
        self.stories.entry(class_key(class).into()).or_default()
    }
    pub fn stories_told(&self) -> i32 {
        self.stories.values().filter(|s| s.chapter >= CHAPTERS).count() as i32
    }
    pub fn morning(&self) -> bool {
        self.stories_told() >= tt_core::model::CLASSES.len() as i32
    }

    /// Everything a server is told about us along with a class.
    pub fn climber(&self, class: Class) -> Climber {
        let s = self.story(class);
        let story = StoryProgress { chapter: s.chapter.clamp(0, CHAPTERS), flags: s.flags, keepsake: !s.keepsake_at_home, alt: s.alt && s.chapter >= CHAPTERS };
        Climber { class, bond: self.bond(class_key(class)).0, loadout: self.loadout(class).map(|l| l.id.clone()).unwrap_or_default(), story }
    }

    pub fn best_loop(&self) -> i32 {
        self.classes.values().map(|c| c.best_loop).max().unwrap_or(0)
    }

    /// Bring a profile of an older game up to date: runs from before there was a Bond count for it, as far as the history
    /// goes back, and a victory from before there was an Endless climb has opened it.
    fn backfill(&mut self) {
        for r in &mut self.runs {
            if r.daily && r.mode == Mode::Standard {
                r.mode = Mode::Daily;
            }
        }
        if self.endless.opened_by.is_none() {
            let run = self.runs.iter().rfind(|r| r.victory && r.mode != Mode::Custom).map(|r| Opener { class: r.class.clone(), time: r.time, score: r.score });
            let known = || self.classes.iter().find(|(_, c)| c.wins > 0).map(|(k, c)| Opener { class: k.clone(), time: 0, score: c.best_score });
            self.endless.opened_by = run.or_else(known);
        }
        for (class, c) in &mut self.classes {
            if c.total_score.is_none() {
                let known = self.runs.iter().filter(|r| r.class == *class).map(|r| r.score.max(0)).fold(0, i32::saturating_add);
                c.total_score = Some(known.max(c.best_score));
            }
        }
    }

    /// Without a class: things of a class by the Bond with it, neutral ones by the best there is.
    pub fn is_unlocked(&self, kind: &str, id: &str, class: Option<Class>) -> bool {
        let db = tt_core::content::content();
        let found = match kind {
            "cards" => db.cards.get(id).map(|x| (x.pool, x.unlock)),
            "relics" => db.relics.get(id).map(|x| (x.pool, x.unlock)),
            "potions" => db.potions.get(id).map(|x| (x.pool, x.unlock)),
            _ => None,
        };
        let Some((pool, needed)) = found else { return true };
        let own = tt_core::model::CLASSES.into_iter().find(|c| tt_core::model::class_pool(*c) == pool);
        let have = own.or(class).map_or_else(|| self.bonds().max().unwrap_or(0), |c| self.bond(class_key(c)).0);
        have >= needed
    }

    pub fn class(&self, class: &str) -> ClassStats {
        self.classes.get(class).cloned().unwrap_or(ClassStats { best_win: -1, ..Default::default() })
    }

    fn unlock(&mut self, id: &str, out: &mut Vec<&'static Achievement>) {
        if self.current.custom || self.achievements.contains_key(id) {
            return;
        }
        let Some(a) = ACHIEVEMENTS.iter().find(|a| a.id == id) else { return debug_assert!(false, "no achievement {id}") };
        self.achievements.insert(id.into(), now());
        out.push(a);
    }

    /// The connection was lost and is back; fights go on without us.
    pub fn missed_updates(&mut self) {
        self.current.resync = true;
    }

    /// Compare the first state after an absence with the last one before it.
    fn catch_up(&mut self, now: Option<(i32, i32, i32)>) {
        let t = &mut self.current;
        if !std::mem::take(&mut t.resync) || !t.in_fight {
            return;
        }
        match (t.last_seen, now) {
            // Still the moment we left.
            (Some(then), Some(now)) if then.0 == now.0 && then.1 == now.1 && now.2 >= then.2 => {}
            // The same fight, but some of it went unseen.
            (Some(then), Some(now)) if then.0 == now.0 => {
                t.hp_lost = t.hp_lost.max(1);
                if then.1 != now.1 {
                    (t.cards_this_turn, t.drawn_this_turn) = (0, 0);
                }
            }
            // Another fight, treated like one joined half-way.
            (_, Some(_)) => t.in_fight = false,
            // It ended without us, or is ending in this very update.
            (_, None) => {
                t.hp_lost = t.hp_lost.max(1);
                t.in_fight = false;
            }
        }
    }

    /// Forget all progress.
    pub fn reset(&mut self) {
        *self = Profile { name: std::mem::take(&mut self.name), settings: std::mem::take(&mut self.settings), was_reset: true, ..Default::default() };
    }

    /// Learn from one server update. Returns achievements earned just now.
    pub fn observe(&mut self, events: &[GameEvent], view: &GameView) -> Vec<&'static Achievement> {
        let mut won = vec![];
        let key = format!("{}/{}", view.code, view.seed);
        let over = matches!(view.room, RoomView::Over { .. });
        let ahead = view.players.iter().any(|p| p.id == view.me.id && view.me.story.chapter > self.story(p.class).chapter);
        // The next run in a room may even have the seed of the last one.
        if self.current.key != key || !over && !self.current.live || view.floor == 0 && self.current.fights_won > 0 {
            self.current = Tracker { key, act: view.act, loop_: view.loop_, forgotten: self.was_reset, ..Default::default() };
        }
        self.current.forgotten &= ahead;
        self.current.party |= view.players.len() > 1;
        self.current.custom = view.mode == Mode::Custom;
        self.current.live |= !over;
        self.discover(view);
        if !view.region.is_empty() && !self.seen.regions.contains(&view.region) {
            self.seen.regions.insert(view.region.clone());
        }

        let my_unit = match &view.room {
            RoomView::Combat { combat } => Some(combat.me),
            _ => self.current.unit,
        };
        self.current.unit = my_unit;
        let seen_now = match &view.room {
            RoomView::Combat { combat } => combat.allies.iter().find(|u| u.id == combat.me).map(|u| (view.floor, combat.turn, if u.alive { u.hp } else { 0 })),
            _ => None,
        };
        self.catch_up(seen_now);
        // Joined or resumed in the middle of a fight.
        if let RoomView::Combat { combat } = &view.room
            && !self.current.in_fight
        {
            self.current = Tracker {
                in_fight: true,
                tier: Some(combat.tier),
                hp_lost: i32::from(combat.turn > 1),
                cards_this_turn: 0,
                potions: 0,
                drawn_this_turn: 0,
                shinies: 0,
                duos: 0,
                downed: BTreeSet::new(),
                ..self.current.clone()
            };
        }
        if seen_now.is_some() {
            self.current.last_seen = seen_now;
        }
        for (i, e) in events.iter().enumerate() {
            if matches!(e, GameEvent::CombatWon) {
                self.fight_won(view, hp_at_last_blow(events, i, view, my_unit), &mut won);
            } else {
                self.event(e, view, my_unit, &mut won);
            }
        }
        if let RoomView::Combat { combat } = &view.room {
            self.current.tier = Some(combat.tier);
        }
        self.state(view, &mut won);
        if let RoomView::Over { victory, summary, .. } = &view.room {
            self.finish(*victory, summary, view, &mut won);
        }
        self.follow_story(view);
        for a in ACHIEVEMENTS {
            if a.goal.is_some_and(|(count, target)| count(self) >= target) {
                self.unlock(a.id, &mut won);
            }
        }
        won
    }

    /// Collect the pages of a chapter while it is told, and keep it once it is finished. Goes by the view, not by
    /// `StoryAdvanced`, so that a chapter finished while the line was down is not lost.
    fn follow_story(&mut self, view: &GameView) {
        let Some(class) = view.players.iter().find(|p| p.id == view.me.id).map(|p| p.class) else { return };
        let (telling, pages): (i32, &[String]) = match &view.room {
            RoomView::Event { chapter: Some(n), text, .. } => (*n, std::slice::from_ref(text)),
            RoomView::Over { ending: Some(e), .. } => (CHAPTERS, &e.pages),
            _ => (0, &[]),
        };
        let t = &mut self.current;
        if telling > 0 {
            if t.telling != telling {
                (t.telling, t.pages) = (telling, vec![]);
            }
            // Back at the first page: the chapter was left halfway, and is told again from the start.
            if telling < CHAPTERS && !t.pages.is_empty() && t.pages.first() == pages.first() {
                t.pages.truncate(1);
            }
            for p in pages.iter().filter(|p| !p.is_empty()) {
                if !t.pages.contains(p) {
                    t.pages.push(p.clone());
                }
            }
        }
        let (now, theirs) = (now(), &view.me.story);
        let chapter = theirs.chapter.min(CHAPTERS);
        if view.mode.shared() || self.current.forgotten || chapter <= self.story(class).chapter {
            return;
        }
        let (telling, pages) = (self.current.telling, std::mem::take(&mut self.current.pages));
        let was_morning = self.morning();
        let known = self.story(class).chapter;
        self.news.chapters.extend((known + 1..=chapter).map(|n| chapter_news(class, n)));
        let s = self.story_mut(class);
        for n in known + 1..=chapter {
            let pages = if n == telling { pages.clone() } else { vec![] };
            s.told.insert(n, Told { time: now, pages });
        }
        s.chapter = chapter;
        for f in &theirs.flags {
            if !s.flags.contains(f) {
                s.flags.push(f.clone());
            }
        }
        self.current.telling = 0;
        self.news.morning |= !was_morning && self.morning();
    }

    fn event(&mut self, e: &GameEvent, view: &GameView, my_unit: Option<UnitId>, won: &mut Vec<&'static Achievement>) {
        let me = view.me.id;
        match e {
            GameEvent::CombatStarted { tier, .. } => {
                let t = &mut self.current;
                (t.in_fight, t.tier, t.hp_lost, t.cards_this_turn, t.potions) = (true, Some(*tier), 0, 0, 0);
                (t.shinies, t.drawn_this_turn, t.duos) = (0, 0, 0);
                t.downed.clear();
            }
            GameEvent::TurnStarted { side, .. } if side == "players" => (self.current.cards_this_turn, self.current.drawn_this_turn) = (0, 0),
            GameEvent::CardsDrawn { player, cards } if *player == me => {
                self.current.drawn_this_turn += cards.len() as i32;
                if self.current.drawn_this_turn >= 15 {
                    self.unlock("draw_15", won);
                }
            }
            GameEvent::CardPlayed { player, card, .. } if *player == me => {
                self.current.shinies += i32::from(card.tags.iter().any(|t| t == "shiny"));
                if self.current.shinies >= 5 {
                    self.unlock("shiny_5", won);
                }
                self.current.duos += i32::from(card.duo.is_some());
                if self.current.duos >= 3 {
                    self.unlock("duo_3", won);
                }
                self.current.cards_this_turn += 1;
                if self.current.cards_this_turn >= 15 {
                    self.unlock("cards_15", won);
                }
            }
            GameEvent::Damage { from, to, amount, .. } => {
                if my_unit == Some(*to) {
                    self.current.hp_lost += amount.max(&0);
                } else if my_unit.is_some() && *from == my_unit {
                    if *amount >= 50 {
                        self.unlock("hit_50", won);
                    }
                    if *amount >= 100 {
                        self.unlock("hit_100", won);
                    }
                }
            }
            GameEvent::PotionUsed { player, .. } if *player == me => {
                self.current.potions += 1;
                if self.current.in_fight && self.current.potions >= 3 {
                    self.unlock("potions_3", won);
                }
            }
            GameEvent::CouncilDecided { winner } => {
                let mine = if let RoomView::Event { council: Some(c), .. } = &view.room { c.mine } else { None };
                if mine.is_some() && !self.current.custom {
                    self.lifetime.councils += 1;
                    if winner.is_some() && mine != *winner {
                        self.unlock("outvoted", won);
                    }
                }
            }
            GameEvent::PlayerDowned { player } => {
                self.current.downed.insert(*player);
            }
            GameEvent::PlayerRevived { player } if self.current.in_fight => {
                self.current.downed.remove(player);
            }
            _ => {}
        }
    }

    fn fight_won(&mut self, view: &GameView, hp: i32, won: &mut Vec<&'static Achievement>) {
        let t = self.current.clone();
        self.current.in_fight = false;
        self.current.fights_won += 1;
        self.unlock("first_fight", won);
        let party = view.players.len();
        if party >= 4 {
            self.unlock("full_party", won);
        }
        if t.tier == Some(Tier::Boss) && view.region == "trench" {
            self.unlock("trench_boss", won);
        }
        // The rest is for those still standing.
        if t.downed.contains(&view.me.id) {
            return;
        }
        if !t.downed.is_empty() {
            self.unlock("nobody_left", won);
            if t.downed.len() + 1 >= party {
                self.unlock("last_one_up", won);
            }
        }
        if t.hp_lost == 0 && t.tier == Some(Tier::Elite) {
            self.unlock("clean_elite", won);
        }
        if t.hp_lost == 0 && t.tier == Some(Tier::Boss) {
            self.unlock("clean_boss", won);
        }
        if (1..=3).contains(&hp) {
            self.unlock("close_call", won);
        }
    }

    /// Things that can be read straight off the current state.
    fn state(&mut self, view: &GameView, won: &mut Vec<&'static Achievement>) {
        for (act, id) in [(2, "act_2"), (3, "act_3"), (4, "act_4")] {
            // A friend's run joined half-way does not count as climbing there.
            if view.act >= act && self.current.act < act {
                self.unlock(id, won);
            }
        }
        for (n, id) in [(1, "loop_1"), (3, "loop_3"), (5, "loop_5")] {
            if view.loop_ >= n && self.current.loop_ < n {
                self.unlock(id, won);
            }
        }
        if view.loop_ > self.current.loop_ {
            if view.twists.iter().filter(|t| t.toll).map(|t| t.count).sum::<i32>() >= 5 {
                self.unlock("tolls_5", won);
            }
            // Now, not at the end: by then another run may have been in between, and this one looks like joined half-way.
            if let Some(class) = view.players.iter().find(|p| p.id == view.me.id && view.mode != Mode::Custom).map(|p| class_key(p.class)) {
                self.climbed(class, view.extinction, view.mode);
                let mut c = self.class(class);
                if view.mode == Mode::Endless && view.loop_ > c.best_loop {
                    self.current.loop_before.get_or_insert(c.best_loop);
                    c.best_loop = view.loop_;
                    self.classes.insert(class.into(), c);
                }
            }
        }
        if let Some(p) = view.players.iter().find(|p| p.id == view.me.id) {
            if p.relics.len() >= 20 {
                self.unlock("relics_20", won);
            }
            if p.gold >= 500 {
                self.unlock("rich", won);
            }
        }
        if let RoomView::Combat { combat } = &view.room {
            if let Some(u) = combat.allies.iter().find(|u| u.id == combat.me) {
                if u.block >= 60 {
                    self.unlock("block_60", won);
                }
                if stacks(u, "colony") >= 15 {
                    self.unlock("colony_15", won);
                }
                if stacks(u, "altitude") >= 10 {
                    self.unlock("altitude_10", won);
                }
                if stacks(u, "wool") >= 15 {
                    self.unlock("wool_15", won);
                }
                if stacks(u, "might") >= 12 {
                    self.unlock("might_12", won);
                }
            }
            if combat.enemies.iter().any(|u| stacks(u, "venom") >= 30) {
                self.unlock("venom_30", won);
            }
        }
    }

    /// The mountain was climbed to the top at this Extinction.
    fn climbed(&mut self, class: &str, extinction: i32, mode: Mode) {
        let mut c = self.class(class);
        c.best_win = c.best_win.max(extinction);
        let next = (extinction + 1).min(MAX_EXTINCTION);
        if !mode.shared() && next > c.max_extinction {
            self.current.extinction_before.get_or_insert(c.max_extinction);
            c.max_extinction = next;
        }
        self.classes.insert(class.into(), c);
    }

    fn discover(&mut self, v: &GameView) {
        fn add(set: &mut BTreeSet<String>, id: &str) {
            if !set.contains(id) {
                set.insert(id.into());
            }
        }
        let s = &mut self.seen;
        let option = |s: &mut Seen, o: &ChoiceOption| match o {
            ChoiceOption::Card { card } => add(&mut s.cards, &card.id),
            ChoiceOption::Relic { relic } => add(&mut s.relics, &relic.id),
            ChoiceOption::Potion { potion } => add(&mut s.potions, &potion.id),
            ChoiceOption::Text { .. } => {}
        };
        v.me.deck.iter().for_each(|c| add(&mut s.cards, &c.id));
        v.me.potions.iter().flatten().for_each(|p| add(&mut s.potions, &p.id));
        for r in v.players.iter().filter(|p| p.id == v.me.id).flat_map(|p| &p.relics) {
            add(&mut s.relics, &r.id);
        }
        v.me.choice.iter().flat_map(|c| &c.options).for_each(|o| option(s, o));
        match &v.room {
            RoomView::Combat { combat } => {
                combat.enemies.iter().for_each(|e| add(&mut s.enemies, &e.sprite));
                combat.hand.iter().for_each(|c| add(&mut s.cards, &c.id));
            }
            RoomView::Shop { items, .. } => items.iter().for_each(|i| option(s, &i.item)),
            RoomView::Event { id, .. } => add(&mut s.events, id),
            RoomView::Treasure { relic: Some(r), .. } => add(&mut s.relics, &r.id),
            RoomView::Rewards { rewards, .. } => {
                for r in rewards {
                    match r {
                        RewardView::Relic { relic } => add(&mut s.relics, &relic.id),
                        RewardView::Potion { potion } => add(&mut s.potions, &potion.id),
                        _ => {}
                    }
                }
            }
            _ => {}
        }
    }

    fn finish(&mut self, victory: bool, s: &RunSummary, view: &GameView, won: &mut Vec<&'static Achievement>) {
        let Some(mine) = s.players.iter().find(|p| p.id == view.me.id) else { return };
        let key = format!("{}/{}/{}/{}", view.code, s.seed, s.floors, mine.cards_played);
        // The week can be climbed again and again in one room, and lost in the same way.
        if !std::mem::take(&mut self.current.live) && (self.last_recorded == key || self.runs.iter().any(|r| r.key == key)) {
            return;
        }
        self.last_recorded = key.clone();
        self.news.run = true;
        self.current.in_fight = false;
        let party = s.players.len() > 1 || self.current.party;
        let class = class_key(mine.class).to_string();
        if victory && s.mode != Mode::Custom {
            self.climbed(&class, s.extinction, s.mode);
        }

        let me = view.players.iter().find(|p| p.id == view.me.id);
        let loadout = me.map(|p| p.loadout.clone()).unwrap_or_default();
        let best = Best { score: s.score, floors: s.floors, victory, class: class.clone(), time: now() };
        let mut c = self.class(&class);
        let before = c.total_score.unwrap_or(0);
        let after = before.saturating_add(s.bond_score.max(0));
        c.total_score = Some(after);
        self.last_bond = Some(BondGain { class: class.clone(), before, after });
        if s.mode == Mode::Custom {
            self.custom_run(best, s);
        } else {
            let l = &mut self.lifetime;
            l.runs += 1;
            l.wins += i32::from(victory);
            l.floors += s.floors;
            l.enemies += s.enemies_slain;
            l.elites += s.elites_slain;
            l.bosses += s.bosses_slain;
            l.damage += i64::from(mine.damage_dealt);
            l.block += i64::from(mine.block_gained);
            l.cards_played += i64::from(mine.cards_played);
            l.healing += i64::from(mine.healing);
            l.dailies += i32::from(s.daily);
            l.coop_runs += i32::from(party);
            l.coop_wins += i32::from(party && victory);

            c.runs += 1;
            c.best_score = c.best_score.max(s.score);
            c.best_floor = c.best_floor.max(s.floors);
            if victory {
                c.wins += 1;
                if self.endless.opened_by.is_none() {
                    let by = Opener { class: class.clone(), time: now(), score: s.score };
                    self.endless.opened_by = Some(by.clone());
                    self.news.endless = Some(by);
                }
            }
            if s.mode == Mode::Endless {
                self.endless.runs += 1;
                self.endless.best_score = self.endless.best_score.max(s.score);
            }
            let (more, higher) = (self.current.loop_before.take(), self.current.extinction_before.take());
            for (kind, value, before) in [("loop", c.best_loop, more), ("extinction", c.max_extinction, higher)] {
                if let Some(before) = before {
                    self.news.records.push(RecordNews { kind, class: class.clone(), value, before });
                }
            }
            if let Some(week) = tt_server::util::period_of_seed(&s.seed).filter(|_| s.mode == Mode::Weekly) {
                self.weekly_run(week, best, party);
            }
        }
        self.classes.insert(class.clone(), c);

        self.runs.insert(
            0,
            RunRecord {
                key,
                time: now(),
                class,
                victory,
                score: s.score,
                floors: s.floors,
                act: s.act,
                extinction: s.extinction,
                killed_by: s.killed_by.clone(),
                daily: s.daily,
                seed: s.seed.clone(),
                party: s.players.iter().map(|p| PartyMember { name: p.name.clone(), class: class_key(p.class).into() }).collect(),
                deck: mine.deck.iter().map(|c| DeckCard { id: c.id.clone(), upgrades: c.upgrades }).collect(),
                relics: mine.relics.iter().map(|r| r.id.clone()).collect(),
                damage_dealt: mine.damage_dealt,
                damage_taken: mine.damage_taken,
                block_gained: mine.block_gained,
                cards_played: mine.cards_played,
                healing: mine.healing,
                mode: s.mode,
                loop_: s.loop_,
                score_pct: s.score_pct,
                modifiers: s.modifiers.iter().map(|m| m.id.clone()).collect(),
                loadout: loadout.clone(),
                region: s.region.clone(),
            },
        );
        self.runs.truncate(RUNS_KEPT);

        if victory {
            self.unlock("dawn", won);
            self.unlock(["dino_win", "seal_win", "hyrax_win", "ptero_win", "mammoth_win"][mine.class as usize], won);
            if party {
                self.unlock("coop_win", won);
            }
            for (level, id) in [(1, "extinction_1"), (5, "extinction_5"), (10, "extinction_10"), (15, "extinction_15")] {
                if s.extinction >= level {
                    self.unlock(id, won);
                }
            }
            if s.region == "hollow_star" {
                self.unlock("hollow_star", won);
            }
            if s.endless {
                self.unlock("rest_here", won);
            }
            if content().loadouts.get(&loadout).is_some_and(|l| l.bond > 0) {
                self.unlock("loadout_win", won);
            }
            if mine.deck.len() <= 15 {
                self.unlock("small_deck", won);
            }
            if mine.deck.len() >= 40 {
                self.unlock("big_deck", won);
            }
        }
    }

    fn custom_run(&mut self, run: Best, s: &RunSummary) {
        let c = &mut self.custom;
        c.runs += 1;
        c.wins += i32::from(run.victory);
        c.best_loop = c.best_loop.max(s.loop_);
        let before = c.best.as_ref().map(|b| b.run.score);
        if before.is_none_or(|b| run.score > b) {
            if let Some(before) = before {
                self.news.records.push(RecordNews { kind: "custom", class: run.class.clone(), value: run.score, before });
            }
            c.best = Some(CustomBest { run, score_pct: s.score_pct, modifiers: s.modifiers.iter().map(|m| m.id.clone()).collect() });
        }
    }

    fn weekly_run(&mut self, week: &str, run: Best, party: bool) {
        if !self.weeks.contains_key(week) {
            self.lifetime.weeks += 1;
        }
        let w = self.weeks.entry(week.into()).or_default();
        w.attempts += 1;
        let (best, kind) = if party { (&mut w.best_party, "weekly_party") } else { (&mut w.best_solo, "weekly_solo") };
        let before = best.as_ref().map(|b| b.score);
        if before.is_none_or(|b| run.score > b) {
            if let Some(before) = before {
                self.news.records.push(RecordNews { kind, class: run.class.clone(), value: run.score, before });
            }
            *best = Some(run);
        }
        while self.weeks.len() > WEEKS_KEPT {
            self.weeks.pop_first();
        }
    }

    /// The Journal of a hero: for each chapter (number, name, summary, when it was finished, pages). Pages as they were read;
    /// those of a chapter finished while the line was down are looked up.
    pub fn journal(&self, class: Class) -> Vec<JournalEntry> {
        let Some(story) = content().story_of(class) else { return vec![] };
        let mine = self.story(class);
        (1..=CHAPTERS)
            .map(|n| {
                let done = n <= mine.chapter;
                let def = story.chapters.get(n as usize - 1);
                let told = mine.told.get(&n);
                let mut pages = told.map(|t| t.pages.clone()).unwrap_or_default();
                if done && pages.is_empty() {
                    pages = printed(story, n, &mine.flags);
                }
                let summary = def.filter(|_| done).map(|d| d.summary.clone()).unwrap_or_default();
                JournalEntry {
                    chapter: n,
                    name: def.map(|d| d.name.clone()).unwrap_or_default(),
                    summary,
                    done,
                    time: told.map_or(0, |t| t.time),
                    pages: if done { pages } else { vec![] },
                }
            })
            .collect()
    }
    /// Pages of the ending shared by all, whoever may see them.
    pub fn morning_pages(&self) -> Vec<String> {
        let flags: Vec<Id> = self.stories.values().flat_map(|s| s.flags.iter().cloned()).collect();
        content().stories.get("morning").map(|s| ending(s, &flags)).unwrap_or_default()
    }
}

#[derive(Clone, Debug, PartialEq, Serialize)]
pub struct JournalEntry {
    pub chapter: i32,
    pub name: String,
    pub summary: String,
    pub done: bool,
    pub time: u64,
    pub pages: Vec<String>,
}

fn ending(s: &StoryDef, flags: &[Id]) -> Vec<String> {
    s.ending.iter().map(|p| modes::flagged(&p.text, &p.if_flag, flags)).collect()
}
/// The text of a chapter as it stands in the content.
fn printed(s: &StoryDef, chapter: i32, flags: &[Id]) -> Vec<String> {
    if chapter == CHAPTERS {
        return ending(s, flags);
    }
    let event = content().events.values().find(|e| s.class.is_some_and(|c| e.story == Some((c, chapter))));
    event.map(|e| e.pages.iter().map(|p| modes::flagged(&p.text, &p.if_flag, flags)).collect()).unwrap_or_default()
}

fn chapter_news(class: Class, chapter: i32) -> ChapterNews {
    let story = content().story_of(class);
    let ending = chapter == CHAPTERS;
    ChapterNews {
        class: class_key(class).into(),
        chapter,
        name: story.and_then(|s| s.chapters.get(chapter as usize - 1)).map(|c| c.name.clone()).unwrap_or_default(),
        ending,
        title: story.filter(|_| ending).map(|s| s.title.clone()).unwrap_or_default(),
        keepsake: story.filter(|_| chapter == 4).and_then(|s| s.keepsake.clone()).unwrap_or_default(),
    }
}

// ------------------------------------------------------------------------ disk

/// The profile and the file it lives in.
pub struct ProfileFile {
    pub profile: Profile,
    path: PathBuf,
    saved: Option<Profile>,
}

impl ProfileFile {
    /// Never fails: a damaged file is set aside, the backup is tried, and whatever fields can be read are kept.
    pub fn open(path: PathBuf) -> ProfileFile {
        let backup = path.with_extension("json.bak");
        let mut profile = match read(&path) {
            Read::Good(p) => *p,
            Read::Missing => match read(&backup) {
                Read::Good(p) | Read::Partial(p) => *p,
                _ => Profile::default(),
            },
            damaged => {
                let _ = fs::copy(&path, path.with_extension("json.damaged"));
                match (read(&backup), damaged) {
                    (Read::Good(p), _) | (_, Read::Partial(p)) | (Read::Partial(p), _) => *p,
                    _ => Profile::default(),
                }
            }
        };
        profile.backfill();
        // One switch for everything until version 1.4. Now there is one for hosting and one for joining.
        if profile.settings.remove("online_relay_only") == Some(Value::Bool(true)) {
            for now in ["online_host_relay_only", "online_join_relay_only"] {
                profile.settings.insert(now.into(), true.into());
            }
        }
        // The marked codes of version 1.4.0 are none any more, so nothing leads to such a seat.
        let seat = profile.settings.get("seat").and_then(|s| s["url"].as_str()).and_then(crate::online::code_in);
        if seat.is_some_and(|code| crate::online::parse_code(code).is_err()) {
            profile.settings.remove("seat");
        }
        ProfileFile { profile, path, saved: None }
    }

    /// Write if anything changed since the last save.
    pub fn save(&mut self) -> std::io::Result<()> {
        if self.saved.as_ref() == Some(&self.profile) {
            return Ok(());
        }
        if let Some(d) = self.path.parent() {
            fs::create_dir_all(d)?;
        }
        // Only a file that reads back cleanly may replace the backup.
        if matches!(read(&self.path), Read::Good(_)) {
            let _ = fs::copy(&self.path, self.path.with_extension("json.bak"));
        }
        tt_server::write_atomic(&self.path, &serde_json::to_vec_pretty(&self.profile)?)?;
        self.saved = Some(self.profile.clone());
        Ok(())
    }
}

enum Read {
    Missing,
    Good(Box<Profile>),
    /// Some fields had to be dropped.
    Partial(Box<Profile>),
    Damaged,
}

fn read(path: &Path) -> Read {
    let bytes = match fs::read(path) {
        Ok(b) => b,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Read::Missing,
        Err(_) => return Read::Damaged,
    };
    if let Ok(p) = serde_json::from_slice(&bytes) {
        return Read::Good(p);
    }
    let Ok(Value::Object(fields)) = serde_json::from_slice(&bytes) else { return Read::Damaged };
    let mut good = Map::new();
    for (k, v) in fields {
        let one = Map::from_iter([(k.clone(), v.clone())]);
        if serde_json::from_value::<Profile>(Value::Object(one)).is_ok() {
            good.insert(k, v);
        }
    }
    serde_json::from_value(Value::Object(good)).map_or(Read::Damaged, |p| Read::Partial(Box::new(p)))
}

#[cfg(test)]
mod tests {
    use super::*;
    use tt_core::run::{Run, RunConfig};
    use tt_core::schema::Pool;

    #[test]
    fn survives_damage() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("sub/profile.json");
        let mut f = ProfileFile::open(path.clone());
        f.profile.name = "Pip".into();
        f.save().unwrap();
        f.profile.lifetime.runs = 3;
        f.save().unwrap();
        // One wrong field: the backup is used, being whole.
        fs::write(&path, r#"{"name":"Rexa","lifetime":"nonsense"}"#).unwrap();
        assert_eq!(ProfileFile::open(path.clone()).profile.name, "Pip");
        // Without a backup the rest of the fields survive.
        fs::remove_file(path.with_extension("json.bak")).unwrap();
        assert_eq!(ProfileFile::open(path.clone()).profile.name, "Rexa");
        // Garbage gives a fresh profile and keeps the evidence.
        fs::write(&path, [0xff, 0x00, b'{']).unwrap();
        let mut f = ProfileFile::open(path.clone());
        assert_eq!(f.profile, Profile::default());
        assert!(path.with_extension("json.damaged").exists());
        f.save().unwrap();
        assert!(matches!(read(&path), Read::Good(_)));
        // Unknown fields from a newer game are not an error.
        fs::write(&path, r#"{"name":"New","from_the_future":1}"#).unwrap();
        assert_eq!(ProfileFile::open(path).profile.name, "New");
    }

    #[test]
    fn who_always_hid_their_address_still_does() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("profile.json");
        let both = |f: &ProfileFile| ["online_host_relay_only", "online_join_relay_only", "online_relay_only"].map(|s| f.profile.settings.get(s).cloned());
        let yes = Some(Value::Bool(true));
        fs::write(&path, r#"{"settings":{"online_relay_only":true,"online_host_relay_only":false}}"#).unwrap();
        // Nothing was saved the first time: it is not lost.
        assert_eq!(both(&ProfileFile::open(path.clone())), [yes.clone(), yes.clone(), None]);
        let mut f = ProfileFile::open(path.clone());
        f.save().unwrap();
        // Changed since: it stays changed.
        f.profile.settings.insert("online_join_relay_only".into(), false.into());
        f.save().unwrap();
        assert_eq!(both(&ProfileFile::open(path.clone())), [yes.clone(), Some(Value::Bool(false)), None]);
        // The switch was off: whatever was chosen for hosting stays.
        fs::write(&path, r#"{"settings":{"online_relay_only":false,"online_host_relay_only":true}}"#).unwrap();
        assert_eq!(both(&ProfileFile::open(path)), [yes, None, None]);
    }

    #[test]
    fn a_seat_behind_a_marked_code_is_gone() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("profile.json");
        for (url, stays) in [("lilypad:R-7K3M-QX9D", false), ("lilypad:7K3M-QX9D", true), ("wss://play.example.com", true)] {
            fs::write(&path, format!(r#"{{"settings":{{"seat":{{"url":"{url}"}}}}}}"#)).unwrap();
            assert_eq!(ProfileFile::open(path.clone()).profile.settings.contains_key("seat"), stays, "{url}");
        }
    }

    #[test]
    fn achievements_are_well_formed() {
        let ids: BTreeSet<_> = ACHIEVEMENTS.iter().map(|a| a.id).collect();
        assert_eq!(ids.len(), ACHIEVEMENTS.len());
        assert!(ACHIEVEMENTS.len() >= 30);
    }

    fn view(room: RoomView, act: i32) -> GameView {
        let me = PlayerSummary {
            id: 7,
            name: "Pip".into(),
            class: Class::Hyrax,
            hp: 2,
            max_hp: 66,
            gold: 10,
            connected: true,
            ready: false,
            relics: vec![],
            potions: vec![],
            deck_size: 0,
            deck: vec![],
            loadout: String::new(),
            title: None,
            alt: false,
        };
        GameView {
            code: "ABCDE".into(),
            seed: "S".into(),
            act,
            act_name: String::new(),
            region: String::new(),
            floor: 1,
            extinction: 2,
            boss: String::new(),
            me: PlayerView { id: 7, deck: vec![], potions: vec![], choice: None, removal_cost: 0, story: StoryProgress::default() },
            players: vec![me],
            map: MapView { nodes: vec![], at: None, visited: vec![], options: vec![], votes: vec![] },
            room,
            twists: vec![],
            mode: Mode::Standard,
            endless: false,
            loop_: 0,
            score_pct: 100,
        }
    }

    #[test]
    fn a_run_is_recorded_once_and_unlocks_the_next_level() {
        let mut p = Profile::default();
        let ids = |v: Vec<&'static Achievement>| v.iter().map(|a| a.id).collect::<Vec<_>>();
        let start = [GameEvent::CombatStarted { encounter: "x".into(), tier: Tier::Boss }, GameEvent::CombatWon];
        assert_eq!(ids(p.observe(&start, &view(RoomView::Map, 1))), ["first_fight", "clean_boss", "close_call"]);
        assert_eq!(ids(p.observe(&[], &view(RoomView::Map, 2))), ["act_2"]);

        let mine = PlayerStats {
            id: 7,
            name: "Pip".into(),
            class: Class::Hyrax,
            damage_dealt: 9,
            damage_taken: 0,
            block_gained: 0,
            cards_played: 3,
            healing: 0,
            deck: vec![],
            relics: vec![],
        };
        let summary = RunSummary {
            score: 10,
            floors: 48,
            act: 4,
            enemies_slain: 30,
            elites_slain: 3,
            bosses_slain: 4,
            extinction: 2,
            killed_by: None,
            daily: false,
            seed: "S".into(),
            players: vec![mine],
            mode: Mode::Standard,
            endless: false,
            loop_: 0,
            region: String::new(),
            score_pct: 100,
            bond_score: 10,
            modifiers: vec![],
        };
        let over = view(RoomView::Over { victory: true, summary, ending: None }, 2);
        assert_eq!(ids(p.observe(&[], &over)), ["dawn", "hyrax_win", "extinction_1", "small_deck"]);
        assert!(p.observe(&[], &over).is_empty());
        assert_eq!((p.runs.len(), p.lifetime.enemies), (1, 30));
        assert_eq!((p.class("Hyrax").max_extinction, p.class("Hyrax").best_win), (3, 2));
        assert_eq!((p.class("Dino").max_extinction, p.class("Dino").best_win), (0, -1));
    }

    /// HP counts when the last enemy falls, not after the relics that heal at the end of a fight.
    #[test]
    fn a_close_call_survives_the_starter_relic() {
        fn set_hp(v: &mut Value, hp: i32) {
            match v {
                Value::Object(o) => {
                    if o.get("player") == Some(&1.into()) && o.contains_key("statuses") {
                        o.insert("hp".into(), hp.into());
                    }
                    o.values_mut().for_each(|v| set_hp(v, hp));
                }
                Value::Array(a) => a.iter_mut().for_each(|v| set_hp(v, hp)),
                _ => {}
            }
        }
        use rand::SeedableRng;
        let mut run = Run::new(RunConfig::new("ABCDE", "CLOSE", 0, Mode::Standard));
        run.add_player(1, "Rexa", Class::Dino);
        let mut rng = SeedableRng::seed_from_u64(1);
        let mut p = Profile::default();
        for _ in 0..2000 {
            let cmd = tt_core::bot::greedy(&run, 1, &mut rng);
            let fighting = matches!(run.view(1).room, RoomView::Combat { .. });
            let play = matches!(cmd, Command::PlayCard { .. });
            if fighting {
                let mut v = serde_json::to_value(&run).unwrap();
                set_hp(&mut v, if play { 2 } else { 60 });
                run = serde_json::from_value(v).unwrap();
            }
            let events = run.apply(1, cmd).unwrap();
            let view = run.view(1);
            let hp = view.players[0].hp;
            assert!(view.players[0].relics.iter().any(|r| r.id == "amber_heart"));
            let earned = p.observe(&events, &view).iter().any(|a| a.id == "close_call");
            if play && events.contains(&GameEvent::CombatWon) {
                assert!(earned && hp > 3, "won at 2 HP, healed to {hp}, earned: {earned}");
                return;
            }
            assert!(!earned, "won with plenty of HP");
        }
        panic!("no fight was won with a card");
    }

    fn over(seed: &str) -> GameView {
        let mine = PlayerStats {
            id: 7,
            name: "Pip".into(),
            class: Class::Hyrax,
            damage_dealt: 9,
            damage_taken: 0,
            block_gained: 0,
            cards_played: 3,
            healing: 0,
            deck: vec![],
            relics: vec![],
        };
        let summary = RunSummary {
            score: 10,
            floors: 8,
            act: 1,
            enemies_slain: 3,
            elites_slain: 0,
            bosses_slain: 0,
            extinction: 0,
            killed_by: None,
            daily: false,
            seed: seed.into(),
            players: vec![mine],
            mode: Mode::Standard,
            endless: false,
            loop_: 0,
            region: String::new(),
            score_pct: 100,
            bond_score: 10,
            modifiers: vec![],
        };
        GameView { seed: seed.into(), ..view(RoomView::Over { victory: false, summary, ending: None }, 1) }
    }

    #[test]
    fn a_run_seen_again_after_another_counts_once() {
        let mut p = Profile::default();
        for seed in ["A", "B", "A", "B"] {
            p.observe(&[], &over(seed));
        }
        assert_eq!((p.lifetime.runs, p.runs.len(), p.class("Hyrax").runs), (2, 2, 2));
        // A profile from before runs had keys still knows its latest one.
        p.runs.iter_mut().for_each(|r| r.key.clear());
        p.observe(&[], &over("B"));
        assert_eq!(p.lifetime.runs, 2);
    }

    fn fight(floor: i32, turn: i32, hp: i32, tier: Tier) -> GameView {
        let unit = UnitView {
            id: 1,
            name: "Pip".into(),
            sprite: "hyrax".into(),
            player: Some(7),
            hp,
            max_hp: 66,
            block: 0,
            alive: true,
            statuses: vec![],
            intent: None,
            ready: false,
            energy: 3,
            hand_size: 0,
        };
        let combat = CombatView {
            turn,
            side: "players".into(),
            tier,
            encounter: "x".into(),
            me: 1,
            energy: 3,
            max_energy: 3,
            hand: vec![],
            draw: vec![],
            discard: vec![],
            exhaust: vec![],
            allies: vec![unit],
            enemies: vec![],
        };
        GameView { floor, ..view(RoomView::Combat { combat: Box::new(combat) }, 1) }
    }

    #[test]
    fn a_fight_partly_missed_is_not_a_clean_one() {
        let start = |tier| [GameEvent::CombatStarted { encounter: "x".into(), tier }];
        // Away during an elite fight; then `back` is what the first view shows, and the fight is won.
        let after = |back: &GameView| {
            let mut p = Profile::default();
            p.observe(&start(Tier::Elite), &fight(5, 1, 40, Tier::Elite));
            p.missed_updates();
            p.observe(&[], back);
            p.observe(&[GameEvent::CombatWon], &view(RoomView::Map, 1));
            p.achievements.contains_key("clean_elite")
        };
        assert!(after(&fight(5, 1, 40, Tier::Elite)), "nothing was missed");
        assert!(!after(&fight(5, 2, 33, Tier::Elite)), "hurt while away");
        assert!(!after(&fight(5, 2, 40, Tier::Elite)), "a turn was missed");
        assert!(!after(&fight(6, 1, 40, Tier::Normal)), "another fight");
        assert!(after(&fight(7, 1, 40, Tier::Elite)), "another elite, from its beginning");
        assert!(!after(&view(RoomView::Map, 1)), "over without us");
    }

    fn scored(seed: &str, score: i32, class: Class) -> GameView {
        let mut v = over(seed);
        let RoomView::Over { summary, .. } = &mut v.room else { unreachable!() };
        (summary.score, summary.bond_score, summary.players[0].class) = (score, score, class);
        v.players[0].class = class;
        v
    }

    #[test]
    fn runs_from_before_the_bond_count_towards_it() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("profile.json");
        // As the first version of the game wrote it.
        let run = |class: &str, score: i32| serde_json::json!({ "class": class, "score": score });
        let old = serde_json::json!({
            "name": "Pip",
            "classes": { "Dino": { "runs": 3, "best_score": 300 }, "Seal": { "runs": 1, "best_score": 90 } },
            "runs": [run("Dino", 300), run("Dino", 120), run("Hyrax", 5)],
        });
        fs::write(&path, old.to_string()).unwrap();
        let mut f = ProfileFile::open(path.clone());
        let p = &mut f.profile;
        assert_eq!((p.bond("Dino"), p.bond("Seal"), p.bond("Ptero")), ((2, 420), (0, 90), (0, 0)));
        // Only once: what comes later is added.
        p.observe(&[], &scored("NEW", 30, Class::Dino));
        assert_eq!(p.bond("Dino").1, 450);
        f.save().unwrap();
        let f = ProfileFile::open(path);
        assert_eq!((f.profile.bond("Dino").1, f.profile.last_bond.clone().map(|g| (g.before, g.after))), (450, Some((420, 450))));
    }

    #[test]
    fn a_bond_grows_and_unlocks() {
        let mut p = Profile::default();
        let db = tt_core::content::content();
        let locked = db.cards.values().find(|c| c.pool == Pool::Ptero && c.unlock == 1).expect("a card of Bond 1");
        let neutral = db.cards.values().find(|c| c.pool == Pool::Neutral && c.unlock == 1).expect("a neutral card of Bond 1");
        assert!(!p.is_unlocked("cards", &locked.id, None) && !p.is_unlocked("cards", &neutral.id, None));
        assert!(p.is_unlocked("cards", "peck", None));
        p.observe(&[], &scored("A", bond::thresholds()[0] - 1, Class::Ptero));
        assert_eq!(p.bond("Ptero").0, 0);
        p.observe(&[], &scored("B", 1, Class::Ptero));
        assert_eq!((p.bond("Ptero").0, p.last_bond.as_ref().unwrap().class.as_str()), (1, "Ptero"));
        // The same run again gains nothing.
        p.observe(&[], &scored("B", 1, Class::Ptero));
        assert_eq!(p.bond("Ptero").1, bond::thresholds()[0]);
        assert!(p.is_unlocked("cards", &locked.id, None) && p.is_unlocked("cards", &neutral.id, None));
        assert!(!p.is_unlocked("cards", &neutral.id, Some(Class::Dino)), "neutral things go by the picker's class");
        p.observe(&[], &scored("C", 9999, Class::Ptero));
        assert!(p.achievements.contains_key("bond_5") && !p.achievements.contains_key("bond_all"));
        for (i, c) in tt_core::model::CLASSES.into_iter().enumerate() {
            p.observe(&[], &scored(&format!("D{i}"), 400, c));
        }
        assert!(p.achievements.contains_key("bond_all"));
    }

    #[test]
    fn feats_of_the_expansion() {
        let mut p = Profile::default();
        let shiny = tt_core::content::content().cards.values().find(|c| c.tags.iter().any(|t| t == "shiny")).expect("a shiny card");
        let shiny = tt_core::compendium::compendium().cards.into_iter().find(|c| c.base.id == shiny.id).unwrap().base;
        let play = |card: &CardView| GameEvent::CardPlayed { player: 7, unit: 1, card: Box::new(card.clone()), target: None };
        let at = |region: &str| GameView { region: region.into(), ..view(RoomView::Map, 1) };
        p.observe(&[GameEvent::CombatStarted { encounter: "x".into(), tier: Tier::Boss }], &at("trench"));
        p.observe(&vec![play(&shiny); 4], &at("trench"));
        assert!(!p.achievements.contains_key("shiny_5"));
        p.observe(&[play(&shiny), GameEvent::CardsDrawn { player: 7, cards: (0..14).collect() }], &at("trench"));
        assert!(p.achievements.contains_key("shiny_5") && !p.achievements.contains_key("draw_15"));
        p.observe(&[GameEvent::CardsDrawn { player: 7, cards: vec![1] }, GameEvent::CombatWon], &at("trench"));
        assert!(p.achievements.contains_key("draw_15") && p.achievements.contains_key("trench_boss"));
        for (_, id, _) in tt_core::model::REGIONS {
            assert!(!p.achievements.contains_key("regions"));
            p.observe(&[], &at(id));
        }
        assert!(p.achievements.contains_key("regions"));
    }

    /// "Beat the boss" asks for no more than that; "without losing HP" does.
    #[test]
    fn the_fallen_beat_the_boss_too() {
        let trench = GameView { region: "trench".into(), ..view(RoomView::Map, 2) };
        let mut p = Profile::default();
        p.observe(&[GameEvent::CombatStarted { encounter: "x".into(), tier: Tier::Boss }, GameEvent::PlayerDowned { player: 7 }], &trench);
        p.observe(&[GameEvent::CombatWon, GameEvent::PlayerRevived { player: 7 }], &trench);
        assert!(p.achievements.contains_key("trench_boss"));
        assert!(!p.achievements.contains_key("clean_boss") && !p.achievements.contains_key("close_call"));
    }

    #[test]
    fn counts_do_not_carry_over_to_a_fight_or_turn_joined_later() {
        let shiny = tt_core::content::content().cards.values().find(|c| c.tags.iter().any(|t| t == "shiny")).unwrap().id.clone();
        let card = tt_core::compendium::compendium().cards.into_iter().find(|c| c.base.id == shiny).unwrap().base;
        let play = GameEvent::CardPlayed { player: 7, unit: 1, card: Box::new(card), target: None };
        let draw = |n: u32| GameEvent::CardsDrawn { player: 7, cards: (0..n).collect() };
        // Four shinies and ten cards, then the line drops; `back` is where we find the others.
        let after = |back: &GameView| {
            let mut p = Profile::default();
            p.observe(&[GameEvent::CombatStarted { encounter: "x".into(), tier: Tier::Normal }], &fight(5, 1, 40, Tier::Normal));
            p.observe(&[play.clone(), play.clone(), play.clone(), play.clone(), draw(10)], &fight(5, 1, 40, Tier::Normal));
            p.missed_updates();
            p.observe(&[], back);
            p.observe(&[play.clone(), draw(5)], back);
            (p.achievements.contains_key("shiny_5"), p.achievements.contains_key("draw_15"))
        };
        assert_eq!(after(&fight(5, 1, 40, Tier::Normal)), (true, true), "nothing was missed");
        assert_eq!(after(&fight(5, 2, 40, Tier::Normal)), (true, false), "the same fight, another turn");
        assert_eq!(after(&fight(6, 1, 40, Tier::Normal)), (false, false), "another fight");
    }

    /// The end of a run in some mode.
    fn ended(seed: &str, mode: Mode, victory: bool, score: i32, loop_: i32) -> GameView {
        let mut v = scored(seed, score, Class::Hyrax);
        let RoomView::Over { summary, victory: won, .. } = &mut v.room else { unreachable!() };
        let summary_extinction = summary.extinction;
        (summary.mode, summary.loop_, summary.endless, *won) = (mode, loop_, mode == Mode::Endless, victory);
        (v.mode, v.loop_, v.extinction) = (mode, loop_, summary_extinction);
        v
    }

    #[test]
    fn custom_runs_only_count_for_the_bond() {
        let mut p = Profile::default();
        let mut v = ended("C1", Mode::Custom, true, 900, 2);
        let RoomView::Over { summary, .. } = &mut v.room else { unreachable!() };
        (summary.bond_score, summary.score_pct) = (450, 200);
        assert!(p.observe(&[GameEvent::CombatWon], &v).is_empty() && p.achievements.is_empty(), "no feats");
        assert_eq!((p.lifetime.runs, p.class("Hyrax").runs, p.class("Hyrax").wins, p.class("Hyrax").max_extinction, p.runs.len()), (0, 0, 0, 0, 1));
        assert_eq!((p.bond("Hyrax").1, p.last_bond.as_ref().unwrap().after), (450, 450));
        assert!(p.endless.opened_by.is_none() && p.class("Hyrax").best_loop == 0);
        assert_eq!((p.custom.runs, p.custom.wins, p.custom.best_loop, p.custom.best.as_ref().unwrap().run.score), (1, 1, 2, 900));
        assert!(p.news.records.is_empty(), "nothing to beat yet");
        p.observe(&[], &ended("C2", Mode::Custom, false, 1000, 0));
        assert_eq!(p.news.records, [RecordNews { kind: "custom", class: "Hyrax".into(), value: 1000, before: 900 }]);
    }

    #[test]
    fn weeks_keep_the_best_and_only_so_many() {
        let mut p = Profile::default();
        for (i, score) in [50, 80, 60].into_iter().enumerate() {
            let mut v = ended("WEEKLY-2026-W52", Mode::Weekly, false, score, 0);
            v.code = format!("ROOM{i}");
            p.observe(&[], &v);
        }
        let w = &p.weeks["2026-W52"];
        assert_eq!((w.attempts, w.best_solo.as_ref().unwrap().score, w.best_party.is_none(), p.lifetime.weeks), (3, 80, true, 1));
        assert_eq!(p.news.records, [RecordNews { kind: "weekly_solo", class: "Hyrax".into(), value: 80, before: 50 }]);
        for _ in 0..2 {
            let end = ended("WEEKLY-2026-W51", Mode::Weekly, false, 5, 0);
            p.observe(&[], &GameView { room: RoomView::Map, ..end.clone() });
            p.observe(&[], &end);
            p.observe(&[], &end);
        }
        assert_eq!(p.weeks.remove("2026-W51").unwrap().attempts, 2, "lost twice in the same way");
        p.lifetime.weeks = 1;
        assert!(p.achievements.contains_key("weekly") && !p.achievements.contains_key("weekly_5"));
        for w in 1..=30 {
            p.observe(&[], &ended(&format!("WEEKLY-2027-W{w:02}"), Mode::Weekly, false, 1, 0));
        }
        assert_eq!((p.weeks.len(), p.weeks.first_key_value().unwrap().0.as_str(), p.lifetime.weeks), (WEEKS_KEPT, "2027-W05", 31));
        assert!(p.achievements.contains_key("weekly_5"));
    }

    #[test]
    fn a_victory_opens_endless_and_loops_are_remembered() {
        let mut p = Profile::default();
        p.observe(&[], &ended("A", Mode::Standard, false, 10, 0));
        assert!(p.endless.opened_by.is_none());
        p.observe(&[], &ended("B", Mode::Daily, true, 20, 0));
        assert_eq!(std::mem::take(&mut p.news).endless.map(|o| (o.class, o.score)), Some(("Hyrax".into(), 20)));
        p.observe(&[], &ended("C", Mode::Standard, true, 30, 0));
        assert!(p.news.endless.is_none() && p.endless.opened_by.as_ref().unwrap().score == 20);
        // Falling in loop 2 is no victory, but the mountain has been climbed.
        let mut p = Profile::default();
        p.observe(&[], &GameView { mode: Mode::Endless, seed: "E".into(), ..view(RoomView::Map, 1) });
        p.observe(&[], &ended("E", Mode::Endless, false, 400, 2));
        assert_eq!((p.class("Hyrax").best_loop, p.class("Hyrax").wins, p.class("Hyrax").max_extinction, p.best_loop()), (2, 0, 1, 2));
        assert!(p.achievements.contains_key("loop_1") && !p.achievements.contains_key("loop_3") && !p.achievements.contains_key("rest_here"));
        assert_eq!(records(&mut p), [("loop", 2, 0), ("extinction", 1, 0)]);
        p.observe(&[], &ended("F", Mode::Endless, true, 100, 0));
        assert!(p.achievements.contains_key("rest_here"));
        assert_eq!((p.endless.runs, p.endless.best_score, p.class("Hyrax").best_loop), (2, 400, 2));
    }

    #[test]
    fn profiles_of_an_older_game_know_what_opened_endless() {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("profile.json");
        let open = |v: Value| {
            fs::write(&path, v.to_string()).unwrap();
            assert!(matches!(read(&path), Read::Good(_)));
            ProfileFile::open(path.clone()).profile
        };
        let run = |time: u64, victory: bool, daily: bool| serde_json::json!({ "class": "Seal", "time": time, "victory": victory, "daily": daily, "score": 7 });
        let p = open(serde_json::json!({ "runs": [run(5, true, false), run(4, true, true), run(3, false, false)] }));
        assert_eq!((p.endless.opened_by.unwrap().time, p.runs[1].mode, p.runs[0].mode), (4, Mode::Daily, Mode::Standard));
        let p = open(serde_json::json!({ "classes": { "Dino": { "wins": 1, "best_score": 9 } } }));
        assert_eq!(p.endless.opened_by.map(|o| (o.class, o.score)), Some(("Dino".into(), 9)));
        assert!(open(serde_json::json!({ "classes": { "Dino": { "runs": 4 } } })).endless.opened_by.is_none());
    }

    #[test]
    fn a_story_is_kept_with_its_pages() {
        let mut p = Profile::default();
        let at = |chapter: i32, text: &str, done: i32, flags: &[&str]| {
            let event = RoomView::Event {
                id: "x".into(),
                name: String::new(),
                art: String::new(),
                text: text.into(),
                options: vec![],
                done: false,
                chapter: Some(chapter),
                council: None,
            };
            let mut v = view(event, 1);
            v.me.story = StoryProgress { chapter: done, flags: flags.iter().map(|f| f.to_string()).collect(), ..Default::default() };
            v
        };
        p.observe(&[], &at(1, "One.", 0, &[]));
        p.observe(&[], &at(1, "One.", 0, &[]));
        assert_eq!(p.story(Class::Hyrax).chapter, 0, "not before it is finished");
        p.observe(&[], &at(1, "Two.", 1, &["kind"]));
        let s = p.story(Class::Hyrax);
        assert_eq!((s.chapter, s.flags, s.told[&1].pages.clone()), (1, vec!["kind".to_string()], vec!["One.".to_string(), "Two.".to_string()]));
        assert_eq!(p.news.chapters.len(), 1);
        assert!(p.achievements.contains_key("story_1"));
        // Left halfway, then told from the start with another choice.
        let mut again = Profile::default();
        for (text, done) in [("One.", 0), ("Roar.", 0), ("One.", 0), ("Hello.", 0), ("Bye.", 1)] {
            again.observe(&[], &at(1, text, done, &[]));
        }
        assert_eq!(again.story(Class::Hyrax).told[&1].pages, ["One.", "Hello.", "Bye."]);
        // Somebody else's progress, or an older save of mine, takes nothing away.
        p.observe(&[], &at(1, "One.", 0, &[]));
        assert_eq!((p.story(Class::Hyrax).chapter, p.climber(Class::Hyrax).story.flags), (1, vec!["kind".to_string()]));
        // Two chapters went by while the line was down.
        let mut away = view(RoomView::Map, 1);
        away.me.story = StoryProgress { chapter: 3, flags: vec!["kind".into(), "sad".into()], ..Default::default() };
        p.news = News::default();
        p.observe(&[], &away);
        assert_eq!(p.news.chapters.iter().map(|c| c.chapter).collect::<Vec<_>>(), [2, 3]);
        assert!(!p.climber(Class::Hyrax).story.alt);
        // The ending.
        let mut end = ended("END", Mode::Standard, true, 10, 0);
        let RoomView::Over { ending, .. } = &mut end.room else { unreachable!() };
        *ending = Some(EndingView { id: "hyrax".into(), name: String::new(), title: "T".into(), pages: vec!["Last.".into()] });
        end.me.story.chapter = 5;
        p.observe(&[], &end);
        assert_eq!(p.story(Class::Hyrax).told[&5].pages, ["Last."]);
        assert!(p.news.chapters.last().unwrap().ending && !p.news.morning && p.achievements.contains_key("story_end"));
        for c in tt_core::model::CLASSES {
            assert!(!p.morning() || c == Class::Mammoth);
            let mut v = GameView { seed: format!("S{c:?}"), ..view(RoomView::Map, 1) };
            (v.players[0].class, v.me.story.chapter) = (c, 99);
            p.observe(&[], &v);
        }
        assert!(p.news.morning && p.morning() && p.achievements.contains_key("morning"));
        assert_eq!(p.climber(Class::Dino).story.chapter, 5);
        // It survives the disk.
        let dir = tempfile::tempdir().unwrap();
        let mut f = ProfileFile::open(dir.path().join("p.json"));
        f.profile = p.clone();
        f.save().unwrap();
        let back = ProfileFile::open(dir.path().join("p.json")).profile;
        assert_eq!((back.stories, back.runs, back.weeks), (p.stories, p.runs, p.weeks));
    }

    #[test]
    fn a_shared_climb_tells_nothing_about_the_story() {
        let mut p = Profile::default();
        let mut v = GameView { mode: Mode::Weekly, ..view(RoomView::Map, 1) };
        v.me.story.chapter = 3;
        p.observe(&[], &v);
        assert_eq!(p.story(Class::Hyrax).chapter, 0);
    }

    #[test]
    fn loadouts_follow_the_bond() {
        let mut p = Profile::default();
        for class in tt_core::model::CLASSES {
            let key = class_key(class);
            let all = content().loadouts_of(class);
            let classic = all[0].id.clone();
            assert_eq!(p.loadout(class).unwrap().id, classic);
            for l in &all[1..] {
                assert!(!p.set_loadout(class, &l.id), "{} is locked", l.id);
            }
            p.classes.insert(key.into(), ClassStats { total_score: Some(99_999), ..p.class(key) });
            for l in &all {
                assert!(p.set_loadout(class, &l.id));
                assert_eq!(p.climber(class).loadout, l.id);
            }
            assert!(!p.set_loadout(class, "nope"));
        }
    }

    #[test]
    fn councils_and_duets() {
        let mut p = Profile::default();
        let council = |mine: Option<u32>, mode: Mode| {
            let c = CouncilView { kind: "vote".into(), voted: vec![7], mine, reveal: vec![], winner: Some(1) };
            let event = RoomView::Event {
                id: "x".into(),
                name: String::new(),
                art: String::new(),
                text: String::new(),
                options: vec![],
                done: true,
                chapter: None,
                council: Some(c),
            };
            GameView { mode, ..view(event, 1) }
        };
        let decided = [GameEvent::CouncilDecided { winner: Some(1) }];
        p.observe(&decided, &council(Some(0), Mode::Custom));
        p.observe(&decided, &council(None, Mode::Standard));
        assert_eq!((p.lifetime.councils, p.achievements.len()), (0, 0));
        p.observe(&decided, &council(Some(1), Mode::Standard));
        assert!(!p.achievements.contains_key("outvoted"));
        p.observe(&decided, &council(Some(0), Mode::Standard));
        assert!(p.achievements.contains_key("outvoted") && p.lifetime.councils == 2);

        let mut card = tt_core::compendium::compendium().cards.into_iter().next().unwrap().base;
        card.duo = Some(Class::Seal);
        let play = GameEvent::CardPlayed { player: 7, unit: 1, card: Box::new(card), target: None };
        p.observe(&[GameEvent::CombatStarted { encounter: "x".into(), tier: Tier::Normal }], &fight(5, 1, 40, Tier::Normal));
        p.observe(&vec![play.clone(); 2], &fight(5, 1, 40, Tier::Normal));
        assert!(!p.achievements.contains_key("duo_3"));
        p.observe(&[play], &fight(5, 1, 40, Tier::Normal));
        assert!(p.achievements.contains_key("duo_3"));
    }

    #[test]
    fn the_journal_tells_what_is_over_and_no_more() {
        let mut p = Profile::default();
        assert!(p.morning_pages().iter().all(|t| !t.is_empty()) && !p.morning_pages().is_empty());
        for class in tt_core::model::CLASSES {
            p.story_mut(class).chapter = 3;
            // Read in the game; the others were finished while the line was down.
            p.story_mut(class).told.insert(2, Told { time: 9, pages: vec!["As read.".into()] });
            let j = p.journal(class);
            assert_eq!(j.iter().map(|e| (e.chapter, e.done)).collect::<Vec<_>>(), [(1, true), (2, true), (3, true), (4, false), (5, false)]);
            assert_eq!((j[1].time, j[1].pages.clone()), (9, vec!["As read.".to_string()]));
            for e in j {
                assert!(!e.name.is_empty());
                assert_eq!((e.summary.is_empty(), e.pages.is_empty()), (!e.done, !e.done), "{class:?} {}", e.chapter);
            }
            p.story_mut(class).chapter = CHAPTERS;
            assert!(!p.journal(class)[4].pages.is_empty(), "{class:?} has an ending");
            assert!(!chapter_news(class, 4).keepsake.is_empty() && !chapter_news(class, 5).title.is_empty());
        }
    }

    /// A run under way in a mode, in this loop.
    fn climbing(seed: &str, mode: Mode, loop_: i32, extinction: i32) -> GameView {
        GameView { seed: seed.into(), mode, loop_, extinction, floor: 1 + loop_ * 50, ..view(RoomView::Map, 1) }
    }
    fn ended_at(extinction: i32, mut v: GameView) -> GameView {
        let RoomView::Over { summary, .. } = &mut v.room else { unreachable!() };
        (summary.extinction, v.extinction) = (extinction, extinction);
        v
    }
    fn records(p: &mut Profile) -> Vec<(&'static str, i32, i32)> {
        std::mem::take(&mut p.news).records.into_iter().map(|r| (r.kind, r.value, r.before)).collect()
    }

    #[test]
    fn joining_far_up_is_no_climb() {
        let mut p = Profile::default();
        let tolls = |mut v: GameView| {
            let id = content().modifiers.values().find(|m| m.toll).unwrap().id.clone();
            v.twists = modes::twist_views(content(), &vec![id; 5]);
            assert_eq!(v.twists.iter().map(|t| t.count).sum::<i32>(), 5);
            v
        };
        p.observe(&[], &tolls(climbing("A", Mode::Endless, 5, 14)));
        p.observe(&[], &ended_at(14, ended("A", Mode::Endless, false, 400, 5)));
        let c = p.class("Hyrax");
        assert_eq!((c.max_extinction, c.best_win, c.best_loop, c.runs), (0, -1, 0, 1));
        assert!(!p.achievements.contains_key("tolls_5"));
        assert_eq!(records(&mut p), []);

        // Climbed there, then another run, then back: what was earned stays earned.
        p.observe(&[], &climbing("B", Mode::Endless, 0, 2));
        p.observe(&[], &tolls(climbing("B", Mode::Endless, 1, 2)));
        assert!(p.achievements.contains_key("tolls_5"));
        p.observe(&[], &climbing("C", Mode::Standard, 0, 0));
        p.observe(&[], &climbing("B", Mode::Endless, 1, 2));
        p.observe(&[], &ended_at(2, ended("B", Mode::Endless, false, 400, 1)));
        let c = p.class("Hyrax");
        assert_eq!((c.max_extinction, c.best_win, c.best_loop), (3, 2, 1));
    }

    #[test]
    fn a_new_extinction_is_news_once() {
        let mut p = Profile::default();
        let win = |seed: &str, mode, extinction| ended_at(extinction, ended(seed, mode, true, 100, 0));
        p.observe(&[], &win("A", Mode::Standard, 2));
        assert_eq!(records(&mut p), [("extinction", 3, 0)]);
        p.observe(&[], &win("B", Mode::Standard, 2));
        p.observe(&[], &win("C", Mode::Custom, 9));
        p.observe(&[], &win("WEEKLY-2026-W52", Mode::Weekly, 9));
        assert_eq!((records(&mut p), p.class("Hyrax").max_extinction), (vec![], 3));
        // Earned on the way, told at the end, along with the loops.
        p.observe(&[], &climbing("D", Mode::Endless, 0, 3));
        p.observe(&[], &climbing("D", Mode::Endless, 1, 3));
        assert_eq!((records(&mut p), p.class("Hyrax").max_extinction), (vec![], 4));
        p.observe(&[], &climbing("D", Mode::Endless, 2, 3));
        p.observe(&[], &ended_at(3, ended("D", Mode::Endless, false, 100, 2)));
        assert_eq!(records(&mut p), [("loop", 2, 0), ("extinction", 4, 3)]);
        // At the top there is nothing more to unlock.
        p.observe(&[], &win("E", Mode::Standard, 15));
        assert_eq!(records(&mut p), [("extinction", 15, 4)]);
        p.observe(&[], &win("F", Mode::Standard, 15));
        assert_eq!(records(&mut p), []);
    }

    #[test]
    fn a_reset_forgets_the_story_a_run_still_knows() {
        let told = |seed: &str, chapter: i32| {
            let mut v = climbing(seed, Mode::Standard, 0, 0);
            v.me.story.chapter = chapter;
            v
        };
        let mut p = Profile { name: "Pip".into(), ..Default::default() };
        p.observe(&[], &told("A", 4));
        assert_eq!(p.story(Class::Hyrax).chapter, 4, "one missed is made up for");
        p.reset();
        p.news = News::default();
        assert_eq!(p.name, "Pip");
        p.observe(&[], &told("A", 4));
        p.observe(&[], &told("A", 5));
        assert!(p.stories.is_empty() && p.news.chapters.is_empty() && !p.achievements.contains_key("story_1"));
        // The next run starts from the beginning and counts.
        p.observe(&[], &told("B", 0));
        p.observe(&[], &told("B", 1));
        assert_eq!((p.story(Class::Hyrax).chapter, p.news.chapters.len()), (1, 1));
    }

    #[test]
    fn a_helper_who_left_makes_it_a_partys_climb() {
        let mut p = Profile::default();
        let seed = "WEEKLY-2026-W52";
        let alone = climbing(seed, Mode::Weekly, 0, 0);
        let mut two = alone.clone();
        two.players.push(PlayerSummary { id: 8, ..two.players[0].clone() });
        for v in [&alone, &two, &alone, &ended(seed, Mode::Weekly, true, 90, 0)] {
            p.observe(&[], v);
        }
        let w = &p.weeks["2026-W52"];
        assert_eq!((w.best_party.as_ref().map(|b| b.score), w.best_solo.is_none(), p.lifetime.coop_wins), (Some(90), true, 1));
        // Again in the same room, really alone.
        p.observe(&[], &GameView { floor: 0, ..alone });
        p.observe(&[], &ended(seed, Mode::Weekly, false, 70, 0));
        let w = &p.weeks["2026-W52"];
        assert_eq!((w.best_party.as_ref().unwrap().score, w.best_solo.as_ref().map(|b| b.score)), (90, Some(70)));
    }
}
