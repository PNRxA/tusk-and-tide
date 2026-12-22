//! Whole runs of every mode with the shipped content, for 1 to 4 players: nothing panics, stalls or grows out of hand.
use rand::Rng;
use tt_core::{bot, content::content, model::{CLASSES, Rand, class_pool, stream}, modes, protocol::*, run::*, schema::{Class, Id}};

fn check(r: &Run, why: &str) {
    for id in r.players() {
        let v = r.view(id);
        for p in &v.players { assert!(p.hp >= 0 && p.hp <= p.max_hp && p.gold >= 0, "{why}: {} at {}/{} with {} gold", p.name, p.hp, p.max_hp, p.gold); }
        if let Some(c) = &v.me.choice { assert!(c.min <= c.max && c.max as usize <= c.options.len() && !c.options.is_empty(), "{why}: impossible choice {:?}", c.prompt); }
        match &v.room {
            RoomView::Combat { combat } => for u in combat.enemies.iter().chain(&combat.allies) { assert!(u.hp <= u.max_hp && (0..=99_999).contains(&u.max_hp), "{why}: {} {}/{}", u.name, u.hp, u.max_hp); },
            RoomView::Event { text, options, done, council, .. } => {
                assert!(!text.is_empty() || !options.is_empty() || *done, "{why}");
                assert_eq!(*done, options.is_empty(), "{why}");
                if let Some(c) = council { assert!(c.reveal.is_empty() || *done, "{why}: votes shown too early"); }
            }
            RoomView::Toll { options, .. } => assert!(!options.is_empty(), "{why}"),
            _ => {}
        }
    }
}

fn climber(rng: &mut Rand, class: Class) -> Climber {
    let all: Vec<Id> = content().loadouts.values().filter(|l| l.class == class).map(|l| l.id.clone()).collect();
    Climber { bond: rng.random_range(0..=5), loadout: all[rng.random_range(0..all.len())].clone(), story: StoryProgress { chapter: rng.random_range(0..=5), ..StoryProgress::default() }, ..Climber::new(class) }
}

/// Bots play it to the end. Sturdy ones, to see everything; for parties and loops they play at random, which is much quicker.
fn climb(cfg: RunConfig, party: u32, sturdy: i32, what: &str) -> Run {
    let mut rng: Rand = stream(what, "bot");
    let mut r = Run::new(cfg);
    for i in 1..=party { let c = climber(&mut rng, CLASSES[(i as usize + what.len()) % CLASSES.len()]); r.add_climber(i, "Bot", &c); r.toughen(i, sturdy); }
    let mut told = vec![];
    for step in 0.. {
        if r.is_over() { break; }
        assert!(step < 60_000, "{what} never ends: {:?}", r.fight_info());
        match rng.random_range(0..600) {
            0 if party > 1 => { r.set_connected(rng.random_range(1..=party), false); }
            1..20 => for id in 1..=party { r.set_connected(id, true); },
            20 => { let s = serde_json::to_string(&r).unwrap(); r = serde_json::from_str(&s).unwrap(); assert_eq!(serde_json::to_string(&r).unwrap(), s, "{what}"); }
            _ => {}
        }
        let late = r.holdups();
        for id in r.players() {
            if !late.is_empty() && !late.contains(&id) { continue; }
            let c = if party > 1 || r.config().endless { bot::random(&r, id, &mut rng) } else { bot::greedy(&r, id, &mut rng) };
            for e in r.apply(id, c).unwrap_or_default() { if let GameEvent::StoryAdvanced { player, chapter, .. } = e { told.push((player, chapter)); } }
        }
        if step % if r.config().endless { 41 } else { 9 } == 0 { check(&r, what); }
        if std::env::var_os("TT_SHOW").is_some() && step % 500 == 0 { println!("{what} {step} loop {} {:?}", r.summary().loop_, r.fight_info()); }
    }
    check(&r, what);
    let s = r.summary();
    println!("{what}: {party} player(s), loop {} act {} floor {}, won: {}", s.loop_, s.act, s.floors, r.victory());
    for id in 1..=party { assert!(told.iter().filter(|t| t.0 == id && t.1 < 5).count() <= modes::CHAPTERS_A_RUN, "{what}: {told:?}"); }
    if r.config().mode.shared() { assert!(told.is_empty(), "{what}"); }
    r
}

fn spread(n: u32, job: impl Fn(u32) + Sync) {
    let next = std::sync::atomic::AtomicU32::new(0);
    std::thread::scope(|s| {
        for _ in 0..std::thread::available_parallelism().map_or(2, |n| n.get()) {
            s.spawn(|| loop { let i = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if i >= n { break } job(i); });
        }
    });
}

#[test]
fn every_modifier_is_playable() {
    let all: Vec<Id> = content().modifiers.values().filter(|m| !m.toll).map(|m| m.id.clone()).collect();
    assert!(all.len() >= 26, "{}", all.len());
    spread(all.len() as u32, |i| {
        let m = &all[i as usize];
        let party = if content().modifiers[m].party_only { 2 + i % 3 } else { 1 + i % 4 };
        let r = climb(RunConfig { modifiers: vec![m.clone()], ..RunConfig::new("T", &format!("mod{i}"), i as i32 % 16, Mode::Custom) }, party, if party > 1 { 1500 } else { 100 }, m);
        assert_eq!(r.twists()[0].id, *m);
        assert_eq!(r.summary().mode, Mode::Custom);
    });
}

#[test]
fn everything_at_once() {
    let all: Vec<Id> = content().modifiers.values().filter(|m| !m.toll).map(|m| m.id.clone()).collect();
    spread(8, |i| {
        let mut rng = stream(&format!("mix{i}"), "x");
        let mut m = all.clone();
        rand::seq::SliceRandom::shuffle(&mut m[..], &mut rng);
        climb(RunConfig { modifiers: m, endless: i % 2 == 0, ..RunConfig::new("T", &format!("mix{i}"), 15, Mode::Custom) }, i % 4 + 1, 1500, &format!("mix{i}"));
    });
}

#[test]
fn weeks_and_days_are_playable() {
    spread(12, |i| {
        let (mode, seed) = if i % 3 == 0 { (Mode::Daily, format!("{}2026-12-{:02}", modes::DAILY, i + 1)) } else { (Mode::Weekly, modes::weekly_seed(&modes::week_of(20_000 + i64::from(i) * 7))) };
        let r = climb(RunConfig::new("T", &seed, 3, mode), i % 4 + 1, 300, &seed);
        assert_eq!(r.twists().len(), 3);
        for p in &r.view(1).players { assert!(p.loadout.ends_with("_classic")); }
    });
}

/// The same week is the same climb for everybody.
#[test]
fn a_week_is_the_same_for_everybody() {
    let play = || { let r = climb(RunConfig::new("T", &modes::weekly_seed("2026-W52"), 0, Mode::Weekly), 1, 0, "same"); serde_json::to_string(&r).unwrap() };
    assert_eq!(play(), play());
}

#[test]
fn endless_runs_loop() {
    let best = std::sync::atomic::AtomicI32::new(0);
    spread(6, |i| {
        let r = climb(RunConfig::new("T", &format!("loop{i}"), 0, Mode::Endless), i % 4 + 1, 2500, &format!("loop{i}"));
        let s = r.summary();
        assert_eq!(r.twists().iter().map(|t| t.count).sum::<i32>(), s.loop_);
        best.fetch_max(s.loop_, std::sync::atomic::Ordering::Relaxed);
    });
    assert!(best.into_inner() >= 2, "nobody got round twice");
}

#[test]
fn every_loadout_starts() {
    for l in content().loadouts.values() {
        let mut r = Run::new(RunConfig::new("T", &l.id, 0, Mode::Standard));
        r.add_climber(1, "Bot", &Climber { loadout: l.id.clone(), ..Climber::new(l.class) });
        let v = r.view(1);
        assert_eq!(v.players[0].loadout, l.id);
        assert!(v.players[0].relics.iter().any(|x| x.id == l.relic));
        assert!((10..=11).contains(&l.deck.iter().map(|c| c.1).sum()), "{}", l.id);
        assert!(l.deck.iter().all(|c| content().cards[&c.0].pool == class_pool(l.class)));
        climb(RunConfig::new("T", &l.id, 0, Mode::Standard), 1, 100, &l.id);
    }
    for c in CLASSES { assert_eq!(content().loadouts_of(c).iter().map(|l| l.bond).collect::<Vec<_>>(), [0, 2, 4], "{c:?}"); }
}

/// A random step for everybody who is awaited, away from "Rest here" unless `rest`.
fn step(r: &mut Run, rng: &mut Rand, rest: bool) -> Vec<GameEvent> {
    let mut all = vec![];
    for id in r.players() {
        let mut c = bot::random(r, id, rng);
        // At the tolls it is told what to do, once no choice is open there. Views are not cheap: only look when it wants to vote.
        if matches!(c, Command::VoteToll { .. } | Command::VoteRest) && r.fight_info().is_none() && matches!(r.view(id).room, RoomView::Toll { .. }) && r.view(id).me.choice.is_none() {
            c = if rest { Command::VoteRest } else { Command::VoteToll { index: 0 } };
        }
        all.extend(r.apply(id, c).unwrap_or_default());
    }
    all
}

/// From the first chapter to the ending, run after run, the way a client's profile carries it.
#[test]
fn a_whole_story_over_several_runs() {
    spread(CLASSES.len() as u32, |i| {
        let class = CLASSES[i as usize];
        let story = content().story_of(class).unwrap();
        let mut told: Vec<i32> = vec![];
        let mut mine = StoryProgress::default();
        let mut runs = 0;
        while mine.chapter < 5 {
            runs += 1;
            assert!(runs <= 30, "{class:?} is stuck at chapter {}", mine.chapter);
            let seed = format!("story{i}-{runs}");
            let mut rng: Rand = stream(&seed, "bot");
            let mut r = Run::new(RunConfig::new("T", &seed, 0, Mode::Standard));
            r.add_climber(1, "Bot", &Climber { story: mine.clone(), ..Climber::new(class) });
            r.toughen(1, 9000);
            let start = mine.chapter;
            let has = |r: &Run, id: &Id| r.view(1).players[0].relics.iter().any(|x| x.id == *id);
            assert_eq!(has(&r, story.keepsake.as_ref().unwrap()), start >= 4, "{class:?} run {runs}");
            for n in 0.. {
                if r.is_over() { break; }
                assert!(n < 60_000, "{seed} never ends");
                for e in step(&mut r, &mut rng, false) {
                    let GameEvent::StoryAdvanced { player: 1, class: c, chapter, flags } = e else { continue };
                    assert_eq!((c, chapter), (class, mine.chapter + 1), "one after the other");
                    told.push(chapter);
                    (mine.chapter, mine.flags) = (chapter, flags);
                    if chapter == 4 { assert!(has(&r, story.keepsake.as_ref().unwrap())); }
                }
            }
            assert!(told.iter().filter(|c| **c > start && **c < 5).count() <= modes::CHAPTERS_A_RUN);
            let RoomView::Over { ending, victory, .. } = r.view(1).room else { panic!() };
            assert_eq!(ending.is_some(), mine.chapter == 5, "{class:?} run {runs}");
            if let Some(e) = ending { assert!(victory && e.id == story.id && !e.title.is_empty() && !e.pages.is_empty() && e.pages.iter().all(|p| !p.is_empty())); }
        }
        println!("{class:?}: {runs} runs, flags {:?}", mine.flags);
        assert_eq!(told, [1, 2, 3, 4, 5], "{class:?}");
        assert!(runs >= 2, "two chapters a run at most");
        // Told once.
        let mut r = Run::new(RunConfig::new("T", "after", 0, Mode::Standard));
        r.add_climber(1, "Bot", &Climber { story: mine, ..Climber::new(class) });
        assert_eq!(r.view(1).players[0].title.as_ref(), Some(&story.title));
    });
}

/// From the foot of the mountain past the second loop, and a victory by resting there.
#[test]
fn an_endless_run_from_the_start_past_loop_two() {
    let mut rng: Rand = stream("far", "bot");
    let mut r = Run::new(RunConfig::new("T", "far", 0, Mode::Endless));
    for i in 1..=2 { r.add_player(i, "Bot", CLASSES[i as usize]); r.toughen(i, 20_000); }
    let (mut loops, mut tolls, mut acts) = (vec![], 0, vec![]);
    for n in 0.. {
        if r.is_over() { break; }
        assert!(n < 60_000, "never ends");
        if n % 200 == 0 { r = serde_json::from_str(&serde_json::to_string(&r).unwrap()).unwrap(); check(&r, "far"); }
        let enough = r.summary().loop_ >= 3;
        for e in step(&mut r, &mut rng, enough) {
            match e { GameEvent::LoopStarted { loop_ } => loops.push(loop_), GameEvent::TollTaken { .. } => tolls += 1, GameEvent::ActStarted { act, .. } => acts.push(act), _ => {} }
        }
    }
    assert!(r.victory());
    assert_eq!((loops, tolls), (vec![1, 2, 3], 3));
    assert!(acts.ends_with(&[1, 2, 3, 4, 1, 2, 3, 4, 1, 2, 3, 4]), "{acts:?}");
    let s = r.summary();
    assert_eq!((s.loop_, s.act, r.twists().iter().map(|t| t.count).sum::<i32>()), (3, 4, 3));
    assert!(s.floors > 180, "{}", s.floors);
}
