//! Static checks over all content: every id resolves, every move exists, pools are big enough.
use crate::{content::Content, model::*, protocol::NodeKind, schema::*};
use std::collections::BTreeSet;

#[derive(Default, Debug)]
pub struct Report {
    pub errors: Vec<String>,
    /// Things that are probably missing rather than broken.
    pub warnings: Vec<String>,
}

/// Statuses the engine itself refers to.
pub const CORE_STATUSES: [&str; 20] = [
    "might", "hide", "weary", "exposed", "brittle", "venom", "thorns", "regen", "plating", "ward", "dodge", "stunned", "chill",
    "burning", "keep_block", "next_block", "next_energy", "next_draw", "cant_attack", "intangible",
];

#[derive(Clone, Copy, PartialEq)]
enum Owner { Card { aimed: bool }, Enemy, Passive }

struct V<'a> { c: &'a Content, at: String, r: Report, /** card being checked */ own: Id }

pub fn validate(c: &Content) -> Report {
    let mut v = V { c, at: String::new(), r: Report::default(), own: Id::new() };
    v.cards();
    v.statuses();
    v.relics();
    v.potions();
    v.enemies();
    v.encounters();
    v.events();
    v.pools();
    v.unlocks();
    v.modifiers_of_runs();
    v.loadouts();
    v.stories();
    v.r
}

impl V<'_> {
    fn err(&mut self, m: impl std::fmt::Display) { self.r.errors.push(format!("{}: {m}", self.at)); }
    fn warn(&mut self, m: impl std::fmt::Display) { self.r.warnings.push(format!("{}: {m}", self.at)); }

    fn status(&mut self, id: &str) { if !self.c.statuses.contains_key(id) { self.err(format!("unknown status `{id}`")); } }
    fn card(&mut self, id: &str) { if !self.c.cards.contains_key(id) { self.err(format!("unknown card `{id}`")); } }
    fn relic(&mut self, id: &str) { if !self.c.relics.contains_key(id) { self.err(format!("unknown relic `{id}`")); } }
    fn potion(&mut self, id: &str) { if !self.c.potions.contains_key(id) { self.err(format!("unknown potion `{id}`")); } }
    fn enemy(&mut self, id: &str) { if !self.c.enemies.contains_key(id) { self.err(format!("unknown enemy `{id}`")); } }

    fn who(&mut self, w: &Who, o: Owner) {
        match (w, o) {
            (Who::Target, Owner::Card { aimed: false }) => self.err("uses Target but the card/potion has targeting None (or give `to:` explicitly)"),
            (Who::Target, Owner::Passive) => self.err("Target is meaningless in a hook; use Source, AllFoes, RandomFoe or Me"),
            _ => {}
        }
    }

    fn amount(&mut self, a: &Amount, o: Owner) {
        match a {
            Amount::StatusOf(w, s) => { self.who(w, o); self.status(s); }
            Amount::BlockOf(w) | Amount::HpLostOf(w) | Amount::CountOf(w) => self.who(w, o),
            Amount::CardsMatching(_, f) | Amount::PlayedThisTurn(f) | Amount::PlayedLastTurn(f) => self.filter(f),
            Amount::Add(v) => v.iter().for_each(|x| self.amount(x, o)),
            Amount::Mul(x, _) => self.amount(x, o),
            Amount::Div(x, d) => { if *d == 0 { self.err("division by zero"); } self.amount(x, o); }
            _ => {}
        }
    }

    fn filter(&mut self, f: &CardFilter) {
        match f {
            CardFilter::Id(id) => self.card(id),
            CardFilter::Tag(t) => if !self.c.cards.values().any(|c| c.tags.contains(t)) { self.err(format!("no card has tag `{t}`")); },
            CardFilter::Not(x) => self.filter(x),
            _ => {}
        }
    }

    fn cond(&mut self, c: &Cond, o: Owner) {
        match c {
            Cond::HpBelowPct(w, _) | Cond::HasBlock(w) | Cond::IntendsAttack(w) | Cond::JustAttacked(w) | Cond::Plays(w, _) => self.who(w, o),
            Cond::Has(w, s) | Cond::StatusAtLeast(w, s, _) => { self.who(w, o); self.status(s); }
            Cond::AtLeast(a, _) => self.amount(a, o),
            Cond::CardIs(f) => self.filter(f),
            Cond::StatusIs(s) => self.status(s),
            Cond::Not(x) => self.cond(x, o),
            Cond::All(v) | Cond::Any(v) => v.iter().for_each(|x| self.cond(x, o)),
            _ => {}
        }
    }

    fn effects(&mut self, v: &[Effect], o: Owner) { v.iter().for_each(|e| self.effect(e, o)); }

    fn effect(&mut self, e: &Effect, o: Owner) {
        use Effect::*;
        let enemy_only = matches!(e, Summon { .. } | Flee | Die | StealGold { .. } | StealCards { .. });
        if enemy_only && matches!(o, Owner::Card { .. }) { self.err(format!("{e:?} is for enemies only")); }
        let needs_hand = matches!(e, Discover { .. } | Discard { .. } | Exhaust { .. } | Move { .. } | UpgradeCards { .. } | Duplicate { .. }
            | ModifyCost { .. } | PlayTop { .. } | RepeatLastTurn { .. } | Echo { .. } | GrowSelf { .. } | CostSelf { .. } | TransformSelf { .. } | ExhaustSelf | EndTurn);
        if needs_hand && o == Owner::Enemy { self.err(format!("{e:?} does nothing for an enemy")); }
        if matches!(e, ModifyCost { filter: CardFilter::Id(id), .. } if *id == self.own) { self.err("ModifyCost on its own id hits every copy in hand: use CostSelf"); }
        match e {
            Damage { amount, times, to } => { self.amount(amount, o); self.amount(times, o); self.who(to, o); }
            RawDamage { amount, to } | LoseHp { amount, to } | Heal { amount, to } | Block { amount, to } | Draw { amount, to } | Energy { amount, to } => { self.amount(amount, o); self.who(to, o); }
            Apply { status, amount, to } => { self.status(status); self.amount(amount, o); self.who(to, o); }
            Remove { status, to } | MultiplyStatus { status, to, .. } => { self.status(status); self.who(to, o); }
            Cleanse { to, .. } => self.who(to, o),
            AddCard { card, count, to, .. } => {
                self.card(card); self.amount(count, o); self.who(to, o);
                if o == Owner::Enemy && *to == Who::Me { self.err("enemy AddCard needs `to: AllFoes` (or another player selector)"); }
            }
            AddRandom { from, count, to, .. } => {
                self.filter(from); self.amount(count, o); self.who(to, o);
                if o == Owner::Enemy && *to == Who::Me { self.err("enemy AddRandom needs `to: AllFoes` (or another player selector)"); }
            }
            StealCards { count, to } => { self.amount(count, o); self.who(to, o); }
            Discover { .. } => {}
            Discard { filter, .. } | Exhaust { filter, .. } | Move { filter, .. } | UpgradeCards { filter, .. } | Duplicate { filter, .. } | ModifyCost { filter, .. } => self.filter(filter),
            PlayTop { count, .. } => self.amount(count, o),
            Echo { count, filter } | RepeatLastTurn { count, filter } => { self.amount(count, o); self.filter(filter); }
            TransformSelf { into } => self.card(into),
            GainGold { amount } | StealGold { amount } => self.amount(amount, o),
            Summon { enemy, count } => { self.enemy(enemy); self.amount(count, o); }
            If { cond, then, otherwise } => { self.cond(cond, o); self.effects(then, o); self.effects(otherwise, o); }
            Repeat { times, effects } => { self.amount(times, o); self.effects(effects, o); }
            GrowSelf { .. } | CostSelf { .. } | ExhaustSelf | EndTurn | Flee | Die => {}
        }
    }

    fn hooks(&mut self, v: &[Hook], relic: bool, card: bool) {
        use Trigger::*;
        for h in v {
            if let Some(c) = &h.when { self.cond(c, Owner::Passive); }
            if h.every.is_some_and(|n| n < 1) { self.err("`every` must be at least 1"); }
            self.effects(&h.effects, Owner::Passive);
            self.run_effects(&h.run, None);
            let outside = matches!(h.on, RoomEntered | RestTaken | ShopEntered | CardAdded | ChestOpened | GoldGained);
            let own = matches!(h.on, InHandTurnEnd | ThisDrawn | ThisDiscarded | ThisExhausted | ThisReturned);
            if outside && !relic { self.err(format!("trigger {:?} only works on relics", h.on)); }
            if outside && !h.effects.is_empty() { self.err(format!("trigger {:?} fires outside combat: use `run`, not `effects`", h.on)); }
            if !outside && h.on != CombatEnd && !h.run.is_empty() { self.err(format!("trigger {:?} is a combat trigger: `run` effects only work out of combat (or on CombatEnd)", h.on)); }
            if own && !card { self.err(format!("trigger {:?} only works on cards", h.on)); }
            if h.effects.is_empty() && h.run.is_empty() { self.err(format!("hook on {:?} does nothing", h.on)); }
        }
    }

    fn modifiers(&mut self, v: &[Modifier]) {
        for m in v {
            match m {
                Modifier::CardCost(f, _) | Modifier::CardDamage(f, _) | Modifier::CantPlay(f) => self.filter(f),
                Modifier::StatusBonus(s, _) => self.status(s),
                _ => {}
            }
        }
    }

    fn cards(&mut self) {
        for (id, c) in &self.c.cards {
            self.at = format!("card {id}");
            self.own.clone_from(id);
            let junk = matches!(c.pool, Pool::Status | Pool::Curse);
            let aimed = |t: Targeting| Owner::Card { aimed: t != Targeting::None };
            self.effects(&c.effects, aimed(c.targeting));
            self.hooks(&c.hooks, false, true);
            match &c.upgrade {
                Some(u) => {
                    let t = u.targeting.unwrap_or(c.targeting);
                    if let Some(e) = &u.effects { self.effects(e, aimed(t)); }
                    if let Some(h) = &u.hooks { self.hooks(h, false, true); }
                    if u.cost.is_none() && u.effects.is_none() && u.keywords.is_none() && u.hooks.is_none() && u.targeting.is_none() && u.endless.is_none() { self.err("upgrade changes nothing"); }
                    for (what, same) in [
                        ("cost", u.cost.as_ref() == Some(&c.cost)), ("effects", u.effects.as_ref() == Some(&c.effects)),
                        ("keywords", u.keywords.as_ref() == Some(&c.keywords)), ("hooks", u.hooks.as_ref() == Some(&c.hooks)),
                    ] { if same { self.err(format!("upgrade repeats the base {what}")); } }
                    if c.text.is_some() && c.text_upgraded.is_none() { self.warn("has `text` but no `text_upgraded`"); }
                }
                None if !junk => self.err("has no upgrade"),
                None => {}
            }
            if junk != matches!(c.kind, CardKind::Status | CardKind::Curse) { self.err("pool and kind disagree about being a status/curse"); }
            let playable = !c.keywords.contains(&Keyword::Unplayable);
            if playable && c.cost == Cost::None { self.err("cost None needs the Unplayable keyword"); }
            if playable && !junk && c.effects.is_empty() && c.hooks.is_empty() { self.err("does nothing"); }
            let up = c.upgrade.as_ref();
            let after = |cost, effects, keys| CardFace { cost, effects, keys };
            let base = after(&c.cost, &c.effects, &c.keywords);
            let better = after(up.and_then(|u| u.cost.as_ref()).unwrap_or(&c.cost), up.and_then(|u| u.effects.as_ref()).unwrap_or(&c.effects), up.and_then(|u| u.keywords.as_ref()).unwrap_or(&c.keywords));
            if c.kind != CardKind::Power && (base.loops(c.pool) || better.loops(c.pool)) { self.err("draws and gives Gust, or draws for 0, without Exhaust: hands of these never end"); }
            if c.pool == Pool::Mammoth && (base.returns_free() || better.returns_free()) { self.err("brings cards back for 0 without Exhaust: hands of these never end"); }
            self.duo(c);
            if c.targeting != Targeting::None && !uses_target(&c.effects) { self.err("asks for a target but never uses it"); }
            if c.art.motif.is_empty() { self.err("art.motif is empty"); }
        }
    }

    fn statuses(&mut self) {
        self.own.clear();
        self.at = "statuses".into();
        for s in CORE_STATUSES { self.status(s); }
        for (id, s) in &self.c.statuses {
            self.at = format!("status {id}");
            self.modifiers(&s.modifiers);
            if s.max.is_some_and(|m| m < 1 || !s.stacks) { self.err("`max` must be at least 1, on a status that stacks"); }
            if s.text.contains("{max}") && s.max.is_none() { self.err("text says {max} but there is none"); }
            self.hooks(&s.hooks, false, false);
            if s.text.is_empty() { self.err("text is empty"); }
            if s.hooks.iter().any(|h| heals(&h.effects)) && !s.text.contains("{heal:") { self.err("heals: write the number as {heal:10} or {heal:n}, it is bigger on enemies in co-op"); }
            if s.hooks.iter().any(|h| h.on.by_foes() && h.every.is_some()) && !s.text.contains("{every:") { self.err("counts hits: write the number as {every:8}, it is bigger on enemies in co-op"); }
        }
    }

    fn relics(&mut self) {
        for (id, r) in &self.c.relics {
            self.at = format!("relic {id}");
            self.modifiers(&r.modifiers);
            if r.modifiers.iter().any(|m| matches!(m, Modifier::DrawnCost(_) | Modifier::KeepBlockPerStack(_))) { self.err("DrawnCost and KeepBlockPerStack count stacks: they only work on statuses"); }
            self.hooks(&r.hooks, true, false);
            self.run_effects(&r.on_pickup, None);
            if r.modifiers.is_empty() && r.hooks.is_empty() && r.on_pickup.is_empty() { self.err("does nothing"); }
            if r.text.is_empty() { self.err("text is empty"); }
        }
    }

    fn potions(&mut self) {
        for (id, p) in &self.c.potions {
            self.at = format!("potion {id}");
            self.effects(&p.effects, Owner::Card { aimed: p.targeting != Targeting::None });
            if p.effects.is_empty() { self.err("does nothing"); }
            if p.targeting != Targeting::None && !uses_target(&p.effects) { self.err("asks for a target but never uses it"); }
        }
    }

    fn ai(&mut self, ai: &Ai, moves: &BTreeSet<&str>, used: &mut BTreeSet<Id>) {
        fn mv(v: &mut V, m: &Id, moves: &BTreeSet<&str>, used: &mut BTreeSet<Id>) {
            used.insert(m.clone());
            if !moves.contains(m.as_str()) { v.err(format!("ai uses unknown move `{m}`")); }
        }
        match ai {
            Ai::Cycle(l) => { if l.is_empty() { self.err("empty Cycle"); } l.iter().for_each(|m| mv(self, m, moves, used)); }
            Ai::Open(l, then) => { l.iter().for_each(|m| mv(self, m, moves, used)); self.ai(then, moves, used); }
            Ai::Weighted(l) => {
                if l.is_empty() || l.iter().all(|(_, w, _)| *w <= 0) { self.err("Weighted has nothing to pick"); }
                l.iter().for_each(|(m, _, _)| mv(self, m, moves, used));
            }
            Ai::Switch(l, other) => { for (c, a) in l { self.cond(c, Owner::Enemy); self.ai(a, moves, used); } self.ai(other, moves, used); }
            Ai::Phases { start, phases } => {
                self.ai(start, moves, used);
                for p in phases { mv(self, &p.transition, moves, used); }
                for p in phases { self.ai(&p.ai, moves, used); }
            }
        }
    }

    fn enemies(&mut self) {
        for (id, e) in &self.c.enemies {
            self.at = format!("enemy {id}");
            if e.hp.0 < 1 || e.hp.1 < e.hp.0 { self.err("bad hp range"); }
            for (s, _) in &e.start { self.status(s); }
            for h in &e.hooks {
                if let Some(c) = &h.when { self.cond(c, Owner::Passive); }
                self.effects(&h.effects, Owner::Enemy);
                if !h.run.is_empty() { self.err("enemy hooks cannot have `run` effects"); }
            }
            let moves: BTreeSet<&str> = e.moves.iter().map(|m| m.id.as_str()).collect();
            if moves.len() != e.moves.len() { self.err("duplicate move ids"); }
            for m in &e.moves { self.at = format!("enemy {id} move {}", m.id); self.effects(&m.effects, Owner::Enemy); }
            self.at = format!("enemy {id}");
            let mut used = BTreeSet::new();
            self.ai(&e.ai, &moves, &mut used);
            for m in moves { if !used.contains(m) { self.warn(format!("move `{m}` is never used")); } }
        }
    }

    fn encounters(&mut self) {
        for (id, e) in &self.c.encounters {
            self.at = format!("encounter {id}");
            if e.enemies.is_empty() { self.err("no enemies"); }
            if e.enemies.len() > 5 { self.warn("more than 5 enemies will not fit on screen"); }
            if !(1..=4).contains(&e.act) { self.err("act must be 1..=4"); }
            for x in &e.enemies { self.enemy(x); }
            if !REGIONS.iter().any(|r| r.0 == e.act && r.1 == e.region()) { self.err(format!("act {} has no region `{}`", e.act, e.region())); }
        }
        for (act, region, _) in REGIONS {
            let need: &[(Tier, usize)] = if act == 4 { &[(Tier::Elite, 1), (Tier::Boss, 1)] } else { &[(Tier::Easy, 5), (Tier::Normal, 10), (Tier::Elite, 3), (Tier::Boss, 2)] };
            for (tier, n) in need {
                self.at = format!("encounters {region} {tier:?}");
                let have = self.c.encounters.values().filter(|e| e.act == act && e.region() == region && e.tier == *tier).count();
                if have < *n { self.err(format!("needs at least {n}, has {have}")); }
            }
        }
    }

    fn run_cond(&mut self, c: &RunCond) {
        match c { RunCond::HasRelic(r) => self.relic(r), RunCond::HasCard(f) => self.filter(f), RunCond::Flag(f) => self.flag(f), RunCond::Not(c) => self.run_cond(c), RunCond::All(v) => v.iter().for_each(|c| self.run_cond(c)), _ => {} }
    }

    fn run_effects(&mut self, v: &[RunEffect], pages: Option<&BTreeSet<&str>>) {
        use RunEffect::*;
        for e in v {
            match e {
                AddCard(c) => self.card(c),
                Relic(r) | LoseRelic(r) => self.relic(r),
                Potion(p) => self.potion(p),
                Fight { encounter, rewards } => {
                    if pages.is_none() { self.err("Fight only works in events"); }
                    if !self.c.encounters.contains_key(encounter) { self.err(format!("unknown encounter `{encounter}`")); }
                    self.run_effects(rewards, pages);
                }
                Page(p) => match pages {
                    None => self.err("Page only works in events"),
                    Some(ps) => if !ps.contains(p.as_str()) { self.err(format!("unknown page `{p}`")); },
                },
                Roll(l) => {
                    if l.iter().all(|(w, _, _)| *w <= 0) { self.err("Roll has nothing to pick"); }
                    for (_, _, e) in l { self.run_effects(e, pages); }
                }
                If(c, e) => { self.run_cond(c); self.run_effects(e, pages); }
                Party(e) => self.run_effects(e, pages),
                _ => {}
            }
        }
    }

    fn events(&mut self) {
        for (id, e) in &self.c.events {
            self.at = format!("event {id}");
            if let Some(c) = &e.requires { self.run_cond(c); }
            if let Some(r) = &e.region && !REGIONS.iter().any(|x| x.1 == r && e.acts == [x.0]) { self.err(format!("region `{r}` needs `acts` to be the act it is in")); }
            if e.pages.is_empty() { self.err("no pages"); }
            let pages: BTreeSet<&str> = e.pages.iter().map(|p| p.id.as_str()).collect();
            if pages.len() != e.pages.len() { self.err("duplicate page ids"); }
            self.special_event(e);
            for p in &e.pages {
                self.at = format!("event {id} page {}", p.id);
                for (f, _) in &p.if_flag { self.flag(f); }
                if e.story.is_none() && !p.if_flag.is_empty() { self.err("if_flag only works in story chapters"); }
                if p.options.is_empty() { self.err("no options"); }
                if !p.options.is_empty() && p.options.iter().all(|o| o.requires.is_some()) { self.err("every option has a requirement: a player could be stuck"); }
                for o in &p.options {
                    if let Some(c) = &o.requires { self.run_cond(c); }
                    self.run_effects(&o.effects, Some(&pages));
                }
            }
        }
        self.at = "events".into();
        if !self.c.events.values().any(|e| e.acts.contains(&0) && e.council.is_none() && e.story.is_none()) { self.err("no blessing event (acts: [0])"); }
        for (act, region, _) in REGIONS.into_iter().filter(|r| r.0 < 4) {
            let n = self.c.events.values().filter(|e| e.story.is_none() && e.council.is_none() && (e.acts.is_empty() || e.acts.contains(&act)) && e.region.as_deref().is_none_or(|r| r == region)).count();
            if n < 5 { self.err(format!("{region} needs at least 5 events, has {n}")); }
            let own = self.c.events.values().filter(|e| e.region.as_deref() == Some(region)).count();
            if region != home_region(act) && own < 5 { self.err(format!("{region} needs at least 5 events of its own, has {own}")); }
        }
    }

    fn pools(&mut self) {
        for class in CLASSES {
            let pool = class_pool(class);
            for r in [Rarity::Common, Rarity::Uncommon, Rarity::Rare] {
                self.at = format!("card pool {pool:?} {r:?}");
                let n = self.c.cards.values().filter(|c| c.pool == pool && c.rarity == r && !c.coop_only && c.duo.is_none()).count();
                if n < 4 { self.err(format!("needs at least 4 solo-legal cards, has {n}")); }
            }
        }
        self.at = "relic pool".into();
        for (r, need) in [(Rarity::Common, 5), (Rarity::Uncommon, 5), (Rarity::Rare, 5), (Rarity::Boss, 4), (Rarity::Shop, 1)] {
            let n = self.c.relics.values().filter(|x| x.pool == Pool::Neutral && x.rarity == r && !x.coop_only).count();
            if n < need { self.err(format!("needs at least {need} neutral {r:?} relics, has {n}")); }
        }
        self.at = "potion pool".into();
        let n = self.c.potions.values().filter(|x| x.pool == Pool::Neutral).count();
        if n < 5 { self.err(format!("needs at least 5 neutral potions, has {n}")); }
        self.at = "card pool Neutral".into();
        let n = self.c.cards.values().filter(|x| x.pool == Pool::Neutral && !x.coop_only && matches!(x.rarity, Rarity::Common | Rarity::Uncommon | Rarity::Rare)).count();
        if n < 5 { self.err(format!("needs at least 5 offered cards, has {n}")); }
        self.at = "card pool Curse".into();
        if !self.c.cards.values().any(|x| x.pool == Pool::Curse) { self.err("needs at least 1 curse"); }
    }

    /// Bond may hold back interesting things, never the bread and butter.
    fn unlocks(&mut self) {
        let c = self.c;
        let all = c.cards.values().map(|x| ("card", &x.id, x.pool, x.rarity, x.unlock)).chain(c.relics.values().map(|x| ("relic", &x.id, x.pool, x.rarity, x.unlock)))
            .chain(c.potions.values().map(|x| ("potion", &x.id, x.pool, x.rarity, x.unlock)));
        let mut pools: std::collections::BTreeMap<(&str, Pool), (usize, usize)> = Default::default();
        for (what, id, pool, rarity, unlock) in all {
            self.at = format!("{what} {id}");
            if !(0..=crate::bond::MAX).contains(&unlock) { self.err("unlock must be 0..=5"); }
            let offered = !matches!(pool, Pool::Status | Pool::Curse) && !matches!(rarity, Rarity::Starter | Rarity::Special | Rarity::Event);
            if unlock > 0 && !offered { self.err("is never offered, so it cannot be unlocked"); }
            if offered { let n = pools.entry((what, pool)).or_default(); n.0 += 1; n.1 += usize::from(unlock > 0); }
        }
        for ((what, pool), (n, locked)) in pools {
            self.at = format!("{what} pool {pool:?}");
            if locked * 5 > n && locked > 1 { self.err(format!("{locked} of {n} are locked, at most a fifth may be")); }
        }
    }

    /// A flag that nothing sets can never be read.
    fn flag(&mut self, f: &str) { if !self.c.events.values().any(|e| e.pages.iter().flat_map(|p| &p.options).any(|o| sets(&o.effects, f))) { self.err(format!("no chapter sets the flag `{f}`")); } }

    fn duo(&mut self, c: &CardDef) {
        let Some(partner) = c.duo else { if c.id.starts_with("duo_") || c.tags.iter().any(|t| t == "duo") { self.err("a duo card needs `duo`"); } return };
        let Some(owner) = CLASSES.into_iter().find(|x| class_pool(*x) == c.pool) else { return self.err("a duo card belongs in a hero's pool") };
        if owner == partner { self.err("a duo card needs somebody else"); }
        if c.id != format!("duo_{}_{}", class_sprite(owner), class_sprite(partner)) { self.err("id must be duo_{owner}_{partner}"); }
        if c.rarity != Rarity::Uncommon || c.unlock != 0 || !c.tags.iter().any(|t| t == "duo") { self.err("a duo card is Uncommon, has the tag `duo` and `unlock` 0"); }
    }

    fn special_event(&mut self, e: &EventDef) {
        let options = || e.pages.iter().flat_map(|p| &p.options);
        if let Some((_, chapter)) = e.story {
            if !(1..=4).contains(&chapter) { self.err("chapters of meetings are 1..=4; the fifth is `ending` in stories.ron"); }
            if e.council.is_some() || e.acts.contains(&0) || e.acts.contains(&4) { self.err("a chapter is told at event rooms of acts 1-3 and is no council"); }
            if options().any(|o| has(&o.effects, &|x| matches!(x, RunEffect::Fight { .. } | RunEffect::Party(_)))) { self.err("team-mates are at another event: no Fight, no Party"); }
        } else if options().any(|o| has(&o.effects, &|x| matches!(x, RunEffect::Flag(_)))) { self.err("Flag only works in story chapters"); }
        let Some(c) = &e.council else { return };
        if e.pages.len() != 1 || e.acts.contains(&0) { self.err("a council has one page and is no blessing"); }
        let n = e.pages.first().map_or(0, |p| p.options.len()) as i32;
        if n < 2 { self.err("a council needs something to decide"); }
        if options().any(|o| o.requires.is_some()) { self.err("options of a council are open to everybody: no `requires`"); }
        let mut all: Vec<&[RunEffect]> = options().map(|o| o.effects.as_slice()).collect();
        match c {
            Council::Vote { consolation, outvoted } => { if consolation.is_empty() || outvoted.is_empty() { self.err("whoever is outvoted gets a consolation"); } all.push(consolation); }
            Council::Secret { outcomes } => {
                if !outcomes.last().is_some_and(|o| o.when.is_empty()) { self.err("the last outcome must always hold: leave out its `when`"); }
                for o in outcomes {
                    all.push(&o.everyone);
                    all.extend(o.choosers.iter().map(|x| x.1.as_slice()));
                    let known = o.choosers.iter().map(|x| x.0).chain(o.when.iter().filter_map(|c| match c { Count::All(i) | Count::Nobody(i) | Count::AtLeast(i, _) | Count::Exactly(i, _) | Count::Most(i) => Some(*i), _ => None })).all(|i| (0..n).contains(&i));
                    if !known { self.err("an outcome names an option that is not there"); }
                }
            }
        }
        for v in all {
            self.run_effects(v, Some(&BTreeSet::new()));
            if has(v, &|x| matches!(x, RunEffect::Fight { .. } | RunEffect::Page(_) | RunEffect::Party(_))) { self.err("councils know no Fight, Page or Party: everybody gets their own effects"); }
        }
    }

    fn modifiers_of_runs(&mut self) {
        for (id, m) in &self.c.modifiers {
            self.at = format!("modifier {id}");
            if m.rules.is_empty() || m.text.is_empty() || m.name.is_empty() || m.icon.is_empty() { self.err("needs rules, name, text and icon"); }
            if m.toll && m.group.is_some() { self.err("tolls have no group"); }
            if m.toll && m.score_pct < 0 { self.err("a toll never costs score"); }
            for r in &m.rules {
                match r {
                    Rule::EnemyStart(s, _) | Rule::HeroStart(s, _) => self.status(s),
                    Rule::Hero(x) => { self.modifiers(std::slice::from_ref(x)); if matches!(x, Modifier::DrawnCost(_) | Modifier::KeepBlockPerStack(_)) { self.err("counts stacks: only for statuses"); } }
                    Rule::Start(e) | Rule::EachFloor(e) | Rule::EachAct(e) | Rule::AfterBoss(e) => self.run_effects(e, None),
                    Rule::Swap(a, b) if a == b || [a, b].contains(&&NodeKind::Boss) => self.err("Swap needs two different kinds of room, not the boss"),
                    _ => {}
                }
                // These are read when the run starts, or once.
                let early = matches!(r, Rule::StartGold(_) | Rule::RandomDeck(_));
                if m.toll && early { self.err(format!("{r:?} means nothing for a toll")); }
            }
        }
        self.at = "modifiers".into();
        for f in [Feel::Harder, Feel::Strange] { if !self.c.modifiers.values().any(|m| m.feel == f && !m.toll && !m.party_only) { self.err(format!("a weekly run needs a {f:?} one")); } }
        let tolls: Vec<&ModifierDef> = self.c.modifiers.values().filter(|m| m.toll && !m.party_only).collect();
        if tolls.iter().filter(|m| m.max <= 0).count() < 3 { self.err("at least 3 tolls must be there for ever (max: 0)"); }
    }

    fn loadouts(&mut self) {
        for (id, l) in &self.c.loadouts {
            self.at = format!("loadout {id}");
            let own = class_pool(l.class);
            for (c, n) in &l.deck {
                self.card(c);
                if *n < 1 { self.err(format!("{n} copies of {c}")); }
                if self.c.cards.get(c).is_some_and(|c| c.pool != own) { self.err(format!("{c} is not a card of this hero")); }
            }
            self.relic(&l.relic);
            if self.c.relics.get(&l.relic).is_some_and(|r| r.rarity != Rarity::Starter || r.pool != own) { self.err("the relic must be a Starter one of this hero"); }
            if !(0..=crate::bond::MAX).contains(&l.bond) { self.err("bond must be 0..=5"); }
            if l.text.is_empty() || l.name.is_empty() { self.err("needs a name and a text"); }
        }
        for class in CLASSES {
            self.at = format!("loadouts of {class:?}");
            let all = self.c.loadouts_of(class);
            if all.first().is_none_or(|l| l.bond != 0 || l.id != format!("{}_classic", class_sprite(class))) { self.err("the classic one comes first: id {hero}_classic, bond 0"); }
            if all.iter().filter(|l| l.bond == 0).count() > 1 { self.err("only the classic is open from the start"); }
        }
    }

    fn stories(&mut self) {
        for (id, s) in &self.c.stories {
            self.at = format!("story {id}");
            for p in &s.ending { for (f, _) in &p.if_flag { self.flag(f); } }
            if s.ending.is_empty() { self.err("has no ending"); }
            let Some(class) = s.class else { if id != "morning" || !s.chapters.is_empty() { self.err("only `morning` belongs to no hero, and has no chapters"); } continue };
            if id != class_sprite(class) { self.err("the id is the hero's sprite"); }
            if s.chapters.len() != 5 { self.err("needs five chapters, the last one named for the ending"); }
            for n in 1..=4 { let have = self.c.events.values().filter(|e| e.story == Some((class, n))).count(); if have != 1 { self.err(format!("chapter {n} is told by {have} events instead of one")); } }
            let Some(k) = &s.keepsake else { self.err("has no keepsake"); continue };
            self.relic(k);
            if self.c.relics.get(k).is_some_and(|r| r.rarity != Rarity::Starter) { self.err("the keepsake must have the rarity Starter, or it would be found in chests"); }
            if self.c.loadouts.values().any(|l| l.relic == *k) { self.err("the keepsake is the relic of a loadout"); }
            if !self.c.events.values().any(|e| e.story == Some((class, 4)) && e.pages.iter().flat_map(|p| &p.options).any(|o| has(&o.effects, &|x| matches!(x, RunEffect::Relic(r) if r == k)))) { self.err("chapter 4 does not give the keepsake"); }
        }
        for e in self.c.events.values() {
            let Some((class, n)) = e.story else { continue };
            if self.c.story_of(class).is_none() { self.at = format!("event {}", e.id); self.err(format!("chapter {n} of a story that is not in stories.ron")); }
        }
    }
}

/// Is there such an effect anywhere in here?
fn has(v: &[RunEffect], f: &dyn Fn(&RunEffect) -> bool) -> bool {
    v.iter().any(|e| f(e) || match e {
        RunEffect::Roll(l) => l.iter().any(|x| has(&x.2, f)),
        RunEffect::If(_, v) | RunEffect::Party(v) => has(v, f),
        RunEffect::Fight { rewards, .. } => has(rewards, f),
        _ => false,
    })
}
fn sets(v: &[RunEffect], flag: &str) -> bool { has(v, &|e| matches!(e, RunEffect::Flag(f) if f == flag)) }

/// A card as it is played, before or after its upgrade.
struct CardFace<'a> { cost: &'a Cost, effects: &'a [Effect], keys: &'a [Keyword] }

impl CardFace<'_> {
    /// With Gust drawn cards are free, so in Kite's deck a card that replaces itself for nothing goes round for ever.
    fn loops(&self, pool: Pool) -> bool {
        let text = format!("{:?}", self.effects);
        let (draws, gust) = (text.contains("Draw {"), text.contains("\"gust\""));
        !self.keys.contains(&Keyword::Exhaust) && draws && (gust || pool == Pool::Ptero && *self.cost == Cost::E(0))
    }
    /// Hilda gets cards back; one that does so for nothing would fetch the other, and that one the first.
    fn returns_free(&self) -> bool {
        let text = format!("{:?}", self.effects);
        let back = ["from: Discard, to: Hand", "from: Exhaust, to: Hand", "from: Discard, to: Draw", "from: Exhaust, to: Draw"].iter().any(|x| text.contains(x));
        *self.cost == Cost::E(0) && !self.keys.contains(&Keyword::Exhaust) && back
    }
}

/// Is there a heal in here whose size is written in the data?
fn heals(v: &[Effect]) -> bool {
    v.iter().any(|e| match e {
        Effect::Heal { amount, .. } => !amount.derived(),
        Effect::If { then, otherwise, .. } => heals(then) || heals(otherwise),
        Effect::Repeat { effects, .. } => heals(effects),
        _ => false,
    })
}

/// Does this effect list mention `Who::Target` anywhere?
pub(crate) fn uses_target(v: &[Effect]) -> bool {
    // The Debug form names every selector; this runs on load/validation only.
    v.iter().any(|e| { let s = format!("{e:?}"); s.contains("to: Target") || s.contains("(Target") })
}
