//! Everything players gain and lose between fights: rewards, shops, event effects, relics.
use crate::{model::*, protocol::*, run::*, schema::*, tune};
use rand::Rng;

/// What an event option led to.
#[derive(Default)]
pub(crate) struct Outcome { pub page: Option<Id>, pub result: Option<String> }

impl Run {
    pub(crate) fn p(&mut self, id: PlayerId) -> Option<&mut Player> { self.players.iter_mut().find(|p| p.id == id) }
    pub(crate) fn pr(&self, id: PlayerId) -> Option<&Player> { self.players.iter().find(|p| p.id == id) }
    pub(crate) fn new_card(&mut self, id: &str, up: i32) -> Card { self.uid += 1; Card::new(self.uid, id, up) }

    // ------------------------------------------------------------ rolling

    fn card_pool(&self, pid: PlayerId, pool: Pool, rarity: Option<Rarity>, kind: Option<CardKind>, not: &[Id]) -> Vec<Id> {
        let solo = self.players.len() < 2;
        let bond = self.pr(pid).map_or(0, |p| p.bond);
        self.db.cards.values().filter(|c| {
            c.pool == pool && c.unlock <= bond && !(solo && c.coop_only) && kind.is_none_or(|k| c.kind == k) && !not.contains(&c.id) && c.duo.is_none_or(|d| self.players.iter().any(|o| o.id != pid && o.class == d))
                && match rarity { Some(r) => c.rarity == r, None => matches!(c.rarity, Rarity::Common | Rarity::Uncommon | Rarity::Rare) || matches!(pool, Pool::Curse | Pool::Status) }
        }).map(|c| c.id.clone()).collect()
    }

    fn roll_rarity(&mut self, pid: PlayerId, extra_rare: i32) -> Rarity {
        let more = self.rule_sum(|r| match r { Rule::RareChance(n) => Some(*n), _ => None });
        let Some(p) = self.p(pid) else { return Rarity::Common };
        let rare = (tune::CARD_RARITY.2 + p.rare_pity + extra_rare + more).clamp(0, 100);
        let r = p.rng.random_range(0..100);
        if r < rare { p.rare_pity = -5; Rarity::Rare } else if r < rare + tune::CARD_RARITY.1 { Rarity::Uncommon } else { p.rare_pity = (p.rare_pity + 1).min(40); Rarity::Common }
    }

    /// Distinct cards for a card reward.
    pub(crate) fn roll_cards(&mut self, pid: PlayerId, pool: Option<Pool>, rarity: Option<Rarity>, upgraded: bool, extra_rare: i32) -> Vec<Card> {
        let Some(p) = self.pr(pid) else { return vec![] };
        let pool = pool.unwrap_or(class_pool(p.class));
        let rarity = self.forced_rarity().or(rarity);
        let upgraded = upgraded || self.has_rule(&Rule::CardsUpgraded);
        let n = (3 + p.sum(self.db, |m| match m { Modifier::CardRewardChoices(n) => Some(*n), _ => None })).clamp(1, 6);
        let up_chance = match self.act + 3 * self.loop_ { 1 => 0, 2 => 25, _ => 50 } / if self.cfg.extinction >= 12 { 2 } else { 1 };
        let mut ids: Vec<Id> = vec![];
        for _ in 0..n {
            let r = match rarity { Some(r) => r, None => self.roll_rarity(pid, extra_rare) };
            let mut options = self.card_pool(pid, pool, Some(r), None, &ids);
            if options.is_empty() { options = self.card_pool(pid, pool, None, None, &ids); }
            let Some(p) = self.p(pid) else { break };
            if let Some(id) = pick(&mut p.rng, &options) { ids.push(id.clone()); }
        }
        ids.into_iter().map(|id| {
            let rare = self.db.cards.get(&id).is_some_and(|c| c.rarity == Rarity::Rare);
            let lucky = self.p(pid).is_some_and(|p| percent(&mut p.rng, up_chance)) && !rare;
            let mut c = self.new_card(&id, 0);
            if (upgraded || lucky) && c.upgradable(self.db) { c.up = 1; }
            c
        }).collect()
    }

    /// A relic this player does not own; `None` rarity rolls common/uncommon/rare.
    pub(crate) fn roll_relic(&mut self, pid: PlayerId, rarity: Option<Rarity>, not: &[Id]) -> Option<Id> {
        let db = self.db;
        let solo = self.players.len() < 2;
        let p = self.p(pid)?;
        let r = rarity.unwrap_or(match p.rng.random_range(0..100) { 0..50 => Rarity::Common, 50..83 => Rarity::Uncommon, _ => Rarity::Rare });
        let own = class_pool(p.class);
        let of = |p: &Player, ok: &dyn Fn(Rarity) -> bool| db.relics.values().filter(|x| {
            ok(x.rarity) && x.unlock <= p.bond && (x.pool == Pool::Neutral || x.pool == own) && !(solo && x.coop_only) && !p.has_relic(&x.id) && !not.contains(&x.id)
        }).map(|x| x.id.clone()).collect::<Vec<_>>();
        let mut v = of(p, &|x| x == r);
        if v.is_empty() { v = of(p, &|x| matches!(x, Rarity::Common | Rarity::Uncommon | Rarity::Rare)); }
        pick(&mut p.rng, &v).cloned()
    }

    pub(crate) fn roll_potion(&mut self, pid: PlayerId) -> Option<Id> {
        let db = self.db;
        let p = self.p(pid)?;
        let r = match p.rng.random_range(0..100) { 0..65 => Rarity::Common, 65..90 => Rarity::Uncommon, _ => Rarity::Rare };
        let (own, bond) = (class_pool(p.class), p.bond);
        let of = |ok: &dyn Fn(Rarity) -> bool| db.potions.values().filter(|x| ok(x.rarity) && x.unlock <= bond && (x.pool == Pool::Neutral || x.pool == own)).map(|x| x.id.clone()).collect::<Vec<_>>();
        let mut v = of(&|x| x == r);
        if v.is_empty() { v = of(&|_| true); }
        pick(&mut p.rng, &v).cloned()
    }

    // ------------------------------------------------------------ gaining

    pub(crate) fn gold(&mut self, pid: PlayerId, n: i32) {
        let db = self.db;
        let delta = self.p(pid).map_or(0, |p| p.add_gold(db, n));
        if delta == 0 { return; }
        self.ev.push(GameEvent::GoldChanged { player: pid, delta });
        if delta > 0 { self.fire(pid, Trigger::GoldGained, delta, None); }
    }
    pub(crate) fn hp(&mut self, pid: PlayerId, n: i32) {
        let Some(p) = self.p(pid) else { return };
        let was = p.hp;
        p.hp = p.hp.saturating_add(n).clamp(1.min(was), p.max_hp);
        let delta = p.hp - was;
        if delta > 0 { p.tally.healing += delta; }
        if delta != 0 { self.ev.push(GameEvent::HpChanged { player: pid, delta }); }
    }
    pub(crate) fn add_to_deck(&mut self, pid: PlayerId, card: Card) {
        if !self.db.cards.contains_key(&card.id) { return; }
        let Some(p) = self.p(pid) else { return };
        if p.deck.len() >= 200 { return; }
        p.deck.push(card.clone());
        self.ev.push(GameEvent::DeckAdded { player: pid, id: card.id.clone() });
        self.fire(pid, Trigger::CardAdded, 1, Some(card));
    }
    pub(crate) fn give_relic(&mut self, pid: PlayerId, id: &str) {
        let Some(d) = self.db.relics.get(id) else { return };
        let Some(p) = self.p(pid) else { return };
        if p.has_relic(id) { return; }
        p.relics.push(Relic { id: id.into(), hooks: vec![] });
        self.ev.push(GameEvent::RelicGained { player: pid, id: id.into() });
        self.resize_potions(pid);
        self.effects(pid, &d.on_pickup);
    }
    pub(crate) fn resize_potions(&mut self, pid: PlayerId) {
        let db = self.db;
        let base = if self.cfg.extinction >= 11 { 2 } else { 3 };
        let Some(p) = self.p(pid) else { return };
        let n = (base + p.sum(db, |m| match m { Modifier::PotionSlots(n) => Some(*n), _ => None })).clamp(0, 8) as usize;
        while p.potions.len() > n {
            // Give up empty slots first.
            let i = p.potions.iter().rposition(Option::is_none).unwrap_or(p.potions.len() - 1);
            p.potions.remove(i);
        }
        p.potions.resize(n, None);
    }
    /// False when there is no room.
    pub(crate) fn give_potion(&mut self, pid: PlayerId, id: &str) -> bool {
        let db = self.db;
        if !db.potions.contains_key(id) { return false; }
        let Some(p) = self.p(pid) else { return false };
        if p.has_mod(db, &Modifier::NoPotions) { return false; }
        let Some(slot) = p.potions.iter_mut().find(|s| s.is_none()) else { return false };
        *slot = Some(id.into());
        self.ev.push(GameEvent::PotionGained { player: pid, id: id.into() });
        true
    }

    // ------------------------------------------------------------ run effects

    pub(crate) fn effects(&mut self, pid: PlayerId, v: &[RunEffect]) -> Outcome {
        let mut out = Outcome::default();
        self.effects_into(pid, v, &mut out);
        out
    }

    fn effects_into(&mut self, pid: PlayerId, v: &[RunEffect], out: &mut Outcome) {
        // Relics that gain relics, gold hooks that give gold...
        if self.depth > 8 { return; }
        self.depth += 1;
        for e in v {
            // "Transform 3 cards, then add a curse": what touches the deck keeps its place in the queue.
            let deck = matches!(e, RunEffect::AddCard(_) | RunEffect::RandomCard { .. } | RunEffect::UpgradeRandom(_));
            if deck && let Some(p) = self.p(pid) && p.choices.iter().any(|c| c.of_deck() || matches!(c, RunChoice::Then(_))) {
                match p.choices.back_mut() { Some(RunChoice::Then(l)) => l.push(e.clone()), _ => p.choices.push_back(RunChoice::Then(vec![e.clone()])) }
                continue;
            }
            self.run_effect(pid, e, out);
        }
        self.depth -= 1;
    }

    /// Drop choices that answer themselves, and run what was waiting behind the last one.
    pub(crate) fn skip_questions(&mut self, pid: PlayerId) {
        while let Some(p) = self.pr(pid) && let Some(c) = p.choices.front() {
            if !matches!(c, RunChoice::Then(_)) && self.bounds(p, c).1 > 0 { return; }
            if let Some(RunChoice::Then(l)) = self.p(pid).and_then(Player::next_question) {
                for e in &l { self.run_effect(pid, e, &mut Outcome::default()); }
            }
        }
    }

    /// A potion that was won: with no free slot, its owner picks what stays behind.
    fn find_potion(&mut self, pid: PlayerId, id: &str) {
        if self.give_potion(pid, id) || !self.db.potions.contains_key(id) { return; }
        let db = self.db;
        let Some(p) = self.pr(pid) else { return };
        if p.potions.is_empty() || p.has_mod(db, &Modifier::NoPotions) { self.ev.push(GameEvent::PotionLost { player: pid, id: id.into() }); }
        else { self.ask(pid, RunChoice::Potion { id: id.into() }); }
    }

    fn run_effect(&mut self, pid: PlayerId, e: &RunEffect, out: &mut Outcome) {
        let db = self.db;
        match e {
            RunEffect::Gold(n) => self.gold(pid, *n),
            RunEffect::Hp(n) => self.hp(pid, *n),
            RunEffect::HpPct(pct) => { let n = self.pr(pid).map_or(0, |p| p.max_hp * pct / 100); self.hp(pid, n); }
            RunEffect::MaxHp(n) => {
                let Some(p) = self.p(pid) else { return };
                let was = p.hp;
                p.max_hp = (p.max_hp + n).clamp(1, BIG);
                p.hp = if *n > 0 { p.hp + n } else { p.hp }.min(p.max_hp);
                let delta = p.hp - was;
                self.ev.push(GameEvent::HpChanged { player: pid, delta });
            }
            RunEffect::AddCard(id) => { let c = self.new_card(id, 0); self.add_to_deck(pid, c); }
            RunEffect::CardReward { pool, rarity, upgraded } => {
                let cards = self.roll_cards(pid, *pool, *rarity, *upgraded, 0);
                self.ask(pid, RunChoice::Cards { cards, from_reward: false });
            }
            RunEffect::RandomCard { pool, rarity } => {
                let Some(p) = self.pr(pid) else { return };
                let ids = self.card_pool(pid, pool.unwrap_or(class_pool(p.class)), *rarity, None, &[]);
                if let Some(id) = self.p(pid).and_then(|p| pick(&mut p.rng, &ids).cloned()) { let c = self.new_card(&id, 0); self.add_to_deck(pid, c); }
            }
            RunEffect::RemoveCards(n) => self.ask(pid, RunChoice::Remove { n: *n, paid: None }),
            RunEffect::UpgradeCards(n) => self.ask(pid, RunChoice::Upgrade { n: *n, smith: false }),
            RunEffect::TransformCards(n) => self.ask(pid, RunChoice::Transform { n: *n }),
            RunEffect::DuplicateCard => self.ask(pid, RunChoice::Duplicate),
            RunEffect::UpgradeRandom(n) => {
                let Some(p) = self.p(pid) else { return };
                let able: Vec<CardUid> = p.deck.iter().filter(|c| c.upgradable(db)).map(|c| c.uid).collect();
                for uid in sample(&mut p.rng, &able, (*n).max(0) as usize) { self.upgrade(pid, uid); }
            }
            RunEffect::Relic(id) => self.give_relic(pid, id),
            RunEffect::RandomRelic(r) => match self.roll_relic(pid, *r, &[]) { Some(id) => self.give_relic(pid, &id), None => self.gold(pid, 50) },
            RunEffect::LoseRelic(id) => {
                if let Some(p) = self.p(pid) { p.relics.retain(|r| r.id != *id); }
                self.resize_potions(pid);
            }
            RunEffect::LoseStarter => {
                let Some(id) = self.pr(pid).and_then(|p| db.loadout(p.class, &p.loadout, p.bond)).map(|l| l.relic.clone()) else { return };
                self.effects_into(pid, &[RunEffect::LoseRelic(id)], out);
            }
            RunEffect::Potion(id) => self.find_potion(pid, id),
            RunEffect::RandomPotion => if let Some(id) = self.roll_potion(pid) { self.find_potion(pid, &id); },
            RunEffect::FillPotions => {
                let free = self.pr(pid).map_or(0, |p| p.potions.iter().filter(|s| s.is_none()).count());
                for _ in 0..free { if let Some(id) = self.roll_potion(pid) { self.give_potion(pid, &id); } }
            }
            RunEffect::Flag(f) => if let Some(p) = self.p(pid) && !p.story.flags.contains(f) { p.story.flags.push(f.clone()); },
            RunEffect::LosePotions => if let Some(p) = self.p(pid) { p.potions.iter_mut().for_each(|s| *s = None); },
            RunEffect::Fight { encounter, rewards } => if db.encounters.contains_key(encounter) && self.brawl.is_none() { self.brawl = Some((encounter.clone(), rewards.clone())); },
            RunEffect::Page(id) => out.page = Some(id.clone()),
            RunEffect::Roll(l) => {
                let w: Vec<i32> = l.iter().map(|x| x.0).collect();
                let Some(i) = self.p(pid).and_then(|p| weighted(&mut p.rng, &w)) else { return };
                if let Some((_, text, effs)) = l.get(i) {
                    if !text.is_empty() { out.result = Some(text.clone()); }
                    self.effects_into(pid, effs, out);
                }
            }
            RunEffect::If(c, effs) => if self.holds(pid, c) { self.effects_into(pid, effs, out); },
            RunEffect::Party(effs) => {
                for id in self.players.iter().map(|p| p.id).collect::<Vec<_>>() {
                    let mut own = Outcome::default();
                    self.effects_into(id, effs, &mut own);
                    if id == pid { out.page = out.page.take().or(own.page); }
                }
            }
        }
    }

    pub(crate) fn holds(&self, pid: PlayerId, c: &RunCond) -> bool {
        let Some(p) = self.pr(pid) else { return false };
        match c {
            RunCond::GoldAtLeast(n) => p.gold >= *n,
            RunCond::HpAtLeast(n) => p.hp >= *n,
            RunCond::HasRelic(r) => p.has_relic(r),
            RunCond::HasPotion => p.potions.iter().any(Option::is_some),
            RunCond::HasCard(f) => p.deck.iter().any(|c| c.matches(self.db, f)),
            RunCond::IsClass(c) => p.class == *c,
            RunCond::Party(n) => self.players.len() as i32 >= *n,
            RunCond::PotionSlot => p.potions.iter().any(Option::is_none) && !p.has_mod(self.db, &Modifier::NoPotions),
            RunCond::Flag(f) => p.story.flags.contains(f),
            RunCond::Not(c) => !self.holds(pid, c),
            RunCond::All(v) => v.iter().all(|c| self.holds(pid, c)),
        }
    }

    /// Relic hooks with `run` effects.
    pub(crate) fn fire(&mut self, pid: PlayerId, on: Trigger, amount: i32, card: Option<Card>) {
        if self.depth > 4 { return; }
        let Some(p) = self.pr(pid) else { return };
        let mut found: Vec<(Id, usize, &'static Hook)> = vec![];
        for r in &p.relics {
            if let Some(d) = self.db.relics.get(&r.id) {
                found.extend(d.hooks.iter().enumerate().filter(|(_, h)| h.on == on && !h.run.is_empty()).map(|(i, h)| (r.id.clone(), i, h)));
            }
        }
        for (id, i, h) in found {
            if h.when.as_ref().is_some_and(|w| !self.quiet_cond(pid, w, amount, card.as_ref())) { continue; }
            let Some(p) = self.p(pid) else { return };
            let Some(r) = p.relics.iter_mut().find(|r| r.id == id) else { continue };
            if let Some(every) = h.every {
                if r.hooks.len() <= i { r.hooks.resize(i + 1, HookState::default()); }
                r.hooks[i].count += 1;
                if r.hooks[i].count < every { continue; }
                r.hooks[i].count = 0;
            }
            self.ev.push(GameEvent::RelicTriggered { player: pid, id });
            self.effects(pid, &h.run);
        }
    }

    /// The part of `Cond` that means something outside a fight.
    fn quiet_cond(&mut self, pid: PlayerId, c: &Cond, amount: i32, card: Option<&Card>) -> bool {
        let db = self.db;
        match c {
            Cond::HpBelowPct(Who::Me, pct) => self.pr(pid).is_some_and(|p| p.hp * 100 < p.max_hp * pct),
            Cond::AtLeast(Amount::Trigger, n) => amount >= *n,
            Cond::Chance(pct) => self.p(pid).is_some_and(|p| percent(&mut p.rng, *pct)),
            Cond::CardIs(f) => card.is_some_and(|c| c.matches(db, f)),
            Cond::Party(n) => self.players.len() as i32 >= *n,
            Cond::Not(c) => !self.quiet_cond(pid, c, amount, card),
            Cond::All(v) => v.iter().all(|c| self.quiet_cond(pid, c, amount, card)),
            Cond::Any(v) => v.iter().any(|c| self.quiet_cond(pid, c, amount, card)),
            _ => false,
        }
    }

    // ------------------------------------------------------------ deck choices

    pub(crate) fn ask(&mut self, pid: PlayerId, c: RunChoice) { if let Some(p) = self.p(pid) { p.choices.push_back(c); } }

    pub(crate) fn upgrade(&mut self, pid: PlayerId, uid: CardUid) {
        let db = self.db;
        let Some(c) = self.p(pid).and_then(|p| p.deck.iter_mut().find(|c| c.uid == uid)) else { return };
        if !c.upgradable(db) { return; }
        c.up += 1;
        let id = c.id.clone();
        self.ev.push(GameEvent::DeckUpgraded { player: pid, id });
    }

    fn transform(&mut self, pid: PlayerId, uid: CardUid) {
        let Some(p) = self.pr(pid) else { return };
        let Some(i) = p.deck.iter().position(|c| c.uid == uid) else { return };
        let old = p.deck[i].id.clone();
        let pool = self.db.cards.get(&old).map(|c| c.pool).filter(|p| *p == Pool::Neutral).unwrap_or(class_pool(p.class));
        let ids = self.card_pool(pid, pool, None, None, std::slice::from_ref(&old));
        let Some(p) = self.p(pid) else { return };
        let Some(new) = pick(&mut p.rng, &ids).cloned() else { return };
        p.deck.remove(i);
        self.ev.push(GameEvent::DeckRemoved { player: pid, id: old });
        let c = self.new_card(&new, 0);
        self.add_to_deck(pid, c);
    }

    /// Cards of the deck a choice is about.
    pub(crate) fn candidates(&self, p: &Player, c: &RunChoice) -> Vec<Card> {
        match c {
            RunChoice::Cards { cards, .. } => cards.clone(),
            RunChoice::Upgrade { .. } => p.deck.iter().filter(|c| c.upgradable(self.db)).cloned().collect(),
            RunChoice::Remove { .. } | RunChoice::Transform { .. } | RunChoice::Duplicate => p.deck.clone(),
            RunChoice::Relics { .. } | RunChoice::Potion { .. } | RunChoice::Then(_) => vec![],
        }
    }
    /// (min, max, number of options)
    pub(crate) fn bounds(&self, p: &Player, c: &RunChoice) -> (i32, i32, i32) {
        let len = match c { RunChoice::Relics { relics } => relics.len(), RunChoice::Potion { .. } => self.spare_potions(p, c).len(), RunChoice::Then(_) => 0, c => self.candidates(p, c).len() } as i32;
        match c {
            RunChoice::Cards { .. } | RunChoice::Relics { .. } => (0, 1.min(len), len),
            RunChoice::Remove { n, paid: Some(_) } | RunChoice::Upgrade { n, smith: true } => (0, (*n).min(len), len),
            RunChoice::Remove { n, .. } | RunChoice::Upgrade { n, .. } | RunChoice::Transform { n } => ((*n).min(len), (*n).min(len), len),
            RunChoice::Duplicate | RunChoice::Potion { .. } => (1.min(len), 1.min(len), len),
            RunChoice::Then(_) => (0, 0, 0),
        }
    }
    /// The new potion first (so that is what an absent player leaves), then the ones already held.
    /// The slot is None for the new one.
    pub(crate) fn spare_potions(&self, p: &Player, c: &RunChoice) -> Vec<(Option<usize>, Id)> {
        let RunChoice::Potion { id } = c else { return vec![] };
        std::iter::once((None, id.clone())).chain(p.potions.iter().enumerate().filter_map(|(i, x)| Some((Some(i), x.clone()?)))).collect()
    }

    /// Carry out the front choice. Indices are already validated.
    pub(crate) fn decide(&mut self, pid: PlayerId, picks: &[u32]) {
        let Some(p) = self.p(pid) else { return };
        let Some(c) = p.next_question() else { return };
        let Some(p) = self.pr(pid) else { return };
        let cards: Vec<Card> = { let all = self.candidates(p, &c); picks.iter().filter_map(|i| all.get(*i as usize).cloned()).collect() };
        match c {
            RunChoice::Cards { cards: offered, from_reward } => {
                let Some(card) = cards.into_iter().next() else { return };
                if from_reward && let Some(p) = self.p(pid) && let Some(i) = p.here.rewards.iter().position(|r| matches!(r, Reward::Card(v) if *v == offered)) { p.here.rewards.remove(i); }
                self.add_to_deck(pid, card);
            }
            RunChoice::Relics { relics } => if let Some(id) = picks.first().and_then(|i| relics.get(*i as usize)) { self.give_relic(pid, id); },
            RunChoice::Remove { paid, .. } => {
                if cards.is_empty() { return; }
                if let Some(price) = paid {
                    self.gold(pid, -price);
                    if let Some(p) = self.p(pid) { p.removals += 1; p.here.removal_used = true; }
                }
                for c in cards {
                    if let Some(p) = self.p(pid) { p.deck.retain(|x| x.uid != c.uid); }
                    self.ev.push(GameEvent::DeckRemoved { player: pid, id: c.id });
                }
            }
            RunChoice::Upgrade { smith, .. } => {
                if smith {
                    if cards.is_empty() { return; }
                    if let Some(p) = self.p(pid) { p.here.rested = true; }
                }
                for c in &cards { self.upgrade(pid, c.uid); }
                if smith { self.fire(pid, Trigger::RestTaken, 1, None); }
            }
            RunChoice::Transform { .. } => for c in cards { self.transform(pid, c.uid); },
            RunChoice::Then(_) => {}
            RunChoice::Potion { id } => {
                let Some(p) = self.p(pid) else { return };
                // A slot may have come free in the meantime.
                let swap = picks.first().and_then(|i| (*i as usize).checked_sub(1));
                let old = if p.potions.iter().any(Option::is_none) { None } else { swap.and_then(|i| p.potions.get_mut(i)).and_then(Option::take) };
                if let Some(id) = old { self.ev.push(GameEvent::PotionLost { player: pid, id }); }
                if !self.give_potion(pid, &id) { self.ev.push(GameEvent::PotionLost { player: pid, id }); }
            }
            RunChoice::Duplicate => for c in cards { let n = self.new_card(&c.id, c.up); self.add_to_deck(pid, n); },
        }
    }

    // ------------------------------------------------------------ rewards

    pub(crate) fn fight_rewards(&mut self, pid: PlayerId, tier: Tier) {
        let db = self.db;
        let poor = self.cfg.extinction >= 13;
        let rich = self.rule_sum(|r| match r { Rule::FightGoldPct(n) => Some(*n), _ => None }).max(-100);
        let lucky = self.rule_sum(|r| match r { Rule::PotionChance(n) => Some(*n), _ => None });
        let spoils = 1 + self.rules().filter(|r| **r == Rule::ExtraEliteRelic).count();
        let Some(p) = self.p(pid) else { return };
        let mut gold = match tier { Tier::Elite => p.rng.random_range(25..=35), Tier::Boss => p.rng.random_range(95..=105), _ => p.rng.random_range(10..=20) };
        if poor { gold = gold * 3 / 4; }
        gold += gold * rich / 100;
        let mut out = vec![];
        if gold > 0 && !p.has_mod(db, &Modifier::NoGold) { out.push(Reward::Gold(gold)); }
        let potion = !p.has_mod(db, &Modifier::NoPotions) && percent(&mut p.rng, p.potion_chance + lucky);
        p.potion_chance = (p.potion_chance + if potion { -10 } else { 10 }).clamp(0, 100);
        let mut found: Vec<Id> = vec![];
        if tier == Tier::Elite { for _ in 0..spoils { if let Some(r) = self.roll_relic(pid, None, &found) { found.push(r); } } }
        out.extend(found.into_iter().map(Reward::Relic));
        if potion && let Some(x) = self.roll_potion(pid) { out.push(Reward::Potion(x)); }
        let cards = match tier { Tier::Boss => self.roll_cards(pid, None, Some(Rarity::Rare), false, 0), Tier::Elite => self.roll_cards(pid, None, None, false, 7), _ => self.roll_cards(pid, None, None, false, 0) };
        out.push(Reward::Card(cards));
        if tier == Tier::Boss {
            let mut relics = vec![];
            for _ in 0..3 { if let Some(r) = self.roll_relic(pid, Some(Rarity::Boss), &relics) { relics.push(r); } }
            self.ask(pid, RunChoice::Relics { relics });
        }
        if let Some(p) = self.p(pid) { p.here.rewards = out; }
    }

    /// Pocket what someone who is away (or still catching up) left lying around. Whoever pressed
    /// Proceed did not want it.
    pub(crate) fn collect_leftovers(&mut self, pid: PlayerId) {
        let Some(p) = self.p(pid) else { return };
        let left = std::mem::take(&mut p.here.rewards);
        for r in if p.here.done { vec![] } else { left } {
            match r {
                Reward::Gold(n) => self.gold(pid, n),
                Reward::Relic(id) => self.give_relic(pid, &id),
                Reward::Potion(id) => { self.give_potion(pid, &id); }
                Reward::Card(cards) => {
                    let Some(p) = self.p(pid) else { return };
                    let open = p.choices.iter_mut().find_map(|c| match c { RunChoice::Cards { cards: v, from_reward } if *v == cards => Some(from_reward), _ => None });
                    match open { Some(flag) => *flag = false, None => p.choices.push_back(RunChoice::Cards { cards, from_reward: false }) }
                }
            }
        }
        // Abandoned smithing or paid removals simply did not happen.
        let off = |c: &RunChoice| matches!(c, RunChoice::Remove { paid: Some(_), .. } | RunChoice::Upgrade { smith: true, .. });
        if let Some(p) = self.p(pid) {
            if p.choices.front().is_some_and(off) { p.questions += 1; }
            p.choices.retain(|c| !off(c));
        }
    }

    // ------------------------------------------------------------ shop

    pub(crate) fn stock_shop(&mut self, pid: PlayerId) {
        let db = self.db;
        let Some(p) = self.pr(pid) else { return };
        let own = class_pool(p.class);
        let discount = p.sum(db, |m| match m { Modifier::ShopDiscountPct(n) => Some(*n), _ => None }).clamp(0, 90);
        let mut stock: Vec<Stock> = vec![];
        let mut ids: Vec<Id> = vec![];
        let shelf = [Some(CardKind::Attack), Some(CardKind::Attack), Some(CardKind::Skill), Some(CardKind::Skill), Some(CardKind::Power), None, None];
        for kind in shelf {
            let pool = if kind.is_some() { own } else { Pool::Neutral };
            let r = self.forced_rarity().unwrap_or(self.roll_rarity(pid, 6));
            let mut v = self.card_pool(pid, pool, Some(r), kind, &ids);
            if v.is_empty() { v = self.card_pool(pid, pool, None, kind, &ids); }
            let Some(id) = self.p(pid).and_then(|p| pick(&mut p.rng, &v).cloned()) else { continue };
            ids.push(id.clone());
            let rarity = db.cards.get(&id).map_or(Rarity::Common, |c| c.rarity);
            let Some(p) = self.p(pid) else { return };
            let mut price = match rarity { Rarity::Rare => p.rng.random_range(135..=165), Rarity::Uncommon => p.rng.random_range(68..=82), _ => p.rng.random_range(45..=55) };
            if pool == Pool::Neutral { price = price * 6 / 5; }
            let mut c = self.new_card(&id, 0);
            if self.has_rule(&Rule::CardsUpgraded) && c.upgradable(db) { c.up = 1; }
            stock.push(Stock { goods: Goods::Card(c), price, sale: false, sold: false });
        }
        // One class card is half price.
        let n = stock.len().min(5);
        if n > 0 && let Some(p) = self.p(pid) { let i = p.rng.random_range(0..n); stock[i].sale = true; stock[i].price /= 2; }
        let mut relics: Vec<Id> = vec![];
        for r in [None, None, Some(Rarity::Shop)] {
            let Some(id) = self.roll_relic(pid, r, &relics) else { continue };
            relics.push(id.clone());
            let Some(p) = self.p(pid) else { return };
            let price = match db.relics.get(&id).map(|r| r.rarity) { Some(Rarity::Rare) => p.rng.random_range(285..=315), Some(Rarity::Uncommon) => p.rng.random_range(238..=262), _ => p.rng.random_range(143..=157) };
            stock.push(Stock { goods: Goods::Relic(id), price, sale: false, sold: false });
        }
        for _ in 0..3 {
            let Some(id) = self.roll_potion(pid) else { continue };
            let Some(p) = self.p(pid) else { return };
            let price = match db.potions.get(&id).map(|r| r.rarity) { Some(Rarity::Rare) => p.rng.random_range(95..=105), Some(Rarity::Uncommon) => p.rng.random_range(72..=78), _ => p.rng.random_range(48..=52) };
            stock.push(Stock { goods: Goods::Potion(id), price, sale: false, sold: false });
        }
        for s in &mut stock { s.price = (s.price * (100 - discount) / 100).max(1); }
        if let Some(p) = self.p(pid) { p.here.stock = stock; }
    }

    pub(crate) fn removal_cost(&self, p: &Player) -> i32 {
        let discount = p.sum(self.db, |m| match m { Modifier::ShopDiscountPct(n) => Some(*n), _ => None }).clamp(0, 90);
        ((tune::REMOVAL_COST + tune::REMOVAL_STEP * p.removals) * (100 - discount) / 100).max(1)
    }

    pub(crate) fn buy(&mut self, pid: PlayerId, i: usize) -> Result<(), CmdError> {
        let db = self.db;
        let Some(p) = self.p(pid) else { return err("not_in_run", "You are not in this run.") };
        let Some(s) = p.here.stock.get(i).cloned() else { return err("no_item", "There is nothing there.") };
        if s.sold { return err("sold", "Already sold."); }
        if p.gold < s.price { return err("poor", "Not enough Gold."); }
        if matches!(s.goods, Goods::Potion(_)) {
            if p.has_mod(db, &Modifier::NoPotions) { return err("no_potions", "You cannot carry potions."); }
            if p.potions.iter().all(Option::is_some) { return err("potions_full", "Your potion slots are full."); }
        }
        if let Some(x) = p.here.stock.get_mut(i) { x.sold = true; }
        self.gold(pid, -s.price);
        match s.goods { Goods::Card(c) => self.add_to_deck(pid, c), Goods::Relic(r) => self.give_relic(pid, &r), Goods::Potion(x) => { self.give_potion(pid, &x); } }
        Ok(())
    }
}
