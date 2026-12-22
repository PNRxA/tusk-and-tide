//! Balance knobs, all in one place.
use crate::schema::Tier;

/// Extra enemy HP in percent, for a party of `n`. Grows faster than the party: focus fire and
/// party-wide buffs make each extra player worth more than the last.
pub fn coop_hp_pct(tier: Tier, n: i32) -> i32 {
    let big = matches!(tier, Tier::Elite | Tier::Boss);
    match n { ..=1 => 0, 2 => if big { 125 } else { 114 }, 3 => if big { 235 } else { 218 }, _ => if big { 350 } else { 322 } }
}
/// Extra enemy attack damage in percent, for a party of `n`.
pub fn coop_damage_pct(n: i32) -> i32 { match n { ..=1 => 0, 2 => 23, 3 => 40, _ => 55 } }
/// Extra enemy Block per player after the first, in percent.
pub const COOP_BLOCK_PCT: i32 = 50;

/// Share of missing HP restored between acts; the second applies from Extinction 5.
pub const ACT_HEAL_PCT: (i32, i32) = (75, 50);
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

/// Extinction bonuses to enemy numbers, percent.
pub const EXT_DAMAGE_PCT: i32 = 12;
pub const EXT_HP_PCT: i32 = 10;

/// Cards one player may play in a turn. Endless combos exist; the rest of the party should not have to watch.
pub const MAX_PLAYS: i32 = 60;

/// From this turn on every enemy gains Might each turn, so no fight can stall forever.
pub const RESTLESS_TURN: i32 = 40;
pub const RESTLESS_MIGHT: i32 = 4;
