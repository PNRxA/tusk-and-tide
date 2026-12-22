//! What every duo card promises, done with the partner there, down, away or gone, and with a third hero looking on.
use crate::{combat::*, compendium::compendium, content::content, model::*, protocol::*, run::*, schema::*};

type Snap = (Vec<(String, i32)>, Vec<(String, i32)>, i32);

fn duos() -> Vec<&'static CardDef> { content().cards.values().filter(|c| c.duo.is_some()).collect() }
fn owner(c: &CardDef) -> Class { CLASSES.into_iter().find(|x| class_pool(*x) == c.pool).unwrap() }
fn combat(r: &mut Run) -> &mut Combat { match &mut r.room { Room::Combat(c) => c, x => panic!("no fight: {x:?}") } }
fn fighter(r: &mut Run, p: PlayerId) -> &mut Fighter { combat(r).fighters.iter_mut().find(|f| f.player == p).unwrap() }
fn hero(r: &mut Run, p: PlayerId) -> &mut Unit { let u = fighter(r, p).unit; combat(r).units.iter_mut().find(|x| x.id == u).unwrap() }
fn foes(r: &mut Run) -> Vec<&mut Unit> { combat(r).units.iter_mut().filter(|u| u.player.is_none()).collect() }
fn set(u: &mut Unit, id: &str, n: i32) { u.statuses.retain(|s| s.id != id); u.statuses.push(StatusInst { id: id.into(), n, fresh: false, hooks: vec![] }); }
fn give(r: &mut Run, p: PlayerId, id: &str, up: i32) -> CardUid { let c = r.new_card(id, up); let u = c.uid; let f = fighter(r, p); f.hand.push(c); f.energy = 9; u }
fn answer(r: &mut Run) {
    for p in r.players() {
        for _ in 0..20 { let Some(c) = r.view(p).me.choice else { break }; r.apply(p, Command::Choose { picks: (0..c.max as u32).collect() }).unwrap(); }
    }
}
/// Plays a card at the first enemy if it wants one, and picks as much as it lets you pick.
fn play_uid(r: &mut Run, p: PlayerId, card: CardUid) {
    fighter(r, p).energy = 9;
    let def = fighter(r, p).card(card).unwrap().id.clone();
    let first = foes(r)[0].id;
    let target = (content().cards[&def].targeting == Targeting::Enemy).then_some(first);
    r.apply(p, Command::PlayCard { card, target }).unwrap();
    answer(r);
}
fn play(r: &mut Run, p: PlayerId, id: &str, up: i32) { let c = give(r, p, id, up); play_uid(r, p, c); }

/// The owner of the card is player 1, the partner player 2, anybody else comes after. Bare heroes, patient enemies.
fn party(classes: &[Class]) -> Run {
    let mut r = Run::new(RunConfig::new("T", "duo", 0, Mode::Standard));
    for (i, c) in classes.iter().enumerate() { r.add_player(i as u32 + 1, "P", *c); }
    for p in &mut r.players { p.relics.clear(); p.potions.clear(); }
    let two = content().encounters.values().find(|e| e.act == 1 && e.tier == Tier::Easy && e.enemies.len() == 2).unwrap().id.clone();
    r.fight(Some(two));
    for u in &mut combat(&mut r).units { (u.hp, u.max_hp, u.block) = (5000, 5000, 0); u.statuses.clear(); }
    for f in &mut combat(&mut r).fighters { f.hand.clear(); }
    r
}
fn with(id: &str, party_of: usize) -> Run {
    let c = &content().cards[id];
    let mut v = vec![owner(c), c.duo.unwrap()];
    v.extend(CLASSES.into_iter().filter(|x| !v.contains(x)).take(party_of - 2).collect::<Vec<_>>());
    party(&v)
}
fn snap(r: &mut Run, p: PlayerId) -> Snap {
    let mut s: Vec<_> = hero(r, p).statuses.iter().map(|s| (s.id.clone(), s.n)).collect();
    s.sort();
    let h = fighter(r, p).hand.iter().map(|c| (c.id.clone(), c.up)).collect();
    (s, h, hero(r, p).block)
}
fn s(v: &[(&str, i32)]) -> Vec<(String, i32)> { let mut v: Vec<_> = v.iter().map(|(a, b)| (a.to_string(), *b)).collect(); v.sort(); v }
fn statuses(r: &mut Run, p: PlayerId) -> Vec<(String, i32)> { snap(r, p).0 }
fn hand(r: &mut Run, p: PlayerId) -> Vec<(String, i32)> { snap(r, p).1 }
fn lost(r: &mut Run) -> Vec<i32> { foes(r).iter().map(|u| 5000 - u.hp).collect() }
fn shinies(r: &mut Run, p: PlayerId, up: i32) -> usize { fighter(r, p).hand.iter().filter(|c| c.up == up && content().cards[&c.id].tags.iter().any(|t| t == "shiny")).count() }
fn next_turn(r: &mut Run) {
    let was = combat(r).turn;
    for f in &mut foes(r) { set(f, "weary", 99); }
    for p in r.players() { let _ = r.apply(p, Command::EndTurn { ready: true }); answer(r); }
    assert_eq!(combat(r).turn, was + 1, "the turn does not end");
}
/// Nobody but the owner notices.
fn others_untouched(r: &mut Run, who: &str) { for p in r.players() { if p > 1 { assert_eq!(snap(r, p), Snap::default(), "{who}: player {p}"); } } }
/// Base and upgraded, with two and with three heroes.
fn each(id: &str, f: impl Fn(&mut Run, bool, usize)) { for up in [false, true] { for n in [2, 3] { f(&mut with(id, n), up, n); } } }

/// The tests below follow these words. Whoever changes a card changes both.
#[test]
fn duo_cards_say_what_the_tests_check() {
    let strip = |s: &str| { let mut on = true; s.chars().filter(|c| match c { '[' => { on = false; false } ']' => { on = true; false } _ => on }).collect::<String>() };
    let said: Vec<String> = compendium().cards.iter().filter(|e| e.duo.is_some()).flat_map(|e| std::iter::once(&e.base).chain(&e.upgraded).map(|v| format!("{} [{}] {}", v.name, v.cost, strip(&v.text).replace('\n', " "))).collect::<Vec<_>>()).collect();
    let mut said = said; said.sort();
    let want: Vec<&str> = include_str!("duo_tests.txt").lines().collect();
    assert_eq!(said, want);
    assert_eq!(said.len(), 40);
}

#[test]
fn fish_supper() {
    each("duo_dino_seal", |r, up, _| {
        play(r, 1, "duo_dino_seal", up as i32);
        assert_eq!(statuses(r, 1), s(&[("fish_supper", 1)]));
        others_untouched(r, "Fish Supper");
        next_turn(r);
        let n = |r: &mut Run, p| hand(r, p).iter().filter(|c| c.0 == "herring").count();
        assert_eq!((n(r, 1), n(r, 2)), (1, 0));
        let fish = fighter(r, 1).hand.iter().find(|c| c.id == "herring").unwrap().uid;
        play_uid(r, 1, fish);
        assert_eq!(hero(r, 1).status("proud_parent"), 1);
        // a partner's fish feeds nobody here, and only the owner's Hatchlings grow
        play(r, 2, "herring", 0);
        assert_eq!((hero(r, 1).status("proud_parent"), hero(r, 2).status("proud_parent")), (1, 0));
        for (p, dealt) in [(1, 6), (2, 5)] {
            for f in foes(r) { (f.hp, f.block) = (5000, 0); f.statuses.clear(); }
            hero(r, p).statuses.retain(|s| s.id == "proud_parent");
            play(r, p, "compy_hatchling", 0);
            assert_eq!(lost(r)[0], dealt);
        }
    });
}

#[test]
fn cousins_on_board() {
    each("duo_dino_hyrax", |r, up, n| {
        set(hero(r, 1), "colony", 1); set(hero(r, 2), "colony", 4);
        play(r, 1, "duo_dino_hyrax", up as i32);
        let party = 2 + 5 + if n == 3 { 1 } else { 0 };
        assert_eq!(lost(r), [if up { 14 + 3 * party } else { 12 + 2 * party }, 0]);
        assert_eq!((statuses(r, 1), statuses(r, 2)), (s(&[("colony", 2)]), s(&[("colony", 5)])));
        if n == 3 { assert_eq!(statuses(r, 3), s(&[("colony", 1)])); }
    });
}

#[test]
fn throw_the_pterosaur() {
    each("duo_dino_ptero", |r, up, n| {
        set(hero(r, 2), "altitude", 3);
        play(r, 1, "duo_dino_ptero", up as i32);
        let k = if up { 3 } else { 2 };
        assert_eq!(lost(r), [if up { 15 } else { 12 } + 2 * (3 + k * n as i32), 0]);
        assert_eq!((statuses(r, 1), statuses(r, 2)), (s(&[("altitude", k)]), s(&[("altitude", 3 + k)])));
        if n == 3 { assert_eq!(statuses(r, 3), s(&[("altitude", k)])); }
    });
}

#[test]
fn race_you_down() {
    each("duo_dino_mammoth", |r, up, n| {
        set(hero(r, 1), "rumble", 4); set(hero(r, 2), "rumble", 5);
        play(r, 1, "duo_dino_mammoth", up as i32);
        let k = if up { 4 } else { 3 };
        assert_eq!((statuses(r, 1), statuses(r, 2)), (s(&[("fury", k - 1 + 4), ("rumble", 4 + k)]), s(&[("rumble", 5 + k)])));
        if n == 3 { assert_eq!(statuses(r, 3), s(&[("rumble", k)])); }
    });
}

#[test]
fn feeding_time() {
    each("duo_seal_dino", |r, up, n| {
        play(r, 1, "duo_seal_dino", up as i32);
        let k = 1 + up as i32;
        for p in 1..=n as u32 { assert_eq!(snap(r, p), (s(&[("might", k)]), vec![], 0), "player {p}"); }
        assert_eq!(fighter(r, 1).exhaust.iter().filter(|c| c.id == "herring").count() as i32, k);
        // "up to": keeping the fish gives nothing
        for p in 1..=n as u32 { hero(r, p).statuses.clear(); }
        let c = give(r, 1, "duo_seal_dino", up as i32);
        r.apply(1, Command::PlayCard { card: c, target: None }).unwrap();
        r.apply(1, Command::Choose { picks: vec![] }).unwrap();
        assert_eq!(snap(r, 1), (vec![], vec![("herring".into(), 0); k as usize], 0));
        others_untouched(r, "Feeding Time with nothing eaten");
    });
}

#[test]
fn the_smallest_squires() {
    each("duo_seal_hyrax", |r, up, _| {
        play(r, 1, "duo_seal_hyrax", up as i32);
        let k = if up { 2 } else { 0 };
        assert_eq!(hero(r, 1).status("colony"), k);
        for (i, tide) in ["flow", "undertow", "flow", "undertow"].into_iter().enumerate() {
            play(r, 1, tide, 0);
            assert_eq!((hero(r, 1).status("swell"), hero(r, 1).status("colony")), (i as i32 + 1, k + (i as i32 + 1) / 2));
        }
        others_untouched(r, "The Smallest Squires");
        play(r, 2, "flow", 0); play(r, 2, "undertow", 0);
        assert_eq!((hero(r, 1).status("colony"), hero(r, 2).status("colony")), (k + 2, 0), "somebody else's tides do not count");
    });
}

#[test]
fn herring_and_spoon() {
    each("duo_seal_ptero", |r, up, n| {
        play(r, 1, "duo_seal_ptero", up as i32);
        for p in 1..=n as u32 {
            assert_eq!((hand(r, p).len(), hand(r, p)[0].clone(), shinies(r, p, up as i32)), (2, ("herring".into(), up as i32), 1), "player {p}");
        }
    });
}

#[test]
fn avalanche_weather() {
    each("duo_seal_mammoth", |r, up, _| {
        play(r, 1, "duo_seal_mammoth", up as i32);
        let k = 1 + up as i32;
        assert_eq!(foes(r).iter().map(|f| f.status("chill")).collect::<Vec<_>>(), [k, k]);
        assert_eq!(statuses(r, 1), s(&[("avalanche_weather", 1), ("rumble", 2)]), "once for each enemy, its own Chill included");
        others_untouched(r, "Avalanche Weather");
        let mine = hero(r, 1).status("rumble");
        for f in foes(r) { f.statuses.clear(); }
        play(r, 2, "icy_glare", 0);
        assert_eq!((hero(r, 1).status("rumble"), hero(r, 2).status("rumble")), (mine, 0), "only the owner's Chill counts");
    });
}

#[test]
fn three_cousins_in_a_coat() {
    each("duo_hyrax_dino", |r, up, _| {
        let k = 2 + up as i32;
        play(r, 1, "duo_hyrax_dino", up as i32);
        assert_eq!(snap(r, 1), (s(&[("colony", k)]), vec![], 0));
        set(hero(r, 1), "colony", 3);
        play(r, 1, "duo_hyrax_dino", up as i32);
        assert_eq!(snap(r, 1), (vec![], vec![("tiny_tyrant".into(), up as i32)], 0));
        others_untouched(r, "Three Cousins in a Coat");
    });
}

#[test]
fn room_on_the_rock() {
    each("duo_hyrax_seal", |r, up, n| {
        set(hero(r, 2), "high_tide", 1);
        play(r, 1, "duo_hyrax_seal", up as i32);
        for p in 1..=n as u32 { assert_eq!(statuses(r, p), s(&[("low_tide", 1), ("swell", 1), ("bask", if up { 4 } else { 2 })]), "player {p}"); }
        assert_eq!(fighter(r, 1).exhaust.len(), 1);
    });
}

#[test]
fn air_cousins() {
    each("duo_hyrax_ptero", |r, up, n| {
        set(hero(r, 1), "colony", 2); set(hero(r, 1), "altitude", 1); set(hero(r, 2), "altitude", 4); set(hero(r, 2), "colony", 7);
        if n == 3 { set(hero(r, 3), "altitude", 2); set(hero(r, 3), "colony", 1); }
        let before: Vec<Snap> = (2..=n as u32).map(|p| snap(r, p)).collect();
        play(r, 1, "duo_hyrax_ptero", up as i32);
        let k = 1 + up as i32;
        // everybody's Colony, everybody's Altitude
        assert_eq!(lost(r).iter().sum::<i32>(), (3 + up as i32) * (2 + k + 7 + 5 + if n == 3 { 3 } else { 0 }));
        assert_eq!(statuses(r, 1), s(&[("colony", 2 + k), ("altitude", 1)]));
        assert_eq!((2..=n as u32).map(|p| snap(r, p)).collect::<Vec<_>>(), before);
    });
}

#[test]
fn everybody_jump() {
    each("duo_hyrax_mammoth", |r, up, _| {
        play(r, 1, "duo_hyrax_mammoth", up as i32);
        assert_eq!(statuses(r, 1), s(&[("everybody_jump", 1), ("colony", if up { 3 } else { 1 })]));
        set(hero(r, 1), "colony", 5); set(hero(r, 2), "colony", 6);
        next_turn(r);
        assert_eq!(hero(r, 1).status("rumble"), 2, "half of 5, rounded down");
        for p in r.players() { if p > 1 { assert_eq!(hero(r, p).status("rumble"), 0); } }
    });
}

#[test]
fn drop_the_dinosaur() {
    each("duo_ptero_dino", |r, up, n| {
        set(hero(r, 1), "altitude", 4); set(hero(r, 2), "altitude", 3);
        play(r, 1, "duo_ptero_dino", up as i32);
        let hit = if up { 14 } else { 10 } + 12;
        assert_eq!(lost(r), [hit, hit]);
        let k = 3 + up as i32;
        assert_eq!((statuses(r, 1), statuses(r, 2)), (s(&[("fury", k)]), s(&[("altitude", 3), ("fury", k)])));
        if n == 3 { assert_eq!(statuses(r, 3), s(&[("fury", k)])); }
    });
}

#[test]
fn fair_exchange() {
    each("duo_ptero_seal", |r, up, _| {
        play(r, 1, "duo_ptero_seal", up as i32);
        assert_eq!((hand(r, 1).len(), shinies(r, 1, 0)), if up { (3, 3) } else { (1, 1) });
        fighter(r, 1).hand.clear();
        play(r, 1, "shiny_button", 0);
        assert_eq!(hand(r, 1), [("herring".into(), 0)]);
        others_untouched(r, "Fair Exchange");
        play(r, 2, "shiny_button", 0);
        assert_eq!((hand(r, 1).len(), hand(r, 2).len()), (1, 0), "only the owner trades");
    });
}

#[test]
fn satchel_full_of_cousins() {
    each("duo_ptero_hyrax", |r, up, _| {
        play(r, 1, "duo_ptero_hyrax", up as i32);
        let k = if up { 3 } else { 1 };
        let toss = content().cards.values().find(|c| c.pool == Pool::Ptero && matches!(c.effects.first(), Some(Effect::Discard { pick: Pick::Choose(1), .. }))).unwrap().id.clone();
        for i in 1..=4 {
            fighter(r, 1).hand.clear();
            give(r, 1, "peck", 0);
            play(r, 1, &toss, 0);
            assert_eq!(hero(r, 1).status("colony"), k + i / 2, "after {i} discards");
        }
        others_untouched(r, "Satchel Full of Cousins");
        // the end of the turn is not an effect
        fighter(r, 1).hand.clear();
        for _ in 0..4 { give(r, 1, "peck", 0); }
        next_turn(r);
        assert_eq!(hero(r, 1).status("colony"), k + 2);
    });
}

#[test]
fn shout_from_the_top() {
    each("duo_ptero_mammoth", |r, up, _| {
        play(r, 1, "duo_ptero_mammoth", up as i32);
        assert_eq!(snap(r, 1), (s(&[("rumble", if up { 4 } else { 2 })]), vec![], if up { 9 } else { 6 }));
        // not the first Skill of the turn any more, so nothing climbs by itself; Altitude helps the Block first
        hero(r, 1).statuses.clear(); hero(r, 1).block = 0;
        set(hero(r, 1), "altitude", 5);
        play(r, 1, "duo_ptero_mammoth", up as i32);
        assert_eq!(snap(r, 1), (s(&[("rumble", 5 + if up { 4 } else { 2 })]), vec![], 5 + if up { 9 } else { 6 }));
        others_untouched(r, "Shout from the Top");
    });
}

#[test]
fn a_dive_as_the_first_skill_loses_all_altitude() {
    for up in [0, 1] {
        let mut r = with("duo_ptero_mammoth", 2);
        set(hero(&mut r, 1), "altitude", 5);
        play(&mut r, 1, "duo_ptero_mammoth", up);
        assert_eq!((hero(&mut r, 1).status("altitude"), hero(&mut r, 1).status("rumble")), (0, 5 + 2 + 2 * up));
    }
}

#[test]
fn kept_warm() {
    each("duo_mammoth_dino", |r, up, _| {
        play(r, 1, "duo_mammoth_dino", up as i32);
        let eggs: &[(&str, i32)] = if up { &[("raptor_egg", 0), ("trike_egg", 0)] } else { &[("raptor_egg", 0)] };
        assert_eq!(snap(r, 1), (s(&[("wool", 3 + up as i32)]), s(eggs), 0));
        others_untouched(r, "Kept Warm");
    });
}

#[test]
fn skating_briefly() {
    each("duo_mammoth_seal", |r, up, _| {
        play(r, 1, "duo_mammoth_seal", up as i32);
        assert_eq!(statuses(r, 1), s(&[("skating_briefly", 2 + up as i32), ("rumble", if up { 4 } else { 2 })]));
        others_untouched(r, "Skating, Briefly");
        set(hero(r, 2), "rumble", 11); set(hero(r, 1), "rumble", 11);
        play(r, 2, "loose_snow", 0);
        assert!(foes(r).iter().all(|f| f.status("chill") == 0), "somebody else's avalanche");
        play(r, 1, "loose_snow", 0);
        assert!(foes(r).iter().all(|f| f.status("chill") == 2 + up as i32));
        assert_eq!(hero(r, 1).status("rumble"), 0);
    });
}

#[test]
fn room_for_a_thousand() {
    each("duo_mammoth_hyrax", |r, up, n| {
        set(hero(r, 2), "colony", 4);
        play(r, 1, "duo_mammoth_hyrax", up as i32);
        assert_eq!(snap(r, 1), (s(&[("colony", 1), ("wool", 1 + 1 + 5 + if n == 3 { 1 } else { 0 })]), vec![], if up { 5 } else { 0 }));
        assert_eq!(snap(r, 2), (s(&[("colony", 5)]), vec![], 0));
        if n == 3 { assert_eq!(snap(r, 3), (s(&[("colony", 1)]), vec![], 0)); }
    });
}

#[test]
fn lost_property() {
    each("duo_mammoth_ptero", |r, up, _| {
        play(r, 1, "duo_mammoth_ptero", up as i32);
        play(r, 1, "trunk_swat", 0);
        assert_eq!(shinies(r, 1, 0), 0);
        play(r, 1, "heavy_step", 0);
        assert_eq!((hand(r, 1).len(), shinies(r, 1, 0)), (1, 1));
        others_untouched(r, "Lost Property");
        play(r, 2, "heavy_step", 0);
        assert_eq!((hand(r, 1).len(), hand(r, 2).len()), (1, 0));
    });
}

/// Standing effects held twice say and do twice as much.
#[test]
fn two_of_a_duo_power_add_up() {
    let mut r = with("duo_hyrax_mammoth", 2);
    for _ in 0..2 { play(&mut r, 1, "duo_hyrax_mammoth", 0); }
    set(hero(&mut r, 1), "colony", 4);
    let RoomView::Combat { combat: c } = r.view(1).room else { panic!() };
    let said = format!("{:?}", c);
    assert!(said.contains("half your Colony, 2 times."), "{said}");
    next_turn(&mut r);
    assert_eq!(hero(&mut r, 1).status("rumble"), 4);
}

/// Down: gets nothing and counts for nothing. Away: treated like anybody else. Gone: as if never there.
#[test]
fn duo_cards_work_without_the_partner() {
    for c in duos() {
        for up in [0, 1] {
            for state in ["down", "away", "gone"] {
                let mut r = with(&c.id, 2);
                let what = format!("{} {up}, partner {state}", c.id);
                for id in ["colony", "altitude", "rumble"] { set(hero(&mut r, 1), id, 2); set(hero(&mut r, 2), id, 5); }
                match state {
                    "down" => { let u = hero(&mut r, 2); (u.hp, u.alive, u.block) = (0, false, 0); u.statuses.clear(); }
                    "away" => { r.set_connected(2, false); }
                    _ => { r.remove_player(2); }
                }
                let seen = if state == "gone" { None } else { Some(snap(&mut r, 2)) };
                play(&mut r, 1, &c.id, up);
                assert!(!fighter(&mut r, 1).busy(), "{what}: a choice is stuck");
                if state == "down" { assert_eq!(Some(snap(&mut r, 2)), seen, "{what}: the fallen gain nothing"); }
                // with the living 2 (+1) of each only
                let hit = match c.id.as_str() { "duo_dino_hyrax" => Some([12 + 2 * 3, 14 + 3 * 3]), "duo_dino_ptero" => Some([12 + 2 * 4, 15 + 2 * 5]), "duo_hyrax_ptero" => Some([3 * 5, 4 * 6]), _ => None };
                if let Some(hit) = hit && state != "away" { assert_eq!(lost(&mut r).iter().sum::<i32>(), hit[up as usize], "{what}"); }
                if state == "away" {
                    let gets = match c.id.as_str() { "duo_dino_hyrax" | "duo_mammoth_hyrax" => ("colony", 6), "duo_dino_ptero" => ("altitude", 7 + up), "duo_dino_mammoth" => ("rumble", 8 + up), "duo_seal_dino" => ("might", 1 + up), "duo_hyrax_seal" => ("bask", 2 + 2 * up), "duo_ptero_dino" => ("fury", 3 + up), _ => ("colony", 5) };
                    assert_eq!(hero(&mut r, 2).status(gets.0), gets.1, "{what}: {}", gets.0);
                    if c.id == "duo_seal_ptero" { assert_eq!(hand(&mut r, 2).len(), 2, "{what}"); }
                }
                for _ in 0..3 { next_turn(&mut r); assert!(!fighter(&mut r, 1).busy(), "{what}"); }
                if state == "away" { r.set_connected(2, true); answer(&mut r); next_turn(&mut r); }
            }
        }
    }
}

/// The one duo card that asks something: whoever leaves in the middle of it holds nobody up.
#[test]
fn feeding_time_does_not_wait_for_somebody_who_left() {
    for up in [0, 1] {
        for leave in [false, true] {
            let mut r = with("duo_seal_dino", 2);
            let c = give(&mut r, 1, "duo_seal_dino", up);
            r.apply(1, Command::PlayCard { card: c, target: None }).unwrap();
            assert!(r.view(1).me.choice.is_some());
            if leave { r.remove_player(1); } else { r.set_connected(1, false); assert!(!fighter(&mut r, 1).busy()); }
            let was = combat(&mut r).turn;
            r.apply(2, Command::EndTurn { ready: true }).unwrap();
            assert_eq!(combat(&mut r).turn, was + 1);
        }
    }
}

/// Discovering a card of one's own hero follows the same rule as rewards.
#[test]
fn duo_cards_are_discovered_only_with_the_partner() {
    for (me, id) in [(Class::Ptero, "theres_a_chart"), (Class::Hyrax, "knows_a_guy")] {
        for team in CLASSES.iter().map(|b| vec![me, *b]).chain([vec![me]]) {
            let Some(Effect::Discover { pool, kind, .. }) = content().cards[id].effects.first() else { panic!("{id} no longer discovers") };
            let mut r = party(&team);
            let want: std::collections::BTreeSet<Id> = duos().into_iter().filter(|c| c.pool == *pool && kind.is_none_or(|k| c.kind == k) && team[1..].contains(&c.duo.unwrap())).map(|c| c.id.clone()).collect();
            let mut seen = std::collections::BTreeSet::new();
            for _ in 0..200 {
                fighter(&mut r, 1).hand.clear();
                let c = give(&mut r, 1, id, 0);
                fighter(&mut r, 1).played = 0;
                r.apply(1, Command::PlayCard { card: c, target: None }).unwrap();
                seen.extend(fighter(&mut r, 1).pending.as_ref().unwrap().ask.options.iter().map(|c| c.id.clone()).filter(|c| c.starts_with("duo_")));
                answer(&mut r);
            }
            assert_eq!(seen, want, "{id} in {team:?}");
        }
    }
}

/// Rewards: a duo card turns up exactly when the hero it names is a companion.
#[test]
fn duo_cards_are_offered_only_with_the_partner() {
    let teams: Vec<Vec<Class>> = CLASSES.iter().flat_map(|a| {
        std::iter::once(vec![*a]).chain(CLASSES.iter().map(|b| vec![*a, *b])).chain([vec![*a, CLASSES[(*a as usize + 1) % 5], CLASSES[(*a as usize + 2) % 5]]]).collect::<Vec<_>>()
    }).collect();
    for team in teams {
        let mut r = Run::new(RunConfig::new("T", &format!("{team:?}"), 0, Mode::Standard));
        for (i, c) in team.iter().enumerate() { r.add_player(i as u32 + 1, "P", *c); }
        let want: std::collections::BTreeSet<Id> = duos().into_iter().filter(|c| owner(c) == team[0] && team[1..].contains(&c.duo.unwrap())).map(|c| c.id.clone()).collect();
        let mut seen = std::collections::BTreeSet::new();
        for _ in 0..400 { seen.extend(r.roll_cards(1, None, Some(Rarity::Uncommon), false, 0).into_iter().map(|c| c.id).filter(|c| c.starts_with("duo_"))); }
        assert_eq!(seen, want, "rewards of {team:?}");
        // companions who leave take their duo cards along
        for i in 2..=team.len() as u32 { r.remove_player(i); }
        for _ in 0..60 { assert!(r.roll_cards(1, None, Some(Rarity::Uncommon), false, 0).iter().all(|c| !c.id.starts_with("duo_")), "{team:?}"); }
    }
}
