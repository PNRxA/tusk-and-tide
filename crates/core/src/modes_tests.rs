//! Modes, modifiers, tolls, loadouts, councils and stories, with a small world of their own.
use crate::{combat::{Combat, Unit}, content::{Content, content}, model::*, modes::*, protocol::*, run::*, schema::*};
use std::sync::OnceLock;

const EVENTS: &str = r#"[
    (id: "hello", name: "x", acts: [0], art: "x", pages: []),
    (id: "plain", name: "x", art: "x", pages: [(id: "a", text: "common", options: [(label: "ok", hint: "", result: "fine")])]),
    (id: "vote", name: "x", acts: [2], art: "x", council: Vote(consolation: [Gold(5)], outvoted: "Outvoted."), pages: [(id: "a", text: "well?", options: [
        (label: "a", hint: "", effects: [Gold(100)], result: "Rich."), (label: "b", hint: "", effects: [MaxHp(10)], result: "Well fed.")])]),
    (id: "secret", name: "x", acts: [2], art: "x", council: Secret(outcomes: [
        (when: [All(0)], text: "All shared.", everyone: [Gold(50)]),
        (when: [Exactly(1, 1)], text: "One was greedy.", choosers: [(1, [Gold(80)]), (0, [Gold(1)])]),
        (text: "Too greedy.")]), pages: [(id: "a", text: "well?", options: [(label: "share", hint: "", result: ""), (label: "take", hint: "", effects: [Gold(2)], result: "")])]),
    (id: "workbench", name: "x", acts: [2], art: "x", council: Vote(consolation: [Gold(5)], outvoted: "Outvoted."), pages: [(id: "a", text: "well?", options: [
        (label: "a", hint: "", effects: [UpgradeCards(1), Gold(7)], result: "x"), (label: "b", hint: "", effects: [RemoveCards(1), Gold(7)], result: "x"),
        (label: "c", hint: "", effects: [TransformCards(1), Gold(7)], result: "x"), (label: "d", hint: "", effects: [DuplicateCard, Gold(7)], result: "x")])]),
    (id: "d1", name: "x", story: (Dino, 1), art: "x", pages: [(id: "a", text: "one", options: [(label: "go", hint: "", effects: [Flag("kind"), Page("b")], result: "")]), (id: "b", text: "more", options: [(label: "bye", hint: "", result: "gone")])]),
    (id: "d2", name: "x", story: (Dino, 2), art: "x", pages: [(id: "a", text: "two", if_flag: [("kind", "She remembers you."), ("rude", "No.")], options: [(label: "bye", hint: "", result: "gone")])]),
    (id: "d3", name: "x", story: (Dino, 3), acts: [3], art: "x", pages: [(id: "a", text: "three", options: [(label: "bye", hint: "", result: "gone")])]),
    (id: "d4", name: "x", story: (Dino, 4), art: "x", pages: [(id: "a", text: "four", options: [(label: "bye", hint: "", effects: [Relic("keepsake")], result: "gone")])]),
]"#;
const RELICS: &str = r#"[
    (id: "amber_heart", name: "x", pool: Dino, rarity: Starter, text: "x", flavor: "x", icon: "x"), (id: "other", name: "x", pool: Dino, rarity: Starter, text: "x", flavor: "x", icon: "x"), (id: "keepsake", name: "x", pool: Dino, rarity: Starter, text: "x", flavor: "x", icon: "x"),
    (id: "crown", name: "x", pool: Neutral, rarity: Boss, text: "x", flavor: "x", icon: "x"), (id: "ring", name: "x", pool: Neutral, rarity: Common, text: "x", flavor: "x", icon: "x"),
]"#;
const CARDS: &str = r#"[
    (id: "bite", name: "Bite", pool: Dino, kind: Attack, rarity: Starter, cost: E(1), targeting: Enemy, effects: [Damage(amount: N(6))], upgrade: (effects: [Damage(amount: N(9))]), art: (motif: "x")),
    (id: "big", name: "Big", pool: Dino, kind: Attack, rarity: Common, cost: E(3), targeting: Enemy, effects: [Damage(amount: N(6))], upgrade: (effects: [Damage(amount: N(9))]), art: (motif: "x")),
    (id: "free", name: "Free", pool: Dino, kind: Attack, rarity: Rare, cost: E(0), targeting: Enemy, effects: [Damage(amount: N(6))], upgrade: (effects: [Damage(amount: N(9))]), art: (motif: "x")),
    (id: "duo_dino_seal", name: "Duo", pool: Dino, kind: Skill, rarity: Uncommon, cost: E(1), duo: Seal, tags: ["duo"], effects: [Block(amount: N(6))], art: (motif: "x")),
    (id: "sulk", name: "Sulk", pool: Curse, kind: Curse, rarity: Special, cost: None, effects: [], art: (motif: "x")),
]"#;
const LOADOUTS: &str = r#"[
    (id: "dino_classic", class: Dino, name: "x", text: "x", deck: [("bite", 10)], relic: "amber_heart"),
    (id: "dino_odd", class: Dino, name: "x", text: "x", deck: [("bite", 5), ("big", 1)], relic: "other", hp: -10, bond: 2),
    (id: "seal_classic", class: Seal, name: "x", text: "x", deck: [("bite", 10)], relic: "amber_heart"),
]"#;
const MODIFIERS: &str = r#"[
    (id: "tough", name: "Tough", text: "x", feel: Harder, score_pct: 10, icon: "x", rules: [EnemyHpPct(50), EnemyDamagePct(50, Boss)]),
    (id: "pairs", name: "Pairs", text: "x", feel: Harder, score_pct: 30, group: "bosses", icon: "x", rules: [SecondBoss]),
    (id: "kind_bosses", name: "Kind", text: "x", feel: Easier, score_pct: -200, group: "bosses", icon: "x", rules: [EnemyHpPct(-20, Boss)]),
    (id: "purse", name: "Purse", text: "x", feel: Strange, icon: "x", party_only: true, rules: [SharedPurse]),
    (id: "one", name: "One", text: "x", feel: Strange, icon: "x", rules: [Hero(EveryCardCosts(1))]),
    (id: "commons", name: "Commons", text: "x", feel: Strange, icon: "x", rules: [CardRarity(Common), CardsUpgraded]),
    (id: "thin", name: "Thin", text: "x", feel: Harder, icon: "x", rules: [EachFloor([MaxHp(-1)])]),
    (id: "shut", name: "Shut", text: "x", feel: Harder, icon: "x", rules: [Swap(shop, event), NoRemoval]),
    (id: "start", name: "Start", text: "x", feel: Harder, icon: "x", rules: [HeroStart("weary", 2), EnemyStart("thorns", 3), Restless(2, 5)]),
    (id: "toll_a", name: "A", text: "x", feel: Harder, score_pct: 10, toll: true, max: 0, icon: "x", rules: [EnemyHpPct(10)]),
    (id: "toll_b", name: "B", text: "x", feel: Harder, score_pct: 10, toll: true, max: 0, icon: "x", rules: [Start([MaxHp(-5)])]),
    (id: "toll_c", name: "C", text: "x", feel: Harder, score_pct: 10, toll: true, max: 0, icon: "x", rules: [EnemyDamagePct(10)]),
    (id: "toll_once", name: "D", text: "x", feel: Harder, score_pct: 10, toll: true, icon: "x", rules: [NoRemoval]),
]"#;
const STORIES: &str = r#"[ (id: "dino", class: Dino, name: "Hers", title: "The First", keepsake: "keepsake", chapters: [(name: "1", summary: ""), (name: "2", summary: ""), (name: "3", summary: ""), (name: "4", summary: ""), (name: "It Hatches", summary: "")],
    ending: [(text: "The end.", if_flag: [("kind", "You were kind.")])]) ]"#;

fn world() -> &'static Content {
    static W: OnceLock<Content> = OnceLock::new();
    W.get_or_init(|| {
        let mut fights = String::from("[");
        for (act, regions) in [(1, ["fernwild", "saltmarsh"]), (2, ["frostbite", "trench"]), (3, ["emberpeak", "boneyard"]), (4, ["long_night", "hollow_star"])] {
            for region in regions { for tier in ["Easy", "Normal", "Elite", "Boss"] { for n in [1, 2] {
                fights += &format!("(id: \"{region}_{tier}_{n}\", name: \"x\", act: {act}, tier: {tier}, region: \"{region}\", enemies: [\"dummy\"]),");
            } } }
        }
        fights += "]";
        let enemies = r#"[ (id: "dummy", name: "Dummy", hp: (100, 100), moves: [(id: "hit", name: "Hit", intent: Attack, effects: [Damage(amount: N(10), times: N(2))])], ai: Cycle(["hit"]), lore: "x") ]"#;
        let (c, e) = Content::parse_files(&[("cards/x", CARDS), ("statuses/core", include_str!("../content/statuses/core.ron")), ("enemies/x", enemies), ("relics/x", RELICS), ("encounters/x", &fights), ("events/x", EVENTS),
            ("loadouts.ron", LOADOUTS), ("modifiers.ron", MODIFIERS), ("stories.ron", STORIES)]);
        assert!(e.is_empty(), "{e:?}");
        c
    })
}

fn mods(v: &[&str]) -> Vec<Id> { v.iter().map(|x| x.to_string()).collect() }
fn run(mode: Mode, m: &[&str], party: u32) -> Run {
    let mut r = Run::with_content(RunConfig { modifiers: mods(m), ..RunConfig::new("T", "s", 0, mode) }, world());
    for i in 1..=party { r.add_player(i, "x", Class::Dino); }
    r
}
/// Everybody in the room of an event, their own chapters included.
fn at(r: &mut Run, event: &str) {
    r.room = Room::Event(event.into());
    r.floor = r.floor.max(1);
    r.decided = None;
    for p in r.players() { r.p(p).unwrap().here = Here::default(); r.welcome(p); }
}
fn option(r: &mut Run, p: PlayerId, i: u32) -> Vec<GameEvent> { r.apply(p, Command::PickEventOption { index: i }).unwrap() }
fn golds(r: &Run) -> Vec<i32> { r.state_players().iter().map(|p| p.gold).collect() }
fn event_view(r: &Run, p: PlayerId) -> (String, String, bool, Option<CouncilView>) { let RoomView::Event { id, text, done, council, .. } = r.view(p).room else { panic!("no event") }; (id, text, done, council) }
fn combat(r: &Run) -> &Combat { let Room::Combat(c) = &r.room else { panic!("no fight") }; c }
fn foe(r: &Run) -> &Unit { combat(r).units.iter().find(|u| u.player.is_none()).unwrap() }
fn after_the_last_boss(m: &[&str], party: u32) -> Run {
    let mut r = run(Mode::Endless, m, party);
    r.act = 4;
    r.region = "long_night".into();
    r.crossroads();
    r
}

// ---------------------------------------------------------------- weeks and modes

#[test]
fn weeks_follow_iso_8601() {
    let day = |s: &str| { let v: Vec<i64> = s.split('-').map(|x| x.parse().unwrap()).collect(); let (y, m) = if v[1] <= 2 { (v[0] - 1, v[1] + 9) } else { (v[0], v[1] - 3) }; y * 365 + y / 4 - y / 100 + y / 400 + (m * 153 + 2) / 5 + v[2] - 1 - 719_468 };
    for (d, w) in [("1970-01-01", "1970-W01"), ("2026-12-22", "2026-W52"), ("2026-12-31", "2026-W53"), ("2027-01-03", "2026-W53"), ("2027-01-04", "2027-W01"), ("2024-12-30", "2025-W01"), ("2021-01-03", "2020-W53"), ("2000-02-29", "2000-W09")] { assert_eq!(week_of(day(d)), w, "{d}"); }
    assert_eq!(week_start("2026-W52"), Some(day("2026-12-21")));
    for bad in ["", "2026", "2026-W54", "2025-W53", "2026-W1", "2026-W00", "26-W10", "+2026-W10", "2026-W+1", "9999999999999999999-W01"] { assert_eq!(week_start(bad), None, "{bad}"); }
    for d in (0..40_000).step_by(3) { let s = week_start(&week_of(d)).unwrap(); assert!((s..s + 7).contains(&d)); }
}

#[test]
fn a_week_has_its_own_rules() {
    let db = content();
    let mut seen = std::collections::BTreeSet::new();
    for d in 0..200 {
        let cfg = RunConfig { extinction: 15, modifiers: mods(&["heirloom"]), endless: true, ..RunConfig::new("T", &weekly_seed(&week_of(20_000 + d * 7)), 0, Mode::Weekly) }.settle(db);
        assert_eq!(cfg.modifiers.len(), 3);
        assert_eq!(legal(db, &cfg.modifiers), cfg.modifiers);
        for f in [Feel::Harder, Feel::Strange] { assert!(cfg.modifiers.iter().any(|m| db.modifiers[m].feel == f)); }
        assert!((0..=5).contains(&cfg.extinction) && !cfg.endless);
        assert_eq!(cfg.clone().settle(db).modifiers, cfg.modifiers);
        seen.extend(cfg.modifiers);
    }
    assert!(seen.len() > 25, "{seen:?}");
    let daily = RunConfig { extinction: 9, ..RunConfig::new("T", "DAILY-2026-12-22", 0, Mode::Daily) }.settle(db);
    assert_eq!((daily.extinction, daily.modifiers.len()), (0, 3));
    assert!(RunConfig { modifiers: mods(&["big_game"]), endless: true, ..RunConfig::new("T", "s", 3, Mode::Standard) }.settle(db).modifiers.is_empty());
}

#[test]
fn custom_rules_are_cleaned_and_scored() {
    let db = world();
    let cfg = RunConfig { modifiers: mods(&["tough", "pairs", "kind_bosses", "tough", "toll_a", "nonsense"]), endless: true, ..RunConfig::new("T", "s", 99, Mode::Custom) }.settle(db);
    assert_eq!((cfg.modifiers.clone(), cfg.extinction, cfg.endless), (mods(&["tough", "pairs"]), 15, true));
    assert_eq!(score_pct(db, &cfg.modifiers), 140);
    assert_eq!(score_pct(db, &mods(&["kind_bosses"])), 10, "never less than a tenth");
    let mut r = run(Mode::Custom, &["tough"], 1);
    r.floor = 20;
    let s = r.summary();
    assert_eq!((s.score, s.bond_score, s.score_pct), (110, 100, 110));
    let mut r = run(Mode::Custom, &["kind_bosses"], 1);
    r.floor = 20;
    assert_eq!((r.summary().score, r.summary().bond_score), (10, 10));
}

// ---------------------------------------------------------------- rules

#[test]
fn rules_do_what_they_say() {
    let mut plain = run(Mode::Custom, &[], 1);
    plain.fight(Some("fernwild_Normal_1".into()));
    assert_eq!(foe(&plain).max_hp, 100);
    let mut r = run(Mode::Custom, &["tough", "start", "one"], 1);
    r.fight(Some("fernwild_Normal_1".into()));
    assert_eq!(foe(&r).max_hp, 150);
    assert_eq!(foe(&r).status("thorns"), 3);
    assert_eq!(combat(&r).units.iter().find(|u| u.player.is_some()).unwrap().status("weary"), 2);
    let hp = r.pr(1).unwrap().hp;
    let RoomView::Combat { combat: v } = r.view(1).room else { panic!() };
    assert!(v.hand.iter().all(|c| c.cost == 1));
    r.apply(1, Command::EndTurn { ready: true }).unwrap();
    assert_eq!(hp - r.view(1).players[0].hp, 20, "no boss: attacks as usual, and calm on turn 1");
    assert_eq!(foe(&r).status("might"), 5, "turn 2");
    r.apply(1, Command::EndTurn { ready: true }).unwrap();
    assert_eq!(foe(&r).status("might"), 10);
    let mut r = run(Mode::Custom, &["tough"], 1);
    r.fight(Some("fernwild_Boss_1".into()));
    r.apply(1, Command::EndTurn { ready: true }).unwrap();
    assert_eq!(r.pr(1).unwrap().max_hp - r.view(1).players[0].hp, 30, "bosses hit half as hard again");
}

#[test]
fn one_price_for_dear_and_free_cards() {
    let mut r = run(Mode::Custom, &["one"], 1);
    r.fight(Some("fernwild_Normal_1".into()));
    let cards: Vec<Card> = ["big", "free", "bite"].iter().map(|c| r.new_card(c, 0)).collect();
    if let Room::Combat(c) = &mut r.room { c.fighters[0].hand = cards; }
    let RoomView::Combat { combat: v } = r.view(1).room else { panic!() };
    assert_eq!(v.hand.iter().map(|c| c.cost).collect::<Vec<_>>(), [1, 1, 1]);
}

#[test]
fn found_cards_follow_the_rules() {
    let mut r = run(Mode::Custom, &["commons"], 1);
    for _ in 0..10 { let c = r.roll_cards(1, None, None, false, 0); assert!(c[0].id == "big" && c.iter().all(|c| c.up == 1), "{c:?}"); }
    let mut r = run(Mode::Custom, &["thin", "shut"], 1);
    assert!(r.map.nodes.iter().all(|n| n.kind != NodeKind::Shop));
    let max = r.pr(1).unwrap().max_hp;
    r.room = Room::Map;
    let node = r.map.options()[0];
    r.apply(1, Command::VoteNode { node }).unwrap();
    assert_eq!(r.pr(1).unwrap().max_hp, max - 1);
    r.room = Room::Shop;
    assert_eq!(r.apply(1, Command::BuyRemoval).unwrap_err().code, "not_allowed");
}

#[test]
fn bosses_in_pairs() {
    let r = run(Mode::Custom, &["pairs"], 1);
    assert!(r.encore.is_some() && r.encore.as_ref() != Some(&r.boss));
    assert!(run(Mode::Custom, &[], 1).encore.is_none());
}

#[test]
fn one_purse_for_everybody() {
    let mut r = run(Mode::Custom, &["purse"], 1);
    let one = r.pr(1).unwrap().gold;
    r.add_player(2, "x", Class::Dino);
    assert_eq!(golds(&r), [2 * one; 2], "everybody brings their own");
    at(&mut r, "vote");
    option(&mut r, 1, 0);
    option(&mut r, 2, 0);
    assert_eq!(golds(&r), [2 * one + 200; 2], "both were paid");
    r.gold(1, -9999);
    r.finish_call();
    assert_eq!(golds(&r), [0, 0]);
    r.gold(2, 30);
    r.finish_call();
    r.remove_player(2);
    assert_eq!(golds(&r), [30]);
}

#[test]
fn loadouts_need_their_bond() {
    let db = world();
    let who = |loadout: &str, bond| Climber { loadout: loadout.into(), bond, ..Climber::new(Class::Dino) };
    for (mode, w, want) in [(Mode::Standard, who("dino_odd", 2), "dino_odd"), (Mode::Standard, who("dino_odd", 1), "dino_classic"), (Mode::Standard, who("seal_classic", 5), "dino_classic"), (Mode::Standard, who("?", 5), "dino_classic"), (Mode::Daily, who("dino_odd", 5), "dino_classic"), (Mode::Weekly, who("dino_odd", 5), "dino_classic")] {
        let mut r = Run::with_content(RunConfig::new("T", "s", 0, mode), db);
        r.add_climber(1, "x", &w);
        let p = r.pr(1).unwrap();
        assert_eq!(p.loadout, want, "{mode:?} {w:?}");
        if want == "dino_odd" {
            assert_eq!((p.deck.len(), p.max_hp), (6, class_hp(Class::Dino) - 10));
            assert!(p.has_relic("other") && !p.has_relic("amber_heart"));
        }
    }
}

#[test]
fn duo_cards_need_their_other_half() {
    let offered = |r: &mut Run| (0..60).any(|_| r.roll_cards(1, None, Some(Rarity::Uncommon), false, 0).iter().any(|c| c.id == "duo_dino_seal"));
    let mut r = run(Mode::Standard, &[], 2);
    assert!(!offered(&mut r));
    r.add_player(3, "x", Class::Seal);
    assert!(offered(&mut r));
    r.set_connected(3, false);
    assert!(offered(&mut r), "away is not gone");
    r.remove_player(3);
    assert!(!offered(&mut r));
}

// ---------------------------------------------------------------- endless

#[test]
fn tolls_are_voted_on() {
    let mut r = after_the_last_boss(&[], 3);
    let Room::Toll(offer) = r.room.clone() else { panic!() };
    assert_eq!(offer.len(), 3);
    assert!(r.apply(1, Command::VoteToll { index: 3 }).is_err());
    r.apply(1, Command::VoteToll { index: 0 }).unwrap();
    r.apply(1, Command::VoteToll { index: 1 }).unwrap();
    r.apply(2, Command::VoteRest).unwrap();
    let RoomView::Toll { next, votes, rest, options } = r.view(3).room else { panic!() };
    assert_eq!((next, votes, rest, options.len()), (1, vec![(1, 1)], vec![2], 3));
    let ev = r.apply(3, Command::VoteRest).unwrap();
    assert!(ev.iter().any(|e| matches!(e, GameEvent::TollTaken { id, .. } if *id == offer[1])), "one who wants on is enough");
    assert!(ev.iter().any(|e| matches!(e, GameEvent::LoopStarted { loop_: 1 })));
    assert_eq!((r.loop_, r.act, &r.room), (1, 1, &Room::Map));
    assert_eq!(r.mods, [offer[1].clone()]);
    assert_eq!(r.route.len(), 3);
    assert!(r.state_players().iter().all(|p| p.rules == r.mods));
}

#[test]
fn resting_wins_when_all_agree() {
    let mut r = after_the_last_boss(&[], 3);
    r.apply(1, Command::VoteRest).unwrap();
    r.set_connected(3, false);
    assert!(!r.is_over());
    r.apply(2, Command::VoteRest).unwrap();
    assert!(r.victory());
    let mut r = after_the_last_boss(&[], 2);
    r.apply(1, Command::VoteRest).unwrap();
    r.remove_player(2);
    assert!(r.victory(), "nobody is left to wait for");
}

#[test]
fn loops_go_on_and_stay_finite() {
    let mut r = after_the_last_boss(&[], 1);
    let mut last = 0;
    for n in 1..=20 {
        r.apply(1, Command::VoteToll { index: 0 }).unwrap();
        assert_eq!(r.loop_, n);
        let mut seen = vec![];
        for act in 1..=4 {
            assert_eq!(r.act, act);
            assert_eq!(r.view(1).loop_, n);
            let land = region_act(r.region());
            assert_eq!(land == 4, act == 4, "{}", r.region());
            assert!(!seen.contains(&r.region().to_string()));
            seen.push(r.region().to_string());
            assert!(r.boss.starts_with(r.region()));
            if act < 4 { r.next_act(); }
        }
        r.fight(Some(r.boss.clone()));
        let hp = foe(&r).max_hp;
        assert!(hp > last && hp < 20_000, "loop {n}: {hp}");
        last = hp;
        let p = r.pr(1).unwrap();
        assert!(p.max_hp > 0 && p.hp <= p.max_hp);
        r.crossroads();
        assert!(matches!(&r.room, Room::Toll(v) if v.len() == 3));
    }
    assert!(r.mods.iter().filter(|m| *m == "toll_once").count() <= 1);
    let s = r.summary();
    assert_eq!((s.loop_, s.score_pct), (20, 300));
    assert!(s.score > 20 * 250 && s.score < 1_000_000);
}

#[test]
fn the_shipped_tolls_last_twenty_loops() {
    let mut r = Run::new(RunConfig::new("T", "long", 0, Mode::Endless));
    r.add_player(1, "x", Class::Dino);
    for _ in 0..20 {
        r.act = 4;
        r.crossroads();
        let Room::Toll(v) = &r.room else { panic!() };
        assert_eq!(v.len(), 3);
        r.apply(1, Command::VoteToll { index: 1 }).unwrap();
        while r.pr(1).is_some_and(|p| !p.choices.is_empty()) { let min = r.view(1).me.choice.unwrap().min as u32; r.apply(1, Command::Choose { picks: (0..min).collect() }).unwrap(); }
    }
    for d in content().modifiers.values().filter(|d| d.max > 0) { assert!(r.mods.iter().filter(|m| **m == d.id).count() as i32 <= d.max, "{}", d.id); }
    r.act = 4;
    let p = r.pr(1).unwrap();
    assert!(p.max_hp > 20 && p.gold >= 0);
}

// ---------------------------------------------------------------- councils

#[test]
fn a_vote_binds_everybody() {
    let mut r = run(Mode::Standard, &[], 3);
    at(&mut r, "vote");
    let (gold, hp) = (golds(&r), r.pr(1).unwrap().max_hp);
    option(&mut r, 1, 0);
    let c = event_view(&r, 2).3.unwrap();
    assert_eq!((c.kind.as_str(), c.voted, c.mine, c.reveal.len(), c.winner), ("vote", vec![1], None, 0, None));
    assert_eq!(golds(&r), gold, "nothing yet");
    option(&mut r, 1, 1);
    option(&mut r, 2, 1);
    assert!(r.apply(2, Command::Proceed).is_err(), "no way round it");
    let ev = option(&mut r, 3, 0);
    assert!(ev.iter().any(|e| matches!(e, GameEvent::CouncilDecided { winner: Some(1) })));
    assert!(r.state_players().iter().all(|p| p.max_hp == hp + 10));
    assert_eq!(golds(&r), [gold[0], gold[1], gold[2] + 5]);
    let (_, text, done, c) = event_view(&r, 3);
    assert!(done && text.contains("Well fed.") && text.contains("Outvoted."));
    assert_eq!(c.unwrap().reveal, [(1, 1), (2, 1), (3, 0)]);
    assert!(r.apply(3, Command::PickEventOption { index: 0 }).is_err());
    for p in 1..=3 { r.apply(p, Command::Proceed).unwrap(); }
    assert_eq!(r.room, Room::Map);
}

#[test]
fn secrets_stay_secret() {
    let mut r = run(Mode::Standard, &[], 3);
    for (votes, want, text) in [([0, 0, 0], [50, 50, 50], "All shared."), ([0, 1, 0], [1, 82, 1], "One was greedy."), ([1, 1, 0], [2, 2, 0], "Too greedy.")] {
        at(&mut r, "secret");
        let gold = golds(&r);
        option(&mut r, 1, votes[0]);
        let shown = event_view(&r, 2).3.unwrap();
        assert_eq!((shown.voted, shown.reveal), (vec![1], vec![]));
        assert!(!serde_json::to_string(&r.view(2)).unwrap().contains("\"vote\":"));
        option(&mut r, 2, votes[1]);
        option(&mut r, 3, votes[2]);
        assert_eq!(golds(&r).iter().zip(&gold).map(|(a, b)| a - b).collect::<Vec<_>>(), want);
        assert!(event_view(&r, 1).1.contains(text));
    }
}

#[test]
fn councils_never_hang() {
    for event in ["vote", "secret"] {
        // Somebody drops out before voting.
        let mut r = run(Mode::Standard, &[], 3);
        at(&mut r, event);
        option(&mut r, 1, 0);
        option(&mut r, 2, 0);
        r.set_connected(3, false);
        assert!(!r.debating(), "{event}: waits for nobody who is away");
        // Back in time to read about it.
        r.set_connected(3, true);
        assert!(event_view(&r, 3).2);
        for p in 1..=3 { r.apply(p, Command::Proceed).unwrap(); }
        assert_eq!(r.room, Room::Map);

        // Somebody leaves for good; a newcomer votes too, and one who comes after the decision does not.
        let mut r = run(Mode::Standard, &[], 2);
        at(&mut r, event);
        r.add_player(3, "x", Class::Dino);
        option(&mut r, 1, 0);
        r.remove_player(2);
        assert_eq!(r.debating(), r.pr(3).is_some_and(|p| p.here.vote.is_none() && !p.catching_up));
        while r.pr(3).is_some_and(|p| !p.choices.is_empty()) { let min = r.view(3).me.choice.unwrap().min as u32; r.apply(3, Command::Choose { picks: (0..min).collect() }).unwrap(); }
        if r.debating() { option(&mut r, 3, 1); }
        assert!(!r.debating());
        r.add_player(4, "x", Class::Dino);
        assert!(event_view(&r, 4).2);
        while r.pr(4).is_some_and(|p| !p.choices.is_empty()) { let min = r.view(4).me.choice.unwrap().min as u32; r.apply(4, Command::Choose { picks: (0..min).collect() }).unwrap(); }
        for p in r.players() { let _ = r.apply(p, Command::Proceed); }
        assert_eq!(r.room, Room::Map);

        // Everybody is away: it waits, and goes on when they are back. A save in between changes nothing.
        let mut r = run(Mode::Standard, &[], 2);
        at(&mut r, event);
        r.set_connected(1, false);
        r.set_connected(2, false);
        assert!(r.debating());
        let before = serde_json::to_string(&r).unwrap();
        let back: Run = serde_json::from_str(&before).unwrap();
        assert_eq!(serde_json::to_string(&back).unwrap(), before);
        r.set_connected(1, true);
        option(&mut r, 1, 1);
        assert!(!r.debating());
    }
}

/// Upgrade, remove, transform and copy with nothing to do it to: no question, and what follows still happens.
#[test]
fn councils_ask_nothing_that_cannot_be_answered() {
    for i in 0..4 {
        for upgraded in [false, true] {
            if upgraded && i > 0 { continue; }
            let mut r = run(Mode::Standard, &[], 2);
            at(&mut r, "workbench");
            if let Some(p) = r.p(1) { if upgraded { for c in &mut p.deck { c.up = 1; } } else { p.deck.clear(); } }
            let gold = golds(&r);
            option(&mut r, 1, i);
            option(&mut r, 2, i);
            assert!(r.view(1).me.choice.is_none(), "option {i}, upgraded: {upgraded}");
            assert_eq!(golds(&r)[0], gold[0] + 7);
            r.apply(1, Command::Proceed).unwrap();
            let c = r.view(2).me.choice.expect("the other one has cards");
            assert!(c.min == 1 && !c.options.is_empty());
        }
    }
}

#[test]
fn councils_are_for_parties() {
    for (party, want) in [(1, false), (2, true)] {
        let mut r = run(Mode::Standard, &[], party);
        r.next_act();
        let met: Vec<Id> = (0..40).filter_map(|_| { r.seen_events.clear(); r.draw_event() }).collect();
        assert_eq!(met.iter().any(|e| e == "vote" || e == "secret"), want, "{met:?}");
        assert!(met.iter().all(|e| !e.starts_with('d')), "chapters are never drawn: {met:?}");
    }
    let mut r = run(Mode::Standard, &[], 2);
    r.next_act();
    r.set_connected(2, false);
    assert!((0..40).all(|_| { r.seen_events.clear(); r.draw_event().is_none_or(|e| e == "plain") }));
}

// ---------------------------------------------------------------- stories

fn with_story(chapter: i32, flags: &[&str], mode: Mode) -> Run {
    let mut r = Run::with_content(RunConfig::new("T", "s", 0, mode), world());
    r.add_climber(1, "x", &Climber { story: StoryProgress { chapter, flags: mods(flags), ..StoryProgress::default() }, ..Climber::new(Class::Dino) });
    r.add_player(2, "x", Class::Seal);
    r
}

#[test]
fn a_chapter_for_one_and_the_event_for_the_other() {
    let mut r = with_story(0, &[], Mode::Standard);
    at(&mut r, "plain");
    assert_eq!((event_view(&r, 1).0.as_str(), event_view(&r, 2).0.as_str()), ("d1", "plain"));
    let RoomView::Event { chapter, .. } = r.view(1).room else { panic!() };
    assert_eq!(chapter, Some(1));
    assert!(!option(&mut r, 1, 0).iter().any(|e| matches!(e, GameEvent::StoryAdvanced { .. })), "one page to go");
    let ev = option(&mut r, 1, 0);
    let Some(GameEvent::StoryAdvanced { player, class, chapter, flags }) = ev.iter().find(|e| matches!(e, GameEvent::StoryAdvanced { .. })) else { panic!("{ev:?}") };
    assert_eq!((*player, *class, *chapter, flags.clone()), (1, Class::Dino, 1, mods(&["kind"])));
    assert_eq!(r.view(1).me.story.chapter, 1);
    // One an act.
    at(&mut r, "plain");
    assert_eq!(event_view(&r, 1).0, "plain");
    r.next_act();
    at(&mut r, "plain");
    let (id, text, ..) = event_view(&r, 1);
    assert_eq!((id.as_str(), text.as_str()), ("d2", "two\n\nShe remembers you."));
    option(&mut r, 1, 0);
    // Two a run.
    r.next_act();
    at(&mut r, "plain");
    assert_eq!(event_view(&r, 1).0, "plain");
}

#[test]
fn chapters_wait_for_their_place() {
    let mut r = with_story(2, &[], Mode::Standard);
    at(&mut r, "plain");
    assert_eq!(event_view(&r, 1).0, "plain", "chapter 3 is told in act 3");
    r.next_act();
    r.next_act();
    at(&mut r, "vote");
    assert_eq!(event_view(&r, 1).0, "vote", "councils are for everybody");
    at(&mut r, "plain");
    assert_eq!(event_view(&r, 1).0, "d3");
    for mode in [Mode::Daily, Mode::Weekly] {
        let mut r = with_story(0, &[], mode);
        at(&mut r, "plain");
        assert_eq!(event_view(&r, 1).0, "plain");
        r.over(true, None);
        assert_eq!(r.view(1).me.story, StoryProgress::default());
    }
}

#[test]
fn the_epilogue_comes_with_the_victory() {
    let mut r = with_story(3, &["kind"], Mode::Standard);
    assert!(!r.pr(1).unwrap().has_relic("keepsake"));
    at(&mut r, "plain");
    option(&mut r, 1, 0);
    assert!(r.pr(1).unwrap().has_relic("keepsake"));
    r.over(true, None);
    let ev = r.finish_call();
    assert!(ev.iter().any(|e| matches!(e, GameEvent::StoryAdvanced { chapter: 5, .. })));
    let RoomView::Over { ending: Some(e), .. } = r.view(1).room else { panic!() };
    assert_eq!((e.name.as_str(), e.title.as_str(), e.pages), ("It Hatches", "The First", vec!["The end.\n\nYou were kind.".to_string()]));
    let RoomView::Over { ending: None, .. } = r.view(2).room else { panic!("somebody else's story") };
    let v = r.view(2);
    assert_eq!(v.players[0].title.as_deref(), Some("The First"));

    let mut r = with_story(4, &[], Mode::Standard);
    assert!(r.pr(1).unwrap().has_relic("keepsake"), "carried from then on");
    r.over(false, None);
    assert_eq!(r.view(1).me.story.chapter, 4, "not today");
    let mut r = with_story(5, &[], Mode::Standard);
    r.over(true, None);
    let RoomView::Over { ending: None, .. } = r.view(1).room else { panic!("told already") };
}

#[test]
fn what_clients_say_about_stories_is_clamped() {
    let s = honest(StoryProgress { chapter: 900, flags: vec!["x".repeat(500), "ok".into()], keepsake: false, alt: true });
    assert_eq!((s.chapter, s.flags, s.alt), (5, mods(&["ok"]), true));
    let s = honest(StoryProgress { chapter: -3, alt: true, ..StoryProgress::default() });
    assert_eq!((s.chapter, s.alt), (0, false));
}

/// The Star Shepherd counts its flock, so what it announces hangs on how many are left. Every hit lands as announced.
#[test]
fn the_star_shepherd_never_lies() {
    let mut flocks = std::collections::BTreeSet::new();
    for party in [1u32, 3] {
        for lost in 0..=2 {
            let mut r = Run::new(RunConfig::new("T", "lies", 0, Mode::Standard));
            for i in 1..=party { r.add_player(i, "P", CLASSES[i as usize + 1]); }
            r.fight(Some("hs_star_shepherd".into()));
            let mut hits = 0;
            for turn in 0..15 {
                let Room::Combat(c) = &mut r.room else { panic!("over after {turn} turns") };
                for u in &mut c.units { if u.player.is_some() { (u.max_hp, u.hp) = (9999, 9999); u.statuses.clear(); } else { u.hp = u.max_hp; } }
                // Some of the first lambs are gone, later ones stay.
                if turn == 1 { for u in c.units.iter_mut().filter(|u| u.sprite == "star_lamb").take(lost) { (u.alive, u.hp) = (false, 0); } }
                let it = c.units.iter().find(|u| u.sprite == "star_shepherd").unwrap().id;
                let me = c.units.iter().find(|u| u.player == Some(1)).unwrap().id;
                flocks.insert(c.units.iter().filter(|u| u.alive && u.sprite == "star_lamb").count());
                for i in 2..=party { r.apply(i, Command::EndTurn { ready: true }).unwrap(); }
                let RoomView::Combat { combat: v } = r.view(1).room else { panic!() };
                let i = v.enemies.iter().find(|e| e.id == it).unwrap().intent.clone().unwrap();
                let ev = r.apply(1, Command::EndTurn { ready: true }).unwrap();
                let got: Vec<i32> = ev.iter().filter_map(|e| match e { GameEvent::Damage { from: Some(f), to, amount, blocked, attack: true } if *f == it && *to == me => Some(amount + blocked), _ => None }).collect();
                assert_eq!(got, i.damage.map_or(vec![], |d| vec![d; i.times as usize]), "party of {party}, {lost} lost, turn {turn}, {}", i.name);
                hits += got.len();
            }
            assert!(hits > 9);
        }
    }
    assert!(flocks.len() >= 3, "{flocks:?}");
}

/// Mixed Company mixes everything but the last boss, or the ending would be about somebody else.
#[test]
fn the_last_boss_stays_at_home() {
    let (mut met, mut strangers) = (std::collections::BTreeSet::new(), 0);
    for i in 0..40 {
        let mut c = RunConfig::new("T", &format!("mixed{i}"), 0, Mode::Custom);
        c.modifiers = mods(&["mixed_company"]);
        let mut r = Run::new(c);
        r.add_player(1, "P", Class::Dino);
        for _ in 0..3 {
            if r.act > 1 && r.db.encounters[&r.boss].region() != r.region() { strangers += 1; }
            r.next_act();
        }
        assert_eq!(r.act, 4);
        assert_eq!(r.db.encounters[&r.boss].region(), r.region());
        met.insert(r.boss.clone());
    }
    assert_eq!(met.len(), 2);
    assert!(strangers > 10, "earlier bosses still travel");
}

// ---------------------------------------------------------------- findings of the second expansion's review

/// The shipped content, on this floor and act of a Custom run.
fn real(m: &[&str], act: i32, floor: i32) -> Run {
    let mut r = Run::with_content(RunConfig { modifiers: mods(m), ..RunConfig::new("T", "real", 0, Mode::Custom) }, content());
    assert_eq!(r.mods, mods(m));
    (r.act, r.floor, r.region) = (act, floor, home_region(act).into());
    r
}
fn upgrades(r: &Run, p: PlayerId) -> i32 {
    let of = |c: &RunChoice| match c { RunChoice::Upgrade { n, .. } => *n, RunChoice::Then(e) => e.iter().map(|e| if let RunEffect::UpgradeCards(n) = e { *n } else { 0 }).sum(), _ => 0 };
    r.pr(p).unwrap().choices.iter().map(of).sum()
}

#[test]
fn the_shut_shop_of_the_finale_is_an_event() {
    for region in ["long_night", "hollow_star"] {
        let mut r = real(&["closed_for_winter"], 4, 48);
        r.region = region.into();
        r.players.clear();
        r.add_player(1, "x", Class::Dino);
        for _ in 0..40 {
            let id = r.draw_event().expect("an event");
            let e = &r.db.events[&id];
            assert!(e.acts.contains(&3) && e.region.is_none() && e.story.is_none() && e.council.is_none(), "{id}");
        }
    }
    // Everywhere else events stay at home.
    let mut r = real(&[], 1, 3);
    r.add_player(1, "x", Class::Dino);
    for _ in 0..40 { let id = r.draw_event().unwrap(); assert!(r.fits_here(&r.db.events[&id]), "{id}"); }
}

#[test]
fn latecomers_do_not_pay_the_bill_again() {
    for m in [&["toll_the_bill"][..], &["toll_the_bill", "one_purse"]] {
        let mut r = real(&[], 1, 0);
        for i in 1..=2 { r.add_player(i, "x", Class::Dino); }
        r.floor = 60;
        r.mods = mods(m);
        r.common = 500;
        for p in &mut r.players { p.gold = 500; }
        r.add_player(3, "x", Class::Seal);
        assert_eq!(golds(&r), [500; 3], "{m:?}");
    }
}

#[test]
fn latecomers_of_a_later_loop_catch_up() {
    for (loop_, act, n) in [(0, 1, 0), (0, 4, 6), (1, 1, 8), (2, 3, 20)] {
        let mut r = real(&[], act, 12);
        r.loop_ = loop_;
        r.add_player(1, "x", Class::Dino);
        assert_eq!(upgrades(&r, 1), n, "loop {loop_}, act {act}");
    }
}

#[test]
fn a_shared_purse_does_not_grow_by_leaving() {
    let mut r = real(&["one_purse"], 1, 0);
    for i in 1..=2 { r.add_player(i, "x", Class::Dino); }
    let full = golds(&r);
    // What the blessing gave goes along as well.
    r.p(2).unwrap().gold += 100;
    r.finish_call();
    assert_eq!(golds(&r), [full[0] + 100; 2]);
    for _ in 0..5 {
        r.remove_player(2);
        assert_eq!(golds(&r), [full[0] / 2]);
        r.add_player(2, "x", Class::Dino);
        assert_eq!(golds(&r), full);
    }
    // On the way the purse stays with the party, even an empty one.
    r.floor = 5;
    for i in 1..=2 { r.remove_player(i); }
    r.add_player(2, "x", Class::Dino);
    assert_eq!(golds(&r), full[..1]);
}

#[test]
fn a_toll_that_changes_nothing_is_not_offered() {
    for (m, toll) in [("closed_for_winter", "toll_shut_doors"), ("cold_forge", "toll_cold_anvil")] {
        let offered = |m: &[&str]| (0..200).any(|n| {
            let mut r = real(m, 4, 50);
            r.map_rng = stream(&n.to_string(), "map");
            r.crossroads();
            matches!(&r.room, Room::Toll(v) if v.contains(&toll.to_string()))
        });
        assert!(offered(&[]) && !offered(&[m]), "{m}");
    }
}

#[test]
fn thin_air_is_as_thin_for_latecomers() {
    for (floor, hp) in [(0, 80), (40, 40), (200, 1)] {
        let mut r = run(Mode::Custom, &["thin"], 1);
        r.floor = floor;
        r.add_player(2, "x", Class::Dino);
        let p = r.pr(2).unwrap();
        assert_eq!((p.max_hp, p.hp), (hp, hp), "floor {floor}");
    }
}

#[test]
fn no_gold_is_not_a_reward() {
    for (m, gold) in [(&["potluck"][..], false), (&[], true)] {
        let mut r = real(m, 1, 3);
        r.add_player(1, "x", Class::Dino);
        r.fight_rewards(1, Tier::Normal);
        assert_eq!(r.players[0].here.rewards.iter().any(|x| matches!(x, Reward::Gold(_))), gold, "{m:?}");
    }
}

/// The hints of the watch: no two alike = an upgrade, nobody at four = 35 Gold gone. Both can be true.
#[test]
fn the_watch_pays_what_its_hints_say() {
    for votes in [vec![0, 1], vec![0, 2], vec![1, 1], vec![0, 1, 3], vec![2, 2, 0], vec![0, 0, 1], vec![0, 1, 2, 3]] {
        let mut r = real(&[], 2, 5);
        for i in 1..=votes.len() as u32 { r.add_player(i, "x", Class::Dino); }
        for p in &mut r.players { p.choices.clear(); p.gold = 200; }
        at(&mut r, "council_watch");
        for (i, v) in votes.iter().enumerate() { option(&mut r, i as u32 + 1, *v); }
        let alike = votes.iter().enumerate().any(|(i, v)| votes[..i].contains(v));
        for (i, v) in votes.iter().enumerate() {
            let p = &r.players[i];
            assert_eq!(upgrades(&r, p.id), i32::from(!alike), "{votes:?}");
            assert_eq!(p.gold, 200 + if *v == 1 { 20 } else { 0 } - if votes.contains(&2) { 0 } else { 35 }, "{votes:?}");
        }
    }
}

#[test]
fn a_chapter_left_halfway_was_not_told() {
    let c = content();
    let mut r = real(&[], 1, 3);
    for i in 1..=2 { r.add_climber(i, "x", &Climber { story: StoryProgress::default(), ..Climber::new(Class::Dino) }); }
    for p in &mut r.players { p.choices.clear(); p.catching_up = false; }
    let ordinary = c.events.values().find(|e| r.fits_here(e) && e.story.is_none() && e.council.is_none() && !e.acts.contains(&0)).unwrap().id.clone();
    let flags = |r: &Run| r.pr(1).unwrap().story.flags.clone();
    at(&mut r, &ordinary);
    for i in [0, 0] { option(&mut r, 1, i); }
    assert_eq!(flags(&r), ["dino_called"]);
    r.set_connected(1, false);
    let mut r: Run = serde_json::from_value(serde_json::to_value(&r).unwrap()).unwrap();
    while r.page(r.pr(2).unwrap()).is_some() { option(&mut r, 2, 0); }
    r.apply(2, Command::Proceed).unwrap();
    assert_eq!(r.room, Room::Map);
    assert!(flags(&r).is_empty());
    assert_eq!(r.pr(2).unwrap().story.flags, ["dino_called"], "that one was told to the end");
    r.set_connected(1, true);
    at(&mut r, &ordinary);
    for i in [0, 1, 0] { option(&mut r, 1, i); }
    assert_eq!((flags(&r), r.pr(1).unwrap().story.chapter), (mods(&["dino_hello"]), 1));
    r.leave();
    assert_eq!(flags(&r), ["dino_hello"]);
}

#[test]
fn a_new_seat_does_not_tell_more_chapters() {
    let mut r = run(Mode::Standard, &[], 1);
    r.act = 2;
    at(&mut r, "plain");
    for i in [0, 0] { option(&mut r, 1, i); }
    let story = r.pr(1).unwrap().story.clone();
    assert_eq!(story.chapter, 1);
    r.remove_player(1);
    r.add_climber(1, "x", &Climber { story: story.clone(), ..Climber::new(Class::Dino) });
    at(&mut r, "plain");
    assert_eq!(event_view(&r, 1).0, "plain", "one chapter an act");
    r.act = 3;
    at(&mut r, "plain");
    assert_eq!(event_view(&r, 1).0, "d2");
    r.add_climber(2, "x", &Climber { story, ..Climber::new(Class::Dino) });
    assert_eq!(event_view(&r, 2).0, "d2", "somebody else has heard nothing yet");
}

#[test]
fn the_crown_costs_every_loadout_its_relic() {
    let c = content();
    for l in c.loadouts.values() {
        let mut r = real(&[], 1, 0);
        r.add_climber(1, "x", &Climber { loadout: l.id.clone(), ..Climber::new(l.class) });
        assert!(r.players[0].has_relic(&l.relic), "{}", l.id);
        let kept = r.players[0].relics.len();
        r.players[0].here.page = Some("remembers".into());
        r.room = Room::Event("tortoise".into());
        option(&mut r, 1, 1);
        let p = &r.players[0];
        assert!(!p.has_relic(&l.relic), "{}", l.id);
        assert_eq!(p.relics.len(), kept, "{}", l.id);
        assert_eq!(p.relics.iter().filter(|x| c.relics[&x.id].rarity == Rarity::Boss).count(), 1, "{}", l.id);
    }
}

/// Hilda in a fight of the shipped content, with these cards in hand.
fn hilda(m: &[&str], cards: &[&str]) -> (Run, Vec<CardUid>) {
    let mut r = real(m, 1, 3);
    r.add_player(1, "x", Class::Mammoth);
    r.players[0].choices.clear();
    r.players[0].catching_up = false;
    r.fight(Some("a1_mossback".into()));
    let v = deal(&mut r, cards);
    (r, v)
}
fn deal(r: &mut Run, cards: &[&str]) -> Vec<CardUid> {
    let cards: Vec<Card> = cards.iter().map(|c| r.new_card(c, 0)).collect();
    let Room::Combat(c) = &mut r.room else { panic!("no fight") };
    c.fighters[0].hand.clone_from(&cards);
    for u in &mut c.units { if u.player.is_none() { (u.hp, u.max_hp, u.block) = (999, 999, 0); u.statuses.clear(); } else { (u.hp, u.max_hp, u.block) = (900, 900, 0); u.statuses.retain(|s| s.id != "weary"); } }
    cards.iter().map(|c| c.uid).collect()
}
fn play(r: &mut Run, card: CardUid, target: Option<UnitId>) { r.apply(1, Command::PlayCard { card, target }).unwrap(); }

#[test]
fn one_price_is_what_a_card_costs() {
    for (m, heavy) in [(&[][..], true), (&["one_price"], false)] {
        let (mut r, v) = hilda(m, &["heavy_step", "kettle_on"]);
        let it = foe(&r).id;
        let block = |r: &Run| combat(r).units.iter().find(|u| u.player.is_some()).unwrap().block;
        if let Room::Combat(c) = &mut r.room { c.fighters[0].energy = 9; }
        let before = block(&r);
        play(&mut r, v[0], Some(it));
        assert_eq!(block(&r) > before, heavy, "the Bell, with {m:?}");
        // Nothing to lower when nothing costs 2.
        let v = deal(&mut r, &["heavy_step", "kettle_on"]);
        play(&mut r, v[1], None);
        let f = &combat(&r).fighters[0];
        assert_eq!(f.pending.is_some() || f.hand.iter().any(|c| c.cost_turn < 0), heavy, "the Kettle, with {m:?}");
    }
}

#[test]
fn a_repeated_x_card_keeps_its_x() {
    // Energy for the X card, played for nothing or not, and what is left when it comes back.
    for (x, free, left) in [(3, false, 1), (1, false, 6), (2, true, 1)] {
        let (mut r, v) = hilda(&[], &["one_foot_after_another"]);
        let fighter = |r: &mut Run, f: &dyn Fn(&mut crate::combat::Fighter)| if let Room::Combat(c) = &mut r.room { f(&mut c.fighters[0]); };
        let hits = |ev: &[GameEvent], it: UnitId| ev.iter().filter(|e| matches!(e, GameEvent::Damage { to, attack: true, .. } if *to == it)).count() as i32;
        fighter(&mut r, &|f| { f.energy = x; f.hand[0].free = free; });
        let it = foe(&r).id;
        let ev = r.apply(1, Command::PlayCard { card: v[0], target: None }).unwrap();
        assert_eq!(hits(&ev, it), x);
        r.apply(1, Command::EndTurn { ready: true }).unwrap();
        let v = deal(&mut r, &["where_was_i"]);
        fighter(&mut r, &|f| f.energy = left);
        let ev = r.apply(1, Command::PlayCard { card: v[0], target: None }).unwrap();
        assert_eq!(hits(&ev, it), x, "X {x}, free {free}, {left} left");
    }
}
