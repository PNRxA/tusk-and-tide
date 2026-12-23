//! Fair comparisons: bots play whole runs once and leave copies at every act start and boss door;
//! then the same parties meet each region or each boss, so only the content differs.
//! `arena collect DIR PLAYERS RUNS [FIRST_SEED] [EXTINCTION]`, then
//! `arena bosses DIR PLAYERS ACT [REPEATS]` or `arena regions DIR PLAYERS ACT [REPEATS]`.
//! `TT_STORY=5` collects heroes whose story is told.
use std::{collections::BTreeMap, fs, path::Path, sync::atomic::{AtomicUsize, Ordering}};
use tt_core::{bot, content::content, model::{CLASSES, REGIONS, stream}, protocol::*, run::*, schema::*};

/// Run `job` for every item on up to 3 threads.
fn spread<I: Sync, T: Send>(items: &[I], job: impl Fn(&I) -> T + Sync) -> Vec<T> {
    let next = AtomicUsize::new(0);
    let work = || std::iter::from_fn(|| items.get(next.fetch_add(1, Ordering::Relaxed))).map(&job).collect::<Vec<T>>();
    std::thread::scope(|s| { let h: Vec<_> = (0..3).map(|_| s.spawn(work)).collect(); h.into_iter().flat_map(|h| h.join().expect("a run panicked")).collect() })
}

fn act(r: &Run) -> i32 { r.summary().act }
/// Waiting on the map for the boss (or, in `start`, for the first node).
fn on_map(r: &Run) -> Option<(bool, bool)> {
    if r.fight_info().is_some() || r.is_over() { return None; }
    let v = r.view(r.players()[0]);
    if !matches!(v.room, RoomView::Map) { return None; }
    let kind = v.map.options.first().and_then(|o| v.map.nodes.iter().find(|n| n.id == *o)).map(|n| n.kind);
    Some((v.map.at.is_none(), kind == Some(NodeKind::Boss)))
}

/// Let bots play until `stop` says so.
fn play(r: &mut Run, seed: &str, mut stop: impl FnMut(&Run) -> bool) {
    let mut rng = stream(seed, "arena");
    for _ in 0..60_000 {
        if r.is_over() || stop(r) { return; }
        let late = r.holdups();
        for id in r.players() {
            if r.is_over() { return; }
            if !late.is_empty() && !late.contains(&id) { continue; }
            let c = bot::planner(r, id, &mut rng);
            let _ = r.apply(id, c);
        }
    }
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let num = |i: usize, d: usize| a.get(i).and_then(|x| x.parse().ok()).unwrap_or(d);
    let (Some(mode), Some(dir)) = (a.get(1), a.get(2)) else { println!("see the top of arena.rs"); return };
    let party = num(3, 1);
    if mode == "collect" { return collect(dir, party, num(4, 60), num(5, 0), num(6, 0) as i32); }
    let (want, repeats) = (num(4, 1) as i32, num(5, 1));
    let bosses = mode == "bosses";
    let prefix = format!("{party}p_act{want}_{}_", if bosses { "boss" } else { "start" });
    let mut files: Vec<_> = fs::read_dir(dir).expect("no such directory").flatten().map(|e| e.path()).filter(|p| p.file_name().is_some_and(|n| n.to_string_lossy().starts_with(&prefix))).collect();
    files.sort();
    let db = content();
    let bosses_of = |region: &str| db.encounters.values().filter(|e| e.act == want && e.tier == Tier::Boss && e.region() == region).map(|e| e.id.clone()).collect::<Vec<_>>();
    // (label, region, boss)
    let sides: Vec<(String, String, Option<Id>)> = REGIONS.iter().filter(|r| r.0 == want && !bosses_of(r.1).is_empty())
        .flat_map(|r| if bosses { bosses_of(r.1).into_iter().map(|b| (b.clone(), r.1.to_string(), Some(b))).collect() } else { vec![(r.1.to_string(), r.1.to_string(), None)] }).collect();
    let jobs: Vec<(usize, usize, usize)> = (0..files.len()).flat_map(|f| (0..sides.len()).flat_map(move |s| (0..repeats).map(move |n| (f, s, n)))).collect();
    let jobs: Vec<_> = jobs.into_iter().filter(|j| j.1 < sides.len()).collect();
    // (side, died, hp % left of the living, what killed them, fights: (name, hp lost %, turns))
    let out = spread(&jobs, |(f, s, n)| {
        let (_, region, boss) = &sides[*s];
        let mut v: serde_json::Value = serde_json::from_str(&fs::read_to_string(&files[*f]).unwrap()).unwrap();
        v["region"] = region.clone().into();
        let all = bosses_of(region);
        v["boss"] = boss.clone().unwrap_or_else(|| all[(*f + *n) % all.len()].clone()).into();
        let mut r: Run = serde_json::from_value(v).unwrap();
        let mut fights: Vec<(String, f64, i32)> = vec![];
        let mut now: Option<(String, i64, i32)> = None;
        let mut hp = r.party_hp();
        let max = r.state_players().iter().map(|p| f64::from(p.max_hp)).sum::<f64>() / party as f64;
        play(&mut r, &format!("{f}/{n}"), |r| {
            match (r.fight_info(), &mut now) {
                (Some((k, t)), Some(x)) if x.0.ends_with(&k.2) => x.2 = t,
                (Some((k, t)), _) => now = Some((format!("{:<7}{}", k.1, k.2), hp, t)),
                (None, Some(x)) => { fights.push((x.0.clone(), (x.1 - r.party_hp()) as f64 * 100.0 / max, x.2)); now = None; }
                _ => {}
            }
            hp = r.party_hp();
            act(r) != want || (bosses && r.fight_info().is_none() && on_map(r).is_none())
        });
        let lost = r.is_over() && !r.victory();
        let left = r.party_hp() as f64 * 100.0 / max;
        if let Some(x) = now { fights.push((x.0, x.1 as f64 * 100.0 / max, x.2)); }
        (*s, lost, left, r.summary().killed_by.unwrap_or_default(), fights)
    });
    for (s, side) in sides.iter().enumerate() {
        let v: Vec<_> = out.iter().filter(|o| o.0 == s).collect();
        let n = v.len().max(1) as f64;
        let died = v.iter().filter(|o| o.1).count() as f64;
        let p = died / n;
        let alive: Vec<f64> = v.iter().filter(|o| !o.1).map(|o| o.2).collect();
        println!("{:<22} n {:>4}  died {:>5.1}% ±{:<4.1} survivors at {:.0}% HP", side.0, v.len(), 100.0 * p, 100.0 * (p * (1.0 - p) / n).sqrt(), alive.iter().sum::<f64>() / alive.len().max(1) as f64);
        let mut by: BTreeMap<&str, (f64, f64, f64, f64)> = BTreeMap::new();
        for o in &v {
            let last = o.4.len().wrapping_sub(1);
            for (i, x) in o.4.iter().enumerate() { let e = by.entry(&x.0).or_default(); *e = (e.0 + 1.0, e.1 + x.1, e.2 + f64::from(x.2), e.3 + f64::from(u8::from(o.1 && i == last))); }
        }
        for (k, (n, lost, turns, wipes)) in by { println!("    {k:<44}{n:>5} fights, {:>5.1}% HP lost, {:>4.1} turns, {:>4.1}% wiped", lost / n, turns / n, 100.0 * wipes / n); }
    }
}

fn collect(dir: &str, party: usize, runs: usize, first: usize, ext: i32) {
    fs::create_dir_all(dir).unwrap();
    let seeds: Vec<usize> = (first..first + runs).collect();
    let ends = spread(&seeds, |i| {
        let seed = format!("arena{i}");
        let mut r = Run::new(RunConfig::new("SIM", &seed, ext, Mode::Standard));
        let chapter = std::env::var("TT_STORY").ok().and_then(|x| x.parse().ok()).unwrap_or(0);
        for n in 0..party { r.add_climber(n as u32 + 1, "Bot", &Climber { story: StoryProgress { chapter, ..StoryProgress::default() }, ..Climber::new(CLASSES[(i + n) % CLASSES.len()]) }); }
        let mut saved = vec![];
        play(&mut r, &seed, |r| {
            if let Some((start, boss)) = on_map(r) {
                for (yes, what) in [(start, "start"), (boss, "boss")] {
                    let name = format!("{party}p_act{}_{what}_{i:04}.json", act(r));
                    if yes && !saved.contains(&name) { fs::write(Path::new(dir).join(&name), serde_json::to_string(r).unwrap()).unwrap(); saved.push(name); }
                }
            }
            false
        });
        let s = r.summary();
        (r.victory(), s.floors)
    });
    println!("{party}p: {} runs, {} won, floor {:.1}", ends.len(), ends.iter().filter(|e| e.0).count(), ends.iter().map(|e| f64::from(e.1)).sum::<f64>() / ends.len() as f64);
}
