//! Everything there is, for the client's compendium screen.
use crate::{content::Content, describe::*, model::*, protocol::*, run::Twist, schema::*, view::*};
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Compendium {
    pub cards: Vec<CardEntry>,
    pub relics: Vec<RelicEntry>,
    pub potions: Vec<PotionEntry>,
    pub enemies: Vec<EnemyEntry>,
    pub statuses: Vec<StatusEntry>,
    pub keywords: Vec<KeywordEntry>,
    pub events: Vec<EventEntry>,
    pub twists: Vec<TwistView>,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct CardEntry { pub base: CardView, pub upgraded: Option<CardView>, pub coop_only: bool, /** Bond needed */ #[serde(default)] pub unlock: i32 }
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct RelicEntry { pub pool: Pool, pub coop_only: bool, #[serde(default)] pub unlock: i32, pub relic: RelicView }
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct PotionEntry { pub pool: Pool, #[serde(default)] pub unlock: i32, pub potion: PotionView }
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct EnemyEntry { pub id: Id, pub name: String, pub hp: (i32, i32), pub lore: String, /** where it is met; adds have none of their own */ pub act: Option<i32>, #[serde(default)] pub region: Option<String>, pub tier: Option<Tier>, pub statuses: Vec<StatusView>, pub moves: Vec<MoveEntry> }
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct MoveEntry { pub name: String, pub intent: Intent, pub text: String }
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct StatusEntry { pub id: Id, pub name: String, pub kind: StatusKind, pub text: String }
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct KeywordEntry { pub id: Id, pub name: String, pub text: String }
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct EventEntry { pub id: Id, pub name: String, pub acts: Vec<i32>, /** None = any region of its acts */ #[serde(default)] pub region: Option<String>, pub art: String, pub text: String }

pub fn compendium() -> Compendium { compendium_of(crate::content::content()) }

pub fn compendium_of(db: &'static Content) -> Compendium {
    Compendium {
        cards: db.cards.values().map(|c| CardEntry {
            base: plain_card(db, &Card::new(0, &c.id, 0)), upgraded: c.upgrade.as_ref().map(|_| plain_card(db, &Card::new(0, &c.id, 1))), coop_only: c.coop_only, unlock: c.unlock,
        }).collect(),
        relics: db.relics.values().map(|r| RelicEntry { pool: r.pool, coop_only: r.coop_only, unlock: r.unlock, relic: RelicView { counter: None, ..relic_id_view(db, &r.id) } }).collect(),
        potions: db.potions.values().map(|p| PotionEntry { pool: p.pool, unlock: p.unlock, potion: potion_view(db, &p.id, false) }).collect(),
        enemies: db.enemies.values().map(|e| {
            let home = db.encounters.values().filter(|x| x.enemies.contains(&e.id)).min_by_key(|x| (x.act, x.tier));
            EnemyEntry {
                id: e.id.clone(), name: e.name.clone(), hp: e.hp, lore: e.lore.clone(), act: home.map(|x| x.act), region: home.map(|x| x.region().to_string()), tier: home.map(|x| x.tier),
                statuses: e.start.iter().filter_map(|(s, n)| db.statuses.get(s).map(|d| StatusView { id: s.clone(), name: d.name.clone(), kind: d.kind, amount: *n, text: status_text(d, *n, 5, 100, 1), show_amount: d.stacks })).collect(),
                moves: e.moves.iter().map(|m| MoveEntry { name: m.name.clone(), intent: m.intent, text: move_text(db, m, None) }).collect(),
            }
        }).collect(),
        statuses: db.statuses.values().map(|s| StatusEntry { id: s.id.clone(), name: s.name.clone(), kind: s.kind, text: plain_heals(&s.text).replace("{n}", "X").replace("{limit}", "5").replace("{max}", &s.max.unwrap_or(0).to_string()) }).collect(),
        keywords: KEYWORDS.iter().map(|(id, name, text)| KeywordEntry { id: (*id).into(), name: (*name).into(), text: (*text).into() }).collect(),
        events: db.events.values().map(|e| EventEntry { id: e.id.clone(), name: e.name.clone(), acts: e.acts.clone(), region: e.region.clone(), art: e.art.clone(), text: e.pages.first().map(|p| p.text.clone()).unwrap_or_default() }).collect(),
        twists: Twist::ALL.iter().map(|t| t.view()).collect(),
    }
}
