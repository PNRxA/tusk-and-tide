//! Read-only rules maths: who is selected, how much, and what the numbers are after modifiers.
use super::*;

/// Everything an effect can refer to while it resolves.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Ctx {
    pub me: UnitId,
    pub kind: CtxKind,
    pub target: Option<UnitId>,
    pub source: Option<UnitId>,
    /// The card being played or whose hook this is.
    pub card: Option<CardUid>,
    /// The card a trigger is about.
    pub subject: Option<Card>,
    pub status: Option<Id>,
    pub x: i32,
    pub stacks: i32,
    pub trigger: i32,
    pub last_damage: i32,
    pub last_cards: i32,
    pub killed: bool,
    pub times_played: i32,
    /// Added to Damage and Block numbers (GrowSelf) and to Damage only (endless upgrades).
    pub grow: i32,
    pub bonus: i32,
    pub depth: u8,
    /// Status whose hook this is.
    pub via: Option<Id>,
}
#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
pub enum CtxKind { #[default] Hook, Card, Potion, Move, /** last words: runs although the owner is dead */ Dying }

pub fn scale(n: i32, pct: i32) -> i32 { (i64::from(n) * i64::from(pct) / 100).clamp(-i64::from(BIG), i64::from(BIG)) as i32 }

/// Read-only access to a fight.
#[derive(Clone, Copy)]
pub struct Look<'a> { pub c: &'a Combat, pub players: &'a [Player], pub db: &'static Content }

impl<'a> Look<'a> {
    pub fn unit(self, id: UnitId) -> Option<&'a Unit> { self.c.units.iter().find(|u| u.id == id) }
    pub fn player(self, id: PlayerId) -> Option<&'a Player> { self.players.iter().find(|p| p.id == id) }
    pub fn fighter(self, unit: UnitId) -> Option<&'a Fighter> { self.c.fighters.iter().find(|f| f.unit == unit) }
    fn living(self, enemies: bool) -> impl Iterator<Item = &'a Unit> { self.c.units.iter().filter(move |u| u.alive && u.player.is_none() == enemies) }

    /// Passive modifiers on a unit with their multiplier (status stacks, 1 for relics).
    pub fn mods(self, unit: UnitId) -> Vec<(&'static Modifier, i32)> {
        let mut out = vec![];
        let Some(u) = self.unit(unit) else { return out };
        for s in &u.statuses {
            if let Some(d) = self.db.statuses.get(&s.id) { out.extend(d.modifiers.iter().map(|m| (m, s.n))); }
        }
        if let Some(p) = u.player.and_then(|p| self.player(p)) { out.extend(p.modifiers(self.db).map(|m| (m, 1))); }
        out
    }
    pub fn sum(self, unit: UnitId, f: impl Fn(&Modifier) -> Option<i32>) -> i32 {
        self.mods(unit).into_iter().filter_map(|(m, n)| f(m).map(|v| v.saturating_mul(n))).fold(0, i32::saturating_add)
    }

    /// Random selectors resolve to their first candidate here; `Fight::who` rolls them.
    pub fn who(self, w: &Who, ctx: &Ctx) -> Vec<UnitId> {
        let Some(me) = self.unit(ctx.me) else { return vec![] };
        let is_player = me.player.is_some();
        let ids = |enemies: bool| self.living(enemies).map(|u| u.id).collect::<Vec<_>>();
        let extreme = |enemies: bool, low: bool| {
            let it = self.living(enemies);
            let u = if low { it.min_by_key(|u| u.hp) } else { it.min_by_key(|u| -u.hp) };
            u.map(|u| vec![u.id]).unwrap_or_default()
        };
        let one = |u: Option<UnitId>| u.filter(|u| self.unit(*u).is_some_and(|u| u.alive)).into_iter().collect::<Vec<_>>();
        match w {
            Who::Me => vec![me.id],
            Who::Target if ctx.kind == CtxKind::Move => ids(false),
            Who::Target => one(ctx.target.or(ctx.source)),
            Who::Source => one(ctx.source),
            Who::AllFoes => ids(is_player),
            Who::RandomFoe => ids(is_player).into_iter().take(1).collect(),
            Who::LowestHpFoe => extreme(is_player, true),
            Who::HighestHpFoe => extreme(is_player, false),
            Who::AllAllies => ids(!is_player),
            Who::OtherAllies => ids(!is_player).into_iter().filter(|x| *x != me.id).collect(),
            Who::RandomAlly => ids(!is_player).into_iter().take(1).collect(),
            Who::LowestHpAlly => extreme(!is_player, true),
        }
    }

    pub fn amount(self, a: &Amount, ctx: &Ctx) -> i32 {
        let sum = |w: &Who, f: &dyn Fn(&Unit) -> i32| self.who(w, ctx).into_iter().filter_map(|u| self.unit(u)).map(f).fold(0, i32::saturating_add);
        let f = self.fighter(ctx.me);
        let v = match a {
            Amount::N(n) => *n,
            Amount::X => ctx.x,
            Amount::Stacks => ctx.stacks,
            Amount::Trigger => ctx.trigger,
            Amount::StatusOf(w, s) => sum(w, &|u| u.status(s)),
            Amount::BlockOf(w) => sum(w, &|u| u.block),
            Amount::HpLostOf(w) => sum(w, &|u| u.hp_lost),
            Amount::CountOf(w) => self.who(w, ctx).len() as i32,
            Amount::CardsInPile(p) => f.map_or(0, |f| f.pile(*p).len() as i32),
            Amount::CardsMatching(p, flt) => f.map_or(0, |f| f.pile(*p).iter().filter(|c| self.fits(f.unit, c, flt)).count() as i32),
            Amount::CardsPlayedThisTurn => f.map_or(0, |f| f.played),
            Amount::AttacksPlayedThisTurn => f.map_or(0, |f| f.attacks),
            Amount::SkillsPlayedThisTurn => f.map_or(0, |f| f.skills),
            Amount::CardsDrawnThisTurn => f.map_or(0, |f| f.drawn),
            Amount::CardsDiscardedThisTurn => f.map_or(0, |f| f.dropped),
            Amount::PlayedThisTurn(flt) => f.map_or(0, |f| f.plays.iter().filter(|c| self.fits(f.unit, c, flt)).count() as i32),
            Amount::PlayedLastTurn(flt) => f.map_or(0, |f| f.before.iter().filter(|c| self.fits(f.unit, c, flt)).count() as i32),
            Amount::TimesPlayed => ctx.times_played,
            Amount::LastDamage => ctx.last_damage,
            Amount::LastCards => ctx.last_cards,
            Amount::Energy => f.map_or(0, |f| f.energy),
            Amount::Turn => self.c.turn,
            Amount::Add(v) => v.iter().map(|x| self.amount(x, ctx)).fold(0, i32::saturating_add),
            Amount::Mul(x, n) => self.amount(x, ctx).saturating_mul(*n),
            Amount::Div(x, n) => self.amount(x, ctx).checked_div(*n).unwrap_or(0),
        };
        v.clamp(-BIG, BIG)
    }

    pub fn cond(self, c: &Cond, ctx: &Ctx, roll: &mut dyn FnMut(i32) -> bool) -> bool {
        let any = |w: &Who, f: &dyn Fn(&Unit) -> bool| self.who(w, ctx).into_iter().filter_map(|u| self.unit(u)).any(f);
        match c {
            Cond::HpBelowPct(w, p) => any(w, &|u| i64::from(u.hp) * 100 < i64::from(u.max_hp) * i64::from(*p)),
            Cond::Has(w, s) => any(w, &|u| u.status(s) != 0),
            Cond::StatusAtLeast(w, s, n) => any(w, &|u| u.status(s) >= *n),
            Cond::HasBlock(w) => any(w, &|u| u.block > 0),
            Cond::IntendsAttack(w) => any(w, &|u| self.intends_attack(u)),
            Cond::JustAttacked(w) => any(w, &|u| self.just_attacked(u)),
            Cond::Killed => ctx.killed,
            Cond::AtLeast(a, n) => self.amount(a, ctx) >= *n,
            Cond::HandEmpty => self.fighter(ctx.me).is_none_or(|f| f.hand.is_empty()),
            Cond::Chance(p) => roll(*p),
            Cond::CardIs(f) => {
                // An enemy asks about the card of whoever played it.
                let owner = if self.fighter(ctx.me).is_some() { ctx.me } else { ctx.source.unwrap_or(ctx.me) };
                ctx.subject.as_ref().is_some_and(|c| self.fits(owner, c, f))
            }
            Cond::StatusIs(s) => ctx.status.as_ref() == Some(s),
            Cond::Party(n) => self.players.len() as i32 >= *n,
            Cond::Hero(class) => self.c.fighters.iter().any(|f| self.player(f.player).is_some_and(|p| p.class == *class)),
            Cond::Plays(w, class) => any(w, &|u| u.player.and_then(|p| self.player(p)).is_some_and(|p| p.class == *class)),
            Cond::Not(c) => !self.cond(c, ctx, roll),
            Cond::All(v) => v.iter().all(|c| self.cond(c, ctx, roll)),
            Cond::Any(v) => v.iter().any(|c| self.cond(c, ctx, roll)),
        }
    }

    pub fn intends_attack(self, u: &Unit) -> bool {
        self.next_move(u).is_some_and(attacks) && self.can_act(u.id)
    }
    /// A stunned enemy keeps the move it could not make; one that changes phase has its next move already.
    fn just_attacked(self, u: &Unit) -> bool {
        (u.next.is_none() || self.can_act(u.id))
            && u.last.last().and_then(|id| self.db.enemies.get(&u.sprite)?.moves.iter().find(|m| m.id == *id)).is_some_and(attacks)
    }
    pub fn next_move(self, u: &Unit) -> Option<&'static Move> {
        let id = u.next.as_ref()?;
        self.db.enemies.get(&u.sprite)?.moves.iter().find(|m| m.id == *id)
    }
    /// False while Stunned.
    pub fn can_act(self, u: UnitId) -> bool { !self.mods(u).iter().any(|(m, n)| **m == Modifier::Stunned && *n > 0) }

    /// Chill needed to stun this unit. Elites and bosses harden after every freeze.
    pub fn chill_limit(self, u: &Unit) -> i32 {
        if u.player.is_none() && matches!(self.c.tier, Tier::Elite | Tier::Boss) { 5 + 3 * u.freezes } else { 5 }
    }

    // ------------------------------------------------------------ numbers

    /// A number written on a card or move, before anyone's modifiers.
    pub fn base_damage(self, a: &Amount, ctx: &Ctx) -> i32 {
        let n = self.amount(a, ctx) + ctx.grow + ctx.bonus;
        let enemy = self.unit(ctx.me).is_some_and(|u| u.player.is_none());
        let pct = self.c.enemy_damage_pct;
        if !enemy || n <= 0 || pct == 0 { n } else if pct > 0 { n + scale(n, pct).max(1) } else { (n + scale(n, pct)).max(1) }
    }
    /// Hits of an attack. Enemies of later loops add some to those that hit more than once.
    pub fn hits(self, times: &Amount, ctx: &Ctx) -> i32 {
        let n = self.amount(times, ctx);
        if n > 1 && self.unit(ctx.me).is_some_and(|u| u.player.is_none()) { n + self.c.extra_hits } else { n }
    }

    /// Outgoing half of the damage formula, in 1/10000ths.
    fn outgoing(self, from: UnitId, base: i32, card: Option<&Card>, kind: CtxKind) -> i64 {
        let mut flat = i64::from(base);
        let mods = if kind == CtxKind::Potion { vec![] } else { self.mods(from) };
        for (m, n) in &mods {
            match m {
                Modifier::DamageDealt(v) => flat += i64::from(*v) * i64::from(*n),
                Modifier::CardDamage(f, v) if card.is_some_and(|c| self.fits(from, c, f)) => flat += i64::from(*v) * i64::from(*n),
                _ => {}
            }
        }
        let mut v = flat.max(0) * 10_000;
        for (m, _) in &mods { if let Modifier::DamageDealtPct(p) = m { v = (v * i64::from(100 + p) / 100).clamp(0, 1 << 40); } }
        v
    }

    /// Damage of one attack hit before Block. `to` None = as printed on the card.
    pub fn hit(self, from: UnitId, to: Option<UnitId>, base: i32, card: Option<&Card>, kind: CtxKind) -> i32 {
        let mut n = self.outgoing(from, base, card, kind) / 10_000;
        if let Some(to) = to {
            let mods = self.mods(to);
            for (m, k) in &mods { if let Modifier::DamageTaken(v) = m { n += i64::from(*v) * i64::from(*k); } }
            n = n.max(0);
            for (m, _) in &mods { if let Modifier::DamageTakenPct(p) = m { n = (n * i64::from(100 + p) / 100).clamp(0, 1 << 40); } }
            n = self.after_cap(to, n.min(i64::from(BIG)) as i32).into();
        }
        n.clamp(0, i64::from(BIG)) as i32
    }

    /// Per-hit cap, then the half damage courtesy for disconnected players.
    pub fn after_cap(self, to: UnitId, mut n: i32) -> i32 {
        for (m, k) in self.mods(to) { if let Modifier::DamageTakenCap(c) = m && k > 0 { n = n.min(*c); } }
        let away = self.unit(to).and_then(|u| u.player).and_then(|p| self.player(p)).is_some_and(|p| !p.connected);
        if away && self.c.side == Side::Enemies { n / 2 } else { n }
    }

    /// Block from a card or enemy move after the actor's modifiers.
    pub fn block(self, from: UnitId, base: i32, kind: CtxKind) -> i32 {
        let mut n = i64::from(base);
        if matches!(kind, CtxKind::Card | CtxKind::Move) {
            let mods = self.mods(from);
            for (m, k) in &mods { if let Modifier::BlockGained(v) = m { n += i64::from(*v) * i64::from(*k); } }
            n = n.max(0) * 10_000;
            for (m, _) in &mods { if let Modifier::BlockGainedPct(p) = m { n = (n * i64::from(100 + p) / 100).clamp(0, 1 << 40); } }
            n /= 10_000;
        }
        if self.unit(from).is_some_and(|u| u.player.is_none()) { n = n * i64::from(100 + tune::COOP_BLOCK_PCT * (self.c.party - 1)) / 100; }
        n.clamp(0, i64::from(BIG)) as i32
    }

    /// HP one unit gets from a heal of `me`. Fixed numbers of enemies grow with the party like
    /// their HP does; numbers taken from damage dealt already have.
    pub fn healing(self, me: UnitId, a: &Amount, ctx: &Ctx) -> i32 {
        let n = self.amount(a, ctx);
        if a.derived() { n } else { scale(n, self.heal_pct(me)) }
    }
    pub fn heal_pct(self, unit: UnitId) -> i32 { if self.unit(unit).is_some_and(|u| u.player.is_none()) { self.c.hp_pct } else { 100 } }

    /// Party size for enemies, 1 for players.
    pub fn crowd(self, unit: UnitId) -> i32 { if self.unit(unit).is_some_and(|u| u.player.is_none()) { self.c.party.max(1) } else { 1 } }

    pub fn max_energy(self, unit: UnitId) -> i32 { (3 + self.sum(unit, |m| match m { Modifier::EnergyPerTurn(v) => Some(*v), _ => None })).clamp(0, 99) }

    /// `Card::own_cost` for this hero: where every card has the same price, that is its printed cost.
    fn own_cost(self, unit: UnitId, card: &Card) -> Option<i32> {
        let own = card.own_cost(self.db)?;
        if card.free || !matches!(card.face(self.db)?.cost, Cost::E(_)) { return Some(own); }
        let fixed = self.mods(unit).into_iter().find_map(|(m, _)| match m { Modifier::EveryCardCosts(n) => Some(*n), _ => None });
        Some(fixed.map_or(own, |n| (n + card.cost_turn + card.cost_combat).max(0)))
    }
    /// `Card::matches` for a card of this hero in a fight, by the cost it really has.
    pub fn fits(self, unit: UnitId, card: &Card, f: &CardFilter) -> bool {
        match f {
            CardFilter::CostAtMost(n) => self.own_cost(unit, card).is_some_and(|c| c <= *n),
            CardFilter::CostAtLeast(n) => self.own_cost(unit, card).is_some_and(|c| c >= *n),
            CardFilter::Not(f) => !self.fits(unit, card, f),
            f => card.matches(self.db, f),
        }
    }

    /// None = X or unplayable.
    pub fn cost(self, f: &Fighter, card: &Card) -> Option<i32> {
        let own = self.own_cost(f.unit, card)?;
        if card.free { return Some(0); }
        let delta = self.sum(f.unit, |m| match m { Modifier::CardCost(flt, v) if self.fits(f.unit, card, flt) => Some(*v), _ => None });
        Some(own.saturating_add(delta).clamp(0, 99))
    }

    /// Living units this card or potion may be aimed at.
    pub fn targets(self, t: Targeting, me: UnitId) -> Vec<UnitId> {
        match t {
            Targeting::None => vec![],
            Targeting::Enemy => self.living(true).map(|u| u.id).collect(),
            Targeting::Ally => self.living(false).map(|u| u.id).filter(|u| *u != me).collect(),
            Targeting::Player => self.living(false).map(|u| u.id).collect(),
        }
    }

    /// Why a card in hand cannot be played now.
    pub fn why_not(self, f: &Fighter, card: &Card) -> Option<&'static str> {
        let Some(face) = card.face(self.db) else { return Some("Unknown card") };
        if face.keywords.contains(&Keyword::Unplayable) || face.cost == Cost::None { return Some("Unplayable"); }
        if self.c.side != Side::Players { return Some("Not your turn"); }
        if !self.can_act(f.unit) { return Some("You are Stunned"); }
        if self.mods(f.unit).iter().any(|(m, n)| *n > 0 && matches!(m, Modifier::CantPlay(flt) if self.fits(f.unit, card, flt))) {
            return Some("You cannot play this kind of card");
        }
        if self.cost(f, card).is_some_and(|c| c > f.energy) { return Some("Not enough Energy"); }
        if f.played >= tune::MAX_PLAYS { return Some("Worn out until next turn"); }
        if face.targeting != Targeting::None && self.targets(face.targeting, f.unit).is_empty() { return Some("No one to target"); }
        None
    }

    pub fn card_ctx(self, f: &Fighter, card: &Card) -> Ctx {
        Ctx {
            me: f.unit, kind: CtxKind::Card, card: Some(card.uid), subject: Some(card.clone()), stacks: 1, times_played: card.played, grow: card.grow,
            bonus: card.face(self.db).map_or(0, |x| x.bonus), x: f.energy.max(0), ..Ctx::default()
        }
    }

    /// Damage a card deals to `ctx.target`, before Block: only what is aimed at it, not what hits everybody or somebody at random.
    /// Taken as things stand now: of what the card changes along the way, only `foresee` and how much `Discard(All)` discards is counted in.
    pub fn aimed_hits(self, effects: &[Effect], card: &Card, ctx: &Ctx) -> Vec<HitView> {
        let mut out = vec![];
        // What comes after the last hit changes nothing here, and a copy of the fight costs time.
        let end = effects.iter().rposition(|e| matches!(e, Effect::Damage { .. } | Effect::RawDamage { .. } | Effect::If { .. } | Effect::Repeat { .. })).map_or(0, |i| i + 1);
        if let Some(to) = ctx.target { self.aim(&effects[..end], card, to, &mut ctx.clone(), &mut None, &mut out); }
        out
    }
    fn aim(self, v: &[Effect], card: &Card, to: UnitId, ctx: &mut Ctx, ahead: &mut Option<Combat>, out: &mut Vec<HitView>) {
        for e in v {
            let now = self.at(ahead);
            let (base, damage, times) = match e {
                Effect::Damage { amount, times, to: Who::Target } => (
                    now.amount(amount, ctx) + ctx.bonus, now.hit(ctx.me, Some(to), now.base_damage(amount, ctx), Some(card), ctx.kind), now.hits(times, ctx).clamp(0, 99)),
                Effect::RawDamage { amount, to: Who::Target } => { let n = now.amount(amount, ctx).max(0); (n, now.after_cap(to, n), 1) }
                Effect::If { cond, then, otherwise } => {
                    let v = if now.cond(cond, ctx, &mut |_| false) { then } else { otherwise };
                    let before = cond.unsure().then(|| ahead.clone());
                    self.aim(v, card, to, ctx, ahead, out);
                    if let Some(before) = before { *ahead = before; }
                    continue;
                }
                Effect::Repeat { times, effects } => { for _ in 0..now.amount(times, ctx).clamp(0, 50) { self.aim(effects, card, to, ctx, ahead, out); } continue; }
                Effect::Discard { pick: Pick::All, filter } => {
                    ctx.last_cards = self.fighter(ctx.me).map_or(0, |f| f.hand.iter().filter(|c| c.uid != card.uid && self.fits(f.unit, c, filter)).count() as i32);
                    continue;
                }
                _ => { self.foresee(e, ctx, ahead); continue; }
            };
            match out.last_mut() {
                _ if times <= 0 => {}
                Some(h) if (h.damage, h.base) == (damage, base) => h.times += times,
                _ => out.push(HitView { damage, base, times }),
            }
        }
    }

    /// The fight as the effects before this one leave it, see `foresee`.
    pub(crate) fn at(self, ahead: &'a Option<Combat>) -> Look<'a> { Look { c: ahead.as_ref().unwrap_or(self.c), ..self } }
    /// Carry into `ahead` what `e` surely does to the statuses of its hero or party, so that what follows counts it.
    /// Hooks that answer to it are left out: they may draw cards or roll dice.
    pub(crate) fn foresee(self, e: &Effect, ctx: &Ctx, ahead: &mut Option<Combat>) {
        match e {
            Effect::Apply { to, .. } | Effect::Remove { to, .. } | Effect::MultiplyStatus { to, .. } if matches!(to, Who::Me | Who::AllAllies | Who::OtherAllies) =>
                Fight::rehearse(ahead.get_or_insert_with(|| self.c.clone()), self.players, self.db, e, ctx),
            Effect::If { cond, then, otherwise } if !cond.unsure() =>
                for e in if self.at(ahead).cond(cond, ctx, &mut |_| false) { then } else { otherwise } { self.foresee(e, ctx, ahead); },
            Effect::Repeat { times, effects } => for _ in 0..self.at(ahead).amount(times, ctx).clamp(0, 50) { for e in effects { self.foresee(e, ctx, ahead); } },
            _ => {}
        }
    }

    /// (per-hit damage against `viewer`, hits) of a unit's next move.
    pub fn threat(self, u: &Unit, viewer: Option<UnitId>) -> Option<(i32, i32)> {
        let m = self.next_move(u)?;
        let ctx = Ctx { me: u.id, kind: CtxKind::Move, stacks: 1, ..Ctx::default() };
        let mut out = None;
        self.scan(&m.effects, &ctx, 1, viewer, &mut out);
        out.filter(|(_, hits)| *hits > 0)
    }
    fn scan(self, v: &[Effect], ctx: &Ctx, mult: i32, viewer: Option<UnitId>, out: &mut Option<(i32, i32)>) {
        for e in v {
            match e {
                Effect::Damage { amount, times, .. } => {
                    let n = self.hit(ctx.me, viewer, self.base_damage(amount, ctx), None, CtxKind::Move);
                    let t = self.hits(times, ctx).max(0).saturating_mul(mult);
                    match out {
                        None => *out = Some((n, t)),
                        Some((d, k)) if *d == n => *k += t,
                        // Different-sized hits: show the bigger number.
                        Some((d, k)) => if n * t > *d * *k { *out = Some((n, t)); },
                    }
                }
                Effect::If { cond, then, otherwise } => self.scan(if self.cond(cond, ctx, &mut |_| false) { then } else { otherwise }, ctx, mult, viewer, out),
                Effect::Repeat { times, effects } => self.scan(effects, ctx, mult.saturating_mul(self.amount(times, ctx).clamp(0, 50)), viewer, out),
                _ => {}
            }
        }
    }
}

fn attacks(m: &Move) -> bool { matches!(m.intent, Intent::Attack | Intent::AttackBuff | Intent::AttackDebuff | Intent::AttackDefend) }
