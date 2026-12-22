//! Everything there is, for the client's compendium screen.
use crate::{content::Content, describe::*, model::*, protocol::*, schema::*, view::*};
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
    /// Modifiers and tolls.
    pub modifiers: Vec<ModifierEntry>,
    pub loadouts: Vec<LoadoutEntry>,
    pub stories: Vec<StoryEntry>,
}
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ModifierEntry { pub id: Id, pub name: String, pub text: String, pub feel: Feel, pub score_pct: i32, /** only one of a group */ pub group: Option<Id>, pub toll: bool, pub party_only: bool }
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct LoadoutEntry { pub id: Id, pub class: Class, pub name: String, pub text: String, /** Bond needed; the classic has 0 */ pub bond: i32, /** max HP with it */ pub hp: i32, pub deck: Vec<CardView>, pub relic: RelicView }
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct StoryEntry {
    pub id: Id, pub class: Option<Class>, pub name: String, pub title: String, pub keepsake: Option<RelicView>, pub chapters: Vec<ChapterEntry>,
    /// Chapter 5, or the shared ending. Each page with its paragraphs for flags: show those whose flag the profile has.
    pub ending: Vec<EndingPage>,
}
/// `event`: the meeting, chapters 1-4. `pages` are its texts for reading again.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ChapterEntry { pub name: String, pub summary: String, pub event: Option<Id>, pub pages: Vec<EndingPage> }
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct CardEntry { pub base: CardView, pub upgraded: Option<CardView>, pub coop_only: bool, /** Bond needed */ #[serde(default)] pub unlock: i32, /** a duo card: offered while somebody plays this hero */ #[serde(default)] pub duo: Option<Class> }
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
            base: plain_card(db, &Card::new(0, &c.id, 0)), upgraded: c.upgrade.as_ref().map(|_| plain_card(db, &Card::new(0, &c.id, 1))), coop_only: c.coop_only, unlock: c.unlock, duo: c.duo,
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
        modifiers: db.modifiers.values().map(|m| ModifierEntry { id: m.id.clone(), name: m.name.clone(), text: m.text.clone(), feel: m.feel, score_pct: m.score_pct, group: m.group.clone(), toll: m.toll, party_only: m.party_only }).collect(),
        loadouts: CLASSES.into_iter().flat_map(|c| db.loadouts_of(c)).map(|l| LoadoutEntry {
            id: l.id.clone(), class: l.class, name: l.name.clone(), text: l.text.clone(), bond: l.bond, hp: class_hp(l.class) + l.hp,
            deck: l.deck.iter().flat_map(|(c, n)| std::iter::repeat_n(plain_card(db, &Card::new(0, c, 0)), *n.max(&0) as usize)).collect(), relic: relic_id_view(db, &l.relic),
        }).collect(),
        stories: db.stories.values().map(|s| StoryEntry {
            id: s.id.clone(), class: s.class, name: s.name.clone(), title: s.title.clone(), keepsake: s.keepsake.as_ref().map(|r| relic_id_view(db, r)), ending: s.ending.clone(),
            chapters: s.chapters.iter().enumerate().map(|(i, c)| {
                let e = db.events.values().find(|e| s.class.is_some() && e.story == s.class.map(|c| (c, i as i32 + 1)));
                ChapterEntry { name: c.name.clone(), summary: c.summary.clone(), event: e.map(|e| e.id.clone()), pages: e.map(|e| e.pages.iter().map(|p| EndingPage { text: p.text.clone(), if_flag: p.if_flag.clone() }).collect()).unwrap_or_default() }
            }).collect(),
        }).collect(),
    }
}
