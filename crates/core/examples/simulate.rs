//! Plays whole runs with bots and reports balance numbers.
//! `cargo run --release -p tt-core --example simulate -- [runs] [players] [greedy|planner|random] [extinction] [brief|full] [first seed]`
//! `TT_STORY=5` is a hero whose story is told (default 0), with `TT_BARE=1` without the keepsake, `TT_LOADOUT=dino_nest` another start, `TT_MODS=one_price,big_hands` rules of a Custom run.
//! `TT_CLASS=Hyrax` plays that hero alone, for the same seeds before and after a change; `TT_LOADOUT=mammoth_keeper` picks a start.
use std::collections::BTreeMap;
use tt_core::{bot, model::{REGIONS, Rand, stream}, protocol::{Climber, Command, Mode, StoryProgress}, run::*};

type Bot = fn(&Run, u32, &mut Rand) -> Command;

#[derive(Default)]
struct Stats { runs: u32, wins: u32, floors: i64, acts: BTreeMap<i32, u32>, stuck: u32, deaths: BTreeMap<String, u32>, /** region: (entered, died in) */ regions: BTreeMap<String, (u32, u32)>, fights: BTreeMap<(i32, String, String), Fight>, class: BTreeMap<String, (u32, u32, i64)>, commands: u64, longest: (usize, String) }
#[derive(Default, Clone)]
struct Fight { n: u32, turns: i64, lost: i64, wiped: u32 }

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let arg = |i: usize| a.get(i).cloned();
    let runs: u32 = arg(1).and_then(|x| x.parse().ok()).unwrap_or(100);
    let party: usize = arg(2).and_then(|x| x.parse().ok()).unwrap_or(1);
    let bot: Bot = match arg(3).as_deref() { Some("random") => bot::random, Some("planner") => bot::planner, _ => bot::greedy };
    let ext: i32 = arg(4).and_then(|x| x.parse().ok()).unwrap_or(0);
    let brief = arg(5).is_some_and(|x| x != "full");
    let first: u32 = arg(6).and_then(|x| x.parse().ok()).unwrap_or(0);
    let next = std::sync::atomic::AtomicU32::new(0);
    let threads = std::thread::available_parallelism().map_or(1, |n| n.get().min(3));
    let parts: Vec<Stats> = std::thread::scope(|s| {
        let h: Vec<_> = (0..threads).map(|_| s.spawn(|| {
            let mut st = Stats::default();
            loop {
                let i = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                if i >= runs { return st; }
                play(first + i, party, bot, ext, &mut st);
            }
        })).collect();
        h.into_iter().map(|h| h.join().expect("a run panicked")).collect()
    });
    let mut t = Stats::default();
    for p in parts {
        t.runs += p.runs; t.wins += p.wins; t.floors += p.floors; t.stuck += p.stuck; t.commands += p.commands;
        if p.longest.0 > t.longest.0 { t.longest = p.longest; }
        for (k, v) in p.acts { *t.acts.entry(k).or_default() += v; }
        for (k, v) in p.deaths { *t.deaths.entry(k).or_default() += v; }
        for (k, v) in p.regions { let c = t.regions.entry(k).or_default(); c.0 += v.0; c.1 += v.1; }
        for (k, v) in p.class { let c = t.class.entry(k).or_default(); c.0 += v.0; c.1 += v.1; c.2 += v.2; }
        for (k, v) in p.fights { let f = t.fights.entry(k).or_default(); f.n += v.n; f.turns += v.turns; f.lost += v.lost; f.wiped += v.wiped; }
    }
    println!("{} runs, {party} player(s), extinction {ext}: {:.1}% won, average floor {:.1}, {} stuck, {} commands, longest fight chain {} ({})",
        t.runs, 100.0 * f64::from(t.wins) / f64::from(t.runs.max(1)), t.floors as f64 / f64::from(t.runs.max(1)), t.stuck, t.commands, t.longest.0, t.longest.1);
    println!("ended in act: {:?}", t.acts);
    for (k, (n, w, f)) in &t.class { println!("  {k:<22} {n:>5} runs {:>5.1}% won, floor {:.1}", 100.0 * f64::from(*w) / f64::from(*n), *f as f64 / f64::from(*n)); }
    for (_, id, name) in REGIONS { if let Some((n, d)) = t.regions.get(id) { println!("  {name:<22} {n:>5} entered {:>5.1}% died", 100.0 * f64::from(*d) / f64::from(*n)); } }
    if brief { return; }
    let mut d: Vec<_> = t.deaths.into_iter().collect();
    d.sort_by_key(|x| std::cmp::Reverse(x.1));
    println!("killers: {}", d.iter().take(16).map(|(k, n)| format!("{k} {n}")).collect::<Vec<_>>().join(", "));
    println!("{:<4}{:<8}{:<34}{:>6}{:>7}{:>9}{:>7}", "act", "tier", "encounter", "n", "turns", "hp lost", "wipe%");
    for ((act, tier, name), f) in &t.fights {
        let n = f64::from(f.n);
        println!("{act:<4}{tier:<8}{name:<34}{:>6}{:>7.1}{:>9.1}{:>7.1}", f.n, f.turns as f64 / n, f.lost as f64 / n, 100.0 * f64::from(f.wiped) / n);
    }
}

fn play(i: u32, party: usize, think: Bot, ext: i32, st: &mut Stats) {
    let seed = format!("sim{i}");
    let mut rng: Rand = stream(&seed, "bot");
    let mods: Vec<String> = std::env::var("TT_MODS").unwrap_or_default().split(',').filter(|m| !m.is_empty()).map(String::from).collect();
    let mode = if mods.is_empty() { Mode::Standard } else { Mode::Custom };
    let mut run = Run::new(RunConfig { modifiers: mods, ..RunConfig::new("SIM", &seed, ext, mode) });
    let chapter = std::env::var("TT_STORY").ok().and_then(|x| x.parse().ok()).unwrap_or(0);
    let only = std::env::var("TT_CLASS").ok();
    let classes: Vec<_> = tt_core::model::CLASSES.into_iter().filter(|c| only.as_ref().is_none_or(|o| *o == format!("{c:?}"))).collect();
    let mut team = vec![];
    for n in 0..party {
        let c = classes[(i as usize + n) % classes.len()];
        team.push(format!("{c:?}"));
        run.add_climber(n as u32 + 1, "Bot", &Climber { loadout: std::env::var("TT_LOADOUT").unwrap_or_default(), story: StoryProgress { chapter, keepsake: std::env::var_os("TT_BARE").is_none(), ..StoryProgress::default() }, ..Climber::new(c) });
    }
    // (key, turn, party hp at the start)
    let mut fight: Option<((i32, String, String), i32, i64)> = None;
    let mut in_turn = 0;
    let hp = |run: &Run| run.party_hp();
    let mut region = String::new();
    for step in 0..60_000 {
        if run.region() != region { region = run.region().into(); st.regions.entry(region.clone()).or_default().0 += 1; }
        if run.is_over() { break; }
        let mut progressed = false;
        for n in 1..=party as u32 {
            if run.is_over() { break; }
            let cmd = think(&run, n, &mut rng);
            st.commands += 1;
            let before = hp(&run);
            progressed |= run.apply(n, cmd).is_ok();
            let now = run.fight_info();
            if let Some((key, turn)) = &now {
                let same = fight.as_ref().is_some_and(|f| f.0 == *key && f.1 <= *turn);
                if !same {
                    if let Some(f) = fight.take() { close(st, f, before, false); }
                    fight = Some((key.clone(), *turn, before));
                    in_turn = 0;
                } else if let Some(f) = &mut fight { if f.1 != *turn { in_turn = 0; } f.1 = *turn; }
                in_turn += 1;
                if in_turn > st.longest.0 { st.longest = (in_turn, format!("{} seed sim{i} turn {turn}", key.2)); }
            } else if let Some(f) = fight.take() { let lost = run.is_over() && !run.victory(); close(st, f, hp(&run), lost); }
        }
        if !progressed && step > 50_000 { break; }
    }
    st.runs += 1;
    if !run.is_over() { st.stuck += 1; println!("stuck: sim{i} {:?}", run.fight_info()); }
    let s = run.summary();
    let won = run.victory();
    st.wins += u32::from(won);
    st.floors += i64::from(s.floors);
    *st.acts.entry(s.act).or_default() += 1;
    if !won { st.regions.entry(region).or_default().1 += 1; }
    if !won { *st.deaths.entry(s.killed_by.unwrap_or("?".into())).or_default() += 1; }
    team.sort();
    let c = st.class.entry(team.join("+")).or_default();
    c.0 += 1; c.1 += u32::from(won); c.2 += i64::from(s.floors);
}

fn close(st: &mut Stats, f: ((i32, String, String), i32, i64), hp: i64, wiped: bool) {
    let x = st.fights.entry(f.0).or_default();
    x.n += 1; x.turns += i64::from(f.1); x.lost += f.2 - hp; x.wiped += u32::from(wiped);
}
