//! Balance knobs, all in one place.
use crate::schema::Tier;

/// Extra enemy HP per player after the first, in percent.
pub fn coop_hp_pct(tier: Tier) -> i32 { match tier { Tier::Elite | Tier::Boss => 115, _ => 105 } }
/// Extra enemy attack damage per player after the first, in percent.
pub const COOP_DAMAGE_PCT: i32 = 18;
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

/// From this turn on every enemy gains Might each turn, so no fight can stall forever.
pub const RESTLESS_TURN: i32 = 40;
pub const RESTLESS_MIGHT: i32 = 4;
