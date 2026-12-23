//! Resolving effects, triggers and card plays.
use super::*;

/// Ops allowed per command before hook frames are dropped: ends infinite combos.
const STEP_LIMIT: u32 = 20_000;
const DEPTH_LIMIT: u8 = 12;

/// Effects still to run, sharing one context.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Frame {
    pub ctx: Ctx,
    pub todo: VecDeque<Effect>,
    /// Hits still to come of the attack being resolved; hooks run between them.
    #[serde(default, skip_serializing_if = "Option::is_none")] pub swing: Option<Swing>,
}
impl Frame {
    pub fn new(ctx: Ctx, effects: &[Effect]) -> Frame { Frame { ctx, todo: effects.iter().cloned().collect(), swing: None } }
}

/// The rest of a multi-hit attack.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Swing { pub base: i32, pub times: i32, pub to: Who }

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Op {
    Frame(Frame),
    Fire(Trigger, UnitId),
    TurnBegin(PlayerId),
    DrawHand(PlayerId),
    HandTurnEnd(PlayerId),
    DiscardHand(PlayerId),
    ExpireBlock(UnitId),
    Decay(UnitId, Decay),
    /// A hero's start of turn: of the statuses that are used up now, only what was there before its hooks ran goes.
    /// The rest was won just now and counts next turn.
    UseUp(UnitId, Vec<(Id, i32)>),
    /// End-of-round decay of "takes more damage" debuffs on players.
    LateDecay(UnitId),
    Act(UnitId),
    /// A card finished one play: count it and tell everyone.
    Played { player: PlayerId, card: Card, target: Option<UnitId>, spent: i32, #[serde(default)] x: i32 },
    /// Put a played card where it belongs.
    CardDone { player: PlayerId, uid: CardUid },
    PlayTop { player: PlayerId, exhaust: bool },
    /// Play a memory of last turn's card.
    Relive { player: PlayerId, card: Card, /** the X it was played with */ #[serde(default)] x: i32 },
}

/// Work left to do; the next op is last.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Task { pub ops: Vec<Op> }

#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub enum PickAct { Discard, Exhaust, Move(Pile), Upgrade, Duplicate, Cost { by: i32, combat: bool }, /** Discover: put the option itself in hand */ Take { free: bool } }

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Ask { pub act: PickAct, pub prompt: String, pub options: Vec<Card>, pub min: i32, pub max: i32 }

/// Details of a triggering event.
#[derive(Clone, Default)]
struct Info { source: Option<UnitId>, amount: i32, card: Option<Card>, status: Option<Id>, killed: bool }

#[derive(Clone)]
enum Src { Status(Id), Relic(Id), Enemy, Card(CardUid) }

type Refusal = (&'static str, &'static str);

impl Fight<'_> {
    // ------------------------------------------------------------ the loop

    pub(super) fn run_task(&mut self, driver: Option<PlayerId>, mut t: Task) {
        while let Some(op) = t.ops.pop() {
            self.steps += 1;
            self.depth = 0;
            let Op::Frame(mut f) = op else {
                self.op(op);
                t.ops.extend(self.fired.drain(..).rev());
                continue;
            };
            if self.steps > STEP_LIMIT || (f.ctx.kind != CtxKind::Dying && !self.c.alive(f.ctx.me)) { continue; }
            self.depth = f.ctx.depth;
            self.via.clone_from(&f.ctx.via);
            self.reacting = f.ctx.kind == CtxKind::Hook;
            if self.swing(&mut f) {
                t.ops.push(Op::Frame(f));
                t.ops.extend(self.fired.drain(..).rev());
                continue;
            }
            let Some(e) = f.todo.pop_front() else { continue };
            let ask = self.effect(&e, &mut f);
            let Some(ask) = ask else {
                if !f.todo.is_empty() || f.swing.is_some() { t.ops.push(Op::Frame(f)); }
                t.ops.extend(self.fired.drain(..).rev());
                continue;
            };
            let Some(pid) = self.look().fighter(f.ctx.me).map(|x| x.player) else { continue };
            if !self.connected(pid) {
                let uids: Vec<Card> = ask.options.iter().take(ask.min.max(0) as usize).cloned().collect();
                self.perform(ask.act, uids, &mut f);
                t.ops.push(Op::Frame(f));
                t.ops.extend(self.fired.drain(..).rev());
            } else if driver == Some(pid) {
                t.ops.push(Op::Frame(f));
                let id = self.player(pid).map_or(0, |p| { p.questions += 1; p.questions });
                if let Some(x) = self.fighter(pid) { x.pending = Some(Pending { ask, task: t, id }); }
                return;
            } else {
                // Someone else's hook wants a pick: hand it to them and carry on.
                f.todo.push_front(e);
                if let Some(x) = self.fighter(pid) { x.queue.push_back(Task { ops: vec![Op::Frame(f)] }); }
            }
        }
    }

    pub(super) fn resolve(&mut self, p: PlayerId, pending: Pending, picks: &[u32]) {
        let Pending { ask, task: mut t, .. } = pending;
        let cards: Vec<Card> = picks.iter().filter_map(|i| ask.options.get(*i as usize).cloned()).collect();
        if let Some(Op::Frame(mut f)) = t.ops.pop() {
            self.depth = f.ctx.depth;
            self.reacting = f.ctx.kind == CtxKind::Hook;
            self.perform(ask.act, cards, &mut f);
            t.ops.push(Op::Frame(f));
            t.ops.extend(self.fired.drain(..).rev());
        }
        self.run_task(Some(p), t);
    }

    fn op(&mut self, op: Op) {
        match op {
            Op::Frame(_) => {}
            Op::Fire(on, unit) => self.fire(on, unit, Info::default()),
            Op::ExpireBlock(u) => self.expire_block(u),
            Op::Decay(u, d) => self.decay(u, d),
            Op::UseUp(u, had) => {
                self.decay(u, Decay::TurnStart);
                for (id, n) in had {
                    let now = self.c.unit(u).map_or(0, |x| x.status(&id));
                    let gone = if n > 0 { n.min(now).max(0) } else { n.max(now).min(0) };
                    self.shift_status(u, &id, -gone);
                }
            }
            Op::LateDecay(u) => {
                let late: Vec<Id> = self.look().unit(u).map(|x| x.statuses.iter().map(|s| s.id.clone()).collect()).unwrap_or_default();
                for id in late {
                    if !self.decays_late(u, &id) { continue; }
                    let fresh = self.unit(u).and_then(|x| x.statuses.iter_mut().find(|s| s.id == id)).is_some_and(|s| std::mem::take(&mut s.fresh));
                    if !fresh { self.shift_status(u, &id, -1); }
                }
            }
            Op::Act(u) => {
                self.acting = Some(u);
                self.spared.clear();
                self.act(u);
            }
            Op::TurnBegin(p) => self.turn_begin(p),
            Op::DrawHand(p) => {
                let Some(f) = self.c.fighter(p) else { return };
                let first = self.c.turn == 1;
                let mut n = 5 + self.look().sum(f.unit, |m| match m {
                    Modifier::DrawPerTurn(v) => Some(*v),
                    Modifier::OpeningDraw(v) if first => Some(*v),
                    _ => None,
                });
                if first {
                    let innate = f.draw.iter().filter(|c| c.face(self.db).is_some_and(|x| x.keywords.contains(&Keyword::Innate))).count() as i32;
                    n = n.max(innate);
                }
                let hand = self.draw(p, n);
                if let Some(f) = self.fighter(p) { f.drawn -= hand; }
            }
            Op::HandTurnEnd(p) => {
                let uids: Vec<CardUid> = self.c.fighter(p).map(|f| f.hand.iter().map(|c| c.uid).collect()).unwrap_or_default();
                for uid in uids { self.fire_card(Trigger::InHandTurnEnd, p, uid); }
            }
            Op::DiscardHand(p) => self.discard_hand(p),
            Op::Played { player, card, target, spent, x } => {
                let kind = self.db.cards.get(&card.id).map(|d| d.kind);
                let Some(f) = self.fighter(player) else { return };
                f.played += 1;
                f.attacks += i32::from(kind == Some(CardKind::Attack));
                f.skills += i32::from(kind == Some(CardKind::Skill));
                if !card.ghost && f.plays.len() < 200 {
                    // A save from before `xs`, in the middle of a turn.
                    for i in f.xs.len()..f.plays.len() { f.xs.push(f.plays[i].paid.unwrap_or(0)); }
                    f.plays.push(card.clone());
                    f.xs.push(x);
                }
                if let Some(c) = f.card_mut(card.uid) { c.played += 1; }
                let unit = f.unit;
                if let Some(p) = self.player(player) { p.tally.cards_played += 1; }
                self.fire(Trigger::CardPlayed, unit, Info { source: target, amount: spent, card: Some(card), ..Info::default() });
            }
            Op::CardDone { player, uid } => self.card_done(player, uid),
            Op::PlayTop { player, exhaust } => self.play_top(player, exhaust),
            Op::Relive { player, card, x } => {
                if self.c.foes().is_empty() { return; }
                let card = Card { uid: self.new_uid(), free: true, ghost: true, doomed: false, paid: None, cost_turn: 0, ..card };
                self.play_free(player, card, Some(x));
            }
        }
    }

    // ------------------------------------------------------------ turns

    /// Reset what lasts a turn. Done for the whole party before anyone's hooks run, so that
    /// what one player hands out at the start of the turn is not wiped by the next one's reset.
    pub(super) fn refresh(&mut self, p: PlayerId) {
        let Some(unit) = self.c.fighter(p).map(|f| f.unit) else { return };
        if !self.c.alive(unit) { return; }
        if self.c.turn > 1 { self.expire_block(unit); }
        let energy = self.max_energy(unit);
        if let Some(pl) = self.player(p) { for h in pl.relics.iter_mut().flat_map(|r| r.hooks.iter_mut()) { h.turn = false; } }
        if let Some(f) = self.fighter(p) {
            f.energy = energy;
            f.played = 0;
            f.attacks = 0;
            f.skills = 0;
            f.drawn = 0;
            f.dropped = 0;
            f.before = std::mem::take(&mut f.plays);
            f.before_xs = std::mem::take(&mut f.xs);
            f.echo.clear();
            for c in f.hand.iter_mut().chain(&mut f.draw).chain(&mut f.discard) { for h in &mut c.hooks { h.turn = false; } }
        }
    }

    fn turn_begin(&mut self, p: PlayerId) {
        let Some(unit) = self.c.fighter(p).map(|f| f.unit).filter(|u| self.c.alive(*u)) else { return };
        let had = self.c.unit(unit).map(|u| u.statuses.iter().filter(|s| self.db.statuses.get(&s.id).is_some_and(|d| d.decay == Decay::ClearTurnStart)).map(|s| (s.id.clone(), s.n)).collect()).unwrap_or_default();
        self.fired.extend([Op::Fire(Trigger::TurnStart, unit), Op::UseUp(unit, had), Op::DrawHand(p), Op::Fire(Trigger::AfterDraw, unit)]);
    }

    pub fn max_energy(&self, unit: UnitId) -> i32 {
        self.look().max_energy(unit)
    }

    fn expire_block(&mut self, id: UnitId) {
        let keep = self.look().mods(id).into_iter().filter_map(|(m, _)| match m { Modifier::KeepBlock(0) => Some(BIG), Modifier::KeepBlock(n) => Some(*n), _ => None }).max().unwrap_or(0)
            .saturating_add(self.look().sum(id, |m| match m { Modifier::KeepBlockPerStack(n) => Some(*n), _ => None }).max(0));
        if let Some(u) = self.unit(id) { u.block = u.block.min(keep); }
    }

    /// Debuffs that make a player easier to hurt matter during the enemy turn, so they tick after it.
    fn decays_late(&self, unit: UnitId, id: &str) -> bool {
        self.c.unit(unit).is_some_and(|u| u.player.is_some())
            && self.db.statuses.get(id).is_some_and(|d| d.decay == Decay::TurnEnd && d.kind == StatusKind::Debuff
                && d.modifiers.iter().any(|m| matches!(m, Modifier::DamageTaken(_) | Modifier::DamageTakenPct(_))))
    }

    fn decay(&mut self, id: UnitId, when: Decay) {
        let Some(u) = self.c.unit(id) else { return };
        let list: Vec<(Id, i32)> = u.statuses.iter().map(|s| (s.id.clone(), s.n)).collect();
        // What an answer to its own attack did to this unit counts from its next turn.
        let spared = if when == Decay::TurnEnd && self.acting == Some(id) { self.acting = None; std::mem::take(&mut self.spared) } else { vec![] };
        for (s, n) in list {
            let Some(d) = self.db.statuses.get(&s) else { continue };
            let new: i32 = spared.iter().filter(|x| x.0 == s).map(|x| x.1).sum();
            if new > 0 && n <= new { continue; }
            match (d.decay, when) {
                (Decay::TurnEnd, Decay::TurnEnd) if !self.decays_late(id, &s) => self.shift_status(id, &s, -n.signum()),
                (Decay::TurnStart, Decay::TurnStart) => self.shift_status(id, &s, -n.signum()),
                (Decay::ClearTurnEnd, Decay::TurnEnd) | (Decay::ClearTurnStart, Decay::TurnStart) if self.c.unit(id).is_none_or(|u| u.player.is_none()) => self.shift_status(id, &s, -n),
                _ => {}
            }
        }
    }

    fn discard_hand(&mut self, p: PlayerId) {
        let db = self.db;
        let Some(f) = self.c.fighter(p) else { return };
        let keep_all = self.look().mods(f.unit).iter().any(|(m, _)| **m == Modifier::RetainHand);
        let hand = f.hand.clone();
        for c in hand {
            let kw = c.face(db).map_or(&[][..], |x| x.keywords);
            if kw.contains(&Keyword::Ethereal) { self.exhaust_card(p, c.uid); }
            else if !keep_all && !kw.contains(&Keyword::Retain) && let Some(f) = self.fighter(p) {
                f.hand.retain(|x| x.uid != c.uid);
                f.discard.push(c);
            }
        }
        if let Some(f) = self.fighter(p) {
            f.echo.clear();
            for c in f.hand.iter_mut().chain(&mut f.draw).chain(&mut f.discard).chain(&mut f.exhaust) { c.cost_turn = 0; c.free = false; }
        }
    }

    // ------------------------------------------------------------ playing

    pub(crate) fn aim(&self, t: Targeting, me: UnitId, target: Option<UnitId>) -> Result<Option<UnitId>, Refusal> {
        if t == Targeting::None { return Ok(None); }
        let legal = self.look().targets(t, me);
        match target {
            Some(u) if legal.contains(&u) => Ok(Some(u)),
            Some(_) => Err(("bad_target", "That is not a valid target.")),
            None if legal.len() == 1 => Ok(legal.first().copied()),
            None => Err(("need_target", "Pick a target.")),
        }
    }

    pub fn play(&mut self, p: PlayerId, uid: CardUid, target: Option<UnitId>) -> Result<(), Refusal> {
        let look = self.look();
        let Some(f) = self.c.fighter(p) else { return Err(("not_fighting", crate::run::not_fighting(self.c.held.contains(&p)))) };
        if !self.c.alive(f.unit) { return Err(("downed", "You are down. Your team can still win this.")); }
        if self.c.side != Side::Players { return Err(("not_your_turn", "Not your turn.")); }
        if f.ended { return Err(("turn_over", "Your turn has ended.")); }
        let Some(card) = f.hand.iter().find(|c| c.uid == uid) else { return Err(("no_card", "That card is not in your hand.")) };
        if let Some(why) = look.why_not(f, card) { return Err(("unplayable", why)); }
        let Some(face) = card.face(self.db) else { return Err(("no_card", "Unknown card.")) };
        let target = self.aim(face.targeting, f.unit, target)?;
        let (energy, cost) = (f.energy, look.cost(f, card));
        let spent = if face.cost == Cost::X && !card.free { energy } else { cost.unwrap_or(0) }.max(0);
        let x = if face.cost == Cost::X { energy.max(0) } else { 0 };
        let card = card.clone();
        if let Some(f) = self.fighter(p) {
            f.ready = false;
            f.energy -= spent;
            f.hand.retain(|c| c.uid != uid);
        }
        self.steps = 0;
        self.play_card(p, card, target, x, spent);
        let ops = std::mem::take(&mut self.fired);
        self.start(p, ops);
        Ok(())
    }

    /// Queue everything a play does. The card must already have left its pile.
    fn play_card(&mut self, p: PlayerId, mut card: Card, target: Option<UnitId>, x: i32, spent: i32) {
        let db = self.db;
        let Some(face) = card.face(db) else { return };
        if face.cost == Cost::X { card.paid = Some(spent); }
        let look = self.look();
        let Some(f) = self.c.fighter(p) else { return };
        let echoed = f.echo.iter().position(|(n, flt)| *n > 0 && look.fits(f.unit, &card, flt));
        let mut ctx = look.card_ctx(f, &card);
        ctx.x = x;
        ctx.target = target;
        let unit = f.unit;
        if !self.quiet {
            let view = look.card_view(f, &card);
            self.ev.push(GameEvent::CardPlayed { player: p, unit, card: Box::new(view), target });
        }
        let mut plays = 1;
        if let Some(f) = self.fighter(p) {
            if let Some(e) = echoed.and_then(|i| f.echo.get_mut(i)) { e.0 -= 1; plays = 2; }
            f.echo.retain(|e| e.0 > 0);
            f.limbo.push(card.clone());
        }
        for _ in 0..plays {
            self.fired.push(Op::Frame(Frame::new(ctx.clone(), face.effects)));
            self.fired.push(Op::Played { player: p, card: card.clone(), target, spent, x });
        }
        self.fired.push(Op::CardDone { player: p, uid: card.uid });
    }

    fn card_done(&mut self, p: PlayerId, uid: CardUid) {
        let db = self.db;
        let Some(f) = self.fighter(p) else { return };
        let Some(i) = f.limbo.iter().position(|c| c.uid == uid) else { return };
        let mut c = f.limbo.remove(i);
        let Some(face) = c.face(db) else { return };
        if face.def.kind == CardKind::Power || c.ghost { return; }
        let gone = c.doomed || face.keywords.contains(&Keyword::Exhaust);
        c.doomed = false;
        c.free = false;
        c.paid = None;
        c.cost_turn = 0;
        if gone {
            f.hand.push(c);
            self.exhaust_card(p, uid);
        } else {
            f.discard.push(c.clone());
            self.ev.push(GameEvent::CardMoved { player: p, card: uid, id: c.id, to: Pile::Discard });
        }
    }

    fn play_top(&mut self, p: PlayerId, exhaust: bool) {
        if self.c.foes().is_empty() { return; }
        self.reshuffle_if_empty(p);
        let Some(f) = self.fighter(p) else { return };
        let Some(mut c) = f.draw.pop() else { return };
        c.doomed |= exhaust;
        c.free = true;
        self.play_free(p, c, None);
    }

    /// Play a card that is in no pile, for nothing and at a random target. X is the Energy at hand unless given.
    fn play_free(&mut self, p: PlayerId, c: Card, x: Option<i32>) {
        let db = self.db;
        let Some(f) = self.fighter(p) else { return };
        let (unit, energy) = (f.unit, f.energy.max(0));
        let Some(face) = c.face(db) else { return };
        let targets = self.look().targets(face.targeting, unit);
        let blocked = face.keywords.contains(&Keyword::Unplayable) || face.cost == Cost::None || (face.targeting != Targeting::None && targets.is_empty());
        if blocked {
            let uid = c.uid;
            if let Some(f) = self.fighter(p) { f.limbo.push(c); }
            self.card_done(p, uid);
            return;
        }
        let target = pick(&mut self.c.rng, &targets).copied();
        let x = if face.cost == Cost::X { x.unwrap_or(energy) } else { 0 };
        self.play_card(p, c, target, x, 0);
    }

    pub fn potion(&mut self, p: PlayerId, id: &Id, target: Option<UnitId>) {
        let Some(def) = self.db.potions.get(id) else { return };
        let Some(unit) = self.c.fighter(p).map(|f| f.unit) else { return };
        self.ev.push(GameEvent::PotionUsed { player: p, id: id.clone(), target });
        self.steps = 0;
        let ctx = Ctx { me: unit, kind: CtxKind::Potion, target, stacks: 1, ..Ctx::default() };
        let mut ops = vec![Op::Frame(Frame::new(ctx, &def.effects))];
        ops.extend(self.heroes().into_iter().map(|(_, u)| Op::Fire(Trigger::PotionUsed, u)));
        self.start(p, ops);
    }

    // ------------------------------------------------------------ triggers

    fn fire(&mut self, on: Trigger, unit: UnitId, info: Info) {
        if self.depth >= DEPTH_LIMIT { return; }
        let look = self.look();
        let Some(u) = look.unit(unit) else { return };
        if !u.alive && on != Trigger::Died { return; }
        let mut found: Vec<(&'static Hook, Src, usize, i32)> = vec![];
        let mut add = |hooks: &'static [Hook], src: Src, n: i32| {
            for (i, h) in hooks.iter().enumerate() { if h.on == on && !h.effects.is_empty() { found.push((h, src.clone(), i, n)); } }
        };
        for s in &u.statuses { if let Some(d) = self.db.statuses.get(&s.id) { add(&d.hooks, Src::Status(s.id.clone()), s.n); } }
        if let Some(p) = u.player.and_then(|p| look.player(p)) {
            for r in &p.relics { if let Some(d) = self.db.relics.get(&r.id) { add(&d.hooks, Src::Relic(r.id.clone()), 1); } }
        } else if let Some(d) = self.db.enemies.get(&u.sprite) { add(&d.hooks, Src::Enemy, 1); }
        if let Some(f) = look.fighter(unit) {
            for c in &f.hand { if let Some(x) = c.face(self.db) { add(x.hooks, Src::Card(c.uid), 1); } }
        }
        for (h, src, i, n) in found { self.trigger(h, src, i, n, unit, &info); }
    }

    /// Hooks about one card itself: ThisDrawn, InHandTurnEnd...
    fn fire_card(&mut self, on: Trigger, p: PlayerId, uid: CardUid) {
        if self.depth >= DEPTH_LIMIT { return; }
        let Some(f) = self.c.fighter(p) else { return };
        let Some(c) = f.card(uid) else { return };
        let (unit, info) = (f.unit, Info { card: Some(c.clone()), ..Info::default() });
        let hooks = c.face(self.db).map_or(&[][..], |x| x.hooks);
        for (i, h) in hooks.iter().enumerate() { if h.on == on { self.trigger(h, Src::Card(uid), i, 1, unit, &info); } }
    }

    fn hook_state(&mut self, src: &Src, unit: UnitId) -> Option<&mut Vec<HookState>> {
        match src {
            Src::Enemy => self.unit(unit).map(|u| &mut u.hooks),
            Src::Status(id) => self.unit(unit)?.statuses.iter_mut().find(|s| s.id == *id).map(|s| &mut s.hooks),
            Src::Card(uid) => self.fighter_of(unit)?.card_mut(*uid).map(|c| &mut c.hooks),
            Src::Relic(id) => {
                let p = self.c.unit(unit)?.player?;
                self.player(p)?.relics.iter_mut().find(|r| r.id == *id).map(|r| &mut r.hooks)
            }
        }
    }

    fn trigger(&mut self, h: &'static Hook, src: Src, i: usize, stacks: i32, unit: UnitId, info: &Info) {
        let mut st = self.hook_state(&src, unit).and_then(|v| v.get(i).copied()).unwrap_or_default();
        if (h.once_per_turn && st.turn) || (h.once_per_combat && st.combat) { return; }
        let mut ctx = Ctx {
            me: unit, kind: if h.on == Trigger::Died && !self.c.alive(unit) { CtxKind::Dying } else { CtxKind::Hook }, source: info.source,
            subject: info.card.clone(), status: info.status.clone(), stacks, trigger: info.amount, killed: info.killed, depth: self.depth + 1,
            via: if let Src::Status(id) = &src { Some(id.clone()) } else { None }, ..Ctx::default()
        };
        if let Src::Card(uid) = src {
            ctx.card = Some(uid);
            if let Some(c) = self.look().fighter(unit).and_then(|f| f.card(uid)) { (ctx.grow, ctx.times_played) = (c.grow, c.played); }
        }
        if h.when.as_ref().is_some_and(|w| !self.cond(w, &ctx)) { return; }
        let mut go = true;
        if let Some(every) = h.every {
            // Four players land four times the hits: enemies that count them count to four times as much.
            let every = if h.on.by_foes() { every.saturating_mul(self.look().crowd(unit)) } else { every };
            st.count += 1;
            if st.count >= every { st.count = 0; } else { go = false; }
        }
        if go { st.turn |= h.once_per_turn; st.combat |= h.once_per_combat; }
        if (h.every.is_some() || h.once_per_turn || h.once_per_combat) && let Some(v) = self.hook_state(&src, unit) {
            if v.len() <= i { v.resize(i + 1, HookState::default()); }
            v[i] = st;
        }
        if !go { return; }
        if let (Src::Relic(id), Some(player)) = (&src, self.c.unit(unit).and_then(|u| u.player)) { self.ev.push(GameEvent::RelicTriggered { player, id: id.clone() }); }
        self.fired.push(Op::Frame(Frame::new(ctx, &h.effects)));
    }

    // ------------------------------------------------------------ selection

    pub(super) fn cond(&mut self, c: &Cond, ctx: &Ctx) -> bool {
        let mut rng = self.c.rng.clone();
        let out = self.look().cond(c, ctx, &mut |p| percent(&mut rng, p));
        self.c.rng = rng;
        out
    }

    fn who(&mut self, w: &Who, ctx: &Ctx) -> Vec<UnitId> {
        let all = match w { Who::RandomFoe => Who::AllFoes, Who::RandomAlly => Who::AllAllies, _ => return self.look().who(w, ctx) };
        let v = self.look().who(&all, ctx);
        pick(&mut self.c.rng, &v).copied().into_iter().collect()
    }

    /// Player ids among the selected units.
    fn who_players(&mut self, w: &Who, ctx: &Ctx) -> Vec<PlayerId> {
        self.who(w, ctx).into_iter().filter_map(|u| self.c.unit(u).and_then(|u| u.player)).collect()
    }

    // ------------------------------------------------------------ effects

    /// Do one effect to a copy of the fight: nothing answers to it and nobody hears of it. Only for effects that need no luck.
    pub(super) fn rehearse(c: &mut Combat, players: &[Player], db: &'static Content, e: &Effect, ctx: &Ctx) {
        let (mut players, mut ev, mut uid) = (players.to_vec(), vec![], 0);
        let mut f = Fight {
            c, players: &mut players, db, ev: &mut ev, uid: &mut uid, fired: vec![], steps: 0, depth: DEPTH_LIMIT, via: None, reacting: false, acting: None, spared: vec![], quiet: true,
        };
        f.effect(e, &mut Frame::new(ctx.clone(), &[]));
    }

    fn effect(&mut self, e: &Effect, f: &mut Frame) -> Option<Ask> {
        let me = f.ctx.me;
        let num = |s: &Self, a: &Amount, f: &Frame| s.look().amount(a, &f.ctx);
        let own = self.look().fighter(me).map(|x| x.player);
        match e {
            Effect::Damage { amount, times, to } => {
                f.ctx.last_damage = 0;
                f.ctx.killed = false;
                f.swing = None;
                let pacified = self.c.unit(me).is_some_and(|u| u.player.is_none())
                    && self.look().mods(me).iter().any(|(m, _)| matches!(m, Modifier::CantPlay(CardFilter::Any | CardFilter::Kind(CardKind::Attack))));
                if pacified { return None; }
                let base = self.look().base_damage(amount, &f.ctx);
                let times = self.look().hits(times, &f.ctx).clamp(0, 99);
                f.swing = Some(Swing { base, times, to: to.clone() });
                self.swing(f);
            }
            Effect::RawDamage { amount, to } => {
                f.ctx.last_damage = 0;
                f.ctx.killed = false;
                let n = num(self, amount, f).max(0);
                for to in self.who(to, &f.ctx) {
                    let n = self.look().after_cap(to, n);
                    let rest = self.strike(Some(me), to, n, false);
                    f.ctx.last_damage += rest;
                    f.ctx.killed |= !self.c.alive(to);
                }
            }
            Effect::LoseHp { amount, to } => {
                let n = num(self, amount, f);
                if n <= 0 { return None; }
                for to in self.who(to, &f.ctx) {
                    self.ev.push(GameEvent::Damage { from: None, to, amount: n, blocked: 0, attack: false });
                    let from = (to != me).then_some(me);
                    self.lose_hp(to, n, from);
                    f.ctx.killed |= !self.c.alive(to);
                }
            }
            Effect::Heal { amount, to } => {
                let n = self.look().healing(me, amount, &f.ctx);
                for to in self.who(to, &f.ctx) { self.heal(to, n); }
            }
            Effect::Block { amount, to } => {
                let grow = if f.ctx.kind == CtxKind::Card { f.ctx.grow } else { 0 };
                let n = self.look().block(me, num(self, amount, f) + grow, f.ctx.kind);
                for to in self.who(to, &f.ctx) { self.gain_block(to, n); }
            }
            Effect::Apply { status, amount, to } => {
                let n = num(self, amount, f);
                for to in self.who(to, &f.ctx) { self.apply(Some(me), to, status, n); }
            }
            Effect::Remove { status, to } => for to in self.who(to, &f.ctx) { self.shift_status_to(to, status, 0); },
            Effect::Cleanse { count, to } => for to in self.who(to, &f.ctx) {
                let db = self.db;
                let bad: Vec<Id> = self.c.unit(to).map(|u| u.statuses.iter().filter(|s| db.statuses.get(&s.id).is_some_and(|d| (d.kind == StatusKind::Debuff) == (s.n > 0))).map(|s| s.id.clone()).collect()).unwrap_or_default();
                let n = count.map_or(bad.len(), |n| n.max(0) as usize);
                for id in sample(&mut self.c.rng, &bad, n) { self.shift_status_to(to, &id, 0); }
            },
            Effect::MultiplyStatus { status, by, to } => for to in self.who(to, &f.ctx) {
                let now = self.c.unit(to).map_or(0, |u| u.status(status));
                if now != 0 { self.shift_status_to(to, status, now.saturating_mul(*by)); self.check_chill(to); }
            },
            Effect::Draw { amount, to } => {
                let n = num(self, amount, f);
                f.ctx.last_cards = 0;
                for p in self.who_players(to, &f.ctx) { f.ctx.last_cards += self.draw(p, n); }
            }
            Effect::Energy { amount, to } => {
                let n = num(self, amount, f);
                let now = self.c.side == Side::Players;
                for p in self.who_players(to, &f.ctx) {
                    let Some(x) = self.fighter(p) else { continue };
                    // Outside the player turn it would be gone before it could be spent: keep it for the next.
                    if now { x.energy = x.energy.saturating_add(n).clamp(0, 99); } else { let u = x.unit; self.shift_status(u, "next_energy", n); }
                }
            }
            Effect::AddCard { card, pile, count, upgraded, to } => {
                let n = num(self, count, f).clamp(0, 20);
                for p in self.who_players(to, &f.ctx) {
                    for _ in 0..n {
                        let mut c = Card::new(self.new_uid(), card, 0);
                        if *upgraded && c.upgradable(self.db) { c.up = 1; }
                        self.add_card(p, c, *pile);
                    }
                }
            }
            Effect::AddRandom { from, pile, count, upgraded, to } => {
                let n = num(self, count, f).clamp(0, 20);
                let ids: Vec<&'static Id> = self.db.cards.values().filter(|c| self.look().fits(f.ctx.me, &Card::new(0, &c.id, 0), from)).map(|c| &c.id).collect();
                for p in self.who_players(to, &f.ctx) {
                    for _ in 0..n {
                        let Some(id) = self.player(p).and_then(|x| pick(&mut x.draw_rng, &ids).copied()) else { break };
                        let mut c = Card::new(self.new_uid(), id, 0);
                        if *upgraded && c.upgradable(self.db) { c.up = 1; }
                        self.add_card(p, c, *pile);
                    }
                }
            }
            Effect::StealCards { count, to } => {
                let n = num(self, count, f).clamp(0, 10);
                for p in self.who_players(to, &f.ctx) {
                    for _ in 0..n {
                        let Some(x) = self.c.fighter(p) else { break };
                        let uids: Vec<CardUid> = x.draw.iter().chain(&x.discard).map(|c| c.uid).collect();
                        let Some(c) = pick(&mut self.c.rng, &uids).copied().and_then(|uid| self.take_card(p, uid)) else { break };
                        self.ev.push(GameEvent::Popup { unit: me, text: format!("Stole {}", self.db.cards.get(&c.id).map_or(c.id.as_str(), |d| &d.name)) });
                        if let Some(u) = self.unit(me) { u.loot.push((p, c)); }
                    }
                }
            }
            Effect::Discover { pool, kind, options, free } => {
                let p = own?;
                let bond = self.player(p)?.bond;
                let solo = self.players.len() < 2;
                let ids: Vec<&Id> = self.db.cards.values().filter(|c| {
                    c.pool == *pool && c.unlock <= bond && kind.is_none_or(|k| c.kind == k) && !(solo && c.coop_only) && c.duo.is_none_or(|d| self.players.iter().any(|o| o.id != p && o.class == d))
                        && (matches!(pool, Pool::Status | Pool::Curse) || matches!(c.rarity, Rarity::Common | Rarity::Uncommon | Rarity::Rare))
                }).map(|c| &c.id).collect();
                let rng = &mut self.player(p)?.draw_rng;
                let ids = sample(rng, &ids, (*options).clamp(1, 10) as usize);
                f.ctx.last_cards = 0;
                if ids.is_empty() { return None; }
                let options = ids.into_iter().map(|id| Card::new(self.new_uid(), id, 0)).collect();
                return Some(Ask { act: PickAct::Take { free: *free }, prompt: "Choose a card to add to your hand".into(), options, min: 1, max: 1 });
            }
            Effect::Discard { pick, filter } => return self.pick(PickAct::Discard, pick, Pile::Hand, filter, f),
            Effect::Exhaust { pick, from, filter } => return self.pick(PickAct::Exhaust, pick, *from, filter, f),
            Effect::Move { pick, from, to, filter } => return self.pick(PickAct::Move(*to), pick, *from, filter, f),
            Effect::UpgradeCards { pick, from, filter } => return self.pick(PickAct::Upgrade, pick, *from, filter, f),
            Effect::Duplicate { pick, from, filter } => return self.pick(PickAct::Duplicate, pick, *from, filter, f),
            Effect::ModifyCost { pick, by, from, filter, combat } => return self.pick(PickAct::Cost { by: *by, combat: *combat }, pick, *from, filter, f),
            Effect::PlayTop { count, exhaust } => {
                let n = num(self, count, f).clamp(0, 10);
                let player = own?;
                // Counts as a trigger for the runaway guard, so chains of these end.
                if self.steps < STEP_LIMIT { for _ in 0..n { self.fired.push(Op::PlayTop { player, exhaust: *exhaust }); } }
            }
            Effect::RepeatLastTurn { count, filter } => {
                let (n, player, db) = (num(self, count, f).clamp(0, 10), own?, self.db);
                let x = self.c.fighter(player)?;
                let look = self.look();
                // Saves from before `before_xs` only know what was paid.
                let was = |i: usize, c: &Card| x.before_xs.get(i).copied().or(c.paid).unwrap_or(0);
                let mut last: Vec<(Card, i32)> = x.before.iter().enumerate().rev().filter(|(_, c)| look.fits(x.unit, c, filter) && !c.face(db).is_some_and(|x| repeats(x.effects))).take(n as usize).map(|(i, c)| (c.clone(), was(i, c))).collect();
                last.reverse();
                f.ctx.last_cards = last.len() as i32;
                if self.steps < STEP_LIMIT { for (card, x) in last { self.fired.push(Op::Relive { player, card, x }); } }
            }
            Effect::Echo { count, filter } => {
                let n = num(self, count, f);
                if n > 0 && let Some(x) = own.and_then(|p| self.fighter(p)) { x.echo.push((n, filter.clone())); }
            }
            Effect::CostSelf { by, combat } => {
                let uid = f.ctx.card?;
                if let Some(c) = self.fighter(own?).and_then(|x| x.card_mut(uid)) {
                    let n = if *combat { &mut c.cost_combat } else { &mut c.cost_turn };
                    *n = (*n + by).clamp(-99, 99);
                }
            }
            Effect::GrowSelf { amount } => {
                let uid = f.ctx.card?;
                if let Some(c) = self.fighter(own?).and_then(|x| x.card_mut(uid)) { c.grow = (c.grow + amount).clamp(-BIG, BIG); }
            }
            Effect::TransformSelf { into } => {
                let (uid, p, db) = (f.ctx.card?, own?, self.db);
                if !db.cards.contains_key(into) { return None; }
                let c = self.fighter(p)?.card_mut(uid)?;
                c.id = into.clone();
                (c.cost_turn, c.cost_combat, c.free, c.paid, c.grow, c.played) = (0, 0, false, None, 0, 0);
                c.hooks.clear();
                if db.cards.get(into).is_some_and(|d| d.upgrade.is_none()) { c.up = 0; }
                self.ev.push(GameEvent::CardTransformed { player: p, card: uid, into: into.clone() });
            }
            Effect::ExhaustSelf => {
                let (uid, p) = (f.ctx.card?, own?);
                let x = self.fighter(p)?;
                if let Some(c) = x.limbo.iter_mut().find(|c| c.uid == uid) { c.doomed = true; } else { self.exhaust_card(p, uid); }
            }
            Effect::EndTurn => if let Some(x) = own.and_then(|p| self.fighter(p)) { x.ready = true; x.ended = true; },
            Effect::GainGold { amount } => {
                let n = num(self, amount, f);
                let (p, db) = (own?, self.db);
                let delta = self.player(p)?.add_gold(db, n);
                if delta != 0 { self.ev.push(GameEvent::GoldChanged { player: p, delta }); }
            }
            Effect::StealGold { amount } => {
                let n = num(self, amount, f).max(0);
                let db = self.db;
                for p in self.who_players(&Who::AllFoes, &f.ctx) {
                    let Some(delta) = self.player(p).map(|x| x.add_gold(db, -n)).filter(|d| *d != 0) else { continue };
                    self.ev.push(GameEvent::GoldChanged { player: p, delta });
                    if let Some(u) = self.unit(me) { u.stolen.push((p, -delta)); }
                }
            }
            Effect::Summon { enemy, count } => {
                for _ in 0..num(self, count, f).clamp(0, MAX_ENEMIES as i32) {
                    let Some(u) = self.spawn(enemy) else { break };
                    // Nobody could answer a move picked once the players are done: it waits for their next turn.
                    if self.c.side == Side::Players { self.choose_move(u); }
                    self.ev.push(GameEvent::Summoned { unit: u, id: enemy.clone() });
                    self.fire(Trigger::CombatStart, u, Info::default());
                }
            }
            Effect::Flee => if let Some(u) = self.unit(me).filter(|u| u.player.is_none()) {
                u.alive = false;
                self.ev.push(GameEvent::Fled { unit: me });
            },
            Effect::Die => if own.is_none() && self.c.alive(me) { self.die(me, None); },
            Effect::If { cond, then, otherwise } => {
                let branch = if self.cond(cond, &f.ctx) { then } else { otherwise };
                for e in branch.iter().rev() { f.todo.push_front(e.clone()); }
            }
            Effect::Repeat { times, effects } => {
                for _ in 0..num(self, times, f).clamp(0, 50) { for e in effects.iter().rev() { f.todo.push_front(e.clone()); } }
            }
        }
        None
    }

    // ------------------------------------------------------------ hurting

    /// Land the next hit of the attack in progress. False when there is none.
    fn swing(&mut self, f: &mut Frame) -> bool {
        let Some(s) = f.swing.as_mut().filter(|s| s.times > 0) else { f.swing = None; return false };
        s.times -= 1;
        let (base, to) = (s.base, s.to.clone());
        if s.times == 0 { f.swing = None; }
        for to in self.who(&to, &f.ctx) { self.hit(to, base, f); }
        true
    }

    /// One attack hit.
    fn hit(&mut self, to: UnitId, base: i32, f: &mut Frame) {
        if !self.c.alive(to) { return; }
        let me = f.ctx.me;
        let card = if f.ctx.kind == CtxKind::Card { f.ctx.subject.as_ref() } else { None };
        let n = self.look().hit(me, Some(to), base, card, f.ctx.kind);
        let rest = self.strike(Some(me), to, n, true);
        let killed = !self.c.alive(to);
        f.ctx.last_damage += rest;
        f.ctx.killed |= killed;
        let subject = f.ctx.subject.clone();
        self.fire(Trigger::Attacked, to, Info { source: Some(me), amount: rest, card: subject.clone(), ..Info::default() });
        if rest > 0 { self.fire(Trigger::DamageDealt, me, Info { source: Some(to), amount: rest, card: subject, killed, ..Info::default() }); }
    }

    /// Damage through Dodge and Block. Returns HP lost.
    fn strike(&mut self, from: Option<UnitId>, to: UnitId, n: i32, attack: bool) -> i32 {
        let Some(u) = self.c.unit(to).filter(|u| u.alive) else { return 0 };
        let blocked = u.block.min(n);
        let mut rest = n - blocked;
        let broke = blocked > 0 && u.block == blocked;
        if rest > 0 && let Some(d) = self.guard(to, &Modifier::NegatesHit) {
            rest = 0;
            self.shift_status(to, &d, -1);
            self.ev.push(GameEvent::Popup { unit: to, text: "Dodged".into() });
        }
        if let Some(u) = self.unit(to) { u.block -= blocked; }
        self.ev.push(GameEvent::Damage { from, to, amount: rest, blocked, attack });
        if let Some(p) = from.and_then(|f| self.c.unit(f)).and_then(|u| u.player) && let Some(p) = self.player(p) { p.tally.damage_dealt = p.tally.damage_dealt.saturating_add(rest); }
        if broke {
            self.ev.push(GameEvent::BlockBroken { unit: to });
            self.fire(Trigger::BlockBroken, to, Info { source: from, amount: blocked, ..Info::default() });
        }
        self.lose_hp(to, rest, from);
        rest
    }

    /// A status with this protective modifier and stacks to spend.
    fn guard(&self, unit: UnitId, m: &Modifier) -> Option<Id> {
        self.c.unit(unit)?.statuses.iter().find(|s| s.n > 0 && self.db.statuses.get(&s.id).is_some_and(|d| d.modifiers.contains(m))).map(|s| s.id.clone())
    }

    fn lose_hp(&mut self, to: UnitId, n: i32, from: Option<UnitId>) {
        let Some(u) = self.unit(to).filter(|u| u.alive && n > 0) else { return };
        let lost = n.min(u.hp);
        u.hp -= lost;
        u.hp_lost = u.hp_lost.saturating_add(lost);
        let (dead, player) = (u.hp <= 0, u.player);
        if let Some(p) = player.and_then(|p| self.player(p)) { p.tally.damage_taken = p.tally.damage_taken.saturating_add(lost); }
        self.fire(Trigger::HpLost, to, Info { source: from, amount: lost, ..Info::default() });
        if dead { self.die(to, from); } else { self.check_phase(to); }
    }

    fn die(&mut self, id: UnitId, from: Option<UnitId>) {
        let Some(u) = self.unit(id) else { return };
        let Some(pid) = u.player else {
            u.alive = false;
            u.hp = 0;
            let stolen = std::mem::take(&mut u.stolen);
            let loot = std::mem::take(&mut u.loot);
            self.c.slain += 1;
            self.ev.push(GameEvent::Died { unit: id });
            for (p, n) in stolen {
                if let Some(x) = self.player(p) { x.gold += n; self.ev.push(GameEvent::GoldChanged { player: p, delta: n }); }
            }
            for (p, c) in loot { self.add_card(p, c, Pile::Hand); }
            self.fire(Trigger::Died, id, Info { source: from, ..Info::default() });
            for (_, h) in self.heroes() { self.fire(Trigger::EnemyDied, h, Info { source: Some(id), ..Info::default() }); }
            for x in self.c.foes() { self.fire(Trigger::AllyDowned, x, Info { source: Some(id), ..Info::default() }); }
            return;
        };
        // A `Died` hook on a player is a last stand: they stay up at 1 HP and the hook runs.
        u.hp = 1;
        let before = self.fired.len();
        self.fire(Trigger::Died, id, Info { source: from, ..Info::default() });
        if self.fired.len() > before {
            self.ev.push(GameEvent::Popup { unit: id, text: "Not yet!".into() });
            return;
        }
        let killer = from.filter(|f| *f != id).and_then(|f| self.c.unit(f)).map(|u| u.name.clone())
            .or_else(|| self.via.as_ref().and_then(|s| self.db.statuses.get(s)).map(|d| d.name.clone()));
        if let Some(u) = self.unit(id) { u.hp = 0; u.alive = false; u.block = 0; u.statuses.clear(); }
        if killer.is_some() || self.c.killed_by.is_none() { self.c.killed_by = killer.or(Some("Bad judgement".into())); }
        if let Some(f) = self.fighter(pid) {
            f.pending = None;
            f.queue.clear();
            f.ready = false;
            f.energy = 0;
            let hand = std::mem::take(&mut f.hand);
            f.discard.extend(hand);
        }
        self.ev.push(GameEvent::PlayerDowned { player: pid });
        for (_, h) in self.heroes() { self.fire(Trigger::AllyDowned, h, Info { source: Some(id), ..Info::default() }); }
        for x in self.c.foes() { self.fire(Trigger::EnemyDied, x, Info { source: Some(id), ..Info::default() }); }
    }

    fn heal(&mut self, to: UnitId, n: i32) {
        let Some(u) = self.unit(to).filter(|u| u.alive) else { return };
        let got = n.min(u.max_hp - u.hp);
        if got <= 0 { return; }
        u.hp += got;
        if let Some(p) = u.player.and_then(|p| self.player(p)) { p.tally.healing = p.tally.healing.saturating_add(got); }
        self.ev.push(GameEvent::Healed { unit: to, amount: got });
        self.fire(Trigger::Healed, to, Info { amount: got, ..Info::default() });
    }

    fn gain_block(&mut self, to: UnitId, n: i32) {
        let Some(u) = self.unit(to).filter(|u| u.alive && n > 0) else { return };
        u.block = u.block.saturating_add(n).min(BIG);
        if let Some(p) = u.player.and_then(|p| self.player(p)) { p.tally.block_gained = p.tally.block_gained.saturating_add(n); }
        self.ev.push(GameEvent::BlockGained { unit: to, amount: n });
        self.fire(Trigger::BlockGained, to, Info { amount: n, ..Info::default() });
    }

    // ------------------------------------------------------------ statuses

    pub(crate) fn apply(&mut self, from: Option<UnitId>, to: UnitId, id: &str, mut n: i32) {
        let db = self.db;
        let Some(d) = db.statuses.get(id) else { return };
        if n == 0 || !self.c.alive(to) { return; }
        // Bonuses are for hurting others, not for a card that makes its owner shiver.
        let own_goal = d.kind == StatusKind::Debuff && from == Some(to);
        if n > 0 && !own_goal && let Some(from) = from {
            n = n.saturating_add(self.look().sum(from, |m| match m { Modifier::StatusBonus(s, v) if s == id => Some(*v), _ => None }));
        }
        // Lowering your own statuses is a cost, not a debuff.
        let harmful = if d.kind == StatusKind::Debuff { n > 0 } else { n < 0 && d.can_go_negative && from != Some(to) };
        if harmful && let Some(w) = self.guard(to, &Modifier::BlocksDebuff) {
            self.shift_status(to, &w, -1);
            self.ev.push(GameEvent::Popup { unit: to, text: "Blocked debuff".into() });
            return;
        }
        // Players cannot be stunned: they lose energy instead.
        if n > 0 && d.modifiers.contains(&Modifier::Stunned) && self.c.unit(to).is_some_and(|u| u.player.is_some()) {
            self.shift_status(to, "next_energy", -n);
            self.ev.push(GameEvent::Popup { unit: to, text: "Dazed".into() });
            return;
        }
        if n > 0 && let Some(g) = &d.group {
            let others: Vec<Id> = self.c.unit(to).map(|u| u.statuses.iter().filter(|s| s.id != id && db.statuses.get(&s.id).is_some_and(|o| o.group.as_ref() == Some(g))).map(|s| s.id.clone()).collect()).unwrap_or_default();
            for o in others { self.shift_status_to(to, &o, 0); }
        }
        let had = self.c.unit(to).map_or(0, |u| u.status(id));
        self.shift_status(to, id, n);
        let now = self.c.unit(to).map_or(0, |u| u.status(id));
        if now == had || !(n > 0 || harmful) { return; }
        if had == 0 && self.c.side == Side::Enemies && let Some(s) = self.unit(to).and_then(|u| u.statuses.iter_mut().find(|s| s.id == id)) { s.fresh = true; }
        if n > 0 && self.reacting && d.kind == StatusKind::Debuff { self.spare(to, id, now - had); }
        let info = |source| Info { source, amount: (now - had).abs(), status: Some(id.to_string()), ..Info::default() };
        self.fire(Trigger::StatusGained, to, info(from));
        if let Some(from) = from.filter(|f| *f != to) { self.fire(Trigger::StatusApplied, from, info(Some(to))); }
        if id == "chill" { self.check_chill(to); }
    }

    fn check_chill(&mut self, to: UnitId) {
        let look = self.look();
        let Some(u) = look.unit(to).filter(|u| u.alive) else { return };
        if u.status("chill") < look.chill_limit(u) { return; }
        let player = u.player.is_some();
        self.shift_status_to(to, "chill", 0);
        if let Some(u) = self.unit(to) { u.freezes += 1; }
        if player { self.shift_status(to, "next_energy", -1); } else { self.shift_status(to, "stunned", 1); self.spare(to, "stunned", 1); }
        self.ev.push(GameEvent::Popup { unit: to, text: if player { "Chilled" } else { "Frozen" }.into() });
    }

    /// Remember a debuff gained in the middle of a unit's own turn, so the end of that turn does not count.
    fn spare(&mut self, to: UnitId, id: &str, n: i32) { if self.acting == Some(to) { self.spared.push((id.into(), n)); } }

    /// Raw stack change: no Ward, no hooks.
    fn shift_status(&mut self, to: UnitId, id: &str, by: i32) {
        let now = self.c.unit(to).map_or(0, |u| u.status(id));
        self.shift_status_to(to, id, now.saturating_add(by));
    }
    fn shift_status_to(&mut self, to: UnitId, id: &str, n: i32) {
        let Some(d) = self.db.statuses.get(id) else { return };
        let Some(u) = self.unit(to) else { return };
        let had = u.status(id);
        let mut n = n.clamp(-999, 999);
        if !d.can_go_negative { n = n.max(0); }
        if !d.stacks { n = n.min(1); }
        if let Some(m) = d.max { n = n.min(m); }
        if n == had { return; }
        if n == 0 {
            // A status that comes back this turn has already done its "once per turn".
            if let Some(i) = u.statuses.iter().position(|s| s.id == id) {
                let mut hooks = u.statuses.remove(i).hooks;
                hooks.iter_mut().for_each(|h| h.count = 0);
                if hooks.iter().any(|h| h.turn || h.combat) { u.spent.push((id.into(), hooks)); }
            }
        }
        else if let Some(s) = u.statuses.iter_mut().find(|s| s.id == id) { s.n = n; }
        else {
            let hooks = u.spent.iter().position(|s| s.0 == id).map(|i| u.spent.remove(i).1).unwrap_or_default();
            u.statuses.push(StatusInst { id: id.into(), n, fresh: false, hooks });
        }
        self.ev.push(GameEvent::StatusChanged { unit: to, status: id.into(), delta: n - had, now: n });
    }

    // ------------------------------------------------------------ cards

    fn reshuffle_if_empty(&mut self, p: PlayerId) {
        let Some(f) = self.fighter(p) else { return };
        if !f.draw.is_empty() || f.discard.is_empty() { return; }
        let mut pile = std::mem::take(&mut f.discard);
        let unit = f.unit;
        if let Some(pl) = self.player(p) { pile.shuffle(&mut pl.draw_rng); }
        if let Some(f) = self.fighter(p) { f.draw = pile; }
        self.ev.push(GameEvent::Shuffled { player: p });
        self.fire(Trigger::Shuffled, unit, Info::default());
    }

    /// Returns how many cards were drawn.
    fn draw(&mut self, p: PlayerId, n: i32) -> i32 {
        let mut drawn = vec![];
        for _ in 0..n.clamp(0, 50) {
            if self.c.fighter(p).is_none_or(|f| f.hand.len() >= HAND_MAX || !self.c.alive(f.unit)) { break; }
            self.reshuffle_if_empty(p);
            let Some(f) = self.fighter(p) else { break };
            let Some(c) = f.draw.pop() else { break };
            drawn.push(c.uid);
            f.hand.push(c);
        }
        if drawn.is_empty() { return 0; }
        if let Some(f) = self.fighter(p) { f.drawn += drawn.len() as i32; }
        for uid in &drawn { self.price_drawn(p, *uid); }
        self.ev.push(GameEvent::CardsDrawn { player: p, cards: drawn.clone() });
        for uid in &drawn {
            let Some(f) = self.c.fighter(p) else { break };
            let (unit, card) = (f.unit, f.card(*uid).cloned());
            self.fire_card(Trigger::ThisDrawn, p, *uid);
            self.fire(Trigger::CardDrawn, unit, Info { card, ..Info::default() });
        }
        drawn.len() as i32
    }

    /// Gusts: a stack of each `DrawnCost` status goes into the drawn card's price.
    fn price_drawn(&mut self, p: PlayerId, uid: CardUid) {
        let Some(unit) = self.c.fighter(p).map(|f| f.unit) else { return };
        let gusts: Vec<(Id, i32)> = self.c.unit(unit).map(|u| u.statuses.iter().filter(|s| s.n > 0).filter_map(|s| {
            self.db.statuses.get(&s.id)?.modifiers.iter().find_map(|m| match m { Modifier::DrawnCost(v) => Some((s.id.clone(), *v)), _ => None })
        }).collect()).unwrap_or_default();
        for (id, by) in gusts {
            if let Some(c) = self.fighter(p).and_then(|f| f.card_mut(uid)) { c.cost_turn = (c.cost_turn + by).clamp(-99, 99); }
            self.shift_status(unit, &id, -1);
        }
    }

    fn add_card(&mut self, p: PlayerId, c: Card, pile: Pile) {
        let Some(f) = self.fighter(p) else { return };
        let (uid, id) = (c.uid, c.id.clone());
        let pile = if pile == Pile::Hand && f.hand.len() >= HAND_MAX { Pile::Discard } else { pile };
        if pile == Pile::Draw {
            let len = f.draw.len();
            let at = self.player(p).map_or(0, |x| x.draw_rng.random_range(0..=len));
            if let Some(f) = self.fighter(p) { f.draw.insert(at.min(f.draw.len()), c); }
        } else { f.pile_mut(pile).push(c); }
        self.ev.push(GameEvent::CardAdded { player: p, id: id.clone(), pile });
        if pile == Pile::Hand { self.ev.push(GameEvent::CardMoved { player: p, card: uid, id, to: pile }); }
    }

    /// Take a card out of whichever pile holds it.
    fn take_card(&mut self, p: PlayerId, uid: CardUid) -> Option<Card> {
        let f = self.fighter(p)?;
        for pile in [Pile::Hand, Pile::Draw, Pile::Discard, Pile::Exhaust] {
            let v = f.pile_mut(pile);
            if let Some(i) = v.iter().position(|c| c.uid == uid) { return Some(v.remove(i)); }
        }
        None
    }

    fn exhaust_card(&mut self, p: PlayerId, uid: CardUid) {
        let Some(c) = self.take_card(p, uid) else { return };
        let Some(f) = self.fighter(p) else { return };
        let unit = f.unit;
        f.exhaust.push(c.clone());
        self.ev.push(GameEvent::CardMoved { player: p, card: uid, id: c.id.clone(), to: Pile::Exhaust });
        self.fire_card(Trigger::ThisExhausted, p, uid);
        self.fire(Trigger::CardExhausted, unit, Info { card: Some(c), ..Info::default() });
    }

    /// Select cards for a card-moving effect: asks when it is a real choice.
    fn pick(&mut self, act: PickAct, how: &Pick, from: Pile, filter: &CardFilter, f: &mut Frame) -> Option<Ask> {
        let db = self.db;
        f.ctx.last_cards = 0;
        let x = self.look().fighter(f.ctx.me)?;
        let p = x.player;
        let mut cards: Vec<Card> = x.pile(from).iter().filter(|c| self.look().fits(x.unit, c, filter) && (act != PickAct::Upgrade || c.upgradable(db))).cloned().collect();
        if cards.is_empty() { return None; }
        let len = cards.len() as i32;
        let (min, max) = match how {
            Pick::All => (len, len),
            Pick::Random(n) => {
                cards = sample(&mut self.player(p)?.draw_rng, &cards, (*n).max(0) as usize);
                let n = cards.len() as i32;
                (n, n)
            }
            Pick::Choose(n) => ((*n).clamp(0, len), (*n).clamp(0, len)),
            Pick::UpTo(n) => (0, (*n).clamp(0, len)),
        };
        if max == 0 { return None; }
        if min as usize == cards.len() { self.perform(act, cards, f); return None; }
        // Never reveal the draw order.
        if from == Pile::Draw { cards.sort_by(|a, b| (&a.id, a.up, a.uid).cmp(&(&b.id, b.up, b.uid))); }
        let verb = match act {
            PickAct::Discard => "discard", PickAct::Exhaust => "Exhaust", PickAct::Upgrade => "upgrade", PickAct::Duplicate => "copy",
            PickAct::Cost { by, .. } if by < 0 => "make cheaper", PickAct::Cost { .. } => "make dearer",
            PickAct::Move(Pile::Hand) | PickAct::Take { .. } => "put into your hand", PickAct::Move(Pile::Draw) => "put on top of your draw pile",
            PickAct::Move(Pile::Discard) => "put into your discard pile", PickAct::Move(Pile::Exhaust) => "Exhaust",
        };
        let what = match (min == max, max) { (true, 1) => "a card".into(), (true, n) => format!("{n} cards"), (false, 1) => "up to 1 card".into(), (false, n) => format!("up to {n} cards") };
        Some(Ask { act, prompt: format!("Choose {what} to {verb}"), options: cards, min, max })
    }

    fn perform(&mut self, act: PickAct, cards: Vec<Card>, f: &mut Frame) {
        let db = self.db;
        f.ctx.last_cards = 0;
        let Some((p, unit)) = self.look().fighter(f.ctx.me).map(|x| (x.player, x.unit)) else { return };
        for picked in cards {
            let uid = picked.uid;
            if let PickAct::Take { free } = act {
                self.add_card(p, Card { free, ..picked }, Pile::Hand);
                f.ctx.last_cards += 1;
                continue;
            }
            // The card may have moved while its owner was thinking.
            let Some(x) = self.fighter(p) else { return };
            if x.limbo.iter().any(|c| c.uid == uid) || x.card(uid).is_none() { continue; }
            match act {
                PickAct::Discard => {
                    let Some(c) = self.take_card(p, uid) else { continue };
                    if let Some(x) = self.fighter(p) { x.discard.push(c.clone()); x.dropped += 1; }
                    self.ev.push(GameEvent::CardMoved { player: p, card: uid, id: c.id.clone(), to: Pile::Discard });
                    self.fire_card(Trigger::ThisDiscarded, p, uid);
                    self.fire(Trigger::CardDiscarded, unit, Info { card: Some(c), ..Info::default() });
                }
                PickAct::Exhaust | PickAct::Move(Pile::Exhaust) => self.exhaust_card(p, uid),
                PickAct::Move(to) => {
                    if to == Pile::Hand && x.hand.len() >= HAND_MAX { continue; }
                    let back = matches!(to, Pile::Hand | Pile::Draw) && x.discard.iter().chain(&x.exhaust).any(|c| c.uid == uid);
                    let Some(c) = self.take_card(p, uid) else { continue };
                    let id = c.id.clone();
                    if let Some(x) = self.fighter(p) { x.pile_mut(to).push(c.clone()); }
                    self.ev.push(GameEvent::CardMoved { player: p, card: uid, id, to });
                    if back {
                        self.fire_card(Trigger::ThisReturned, p, uid);
                        self.fire(Trigger::CardReturned, unit, Info { card: Some(c), ..Info::default() });
                    }
                }
                PickAct::Upgrade => if let Some(c) = x.card_mut(uid) && c.upgradable(db) { c.up += 1; },
                PickAct::Duplicate => {
                    let Some(c) = x.card(uid).cloned() else { continue };
                    let copy = Card { uid: self.new_uid(), hooks: vec![], played: 0, ..c };
                    self.add_card(p, copy, Pile::Hand);
                }
                PickAct::Cost { by, combat } => if let Some(c) = x.card_mut(uid) {
                    let n = if combat { &mut c.cost_combat } else { &mut c.cost_turn };
                    *n = (*n + by).clamp(-99, 99);
                },
                PickAct::Take { .. } => {}
            }
            f.ctx.last_cards += 1;
        }
    }
}

/// Does this card repeat others? Such a card is never repeated itself.
fn repeats(v: &[Effect]) -> bool {
    v.iter().any(|e| match e {
        Effect::RepeatLastTurn { .. } => true,
        Effect::If { then, otherwise, .. } => repeats(then) || repeats(otherwise),
        Effect::Repeat { effects, .. } => repeats(effects),
        _ => false,
    })
}
