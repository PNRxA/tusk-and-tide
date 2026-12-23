//! Rules text generated from content data, so a card can never lie about what it does.
//! Markup is documented on `CardView::text`.
use crate::{combat::*, content::Content, model::*, protocol::*, schema::*};

/// Live numbers: the fight, plus the context the card would be played in. With a target in it, what is aimed at the target reads as it would hit it.
#[derive(Clone)]
pub struct Live<'a> { pub look: Look<'a>, pub ctx: Ctx, pub card: &'a Card }

struct Writer<'a> {
    db: &'static Content,
    live: Option<Live<'a>>,
    /// Card being described (for "this card").
    own: &'a str,
    targeting: Targeting,
    bonus: i32,
    /// Inside a hook: numbers there are not card numbers.
    hook: bool,
    kind: CardKind,
    /// What `LastCards` counts, set by the card-moving effect before it.
    counted: std::cell::Cell<&'static str>,
    /// Statuses the card has changed on its target so far: how many there will be is not known.
    touched: std::cell::RefCell<Vec<Id>>,
    /// The fight as the card has left it so far, see `Look::foresee`.
    ahead: std::cell::RefCell<Option<Combat>>,
}

/// One instruction, split so that neighbours can be merged: "Gain 2 Might" + "Gain 1 Hide".
struct Clause { verb: String, object: String, tail: String, merge: bool }
impl Clause {
    fn whole(s: impl Into<String>) -> Clause { Clause { verb: s.into(), object: String::new(), tail: String::new(), merge: false } }
    fn new(verb: &str, object: String, tail: String, merge: bool) -> Clause { Clause { verb: verb.into(), object, tail, merge } }
    fn text(&self) -> String { format!("{}{}{}", self.verb, self.object, self.tail) }
}

fn b(n: i32) -> String { format!("[b]{n}[/b]") }
fn num(base: i32, live: Option<i32>) -> String {
    match live { Some(l) if l > base => format!("[up]{l}[/up]"), Some(l) if l < base => format!("[down]{l}[/down]"), _ => b(base) }
}
pub fn capital(s: &str) -> String {
    let mut c = s.chars();
    c.next().map(|x| x.to_uppercase().chain(c).collect()).unwrap_or_default()
}
fn lower(s: &str) -> String {
    let mut c = s.chars();
    c.next().map(|x| x.to_lowercase().chain(c).collect()).unwrap_or_default()
}
fn plural(name: &str) -> String {
    if name == "Fish" || name.ends_with("Herring") || name.ends_with('s') { return name.into(); }
    if let Some(x) = name.strip_suffix("Tooth") { return format!("{x}Teeth"); }
    if let Some(x) = name.strip_suffix('y') && !x.ends_with(['a', 'e', 'o', 'u']) { return format!("{x}ies"); }
    if name.ends_with("ch") || name.ends_with("sh") || name.ends_with('x') { return format!("{name}es"); }
    format!("{name}s")
}
fn article(noun: &str) -> &'static str { if noun.starts_with(['A', 'E', 'I', 'O', 'U', 'a', 'e', 'i', 'o', 'u']) { "an" } else { "a" } }
pub fn keyword(id: &str) -> String { format!("[kw={id}]{}[/kw]", capital(id)) }
pub fn keyword_id(k: Keyword) -> &'static str {
    match k { Keyword::Exhaust => "exhaust", Keyword::Ethereal => "ethereal", Keyword::Innate => "innate", Keyword::Retain => "retain", Keyword::Unplayable => "unplayable" }
}
/// Rules terms that are neither statuses nor on a card's keyword list, with their help text.
pub const KEYWORDS: [(&str, &str, &str); 8] = [
    ("block", "Block", "Absorbs damage. Expires at the start of your turn."),
    ("energy", "Energy", "Spent to play cards. Refills every turn."),
    ("exhaust", "Exhaust", "Removed until the end of the fight."),
    ("ethereal", "Ethereal", "Exhausts if it is still in your hand when your turn ends."),
    ("innate", "Innate", "Always in your opening hand."),
    ("retain", "Retain", "Stays in your hand at the end of your turn."),
    ("unplayable", "Unplayable", "Cannot be played."),
    ("upgrade", "Upgrade", "Improves a card. In a fight, it lasts until the fight ends."),
];

fn block() -> String { "[kw=block]Block[/kw]".into() }

impl Writer<'_> {
    fn status(&self, id: &str) -> String { format!("[kw={id}]{}[/kw]", self.db.statuses.get(id).map_or(id, |s| &s.name)) }
    fn card(&self, id: &str, count: i32, up: bool) -> String {
        let name = self.db.cards.get(id).map_or(id, |c| &c.name);
        let plus = if up { "+" } else { "" };
        format!("[kw=card:{id}]{}{plus}[/kw]", if count == 1 { name.to_string() } else { plural(name) })
    }

    // ------------------------------------------------------------ amounts

    /// Split into a constant and "per" terms: (coefficient, divisor, singular noun).
    fn linear(&self, a: &Amount) -> (i32, Vec<(i32, i32, String)>) {
        let term = |s: String| (0, vec![(1, 1, s)]);
        match a {
            Amount::N(n) => (*n, vec![]),
            Amount::Add(v) => v.iter().fold((0, vec![]), |(n, mut t), x| { let (m, u) = self.linear(x); t.extend(u); (n + m, t) }),
            Amount::Mul(x, k) => { let (n, t) = self.linear(x); (n * k, t.into_iter().map(|(c, d, s)| (c * k, d, s)).collect()) }
            Amount::Div(x, k) => { let (n, t) = self.linear(x); (n.checked_div(*k).unwrap_or(0), t.into_iter().map(|(c, d, s)| (c, d * k, s)).collect()) }
            Amount::X => term("Energy spent".into()),
            Amount::Stacks => term("stack".into()),
            Amount::Trigger => term("point".into()),
            Amount::StatusOf(w, s) => {
                let s = self.status(s);
                term(match w { Who::Me => s, Who::Target | Who::Source => format!("{s} on the target"), Who::AllFoes => format!("{s} on all enemies"), Who::AllAllies => format!("{s} in your party"), _ => format!("{s} on them") })
            }
            Amount::BlockOf(w) => term(match w { Who::Me => block(), Who::Target => format!("{} on the target", block()), _ => format!("{} on them", block()) }),
            Amount::HpLostOf(Who::Me) => term("HP you lost this fight".into()),
            Amount::HpLostOf(_) => term("HP lost this fight".into()),
            Amount::CountOf(w) => term(match w { Who::AllFoes => "enemy", Who::AllAllies => "player", Who::OtherAllies => "ally", _ => "target" }.into()),
            Amount::CardsInPile(p) => term(format!("card in your {}", pile(*p))),
            Amount::CardsMatching(p, f) => term(format!("{} in your {}", self.noun(f, 1), pile(*p))),
            Amount::CardsPlayedThisTurn => term(if self.hook { "card played this turn" } else { "other card played this turn" }.into()),
            Amount::AttacksPlayedThisTurn => term(if self.hook { "Attack played this turn" } else { "other Attack played this turn" }.into()),
            Amount::SkillsPlayedThisTurn => term(if self.hook { "Skill played this turn" } else { "other Skill played this turn" }.into()),
            Amount::CardsDrawnThisTurn => term("extra card drawn this turn".into()),
            Amount::CardsDiscardedThisTurn => term("card discarded this turn".into()),
            Amount::PlayedThisTurn(f) => term(format!("{}{} played this turn", if self.hook { "" } else { "other " }, self.noun(f, 1))),
            Amount::PlayedLastTurn(f) => term(format!("{} played last turn", self.noun(f, 1))),
            Amount::TimesPlayed => term("time already played this fight".into()),
            Amount::LastDamage => term("unblocked damage dealt".into()),
            Amount::LastCards => term(self.counted.get().into()),
            Amount::Energy => term("Energy left".into()),
            Amount::Turn => term("turn".into()),
        }
    }

    /// Ask the fight as the card has left it so far.
    fn now<R>(&self, ask: impl FnOnce(&Live) -> R) -> Option<R> {
        let ahead = self.ahead.borrow();
        self.live.as_ref().map(|l| ask(&Live { look: l.look.at(&ahead), ctx: l.ctx.clone(), card: l.card }))
    }
    fn foresee(&self, e: &Effect) { if let Some(l) = &self.live { l.look.foresee(e, &l.ctx, &mut self.ahead.borrow_mut()); } }

    /// The enemy the card is held over, if this effect goes to it.
    fn over(&self, w: &Who) -> Option<UnitId> { self.live.as_ref().and_then(|l| l.ctx.target).filter(|_| *w == Who::Target) }

    /// ("[b]8[/b]", ", +[b]2[/b] per Fury (now [b]14[/b])"). `real` turns a raw total into the final number.
    fn amount(&self, a: &Amount, real: &dyn Fn(&Live, i32) -> i32) -> (String, String) { self.amount_at(a, None, real) }
    /// Damage to the enemy `at` also colours its total, by what it is without modifiers.
    fn amount_at(&self, a: &Amount, at: Option<UnitId>, real: &dyn Fn(&Live, i32) -> i32) -> (String, String) {
        let (n, terms) = self.linear(a);
        let now = |a: &Amount| self.now(|l| { let n = l.look.amount(a, &l.ctx); (n, real(l, n)) });
        if terms.is_empty() { return (num(n, now(a).map(|x| x.1)), String::new()); }
        let part = |c: i32, d: i32, s: &str| if d == 1 { (b(c), format!(" per {s}")) } else { (b(c), format!(" per {} {}", b(d), if s.contains('[') || s.contains("damage") { s.to_string() } else { plural(s) })) };
        let mut head = None;
        let mut tail = String::new();
        if n != 0 { head = Some(b(n)); }
        for (c, d, s) in &terms {
            let (k, per) = part(*c, *d, s);
            if head.is_none() { head = Some(k); tail += &per; } else { tail += &format!(", {}{k}{per}", if *c > 0 { "+" } else { "" }); }
        }
        // Totals that depend on the target or on earlier effects are not known yet. The target is, once the card is held over it.
        let target = |t: &str| t.contains("target") && (self.over(&Who::Target).is_none() || self.touched.borrow().iter().any(|s| t.contains(&self.status(s))));
        let known = !terms.iter().any(|t| target(&t.2) || t.2.contains("dealt") || t.2 == self.counted.get() || t.2 == "stack" || t.2 == "point");
        if known && let Some((raw, v)) = now(a) { tail += &format!(" (now {})", if at.is_some() { num(raw, Some(v)) } else { b(v) }); }
        (head.unwrap_or_else(|| b(0)), tail)
    }
    fn plain(&self, a: &Amount) -> (String, String) { self.amount(a, &|_, n| n) }
    fn is_one(&self, a: &Amount) -> bool { *a == Amount::N(1) }

    fn times(&self, a: &Amount) -> String {
        match a {
            Amount::N(1) => String::new(),
            Amount::N(2) => " twice".into(),
            Amount::N(n) => format!(" {} times", b(*n)),
            Amount::X => " [b]X[/b] times".into(),
            _ => {
                let (n, t) = self.linear(a);
                let now = self.now(|l| l.look.amount(a, &l.ctx)).map_or(String::new(), |n| format!(" (now {} time{})", b(n), if n == 1 { "" } else { "s" }));
                let per: Vec<String> = t.iter().map(|(c, _, s)| if *c == 1 { format!("per {s}") } else { format!("{} times per {s}", b(*c)) }).collect();
                let per = per.join(" and ");
                match n { 0 => format!(" {}{now}", per.replace("per ", "once per ")), 1 => format!(", and again {per}{now}"), n => format!(" {} times, and again {per}{now}", b(n)) }
            }
        }
    }

    /// A filtered card noun: "Egg", "cards costing 1 or less".
    fn noun(&self, f: &CardFilter, count: i32) -> String {
        let many = |s: String| if count == 1 { s } else { plural(&s) };
        match f {
            CardFilter::Any | CardFilter::Upgradable => many("card".into()),
            CardFilter::Kind(k) => many(format!("{k:?}")),
            CardFilter::Id(id) => self.card(id, count, false),
            CardFilter::Pool(p) => many(format!("{p:?} card")),
            CardFilter::Tag(t) => many(capital(t)),
            CardFilter::CostAtMost(0) => format!("{} costing [b]0[/b]", many("card".into())),
            CardFilter::CostAtMost(n) => format!("{} costing {} or less", many("card".into()), b(*n)),
            CardFilter::CostAtLeast(n) => format!("{} costing {} or more", many("card".into()), b(*n)),
            CardFilter::Not(x) => match &**x {
                CardFilter::Id(id) if id == self.own => many("other card".into()),
                CardFilter::Kind(k) => many(format!("non-{k:?} card")),
                CardFilter::Tag(t) => many(format!("non-{} card", capital(t))),
                _ => many("other card".into()),
            },
        }
    }

    /// "a card", "2 random Eggs", "up to 3 cards", "all your Eggs".
    fn picked(&self, how: &Pick, f: &CardFilter) -> String {
        let some = |n: i32, adj: &str| {
            let noun = format!("{adj}{}", self.noun(f, n));
            if n == 1 { let bare = noun.split(']').next_back().filter(|s| !s.is_empty()).unwrap_or(&noun); format!("{} {noun}", article(bare)) } else { format!("{} {noun}", b(n)) }
        };
        match how {
            Pick::Choose(n) => some(*n, ""),
            Pick::Random(n) => some(*n, "random "),
            Pick::UpTo(n) => format!("up to {} {}", b(*n), self.noun(f, *n)),
            Pick::All => format!("all {}", self.noun(f, 2)),
        }
    }

    // ------------------------------------------------------------ people

    fn aimed(&self) -> &'static str { match self.targeting { Targeting::Ally => "an ally", Targeting::Player => "a player", _ => "the target" } }
    fn friendly(&self) -> bool { matches!(self.targeting, Targeting::Ally | Targeting::Player) }

    /// Phrase after "damage" / "Apply 2 Venom".
    fn at(&self, w: &Who, several: bool) -> String {
        match w {
            Who::Target => String::new(),
            Who::AllFoes => " to all enemies".into(),
            Who::RandomFoe if several => " to random enemies".into(),
            Who::RandomFoe => " to a random enemy".into(),
            Who::LowestHpFoe => " to the weakest enemy".into(),
            Who::HighestHpFoe => " to the healthiest enemy".into(),
            Who::Me => " to yourself".into(),
            Who::Source => " to the attacker".into(),
            Who::AllAllies => " to everyone in your party".into(),
            Who::OtherAllies => " to your allies".into(),
            Who::RandomAlly => " to a random player".into(),
            Who::LowestHpAlly => " to the weakest player".into(),
        }
    }
    /// Subject and verb for something a unit receives: "Gain ", "Everyone gains ".
    fn gets(&self, w: &Who, verb: &str) -> String {
        let s = if verb == "heal" { "heals".to_string() } else if verb == "lose" { "loses".into() } else { format!("{verb}s") };
        match w {
            Who::Me => format!("{} ", capital(verb)),
            Who::Target => format!("{} {s} ", capital(self.aimed())),
            Who::AllAllies => format!("Everyone {s} "),
            Who::OtherAllies => format!("Allies {verb} "),
            Who::RandomAlly => format!("A random player {s} "),
            Who::LowestHpAlly => format!("The weakest player {s} "),
            Who::AllFoes => format!("All enemies {verb} "),
            Who::RandomFoe => format!("A random enemy {s} "),
            Who::LowestHpFoe => format!("The weakest enemy {s} "),
            Who::HighestHpFoe => format!("The healthiest enemy {s} "),
            Who::Source => format!("The attacker {s} "),
        }
    }

    // ------------------------------------------------------------ effects

    fn effects(&self, v: &[Effect]) -> Vec<String> {
        let mut out: Vec<Clause> = vec![];
        for (i, e) in v.iter().enumerate() {
            if i > 0 { self.foresee(&v[i - 1]); }
            let c = self.effect(e);
            if let Some(last) = out.last_mut() && last.merge && c.merge && last.verb == c.verb && last.tail == c.tail && !last.object.contains(" and ") {
                last.object = format!("{} and {}", last.object, c.object);
            } else { out.push(c); }
        }
        out.iter().map(Clause::text).filter(|s| !s.is_empty()).collect()
    }
    /// Effects as one flowing phrase in lower case: "draw a card and gain 1 Energy".
    fn phrase(&self, v: &[Effect]) -> String {
        let v: Vec<String> = self.effects(v).iter().map(|s| lower(s)).collect();
        match v.split_last() { Some((l, rest)) if !rest.is_empty() => format!("{} and {l}", rest.join(", ")), Some((l, _)) => l.clone(), None => "nothing happens".into() }
    }

    /// The phrase for effects inside another one, once `paid` is done. What they leave behind is up to the outer one.
    fn part(&self, paid: &[Effect], v: &[Effect]) -> String {
        let before = self.ahead.borrow().clone();
        for e in paid { self.foresee(e); }
        let s = self.phrase(v);
        self.ahead.replace(before);
        s
    }

    fn effect(&self, e: &Effect) -> Clause {
        match e {
            Effect::Damage { amount, times, to } => {
                let bonus = if self.hook { 0 } else { self.bonus };
                let with = if bonus == 0 { amount.clone() } else { Amount::Add(vec![amount.clone(), Amount::N(bonus)]) };
                let at = self.over(to);
                let (n, tail) = self.amount_at(&with, at, &|l, n| l.look.hit(l.ctx.me, at, n + l.ctx.grow, Some(l.card), CtxKind::Card));
                Clause::whole(format!("Deal {n} damage{}{}{tail}", self.at(to, !self.is_one(times)), self.times(times)))
            }
            Effect::RawDamage { amount, to } => {
                let at = self.over(to);
                let (n, tail) = self.amount_at(amount, at, &|l, n| at.map_or(n, |u| l.look.after_cap(u, n)));
                if *to == Who::Me { Clause::whole(format!("Take {n} damage{tail}")) } else { Clause::whole(format!("Deal {n} damage{}{tail}", self.at(to, false))) }
            }
            Effect::LoseHp { amount, to } => {
                let (n, tail) = self.plain(amount);
                let tail = if *to == Who::Target { tail.replace(" on the target", "") } else { tail };
                Clause::whole(format!("{}{n} HP{tail}", self.gets(to, "lose")))
            }
            Effect::Heal { amount, to } => {
                let (n, tail) = self.plain(amount);
                Clause::whole(format!("{}{n} HP{tail}", self.gets(to, "heal")))
            }
            Effect::Block { amount, to } => {
                let (n, tail) = if self.hook { self.plain(amount) } else { self.amount(amount, &|l, n| l.look.block(l.ctx.me, n + l.ctx.grow, CtxKind::Card)) };
                Clause::new(&self.gets(to, "gain"), format!("{n} {}", block()), tail.clone(), tail.is_empty())
            }
            Effect::Apply { status, amount, to } => {
                let c = self.apply(status, amount, to);
                if *to == Who::Target { self.touched.borrow_mut().push(status.clone()); }
                c
            }
            Effect::Remove { status, to } => {
                let s = self.status(status);
                let all = if self.db.statuses.get(status).is_some_and(|d| d.stacks) { "all " } else { "" };
                Clause::whole(format!("{}{all}{s}", self.gets(to, "lose")))
            }
            Effect::Cleanse { count, to } => {
                let what = match count { None => "all debuffs".into(), Some(1) => "a random debuff".into(), Some(n) => format!("{} random debuffs", b(*n)) };
                Clause::whole(match to { Who::Me => format!("Remove {what}"), Who::Target => format!("Remove {what} from {}", self.aimed()), _ => format!("{}{what}", self.gets(to, "lose")) })
            }
            Effect::MultiplyStatus { status, by, to } => {
                let verb = match by { 2 => "Double".into(), 3 => "Triple".into(), n => format!("Multiply by {}", b(*n)) };
                let whose = match to { Who::Me => "your", Who::AllFoes => "all enemies'", Who::Target if self.friendly() => "their", _ => "its" };
                Clause::whole(format!("{verb} {whose} {}", self.status(status)))
            }
            Effect::Draw { amount, to } => {
                let verb = self.gets(to, "draw");
                if self.is_one(amount) { return Clause::whole(format!("{verb}a card")); }
                let (n, tail) = self.plain(amount);
                let noun = if n == b(1) { "card" } else { "cards" };
                Clause::whole(format!("{verb}{n} {noun}{tail}"))
            }
            Effect::Energy { amount, to } => {
                let (n, tail) = self.plain(amount);
                Clause::new(&self.gets(to, "gain"), format!("{n} [kw=energy]Energy[/kw]"), tail.clone(), tail.is_empty())
            }
            Effect::AddCard { card, pile: p, count, upgraded, to } => {
                let (n, tail) = self.plain(count);
                let k = if let Amount::N(n) = count { *n } else if n == b(1) { 1 } else { 2 };
                let name = self.card(card, k, *upgraded);
                let what = if self.is_one(count) { let raw = self.db.cards.get(card).map_or("", |c| &c.name); format!("{} {name}", article(raw)) } else { format!("{n} {name}") };
                let whose = match to { Who::Me => "your".into(), Who::Target => format!("{}'s", self.aimed()), Who::AllAllies => "everyone's".into(), Who::OtherAllies => "your allies'".into(), _ => "their".to_string() };
                Clause::whole(format!("Add {what} to {whose} {}{tail}", pile(*p)))
            }
            Effect::AddRandom { from, pile: p, count, upgraded, to } => {
                let plus = if *upgraded { "[kw=upgrade]Upgraded[/kw] " } else { "" };
                let (n, tail) = self.plain(count);
                let what = if self.is_one(count) { format!("a random {plus}{}", self.noun(from, 1)) } else { format!("{n} random {plus}{}", self.noun(from, 2)) };
                let whose = match to { Who::Me => "your".into(), Who::Target => format!("{}'s", self.aimed()), Who::AllAllies => "everyone's".into(), Who::OtherAllies => "your allies'".into(), _ => "their".to_string() };
                Clause::whole(format!("Add {what} to {whose} {}{tail}", pile(*p)))
            }
            Effect::StealCards { count, .. } => { let (n, tail) = self.plain(count); Clause::whole(format!("Steal {n} random cards{tail}")) }
            Effect::Discover { pool, kind, options, free } => {
                let pool = match pool { Pool::Neutral => "neutral ".into(), Pool::Status | Pool::Curse => String::new(), p => format!("{p:?} ") };
                let noun = kind.map_or("cards".into(), |k| plural(&format!("{k:?}")));
                Clause::whole(format!("Choose 1 of {} {pool}{noun} to add to your hand{}", b(*options), if *free { ". It costs [b]0[/b] this turn" } else { "" }))
            }
            Effect::Discard { pick, filter } => {
                self.counted.set("card discarded");
                if matches!((pick, filter), (Pick::All, CardFilter::Any)) { return Clause::whole("Discard your hand"); }
                Clause::whole(format!("Discard {}", self.picked(pick, filter)))
            }
            Effect::Exhaust { pick, from, filter } => {
                self.counted.set("card Exhausted");
                if matches!((pick, filter, from), (Pick::All, CardFilter::Any, Pile::Hand)) { return Clause::whole("[kw=exhaust]Exhaust[/kw] your hand"); }
                let from = match (from, pick) { (Pile::Hand, Pick::All) => " in your hand".into(), (Pile::Hand, _) => String::new(), (p, _) => format!(" in your {}", pile(*p)) };
                Clause::whole(format!("[kw=exhaust]Exhaust[/kw] {}{from}", self.picked(pick, filter)))
            }
            Effect::Move { pick, from, to, filter } => Clause::whole(match to {
                Pile::Draw => format!("Put {} from your {} on top of your draw pile", self.picked(pick, filter), pile(*from)),
                _ => format!("Put {} from your {} into your {}", self.picked(pick, filter), pile(*from), pile(*to)),
            }),
            Effect::UpgradeCards { pick, from, filter } => Clause::whole(format!("[kw=upgrade]Upgrade[/kw] {} in your {}", self.picked(pick, filter), pile(*from))),
            Effect::Duplicate { pick, from, filter } => Clause::whole(format!("Copy {} in your {} into your hand", self.picked(pick, filter), pile(*from)).replace(" in your hand into your hand", " in your hand")),
            Effect::ModifyCost { pick, by, from, filter, combat } => {
                let span = if *combat { "this fight" } else { "this turn" };
                let delta = if *by < 0 { format!("{} less", b(-by)) } else { format!("{} more", b(*by)) };
                let one = matches!(pick, Pick::Choose(1) | Pick::Random(1));
                let place = if *from == Pile::Hand { String::new() } else { format!(" in your {}", pile(*from)) };
                let who = match pick { Pick::Choose(_) | Pick::UpTo(_) => format!("{} you choose", self.picked(pick, filter)), Pick::All => format!("{}{}", self.picked(pick, filter), if place.is_empty() { " in your hand" } else { "" }), _ => self.picked(pick, filter) };
                Clause::whole(format!("{}{place} cost{} {delta} {span}", capital(&who), if one { "s" } else { "" }))
            }
            Effect::PlayTop { count, exhaust } => {
                let (n, tail) = self.plain(count);
                let one = self.is_one(count);
                let what = if one { "the top card".into() } else { format!("the top {n} cards") };
                Clause::whole(format!("Play {what} of your draw pile{}{tail}", match (exhaust, one) { (true, true) => " and [kw=exhaust]Exhaust[/kw] it", (true, false) => " and [kw=exhaust]Exhaust[/kw] them", _ => "" }))
            }
            Effect::RepeatLastTurn { count, filter } => {
                self.counted.set("card repeated");
                if self.is_one(count) { return Clause::whole(format!("Play the last {} of your previous turn again, at a random target", self.noun(filter, 1))); }
                let (n, tail) = self.plain(count);
                Clause::whole(format!("Play the last {n} {} of your previous turn again, at random targets{tail}", self.noun(filter, 2)))
            }
            Effect::Echo { count, filter } => {
                if self.is_one(count) { return Clause::whole(format!("Your next {} this turn is played twice", self.noun(filter, 1))); }
                let (n, tail) = self.plain(count);
                Clause::whole(format!("Your next {n} {} this turn are played twice{tail}", self.noun(filter, 2)))
            }
            Effect::CostSelf { by, combat } => Clause::whole(format!("This costs {} {} {}", b(by.abs()), if *by < 0 { "less" } else { "more" }, if *combat { "this fight" } else { "this turn" })),
            Effect::GrowSelf { amount } => Clause::whole(format!("This card grows by {} this fight", b(*amount))),
            Effect::TransformSelf { into } => {
                let raw = self.db.cards.get(into).map_or("", |c| &c.name);
                Clause::whole(format!("Becomes {} {}", article(raw), self.card(into, 1, false)))
            }
            Effect::ExhaustSelf => Clause::whole("[kw=exhaust]Exhaust[/kw] this card"),
            Effect::EndTurn => Clause::whole("End your turn"),
            Effect::GainGold { amount } => {
                if let Amount::N(n) = amount && *n < 0 { return Clause::whole(format!("Lose {} Gold", b(-n))); }
                let (n, tail) = self.plain(amount);
                Clause::whole(format!("Gain {n} Gold{tail}"))
            }
            Effect::StealGold { amount } => { let (n, tail) = self.plain(amount); Clause::whole(format!("Steal {n} Gold{tail}")) }
            Effect::Summon { enemy, count } => {
                let name = self.db.enemies.get(enemy).map_or(enemy.as_str(), |e| &e.name);
                if self.is_one(count) { return Clause::whole(format!("Summon {} {name}", article(name))); }
                let (n, tail) = self.plain(count);
                Clause::whole(format!("Summon {n} {}{tail}", plural(name)))
            }
            Effect::Flee => Clause::whole("Flee"),
            Effect::Die => Clause::whole("Die"),
            Effect::If { cond, then, otherwise } => self.branch(cond, then, otherwise),
            Effect::Repeat { times, effects } => {
                if let [Effect::Damage { amount, times: Amount::N(1), to }] = effects.as_slice() {
                    return self.effect(&Effect::Damage { amount: amount.clone(), times: times.clone(), to: to.clone() });
                }
                let n = match times { Amount::X => "[b]X[/b] times".into(), Amount::N(2) => "Twice".into(), _ => capital(self.times(times).trim_start_matches([',', ' '])) };
                Clause::whole(format!("{n}: {}", self.part(&[], effects)))
            }
        }
    }

    fn apply(&self, status: &str, amount: &Amount, to: &Who) -> Clause {
        let Some(d) = self.db.statuses.get(status) else { return Clause::whole("") };
        let name = self.status(status);
        let (neg, amount) = match amount { Amount::N(n) if *n < 0 => (true, Amount::N(-n)), a => (false, a.clone()) };
        let (n, tail) = if d.stacks { self.plain(&amount) } else { (String::new(), String::new()) };
        // Delayed resources read better spelled out.
        let later = match status { "next_block" => Some(("gain", block())), "next_energy" => Some((if neg { "lose" } else { "gain" }, "[kw=energy]Energy[/kw]".into())), "next_draw" => Some(("draw", if self.is_one(&amount) { "card".into() } else { "cards".into() })), _ => None };
        if let Some((verb, what)) = later { return Clause::whole(format!("{}{n} {what} next turn{tail}", self.gets(to, verb))); }
        // Powers spell out what their status does rather than naming it.
        if self.kind == CardKind::Power && !self.hook && !neg && tail.is_empty() && self.only_from_powers(status) {
            let text = fill(&d.text.replace("{max}", &d.max.unwrap_or(0).to_string()), &n, 5);
            let text = text.trim_end_matches('.');
            return Clause::whole(match to { Who::Me => text.to_string(), Who::AllAllies => format!("Everyone gets: {text}"), Who::OtherAllies => format!("Allies get: {text}"), t => format!("{}{name}: {text}", self.gets(t, "gain")) });
        }
        let what = if n.is_empty() { name } else { format!("{n} {name}") };
        let simple = tail.is_empty();
        if neg { return Clause::new(&self.gets(to, "lose"), what, tail, simple); }
        let mine = matches!(to, Who::Me | Who::AllAllies | Who::OtherAllies | Who::RandomAlly | Who::LowestHpAlly) || (*to == Who::Target && self.friendly());
        if mine { Clause::new(&self.gets(to, "gain"), what, tail, simple) } else { Clause::new("Apply ", what, format!("{}{tail}", self.at(to, false)), simple) }
    }

    fn only_from_powers(&self, status: &str) -> bool {
        !crate::validate::CORE_STATUSES.contains(&status)
            && !self.db.cards.values().any(|c| c.kind != CardKind::Power && c.effects.iter().any(|e| matches!(e, Effect::Apply { status: s, .. } if s == status)))
    }

    fn branch(&self, cond: &Cond, then: &[Effect], otherwise: &[Effect]) -> Clause {
        // Turn the tide: swap one group status for its sibling.
        if let (Cond::Has(Who::Me, s), [Effect::Apply { status: a, .. }], [Effect::Apply { status: z, .. }]) = (cond, then, otherwise) {
            let group = |id: &str| self.db.statuses.get(id).and_then(|d| d.group.as_deref());
            if s == z && a != z && group(a) == Some("tide") && group(z) == Some("tide") { return Clause::whole("Turn the [kw=high_tide]tide[/kw]"); }
        }
        // Pay a cost.
        if let (Cond::StatusAtLeast(Who::Me, s, n), Some((Effect::Apply { status, amount: Amount::N(m), to: Who::Me }, rest))) = (cond, then.split_first())
            && s == status && *m == -n {
            let other = if otherwise.is_empty() { String::new() } else { format!(". Otherwise, {}", self.part(&[], otherwise)) };
            return Clause::whole(format!("Spend {} {}: {}{other}", b(*n), self.status(s), self.part(&then[..1], rest)));
        }
        let mut s = match cond { Cond::Chance(p) => format!("{}% chance to {}", b(*p), self.part(&[], then)), _ => format!("If {}, {}", self.cond(cond), self.part(&[], then)) };
        if then.is_empty() { return Clause::whole(format!("Unless {}, {}", self.cond(cond), self.part(&[], otherwise))); }
        if !otherwise.is_empty() { s += &format!(". Otherwise, {}", self.part(&[], otherwise)); }
        Clause::whole(s)
    }

    fn cond(&self, c: &Cond) -> String {
        let subj = |w: &Who| match w {
            Who::Me => "you", Who::Target if self.friendly() => "they", Who::Target | Who::Source => "the target", Who::AllFoes | Who::RandomFoe => "any enemy",
            Who::AllAllies => "anyone in your party", _ => "they",
        }.to_string();
        let has = |w: &Who| { let s = subj(w); if matches!(w, Who::Me) || s == "they" { format!("{s} have") } else { format!("{s} has") } };
        match c {
            Cond::HpBelowPct(w, 50) => format!("{} below half HP", if *w == Who::Me { "you are".into() } else { format!("{} is", subj(w)) }),
            Cond::HpBelowPct(w, p) => format!("{} below {}% HP", if *w == Who::Me { "you are".into() } else { format!("{} is", subj(w)) }, b(*p)),
            Cond::Has(w, s) => format!("{} {}", has(w), self.status(s)),
            Cond::StatusAtLeast(w, s, 1) => format!("{} {}", has(w), self.status(s)),
            Cond::StatusAtLeast(w, s, n) => format!("{} {}+ {}", has(w), b(*n), self.status(s)),
            Cond::HasBlock(w) => format!("{} {}", has(w), block()),
            Cond::IntendsAttack(w) => format!("{} means to attack", subj(w)),
            Cond::JustAttacked(w) => format!("{} just attacked", subj(w)),
            Cond::Killed => "this kills".into(),
            Cond::AtLeast(a, n) => match a {
                Amount::CardsPlayedThisTurn => format!("you played {}+ {}cards this turn", b(*n), if self.hook { "" } else { "other " }),
                Amount::AttacksPlayedThisTurn => format!("you played {}+ {}Attacks this turn", b(*n), if self.hook { "" } else { "other " }),
                Amount::SkillsPlayedThisTurn => format!("you played {}+ {}Skills this turn", b(*n), if self.hook { "" } else { "other " }),
                Amount::CardsDrawnThisTurn => format!("you drew {}+ extra cards this turn", b(*n)),
                Amount::CardsDiscardedThisTurn => if *n == 1 { "you discarded a card this turn".into() } else { format!("you discarded {}+ cards this turn", b(*n)) },
                Amount::CardsMatching(p, f) => if *n == 1 { let s = self.noun(f, 1); format!("you have {} {s} in your {}", article(&s), pile(*p)) } else { format!("you have {}+ {} in your {}", b(*n), self.noun(f, 2), pile(*p)) },
                Amount::PlayedThisTurn(f) => if *n == 1 { let s = self.noun(f, 1); format!("you played {} {s} this turn", if self.hook { article(&s) } else { "another" }) } else { format!("you played {}+ {}{} this turn", b(*n), if self.hook { "" } else { "other " }, self.noun(f, 2)) },
                Amount::PlayedLastTurn(f) => if *n == 1 { let s = self.noun(f, 1); format!("you played {} {s} last turn", article(&s)) } else { format!("you played {}+ {} last turn", b(*n), self.noun(f, 2)) },
                Amount::CardsInPile(p) => format!("you have {}+ cards in your {}", b(*n), pile(*p)),
                Amount::LastDamage if *n == 1 => "this deals unblocked damage".into(),
                Amount::LastDamage => format!("this deals {}+ unblocked damage", b(*n)),
                Amount::TimesPlayed => format!("this was played {}+ times this fight", b(*n)),
                Amount::CountOf(Who::AllFoes) => format!("there are {}+ enemies", b(*n)),
                Amount::BlockOf(w) => format!("{} {}+ {}", has(w), b(*n), block()),
                Amount::StatusOf(w, s) => format!("{} {}+ {}", has(w), b(*n), self.status(s)),
                Amount::Turn => format!("it is turn {} or later", b(*n)),
                Amount::LastCards => if *n == 1 { "you did".into() } else { format!("you did so to {}+ cards", b(*n)) },
                Amount::HpLostOf(_) => format!("you lost {}+ HP this fight", b(*n)),
                Amount::Energy => format!("you have {}+ Energy", b(*n)),
                _ => format!("the amount is {}+", b(*n)),
            },
            Cond::HandEmpty => "your hand is empty".into(),
            Cond::Chance(p) => format!("lucky ({p}%)"),
            Cond::CardIs(f) => { let s = self.noun(f, 1); format!("it is {} {s}", article(&s)) }
            Cond::StatusIs(s) => format!("it is {}", self.status(s)),
            Cond::Party(n) => format!("{}+ players are here", b(*n)),
            Cond::Hero(c) => format!("{} is in your party", hero_name(*c)),
            Cond::Plays(w, c) => format!("{} {} {}", subj(w), if *w == Who::Me { "are" } else { "is" }, hero_name(*c)),
            Cond::Not(c) => match &**c {
                Cond::Has(w, s) => format!("{} no {}", has(w), self.status(s)),
                Cond::HasBlock(w) => format!("{} no {}", has(w), block()),
                Cond::IntendsAttack(w) => format!("{} does not mean to attack", subj(w)),
                Cond::JustAttacked(w) => format!("{} did not just attack", subj(w)),
                Cond::StatusAtLeast(w, s, n) => format!("{} less than {} {}", has(w), b(*n), self.status(s)),
                Cond::AtLeast(Amount::CardsPlayedThisTurn, 1) => "this is your first card this turn".into(),
                Cond::AtLeast(Amount::AttacksPlayedThisTurn, 1) => "this is your first Attack this turn".into(),
                Cond::AtLeast(Amount::SkillsPlayedThisTurn, 1) => "this is your first Skill this turn".into(),
                c => format!("not ({})", self.cond(c)),
            },
            Cond::All(v) => self.join(v, " and "),
            Cond::Any(v) => self.join(v, " or "),
        }
    }
    fn join(&self, v: &[Cond], sep: &str) -> String {
        let parts: Vec<String> = v.iter().map(|c| self.cond(c)).collect();
        // "the target has Chill or Stunned"
        if let Some(first) = parts.first() && let Some(i) = first.find(" has ").map(|i| i + 5).or(first.find(" have ").map(|i| i + 6)) {
            let head = first[..i].to_string();
            if parts.iter().all(|p| p.starts_with(&head)) { return format!("{head}{}", parts.iter().map(|p| p[i..].to_string()).collect::<Vec<_>>().join(sep)); }
        }
        parts.join(sep)
    }

    // ------------------------------------------------------------ hooks

    fn hooks(&self, v: &[Hook]) -> Vec<String> {
        // Eggs: the same creature comes out whether it hatches or is cracked.
        if let [a, z] = v
            && let (Trigger::InHandTurnEnd, [Effect::TransformSelf { into }], None) = (a.on, a.effects.as_slice(), &a.when)
            && let (Trigger::ThisExhausted, [Effect::AddCard { card, pile: Pile::Hand, .. }]) = (z.on, z.effects.as_slice())
            // Straight away, or by way of an egg that is already cracking.
            && let Some(steps) = if into == card { Some(1) } else {
                let next = self.db.cards.get(into).is_some_and(|c| c.hooks.iter().any(|h| h.on == Trigger::InHandTurnEnd && h.effects == [Effect::TransformSelf { into: card.clone() }]));
                next.then_some(2)
            } {
            let when = match a.every.unwrap_or(1) * steps { n if n > 1 => format!("after {} turns in hand", b(n)), _ => "at end of turn".into() };
            let raw = self.db.cards.get(card).map_or("", |c| &c.name);
            return vec![format!("Hatches into {} {} {when}, or when [kw=exhaust]Exhausted[/kw]", article(raw), self.card(card, 1, false))];
        }
        v.iter().map(|h| {
            let mut what = self.phrase(&h.effects);
            let nth = h.every.filter(|n| *n > 1);
            let when = match h.on {
                Trigger::InHandTurnEnd => match nth { Some(n) => format!("After {} turns in hand", b(n)), None => "If in hand at end of turn".into() },
                Trigger::ThisDrawn => "When drawn".into(),
                Trigger::ThisDiscarded => "When discarded by an effect".into(),
                Trigger::ThisExhausted => "When [kw=exhaust]Exhausted[/kw]".into(),
                Trigger::ThisReturned => "When brought back from your discard or Exhaust pile".into(),
                Trigger::CardReturned => "In hand, when a card comes back from your discard or Exhaust pile".into(),
                Trigger::CardPlayed => match &h.when {
                    Some(Cond::CardIs(f)) => { let s = self.noun(f, 1); format!("In hand, when you play {} {s}", article(&s)) }
                    _ => "In hand, when you play a card".into(),
                },
                Trigger::TurnStart | Trigger::AfterDraw => "In hand at start of turn".into(),
                Trigger::TurnEnd => "If in hand at end of turn".into(),
                Trigger::HpLost => "In hand, when you lose HP".into(),
                Trigger::EnemyDied => "In hand, when an enemy dies".into(),
                Trigger::CardDiscarded => "In hand, when you discard".into(),
                Trigger::CardExhausted => "In hand, when you Exhaust".into(),
                Trigger::Attacked => "In hand, when you are attacked".into(),
                _ => "While in hand".into(),
            };
            if let Some(c) = &h.when && !matches!((h.on, c), (Trigger::CardPlayed, Cond::CardIs(_))) { what = format!("if {}, {what}", self.cond(c)); }
            format!("{when}, {what}")
        }).collect()
    }
}

pub fn hero_name(c: Class) -> &'static str { match c { Class::Dino => "Rexa", Class::Seal => "Marlow", Class::Hyrax => "Pip", Class::Ptero => "Kite", Class::Mammoth => "Hilda" } }

fn pile(p: Pile) -> &'static str { match p { Pile::Hand => "hand", Pile::Draw => "draw pile", Pile::Discard => "discard pile", Pile::Exhaust => "Exhaust pile" } }

/// Full rules text of a card.
pub fn card_text(db: &'static Content, f: &Face, up: i32, live: Option<Live>) -> String {
    if let Some(t) = if up > 0 { f.def.text_upgraded.as_ref().or(f.def.text.as_ref()) } else { f.def.text.as_ref() } { return t.clone(); }
    let grow = live.as_ref().map_or(0, |l| l.ctx.grow);
    let mut w = Writer { db, live, own: &f.def.id, targeting: f.targeting, bonus: f.bonus, hook: false, kind: f.def.kind, counted: std::cell::Cell::new("card"), touched: Default::default(), ahead: Default::default() };
    if let Some(l) = &mut w.live { l.ctx.bonus = 0; l.ctx.grow = grow; }
    let kw = |k: &Keyword| keyword(keyword_id(*k));
    let mut out: Vec<String> = f.keywords.iter().filter(|k| matches!(k, Keyword::Unplayable | Keyword::Innate)).map(kw).collect();
    out.extend(w.effects(f.effects));
    w.hook = true;
    w.live = None;
    out.extend(w.hooks(f.hooks));
    out.extend(f.keywords.iter().filter(|k| matches!(k, Keyword::Retain | Keyword::Ethereal)).map(kw));
    out.extend(f.keywords.iter().filter(|k| matches!(k, Keyword::Exhaust)).map(kw));
    out.iter().map(|s| format!("{}.", capital_markup(s))).collect::<Vec<_>>().join(" ").replace("an other ", "another ")
}

/// Capitalise the first letter, skipping markup.
fn capital_markup(s: &str) -> String { if s.starts_with('[') { s.into() } else { capital(s) } }

/// What an enemy move does, for intent tooltips. Damage numbers are as `viewer` would take them.
pub fn move_text(db: &'static Content, m: &Move, live: Option<(Look, &Unit, UnitId)>) -> String {
    let mut out = vec![];
    enemy_effects(db, &m.effects, live, &mut out);
    out.join(" ")
}

fn enemy_effects(db: &'static Content, v: &[Effect], live: Option<(Look, &Unit, UnitId)>, out: &mut Vec<String>) {
    let ctx = live.map(|(_, u, _)| Ctx { me: u.id, kind: CtxKind::Move, stacks: 1, ..Ctx::default() });
    let w = Writer { db, live: None, own: "", targeting: Targeting::None, bonus: 0, hook: true, kind: CardKind::Skill, counted: std::cell::Cell::new("card"), touched: Default::default(), ahead: Default::default() };
    let value = |a: &Amount| match (&live, &ctx) { (Some((l, _, _)), Some(c)) => b(l.amount(a, c)), _ => { let (n, tail) = w.plain(a); format!("{n}{tail}") } };
    let whom = |t: &Who| match t {
        Who::Me => "itself", Who::Target | Who::AllFoes => "everyone", Who::RandomFoe => "a random player", Who::LowestHpFoe => "the weakest player", Who::HighestHpFoe => "the healthiest player",
        Who::AllAllies => "all enemies", Who::OtherAllies => "the other enemies", Who::RandomAlly | Who::LowestHpAlly => "an enemy", Who::Source => "its attacker",
    };
    let gets = |t: &Who, verb: &str| match t { Who::Me => format!("{}s", capital(verb)), Who::AllAllies => format!("All enemies {verb}"), Who::OtherAllies => format!("The other enemies {verb}"), Who::Target | Who::AllFoes => format!("Everyone {verb}s"), t => format!("{} {verb}s", capital(whom(t))) };
    for e in v {
        out.push(match e {
            Effect::Damage { amount, times, to } => {
                let (n, tail) = match (&live, &ctx) { (Some((l, u, viewer)), Some(c)) => (b(l.hit(u.id, Some(*viewer), l.base_damage(amount, c), None, CtxKind::Move)), String::new()), _ => w.plain(amount) };
                let t = match (&live, &ctx) { (Some((l, _, _)), Some(c)) => w.times(&Amount::N(l.hits(times, c))), _ => w.times(times) };
                let who = match to { Who::Target | Who::AllFoes => String::new(), t => format!(" to {}", whom(t)) };
                format!("Deals {n} damage{who}{t}{tail}.")
            }
            Effect::RawDamage { amount, to } => format!("Deals {} damage to {}.", value(amount), whom(to)),
            Effect::LoseHp { amount, to } => if *to == Who::Me { format!("Loses {} HP.", value(amount)) } else { format!("{} {} HP.", gets(to, "lose"), value(amount)) },
            Effect::Heal { amount: Amount::LastDamage, to } => format!("{} for the damage dealt.", gets(to, "heal")),
            Effect::Heal { amount, to } => {
                let n = match (&live, &ctx) { (Some((l, u, _)), Some(c)) => b(l.healing(u.id, amount, c)), _ => value(amount) };
                format!("{} {n} HP.", gets(to, "heal"))
            }
            Effect::Block { amount, to } => {
                let n = match (&live, &ctx) { (Some((l, u, _)), Some(c)) => b(l.block(u.id, l.amount(amount, c), CtxKind::Move)), _ => value(amount) };
                format!("{} {n} {}.", gets(to, "gain"), block())
            }
            Effect::Apply { status, amount, to } => {
                let stacks = db.statuses.get(status).is_none_or(|d| d.stacks);
                let n = if stacks { format!("{} ", value(amount)) } else { String::new() };
                if let Amount::N(n) = amount && *n < 0 { format!("{} {} {}.", gets(to, "lose"), b(-n), w.status(status)) } else { format!("{} {n}{}.", gets(to, "gain"), w.status(status)) }
            }
            Effect::Remove { status, to } => format!("{} {}.", gets(to, "lose"), w.status(status)),
            Effect::Cleanse { to, .. } => format!("{} its debuffs.", gets(to, "lose")),
            Effect::AddCard { card, pile: p, count, .. } => { let k = if let Amount::N(n) = count { *n } else { 2 }; format!("Adds {} {} to your {}.", value(count), w.card(card, k, false), pile(*p)) }
            Effect::Summon { enemy, count } => { let name = db.enemies.get(enemy).map_or(enemy.as_str(), |e| &e.name); if *count == Amount::N(1) { format!("Summons {} {name}.", article(name)) } else { format!("Summons {} {}.", value(count), plural(name)) } }
            Effect::StealGold { amount } => format!("Steals {} Gold from everyone.", value(amount)),
            Effect::StealCards { count, to } => format!("Steals {} from {} until it dies.", if *count == Amount::N(1) { "a random card".into() } else { format!("{} random cards", value(count)) }, whom(to)),
            Effect::Flee => "Flees.".into(),
            Effect::Die => "Destroys itself.".into(),
            Effect::If { cond, then, otherwise } => {
                // Show the branch that applies right now; out of a fight show both.
                match (&live, &ctx) {
                    (Some((l, _, _)), Some(c)) => { enemy_effects(db, if l.cond(cond, c, &mut |_| false) { then } else { otherwise }, live, out); continue; }
                    _ => { enemy_effects(db, then, live, out); if !otherwise.is_empty() { out.push("Or:".into()); enemy_effects(db, otherwise, live, out); } continue; }
                }
            }
            Effect::Repeat { times, effects } => {
                let mut inner = vec![];
                enemy_effects(db, effects, live, &mut inner);
                format!("{} times: {}", value(times), inner.join(" "))
            }
            Effect::MultiplyStatus { status, by, .. } => format!("Multiplies {} by {}.", w.status(status), b(*by)),
            _ => continue,
        });
    }
}

/// Status tooltip with its numbers filled in. `{heal:10}` and `{heal:n}` are HP healed, which grow
/// by `heal_pct` on enemies; `{every:8}` is a count that grows with the `crowd` hitting it.
pub fn status_text(d: &StatusDef, n: i32, chill_limit: i32, heal_pct: i32, crowd: i32) -> String {
    let text = tokens(&d.text, "{heal:", &|x| scale(x.parse().unwrap_or(n), heal_pct).to_string());
    let text = tokens(&text, "{every:", &|x| (x.parse().unwrap_or(1) * crowd).to_string());
    fill(&text.replace("{max}", &d.max.unwrap_or(0).to_string()), &n.to_string(), chill_limit)
}
/// The same text without a unit to scale for.
pub fn plain_heals(text: &str) -> String {
    tokens(&tokens(text, "{heal:", &|x| if x == "n" { "{n}".into() } else { x.into() }), "{every:", &|x| x.into())
}
fn tokens(text: &str, open: &str, f: &dyn Fn(&str) -> String) -> String {
    let (mut out, mut rest) = (String::new(), text);
    while let Some((before, (what, after))) = rest.split_once(open).and_then(|(a, b)| Some((a, b.split_once('}')?))) {
        out += before;
        out += &f(what);
        rest = after;
    }
    out + rest
}

/// Put a number into a status text and drop the bits that only make sense for more than one.
fn fill(text: &str, n: &str, chill_limit: i32) -> String {
    let t = plain_heals(text).replace("{n}", n).replace("{limit}", &chill_limit.to_string());
    if n != "1" && n != "[b]1[/b]" { return t.replace("time(s)", "times").replace("random Shiny ", "random Shinies "); }
    t.replace(&format!(", {n} times"), "").replace(&format!(" Happens {n} time(s)."), "").replace(&format!("{n} turns"), &format!("{n} turn")).replace(&format!("{n} more cards"), &format!("{n} more card"))
}
