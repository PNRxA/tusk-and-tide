//! Combat state and turn flow. `exec` resolves effects, `calc` does the maths, `ai` picks moves.
//!
//! Effects run on small serialisable stacks (`Task`). When a player has to pick cards half-way, only
//! that player's stack is parked in `Fighter::pending`; everybody else keeps playing.
use crate::{content::Content, model::*, protocol::*, schema::*, tune};
use rand::{Rng, seq::SliceRandom};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, VecDeque};

mod ai;
mod calc;
mod exec;
pub use calc::{Ctx, CtxKind, Look, scale};
pub use exec::{Ask, Op, PickAct, Swing, Task};

pub const MAX_ENEMIES: usize = 6;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Side {
    Players,
    /// Turn-end hooks of players are running; waits for picks.
    Ending,
    Enemies,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct StatusInst {
    pub id: Id,
    pub n: i32,
    /// Gained during the enemy turn: skips one late decay.
    #[serde(default)] pub fresh: bool,
    #[serde(default)] pub hooks: Vec<HookState>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Unit {
    pub id: UnitId,
    pub name: String,
    pub sprite: String,
    pub player: Option<PlayerId>,
    pub hp: i32,
    pub max_hp: i32,
    pub block: i32,
    pub alive: bool,
    pub statuses: Vec<StatusInst>,
    /// "Once per turn" and "once per fight" marks of statuses that are gone, in case they come back.
    #[serde(default, skip_serializing_if = "Vec::is_empty")] pub spent: Vec<(Id, Vec<HookState>)>,
    /// HP lost so far this fight.
    pub hp_lost: i32,
    /// Times Chill stunned this unit (elites and bosses harden each time).
    pub freezes: i32,
    // --- enemies
    pub hooks: Vec<HookState>,
    pub next: Option<Id>,
    /// `next` is a phase transition and must not be replaced.
    pub forced: bool,
    pub phase: usize,
    /// Sprite of the current phase, when it is not the usual one.
    #[serde(default)]
    pub form: Option<Id>,
    pub cursors: BTreeMap<String, usize>,
    pub last: Vec<Id>,
    pub stolen: Vec<(PlayerId, i32)>,
    #[serde(default)] pub loot: Vec<(PlayerId, Card)>,
}
impl Unit {
    pub fn status(&self, id: &str) -> i32 { self.statuses.iter().find(|s| s.id == id).map_or(0, |s| s.n) }
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Pending { pub ask: Ask, pub task: Task, /** tells one question from the next */ #[serde(default)] pub id: u32 }

/// A player's side of a fight.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Fighter {
    pub player: PlayerId,
    pub unit: UnitId,
    /// Joined mid-fight and has not started a turn yet.
    pub fresh: bool,
    pub energy: i32,
    pub hand: Vec<Card>,
    /// Top of the pile is the end.
    pub draw: Vec<Card>,
    pub discard: Vec<Card>,
    pub exhaust: Vec<Card>,
    /// Cards being played right now.
    pub limbo: Vec<Card>,
    pub ready: bool,
    /// An effect ended this turn; it cannot be taken back.
    pub ended: bool,
    pub played: i32,
    pub attacks: i32,
    #[serde(default)] pub skills: i32,
    /// Cards drawn (beyond the opening hand) and discarded by effects this turn.
    #[serde(default)] pub drawn: i32,
    #[serde(default)] pub dropped: i32,
    /// Cards played this turn and last turn, as they were then. Repeats of last turn's cards do not count.
    #[serde(default)] pub plays: Vec<Card>,
    #[serde(default)] pub before: Vec<Card>,
    /// The X each of them was played with.
    #[serde(default)] pub xs: Vec<i32>,
    #[serde(default)] pub before_xs: Vec<i32>,
    pub echo: Vec<(i32, CardFilter)>,
    pub pending: Option<Pending>,
    pub queue: VecDeque<Task>,
}
impl Fighter {
    pub fn pile(&self, p: Pile) -> &Vec<Card> { match p { Pile::Hand => &self.hand, Pile::Draw => &self.draw, Pile::Discard => &self.discard, Pile::Exhaust => &self.exhaust } }
    pub fn pile_mut(&mut self, p: Pile) -> &mut Vec<Card> { match p { Pile::Hand => &mut self.hand, Pile::Draw => &mut self.draw, Pile::Discard => &mut self.discard, Pile::Exhaust => &mut self.exhaust } }
    pub fn card_mut(&mut self, uid: CardUid) -> Option<&mut Card> {
        [&mut self.limbo, &mut self.hand, &mut self.draw, &mut self.discard, &mut self.exhaust].into_iter().flat_map(|p| p.iter_mut()).find(|c| c.uid == uid)
    }
    pub fn card(&self, uid: CardUid) -> Option<&Card> {
        [&self.limbo, &self.hand, &self.draw, &self.discard, &self.exhaust].into_iter().flat_map(|p| p.iter()).find(|c| c.uid == uid)
    }
    pub fn busy(&self) -> bool { self.pending.is_some() || !self.queue.is_empty() }
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Combat {
    pub encounter: Id,
    pub tier: Tier,
    pub turn: i32,
    pub side: Side,
    pub units: Vec<Unit>,
    pub fighters: Vec<Fighter>,
    pub next_unit: UnitId,
    /// Party size when the fight started.
    pub party: i32,
    pub hp_pct: i32,
    pub enemy_damage_pct: i32,
    /// Enemies killed, for the run summary.
    pub slain: i32,
    pub killed_by: Option<String>,
    pub rng: Rand,
    /// Fighters who gave up their seat during this fight, and who took such a seat since:
    /// they sit the fight out, or leaving and coming back would be a free revival.
    #[serde(default)] pub departed: u32,
    #[serde(default)] pub held: Vec<PlayerId>,
    /// Time passes although nobody present can act: play one more round.
    #[serde(default)] pub nudged: bool,
    /// Later loops: enemy attacks that hit more than once hit this much more often.
    #[serde(default)] pub extra_hits: i32,
    /// Statuses every hero starts with, and (turn, Might): from then on enemies grow stronger each turn.
    #[serde(default)] pub hero_start: Vec<(Id, i32)>,
    #[serde(default)] pub restless: Vec<(i32, i32)>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Outcome { Ongoing, Won, Lost }

/// How hard the enemies of this fight are.
pub struct Setup { pub hp_pct: i32, pub damage_pct: i32, pub extra_hits: i32, pub start: Vec<(Id, i32)>, pub hero_start: Vec<(Id, i32)>, pub restless: Vec<(i32, i32)> }

/// Mutable access to a fight plus the bits of the run it touches.
pub struct Fight<'a> {
    pub c: &'a mut Combat,
    pub players: &'a mut Vec<Player>,
    pub db: &'static Content,
    pub ev: &'a mut Vec<GameEvent>,
    pub uid: &'a mut CardUid,
    /// Hook frames produced by the effect being resolved.
    pub fired: Vec<Op>,
    /// Ops run so far in this command: the runaway guard.
    pub steps: u32,
    /// Hook nesting of the frame being resolved.
    pub depth: u8,
    /// Status whose hook is being resolved, to name what killed someone.
    pub via: Option<Id>,
    /// Is a hook being resolved?
    pub reacting: bool,
    /// The enemy whose turn it is, and the debuffs it was given in answer to its own move.
    pub acting: Option<UnitId>,
    pub spared: Vec<(Id, i32)>,
    /// Skip drawing up what is only for show.
    pub quiet: bool,
}

impl Combat {
    pub fn new(def: &EncounterDef, rng: Rand, party: i32) -> Combat {
        Combat {
            encounter: def.id.clone(), tier: def.tier, turn: 0, side: Side::Players, units: vec![], fighters: vec![], next_unit: 1, party: party.max(1),
            hp_pct: 100, enemy_damage_pct: 0, slain: 0, killed_by: None, rng, departed: 0, held: vec![], nudged: false, extra_hits: 0, hero_start: vec![], restless: vec![],
        }
    }
    pub fn fighter(&self, p: PlayerId) -> Option<&Fighter> { self.fighters.iter().find(|f| f.player == p) }
    pub fn unit(&self, id: UnitId) -> Option<&Unit> { self.units.iter().find(|u| u.id == id) }
    pub fn alive(&self, id: UnitId) -> bool { self.unit(id).is_some_and(|u| u.alive) }
    /// Living enemies, in order.
    pub fn foes(&self) -> Vec<UnitId> { self.units.iter().filter(|u| u.alive && u.player.is_none()).map(|u| u.id).collect() }
}

/// Who takes part, and who the fight waits for.
impl Look<'_> {
    /// Took the seat of someone who left this fight. Once nobody of the old party is left, all is forgiven.
    pub(crate) fn sits_out(self, p: PlayerId) -> bool { self.c.held.contains(&p) && !self.c.fighters.is_empty() }

    /// Connected newcomers still choosing their catch-up cards.
    fn choosing(self) -> Vec<PlayerId> {
        self.players.iter().filter(|p| p.connected && p.catching_up && !self.sits_out(p.id) && self.c.fighter(p.id).is_none()).map(|p| p.id).collect()
    }

    /// Connected players the fight waits for.
    pub fn holdups(self) -> Vec<PlayerId> {
        if self.c.side == Side::Enemies { return vec![]; }
        let here: Vec<&Fighter> = self.c.fighters.iter().filter(|f| self.c.alive(f.unit) && self.player(f.player).is_some_and(|p| p.connected)).collect();
        if here.is_empty() { return self.choosing(); }
        here.into_iter().filter(|f| f.busy() || (self.c.side == Side::Players && !f.ready)).map(|f| f.player).collect()
    }
}

impl Fight<'_> {
    pub fn look(&self) -> Look<'_> { Look { c: self.c, players: self.players, db: self.db } }
    pub fn unit(&mut self, id: UnitId) -> Option<&mut Unit> { self.c.units.iter_mut().find(|u| u.id == id) }
    pub fn fighter(&mut self, p: PlayerId) -> Option<&mut Fighter> { self.c.fighters.iter_mut().find(|f| f.player == p) }
    pub fn fighter_of(&mut self, unit: UnitId) -> Option<&mut Fighter> { self.c.fighters.iter_mut().find(|f| f.unit == unit) }
    pub fn player(&mut self, p: PlayerId) -> Option<&mut Player> { self.players.iter_mut().find(|x| x.id == p) }
    pub(crate) fn connected(&self, p: PlayerId) -> bool { self.players.iter().any(|x| x.id == p && x.connected) }
    pub fn new_uid(&mut self) -> CardUid { *self.uid += 1; *self.uid }
    /// Living players in seat order.
    fn heroes(&self) -> Vec<(PlayerId, UnitId)> {
        self.c.fighters.iter().filter(|f| self.c.alive(f.unit)).map(|f| (f.player, f.unit)).collect()
    }

    // ------------------------------------------------------------ setup

    pub fn begin(&mut self, def: &EncounterDef, setup: Setup) {
        self.c.hp_pct = setup.hp_pct;
        self.c.enemy_damage_pct = setup.damage_pct;
        self.c.extra_hits = setup.extra_hits;
        self.c.hero_start = setup.hero_start;
        self.c.restless = setup.restless;
        for p in self.waiting() { self.seat(p); }
        for f in &mut self.c.fighters { f.fresh = false; }
        for id in &def.enemies {
            if let Some(u) = self.spawn(id) { for (s, n) in &setup.start { self.set_status(u, s, *n); } }
        }
        self.c.turn = 1;
        for u in self.c.foes() { self.choose_move(u); }
        self.run(self.c.foes().into_iter().map(|u| Op::Fire(Trigger::CombatStart, u)).collect());
        self.ev.push(GameEvent::TurnStarted { side: "players".into(), turn: 1 });
        for (p, _) in self.heroes() { self.refresh(p); }
        for (p, u) in self.heroes() { self.start(p, vec![Op::Fire(Trigger::CombatStart, u), Op::TurnBegin(p)]); }
    }

    /// Seated players who are not in the fight yet but can be.
    fn waiting(&self) -> Vec<PlayerId> {
        let first = self.c.fighters.is_empty() && self.c.turn == 0;
        self.players.iter().filter(|p| (p.connected || first) && !p.catching_up && p.hp > 0 && !self.look().sits_out(p.id) && self.c.fighter(p.id).is_none()).map(|p| p.id).collect()
    }

    fn seat(&mut self, pid: PlayerId) {
        let (id, db) = (self.c.next_unit, self.db);
        let Some(p) = self.player(pid) else { return };
        let unit = Unit {
            id, name: p.name.clone(), sprite: class_sprite(p.class).into(), player: Some(pid), hp: p.hp, max_hp: p.max_hp, block: 0, alive: true,
            statuses: vec![], spent: vec![], hp_lost: 0, freezes: 0, hooks: vec![], next: None, forced: false, phase: 0, form: None, cursors: BTreeMap::new(), last: vec![], stolen: vec![], loot: vec![],
        };
        for h in p.relics.iter_mut().flat_map(|r| r.hooks.iter_mut()) { h.turn = false; h.combat = false; }
        let mut draw: Vec<Card> = p.deck.iter().map(|c| Card::new(c.uid, &c.id, c.up)).collect();
        draw.shuffle(&mut p.draw_rng);
        // Innate cards end up on top.
        draw.sort_by_key(|c| c.face(db).is_some_and(|f| f.keywords.contains(&Keyword::Innate)));
        let lifts = p.lifts;
        self.c.next_unit += 1;
        self.c.units.push(unit);
        self.c.fighters.push(Fighter {
            player: pid, unit: id, fresh: true, energy: 0, hand: vec![], draw, discard: vec![], exhaust: vec![], limbo: vec![], ready: false, ended: false,
            played: 0, attacks: 0, skills: 0, drawn: 0, dropped: 0, plays: vec![], before: vec![], xs: vec![], before_xs: vec![], echo: vec![], pending: None, queue: VecDeque::new(),
        });
        if lifts > 0 { self.set_status(id, "might", lifts); }
        for (s, n) in self.c.hero_start.clone() { self.set_status(id, &s, n); }
    }

    /// Latecomers get what living enemies gave everybody at the start of the fight.
    fn catch_up(&mut self, pid: PlayerId) {
        let Some(unit) = self.c.fighter(pid).map(|f| f.unit) else { return };
        for foe in self.c.foes() {
            let Some(u) = self.c.unit(foe) else { continue };
            let own = self.db.enemies.get(&u.sprite).map_or(&[][..], |d| &d.hooks);
            let hooks: Vec<&'static Hook> = own.iter().chain(u.statuses.iter().filter_map(|s| self.db.statuses.get(&s.id)).flat_map(|d| d.hooks.iter())).filter(|h| h.on == Trigger::CombatStart).collect();
            let ctx = Ctx { me: foe, kind: CtxKind::Move, stacks: 1, ..Ctx::default() };
            for e in hooks.into_iter().flat_map(|h| &h.effects) {
                if let Effect::Apply { status, amount, to: Who::AllFoes | Who::Target } = e { let n = self.look().amount(amount, &ctx); self.set_status(unit, status, n); }
            }
        }
    }

    /// Put a new enemy on the field.
    pub(crate) fn spawn(&mut self, id: &str) -> Option<UnitId> {
        let def = self.db.enemies.get(id)?;
        if self.c.foes().len() >= MAX_ENEMIES { return None; }
        let hp = self.c.rng.random_range(def.hp.0.min(def.hp.1)..=def.hp.1.max(def.hp.0));
        let hp = (i64::from(hp) * i64::from(self.c.hp_pct) / 100).clamp(1, i64::from(BIG)) as i32;
        let uid = self.c.next_unit;
        self.c.next_unit += 1;
        self.c.units.push(Unit {
            id: uid, name: def.name.clone(), sprite: id.into(), player: None, hp, max_hp: hp, block: 0, alive: true, statuses: vec![], spent: vec![], hp_lost: 0, freezes: 0,
            hooks: vec![], next: None, forced: false, phase: 0, form: None, cursors: BTreeMap::new(), last: vec![], stolen: vec![], loot: vec![],
        });
        for (s, n) in &def.start { self.set_status(uid, s, *n); }
        Some(uid)
    }

    /// Set up a status silently: no hooks, no Ward.
    pub(crate) fn set_status(&mut self, unit: UnitId, id: &str, n: i32) {
        let Some(d) = self.db.statuses.get(id) else { return };
        let n = if d.stacks { n } else { n.min(1) };
        let Some(u) = self.unit(unit) else { return };
        match u.statuses.iter_mut().find(|s| s.id == id) {
            Some(s) => if d.stacks { s.n = d.max.map_or(s.n + n, |m| (s.n + n).min(m)) },
            None => u.statuses.push(StatusInst { id: id.into(), n, fresh: false, hooks: vec![] }),
        }
    }

    // ------------------------------------------------------------ flow

    /// Move the fight along as far as it can go without a decision.
    pub fn settle(&mut self) -> Outcome {
        for _ in 0..6 {
            self.steps = 0;
            for p in self.players.iter().map(|p| p.id).collect::<Vec<_>>() { self.pump(p); }
            if self.c.foes().is_empty() { return Outcome::Won; }
            let newcomer = !self.waiting().is_empty();
            if self.heroes().is_empty() && !newcomer {
                // Someone still picking their catch-up cards can yet save the day.
                return if self.look().choosing().is_empty() { Outcome::Lost } else { Outcome::Ongoing };
            }
            match self.c.side {
                Side::Players => {
                    if !self.everyone_ready(newcomer) { return Outcome::Ongoing; }
                    self.c.side = Side::Ending;
                    for (p, u) in self.heroes() {
                        self.start(p, vec![Op::Fire(Trigger::TurnEnd, u), Op::HandTurnEnd(p), Op::Decay(u, Decay::TurnEnd), Op::DiscardHand(p)]);
                    }
                }
                Side::Ending => {
                    if self.heroes().iter().any(|(p, _)| self.c.fighter(*p).is_some_and(Fighter::busy)) { return Outcome::Ongoing; }
                    self.enemy_turn();
                    if self.c.foes().is_empty() { continue; }
                    self.next_turn();
                }
                Side::Enemies => self.c.side = Side::Players,
            }
        }
        Outcome::Ongoing
    }

    fn everyone_ready(&self, newcomer: bool) -> bool {
        let mut active = self.c.fighters.iter().filter(|f| self.c.alive(f.unit) && self.connected(f.player)).peekable();
        if active.peek().is_some() { return active.all(|f| f.ready && !f.busy()); }
        // Nobody present can act. A newcomer, the clock, or a downed watcher pressing End Turn moves things along.
        newcomer || self.c.nudged || self.c.fighters.iter().any(|f| f.ready && self.connected(f.player))
    }

    /// Everyone still standing is away, and someone who cannot act is watching.
    fn abandoned(&self) -> bool {
        self.c.side == Side::Players && !self.heroes().is_empty() && !self.heroes().iter().any(|(p, _)| self.connected(*p))
            && self.players.iter().any(|p| p.connected) && self.look().choosing().is_empty()
    }
    /// Time passes: an abandoned fight goes on for one round.
    pub fn tick(&mut self) { if self.abandoned() { self.c.nudged = true; } }

    fn enemy_turn(&mut self) {
        self.c.side = Side::Enemies;
        self.ev.push(GameEvent::TurnStarted { side: "enemies".into(), turn: self.c.turn });
        for u in self.c.foes() {
            if self.heroes().is_empty() { return; }
            self.run(vec![
                Op::ExpireBlock(u), Op::Fire(Trigger::TurnStart, u), Op::Decay(u, Decay::TurnStart), Op::Act(u), Op::Fire(Trigger::TurnEnd, u), Op::Decay(u, Decay::TurnEnd),
            ]);
        }
        self.run(self.heroes().into_iter().map(|(_, u)| Op::LateDecay(u)).collect());
    }

    fn next_turn(&mut self) {
        self.c.side = Side::Players;
        self.c.units.retain(|u| u.alive || u.player.is_some());
        for p in self.waiting() { self.seat(p); self.catch_up(p); }
        self.c.turn += 1;
        self.c.nudged = false;
        for f in &mut self.c.fighters { f.ready = false; f.ended = false; }
        for u in &mut self.c.units {
            for h in u.hooks.iter_mut().chain(u.statuses.iter_mut().flat_map(|s| s.hooks.iter_mut())).chain(u.spent.iter_mut().flat_map(|s| s.1.iter_mut())) { h.turn = false; }
            u.spent.retain(|(_, v)| v.iter().any(|h| h.combat));
        }
        for u in self.c.foes() {
            self.choose_move(u);
            let mut might: i32 = self.c.restless.iter().filter(|r| self.c.turn >= r.0).map(|r| r.1).sum();
            if self.c.turn >= tune::RESTLESS_TURN { might += tune::RESTLESS_MIGHT; }
            if might > 0 {
                self.set_status(u, "might", might);
                self.ev.push(GameEvent::Popup { unit: u, text: "Restless".into() });
            }
        }
        self.ev.push(GameEvent::TurnStarted { side: "players".into(), turn: self.c.turn });
        for (p, _) in self.heroes() { self.refresh(p); }
        for (p, u) in self.heroes() {
            let fresh = self.fighter(p).is_some_and(|f| std::mem::take(&mut f.fresh));
            let mut ops = vec![];
            if fresh { ops.push(Op::Fire(Trigger::CombatStart, u)); }
            ops.push(Op::TurnBegin(p));
            self.start(p, ops);
        }
    }

    /// Queue ops driven by a player and run as much as possible.
    pub(crate) fn start(&mut self, p: PlayerId, mut ops: Vec<Op>) {
        ops.reverse();
        if let Some(f) = self.fighter(p) { f.queue.push_back(Task { ops }); }
        self.pump(p);
    }
    /// Run a player's queued work until something needs a pick.
    fn pump(&mut self, p: PlayerId) {
        for _ in 0..1000 {
            let Some(f) = self.fighter(p) else { return };
            if f.pending.is_some() { return; }
            let Some(t) = f.queue.pop_front() else { return };
            self.run_task(Some(p), t);
        }
    }
    /// Run ops (first to last) that belong to no player in particular.
    fn run(&mut self, mut ops: Vec<Op>) {
        ops.reverse();
        self.run_task(None, Task { ops });
    }

    /// The player answered their pick; `picks` are indices already checked against the ask.
    pub fn answer(&mut self, p: PlayerId, picks: &[u32]) {
        let Some(pending) = self.fighter(p).and_then(|f| f.pending.take()) else { return };
        self.resolve(p, pending, picks);
        self.pump(p);
    }

    /// Pick for a player who is away.
    pub fn auto_resolve(&mut self, p: PlayerId) {
        for _ in 0..200 {
            let Some(pending) = self.c.fighter(p).and_then(|f| f.pending.as_ref()) else { return };
            let picks: Vec<u32> = (0..pending.ask.min.max(0) as u32).collect();
            self.answer(p, &picks);
        }
        if let Some(f) = self.fighter(p) { f.pending = None; f.queue.clear(); }
    }

    /// After the last enemy falls: CombatEnd hooks of standing players.
    pub fn finish(&mut self) {
        for f in &mut self.c.fighters { f.pending = None; f.queue.clear(); }
        self.steps = 0;
        self.run(self.heroes().into_iter().map(|(_, u)| Op::Fire(Trigger::CombatEnd, u)).collect());
        for f in &mut self.c.fighters { f.pending = None; f.queue.clear(); }
    }

    /// Somebody takes a seat in the middle of the fight.
    pub fn newcomer(&mut self, p: PlayerId) { if self.c.held.len() < self.c.departed as usize { self.c.held.push(p); } }

    /// A player leaves the run for good.
    pub fn drop_player(&mut self, p: PlayerId) {
        let unit = self.c.fighter(p).map(|f| f.unit);
        self.c.held.retain(|x| *x != p);
        if unit.is_some() { self.c.departed += 1; }
        self.c.units.retain(|x| Some(x.id) != unit);
        self.c.fighters.retain(|f| f.player != p);
    }
}
