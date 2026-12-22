//! Loads all RON content embedded in the binary.
use crate::schema::*;
use serde::de::DeserializeOwned;
use std::{collections::BTreeMap, sync::OnceLock};

include!(concat!(env!("OUT_DIR"), "/content_files.rs"));

#[derive(Default, Debug)]
pub struct Content {
    pub cards: BTreeMap<Id, CardDef>,
    pub statuses: BTreeMap<Id, StatusDef>,
    pub relics: BTreeMap<Id, RelicDef>,
    pub potions: BTreeMap<Id, PotionDef>,
    pub enemies: BTreeMap<Id, EnemyDef>,
    pub encounters: BTreeMap<Id, EncounterDef>,
    pub events: BTreeMap<Id, EventDef>,
    pub modifiers: BTreeMap<Id, ModifierDef>,
    pub loadouts: BTreeMap<Id, LoadoutDef>,
    pub stories: BTreeMap<Id, StoryDef>,
}

fn load<T: DeserializeOwned>(files: &[(&str, &str)], kind: &str, id: impl Fn(&T) -> Id, errs: &mut Vec<String>) -> BTreeMap<Id, T> {
    let opts = ron::Options::default().with_default_extension(ron::extensions::Extensions::IMPLICIT_SOME);
    let mut out = BTreeMap::new();
    for (path, text) in files.iter().filter(|(p, _)| p.starts_with(&format!("{kind}/")) || p.strip_suffix(".ron") == Some(kind)) {
        match opts.from_str::<Vec<T>>(text) {
            Ok(items) => for it in items {
                let k = id(&it);
                if out.insert(k.clone(), it).is_some() { errs.push(format!("{path}: duplicate id {k}")); }
            },
            Err(e) => errs.push(format!("{path}: {e}")),
        }
    }
    out
}

impl Content {
    /// Parse everything, collecting every error rather than stopping at the first.
    pub fn parse() -> (Content, Vec<String>) { Content::parse_files(FILES) }
    /// `files` are (path, RON) pairs; the first path component says what is inside.
    pub fn parse_files(files: &[(&str, &str)]) -> (Content, Vec<String>) {
        let mut e = vec![];
        let c = Content {
            cards: load(files, "cards", |x: &CardDef| x.id.clone(), &mut e),
            statuses: load(files, "statuses", |x: &StatusDef| x.id.clone(), &mut e),
            relics: load(files, "relics", |x: &RelicDef| x.id.clone(), &mut e),
            potions: load(files, "potions", |x: &PotionDef| x.id.clone(), &mut e),
            enemies: load(files, "enemies", |x: &EnemyDef| x.id.clone(), &mut e),
            encounters: load(files, "encounters", |x: &EncounterDef| x.id.clone(), &mut e),
            events: load(files, "events", |x: &EventDef| x.id.clone(), &mut e),
            modifiers: load(files, "modifiers", |x: &ModifierDef| x.id.clone(), &mut e),
            loadouts: load(files, "loadouts", |x: &LoadoutDef| x.id.clone(), &mut e),
            stories: load(files, "stories", |x: &StoryDef| x.id.clone(), &mut e),
        };
        (c, e)
    }
}

pub fn content() -> &'static Content {
    static C: OnceLock<Content> = OnceLock::new();
    C.get_or_init(|| {
        let (c, e) = Content::parse();
        assert!(e.is_empty(), "broken content:\n{}", e.join("\n"));
        c
    })
}
