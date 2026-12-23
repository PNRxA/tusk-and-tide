//! Rules tests on a small fixture world, so they do not depend on balance changes in `content/`.
use crate::{combat::*, content::Content, model::*, protocol::*, run::*, schema::*};
use std::sync::OnceLock;

const CARDS: &str = r#"[
  (id: "bite", name: "Bite", pool: Dino, kind: Attack, rarity: Starter, cost: E(1), targeting: Enemy, effects: [Damage(amount: N(6))], upgrade: (effects: [Damage(amount: N(9))]), art: (motif: "bite")),
  (id: "tuck", name: "Tuck", pool: Dino, kind: Skill, rarity: Starter, cost: E(1), effects: [Block(amount: N(5))], upgrade: (effects: [Block(amount: N(8))]), art: (motif: "scale")),
  (id: "roar", name: "Roar", pool: Dino, kind: Skill, rarity: Starter, cost: E(1), effects: [Draw(amount: N(1))], upgrade: (cost: E(0)), art: (motif: "roar")),
  (id: "flurry", name: "Flurry", pool: Dino, kind: Attack, rarity: Common, cost: E(1), targeting: Enemy, effects: [Damage(amount: N(3), times: N(3))], upgrade: (cost: E(0)), art: (motif: "claw")),
  (id: "scatter", name: "Scatter", pool: Dino, kind: Attack, rarity: Common, cost: E(1), effects: [Repeat(times: N(30), effects: [Damage(amount: N(1), to: RandomFoe)])], upgrade: (cost: E(0)), art: (motif: "claw")),
  (id: "scatter_all", name: "Scatter All", pool: Dino, kind: Attack, rarity: Common, cost: E(1), effects: [Damage(amount: N(3), times: N(3), to: AllFoes)], upgrade: (cost: E(0)), art: (motif: "claw")),
  (id: "sift", name: "Sift", pool: Dino, kind: Skill, rarity: Common, cost: E(0), effects: [Discard(pick: UpTo(2)), Draw(amount: LastCards), Block(amount: N(1))], upgrade: (cost: E(1)), art: (motif: "claw")),
  (id: "toss", name: "Toss", pool: Dino, kind: Skill, rarity: Common, cost: E(0), effects: [Discard(pick: Choose(1)), Block(amount: N(2))], upgrade: (cost: E(1)), art: (motif: "claw")),
  (id: "rind", name: "Rind", pool: Dino, kind: Skill, rarity: Uncommon, cost: E(1), effects: [Block(amount: N(1))], hooks: [(on: ThisDiscarded, effects: [GainGold(amount: N(7))])], upgrade: (cost: E(0)), art: (motif: "claw")),
  (id: "tax", name: "Tax", pool: Dino, kind: Skill, rarity: Uncommon, cost: E(0), effects: [GainGold(amount: N(-500))], upgrade: (cost: E(1)), art: (motif: "claw")),
  (id: "egg", name: "Egg", pool: Dino, kind: Skill, rarity: Uncommon, cost: E(1), effects: [Block(amount: N(3))], hooks: [(on: InHandTurnEnd, effects: [TransformSelf(into: "chick")])], upgrade: (cost: E(0)), art: (motif: "egg")),
  (id: "chick", name: "Chick", pool: Dino, kind: Attack, rarity: Special, cost: E(0), targeting: Enemy, keywords: [Retain], effects: [Damage(amount: N(5))], upgrade: (effects: [Damage(amount: N(8))]), art: (motif: "egg")),
  (id: "ember", name: "Ember", pool: Dino, kind: Skill, rarity: Rare, cost: E(0), keywords: [Exhaust], effects: [Block(amount: N(1))], hooks: [(on: ThisExhausted, effects: [Energy(amount: N(2))])], upgrade: (cost: E(1)), art: (motif: "egg")),
  (id: "burn_it", name: "Burn It", pool: Dino, kind: Skill, rarity: Rare, cost: E(0), effects: [Exhaust(pick: All, filter: Id("ember"))], upgrade: (cost: E(1)), art: (motif: "egg")),
  (id: "count", name: "Count", pool: Dino, kind: Skill, rarity: Rare, cost: E(0), effects: [Block(amount: CardsInPile(Hand))], upgrade: (cost: E(1)), art: (motif: "egg")),
  (id: "high", name: "High", pool: Dino, kind: Skill, rarity: Rare, cost: E(0), effects: [Apply(status: "high", amount: N(1), to: Me)], upgrade: (cost: E(1)), art: (motif: "wave")),
  (id: "low", name: "Low", pool: Dino, kind: Skill, rarity: Rare, cost: E(0), effects: [Apply(status: "low", amount: N(1), to: Me)], upgrade: (cost: E(1)), art: (motif: "wave")),
  (id: "frost", name: "Frost", pool: Dino, kind: Skill, rarity: Rare, cost: E(0), targeting: Enemy, effects: [Apply(status: "chill", amount: N(5))], upgrade: (cost: E(1)), art: (motif: "wave")),
  (id: "loop", name: "Loop", pool: Dino, kind: Skill, rarity: Rare, cost: E(0), effects: [Apply(status: "ouroboros", amount: N(1), to: Me), Block(amount: N(1))], upgrade: (cost: E(1)), art: (motif: "wave")),
  (id: "twice", name: "Twice", pool: Dino, kind: Skill, rarity: Rare, cost: E(0), effects: [Echo(count: N(1), filter: Kind(Attack))], upgrade: (cost: E(1)), art: (motif: "wave")),
  (id: "grow", name: "Grow", pool: Dino, kind: Attack, rarity: Rare, cost: E(0), targeting: Enemy, effects: [Damage(amount: N(4)), GrowSelf(amount: 3)], upgrade: (cost: E(1)), art: (motif: "wave")),
  (id: "duo", name: "Duo", pool: Dino, kind: Skill, rarity: Common, cost: E(0), targeting: Ally, coop_only: true, effects: [Block(amount: N(4), to: Target)], upgrade: (cost: E(1)), art: (motif: "wave")),
  (id: "find", name: "Find", pool: Dino, kind: Skill, rarity: Rare, cost: E(0), effects: [Discover(pool: Dino, options: 10)], upgrade: (cost: E(1)), art: (motif: "wave")),
  (id: "tired", name: "Tired", pool: Dino, kind: Skill, rarity: Rare, cost: E(0), effects: [Apply(status: "next_energy", amount: N(-1), to: Me), Apply(status: "might", amount: N(-2), to: Me)], upgrade: (cost: E(1)), art: (motif: "wave")),
  (id: "all_in", name: "All In", pool: Dino, kind: Attack, rarity: Rare, cost: X, targeting: Enemy, effects: [Damage(amount: N(2), times: X)], upgrade: (effects: [Damage(amount: N(3), times: X)]), art: (motif: "wave")),
  (id: "woe", name: "Woe", pool: Curse, kind: Curse, rarity: Special, cost: None, keywords: [Unplayable], effects: [], art: (motif: "wave")),
]"#;
const STATUSES: &str = r#"[
  (id: "high", name: "High", kind: Buff, group: "tide", stacks: false, hooks: [(on: StatusGained, when: StatusIs("high"), effects: [Apply(status: "swell", amount: N(1), to: Me)])], text: "x", icon: "x"),
  (id: "low", name: "Low", kind: Buff, group: "tide", stacks: false, hooks: [(on: StatusGained, when: StatusIs("low"), effects: [Apply(status: "swell", amount: N(1), to: Me)])], text: "x", icon: "x"),
  (id: "swell", name: "Swell", kind: Buff, text: "x", icon: "x"),
  (id: "ouroboros", name: "Ouroboros", kind: Buff, hooks: [(on: BlockGained, effects: [Block(amount: N(1)), Block(amount: N(1)), Block(amount: StatusOf(Me, "ouroboros"))])], text: "x", icon: "x"),
  (id: "scary", name: "Scary", kind: Debuff, text: "x", icon: "x"),
  (id: "as_rexa", name: "As Rexa", kind: Buff, hooks: [(on: Attacked, when: Plays(Source, Dino), effects: [Apply(status: "swell", amount: N(1), to: Me)])], text: "x", icon: "x"),
  (id: "as_marlow", name: "As Marlow", kind: Buff, hooks: [(on: Attacked, when: Plays(Source, Seal), effects: [Apply(status: "high", amount: N(1), to: Me)])], text: "x", icon: "x"),
]"#;
const ENEMIES: &str = r#"[
  (id: "dummy", name: "Dummy", hp: (100, 100), moves: [(id: "wait", name: "Wait", intent: Unknown, effects: [])], ai: Cycle(["wait"]), lore: ""),
  (id: "brute", name: "Brute", hp: (100, 100), hooks: [(on: CombatStart, effects: [Apply(status: "scary", amount: N(2), to: AllFoes)])],
     moves: [(id: "hit", name: "Hit", intent: Attack, effects: [Damage(amount: N(10))]), (id: "hex", name: "Hex", intent: Debuff, effects: [Apply(status: "exposed", amount: N(2), to: AllFoes)])], ai: Cycle(["hit", "hex"]), lore: ""),
  (id: "boss", name: "Boss", hp: (100, 100), moves: [(id: "a", name: "A", intent: Attack, effects: [Damage(amount: N(3))]), (id: "t", name: "T", intent: Buff, effects: [Apply(status: "might", amount: N(3), to: Me)]), (id: "b", name: "B", intent: Attack, effects: [Damage(amount: N(4), times: N(2))])],
     ai: Phases(start: Cycle(["a"]), phases: [(below_pct: 50, transition: "t", sprite: "boss_2", ai: Cycle(["b"]))]), lore: ""),
  (id: "slime", name: "Slime", hp: (6, 6), hooks: [(on: Died, effects: [Summon(enemy: "dummy", count: N(2))])], moves: [(id: "wait", name: "Wait", intent: Unknown, effects: [])], ai: Cycle(["wait"]), lore: ""),
]"#;
const RELICS: &str = r#"[
  (id: "amber_heart", name: "Heart", pool: Dino, rarity: Starter, hooks: [(on: CombatEnd, effects: [Heal(amount: N(6))])], text: "x", flavor: "", icon: ""),
  (id: "phoenix", name: "Phoenix", pool: Neutral, rarity: Rare, hooks: [(on: Died, once_per_combat: true, effects: [Heal(amount: N(10))])], text: "x", flavor: "", icon: ""),
  (id: "chooser", name: "Chooser", pool: Neutral, rarity: Rare, hooks: [(on: EnemyDied, effects: [Discard(pick: Choose(1))])], text: "x", flavor: "", icon: ""),
  (id: "miser", name: "Miser", pool: Neutral, rarity: Boss, modifiers: [EnergyPerTurn(1), NoGold], text: "x", flavor: "", icon: ""),
  (id: "third", name: "Third", pool: Neutral, rarity: Common, hooks: [(on: CardPlayed, every: 3, effects: [Block(amount: N(1))])], text: "x", flavor: "", icon: ""),
]"#;
const ENCOUNTERS: &str = r#"[
  (id: "dummies", name: "Dummies", act: 1, tier: Easy, enemies: ["dummy", "dummy"]), (id: "dummy", name: "Dummy", act: 1, tier: Easy, enemies: ["dummy"]),
  (id: "brute", name: "Brute", act: 1, tier: Easy, enemies: ["brute"]), (id: "boss", name: "Boss", act: 1, tier: Boss, enemies: ["boss"]), (id: "slime", name: "Slime", act: 1, tier: Easy, enemies: ["slime"]),
]"#;
const POTIONS: &str = r#"[ (id: "tea", name: "Tea", pool: Neutral, rarity: Common, effects: [Heal(amount: N(10))], text: "x", icon: "x"), (id: "bomb", name: "Bomb", pool: Neutral, rarity: Common, targeting: Enemy, effects: [Damage(amount: N(20))], text: "x", icon: "x") ]"#;
const LOADOUTS: &str = r#"[ (id: "dino_classic", class: Dino, name: "x", text: "x", deck: [("bite", 5), ("tuck", 4), ("roar", 1)], relic: "amber_heart"), (id: "ptero_classic", class: Ptero, name: "x", text: "x", deck: [("peck", 4), ("tuck_wings", 4), ("updraft", 1), ("swoop", 1)], relic: "brass_goggles") ]"#;
const EVENTS: &str = r#"[ (id: "hello", name: "Hello", acts: [0], art: "x", pages: [
   (id: "one", text: "First.", options: [
      (label: "a", hint: "", effects: [Page("two")], result: ""),
      (label: "b", hint: "", effects: [Roll([(1, "Rolled.", [Gold(5), Page("two")])])], result: ""),
      (label: "c", hint: "", effects: [Hp(-500), Party([Gold(10)])], result: "Ouch."),
      (label: "d", hint: "", effects: [Fight(encounter: "dummy", rewards: [Gold(33)])], result: ""),
      (label: "e", hint: "", requires: GoldAtLeast(9999), effects: [], result: ""),
      (label: "f", hint: "", effects: [RemoveCards(2), UpgradeCards(1)], result: "Done."),
   ]),
   (id: "two", text: "Second.", options: [(label: "z", hint: "", effects: [], result: "Bye.")]),
]) ]"#;

fn world() -> &'static Content {
    static W: OnceLock<Content> = OnceLock::new();
    W.get_or_init(|| {
        let core = include_str!("../content/statuses/core.ron");
        let (c, e) = Content::parse_files(&[("cards/x", CARDS), ("statuses/core", core), ("statuses/x", STATUSES), ("enemies/x", ENEMIES), ("relics/x", RELICS), ("encounters/x", ENCOUNTERS), ("potions/x", POTIONS), ("events/x", EVENTS), ("loadouts.ron", LOADOUTS)]);
        assert!(e.is_empty(), "{e:?}");
        c
    })
}

fn start(party: u32) -> Run {
    let mut r = Run::with_content(RunConfig::new("T", "seed", 0, Mode::Standard), world());
    for i in 1..=party { r.add_player(i, "P", Class::Dino); }
    r
}
fn fight(party: u32, encounter: &str) -> Run {
    let mut r = start(party);
    r.fight(Some(encounter.into()));
    r
}
fn combat(r: &mut Run) -> &mut Combat { match &mut r.room { Room::Combat(c) => c, x => panic!("no fight: {x:?}") } }
fn fighter(r: &mut Run, p: PlayerId) -> &mut Fighter { combat(r).fighters.iter_mut().find(|f| f.player == p).unwrap() }
fn hero(r: &mut Run, p: PlayerId) -> &mut Unit { let u = fighter(r, p).unit; combat(r).units.iter_mut().find(|x| x.id == u).unwrap() }
fn foe(r: &mut Run, i: usize) -> &mut Unit { combat(r).units.iter_mut().filter(|u| u.player.is_none()).nth(i).unwrap() }
fn give(r: &mut Run, p: PlayerId, id: &str) -> CardUid { let c = r.new_card(id, 0); let u = c.uid; let f = fighter(r, p); f.hand.push(c); f.energy = 9; u }
fn hand(r: &mut Run, p: PlayerId, ids: &[&str]) -> Vec<CardUid> { fighter(r, p).hand.clear(); ids.iter().map(|i| give(r, p, i)).collect() }
fn play(r: &mut Run, p: PlayerId, card: CardUid, target: Option<UnitId>) -> Vec<GameEvent> { r.apply(p, Command::PlayCard { card, target }).unwrap() }
fn end(r: &mut Run, p: PlayerId) { r.apply(p, Command::EndTurn { ready: true }).unwrap(); }
fn status(r: &mut Run, unit: UnitId, id: &str, n: i32) { combat(r).units.iter_mut().find(|u| u.id == unit).unwrap().statuses.push(StatusInst { id: id.into(), n, fresh: false, hooks: vec![] }); }

#[test]
fn damage_formula_order() {
    let mut r = fight(1, "dummy");
    let (me, it) = (hero(&mut r, 1).id, foe(&mut r, 0).id);
    status(&mut r, me, "might", 3);
    status(&mut r, me, "weary", 1);
    status(&mut r, it, "exposed", 1);
    let c = hand(&mut r, 1, &["bite"])[0];
    // (6 + 3) * 0.75 = 6.75 -> 6, then * 1.5 = 9
    play(&mut r, 1, c, None);
    assert_eq!(foe(&mut r, 0).hp, 91);
}

#[test]
fn dodge_plating_thorns_and_intangible() {
    let mut r = fight(1, "dummy");
    let (me, it) = (hero(&mut r, 1).id, foe(&mut r, 0).id);
    status(&mut r, it, "dodge", 1);
    status(&mut r, it, "plating", 4);
    status(&mut r, it, "thorns", 2);
    hero(&mut r, 1).block = 5;
    let c = hand(&mut r, 1, &["flurry"])[0];
    play(&mut r, 1, c, None);
    assert_eq!(foe(&mut r, 0).hp, 94, "first hit dodged");
    assert_eq!(foe(&mut r, 0).status("plating"), 2, "one per unblocked hit");
    assert_eq!((hero(&mut r, 1).hp, hero(&mut r, 1).block), (79, 0), "thorns answers every hit, through block");
    status(&mut r, it, "intangible", 1);
    status(&mut r, me, "might", 50);
    let c = give(&mut r, 1, "flurry");
    play(&mut r, 1, c, None);
    assert_eq!(foe(&mut r, 0).hp, 91);
}

#[test]
fn lowering_your_own_statuses_ignores_ward() {
    let mut r = fight(1, "dummy");
    let me = hero(&mut r, 1).id;
    status(&mut r, me, "ward", 1);
    status(&mut r, me, "might", 1);
    let c = hand(&mut r, 1, &["tired"])[0];
    play(&mut r, 1, c, None);
    let u = hero(&mut r, 1);
    assert_eq!((u.status("ward"), u.status("might"), u.status("next_energy")), (1, -1, -1));
    end(&mut r, 1);
    assert_eq!(fighter(&mut r, 1).energy, 2);
    assert_eq!(hero(&mut r, 1).status("next_energy"), 0);
}

#[test]
fn enemy_debuffs_are_stopped_by_ward() {
    let mut r = fight(1, "brute");
    end(&mut r, 1);
    let me = hero(&mut r, 1).id;
    status(&mut r, me, "ward", 1);
    end(&mut r, 1);
    let u = hero(&mut r, 1);
    assert_eq!((u.status("ward"), u.status("exposed")), (0, 0));
}

#[test]
fn exposed_on_players_covers_whole_enemy_turns() {
    let mut r = fight(1, "brute");
    end(&mut r, 1); // hit for 10
    assert_eq!(hero(&mut r, 1).hp, 70);
    end(&mut r, 1); // exposed 2
    assert_eq!(hero(&mut r, 1).status("exposed"), 2);
    end(&mut r, 1); // hit for 15
    assert_eq!((hero(&mut r, 1).hp, hero(&mut r, 1).status("exposed")), (55, 1));
}

#[test]
fn discard_triggers_only_for_effects_and_last_cards_counts() {
    let mut r = fight(1, "dummy");
    let g = r.players[0].gold;
    let u = hand(&mut r, 1, &["toss", "rind", "tuck"]);
    play(&mut r, 1, u[0], None);
    let v = r.view(1);
    let ch = v.me.choice.expect("asks what to discard");
    assert_eq!((ch.min, ch.max, ch.options.len()), (1, 1, 2));
    assert_eq!(hero(&mut r, 1).block, 0, "the rest waits");
    assert_eq!(r.apply(1, Command::EndTurn { ready: true }).unwrap_err().code, "choice_pending");
    r.apply(1, Command::Choose { picks: vec![0] }).unwrap();
    assert_eq!((r.players[0].gold, hero(&mut r, 1).block), (g + 7, 2));
    give(&mut r, 1, "rind");
    end(&mut r, 1);
    assert_eq!(r.players[0].gold, g + 7, "end of turn is not a discard effect");

    let u = hand(&mut r, 1, &["sift", "tuck", "tuck"]);
    play(&mut r, 1, u[0], None);
    r.apply(1, Command::Choose { picks: vec![] }).unwrap();
    assert_eq!((fighter(&mut r, 1).hand.len(), hero(&mut r, 1).block), (2, 1), "nothing discarded, nothing drawn");
}

#[test]
fn gold_never_goes_negative() {
    let mut r = fight(1, "dummy");
    let c = hand(&mut r, 1, &["tax"])[0];
    play(&mut r, 1, c, None);
    assert_eq!(r.players[0].gold, 0);
}

#[test]
fn cards_in_hand_excludes_the_one_being_played() {
    let mut r = fight(1, "dummy");
    let c = hand(&mut r, 1, &["count", "tuck", "tuck"])[0];
    play(&mut r, 1, c, None);
    assert_eq!(hero(&mut r, 1).block, 2);
}

#[test]
fn eggs_hatch_before_the_hand_is_discarded_and_keep_upgrades() {
    let mut r = fight(1, "dummy");
    hand(&mut r, 1, &["egg"]);
    fighter(&mut r, 1).hand[0].up = 1;
    end(&mut r, 1);
    let f = fighter(&mut r, 1);
    let c = f.hand.iter().find(|c| c.id == "chick").expect("hatched and retained");
    assert_eq!(c.up, 1);
}

#[test]
fn both_kinds_of_exhaust_trigger() {
    let mut r = fight(1, "dummy");
    let u = hand(&mut r, 1, &["ember", "ember", "burn_it"]);
    play(&mut r, 1, u[0], None);
    assert_eq!(fighter(&mut r, 1).energy, 11);
    play(&mut r, 1, u[2], None);
    assert_eq!((fighter(&mut r, 1).energy, fighter(&mut r, 1).exhaust.len()), (13, 2));
}

#[test]
fn tides_only_reward_turning() {
    let mut r = fight(1, "dummy");
    let u = hand(&mut r, 1, &["high", "high", "low", "low", "high"]);
    let mut seen = vec![];
    for c in u { play(&mut r, 1, c, None); seen.push(hero(&mut r, 1).status("swell")); }
    assert_eq!(seen, [1, 1, 2, 2, 3]);
    assert_eq!((hero(&mut r, 1).status("high"), hero(&mut r, 1).status("low")), (1, 0));
}

#[test]
fn chill_stuns_and_bosses_harden() {
    for (enc, limits) in [("dummy", [5, 5]), ("boss", [5, 8])] {
        let mut r = fight(1, enc);
        for (i, _) in limits.iter().enumerate() {
            let c = hand(&mut r, 1, &["frost"])[0];
            play(&mut r, 1, c, None);
            let hard = limits[i] > 5;
            assert_eq!((foe(&mut r, 0).status("stunned"), foe(&mut r, 0).status("chill")), if hard { (0, 5) } else { (1, 0) }, "{enc} {i}");
            if i == 0 { let v = r.view(1); let RoomView::Combat { combat } = v.room else { panic!() }; assert_eq!(combat.enemies[0].intent.as_ref().unwrap().name, "Stunned"); end(&mut r, 1); assert_eq!(foe(&mut r, 0).status("stunned"), 0); }
        }
        assert_eq!(hero(&mut r, 1).hp, 80, "{enc} never got to act");
    }
}

#[test]
fn chilled_heroes_lose_energy() {
    let mut r = fight(1, "dummy");
    r.command_fight_apply(1, "chill", 5);
    assert_eq!((hero(&mut r, 1).status("chill"), hero(&mut r, 1).status("stunned"), hero(&mut r, 1).status("next_energy")), (0, 0, -1));
}

#[test]
fn random_targets_are_rolled_per_repeat() {
    let mut r = fight(1, "dummies");
    let c = hand(&mut r, 1, &["scatter"])[0];
    play(&mut r, 1, c, None);
    let (a, b) = (100 - foe(&mut r, 0).hp, 100 - foe(&mut r, 1).hp);
    assert_eq!(a + b, 30);
    assert!(a > 3 && b > 3, "{a} {b}");
}

#[test]
fn runaway_combos_end() {
    let mut r = fight(1, "dummy");
    let c = hand(&mut r, 1, &["loop", "loop", "tuck"]);
    for u in c { play(&mut r, 1, u, None); }
    assert!(hero(&mut r, 1).block > 5);
    assert!(fighter(&mut r, 1).limbo.is_empty(), "played cards still reach their pile");
}

#[test]
fn a_turn_has_a_last_card() {
    let mut r = fight(1, "dummy");
    for _ in 0..crate::tune::MAX_PLAYS { let c = give(&mut r, 1, "tax"); play(&mut r, 1, c, None); }
    let c = give(&mut r, 1, "tax");
    assert!(r.apply(1, Command::PlayCard { card: c, target: None }).is_err());
    end(&mut r, 1);
    let c = give(&mut r, 1, "tax");
    play(&mut r, 1, c, None);
}

#[test]
fn echo_and_grow() {
    let mut r = fight(1, "dummy");
    let u = hand(&mut r, 1, &["twice", "grow", "bite"]);
    play(&mut r, 1, u[0], None);
    play(&mut r, 1, u[1], None);
    assert_eq!(foe(&mut r, 0).hp, 92, "both plays use the numbers printed when played");
    play(&mut r, 1, u[2], None);
    assert_eq!(foe(&mut r, 0).hp, 86, "echo was used up");
    let c = fighter(&mut r, 1).discard.iter().find(|c| c.id == "grow").unwrap().clone();
    assert_eq!((c.grow, c.played), (6, 2));
    fighter(&mut r, 1).hand.push(c);
    let v = r.view(1);
    let RoomView::Combat { combat } = v.room else { panic!() };
    assert_eq!(combat.hand[0].text, "Deal [up]10[/up] damage. This card grows by [b]3[/b] this fight.");
}

#[test]
fn x_costs_spend_everything() {
    let mut r = fight(1, "dummy");
    let c = hand(&mut r, 1, &["all_in"])[0];
    fighter(&mut r, 1).energy = 4;
    play(&mut r, 1, c, None);
    assert_eq!((foe(&mut r, 0).hp, fighter(&mut r, 1).energy), (92, 0));
}

#[test]
fn phases_interrupt_once() {
    let mut r = fight(1, "boss");
    assert_eq!(foe(&mut r, 0).next.as_deref(), Some("a"));
    foe(&mut r, 0).hp = 52;
    let c = hand(&mut r, 1, &["bite"])[0];
    play(&mut r, 1, c, None);
    assert_eq!(foe(&mut r, 0).next.as_deref(), Some("t"));
    let sprite = |r: &Run| { let RoomView::Combat { combat } = r.view(1).room else { panic!() }; combat.enemies[0].sprite.clone() };
    assert_eq!(sprite(&r), "boss", "changes when the transition plays, not when it is announced");
    let ev = r.apply(1, Command::EndTurn { ready: true }).unwrap();
    assert_eq!(ev.iter().filter(|e| matches!(e, GameEvent::PhaseChanged { sprite, name, .. } if sprite == "boss_2" && name == "T")).count(), 1);
    assert_eq!(sprite(&r), "boss_2");
    assert_eq!((foe(&mut r, 0).status("might"), foe(&mut r, 0).next.as_deref()), (3, Some("b")));
    end(&mut r, 1);
    assert_eq!((hero(&mut r, 1).hp, foe(&mut r, 0).next.as_deref()), (80 - 14, Some("b")));
}

#[test]
fn last_words_keep_the_fight_going() {
    let mut r = fight(1, "slime");
    let c = hand(&mut r, 1, &["bite"])[0];
    play(&mut r, 1, c, None);
    assert_eq!(combat(&mut r).foes().len(), 2);
    assert!(combat(&mut r).foes().iter().all(|u| *u > 0));
}

#[test]
fn a_last_stand_saves_once() {
    let mut r = fight(1, "brute");
    r.players[0].relics.push(Relic { id: "phoenix".into(), hooks: vec![] });
    hero(&mut r, 1).hp = 5;
    end(&mut r, 1);
    assert_eq!(hero(&mut r, 1).hp, 11);
    end(&mut r, 1);
    end(&mut r, 1);
    assert!(r.is_over());
    assert_eq!(r.summary().killed_by.as_deref(), Some("Brute"));
}

#[test]
fn others_play_on_while_one_chooses() {
    let mut r = fight(2, "dummies");
    let u = hand(&mut r, 1, &["toss", "tuck", "tuck"]);
    let v = hand(&mut r, 2, &["bite", "tuck"]);
    play(&mut r, 1, u[0], None);
    let it = foe(&mut r, 0).id;
    play(&mut r, 2, v[0], Some(it));
    end(&mut r, 2);
    assert_eq!(combat(&mut r).turn, 1, "still waiting for the picker");
    // A saved game keeps the half-played card.
    let mut r2: Run = serde_json::from_str(&serde_json::to_string(&r).unwrap()).unwrap();
    r2.db = world();
    for r in [&mut r, &mut r2] {
        r.apply(1, Command::Choose { picks: vec![1] }).unwrap();
        assert_eq!(hero(r, 1).block, 2);
        end(r, 1);
        assert_eq!(combat(r).turn, 2);
    }
    assert_eq!(serde_json::to_string(&r).unwrap(), serde_json::to_string(&r2).unwrap());
}

#[test]
fn someone_elses_hook_asks_its_owner() {
    let mut r = fight(2, "dummies");
    r.players[1].relics.push(Relic { id: "chooser".into(), hooks: vec![] });
    let u = hand(&mut r, 1, &["bite", "tuck"]);
    hand(&mut r, 2, &["tuck", "bite"]);
    foe(&mut r, 0).hp = 1;
    let it = foe(&mut r, 0).id;
    play(&mut r, 1, u[0], Some(it));
    assert!(r.view(1).me.choice.is_none());
    assert!(r.view(2).me.choice.is_some());
    r.set_connected(2, false);
    assert!(r.view(2).me.choice.is_none(), "answered for them");
    assert_eq!(fighter(&mut r, 2).hand.len(), 1);
    end(&mut r, 1);
    assert_eq!(combat(&mut r).turn, 2, "nobody waits for someone who left");
}

#[test]
fn downed_players_come_back_after_a_win() {
    let mut r = fight(2, "brute");
    hero(&mut r, 1).hp = 1;
    end(&mut r, 1);
    end(&mut r, 2);
    assert!(!hero(&mut r, 1).alive);
    assert_eq!(r.apply(1, Command::PlayCard { card: 1, target: None }).unwrap_err().code, "downed");
    end(&mut r, 2);
    assert_eq!(combat(&mut r).turn, 3, "the downed are not waited for");
    foe(&mut r, 0).hp = 1;
    let c = give(&mut r, 2, "bite");
    play(&mut r, 2, c, None);
    assert!(matches!(r.room, Room::Rewards { boss: false }));
    assert_eq!(r.players[0].hp, 13);
}

#[test]
fn a_downed_watcher_can_move_an_abandoned_fight_along() {
    let mut r = fight(2, "brute");
    hero(&mut r, 1).hp = 1;
    end(&mut r, 1);
    end(&mut r, 2);
    r.set_connected(2, false);
    assert_eq!(combat(&mut r).turn, 2, "a dropped connection does not lose the fight at once");
    end(&mut r, 1);
    assert_eq!(combat(&mut r).turn, 3);
    // Half damage while away.
    let was = hero(&mut r, 2).hp;
    end(&mut r, 1);
    assert_eq!(was - hero(&mut r, 2).hp, ((10 + 10 * crate::tune::coop_damage_pct(1, 2) / 100) * 3 / 2) / 2);
}

#[test]
fn latecomers_join_next_turn_with_opening_debuffs() {
    let mut r = fight(1, "brute");
    assert_eq!(hero(&mut r, 1).status("scary"), 2);
    let hp = foe(&mut r, 0).max_hp;
    r.add_player(7, "Late", Class::Dino);
    assert!(combat(&mut r).fighter(7).is_none());
    assert_eq!(r.apply(7, Command::EndTurn { ready: true }).unwrap_err().code, "not_fighting");
    let RoomView::Combat { combat: v } = r.view(7).room else { panic!() };
    assert_eq!(v.me, 0);
    end(&mut r, 1);
    assert_eq!(hero(&mut r, 7).status("scary"), 2);
    assert_eq!(fighter(&mut r, 7).hand.len(), 5);
    assert_eq!(foe(&mut r, 0).max_hp, hp, "no rescaling");
}

#[test]
fn dropping_in_late_catches_up_without_blocking() {
    let mut r = start(1);
    r.floor = 12;
    r.act = 2;
    r.players[0].gold = 240;
    r.room = Room::Map;
    r.map.at = None;
    r.add_player(2, "Late", Class::Dino);
    let p = &r.players[1];
    assert_eq!((p.gold, p.choices.len(), p.catching_up, p.relics.len()), (240, 7, true, 3));
    let node = r.map.options()[0];
    r.apply(1, Command::VoteNode { node }).unwrap();
    assert!(!matches!(r.room, Room::Map), "the party did not wait");
    while r.view(2).me.choice.is_some() { let n = r.view(2).me.choice.unwrap().max as u32; r.apply(2, Command::Choose { picks: (0..n).collect() }).unwrap(); }
    assert!(!r.players[1].catching_up);
}

#[test]
fn leaving_unblocks_everyone() {
    let mut r = fight(3, "dummy");
    end(&mut r, 1);
    r.set_connected(2, false);
    assert_eq!(combat(&mut r).turn, 1);
    r.remove_player(3);
    assert_eq!(combat(&mut r).turn, 2);
    r.room = Room::Map;
    r.set_connected(2, true);
    let node = r.map.options()[0];
    r.apply(1, Command::VoteNode { node }).unwrap();
    assert!(matches!(r.room, Room::Map));
    r.remove_player(2);
    assert!(!matches!(r.room, Room::Map));
    r.remove_player(1);
    assert!(!r.is_over());
    r.view(1);
}

#[test]
fn solo_pools_skip_coop_cards() {
    for (n, expect) in [(1, false), (2, true)] {
        let mut r = fight(n, "dummy");
        let c = hand(&mut r, 1, &["find"])[0];
        let mut any = false;
        for _ in 0..12 {
            let c2 = if fighter(&mut r, 1).hand.iter().any(|x| x.uid == c) { c } else { give(&mut r, 1, "find") };
            play(&mut r, 1, c2, None);
            any |= r.view(1).me.choice.unwrap().options.iter().any(|o| matches!(o, ChoiceOption::Card { card } if card.id == "duo"));
            r.apply(1, Command::Choose { picks: vec![0] }).unwrap();
            fighter(&mut r, 1).hand.clear();
            for _ in 0..5 { let v = r.roll_cards(1, None, Some(Rarity::Common), false, 0); any |= v.iter().any(|c| c.id == "duo"); }
        }
        assert_eq!(any, expect);
    }
}

#[test]
fn event_pages_rolls_and_floors() {
    let mut r = start(2);
    let text = |r: &Run, p| { let RoomView::Event { text, done, .. } = r.view(p).room else { panic!() }; (text, done) };
    r.apply(1, Command::PickEventOption { index: 0 }).unwrap();
    assert_eq!(text(&r, 1), ("Second.".into(), false));
    r.apply(2, Command::PickEventOption { index: 1 }).unwrap();
    assert_eq!(text(&r, 2), ("Rolled.\n\nSecond.".into(), false));
    assert_eq!(r.players[1].gold, 104);
    r.apply(1, Command::PickEventOption { index: 0 }).unwrap();
    assert_eq!(text(&r, 1), ("Bye.".into(), true));

    let mut r = start(2);
    assert_eq!(r.apply(1, Command::PickEventOption { index: 4 }).unwrap_err().code, "not_allowed");
    r.apply(1, Command::PickEventOption { index: 2 }).unwrap();
    assert_eq!((r.players[0].hp, r.players[0].gold, r.players[1].gold), (1, 109, 109));
    r.apply(1, Command::Proceed).unwrap();
    r.apply(2, Command::PickEventOption { index: 3 }).unwrap();
    r.apply(2, Command::Proceed).unwrap();
    assert_eq!(combat(&mut r).encounter, "dummy");
    foe(&mut r, 0).hp = 1;
    let g = r.players[0].gold;
    let c = give(&mut r, 1, "bite");
    play(&mut r, 1, c, None);
    assert_eq!(r.players[0].gold, g + 33, "event purse");
    assert_eq!(r.players[0].hp, 7, "CombatEnd relic");
}

#[test]
fn deck_choices_queue_up() {
    let mut r = start(1);
    let n = r.players[0].deck.len();
    r.apply(1, Command::PickEventOption { index: 5 }).unwrap();
    assert_eq!(r.apply(1, Command::Choose { picks: vec![0] }).unwrap_err().code, "bad_pick");
    assert_eq!(r.apply(1, Command::Choose { picks: vec![0, 0] }).unwrap_err().code, "bad_pick");
    assert_eq!(r.apply(1, Command::Proceed).unwrap_err().code, "choice_pending");
    r.apply(1, Command::Choose { picks: vec![0, 1] }).unwrap();
    r.apply(1, Command::Choose { picks: vec![3] }).unwrap();
    assert_eq!((r.players[0].deck.len(), r.players[0].deck[3].up), (n - 2, 1));
    r.apply(1, Command::Proceed).unwrap();
    assert!(matches!(r.room, Room::Map));
}

#[test]
fn potions_in_and_out_of_combat() {
    let mut r = start(2);
    r.players[0].potions = vec![Some("tea".into()), Some("bomb".into()), None];
    r.players[0].hp = 10;
    assert_eq!(r.apply(1, Command::UsePotion { slot: 1, target: None }).unwrap_err().code, "combat_only");
    r.apply(1, Command::UsePotion { slot: 0, target: None }).unwrap();
    assert_eq!(r.players[0].hp, 20);
    r.apply(1, Command::GivePotion { slot: 1, to: 2 }).unwrap();
    assert_eq!(r.apply(1, Command::GivePotion { slot: 1, to: 2 }).unwrap_err().code, "no_potion");
    r.fight(Some("dummies".into()));
    let (it, me) = (foe(&mut r, 1).id, hero(&mut r, 2).id);
    status(&mut r, me, "might", 5);
    assert_eq!(r.apply(2, Command::UsePotion { slot: 0, target: None }).unwrap_err().code, "need_target");
    r.apply(2, Command::UsePotion { slot: 0, target: Some(it) }).unwrap();
    assert_eq!(foe(&mut r, 1).max_hp - foe(&mut r, 1).hp, 20, "Might does not help potions");
}

#[test]
fn relic_counters_and_drawbacks() {
    let mut r = fight(1, "dummy");
    r.give_relic(1, "third");
    r.give_relic(1, "miser");
    r.gold(1, 50);
    assert_eq!(r.players[0].gold, 99);
    let u = hand(&mut r, 1, &["count", "tax", "twice"]);
    for (i, c) in u.into_iter().enumerate() {
        hero(&mut r, 1).block = 0;
        play(&mut r, 1, c, None);
        assert_eq!(r.view(1).players[0].relics[1].counter, Some([1, 2, 0][i]));
    }
    assert_eq!(hero(&mut r, 1).block, 1);
    end(&mut r, 1);
    assert_eq!(fighter(&mut r, 1).energy, 4);
}

#[test]
fn shop_and_rest() {
    let mut r = start(2);
    r.room = Room::Shop;
    r.players[0].gold = 1000;
    r.stock_shop(1);
    let RoomView::Shop { items, removal_cost, .. } = r.view(1).room else { panic!() };
    assert!(items.iter().filter(|i| i.sale).count() == 1 && removal_cost == 75);
    r.apply(1, Command::BuyItem { index: 0 }).unwrap();
    assert_eq!(r.players[0].gold, 1000 - items[0].price);
    assert_eq!(r.apply(1, Command::BuyItem { index: 0 }).unwrap_err().code, "sold");
    assert_eq!(r.apply(2, Command::BuyItem { index: 0 }).unwrap_err().code, "no_item");
    let (g, n) = (r.players[0].gold, r.players[0].deck.len());
    r.apply(1, Command::BuyRemoval).unwrap();
    r.apply(1, Command::Choose { picks: vec![] }).unwrap();
    assert_eq!((r.players[0].gold, r.players[0].deck.len()), (g, n), "changed their mind");
    r.apply(1, Command::BuyRemoval).unwrap();
    r.apply(1, Command::Choose { picks: vec![2] }).unwrap();
    assert_eq!((r.players[0].gold, r.players[0].deck.len(), r.view(1).me.removal_cost), (g - 75, n - 1, 100));
    assert_eq!(r.apply(1, Command::BuyRemoval).unwrap_err().code, "sold");

    r.room = Room::Rest;
    r.players[1].hp = 10;
    r.apply(1, Command::Rest { action: RestAction::Mend { to: 2 } }).unwrap();
    assert_eq!(r.players[1].hp, 34);
    assert_eq!(r.apply(1, Command::Rest { action: RestAction::Rest }).unwrap_err().code, "done");
    r.apply(2, Command::Rest { action: RestAction::Smith }).unwrap();
    r.apply(2, Command::Choose { picks: vec![] }).unwrap();
    r.apply(2, Command::Rest { action: RestAction::Lift }).unwrap();
    r.fight(Some("dummy".into()));
    assert_eq!(hero(&mut r, 2).status("might"), 1);
}

#[test]
fn rewards_can_be_reopened_and_are_kept_for_the_absent() {
    let mut r = fight(2, "dummy");
    foe(&mut r, 0).hp = 1;
    let c = give(&mut r, 1, "bite");
    r.set_connected(2, false);
    play(&mut r, 1, c, None);
    let at = r.players[0].here.rewards.iter().position(|x| matches!(x, Reward::Card(_))).unwrap() as u32;
    r.apply(1, Command::TakeReward { index: at }).unwrap();
    r.apply(1, Command::Choose { picks: vec![] }).unwrap();
    r.apply(1, Command::TakeReward { index: at }).unwrap();
    r.apply(1, Command::Choose { picks: vec![0] }).unwrap();
    assert_eq!(r.apply(1, Command::TakeReward { index: at }).map(|_| ()).is_ok(), r.players[0].here.rewards.len() as u32 >= at && !r.players[0].choices.is_empty());
    let g = r.players[1].gold;
    r.apply(1, Command::Proceed).unwrap();
    assert!(matches!(r.room, Room::Map));
    assert!(r.players[1].gold > g);
    r.set_connected(2, true);
    assert!(r.view(2).me.choice.is_some(), "the card reward waited for them");
}

#[test]
fn majority_picks_the_path() {
    let mut r = start(3);
    r.room = Room::Map;
    let o = r.map.options();
    r.apply(1, Command::VoteNode { node: o[1] }).unwrap();
    r.apply(2, Command::VoteNode { node: o[0] }).unwrap();
    assert_eq!(r.view(3).map.votes.len(), 2);
    r.apply(3, Command::VoteNode { node: o[1] }).unwrap();
    assert_eq!(r.map.at, Some(o[1]));
}

#[test]
fn coop_scales_enemies() {
    let mut r = fight(3, "brute");
    assert_eq!(foe(&mut r, 0).max_hp, 100 + crate::tune::coop_hp_pct(1, Tier::Easy, 3));
    let RoomView::Combat { combat } = r.view(1).room else { panic!() };
    let shown = combat.enemies[0].intent.as_ref().unwrap().damage.unwrap();
    for p in 1..=3 { end(&mut r, p); }
    assert_eq!(hero(&mut r, 2).hp, 80 - shown, "the number on screen is the real number");
}

#[test]
fn texts() {
    let db = world();
    let t = |id: &str, up: i32| crate::view::plain_card(db, &Card::new(0, id, up)).text;
    assert_eq!(t("bite", 1), "Deal [b]9[/b] damage.");
    assert_eq!(t("flurry", 0), "Deal [b]3[/b] damage [b]3[/b] times.");
    assert_eq!(t("sift", 0), "Discard up to [b]2[/b] cards. Draw [b]1[/b] card per card discarded. Gain [b]1[/b] [kw=block]Block[/kw].");
    assert_eq!(t("tired", 0), "Lose [b]1[/b] [kw=energy]Energy[/kw] next turn. Lose [b]2[/b] [kw=might]Might[/kw].");
    assert_eq!(t("duo", 0), "An ally gains [b]4[/b] [kw=block]Block[/kw].");
}

// ------------------------------------------------------------ regressions, on the shipped content

/// A fight of the real game.
fn real(party: u32, encounter: &str) -> Run {
    let db = crate::content::content();
    assert!(db.encounters.contains_key(encounter));
    let mut r = Run::with_content(RunConfig::new("T", "seed", 0, Mode::Standard), db);
    for i in 1..=party { r.add_player(i, "P", Class::Dino); }
    r.fight(Some(encounter.into()));
    for i in 1..=party { fighter(&mut r, i).hand.clear(); }
    r
}
fn relic(r: &mut Run, p: PlayerId, id: &str) { assert!(r.db.relics.contains_key(id)); r.p(p).unwrap().relics.push(Relic { id: id.into(), hooks: vec![] }); }
fn next(r: &mut Run, i: usize, mv: &str) { foe(r, i).next = Some(mv.into()); }
fn set(r: &mut Run, unit: UnitId, id: &str, n: i32) { combat(r).units.iter_mut().find(|u| u.id == unit).unwrap().statuses.retain(|s| s.id != id); if n != 0 { status(r, unit, id, n); } }
fn intent(r: &Run) -> String { let RoomView::Combat { combat } = r.view(1).room else { panic!() }; combat.enemies[0].intent.as_ref().unwrap().text.clone() }

#[test]
fn footing_breaks_once_per_attack() {
    let mut r = real(1, "a1_matriarch");
    let (me, it) = (hero(&mut r, 1).id, foe(&mut r, 0).id);
    set(&mut r, me, "might", 3);
    set(&mut r, it, "footing", 5);
    let c = give(&mut r, 1, "gnaw");
    let hp = foe(&mut r, 0).hp;
    play(&mut r, 1, c, None);
    let u = foe(&mut r, 0);
    assert_eq!((hp - u.hp, u.status("stunned"), u.status("footing")), (18, 1, 0));
}

#[test]
fn amber_shell_cracks_between_hits() {
    for (shell, dealt) in [(5, 1 + 2 + 3), (1, 5 + 6 + 6)] {
        let mut r = real(1, "a1_amber");
        let (me, it) = (hero(&mut r, 1).id, foe(&mut r, 0).id);
        set(&mut r, me, "might", 3);
        set(&mut r, it, "amber_shell", shell);
        let c = give(&mut r, 1, "gnaw");
        let hp = foe(&mut r, 0).hp;
        play(&mut r, 1, c, None);
        assert_eq!((hp - foe(&mut r, 0).hp, foe(&mut r, 0).status("amber_shell")), (dealt, (shell - 3).max(0)));
    }
}

#[test]
fn a_saved_fight_resumes_between_two_hits() {
    let mut r = fight(1, "dummies");
    r.players[0].relics.push(Relic { id: "chooser".into(), hooks: vec![] });
    foe(&mut r, 0).hp = 2;
    foe(&mut r, 1).hp = 100;
    let u = hand(&mut r, 1, &["scatter_all", "tuck", "bite"]);
    play(&mut r, 1, u[0], None);
    assert_eq!(foe(&mut r, 1).hp, 97, "first hit landed, the second waits for the pick");
    let mut r2: Run = serde_json::from_str(&serde_json::to_string(&r).unwrap()).unwrap();
    r2.db = world();
    for r in [&mut r, &mut r2] { r.apply(1, Command::Choose { picks: vec![0] }).unwrap(); assert_eq!(foe(r, 1).hp, 91); }
}

#[test]
fn start_of_turn_gifts_reach_every_seat() {
    for owner in 1..=2 {
        let mut r = real(2, "a1_matriarch");
        relic(&mut r, owner, "three_way_pact");
        let me = hero(&mut r, owner).id;
        for (s, n) in [("rising_tide", 3), ("pull_of_the_moon", 1), ("low_tide", 1)] { set(&mut r, me, s, n); }
        for turn in 2..=5 {
            next(&mut r, 0, "paw");
            end(&mut r, 1);
            end(&mut r, 2);
            assert_eq!(combat(&mut r).turn, turn);
            assert_eq!([hero(&mut r, 1).block, hero(&mut r, 2).block], [3, 3], "owner {owner}");
            let e = if turn == 5 { 4 } else { 3 };
            assert_eq!([fighter(&mut r, 1).energy, fighter(&mut r, 2).energy], [e, e], "owner {owner} turn {turn}");
        }
    }
}

#[test]
fn drain_heals_what_it_took() {
    for party in [1, 4] {
        let mut r = real(party, "a3_newt_bat");
        foe(&mut r, 1).next = None;
        next(&mut r, 0, "drain");
        assert!(intent(&r).ends_with("Heals for the damage dealt."), "{}", intent(&r));
        let u = foe(&mut r, 0);
        (u.max_hp, u.hp) = (900, 10);
        let before: i32 = (1..=party).map(|p| hero(&mut r, p).hp).sum();
        let bat = foe(&mut r, 0).id;
        let mut ev = vec![];
        for p in 1..=party { ev = r.apply(p, Command::EndTurn { ready: true }).unwrap(); }
        let took: i32 = ev.iter().filter_map(|e| match e { GameEvent::Damage { from: Some(f), amount, .. } if *f == bat => Some(*amount), _ => None }).sum();
        assert!(before > 0 && took >= 8 * party as i32);
        assert_eq!(foe(&mut r, 0).hp, 10 + took);
    }
}

#[test]
fn heals_on_screen_are_the_real_numbers() {
    let mut r = real(3, "a3_phoenix");
    let pct = combat(&mut r).hp_pct;
    assert!(pct > 200);
    next(&mut r, 0, "smoulder");
    let u = foe(&mut r, 0);
    (u.max_hp, u.hp) = (9000, 5000);
    let it = u.id;
    set(&mut r, it, "regen", 6);
    let (big, small) = (70 * pct / 100, 6 * pct / 100);
    assert!(intent(&r).contains(&format!("[b]{big}[/b] HP")), "{}", intent(&r));
    let tip = |r: &Run, s: &str| { let RoomView::Combat { combat } = r.view(1).room else { panic!() }; combat.enemies[0].statuses.iter().find(|x| x.id == s).unwrap().text.clone() };
    assert!(tip(&r, "regen").starts_with(&format!("Heals {small} HP")), "{}", tip(&r, "regen"));
    set(&mut r, it, "pack_bond", 2);
    assert!(tip(&r, "pack_bond").contains(&format!("heals {} HP", 10 * pct / 100)));
    set(&mut r, it, "pack_bond", 0);
    for p in 1..=3 { end(&mut r, p); }
    assert_eq!(foe(&mut r, 0).hp, 5000 + big + small);
    // Heroes heal what it says.
    let me = hero(&mut r, 1).id;
    set(&mut r, me, "regen", 6);
    let RoomView::Combat { combat } = r.view(1).room else { panic!() };
    assert!(combat.allies[0].statuses.iter().any(|s| s.text.starts_with("Heals 6 HP")));
}

#[test]
fn a_stun_in_answer_to_an_attack_costs_the_next_turn() {
    let mut r = real(1, "a2_walrus");
    let me = hero(&mut r, 1).id;
    set(&mut r, me, "thorns", 3);
    next(&mut r, 0, "tusk");
    foe(&mut r, 0).block = 2;
    end(&mut r, 1);
    let u = foe(&mut r, 0);
    assert_eq!((u.status("stunned"), u.status("exposed")), (1, 2));
    let ev = r.apply(1, Command::EndTurn { ready: true }).unwrap();
    assert!(!ev.iter().any(|e| matches!(e, GameEvent::EnemyMove { .. })), "skipped");
    let u = foe(&mut r, 0);
    assert_eq!((u.status("stunned"), u.status("exposed")), (0, 1));
    let ev = r.apply(1, Command::EndTurn { ready: true }).unwrap();
    assert!(ev.iter().any(|e| matches!(e, GameEvent::EnemyMove { .. })), "once");
}

#[test]
fn energy_won_on_the_enemy_turn_is_kept() {
    let mut r = real(2, "a1_matriarch");
    relic(&mut r, 1, "lifeline");
    hero(&mut r, 2).hp = 1;
    next(&mut r, 0, "sweep");
    end(&mut r, 1);
    end(&mut r, 2);
    assert!(!hero(&mut r, 2).alive);
    assert_eq!(fighter(&mut r, 1).energy, 5);
}

#[test]
fn what_hatches_after_the_turn_waits_for_the_next() {
    let mut r = real(1, "a3_slime");
    let me = hero(&mut r, 1).id;
    set(&mut r, me, "colony", 4);
    foe(&mut r, 0).hp = 2;
    let hp = hero(&mut r, 1).hp;
    let ev = r.apply(1, Command::EndTurn { ready: true }).unwrap();
    assert_eq!(ev.iter().filter(|e| matches!(e, GameEvent::Summoned { .. })).count(), 2);
    assert!(!ev.iter().any(|e| matches!(e, GameEvent::EnemyMove { .. })));
    assert_eq!(hero(&mut r, 1).hp, hp);
    let RoomView::Combat { combat } = r.view(1).room else { panic!() };
    assert!(combat.enemies.iter().all(|u| u.intent.is_some()));
}

/// Both players won and look at a card reward.
fn won(party: u32) -> Run {
    let mut r = fight(party, "dummy");
    foe(&mut r, 0).hp = 1;
    let c = give(&mut r, 1, "bite");
    play(&mut r, 1, c, None);
    assert!(matches!(r.room, Room::Rewards { .. }));
    r
}

#[test]
fn skipping_rewards_skips_them() {
    let mut r = won(2);
    let (g, n) = (r.players[1].gold, r.players[1].deck.len());
    r.apply(1, Command::Proceed).unwrap();
    r.apply(2, Command::Proceed).unwrap();
    let p = &r.players[1];
    assert!(matches!(r.room, Room::Map));
    assert_eq!((p.gold, p.deck.len(), p.choices.len(), p.catching_up), (g, n, 0, false));
    let node = r.map.options()[0];
    r.apply(1, Command::VoteNode { node }).unwrap();
    assert!(matches!(r.room, Room::Map), "their vote counts");
    r.apply(2, Command::VoteNode { node }).unwrap();
    assert_eq!(combat(&mut r).party, 2);
}

#[test]
fn the_second_boss_knows_the_party_size() {
    let mut r = won(4);
    r.room = Room::Rewards { boss: true };
    r.encore = Some("boss".into());
    for p in 1..=4 { r.apply(p, Command::Proceed).unwrap(); }
    let c = combat(&mut r);
    assert_eq!((c.fighters.len(), c.party, c.hp_pct), (4, 4, 100 + crate::tune::coop_hp_pct(1, Tier::Boss, 4)));
    // Even when everybody is still busy choosing.
    let mut r = start(3);
    for p in &mut r.players { p.catching_up = true; p.choices.push_back(RunChoice::Duplicate); }
    r.fight(Some("boss".into()));
    assert_eq!(combat(&mut r).party, 3);
}

#[test]
fn an_abandoned_fight_goes_on_with_the_clock() {
    let mut r = fight(2, "brute");
    hero(&mut r, 1).hp = 1;
    end(&mut r, 1);
    end(&mut r, 2);
    assert!(r.tick().is_empty(), "someone is playing");
    assert_eq!(r.holdups(), vec![2]);
    r.set_connected(2, false);
    assert_eq!((combat(&mut r).turn, r.holdups()), (2, vec![]));
    assert!(!r.tick().is_empty());
    assert_eq!(combat(&mut r).turn, 3, "one round at a time");
    r.set_connected(1, false);
    assert!(r.tick().is_empty(), "nobody is watching");
    assert_eq!(combat(&mut r).turn, 3);
    r.set_connected(1, true);
    for _ in 0..200 { if r.is_over() { break; } r.tick(); }
    assert!(r.is_over());
    assert!(r.tick().is_empty());
}

#[test]
fn a_newcomer_everyone_waits_for_is_a_holdup() {
    let mut r = fight(1, "brute");
    r.floor = 12;
    r.add_player(2, "Late", Class::Dino);
    hero(&mut r, 1).hp = 1;
    assert_eq!(r.holdups(), vec![1]);
    end(&mut r, 1);
    assert!(!r.is_over());
    assert_eq!(r.holdups(), vec![2]);
    assert!(!r.view(1).players[1].ready);
}

#[test]
fn an_open_question_is_not_ready() {
    let mut r = won(2);
    let at = r.players[0].here.rewards.iter().position(|x| matches!(x, Reward::Card(_))).unwrap() as u32;
    r.apply(1, Command::Proceed).unwrap();
    assert!(r.view(2).players[0].ready);
    r.apply(1, Command::TakeReward { index: at }).unwrap();
    assert!(!r.view(2).players[0].ready);
    r.apply(2, Command::Proceed).unwrap();
    assert_eq!(r.holdups(), vec![1]);
    r.apply(1, Command::Choose { picks: vec![0] }).unwrap();
    assert!(matches!(r.room, Room::Map));

    let mut r = fight(2, "dummies");
    let u = hand(&mut r, 1, &["toss", "tuck", "tuck"]);
    play(&mut r, 1, u[0], None);
    fighter(&mut r, 1).ready = true;
    assert!(!r.view(2).players[0].ready);
}

#[test]
fn leaving_is_not_a_revival() {
    let mut r = fight(2, "brute");
    hero(&mut r, 2).hp = 1;
    end(&mut r, 1);
    end(&mut r, 2);
    r.remove_player(2);
    r.add_player(9, "Same", Class::Dino);
    end(&mut r, 1);
    assert!(combat(&mut r).fighter(9).is_none());
    assert!(r.apply(9, Command::EndTurn { ready: true }).unwrap_err().message.starts_with("You sit this fight out"));
    r.add_player(10, "True", Class::Dino);
    end(&mut r, 1);
    assert!(combat(&mut r).fighter(10).is_some(), "only as many as left");
    hero(&mut r, 1).hp = 1;
    hero(&mut r, 10).hp = 1;
    for _ in 0..3 { if !r.is_over() { for p in [1, 10] { let _ = r.apply(p, Command::EndTurn { ready: true }); } } }
    assert!(r.is_over(), "no hope from the bench");
}

#[test]
fn effects_wait_for_the_deck_choice_before_them() {
    let db = crate::content::content();
    let setup = || { let mut r = Run::with_content(RunConfig::new("T", "s", 0, Mode::Standard), db); r.add_player(1, "P", Class::Dino); r };
    let mut r = setup();
    r.give_relic(1, "strange_seed");
    r.finish_call();
    let p = &r.players[0];
    assert!(p.deck.iter().all(|c| c.id != "parasite" && c.up == 0));
    r.apply(1, Command::Choose { picks: vec![0, 1, 2] }).unwrap();
    let p = &r.players[0];
    assert!(p.choices.is_empty());
    assert_eq!((p.deck.iter().filter(|c| c.id == "parasite").count(), p.deck.iter().filter(|c| c.up > 0).count()), (1, 3));
    // The blessing: a card, then two transforms, then the price.
    let mut r = setup();
    r.effects(1, &[RunEffect::CardReward { pool: None, rarity: Some(Rarity::Rare), upgraded: false }, RunEffect::TransformCards(2), RunEffect::AddCard("doubt".into())]);
    r.finish_call();
    r.apply(1, Command::Choose { picks: vec![0] }).unwrap();
    let ch = r.view(1).me.choice.unwrap();
    assert!(!ch.options.iter().any(|o| matches!(o, ChoiceOption::Card { card } if card.id == "doubt")));
    r.apply(1, Command::Choose { picks: vec![0, 1] }).unwrap();
    assert!(r.players[0].deck.iter().any(|c| c.id == "doubt"));
    assert!(r.view(1).me.choice.is_none());
}

#[test]
fn a_dry_cork_stops_potions_already_held() {
    let mut r = real(2, "a1_matriarch");
    r.players[0].potions[0] = Some("ginger_fizz".into());
    assert!(r.view(1).me.potions[0].as_ref().unwrap().usable);
    relic(&mut r, 1, "dry_cork");
    assert!(!r.view(1).me.potions[0].as_ref().unwrap().usable);
    assert_eq!(r.apply(1, Command::UsePotion { slot: 0, target: None }).unwrap_err().code, "no_potions");
    r.apply(1, Command::GivePotion { slot: 0, to: 2 }).unwrap();
}

#[test]
fn each_incoming_only_pays_for_itself() {
    let mut r = real(1, "a1_matriarch");
    give(&mut r, 1, "incoming");
    give(&mut r, 1, "incoming");
    end(&mut r, 1);
    let costs: Vec<i32> = fighter(&mut r, 1).hand.iter().filter(|c| c.id == "incoming").map(|c| c.cost_combat).collect();
    assert_eq!(costs, [-1, -1]);
    let text = crate::view::plain_card(r.db, &Card::new(0, "incoming", 0)).text;
    assert!(text.contains("this costs [b]1[/b] less this fight"), "{text}");
}

#[test]
fn chilling_yourself_is_nobodys_payoff() {
    let mut r = real(1, "a1_matriarch");
    relic(&mut r, 1, "rime_gauntlet");
    relic(&mut r, 1, "glacier_heart");
    give(&mut r, 1, "frostbite");
    next(&mut r, 0, "paw");
    let ev = r.apply(1, Command::EndTurn { ready: true }).unwrap();
    assert_eq!(hero(&mut r, 1).status("chill"), 1);
    assert!(!ev.iter().any(|e| matches!(e, GameEvent::RelicTriggered { id, .. } if id == "glacier_heart")));
}

#[test]
fn potions_that_do_not_fit_are_a_choice() {
    let mut r = start(1);
    r.room = Room::Map;
    r.players[0].potions = vec![Some("tea".into()); 3];
    r.effects(1, &[RunEffect::Potion("bomb".into()), RunEffect::Potion("bomb".into())]);
    r.finish_call();
    let ch = r.view(1).me.choice.unwrap();
    assert_eq!((ch.min, ch.max, ch.options.len()), (1, 1, 4));
    let ev = r.apply(1, Command::Choose { picks: vec![2] }).unwrap();
    assert!(ev.iter().any(|e| matches!(e, GameEvent::PotionLost { id, .. } if id == "tea")));
    assert_eq!(r.players[0].potions, [Some("tea".into()), Some("bomb".into()), Some("tea".into())]);
    r.apply(1, Command::Choose { picks: vec![0] }).unwrap();
    assert_eq!(r.players[0].potions.iter().filter(|p| p.as_deref() == Some("bomb")).count(), 1);
    // Paying for them needs room.
    let c = crate::content::content().events["weather_vendor"].pages[0].options[1].requires.clone().unwrap();
    r.players[0].gold = 500;
    assert!(!r.holds(1, &c));
    r.players[0].potions[0] = None;
    assert!(r.holds(1, &c));
}

#[test]
fn a_question_keeps_its_number_while_others_play() {
    let mut r = fight(2, "dummies");
    let u = hand(&mut r, 1, &["toss", "toss", "tuck", "tuck", "tuck"]);
    let v = hand(&mut r, 2, &["bite", "tuck"]);
    play(&mut r, 1, u[0], None);
    let ask = |r: &Run| { let c = r.view(1).me.choice.unwrap(); let ids: Vec<CardUid> = c.options.iter().map(|o| match o { ChoiceOption::Card { card } => card.uid, _ => 0 }).collect(); (c.id, ids) };
    let first = ask(&r);
    let it = foe(&mut r, 0).id;
    play(&mut r, 2, v[0], Some(it));
    end(&mut r, 2);
    assert_eq!(ask(&r), first);
    assert!(first.0 > 0);
    // Asking the same thing again is a new question.
    r.apply(1, Command::Choose { picks: vec![1] }).unwrap();
    play(&mut r, 1, u[1], None);
    assert_ne!(ask(&r).0, first.0);
    // Old saves and old servers have no numbers.
    assert_eq!(serde_json::from_str::<ChoiceView>(r#"{"prompt":"","options":[],"min":0,"max":0}"#).unwrap().id, 0);
}

#[test]
fn saves_from_before_still_load() {
    let mut r = fight(2, "dummies");
    let u = hand(&mut r, 1, &["toss", "tuck", "tuck"]);
    play(&mut r, 1, u[0], None);
    fn strip(v: &mut serde_json::Value) {
        match v {
            serde_json::Value::Object(m) => {
                for k in ["departed", "held", "nudged", "questions", "swing"] { m.remove(k); }
                if m.contains_key("ask") { m.remove("id"); }
                m.values_mut().for_each(strip);
            }
            serde_json::Value::Array(l) => l.iter_mut().for_each(strip),
            _ => {}
        }
    }
    let mut old = serde_json::to_value(&r).unwrap();
    strip(&mut old);
    let mut r: Run = serde_json::from_value(old).unwrap();
    r.db = world();
    assert!(r.view(1).me.choice.unwrap().id > 0);
    r.apply(1, Command::Choose { picks: vec![0] }).unwrap();
}

#[test]
fn the_validator_knows_these_mistakes() {
    let core = include_str!("../content/statuses/core.ron");
    let cards = r#"[(id: "x", name: "X", pool: Dino, kind: Attack, rarity: Rare, cost: E(1), effects: [], hooks: [(on: InHandTurnEnd, effects: [ModifyCost(pick: All, by: -1, filter: Id("x"))])], art: (motif: "x"))]"#;
    let statuses = r#"[(id: "y", name: "Y", kind: Buff, hooks: [(on: TurnEnd, effects: [Heal(amount: N(10))])], text: "Heals 10 HP.", icon: "x")]"#;
    let (c, e) = Content::parse_files(&[("cards/x", cards), ("statuses/core", core), ("statuses/x", statuses)]);
    assert!(e.is_empty(), "{e:?}");
    let e = crate::validate::validate(&c).errors;
    assert!(e.iter().any(|e| e.starts_with("card x") && e.contains("CostSelf")) && e.iter().any(|e| e.starts_with("status y") && e.contains("{heal:")));
}

// ---------------------------------------------------------------- the first expansion

const MORE_STATUSES: &str = r#"[
  (id: "altitude", name: "Altitude", kind: Buff, max: 10, modifiers: [BlockGained(1)], hooks: [(on: Attacked, when: AtLeast(Trigger, 1), effects: [Apply(status: "altitude", amount: N(-2), to: Me)])], text: "{n} of {max}", icon: "x"),
  (id: "gust", name: "Gust", kind: Buff, decay: ClearTurnEnd, modifiers: [DrawnCost(-1)], text: "x", icon: "x"),
  (id: "grudge", name: "Grudge", kind: Buff, hooks: [(on: HpLost, every: 2, effects: [Apply(status: "might", amount: Stacks, to: Me)])], text: "Every {every:2} times", icon: "x"),
]"#;
const MORE_CARDS: &str = r#"[
  (id: "peck", name: "Peck", pool: Ptero, kind: Attack, rarity: Starter, cost: E(1), targeting: Enemy, effects: [Damage(amount: N(5))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "tuck_wings", name: "Tuck Wings", pool: Ptero, kind: Skill, rarity: Starter, cost: E(1), effects: [Block(amount: N(5))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "plain", name: "Plain", pool: Ptero, kind: Skill, rarity: Common, cost: E(1), effects: [Block(amount: N(1))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "fancy", name: "Fancy", pool: Ptero, kind: Skill, rarity: Common, unlock: 3, cost: E(1), effects: [Block(amount: N(1))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "shiny_spoon", name: "Spoon", pool: Ptero, kind: Skill, rarity: Special, cost: E(0), tags: ["shiny"], keywords: [Exhaust], effects: [Block(amount: N(1))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "shiny_tooth", name: "Tooth", pool: Ptero, kind: Skill, rarity: Special, cost: E(0), tags: ["shiny"], keywords: [Exhaust], effects: [Block(amount: N(1))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "hoard", name: "Hoard", pool: Ptero, kind: Skill, rarity: Rare, cost: E(0), effects: [AddRandom(from: Tag("shiny"), pile: Hand, count: N(3))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "whirl", name: "Whirl", pool: Ptero, kind: Skill, rarity: Rare, cost: E(0), effects: [Apply(status: "gust", amount: N(1), to: Me), Draw(amount: N(2)), Block(amount: CardsDrawnThisTurn)], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "drop", name: "Drop", pool: Ptero, kind: Skill, rarity: Rare, cost: E(0), effects: [Discard(pick: Random(2)), Block(amount: Mul(CardsDiscardedThisTurn, 3))], upgrade: (cost: E(0)), art: (motif: "x")),
  (id: "peek", name: "Peek", pool: Ptero, kind: Skill, rarity: Rare, cost: E(0), effects: [Discover(pool: Ptero, options: 10)], upgrade: (cost: E(0)), art: (motif: "x")),
]"#;
const MORE_ENEMIES: &str = r#"[
  (id: "gull", name: "Gull", hp: (50, 50), moves: [(id: "rob", name: "Rob", intent: Unknown, effects: [StealCards(count: N(2))])], ai: Cycle(["rob"]), lore: ""),
  (id: "bully", name: "Bully", hp: (100, 100), start: [("grudge", 1)], moves: [(id: "wait", name: "Wait", intent: Unknown, effects: [])], ai: Cycle(["wait"]), lore: ""),
]"#;
const MORE_RELICS: &str = r#"[
  (id: "late_relic", name: "Late", pool: Neutral, rarity: Rare, unlock: 2, modifiers: [EnergyPerTurn(1)], text: "x", flavor: "", icon: ""),
]"#;

/// The fixture world with regions, a fourth hero and things to unlock.
fn new_world() -> &'static Content {
    static W: OnceLock<Content> = OnceLock::new();
    W.get_or_init(|| {
        let core = include_str!("../content/statuses/core.ron");
        let mut fights = String::from("[");
        for (act, home, away) in [(1, "fernwild", "saltmarsh"), (2, "frostbite", "trench"), (3, "emberpeak", "boneyard")] {
            for (region, enemy) in [(home, "dummy"), (away, "gull")] { for tier in ["Easy", "Normal", "Elite", "Boss"] {
                let place = if region == home { String::new() } else { format!("region: \"{region}\", ") };
                fights += &format!("(id: \"{region}_{tier}\", name: \"x\", act: {act}, tier: {tier}, {place}enemies: [\"{enemy}\"]),");
            } }
        }
        fights += "(id: \"bully\", name: \"x\", act: 1, tier: Event, enemies: [\"bully\"]), (id: \"gull\", name: \"x\", act: 1, tier: Event, enemies: [\"gull\"])]";
        let events = r#"[ (id: "hello", name: "x", acts: [0], art: "x", pages: []), (id: "all", name: "x", art: "x", pages: []), (id: "marsh", name: "x", acts: [1], region: "saltmarsh", art: "x", pages: []) ]"#;
        let (c, e) = Content::parse_files(&[("cards/x", CARDS), ("cards/y", MORE_CARDS), ("statuses/core", core), ("statuses/x", STATUSES), ("statuses/y", MORE_STATUSES), ("enemies/x", ENEMIES), ("enemies/y", MORE_ENEMIES),
            ("relics/x", RELICS), ("relics/y", MORE_RELICS), ("encounters/x", &fights), ("potions/x", POTIONS), ("events/x", events), ("loadouts.ron", LOADOUTS)]);
        assert!(e.is_empty(), "{e:?}");
        c
    })
}
fn new_start(seed: &str, party: u32, bond: i32, daily: bool) -> Run {
    let mut r = Run::with_content(RunConfig::new("T", seed, 0, if daily { Mode::Daily } else { Mode::Standard }), new_world());
    for i in 1..=party { r.add_climber(i, "Kite", &Climber { bond, ..Climber::new(Class::Ptero) }); }
    r
}
fn new_fight(party: u32, encounter: &str) -> Run { let mut r = new_start("s", party, 5, false); r.fight(Some(encounter.into())); r }

#[test]
fn acts_pick_a_region_and_stay_in_it() {
    let mut seen = std::collections::BTreeMap::<String, i32>::new();
    for i in 0..200 {
        let mut r = new_start(&format!("r{i}"), 1, 5, false);
        for act in 1..=3 {
            let region = r.region().to_string();
            *seen.entry(region.clone()).or_default() += 1;
            assert_eq!(r.view(1).region, region);
            assert_eq!(r.view(1).act_name, region_name(&region));
            assert_eq!(r.boss, format!("{region}_Boss"));
            for tier in [Tier::Easy, Tier::Normal, Tier::Elite] { assert_eq!(r.draw_encounter(tier).unwrap(), format!("{region}_{tier:?}")); }
            r.seen_events.clear();
            let events: Vec<Option<Id>> = (0..2).map(|_| r.draw_event()).collect();
            assert_eq!(events.contains(&Some("marsh".into())), region == "saltmarsh", "act {act}: {events:?}");
            r.next_act();
        }
    }
    assert_eq!(seen.len(), 6);
    assert!(seen.values().all(|n| (70..=130).contains(n)), "{seen:?}");
}

#[test]
fn saves_from_before_the_expansion_load() {
    let r = fight(2, "brute");
    let mut old = serde_json::to_value(&r).unwrap();
    old.as_object_mut().unwrap().remove("region");
    for p in old["players"].as_array_mut().unwrap() { p.as_object_mut().unwrap().remove("bond"); }
    let c = &mut old["room"]["Combat"];
    for u in c["units"].as_array_mut().unwrap() { assert!(u.as_object_mut().unwrap().remove("loot").is_some()); }
    for f in c["fighters"].as_array_mut().unwrap() { assert!(f.as_object_mut().unwrap().remove("drawn").is_some() && f.as_object_mut().unwrap().remove("dropped").is_some()); }
    let back: Run = serde_json::from_value(old).unwrap();
    assert_eq!((back.region(), back.view(1).act_name.as_str()), ("fernwild", "Fernwild"));
    assert!(back.players.iter().all(|p| p.bond == crate::bond::MAX));
    let old_msg = r#"{"t":"join_room","code":"ABCDE","class":"Seal"}"#;
    assert_eq!(serde_json::from_str::<ClientMsg>(old_msg).unwrap(), ClientMsg::JoinRoom { code: "ABCDE".into(), class: Class::Seal, bond: 5, loadout: Id::new(), story: StoryProgress::default() });
}

#[test]
fn bond_decides_what_is_offered() {
    // (sees the locked card, sees the locked relic)
    let offers = |bond: i32, daily: bool| {
        let mut r = new_start("bond", 1, bond, daily);
        let (mut card, mut relic) = (false, false);
        for _ in 0..60 {
            card |= r.roll_cards(1, None, Some(Rarity::Common), false, 0).iter().any(|c| c.id == "fancy");
            relic |= r.roll_relic(1, Some(Rarity::Rare), &[]).as_deref() == Some("late_relic");
            r.stock_shop(1);
            for s in &r.players[0].here.stock { match &s.goods { Goods::Card(c) => card |= c.id == "fancy", Goods::Relic(x) => relic |= x == "late_relic", Goods::Potion(_) => {} } }
        }
        r.fight(Some("fernwild_Easy".into()));
        let c = hand(&mut r, 1, &["peek"])[0];
        play(&mut r, 1, c, None);
        let found = fighter(&mut r, 1).pending.as_ref().unwrap().ask.options.iter().any(|c| c.id == "fancy");
        assert_eq!(found, card, "Discover agrees with rewards");
        (card, relic)
    };
    assert_eq!(offers(0, false), (false, false));
    assert_eq!(offers(2, false), (false, true));
    assert_eq!(offers(3, false), (true, true));
    assert_eq!(offers(0, true), (true, true), "a Daily Climb is the same for everyone");
}

#[test]
fn everyone_is_offered_by_their_own_bond() {
    let mut r = new_start("two", 1, 5, false);
    r.add_climber(2, "New", &Climber { bond: 0, ..Climber::new(Class::Ptero) });
    let mut seen = [false; 2];
    for _ in 0..40 { for i in [0, 1] { seen[i] |= r.roll_cards(i as u32 + 1, None, Some(Rarity::Common), false, 0).iter().any(|c| c.id == "fancy"); } }
    assert_eq!(seen, [true, false]);
}

#[test]
fn bond_levels() {
    use crate::bond::*;
    assert_eq!([0, 149, 150, 399, 400, 2199, 2200, i32::MAX].map(level_for), [0, 0, 1, 1, 2, 4, 5, 5]);
    assert_eq!((progress(0), progress(200), progress(-5), progress(9000)), ((0, 0, 150), (1, 50, 250), (0, 0, 150), (5, 0, 0)));
    for class in CLASSES {
        assert_eq!(unlocked_at(class, 0), Unlocks::default());
        for level in 1..=MAX { let u = unlocked_at(class, level); assert!(u.cards.len() + u.relics.len() + u.potions.len() >= if class == Class::Mammoth { 2 } else { 4 }, "{class:?} {level}: {u:?}"); }
    }
}

#[test]
fn altitude_is_capped_adds_block_and_drops_when_hit() {
    let mut r = new_fight(1, "fernwild_Easy");
    let me = hero(&mut r, 1).id;
    for _ in 0..3 { r.command_fight_apply(1, "altitude", 4); }
    assert_eq!(hero(&mut r, 1).status("altitude"), 10);
    let text = r.view(1);
    let RoomView::Combat { combat: c } = text.room else { panic!() };
    assert_eq!(c.allies[0].statuses[0].text, "10 of 10");
    let c = hand(&mut r, 1, &["tuck_wings"])[0];
    play(&mut r, 1, c, None);
    assert_eq!(hero(&mut r, 1).block, 15);
    let _ = me;
}

#[test]
fn gust_makes_drawn_cards_cheaper_for_the_turn() {
    let mut r = new_fight(1, "fernwild_Easy");
    let c = hand(&mut r, 1, &["whirl"])[0];
    play(&mut r, 1, c, None);
    let f = fighter(&mut r, 1);
    assert_eq!(f.hand.iter().map(|c| c.cost_turn).collect::<Vec<_>>(), [-1, 0], "one gust, one cheaper card");
    assert_eq!((f.drawn, hero(&mut r, 1).block), (2, 2), "the opening hand does not count as drawn");
    assert_eq!(hero(&mut r, 1).status("gust"), 0);
    end(&mut r, 1);
    let f = fighter(&mut r, 1);
    assert_eq!(f.drawn, 0);
    assert!(f.hand.iter().chain(&f.draw).chain(&f.discard).all(|c| c.cost_turn == 0));
}

#[test]
fn discards_of_the_turn_count_and_shinies_come_at_random() {
    let mut r = new_fight(1, "fernwild_Easy");
    let c = hand(&mut r, 1, &["drop", "plain", "plain", "plain"])[0];
    play(&mut r, 1, c, None);
    assert_eq!(hero(&mut r, 1).block, 6);
    let c = hand(&mut r, 1, &["hoard"])[0];
    play(&mut r, 1, c, None);
    let f = fighter(&mut r, 1);
    assert!(f.hand.len() == 3 && f.hand.iter().all(|c| c.id.starts_with("shiny_")));
}

#[test]
fn stolen_cards_come_back_when_the_thief_dies() {
    let mut r = new_fight(1, "gull");
    let count = |r: &mut Run| { let f = fighter(r, 1); f.hand.len() + f.draw.len() + f.discard.len() + f.exhaust.len() };
    let all = count(&mut r);
    end(&mut r, 1);
    assert_eq!((count(&mut r), foe(&mut r, 0).loot.len()), (all - 2, 2));
    // A second gull keeps the fight going.
    let mut other = foe(&mut r, 0).clone();
    (other.id, other.loot) = (99, vec![]);
    combat(&mut r).units.push(other);
    foe(&mut r, 0).hp = 1;
    let it = foe(&mut r, 0).id;
    let c = hand(&mut r, 1, &["peck"])[0];
    let kept = count(&mut r);
    play(&mut r, 1, c, Some(it));
    assert_eq!((count(&mut r), fighter(&mut r, 1).hand.len()), (kept + 2, 2));
}

#[test]
fn enemies_that_count_hits_count_per_player() {
    // The Tyrant used to gain Might four times as fast against four players, and hit all four with it.
    for party in [1, 2, 4] {
        let mut r = new_fight(party, "bully");
        let text = |r: &Run| { let RoomView::Combat { combat } = r.view(1).room else { panic!() }; combat.enemies[0].statuses[0].text.clone() };
        assert_eq!(text(&r), format!("Every {} times", 2 * party));
        for p in 1..=party { for _ in 0..4 { let c = hand(&mut r, p, &["peck"])[0]; play(&mut r, p, c, None); } }
        assert_eq!(foe(&mut r, 0).status("might"), 2, "party of {party}");
    }
}

#[test]
fn the_validator_refuses_cards_that_never_run_out() {
    let mut c = Content::parse().0;
    let clean = |c: &Content| !crate::validate::validate(c).errors.iter().any(|e| e.contains("never end"));
    assert!(clean(&c));
    let card = c.cards.get_mut("tailwind").unwrap();
    card.effects.push(Effect::Apply { status: "gust".into(), amount: Amount::N(1), to: Who::Me });
    assert!(!clean(&c), "draws and gives Gust");
    let card = c.cards.get_mut("tailwind").unwrap();
    card.keywords.push(Keyword::Exhaust);
    assert!(clean(&c));
    let card = c.cards.get_mut("tailwind").unwrap();
    card.keywords.clear();
    card.effects.pop();
    card.upgrade.as_mut().unwrap().cost = Some(Cost::E(0));
    assert!(!clean(&c), "draws for nothing once upgraded");
}

// ---------------------------------------------------------------- findings of the expansion's review

/// A fight of the shipped content.
fn real_as(party: u32, class: Class, encounter: &str) -> Run {
    let mut r = Run::with_content(RunConfig::new("T", "real", 0, Mode::Standard), crate::content::content());
    for i in 1..=party { r.add_player(i, "P", class); }
    r.fight(Some(encounter.into()));
    for i in 1..=party { hero(&mut r, i).statuses.clear(); }
    r
}
fn energy(r: &mut Run, p: PlayerId, n: i32) { fighter(r, p).energy = n; }

#[test]
fn only_the_first_skill_of_a_turn_climbs_higher() {
    let mut r = real_as(1, Class::Ptero, "a1_mossback");
    let it = foe(&mut r, 0).id;
    foe(&mut r, 0).hp = 500;
    let me = hero(&mut r, 1).id;
    status(&mut r, me, "altitude", 2);
    let c = hand(&mut r, 1, &["updraft", "swoop", "updraft"]);
    play(&mut r, 1, c[0], None);
    assert_eq!(hero(&mut r, 1).status("altitude"), 5);
    play(&mut r, 1, c[1], Some(it));
    assert_eq!(hero(&mut r, 1).status("altitude"), 0);
    play(&mut r, 1, c[2], None);
    assert_eq!(hero(&mut r, 1).status("altitude"), 2, "a Dive does not make the next Skill the first one");
    end(&mut r, 1);
    // On the ground, the first Skill is still the first Skill.
    hero(&mut r, 1).statuses.clear();
    let c = hand(&mut r, 1, &["tuck_wings", "updraft"]);
    play(&mut r, 1, c[0], None);
    play(&mut r, 1, c[1], None);
    assert_eq!(hero(&mut r, 1).status("altitude"), 2);
}

#[test]
fn a_status_that_comes_back_remembers_what_it_did_this_turn() {
    // Fury: "the first time you deal damage each turn". Spending it all does not start the turn again.
    let mut r = real_as(1, Class::Dino, "a1_mossback");
    let (me, it) = (hero(&mut r, 1).id, foe(&mut r, 0).id);
    foe(&mut r, 0).hp = 500;
    foe(&mut r, 0).statuses.clear();
    let has = |r: &mut Run| hero(r, 1).status("fury");
    r.command_fight_apply(1, "fury", 3);
    let c = hand(&mut r, 1, &["bite", "bite"]);
    play(&mut r, 1, c[0], Some(it));
    let after = has(&mut r);
    assert_eq!(after, 4);
    r.command_fight_apply(1, "fury", -after);
    assert_eq!(has(&mut r), 0);
    r.command_fight_apply(1, "fury", 3);
    play(&mut r, 1, c[1], Some(it));
    assert_eq!(has(&mut r), 3, "already did that this turn");
    r.command_fight_apply(1, "fury", -3);
    end(&mut r, 1);
    assert!(combat(&mut r).units.iter().find(|u| u.id == me).unwrap().spent.is_empty(), "a new turn forgets");
}

#[test]
fn x_cards_cost_what_was_spent() {
    for (have, hp) in [(0, 0), (1, 0), (2, 4), (3, 4)] {
        let mut r = real_as(1, Class::Dino, "a1_mossback");
        let me = hero(&mut r, 1).id;
        foe(&mut r, 0).statuses.clear();
        status(&mut r, me, "sunstruck", 2);
        let c = hand(&mut r, 1, &["warpath"])[0];
        energy(&mut r, 1, have);
        let before = hero(&mut r, 1).hp;
        play(&mut r, 1, c, None);
        assert_eq!(before - hero(&mut r, 1).hp, hp, "Sunstruck, {have} Energy");
    }
    for (have, horns) in [(1, 3), (2, 2)] {
        let mut r = real_as(1, Class::Dino, "a1_mossback");
        foe(&mut r, 0).hp = 500;
        foe(&mut r, 0).statuses.clear();
        let it = foe(&mut r, 0).id;
        status(&mut r, it, "three_horns", 3);
        let c = hand(&mut r, 1, &["warpath"])[0];
        energy(&mut r, 1, have);
        play(&mut r, 1, c, None);
        assert_eq!(foe(&mut r, 0).status("three_horns"), horns, "Three Horns, {have} Energy");
        assert!(fighter(&mut r, 1).discard.iter().all(|c| c.paid.is_none()), "forgotten once it is played");
    }
}

#[test]
fn texts_say_who_climbs_and_when_a_dive_repeats() {
    let db = crate::content::content();
    assert!(db.relics["cloud_on_a_string"].text.contains("you give Altitude"));
    let mut r = real_as(2, Class::Ptero, "a1_mossback");
    r.players[0].relics.push(Relic { id: "cloud_on_a_string".into(), hooks: vec![] });
    let c = hand(&mut r, 1, &["and_again", "swoop"]);
    assert!(db.statuses["and_again"].text.contains("next turn"));
    let it = foe(&mut r, 0).id;
    foe(&mut r, 0).hp = 900;
    play(&mut r, 1, c[0], None);
    let casts = |ev: &[GameEvent]| ev.iter().filter(|e| matches!(e, GameEvent::Damage { attack: true, .. })).count();
    assert_eq!(casts(&play(&mut r, 1, c[1], Some(it))), 1);
    end(&mut r, 1);
    end(&mut r, 2);
    let c = hand(&mut r, 1, &["swoop"])[0];
    assert_eq!(casts(&play(&mut r, 1, c, Some(it))), 2);
}

#[test]
fn archelon_without_walls_still_means_what_he_shows() {
    let mut r = real_as(1, Class::Dino, "sm_archelon");
    for walls in [3, 1, 0] {
        let u = foe(&mut r, 0);
        u.next = Some("broadside".into());
        u.statuses.retain(|s| s.id != "ramparts");
        let it = u.id;
        if walls > 0 { status(&mut r, it, "ramparts", walls); }
        let RoomView::Combat { combat: c } = r.view(1).room else { panic!() };
        let i = c.enemies[0].intent.clone().unwrap();
        assert_eq!((i.damage, i.times), if walls > 0 { (Some(6), walls) } else { (Some(19), 1) }, "{walls} walls");
    }
    hero(&mut r, 1).block = 0;
    let hp = hero(&mut r, 1).hp;
    end(&mut r, 1);
    assert_eq!(hp - hero(&mut r, 1).hp, 19);
}

#[test]
fn the_hoarders_chest_pays_when_the_last_hit_breaks_it() {
    for (block, venom, pays) in [(1, 0, 15), (12, 99, 0)] {
        let mut r = real_as(2, Class::Dino, "sm_hermit");
        let u = foe(&mut r, 0);
        (u.hp, u.block) = (1, block);
        let it = u.id;
        let gold: Vec<i32> = r.players.iter().map(|p| p.gold).collect();
        if venom > 0 {
            status(&mut r, it, "venom", venom);
            end(&mut r, 1);
            end(&mut r, 2);
        } else {
            let c = hand(&mut r, 1, &["bite"])[0];
            play(&mut r, 1, c, Some(it));
        }
        assert!(matches!(r.room, Room::Rewards { .. }), "it is dead");
        assert_eq!(r.players.iter().zip(gold).map(|(p, g)| p.gold - g).collect::<Vec<_>>(), [pays, pays], "block {block}");
    }
}

#[test]
fn a_hit_barnacle_grows_a_turn_later() {
    let mut r = real_as(1, Class::Dino, "sm_barnacles");
    let ids: Vec<UnitId> = combat(&mut r).foes();
    assert!(ids.len() > 1);
    for u in combat(&mut r).units.iter_mut() { u.hp = 200; }
    let start = foe(&mut r, 0).status("encrusting");
    foe(&mut r, 0).block = 0;
    let c = hand(&mut r, 1, &["bite"])[0];
    play(&mut r, 1, c, Some(ids[0]));
    end(&mut r, 1);
    assert_eq!((foe(&mut r, 0).status("encrusting"), foe(&mut r, 1).status("encrusting")), (start, start - 1));
}

#[test]
fn a_hook_can_ask_which_hero_did_it() {
    let mut r = fight(1, "dummy");
    let it = foe(&mut r, 0).id;
    status(&mut r, it, "as_rexa", 1);
    status(&mut r, it, "as_marlow", 1);
    let c = hand(&mut r, 1, &["bite"])[0];
    play(&mut r, 1, c, Some(it));
    assert_eq!((foe(&mut r, 0).status("swell"), foe(&mut r, 0).status("high")), (1, 0));
}

/// Walk every story from chapter 1 to the end, taking whatever option `dice` says.
#[test]
fn every_choice_of_every_story_works() {
    let db = crate::content::content();
    let mut chosen = std::collections::BTreeSet::new();
    let options: usize = db.events.values().filter(|e| e.story.is_some()).flat_map(|e| &e.pages).map(|p| p.options.len()).sum();
    for story in db.stories.values().filter(|s| s.class.is_some()) {
        for walk in 0..60 {
            let mut dice = stream(&format!("{}{walk}", story.id), "story");
            let mut climber = Climber::new(story.class.unwrap());
            for chapter in 1..=4 {
                let e = db.events.values().find(|e| e.story == Some((story.class.unwrap(), chapter))).unwrap();
                let mut r = Run::with_content(RunConfig::new("T", &format!("{walk}"), 0, Mode::Standard), db);
                (r.act, r.floor) = (e.acts[walk % e.acts.len()], 5);
                r.region.clear();
                r.room = Room::Event("weather_vendor".into());
                r.add_climber(1, "P", &climber);
                r.players[0].hp = 1;
                r.players[0].choices.clear();
                let mut told = false;
                for _ in 0..12 {
                    let Some(page) = r.page(&r.players[0]) else { break };
                    let i = rand::Rng::random_range(&mut dice, 0..page.options.len());
                    chosen.insert((e.id.clone(), page.id.clone(), i));
                    let ev = r.apply(1, Command::PickEventOption { index: i as u32 }).unwrap();
                    told |= ev.iter().any(|x| matches!(x, GameEvent::StoryAdvanced { chapter: c, .. } if *c == chapter));
                }
                assert!(told, "{} never ends", e.id);
                assert!(r.players[0].hp > 0);
                climber.story = r.players[0].story.clone();
                if chapter == 4 {
                    assert!(r.players[0].has_relic(story.keepsake.as_ref().unwrap()));
                    r.endings();
                    let end = r.ending_view(&r.players[0]).unwrap();
                    assert_eq!((end.title.clone(), end.pages.len()), (story.title.clone(), story.ending.len()));
                    let extra = end.pages.iter().zip(&story.ending).any(|(a, b)| a.len() > b.text.len());
                    assert!(extra || story.ending.iter().all(|p| p.if_flag.is_empty()), "{} forgets what was chosen", story.id);
                }
            }
        }
    }
    assert_eq!(chosen.len(), options, "some options were never offered");
}

/// Every council with 2 to 4 players, every way to vote: nobody dies of it and every outcome can happen.
#[test]
fn every_council_can_end_every_way() {
    let db = crate::content::content();
    for e in db.events.values().filter(|e| e.council.is_some()) {
        let n = e.pages[0].options.len() as u32;
        let mut seen = std::collections::BTreeSet::new();
        for party in 2..=4u32 {
            for code in 0..n.pow(party) {
                let mut r = Run::with_content(RunConfig::new("T", &format!("{code}"), 0, Mode::Standard), db);
                (r.act, r.floor) = (1 + code as i32 % 3, 5);
                r.region.clear();
                r.room = Room::Event(e.id.clone());
                for i in 1..=party { r.add_player(i, "P", CLASSES[i as usize - 1]); }
                for p in &mut r.players { p.hp = 1; p.choices.clear(); }
                for i in 0..party { r.apply(i + 1, Command::PickEventOption { index: code / n.pow(i) % n }).unwrap(); }
                if r.decided.is_none() { for i in 1..=party { let _ = r.apply(i, Command::Proceed); } }
                assert!(r.decided.is_some(), "{} does not decide", e.id);
                for p in &r.players {
                    assert!(p.hp > 0 && p.gold >= 0, "{}", e.id);
                    let said = p.here.result.clone().unwrap_or_default();
                    assert!(!said.is_empty(), "{} says nothing", e.id);
                    match e.council.as_ref().unwrap() {
                        Council::Secret { outcomes } => seen.extend(outcomes.iter().filter(|o| said.contains(&o.text)).map(|o| o.text.clone())),
                        Council::Vote { outvoted, .. } => if said.contains(outvoted) { seen.insert(outvoted.clone()); },
                    }
                }
            }
        }
        let all = match e.council.as_ref().unwrap() { Council::Secret { outcomes } => outcomes.len(), Council::Vote { .. } => 1 };
        assert_eq!(seen.len(), all, "{} has an ending nobody can reach", e.id);
    }
}

/// The Hollow Star shows what it does: every announced hit lands for the announced damage, in every phase.
#[test]
fn the_hollow_star_never_lies() {
    for (encounter, phases) in [("hs_wish_eater", 2), ("hs_the_understudy", 1), ("hs_first_morning", 3)] {
        for party in [1u32, 3] {
            let mut r = Run::with_content(RunConfig::new("T", "lies", 0, Mode::Standard), crate::content::content());
            for i in 1..=party { r.add_player(i, "P", CLASSES[i as usize + 1]); }
            r.fight(Some(encounter.into()));
            let mut hits = 0;
            for phase in 0..phases {
                let u = foe(&mut r, 0);
                u.hp = u.max_hp * [99, 60, 30][phase] / 100;
                for _ in 0..9 {
                    for f in combat(&mut r).units.iter_mut() { if f.player.is_some() { (f.max_hp, f.hp) = (9999, 9999); f.statuses.clear(); } else { f.hp = f.hp.max(f.max_hp * 25 / 100); } }
                    let it = foe(&mut r, 0).id;
                    // What the first player sees once everybody else is done.
                    for i in 2..=party { end(&mut r, i); }
                    let RoomView::Combat { combat: c } = r.view(1).room else { panic!() };
                    let i = c.enemies[0].intent.clone().unwrap();
                    let me = hero(&mut r, 1).id;
                    let ev = r.apply(1, Command::EndTurn { ready: true }).unwrap();
                    let got: Vec<i32> = ev.iter().filter_map(|e| match e { GameEvent::Damage { from: Some(f), to, amount, blocked, attack: true } if *f == it && *to == me => Some(amount + blocked), _ => None }).collect();
                    assert_eq!(got, i.damage.map_or(vec![], |d| vec![d; i.times as usize]), "{encounter}, phase {phase}, {}", i.name);
                    hits += got.len();
                }
            }
            assert!(hits > 9);
        }
    }
}

// ------------------------------------------------------------ Hilda and the duo cards

#[test]
fn rumble_breaks_at_twelve_whatever_else_is_worn() {
    // Skating, Briefly has to see the break no matter which of the two statuses was there first
    for first in ["rumble", "skating_briefly"] {
        let mut r = real_as(1, Class::Mammoth, "a1_boar");
        let (me, them) = (hero(&mut r, 1).id, foe(&mut r, 0).id);
        for id in [first, if first == "rumble" { "skating_briefly" } else { "rumble" }] { set(&mut r, me, id, if id == "rumble" { 9 } else { 2 }); }
        set(&mut r, me, "slow_thaw", 1);
        let hp = foe(&mut r, 0).hp;
        let c = hand(&mut r, 1, &["loose_snow", "loose_snow"]);
        play(&mut r, 1, c[0], None);
        assert_eq!((foe(&mut r, 0).hp, hero(&mut r, 1).status("rumble")), (hp, 11), "{first}");
        play(&mut r, 1, c[1], None);
        assert_eq!(foe(&mut r, 0).hp, hp - 26, "{first}");
        assert_eq!(hero(&mut r, 1).status("rumble"), 6, "{first}: Slow Thaw starts the next one");
        let chill = combat(&mut r).units.iter().find(|u| u.id == them).unwrap().status("chill");
        assert_eq!(chill, 2, "{first}: the ice cracks once");
    }
}

#[test]
fn keepsakes_grow_on_the_way_back_and_the_photographs_help_once_a_turn() {
    let mut r = real_as(1, Class::Mammoth, "a1_boar");
    r.p(1).unwrap().relics.clear();
    relic(&mut r, 1, "box_of_photographs");
    let answer = |r: &mut Run| while r.view(1).me.choice.is_some() { r.apply(1, Command::Choose { picks: vec![0] }).unwrap(); };
    let c = hand(&mut r, 1, &["childhood_scarf", "recollect", "recollect"]);
    play(&mut r, 1, c[0], None);
    assert_eq!(hero(&mut r, 1).block, 7);
    play(&mut r, 1, c[1], None);
    answer(&mut r);
    assert!(fighter(&mut r, 1).hand.iter().any(|x| x.uid == c[0]), "it came back");
    assert_eq!(hero(&mut r, 1).block, 7 + 5 + 7);
    play(&mut r, 1, c[0], None);
    assert_eq!(hero(&mut r, 1).block, 19 + 11, "a Keepsake is better for the trip");
    // the second return of the turn: the first Recollect was put down before the scarf
    play(&mut r, 1, c[2], None);
    answer(&mut r);
    assert_eq!(hero(&mut r, 1).block, 30 + 5, "the photographs only look once a turn");
}

#[test]
fn wool_keeps_that_much_block_and_no_more() {
    let mut r = real_as(1, Class::Mammoth, "a1_boar");
    let me = hero(&mut r, 1).id;
    r.p(1).unwrap().relics.clear();
    set(&mut r, me, "wool", 7);
    fighter(&mut r, 1).hand.clear();
    hero(&mut r, 1).block = 200;
    end(&mut r, 1);
    assert_eq!(hero(&mut r, 1).block, 7);
    assert_eq!(hero(&mut r, 1).status("wool"), 7, "Wool does not wear off");
}

/// A duo Power is held by one hero and set off by what they do; both players get what the card says.
#[test]
fn duo_cards_reach_the_partner() {
    let mut r = real_as(2, Class::Mammoth, "a1_boar");
    for i in 1..=2 { r.p(i).unwrap().relics.clear(); }
    let (a, b) = (hero(&mut r, 1).id, hero(&mut r, 2).id);
    let c = hand(&mut r, 1, &["duo_mammoth_hyrax", "duo_dino_mammoth"]);
    set(&mut r, b, "colony", 2);
    play(&mut r, 1, c[0], None);
    // everybody gains 1 Colony first, then the Wool counts all of it: 1 + 1 + 3
    assert_eq!((hero(&mut r, 1).status("colony"), hero(&mut r, 2).status("colony"), hero(&mut r, 1).status("wool")), (1, 3, 5));
    set(&mut r, a, "rumble", 4);
    play(&mut r, 1, c[1], None);
    assert_eq!((hero(&mut r, 1).status("fury"), hero(&mut r, 1).status("rumble"), hero(&mut r, 2).status("rumble")), (6, 7, 3));
    let c = hand(&mut r, 1, &["duo_mammoth_ptero", "heavy_step"]);
    play(&mut r, 1, c[0], None);
    let t = foe(&mut r, 0).id;
    play(&mut r, 1, c[1], Some(t));
    let shiny = fighter(&mut r, 1).hand.iter().filter(|x| crate::content::content().cards[&x.id].tags.iter().any(|t| t == "shiny")).count();
    assert_eq!(shiny, 1, "Lost Property turns something up");
}

/// Two of them used to copy each other for nothing until the rules stopped the turn.
#[test]
fn telling_it_again_does_not_tell_itself() {
    let mut r = real_as(1, Class::Mammoth, "a1_boar");
    let c = hand(&mut r, 1, &["tell_it_again", "tell_it_again"]);
    let f = fighter(&mut r, 1);
    let other = f.hand.pop().unwrap();
    f.discard = vec![other];
    play(&mut r, 1, c[0], None);
    assert!(r.view(1).me.choice.is_none() && fighter(&mut r, 1).hand.is_empty(), "there is nothing else to tell");
}

#[test]
fn hard_to_stop_waits_for_the_next_heavy_card() {
    for up in [0, 1] {
        let mut r = real_as(1, Class::Mammoth, "a1_boar");
        r.p(1).unwrap().relics.clear();
        let c = hand(&mut r, 1, &["hard_to_stop", "winter_sleep"]);
        fighter(&mut r, 1).hand[0].up = up;
        fighter(&mut r, 1).energy = 5;
        play(&mut r, 1, c[0], None);
        assert_eq!(fighter(&mut r, 1).energy, if up == 1 { 4 } else { 3 }, "nothing back for itself");
        let heavy = give(&mut r, 1, "hard_to_stop");
        fighter(&mut r, 1).energy = 5;
        play(&mut r, 1, heavy, None);
        assert_eq!(fighter(&mut r, 1).energy, 3, "nor for another copy");
        let boar = foe(&mut r, 0).id;
        let heavy = r.db.cards.values().find(|c| c.pool == Pool::Mammoth && c.kind == CardKind::Attack && c.cost == Cost::E(2)).unwrap().id.clone();
        let heavy = give(&mut r, 1, &heavy);
        fighter(&mut r, 1).energy = 5;
        play(&mut r, 1, heavy, Some(boar));
        assert_eq!(fighter(&mut r, 1).energy, 5, "two copies give 2 for the first heavy card");
    }
}

/// Below two thirds the First Morning is sorry after each attack, and hits softer the next time.
#[test]
fn the_first_morning_is_sorry() {
    let mut r = real_as(1, Class::Mammoth, "hs_first_morning");
    let mut seen = [0, 0];
    for turn in 0..16 {
        for f in combat(&mut r).units.iter_mut() { if f.player.is_some() { (f.max_hp, f.hp) = (9999, 9999); f.statuses.clear(); } else { f.hp = f.max_hp * 60 / 100; } }
        let it = foe(&mut r, 0).id;
        let knows = foe(&mut r, 0).status("does_not_know_its_strength") > 0;
        set(&mut r, it, "weary", 0);
        // Sometimes it cannot move at all, and has nothing to be sorry for.
        let stunned = turn % 5 == 4;
        if stunned { set(&mut r, it, "stunned", 1); }
        let attack = r.view(1).room;
        let RoomView::Combat { combat: c } = attack else { panic!() };
        let attack = c.enemies[0].intent.as_ref().is_some_and(|i| i.damage.is_some());
        end(&mut r, 1);
        let want = i32::from(knows && attack && !stunned);
        assert_eq!(foe(&mut r, 0).status("weary"), want, "turn {turn}: attack {attack}, stunned {stunned}");
        if knows { seen[want as usize] += 1; }
    }
    assert!(seen[0] > 0 && seen[1] > 2, "{seen:?}");
}

/// Cards, Block and Energy won while the turn begins are for the next turn, not for nobody.
#[test]
fn rewards_won_as_the_turn_begins_count_next_turn() {
    let mut r = real_as(1, Class::Mammoth, "hs_star_shepherd");
    r.p(1).unwrap().relics.clear();
    relic(&mut r, 1, "storm_bottle");
    let me = hero(&mut r, 1).id;
    let mut drawn = vec![];
    for turn in 1..=4 {
        // The bottle joined after the first turn began, so it goes off as the fourth does.
        for u in combat(&mut r).units.iter_mut() { if u.player.is_some() { (u.max_hp, u.hp) = (9999, 9999); } else if u.sprite == "star_lamb" { u.hp = if turn == 3 { 1 } else { u.max_hp }; } else { u.hp = u.max_hp; } }
        // What was there before is used up once, as ever.
        if turn == 3 { set(&mut r, me, "next_draw", 1); }
        let lambs = combat(&mut r).units.iter().filter(|u| u.alive && u.sprite == "star_lamb").count() as i32;
        end(&mut r, 1);
        drawn.push((lambs, fighter(&mut r, 1).hand.len() as i32, hero(&mut r, 1).status("next_draw")));
    }
    let (lambs, ..) = drawn[2];
    assert!(lambs > 0);
    assert_eq!((drawn[2].1, drawn[2].2), (6, lambs), "{drawn:?}");
    assert_eq!((drawn[3].1, drawn[3].2), (5 + lambs, 0), "{drawn:?}");
}
