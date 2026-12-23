//! Turning state into what clients draw.
use crate::{combat::*, content::Content, describe::*, model::*, protocol::*, schema::*};

pub fn card_name(def: &CardDef, up: i32) -> String {
    match up { 0 => def.name.clone(), n if n > 1 => format!("{}+{n}", def.name), _ => format!("{}+", def.name) }
}

fn cost_number(c: Cost) -> i32 { match c { Cost::E(n) => n, Cost::X => -1, Cost::None => -2 } }

/// A card outside combat.
pub fn plain_card(db: &'static Content, card: &Card) -> CardView {
    let Some(f) = card.face(db) else { return missing(card) };
    CardView {
        uid: card.uid, id: card.id.clone(), name: card_name(f.def, card.up), pool: f.def.pool, kind: f.def.kind, rarity: f.def.rarity, upgrades: card.up,
        cost: cost_number(f.cost), base_cost: cost_number(f.cost), text: card_text(db, &f, card.up, None), keywords: f.keywords.to_vec(), targeting: f.targeting,
        playable: false, why: None, flavor: f.def.flavor.clone(), glow: false, tags: f.def.tags.clone(), duo: f.def.duo, aimed: vec![],
    }
}
fn missing(card: &Card) -> CardView {
    CardView {
        uid: card.uid, id: card.id.clone(), name: card.id.clone(), pool: Pool::Neutral, kind: CardKind::Skill, rarity: Rarity::Special, upgrades: 0, cost: -2, base_cost: -2,
        text: String::new(), keywords: vec![], targeting: Targeting::None, playable: false, why: Some("Unknown card".into()), flavor: None, glow: false, tags: vec![], duo: None, aimed: vec![],
    }
}

pub fn relic_view(db: &'static Content, r: &Relic) -> RelicView {
    let Some(d) = db.relics.get(&r.id) else { return RelicView { id: r.id.clone(), name: r.id.clone(), text: String::new(), flavor: String::new(), rarity: Rarity::Special, counter: None, used_up: false } };
    let state = |i: usize| r.hooks.get(i).copied().unwrap_or_default();
    let counter = d.hooks.iter().enumerate().find(|(_, h)| h.every.is_some_and(|n| n > 1)).map(|(i, _)| state(i).count);
    let used_up = !d.hooks.is_empty() && d.modifiers.is_empty() && d.hooks.iter().enumerate().all(|(i, h)| (h.once_per_combat && state(i).combat) || (h.once_per_turn && state(i).turn));
    RelicView { id: d.id.clone(), name: d.name.clone(), text: d.text.clone(), flavor: d.flavor.clone(), rarity: d.rarity, counter, used_up }
}
pub fn relic_id_view(db: &'static Content, id: &str) -> RelicView { relic_view(db, &Relic { id: id.into(), hooks: vec![] }) }

pub fn potion_view(db: &'static Content, id: &str, usable: bool) -> PotionView {
    match db.potions.get(id) {
        Some(d) => PotionView { id: d.id.clone(), name: d.name.clone(), text: d.text.clone(), targeting: d.targeting, rarity: d.rarity, usable },
        None => PotionView { id: id.into(), name: id.into(), text: String::new(), targeting: Targeting::None, rarity: Rarity::Common, usable: false },
    }
}

impl Look<'_> {
    /// A card in someone's fight, with live numbers.
    pub fn card_view(self, f: &Fighter, card: &Card) -> CardView {
        let Some(face) = card.face(self.db) else { return missing(card) };
        let ctx = self.card_ctx(f, card);
        let glow = f.hand.iter().any(|c| c.uid == card.uid) && face.effects.iter().any(|e| matches!(e, Effect::If { cond, .. } if self.glows(cond, &ctx)));
        let why = self.why_not(f, card);
        CardView {
            uid: card.uid, id: card.id.clone(), name: card_name(face.def, card.up), pool: face.def.pool, kind: face.def.kind, rarity: face.def.rarity, upgrades: card.up,
            cost: match face.cost { Cost::X if card.free => 0, Cost::E(_) => self.cost(f, card).unwrap_or(0), c => cost_number(c) }, base_cost: cost_number(face.cost),
            text: card_text(self.db, &face, card.up, Some(Live { look: self, ctx, card })), keywords: face.keywords.to_vec(), targeting: face.targeting,
            playable: why.is_none(), why: why.map(Into::into), flavor: face.def.flavor.clone(), glow, tags: face.def.tags.clone(), duo: face.def.duo, aimed: vec![],
        }
    }

    /// `card_view` plus what the card would do to each enemy it can be aimed at.
    fn hand_view(self, f: &Fighter, card: &Card) -> CardView {
        let mut v = self.card_view(f, card);
        let Some(face) = card.face(self.db).filter(|x| x.targeting == Targeting::Enemy) else { return v };
        v.aimed = self.targets(face.targeting, f.unit).into_iter().filter_map(|unit| {
            let ctx = Ctx { target: Some(unit), ..self.card_ctx(f, card) };
            let hits = self.aimed_hits(face.effects, card, &ctx);
            let text = Some(card_text(self.db, &face, card.up, Some(Live { look: self, ctx, card }))).filter(|t| *t != v.text);
            (text.is_some() || !hits.is_empty()).then_some(AimedView { unit, text, hits })
        }).collect();
        v
    }

    /// Is a card's bonus condition met (against anyone)?
    fn glows(self, c: &Cond, ctx: &Ctx) -> bool {
        if mentions_luck(c) { return false; }
        if self.cond(c, ctx, &mut |_| false) { return true; }
        self.c.foes().into_iter().any(|t| self.cond(c, &Ctx { target: Some(t), ..ctx.clone() }, &mut |_| false))
    }

    pub fn unit_view(self, u: &Unit, viewer: Option<UnitId>) -> UnitView {
        let f = self.fighter(u.id);
        let away = u.player.and_then(|p| self.player(p)).is_some_and(|p| !p.connected);
        UnitView {
            id: u.id, name: u.name.clone(), sprite: if u.player.and_then(|p| self.player(p)).is_some_and(|p| p.story.alt && p.story.chapter >= 5) { format!("{}_alt", u.sprite) } else { u.form.as_ref().unwrap_or(&u.sprite).clone() }, player: u.player, hp: u.hp, max_hp: u.max_hp, block: u.block, alive: u.alive,
            statuses: u.statuses.iter().filter_map(|s| {
                let d = self.db.statuses.get(&s.id)?;
                Some(StatusView { id: s.id.clone(), name: d.name.clone(), kind: d.kind, amount: s.n, text: status_text(d, s.n, self.chill_limit(u), self.heal_pct(u.id), self.crowd(u.id)), show_amount: d.stacks })
            }).collect(),
            intent: if u.player.is_none() && u.alive { self.intent(u, viewer) } else { None },
            ready: f.is_some_and(|f| f.ready) || away, energy: f.map_or(0, |f| f.energy), hand_size: f.map_or(0, |f| f.hand.len() as i32),
        }
    }

    fn intent(self, u: &Unit, viewer: Option<UnitId>) -> Option<IntentView> {
        if !self.can_act(u.id) { return Some(IntentView { kind: Intent::Sleep, name: "Stunned".into(), damage: None, times: 0, text: "Skips its turn.".into() }); }
        let m = self.next_move(u)?;
        let hit = self.threat(u, viewer);
        Some(IntentView { kind: m.intent, name: m.name.clone(), damage: hit.map(|h| h.0), times: hit.map_or(0, |h| h.1), text: move_text(self.db, m, viewer.map(|v| (self, u, v))) })
    }

    pub fn combat_view(self, me: PlayerId) -> CombatView {
        let f = self.c.fighter(me);
        let unit = f.map(|f| f.unit);
        // Someone about to join still sees the fight, with intents aimed at the first hero.
        let viewer = unit.or(self.c.fighters.first().map(|f| f.unit));
        let hand = f.map(|f| f.hand.iter().map(|c| self.hand_view(f, c)).collect()).unwrap_or_default();
        let cards = |v: &[Card], sorted: bool| f.map(|f| {
            let mut v: Vec<&Card> = v.iter().collect();
            if sorted { v.sort_by(|a, b| (&a.id, a.up, a.uid).cmp(&(&b.id, b.up, b.uid))); }
            v.into_iter().map(|c| self.card_view(f, c)).collect::<Vec<_>>()
        }).unwrap_or_default();
        let pile = |p: Pile| f.map_or(&[][..], |f| f.pile(p).as_slice());
        CombatView {
            turn: self.c.turn, side: if self.c.side == Side::Players { "players" } else { "enemies" }.into(), tier: self.c.tier,
            encounter: self.db.encounters.get(&self.c.encounter).map_or(self.c.encounter.clone(), |e| e.name.clone()), me: unit.unwrap_or(0),
            energy: f.map_or(0, |f| f.energy), max_energy: unit.map_or(3, |u| self.max_energy(u)),
            hand, draw: cards(pile(Pile::Draw), true), discard: cards(pile(Pile::Discard), false), exhaust: cards(pile(Pile::Exhaust), false),
            allies: self.c.units.iter().filter(|u| u.player.is_some()).map(|u| self.unit_view(u, viewer)).collect(),
            enemies: self.c.units.iter().filter(|u| u.player.is_none() && u.alive).map(|u| self.unit_view(u, viewer)).collect(),
        }
    }

    pub fn ask_view(self, p: PlayerId) -> Option<ChoiceView> {
        let f = self.c.fighter(p)?;
        let Pending { ask, id, .. } = f.pending.as_ref()?;
        // Odd in a fight, even outside: see `Run::choice_view`.
        Some(ChoiceView {
            id: id.wrapping_mul(2) | 1,
            prompt: ask.prompt.clone(), min: ask.min, max: ask.max,
            options: ask.options.iter().map(|c| ChoiceOption::Card { card: self.card_view(f, f.card(c.uid).unwrap_or(c)) }).collect(),
        })
    }
}

fn mentions_luck(c: &Cond) -> bool {
    match c { Cond::Chance(_) | Cond::Killed => true, Cond::Not(c) => mentions_luck(c), Cond::All(v) | Cond::Any(v) => v.iter().any(mentions_luck), _ => false }
}
