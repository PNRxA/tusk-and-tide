//! Balance knobs, all in one place.
use crate::schema::Tier;

/// Extra enemy HP in percent, for a party of `n`. Grows faster than the party: focus fire and
/// party-wide buffs make each extra player worth more than the last. Big parties start slowly and
/// snowball, so for them the first act's bosses are softer and everything after it is tougher.
pub fn coop_hp_pct(act: i32, tier: Tier, n: i32) -> i32 {
    let big = matches!(tier, Tier::Elite | Tier::Boss);
    match (n, act) {
        (..=1, _) => 0,
        (2, ..=1) if tier == Tier::Boss => 116,
        (2, ..=1) => if big { 125 } else { 114 },
        // A party arrives at the last boss better off than anyone alone.
        (2, 4..) if tier == Tier::Boss => 148,
        (3, 4..) if tier == Tier::Boss => 342,
        (4.., 4..) if tier == Tier::Boss => 640,
        (2, _) => if big { 137 } else { 126 },
        (3, ..=1) => match tier { Tier::Boss => 225, Tier::Elite => 257, _ => 239 },
        (3, _) => if big { 302 } else { 274 },
        (_, ..=1) => match tier { Tier::Boss => 350, Tier::Elite => 380, _ => 360 },
        (_, 4..) => if big { 510 } else { 430 },
        _ => if big { 470 } else { 425 },
    }
}
/// Extra enemy attack damage in percent, for a party of `n`.
pub fn coop_damage_pct(act: i32, n: i32) -> i32 {
    match (n, act) { (..=1, _) => 0, (2, _) => 23, (3, ..=1) => 46, (3, _) => 51, (_, ..=1) => 64, (_, 4..) => 100, _ => 78 }
}
/// Extra enemy Block per player after the first, in percent.
pub const COOP_BLOCK_PCT: i32 = 50;

/// Share of missing HP restored between acts; the second applies from Extinction 5.
pub const ACT_HEAL_PCT: (i32, i32) = (75, 60);
/// Downed players come back with 1 HP plus this share of their max HP.
pub const REVIVE_PCT: i32 = 15;
pub const REST_HEAL_PCT: i32 = 30;
pub const MEND_HEAL_PCT: i32 = 30;
pub const MAX_LIFTS: i32 = 3;

pub const START_GOLD: i32 = 99;
pub const REMOVAL_COST: i32 = 75;
pub const REMOVAL_STEP: i32 = 25;
/// Base chances (common, uncommon, rare) of card rewards.
pub const CARD_RARITY: (i32, i32, i32) = (60, 37, 3);
/// Fights of an act drawn from the Easy tier.
pub const EASY_FIGHTS: i32 = 3;

/// Total score (all runs with a class) that reaches Bond 1, 2, 3...
pub const BOND: [i32; 5] = [150, 400, 800, 1400, 2200];

/// Extinction bonuses to enemy numbers, percent.
pub const EXT_DAMAGE_PCT: i32 = 7;
pub const EXT_HP_PCT: i32 = 5;

/// Cards one player may play in a turn. Endless combos exist; the rest of the party should not have to watch.
pub const MAX_PLAYS: i32 = 60;

/// From this turn on every enemy gains Might each turn, so no fight can stall forever.
pub const RESTLESS_TURN: i32 = 40;
pub const RESTLESS_MIGHT: i32 = 4;

/// How much stronger enemies of an Endless run are from the second climb on: (HP in percent, extra attack damage in
/// percent, extra hits of attacks that hit more than once). `land` is the act the region was made for, `act` where it is climbed now.
/// Grows in a straight line, so numbers stay readable however far anybody gets.
pub fn loop_growth(loop_: i32, act: i32, land: i32) -> (i32, i32, i32) {
    // What a fight of each act is worth next to one of act 3.
    let (hp, damage) = match land { ..=1 => (270, 190), 2 => (150, 130), _ => (100, 100) };
    let steps = 3 * (loop_ - 1) + act.clamp(1, 3);
    (hp * (100 + 14 * steps) / 100, damage * (100 + 6 * steps) / 100 - 100, loop_ / 4)
}
