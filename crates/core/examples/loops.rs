//! Evolves decks that play as many cards in one turn as possible, to find endless combos.
//! `cargo run --release -p tt-core --example loops -- [deck size] [relics] [rounds]`; TT_CLASS for one hero, TT_PARTNER=Seal with co-op cards and that duo card
use rand::Rng;
use tt_core::{bot, content::content, model::{CLASSES, class_pool, stream}, schema::*};

/// The rules stop a turn here anyway.
const CAP: usize = tt_core::tune::MAX_PLAYS as usize;

fn main() {
    let arg = |i: usize, d: usize| std::env::args().nth(i).and_then(|x| x.parse().ok()).unwrap_or(d);
    let (size, relics, rounds) = (arg(1, 14), arg(2, 3), arg(3, 3000));
    let db = content();
    let partner = std::env::var("TT_PARTNER").ok().and_then(|p| CLASSES.into_iter().find(|c| p == format!("{c:?}")));
    std::thread::scope(|s| for class in CLASSES.into_iter().filter(|c| std::env::var("TT_CLASS").map_or(true, |o| o == format!("{c:?}"))) { s.spawn(move || {
        let own_pool = class_pool(class);
        let ok = |p: Pool| p == own_pool || p == Pool::Neutral;
        let cards: Vec<&Id> = db.cards.values().filter(|c| ok(c.pool) && c.rarity != Rarity::Special && if c.duo.is_some() { c.duo == partner } else { partner.is_some() || !c.coop_only }).map(|c| &c.id).collect();
        let shiny: Vec<&Id> = db.relics.values().filter(|r| ok(r.pool) && r.rarity != Rarity::Starter).map(|r| &r.id).collect();
        for lap in 0..4 {
            let mut rng = stream(&format!("{class:?}{lap}"), "evolve");
            let mut deck: Vec<Id> = (0..size).map(|_| cards[rng.random_range(0..cards.len())].clone()).collect();
            let mut own: Vec<Id> = (0..relics).map(|_| shiny[rng.random_range(0..shiny.len())].clone()).collect();
            let mut top: Vec<Id> = vec![];
            for _ in 0..rounds {
                let (mut d, mut o) = (deck.clone(), own.clone());
                for _ in 0..rng.random_range(1..3) { let i = rng.random_range(0..size); d[i] = cards[rng.random_range(0..cards.len())].clone(); }
                if relics > 0 && rng.random_range(0..3) == 0 { let i = rng.random_range(0..relics); o[i] = shiny[rng.random_range(0..shiny.len())].clone(); }
                if d.iter().any(|x| d.iter().filter(|y| *y == x).count() > 3) || o.iter().any(|x| o.iter().filter(|y| *y == x).count() > 1) { continue; }
                let n = bot::longest_turn(class, partner, &d, &o, CAP, 3);
                if n.len() >= top.len() { (top, deck, own) = (n, d, o); }
                if top.len() >= CAP { break; }
            }
            deck.sort(); own.sort();
            let mut plays: std::collections::BTreeMap<&Id, usize> = Default::default();
            for x in &top { *plays.entry(x).or_default() += 1; }
            println!("{class:?} {lap}: {} cards in a turn\n   {}\n   {}\n   played {plays:?}", top.len(), deck.join(" "), own.join(" "));
        }
    }); });
}
