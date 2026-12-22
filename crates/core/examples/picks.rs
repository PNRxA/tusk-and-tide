//! Which cards and relics help and which hurt: how much further runs get with them than other runs of the
//! same class that picked up something else at the same height. Set TT_BLIND=1 so that bots draft at random, TT_CLASS to one hero.
//! `TT_BLIND=1 cargo run --release -p tt-core --example picks -- [runs] [extinction] [players]`
use std::collections::BTreeMap;
use tt_core::{bot, content::content, model::{Rand, stream}, protocol::Mode, run::*};

struct Got { class: String, what: String, height: i32, end: f64 }

fn main() {
    let arg = |i: usize, d: u32| std::env::args().nth(i).and_then(|x| x.parse().ok()).unwrap_or(d);
    let (runs, ext, party) = (arg(1, 600), arg(2, 0) as i32, arg(3, 1));
    let next = std::sync::atomic::AtomicU32::new(0);
    let all: Vec<Got> = std::thread::scope(|s| {
        let h: Vec<_> = (0..3).map(|_| s.spawn(|| {
            let mut out = vec![];
            loop {
                let i = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                if i >= runs { return out; }
                play(i, ext, party, &mut out);
            }
        })).collect();
        h.into_iter().flat_map(|h| h.join().expect("a run panicked")).collect()
    });
    let mut base: BTreeMap<(String, bool, i32), (f64, f64)> = BTreeMap::new();
    let key = |g: &Got| (g.class.clone(), g.what.starts_with("relic"), g.height / 3);
    for g in &all { let b = base.entry(key(g)).or_default(); b.0 += 1.0; b.1 += g.end; }
    let mut sums: BTreeMap<(String, String), (f64, f64, f64)> = BTreeMap::new();
    for g in &all {
        let b = base[&key(g)];
        let gain = g.end - b.1 / b.0;
        let class = if g.what.starts_with("relic") { "Any".into() } else { g.class.clone() };
        let e = sums.entry((class, g.what.clone())).or_default();
        *e = (e.0 + 1.0, e.1 + gain, e.2 + gain * gain);
    }
    let mut rows: Vec<_> = sums.into_iter().filter(|(_, v)| v.0 >= 12.0).map(|(k, (n, s, q))| (s / n, (q / n - (s / n).powi(2)).max(0.0).sqrt() / n.sqrt(), n, k)).collect();
    rows.sort_by(|a, b| a.3.0.cmp(&b.3.0).then(b.0.total_cmp(&a.0)));
    println!("floors gained, error, times taken");
    for (gain, err, n, (class, what)) in rows { println!("{class:<6}{gain:>6.1} ±{err:<5.1}{n:>5}  {what}"); }
}

fn play(i: u32, ext: i32, party: u32, out: &mut Vec<Got>) {
    let seed = format!("picks{i}");
    let mut rng: Rand = stream(&seed, "bot");
    let mut run = Run::new(RunConfig::new("SIM", &seed, ext, Mode::Standard));
    let only = std::env::var("TT_CLASS").ok();
    let classes: Vec<_> = tt_core::model::CLASSES.into_iter().filter(|c| only.as_ref().is_none_or(|o| *o == format!("{c:?}"))).collect();
    for n in 0..party { run.add_player(n + 1, "Bot", classes[(i + n) as usize % classes.len()]); }
    let mut had: Vec<Vec<String>> = run.state_players().iter().map(own).collect();
    let mut got = vec![];
    for _ in 0..60_000 {
        if run.is_over() { break; }
        for n in 1..=party {
            if run.is_over() { break; }
            let cmd = bot::planner(&run, n, &mut rng);
            let _ = run.apply(n, cmd);
        }
        for (p, had) in run.state_players().iter().zip(&mut had) {
            let now = own(p);
            if now.len() == had.len() { continue; }
            let mut before = had.clone();
            for x in &now { if let Some(k) = before.iter().position(|y| y == x) { before.swap_remove(k); } else { got.push((format!("{:?}", p.class), x.clone(), run.summary().floors)); } }
            *had = now;
        }
    }
    let end = f64::from(run.summary().floors) + if run.victory() { 5.0 } else { 0.0 };
    out.extend(got.into_iter().map(|(class, what, height)| Got { class, what, height, end }));
}

fn own(p: &tt_core::model::Player) -> Vec<String> {
    let rarity = |c: &str| content().cards.get(c).map(|d| format!("{:?}", d.rarity)).unwrap_or_default();
    let relic = |r: &str| content().relics.get(r).map(|d| format!("{:?}", d.rarity)).unwrap_or_default();
    p.deck.iter().map(|c| format!("{} ({})", c.id, rarity(&c.id))).chain(p.relics.iter().map(|r| format!("relic {} ({})", r.id, relic(&r.id)))).collect()
}
