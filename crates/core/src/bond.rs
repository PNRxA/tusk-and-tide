//! Bond: how well a player knows a class. Earned from the score of finished runs, it decides which
//! cards, relics and potions that player is offered. Clients keep the total; the engine only filters.
use crate::{content::content, model::*, schema::*, tune};

pub const MAX: i32 = tune::BOND.len() as i32;
/// Serde default of every `bond` field: old clients and old saves have everything.
pub fn everything() -> i32 { MAX }

/// Total score needed for each level, starting with level 1.
pub fn thresholds() -> &'static [i32] { &tune::BOND }
/// Level 0..=5 for a total score.
pub fn level_for(score: i32) -> i32 { tune::BOND.iter().filter(|n| score >= **n).count() as i32 }
/// For a progress bar: (level, score gained since that level, score between it and the next). At the top both numbers are 0.
pub fn progress(score: i32) -> (i32, i32, i32) {
    let level = level_for(score);
    let base = if level > 0 { tune::BOND[level as usize - 1] } else { 0 };
    match tune::BOND.get(level as usize) { Some(next) => (level, score.max(0) - base, next - base), None => (level, 0, 0) }
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Unlocks { pub cards: Vec<Id>, pub relics: Vec<Id>, pub potions: Vec<Id> }
/// What reaching this level with this class adds, class things first.
pub fn unlocked_at(class: Class, level: i32) -> Unlocks {
    let (db, own) = (content(), class_pool(class));
    let mut u = Unlocks::default();
    if level <= 0 { return u; }
    for pool in [own, Pool::Neutral] {
        u.cards.extend(db.cards.values().filter(|x| x.pool == pool && x.unlock == level).map(|x| x.id.clone()));
        u.relics.extend(db.relics.values().filter(|x| x.pool == pool && x.unlock == level).map(|x| x.id.clone()));
        u.potions.extend(db.potions.values().filter(|x| x.pool == pool && x.unlock == level).map(|x| x.id.clone()));
    }
    u
}
