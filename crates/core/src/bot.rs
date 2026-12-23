//! Bots for balance simulation and fuzzing. Not used by the game itself.
use crate::{combat::*, model::*, protocol::*, run::*, schema::*};
use rand::Rng;

/// Any command that makes some sense right now, chosen at random; sometimes nonsense on purpose.
pub fn random(run: &Run, id: PlayerId, rng: &mut Rand) -> Command {
    if rng.random_range(0..12) == 0 { return nonsense(rng); }
    let Some(p) = run.pr(id) else { return Command::Proceed };
    if let Some(c) = choice(run, p, rng) { return c; }
    match &run.room {
        Room::Combat(c) => {
            let look = Look { c, players: &run.players, db: run.db };
            let Some(f) = c.fighter(id) else { return Command::EndTurn { ready: true } };
            if rng.random_range(0..25) == 0 && let Some(slot) = p.potions.iter().position(Option::is_some) { return Command::UsePotion { slot: slot as u32, target: any_unit(c, rng) }; }
            let able: Vec<&Card> = f.hand.iter().filter(|x| look.why_not(f, x).is_none()).collect();
            if able.is_empty() || rng.random_range(0..12) == 0 { return Command::EndTurn { ready: rng.random_range(0..10) > 0 }; }
            let card = able[rng.random_range(0..able.len())];
            let targets = card.face(run.db).map(|x| look.targets(x.targeting, f.unit)).unwrap_or_default();
            Command::PlayCard { card: card.uid, target: pick(rng, &targets).copied() }
        }
        _ => outside(run, p, rng, false),
    }
}

fn any_unit(c: &Combat, rng: &mut Rand) -> Option<UnitId> { let v: Vec<UnitId> = c.units.iter().map(|u| u.id).collect(); pick(rng, &v).copied() }

fn nonsense(rng: &mut Rand) -> Command {
    let n = *pick(rng, &[0, 1, 2, 3, 5, 8, 40, u32::MAX]).unwrap_or(&0);
    match rng.random_range(0..16) {
        0 => Command::PlayCard { card: n, target: Some(n) }, 1 => Command::UsePotion { slot: n, target: Some(n) }, 2 => Command::DiscardPotion { slot: 9 },
        3 => Command::GivePotion { slot: 0, to: n }, 4 => Command::EndTurn { ready: false }, 5 => Command::Choose { picks: vec![n, n] }, 6 => Command::VoteNode { node: n },
        7 => Command::TakeReward { index: n }, 8 => Command::BuyItem { index: n }, 9 => Command::BuyRemoval, 10 => Command::Rest { action: RestAction::Mend { to: n } },
        11 => Command::PickEventOption { index: n }, 12 => Command::OpenChest, 13 => Command::VoteToll { index: n }, 14 => Command::VoteRest, _ => Command::Choose { picks: vec![] },
    }
}

fn worth(run: &Run, c: &Card) -> i32 {
    let Some(d) = run.db.cards.get(&c.id) else { return 0 };
    (match d.rarity { Rarity::Rare => 30, Rarity::Uncommon => 22, Rarity::Common => 15, Rarity::Starter => 4, _ => 8 }) + c.up * 6 - if matches!(d.pool, Pool::Curse | Pool::Status) { 60 } else { 0 }
}

/// Themes a deck can be built around: statuses and tags.
const THEMES: [&str; 17] = ["fury", "might", "egg", "hatchling", "swell", "chill", "fish", "colony", "bask", "venom", "Discard(", "altitude", "gust", "shiny", "rumble", "wool", "memory"];
fn themes(run: &Run, id: &str) -> Vec<&'static str> {
    let Some(d) = run.db.cards.get(id) else { return vec![] };
    let all = format!("{:?}{:?}{:?}", d.effects, d.hooks, d.tags);
    THEMES.into_iter().filter(|t| all.contains(t)).collect()
}
/// How well a card goes with the rest of the deck.
fn fit(run: &Run, p: &Player, c: &Card) -> i32 {
    let mine = themes(run, &c.id);
    if mine.is_empty() { return 4; }
    let same = |t: &str| p.deck.iter().filter(|x| themes(run, &x.id).contains(&t)).count().min(4) as i32;
    2 * mine.iter().map(|t| same(t)).max().unwrap_or(0) - 3 * (p.deck.iter().filter(|x| x.id == c.id).count() as i32 - 1).max(0)
}

/// Draft at random, to compare cards fairly (see the `picks` example).
fn blind() -> bool { static B: std::sync::OnceLock<bool> = std::sync::OnceLock::new(); *B.get_or_init(|| std::env::var_os("TT_BLIND").is_some()) }

/// Answer a pending pick, in or out of combat.
fn choice(run: &Run, p: &Player, rng: &mut Rand) -> Option<Command> {
    let picks = if let Some(c) = p.choices.front() {
        let (min, max, len) = run.bounds(p, c);
        let cards = run.candidates(p, c);
        let mut order: Vec<usize> = (0..len as usize).collect();
        let noise: Vec<i32> = order.iter().map(|_| rng.random_range(0..10)).collect();
        // Best first for gains, worst first for losses.
        let sign = if matches!(c, RunChoice::Remove { .. } | RunChoice::Transform { .. }) { 1 } else { -1 };
        let blind = blind();
        if blind && matches!(c, RunChoice::Cards { .. }) { order.sort_by_key(|i| noise[*i]); }
        else if !cards.is_empty() { order.sort_by_key(|i| sign * (worth(run, &cards[*i]) + fit(run, p, &cards[*i])) + noise[*i]); }
        let n = if matches!(c, RunChoice::Cards { .. }) && p.deck.len() > 26 { min } else { max };
        order.into_iter().take(n as usize).map(|i| i as u32).collect()
    } else {
        let Room::Combat(c) = &run.room else { return None };
        let a = &c.fighter(p.id)?.pending.as_ref()?.ask;
        let n = rng.random_range(a.min..=a.max) as usize;
        let all: Vec<u32> = (0..a.options.len() as u32).collect();
        sample(rng, &all, n)
    };
    Some(Command::Choose { picks })
}

fn outside(run: &Run, p: &Player, rng: &mut Rand, careful: bool) -> Command {
    let hurt = p.hp * 100 / p.max_hp.max(1);
    match &run.room {
        Room::Map => {
            if let Some(v) = run.players.iter().find_map(|o| o.here.vote) { return Command::VoteNode { node: v }; }
            let options = run.map.options();
            let low = run.players.iter().map(|o| o.hp * 100 / o.max_hp.max(1)).min().unwrap_or(100);
            let score = |n: &u32| match run.map.node(*n).map(|n| n.kind) {
                Some(NodeKind::Elite) => if low > 70 { 9 } else { -9 }, Some(NodeKind::Rest) => if low < 60 { 10 } else { 5 },
                Some(NodeKind::Shop) => if p.gold > 150 { 7 } else { 2 }, Some(NodeKind::Event) => 5, Some(NodeKind::Combat) => if low < 40 { 0 } else { 6 }, _ => 5,
            };
            if careful { return options.iter().max_by_key(|n| score(n) * 10 + rng.random_range(0..10)).map_or(Command::Proceed, |n| Command::VoteNode { node: *n }); }
            pick(rng, &options).map_or(Command::Proceed, |n| Command::VoteNode { node: *n })
        }
        Room::Rewards { .. } => {
            let full = p.potions.iter().all(Option::is_some) || p.has_mod(run.db, &Modifier::NoPotions);
            let i = p.here.rewards.iter().position(|r| match r { Reward::Potion(_) => !full, Reward::Card(_) => p.deck.len() <= 26, _ => true });
            if rng.random_range(0..30) == 0 { return Command::Proceed; }
            i.map_or(Command::Proceed, |i| Command::TakeReward { index: i as u32 })
        }
        Room::Shop => {
            if !p.here.removal_used && p.gold >= run.removal_cost(p) && rng.random_range(0..3) == 0 { return Command::BuyRemoval; }
            let able: Vec<usize> = p.here.stock.iter().enumerate().filter(|(_, s)| !s.sold && s.price <= p.gold && !matches!(s.goods, Goods::Potion(_))).map(|(i, _)| i).collect();
            match pick(rng, &able) { Some(i) if rng.random_range(0..4) > 0 => Command::BuyItem { index: *i as u32 }, _ => Command::Proceed }
        }
        Room::Rest => {
            if p.here.rested { return Command::Proceed; }
            let v: Vec<RestOption> = run.rest_options(p).into_iter().filter(|o| o.enabled).collect();
            let has = |a: RestAction| v.iter().any(|o| o.action == a);
            if careful {
                if hurt < 60 && has(RestAction::Rest) { return Command::Rest { action: RestAction::Rest }; }
                if has(RestAction::Smith) { return Command::Rest { action: RestAction::Smith }; }
            }
            pick(rng, &v).map_or(Command::Proceed, |o| Command::Rest { action: o.action.clone() })
        }
        Room::Event(_) => match run.page(p) {
            Some(page) => {
                let ok: Vec<u32> = (0..page.options.len()).filter(|i| page.options[*i].requires.as_ref().is_none_or(|c| run.holds(p.id, c))).map(|i| i as u32).collect();
                pick(rng, &ok).map_or(Command::Proceed, |i| Command::PickEventOption { index: *i })
            }
            None => Command::Proceed,
        },
        Room::Toll(offer) => {
            // Climb on for as long as it goes well.
            if careful && run.loop_ >= 20 { return Command::VoteRest; }
            if !careful && rng.random_range(0..3) == 0 { return Command::VoteRest; }
            if let Some(v) = run.players.iter().filter_map(|o| o.here.vote).find(|v| (*v as usize) < offer.len()) { return Command::VoteToll { index: v }; }
            Command::VoteToll { index: rng.random_range(0..offer.len().max(1)) as u32 }
        }
        Room::Treasure => if p.here.opened { Command::Proceed } else { Command::OpenChest },
        _ => Command::Proceed,
    }
}

/// Tries every play one step ahead and keeps the best. Plays like a decent beginner.
pub fn greedy(run: &Run, id: PlayerId, rng: &mut Rand) -> Command { think(&lean(run), id, 0, None, rng).1 }
/// Looks at the best few plays, and what each could be followed by. Plays like someone who has read the cards.
pub fn planner(run: &Run, id: PlayerId, rng: &mut Rand) -> Command { think(&lean(run), id, 2, None, rng).1 }

/// A copy without what fights do not need, as it will be copied a lot.
fn lean(run: &Run) -> Run {
    let mut run = run.clone();
    if matches!(run.room, Room::Combat(_)) { run.map.nodes.clear(); run.map.visited.clear(); run.seen_events.clear(); run.seen_fights.clear(); }
    if let Room::Combat(c) = &run.room {
        // Whoever is in the fight carries copies of their deck there.
        for p in &mut run.players { if p.choices.is_empty() && c.fighter(p.id).is_some() { p.deck.clear(); } }
    }
    run.quiet = true;
    run
}

fn options(run: &Run, id: PlayerId, rng: &mut Rand) -> Option<Vec<Command>> {
    let p = run.pr(id)?;
    if !p.choices.is_empty() { return None; }
    let Room::Combat(c) = &run.room else { return None };
    let f = c.fighter(id)?;
    let look = Look { c, players: &run.players, db: run.db };
    let mut tries: Vec<Command> = vec![];
    if let Some(a) = f.pending.as_ref().map(|p| &p.ask) {
        if a.max == 1 { tries.extend((0..a.options.len() as u32).map(|i| Command::Choose { picks: vec![i] })); if a.min == 0 { tries.push(Command::Choose { picks: vec![] }); } }
        else { for _ in 0..6 { tries.extend(choice(run, p, rng)); } }
        return Some(tries);
    }
    let mut seen = vec![];
    for card in &f.hand {
        if look.why_not(f, card).is_some() { continue; }
        let key = Card { uid: 0, ..card.clone() };
        if seen.contains(&key) { continue; }
        seen.push(key);
        let targeting = card.face(run.db).map_or(Targeting::None, |x| x.targeting);
        if targeting == Targeting::None { tries.push(Command::PlayCard { card: card.uid, target: None }); }
        tries.extend(look.targets(targeting, f.unit).into_iter().map(|t| Command::PlayCard { card: card.uid, target: Some(t) }));
    }
    if matches!(c.tier, Tier::Elite | Tier::Boss) || p.hp * 3 < p.max_hp {
        for (slot, potion) in p.potions.iter().enumerate() {
            let Some(d) = potion.as_ref().and_then(|x| run.db.potions.get(x)) else { continue };
            if d.targeting == Targeting::None { tries.push(Command::UsePotion { slot: slot as u32, target: None }); }
            tries.extend(look.targets(d.targeting, f.unit).into_iter().map(|t| Command::UsePotion { slot: slot as u32, target: Some(t) }));
        }
    }
    Some(tries)
}

/// (value, best command). `depth` = further plays to look ahead,
/// `known` = what stopping here is worth.
fn think(run: &Run, id: PlayerId, depth: usize, known: Option<f64>, rng: &mut Rand) -> (f64, Command) {
    let Some(p) = run.pr(id) else { return (0.0, Command::Proceed) };
    let Some(tries) = options(run, id, rng) else {
        return (after_turn(run, id, rng), choice(run, p, rng).unwrap_or_else(|| if matches!(run.room, Room::Combat(_)) { Command::EndTurn { ready: true } } else { outside(run, p, rng, true) }));
    };
    let pending = matches!(&run.room, Room::Combat(c) if c.fighter(id).is_some_and(|f| f.pending.is_some()));
    // What the turn is worth if it ends here, against which every play has to prove itself.
    let stop = if pending { None } else { Some((known.unwrap_or_else(|| after_turn(run, id, rng)) + 0.1, Command::EndTurn { ready: true })) };
    let mut seen: Vec<(f64, f64, Command, Run)> = vec![];
    for cmd in tries {
        let mut next = run.clone();
        if next.apply(id, cmd.clone()).is_err() { continue; }
        let cost = if matches!(cmd, Command::UsePotion { .. }) { 8.0 } else { 0.0 };
        let now = after_turn(&next, id, rng) - cost;
        seen.push((now + to_come(&next, id) + rng.random_range(0.0..0.1), now, cmd, next));
    }
    seen.sort_by(|a, b| b.0.total_cmp(&a.0));
    let plays = seen.into_iter().take([1, 3, 4][depth.min(2)]).map(|(s, now, cmd, next)| (if depth > 0 { think(&next, id, depth - 1, Some(now), rng).0 } else { s }, cmd));
    plays.chain(stop).max_by(|a, b| a.0.total_cmp(&b.0)).unwrap_or((0.0, Command::Choose { picks: vec![] }))
}

/// A guess at what the Energy and cards still in hand can add this turn.
fn to_come(run: &Run, id: PlayerId) -> f64 {
    let Room::Combat(c) = &run.room else { return 0.0 };
    let Some(f) = c.fighter(id) else { return 0.0 };
    let look = Look { c, players: &run.players, db: run.db };
    let mut costs: Vec<i32> = f.hand.iter().filter(|x| look.why_not(f, x).is_none()).map(|x| look.cost(f, x).unwrap_or(0).max(0)).collect();
    costs.sort_unstable();
    let (mut left, mut s) = (f.energy, 0.0);
    for n in costs { if n > left { break; } left -= n; s += 2.0 + 4.0 * f64::from(n); }
    s
}

/// Worth of a position: the turn is ended on a copy, so everything that happens at the end of it
/// (cousins, Venom, Plating, the enemies' answer) counts for exactly what it does.
fn after_turn(run: &Run, id: PlayerId, rng: &mut Rand) -> f64 {
    if !matches!(run.room, Room::Combat(_)) { return score(run, id); }
    let mut next = run.clone();
    for _ in 0..6 {
        let asked = matches!(&next.room, Room::Combat(c) if c.fighter(id).is_some_and(|f| f.pending.is_some()));
        if !asked { break; }
        let Some(cmd) = next.pr(id).and_then(|p| choice(&next, p, rng)) else { break };
        if next.apply(id, cmd).is_err() { break; }
    }
    if let Room::Combat(c) = &mut next.room {
        // Team-mates are assumed to be done.
        for f in &mut c.fighters { if f.player != id { f.pending = None; f.queue.clear(); f.ready = true; } }
    }
    let _ = next.apply(id, Command::EndTurn { ready: true });
    if matches!(next.room, Room::Over { victory: false, .. }) { return score(run, id) - 1000.0; }
    score(&next, id)
}

/// Worth of a position at the start of a turn.
fn score(run: &Run, id: PlayerId) -> f64 {
    let c = match &run.room { Room::Combat(c) => c, Room::Over { victory, .. } => return if *victory { 1e6 } else { -1e6 }, _ => return 1e5 + 1.6 * f64::from(run.pr(id).map_or(0, |p| p.hp)) };
    let mut s = 0.0;
    let party = f64::from(c.party);
    let foes: Vec<&Unit> = c.units.iter().filter(|u| u.alive && u.player.is_none()).collect();
    // Turns the fight should still take: what lasting effects are worth hangs on it.
    let left = (foes.iter().map(|u| f64::from(u.hp + u.block)).sum::<f64>() / (15.0 * party)).clamp(1.0, 8.0);
    for u in &foes {
        s -= (f64::from(u.hp) + 0.9 * f64::from(u.block)) / party.sqrt() + 14.0;
        let v = f64::from(u.status("venom"));
        s += (v * (v + 1.0) / 2.0).min(v * left).min(f64::from(u.hp)) * 0.85;
        s += f64::from(u.status("exposed").min(3)) * 3.0 + f64::from(u.status("weary").min(3)) * 3.0 + f64::from(u.status("chill")) * 2.0 + f64::from(u.status("stunned").min(1)) * 14.0;
        s += f64::from(u.status("burning")) * 1.4 - f64::from(u.status("might")) * 1.5 * left;
        s -= f64::from(u.status("dodge")) * 8.0 + f64::from(u.status("intangible")) * 8.0 + f64::from(u.status("ward")) * 3.0;
    }
    for x in &c.fighters {
        let Some(u) = c.unit(x.unit) else { continue };
        let w = if x.player == id { 1.0 } else { 0.5 };
        if !u.alive { s -= 280.0 * w; continue; }
        s += w * 1.6 * f64::from(u.hp) + w * 0.4 * f64::from(u.block);
        for st in &u.statuses {
            let n = f64::from(st.n);
            s += w * match st.id.as_str() {
                "might" => n * 2.2 * left, "hide" => n * 1.5 * left, "colony" => n * f64::from(2 + u.status("burly_cousins")) * left * 0.9,
                "altitude" => n * 1.7, "rumble" => n * 1.6 * foes.len().clamp(1, 3) as f64, "wool" => n * 0.5 * left, "bask" => n * 1.6, "fury" => n * 1.1, "swell" => n * 1.2, "thorns" => n * 1.2 * left, "dodge" => n * 7.0, "intangible" => n * 15.0,
                "next_energy" => n * 4.0, "next_draw" => n * 2.5, "next_block" => n * 0.8, "regen" => n * 2.0, "plating" => n * 1.1 * left, "ward" => n * 3.0,
                "exposed" | "brittle" | "weary" => -3.0 * n, "venom" => -0.8 * n * (n + 1.0), "burning" => -1.5 * n, "chill" => -1.5 * n,
                _ => match run.db.statuses.get(&st.id).map(|d| (d.kind, d.decay)) { Some((StatusKind::Buff, Decay::None)) => 2.4 * left + n.min(5.0), Some((StatusKind::Debuff, _)) => -4.0, _ => 1.0 },
            };
        }
    }
    let Some(f) = c.fighter(id) else { return s };
    s + f64::from(f.energy) * 4.0 + f.hand.len() as f64 * 1.5
}

/// How many cards one player gets to play in a turn with this deck against a foe that never dies,
/// up to `cap`: the cards of its longest turn. Tries a few times, always playing the cheapest card it can. Finds endless combos.
pub fn longest_turn(class: Class, partner: Option<Class>, deck: &[Id], relics: &[Id], cap: usize, tries: u64) -> Vec<Id> {
    let mut best = vec![];
    for t in 0..tries {
        let seed = format!("loop{t}");
        let mut rng = stream(&seed, "bot");
        let mut run = Run::new(RunConfig::new("", &seed, 0, Mode::Standard));
        run.add_player(1, "Bot", class);
        if let Some(c) = partner { run.add_player(2, "Partner", c); }
        let cards: Vec<Card> = deck.iter().map(|id| run.new_card(id, 1)).collect();
        let p = &mut run.players[0];
        (p.deck, p.hp) = (cards, p.max_hp);
        p.relics.extend(relics.iter().map(|id| Relic { id: id.clone(), hooks: vec![] }));
        run.fight(run.db.encounters.values().find(|e| e.tier == Tier::Boss).map(|e| e.id.clone()));
        let mut plays: Vec<Id> = vec![];
        let mut turn = 1;
        for _ in 0..cap * 4 {
            let Room::Combat(c) = &mut run.room else { break };
            for u in &mut c.units { if u.player.is_none() { u.max_hp = 90_000; u.hp = 90_000; } }
            if c.turn != turn { turn = c.turn; plays.clear(); if turn > 4 { break; } }
            let Room::Combat(c) = &run.room else { break };
            let look = Look { c, players: &run.players, db: run.db };
            let Some(f) = c.fighter(1) else { break };
            let cmd = if f.pending.is_some() { choice(&run, &run.players[0], &mut rng).unwrap_or(Command::Proceed) }
            else {
                let able = f.hand.iter().filter(|x| look.why_not(f, x).is_none()).min_by_key(|x| (look.cost(f, x), rng.random_range(0..100)));
                able.map_or(Command::EndTurn { ready: true }, |x| {
                    let targets = x.face(run.db).map(|x| look.targets(x.targeting, f.unit)).unwrap_or_default();
                    Command::PlayCard { card: x.uid, target: targets.first().copied() }
                })
            };
            let card = match &cmd { Command::PlayCard { card, .. } => f.card(*card).map(|x| x.id.clone()), _ => None };
            // The partner only looks on.
            if partner.is_some() && matches!(cmd, Command::EndTurn { .. }) { let _ = run.apply(2, Command::EndTurn { ready: true }); }
            if run.apply(1, cmd).is_ok() && let Some(card) = card { plays.push(card); if plays.len() > best.len() { best.clone_from(&plays); } }
            if plays.len() >= cap { return plays; }
        }
    }
    best
}
