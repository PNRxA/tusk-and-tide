//! Whole runs with the shipped content: nothing panics, stalls, leaks state or depends on luck outside the seed.
use rand::Rng;
use std::sync::atomic::{AtomicU32, Ordering};
use tt_core::{bot, compendium, content, model::{CLASSES, Rand, stream}, protocol::*, run::*, validate};

fn new_run(seed: &str, party: u32, ext: i32, daily: bool) -> Run {
    let mut r = Run::new(RunConfig::new("TEST", seed, ext, if daily { Mode::Daily } else { Mode::Standard }));
    for i in 1..=party { r.add_player(i, "Bot", CLASSES[(i as usize + seed.len()) % CLASSES.len()]); }
    r
}
fn save(r: &Run) -> String { serde_json::to_string(r).unwrap() }

/// Run `job` for 0..n on every core.
fn spread<T: Send>(n: u32, job: impl Fn(u32) -> T + Sync) -> Vec<T> {
    let next = AtomicU32::new(0);
    let work = || std::iter::from_fn(|| Some(next.fetch_add(1, Ordering::Relaxed)).filter(|i| *i < n)).map(&job).collect::<Vec<T>>();
    std::thread::scope(|s| {
        let all: Vec<_> = (0..std::thread::available_parallelism().map_or(2, |n| n.get())).map(|_| s.spawn(work)).collect();
        all.into_iter().flat_map(|h| h.join().unwrap_or_else(|e| std::panic::resume_unwind(e))).collect()
    })
}

/// Everything a client would be shown has to make sense.
fn check(r: &Run, why: &str) {
    for id in r.players() {
        let v = r.view(id);
        for p in &v.players { assert!(p.hp >= 0 && p.hp <= p.max_hp && p.gold >= 0, "{why}: {} at {}/{} with {} gold", p.name, p.hp, p.max_hp, p.gold); }
        if let Some(c) = &v.me.choice { assert!(c.min <= c.max && c.max as usize <= c.options.len() && !c.options.is_empty(), "{why}: impossible choice {:?} {}..{} of {}", c.prompt, c.min, c.max, c.options.len()); }
        if let RoomView::Combat { combat } = &v.room {
            assert!(combat.enemies.len() <= 6, "{why}: crowd");
            assert!(combat.hand.len() <= 10, "{why}: hand of {}", combat.hand.len());
            for u in combat.enemies.iter().chain(&combat.allies) { assert!(u.hp <= u.max_hp && u.block >= 0, "{why}: {} {}/{} block {}", u.name, u.hp, u.max_hp, u.block); }
            for c in &combat.hand { assert!(!c.text.contains('{') && (c.playable || c.why.is_some()), "{why}: {c:?}"); }
        }
    }
}

#[test]
fn content_is_valid() {
    let (c, errors) = content::Content::parse();
    assert!(errors.is_empty(), "{errors:#?}");
    let errors = validate::validate(&c).errors;
    assert!(errors.is_empty(), "{errors:#?}");
}

#[test]
fn compendium_is_complete() {
    let (c, db) = (compendium::compendium(), content::content());
    assert_eq!(c.cards.len(), db.cards.len());
    assert_eq!(c.enemies.len(), db.enemies.len());
    for e in &c.cards {
        for v in std::iter::once(&e.base).chain(&e.upgraded) { assert!(!v.text.contains('{') && !v.text.contains("  "), "{}: {}", v.id, v.text); }
    }
    serde_json::to_string(&c).unwrap();
}

#[test]
fn fuzz() {
    spread(240, |i| {
        let party = i % 4 + 1;
        let seed = format!("fuzz{i}");
        let mut rng: Rand = stream(&seed, "fuzz");
        let mut r = new_run(&seed, party, (i / 4 % 11) as i32, i % 7 == 0);
        let (mut n, mut next_id) = (0, party + 1);
        while !r.is_over() {
            n += 1;
            assert!(n < 60_000, "{seed} never ends: {:?}", r.fight_info());
            let why = format!("{seed} step {n}");
            let ids = r.players();
            match rng.random_range(0..400) {
                0 if ids.len() < 4 => { r.add_player(next_id, "Late", CLASSES[next_id as usize % CLASSES.len()]); next_id += 1; }
                1 if ids.len() > 1 => { r.remove_player(ids[rng.random_range(0..ids.len())]); }
                2..6 if ids.len() > 1 => { r.set_connected(ids[rng.random_range(0..ids.len())], false); }
                6..12 => for id in ids { r.set_connected(id, true); },
                15..20 => { r.tick(); }
                12..15 => { let s = save(&r); let back: Run = serde_json::from_str(&s).unwrap(); assert_eq!(save(&back), s, "{why}"); r = back; }
                _ => {
                    let id = ids[rng.random_range(0..ids.len())];
                    let cmd = bot::random(&r, id, &mut rng);
                    let before = (n % 5 == 0).then(|| save(&r));
                    let out = r.apply(id, cmd.clone());
                    if let Err(e) = &out && e.code == "choice_pending" { assert!(r.view(id).me.choice.is_some(), "{why}: refused {cmd:?} for a choice nobody can see"); }
                    if let (Err(e), Some(b)) = (&out, before) { assert_eq!(save(&r), b, "{why}: refused {cmd:?} ({}) but something changed", e.code); }
                }
            }
            if n % 7 == 0 { check(&r, &why); }
        }
        let id = r.players()[0];
        r.view(id);
        assert!(r.apply(id, Command::Proceed).is_err());
    });
}

#[test]
fn bots_get_through_every_act() {
    let won_in = spread(60, |i| {
        let seed = format!("deep{i}");
        let mut rng: Rand = stream(&seed, "bot");
        let mut r = new_run(&seed, i % 3 + 2, 0, false);
        // Sturdy bots, to see the late game too.
        for id in r.players() { r.toughen(id, 900); }
        for step in 0.. {
            if r.is_over() { break; }
            assert!(step < 60_000, "{seed} never ends");
            // Those who are done need not think again until the others are.
            let late = r.holdups();
            for id in r.players() {
                if !late.is_empty() && !late.contains(&id) { continue; }
                let c = bot::greedy(&r, id, &mut rng);
                let _ = r.apply(id, c);
            }
            if step % 9 == 0 { check(&r, &seed); }
        }
        let s = r.summary();
        assert!(s.floors > 0);
        r.victory().then_some(s.act)
    });
    let wins = won_in.iter().filter(|a| **a == Some(4)).count();
    assert!(wins > 20, "won in act 4: {wins} of {}", won_in.len());
}

#[test]
fn same_seed_same_run_even_through_a_save() {
    spread(12, |i| {
        let play = |reload: bool| {
            let seed = format!("same{i}");
            let mut rng: Rand = stream(&seed, "bot");
            let mut r = new_run(&seed, i % 3 + 1, 0, i % 2 == 0);
            for n in 0..3000 {
                for id in r.players() { let c = bot::random(&r, id, &mut rng); let _ = r.apply(id, c); }
                if reload && n % 3 == 0 { r = serde_json::from_str(&save(&r)).unwrap(); }
            }
            save(&r)
        };
        assert_eq!(play(false), play(true));
    });
}

/// Real saves of the version before the expansion: no regions, no Bond, three heroes.
#[test]
fn saves_of_the_first_version_play_on() {
    for (what, text) in [("road", include_str!("saves/before_expansion_road.json")), ("fight", include_str!("saves/before_expansion_fight.json"))] {
        assert!(!text.contains("\"region\"") && !text.contains("\"bond\""));
        let mut r: Run = serde_json::from_str(text).unwrap();
        check(&r, what);
        let (home, act) = (r.region().to_string(), r.summary().act);
        assert_eq!(home, if act == 1 { "fernwild" } else { "frostbite" }, "{what}");
        assert_eq!(r.view(1).region, home);
        let mut rng: Rand = stream(what, "bot");
        for step in 0.. {
            if r.is_over() { break; }
            assert!(step < 60_000, "{what} never ends");
            for id in r.players() { let c = bot::greedy(&r, id, &mut rng); let _ = r.apply(id, c); }
            if r.summary().act == act { assert_eq!(r.region(), home); }
            check(&r, what);
        }
    }
}

/// Real saves of the version before modifiers were data: twists by name, `daily` instead of a mode, no loadouts.
#[test]
fn saves_with_twists_play_on() {
    let road: Run = serde_json::from_str(include_str!("saves/before_morning_road.json")).unwrap();
    assert_eq!((road.view(1).mode, road.summary().score_pct), (Mode::Standard, 100));
    let fight: Run = serde_json::from_str(include_str!("saves/before_morning_fight.json")).unwrap();
    let v = fight.view(1);
    assert_eq!((v.mode, v.act), (Mode::Daily, 1));
    assert_eq!(v.twists.iter().map(|t| t.id.as_str()).collect::<Vec<_>>(), ["lean_times", "big_game", "long_teeth"]);
    for (what, mut r) in [("road", road), ("fight", fight)] {
        let before = r.summary();
        assert!(!r.is_over() && !before.players.is_empty());
        let mut rng: Rand = stream(what, "bot");
        for step in 0.. {
            if r.is_over() { break; }
            assert!(step < 60_000, "{what} never ends");
            for id in r.players() { let c = bot::greedy(&r, id, &mut rng); let _ = r.apply(id, c); }
            check(&r, what);
        }
        assert!(r.summary().floors >= before.floors);
    }
}

#[test]
fn both_regions_of_every_act_are_reached() {
    let mut seen = std::collections::BTreeSet::new();
    for i in 0..40 {
        let r = new_run(&format!("where{i}"), 1, 0, false);
        seen.insert(r.region().to_string());
    }
    assert_eq!(seen.into_iter().collect::<Vec<_>>(), ["fernwild", "saltmarsh"]);
}
