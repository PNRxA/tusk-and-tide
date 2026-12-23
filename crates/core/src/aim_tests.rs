//! A card held over an enemy says what it would do to that one, and playing it does just that.
use crate::{combat::*, content::{Content, content}, model::*, protocol::*, run::*, schema::*};
use std::sync::OnceLock;

/// Numbers of our own, on top of the real statuses.
const CARDS: &str = r#"[
  (id: "bite", name: "Bite", pool: Dino, kind: Attack, rarity: Starter, cost: E(1), targeting: Enemy, effects: [Damage(amount: N(6))], upgrade: (effects: [Damage(amount: N(9))]), art: (motif: "x")),
  (id: "tuck", name: "Tuck", pool: Dino, kind: Skill, rarity: Starter, cost: E(1), effects: [Block(amount: N(5))], upgrade: (effects: [Block(amount: N(8))]), art: (motif: "x")),
  (id: "roar", name: "Roar", pool: Dino, kind: Skill, rarity: Starter, cost: E(1), targeting: Enemy, effects: [Apply(status: "exposed", amount: N(1))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "flurry", name: "Flurry", pool: Dino, kind: Attack, rarity: Common, cost: E(1), targeting: Enemy, effects: [Damage(amount: N(4), times: N(3))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "mixed", name: "Mixed", pool: Dino, kind: Attack, rarity: Common, cost: E(1), targeting: Enemy,
   effects: [Damage(amount: N(10)), Damage(amount: N(4), to: AllFoes), Damage(amount: N(2), to: RandomFoe), RawDamage(amount: N(3), to: Me), Block(amount: N(5))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "pair", name: "Pair", pool: Dino, kind: Attack, rarity: Common, cost: E(1), targeting: Enemy, effects: [Damage(amount: N(6)), If(cond: HasBlock(Target), then: [Damage(amount: N(4))])], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "fester", name: "Fester", pool: Dino, kind: Attack, rarity: Common, cost: E(1), targeting: Enemy, effects: [Damage(amount: Add([N(8), StatusOf(Target, "venom")]))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "soak", name: "Soak", pool: Dino, kind: Skill, rarity: Common, cost: E(1), targeting: Enemy, effects: [Block(amount: StatusOf(Target, "venom")), Apply(status: "venom", amount: N(2)), Block(amount: StatusOf(Target, "venom"))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "acid", name: "Acid", pool: Dino, kind: Skill, rarity: Common, cost: E(1), targeting: Enemy, effects: [RawDamage(amount: N(9))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "swell", name: "Swell", pool: Dino, kind: Attack, rarity: Common, cost: E(1), targeting: Enemy,
   effects: [Damage(amount: N(4)), Apply(status: "might", amount: N(2), to: AllAllies), Repeat(times: N(2), effects: [Damage(amount: N(4)), MultiplyStatus(status: "might", by: 2, to: Me)]), Remove(status: "might", to: Me), Damage(amount: N(4)), Block(amount: N(5))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "luck", name: "Luck", pool: Dino, kind: Attack, rarity: Common, cost: E(1), targeting: Enemy,
   effects: [If(cond: Chance(0), then: [Apply(status: "might", amount: N(9), to: Me)]), Damage(amount: N(4))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "pay", name: "Pay", pool: Dino, kind: Attack, rarity: Common, cost: E(1), targeting: Enemy,
   effects: [If(cond: StatusAtLeast(Me, "might", 3), then: [Apply(status: "might", amount: N(-3), to: Me), Damage(amount: N(9))], otherwise: [Damage(amount: N(1))]), Damage(amount: N(2))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "told", name: "Told", pool: Dino, kind: Attack, rarity: Common, cost: E(1), targeting: Enemy, effects: [Damage(amount: N(6))], text: "Our own words.", upgrade: (cost: E(0)), art: (motif: "x")),
]"#;
const STATUSES: &str = r#"[
  (id: "crust", name: "Crust", kind: Buff, modifiers: [DamageTaken(-1)], text: "x", icon: "x"),
  (id: "half", name: "Half", kind: Buff, modifiers: [DamageTakenPct(-50)], text: "x", icon: "x"),
  (id: "shell", name: "Shell", kind: Buff, modifiers: [DamageTakenCap(5)], text: "x", icon: "x"),
]"#;
const ENEMIES: &str = r#"[ (id: "dummy", name: "Dummy", hp: (100, 100), moves: [(id: "wait", name: "Wait", intent: Unknown, effects: [])], ai: Cycle(["wait"]), lore: "") ]"#;
const RELICS: &str = r#"[ (id: "amber_heart", name: "Heart", pool: Dino, rarity: Starter, text: "x", flavor: "", icon: "") ]"#;
const ENCOUNTERS: &str = r#"[ (id: "dummies", name: "Dummies", act: 1, tier: Easy, enemies: ["dummy", "dummy"]) ]"#;
const LOADOUTS: &str = r#"[ (id: "dino_classic", class: Dino, name: "x", text: "x", deck: [("bite", 5), ("tuck", 4), ("roar", 1)], relic: "amber_heart") ]"#;

fn world() -> &'static Content {
    static W: OnceLock<Content> = OnceLock::new();
    W.get_or_init(|| {
        let core = include_str!("../content/statuses/core.ron");
        let (c, e) = Content::parse_files(&[("cards/x", CARDS), ("statuses/core", core), ("statuses/x", STATUSES), ("enemies/x", ENEMIES), ("relics/x", RELICS), ("encounters/x", ENCOUNTERS), ("loadouts.ron", LOADOUTS)]);
        assert!(e.is_empty(), "{e:?}");
        c
    })
}

fn combat(r: &mut Run) -> &mut Combat { match &mut r.room { Room::Combat(c) => c, x => panic!("no fight: {x:?}") } }
fn hero(r: &mut Run) -> &mut Unit { combat(r).units.iter_mut().find(|u| u.player == Some(1)).unwrap() }
fn foe(r: &mut Run, i: usize) -> &mut Unit { combat(r).units.iter_mut().filter(|u| u.player.is_none()).nth(i).unwrap() }
fn put(u: &mut Unit, id: &str, n: i32) { u.statuses.push(StatusInst { id: id.into(), n, fresh: false, hooks: vec![] }); }

/// Two dummies; `mine` on me and `its` on the first of them. One card in hand.
fn fight(card: &str, mine: &[(&str, i32)], its: &[(&str, i32)]) -> Run {
    let mut r = Run::with_content(RunConfig::new("T", "aim", 0, Mode::Standard), world());
    r.add_player(1, "P", Class::Dino);
    r.fight(Some("dummies".into()));
    for (s, n) in mine { put(hero(&mut r), s, *n); }
    for (s, n) in its { put(foe(&mut r, 0), s, *n); }
    let c = r.new_card(card, 0);
    let f = &mut combat(&mut r).fighters[0];
    f.hand = vec![c];
    f.energy = 9;
    r
}
fn in_hand(r: &Run) -> CardView { let RoomView::Combat { combat } = r.view(1).room else { panic!() }; combat.hand[0].clone() }
fn over(r: &mut Run, i: usize) -> Option<AimedView> { let id = foe(r, i).id; in_hand(r).aimed.into_iter().find(|a| a.unit == id) }
fn hit(damage: i32, base: i32, times: i32) -> HitView { HitView { damage, base, times } }
/// Plays the card at the first dummy: the HP and Block it lost.
fn lost(r: &mut Run) -> i32 {
    let (id, card, was) = (foe(r, 0).id, in_hand(r).uid, foe(r, 0).hp + foe(r, 0).block);
    r.apply(1, Command::PlayCard { card, target: Some(id) }).unwrap();
    was - foe(r, 0).hp - foe(r, 0).block
}
/// Text and hits over the first dummy, which are then what happens; over the second one the card reads as always, unless it counts something on its target.
fn check(card: &str, mine: &[(&str, i32)], its: &[(&str, i32)], text: Option<&str>, hits: &[HitView]) {
    for block in [0, 7] {
        let mut r = fight(card, mine, its);
        foe(&mut r, 0).block = block;
        let a = over(&mut r, 0).unwrap();
        assert_eq!((a.text.as_deref(), a.hits.as_slice()), (text, hits), "{card} {mine:?} {its:?}");
        if card != "fester" { assert_eq!(over(&mut r, 1).unwrap().text, None); }
        assert_eq!(lost(&mut r), hits.iter().map(|h| h.damage * h.times).sum::<i32>(), "{card} {mine:?} {its:?}");
    }
}

#[test]
fn the_text_is_for_the_enemy_under_it() {
    check("bite", &[], &[("exposed", 1)], Some("Deal [up]9[/up] damage."), &[hit(9, 6, 1)]);
    check("bite", &[], &[("half", 1)], Some("Deal [down]3[/down] damage."), &[hit(3, 6, 1)]);
    check("bite", &[], &[("crust", 2)], Some("Deal [down]4[/down] damage."), &[hit(4, 6, 1)]);
    check("bite", &[], &[("shell", 1)], Some("Deal [down]5[/down] damage."), &[hit(5, 6, 1)]);
    check("bite", &[], &[("crust", 9)], Some("Deal [down]0[/down] damage."), &[hit(0, 6, 1)]);
    check("flurry", &[], &[("exposed", 1)], Some("Deal [up]6[/up] damage [b]3[/b] times."), &[hit(6, 4, 3)]);
    check("acid", &[], &[("exposed", 1), ("shell", 1)], Some("Deal [down]5[/down] damage."), &[hit(5, 9, 1)]);
}

#[test]
fn no_difference_no_text() {
    check("bite", &[], &[], None, &[hit(6, 6, 1)]);
    check("bite", &[], &[("venom", 3)], None, &[hit(6, 6, 1)]);
    check("bite", &[("might", 2)], &[], None, &[hit(8, 6, 1)]);
    check("told", &[], &[("exposed", 1)], None, &[hit(9, 6, 1)]);
    for card in ["roar", "tuck"] { assert_eq!(in_hand(&fight(card, &[], &[("exposed", 1)])).aimed, vec![], "{card} has no damage"); }
}

/// The colour tells how the number compares with the printed one, whoever is to thank for it.
#[test]
fn bonus_and_armour_cancel_out() {
    let mut r = fight("bite", &[("might", 6)], &[("half", 1)]);
    assert_eq!(in_hand(&r).text, "Deal [up]12[/up] damage.");
    assert_eq!(over(&mut r, 0).unwrap().text.as_deref(), Some("Deal [b]6[/b] damage."));
    check("bite", &[("might", 6)], &[("half", 1)], Some("Deal [b]6[/b] damage."), &[hit(6, 6, 1)]);
    check("bite", &[("weary", 1)], &[("exposed", 1)], Some("Deal [b]6[/b] damage."), &[hit(6, 6, 1)]);
}

#[test]
fn only_what_is_aimed_changes() {
    let mut r = fight("mixed", &[], &[("exposed", 1)]);
    assert!(in_hand(&r).text.starts_with("Deal [b]10[/b] damage. Deal [b]4[/b] damage to all enemies. Deal [b]2[/b] damage to a random enemy. Take [b]3[/b] damage."));
    let a = over(&mut r, 0).unwrap();
    assert_eq!(a.text.unwrap(), in_hand(&r).text.replace("Deal [b]10[/b]", "Deal [up]15[/up]"));
    assert_eq!(a.hits, vec![hit(15, 10, 1)]);
}

#[test]
fn what_depends_on_the_target() {
    let mut r = fight("pair", &[], &[("exposed", 1)]);
    assert_eq!(over(&mut r, 0).unwrap().hits, vec![hit(9, 6, 1)]);
    foe(&mut r, 0).block = 20;
    assert_eq!(over(&mut r, 0).unwrap().hits, vec![hit(9, 6, 1), hit(6, 4, 1)]);
    assert_eq!(lost(&mut r), 15);

    let venom = "[kw=venom]Venom[/kw] on the target";
    check("fester", &[], &[("venom", 4)], Some(&format!("Deal [b]8[/b] damage, +[b]1[/b] per {venom} (now [b]12[/b]).")), &[hit(12, 12, 1)]);
    check("fester", &[], &[("venom", 4), ("exposed", 1)], Some(&format!("Deal [b]8[/b] damage, +[b]1[/b] per {venom} (now [up]18[/up]).")), &[hit(18, 12, 1)]);
    // Known until the card itself changes it.
    let mut r = fight("soak", &[], &[("venom", 4)]);
    let text = over(&mut r, 0).unwrap().text.unwrap();
    assert_eq!((text.matches("(now [b]4[/b])").count(), text.matches("(now").count()), (1, 1), "{text}");
}

/// What a card surely gives its own side counts for what it does next, over an enemy and in the hand, and stays on paper until it is played.
#[test]
fn stronger_by_its_own_hand() {
    let r = fight("swell", &[], &[]);
    let was = serde_json::to_value(&r).unwrap();
    let text = in_hand(&r).text;
    assert!(text.starts_with("Deal [b]4[/b] damage. Everyone gains [b]2[/b] [kw=might]Might[/kw]. Twice: deal [up]6[/up] damage"), "{text}");
    assert!(text.contains("Deal [b]4[/b] damage. Gain [b]5[/b]"), "{text}");
    assert_eq!(serde_json::to_value(&r).unwrap(), was);
    check("swell", &[], &[], None, &[hit(4, 4, 1), hit(6, 4, 1), hit(8, 4, 1), hit(4, 4, 1)]);
    check("luck", &[], &[], None, &[hit(4, 4, 1)]);
    // The other branch reads as things would stand there; what follows, as they will.
    check("pay", &[("might", 4)], &[], None, &[hit(10, 9, 1), hit(3, 2, 1)]);
    let text = in_hand(&fight("pay", &[("might", 4)], &[])).text;
    assert_eq!(text, "Spend [b]3[/b] [kw=might]Might[/kw]: deal [up]10[/up] damage. Otherwise, deal [up]5[/up] damage. Deal [up]3[/up] damage.");
}

/// The real cards that do so: `id`, tide before, text in the hand and over somebody Exposed.
#[test]
fn the_tide_turns_before_the_hit() {
    let show = |id: &str, tide: &str| {
        let mut r = Run::new(RunConfig::new("T", "aim", 0, Mode::Standard));
        r.add_player(1, "P", Class::Seal);
        r.fight(content().encounters.values().find(|e| e.act == 1 && e.tier == Tier::Easy).map(|e| e.id.clone()));
        for u in &mut combat(&mut r).units { u.statuses.clear(); }
        if !tide.is_empty() { put(hero(&mut r), tide, 1); }
        put(foe(&mut r, 0), "exposed", 1);
        combat(&mut r).fighters[0].hand = vec![Card::new(9999, id, 0)];
        (in_hand(&r).text, over(&mut r, 0).and_then(|a| a.text).unwrap_or_default())
    };
    for tide in ["", "low_tide", "high_tide"] {
        let (hand, over) = show("flow", tide);
        assert!(hand.ends_with("Deal [up]7[/up] damage.") && over.ends_with("Deal [up]10[/up] damage."), "{tide}: {hand} {over}");
        let ebb = show("ebb", tide).0;
        assert!(ebb.ends_with("and [up]6[/up] [kw=block]Block[/kw]."), "{tide}: {ebb}");
    }
    let (hand, over) = show("duo_dino_hyrax", "");
    assert!(hand.ends_with("(now [b]14[/b]).") && over.ends_with("(now [up]21[/up])."), "{hand} {over}");
    let (hand, over) = show("duo_dino_ptero", "");
    assert!(hand.ends_with("(now [b]16[/b]).") && over.ends_with("(now [up]24[/up])."), "{hand} {over}");
}

#[test]
fn only_in_hand_and_only_the_living() {
    let mut r = fight("bite", &[], &[("exposed", 1)]);
    let c = combat(&mut r).fighters[0].hand[0].clone();
    combat(&mut r).fighters[0].discard.push(c);
    let RoomView::Combat { combat: v } = r.view(1).room else { panic!() };
    assert_eq!((v.hand[0].aimed.len(), v.discard[0].aimed.len()), (2, 0));
    foe(&mut r, 0).alive = false;
    assert_eq!(over(&mut r, 0), None);
}

/// Games of 1.2.0 play with later ones: neither side minds a field the other does not know.
#[test]
fn old_and_new_understand_each_other() {
    let v = in_hand(&fight("bite", &[], &[("exposed", 1)]));
    let mut j = serde_json::to_value(&v).unwrap();
    assert_eq!(j["aimed"][0]["text"], "Deal [up]9[/up] damage.");
    assert!(j["aimed"][1].get("text").is_none());
    j["not_yet_invented"] = 1.into();
    j["aimed"][0]["not_yet_invented"] = 1.into();
    assert_eq!(serde_json::from_value::<CardView>(j.clone()).unwrap(), v);
    j.as_object_mut().unwrap().remove("aimed");
    assert_eq!(serde_json::from_value::<CardView>(j).unwrap(), CardView { aimed: vec![], ..v });
    assert!(!serde_json::to_string(&in_hand(&fight("tuck", &[], &[]))).unwrap().contains("aimed"));
}

/// Every aimed card there is, held over an enemy with everything that changes what it takes, and then played.
#[test]
fn every_card_does_what_it_says() {
    /// Hits knock pieces off these, so only the first one is sure.
    const CRACKS: [&str; 2] = ["amber_shell", "bone_plates"];
    let db = content();
    let soft = |s: &StatusDef| s.modifiers.iter().any(|m| matches!(m, Modifier::DamageTaken(_) | Modifier::DamageTakenPct(_) | Modifier::DamageTakenCap(_)));
    let states: Vec<&str> = std::iter::once("").chain(db.statuses.values().filter(|s| soft(s)).map(|s| s.id.as_str())).collect();
    assert!(states.len() > 10);
    let encounter = &db.encounters.values().find(|e| e.act == 1 && e.tier == Tier::Easy && e.enemies.len() == 2).unwrap().id;
    let (mut seen, mut wrong) = (0, vec![]);
    for card in db.cards.values().filter(|c| c.targeting == Targeting::Enemy) {
        let class = CLASSES.into_iter().find(|c| class_pool(*c) == card.pool).unwrap_or(Class::Dino);
        for up in 0..=i32::from(card.upgrade.is_some()) {
            for state in &states {
                for busy in [false, true] {
                    let mut r = Run::new(RunConfig::new("T", "aim", 0, Mode::Standard));
                    r.add_player(1, "P", class);
                    r.add_player(2, "Q", if class == Class::Ptero { Class::Dino } else { Class::Ptero });
                    for p in &mut r.players { p.relics.clear(); }
                    r.fight(Some(encounter.clone()));
                    for u in &mut combat(&mut r).units { (u.hp, u.max_hp, u.block) = (5000, 5000, 0); u.statuses.clear(); }
                    if !state.is_empty() { put(foe(&mut r, 0), state, 3); }
                    if busy {
                        foe(&mut r, 0).block = 40;
                        for s in ["venom", "chill"] { put(foe(&mut r, 0), s, 2); }
                        let me = hero(&mut r);
                        (me.hp, me.block) = (2000, 9);
                        for s in ["might", "fury", "bask", "colony", "altitude", "wool", "rumble"] { put(me, s, 5); }
                        put(me, "high_tide", 1);
                    }
                    let c = r.new_card(&card.id, up);
                    let uid = c.uid;
                    let f = combat(&mut r).fighters.iter_mut().find(|f| f.player == 1).unwrap();
                    f.hand.push(c);
                    f.energy = 5;
                    let target = foe(&mut r, 0).id;
                    let RoomView::Combat { combat: v } = r.view(1).room else { panic!() };
                    let shown = v.hand.into_iter().find(|c| c.uid == uid).unwrap().aimed.into_iter().find(|a| a.unit == target);
                    let shown: Vec<i32> = shown.iter().flat_map(|a| &a.hits).flat_map(|h| vec![h.damage; h.times as usize]).collect();
                    let mut events = r.apply(1, Command::PlayCard { card: uid, target: Some(target) }).unwrap();
                    while let Some(c) = r.view(1).me.choice { events.extend(r.apply(1, Command::Choose { picks: (0..c.min as u32).collect() }).unwrap()); }
                    let real: Vec<i32> = events.iter().filter_map(|e| match e { GameEvent::Damage { from: Some(_), to, amount, blocked, attack: true } if *to == target => Some(amount + blocked), _ => None }).collect();
                    seen += shown.len();
                    let sure = if CRACKS.contains(state) { 1.min(shown.len()) } else { shown.len() };
                    let right = shown.len() == real.len() && shown[..sure] == real[..sure];
                    if !right { wrong.push(format!("{} +{up} {state} {busy}: {shown:?}, really {real:?}", card.id)); }
                }
            }
        }
    }
    assert!(seen > 1000, "{seen}");
    assert!(wrong.is_empty(), "{}:\n{}", wrong.len(), wrong.join("\n"));
}
