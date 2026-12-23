//! `TtContent`: the compendium for scripts.
use crate::convert::{dict_of, to_variant};
use godot::prelude::*;
use serde_json::Value;
use std::{collections::HashMap, sync::OnceLock};

struct Book {
    all: Value,
    /// (section, id) -> position in the section.
    index: HashMap<(&'static str, String), usize>,
}

const SECTIONS: [&str; 10] = ["cards", "relics", "potions", "enemies", "statuses", "keywords", "events", "modifiers", "loadouts", "stories"];

fn book() -> &'static Book {
    static BOOK: OnceLock<Book> = OnceLock::new();
    BOOK.get_or_init(|| {
        let mut all = serde_json::to_value(tt_core::compendium::compendium()).unwrap_or_default();
        // What an event asks first, for whoever comes back to a council that has decided.
        for e in all["events"].as_array_mut().into_iter().flatten().filter_map(Value::as_object_mut) {
            let def = e.get("id").and_then(Value::as_str).and_then(|id| tt_core::content::content().events.get(id));
            let labels = def.and_then(|d| d.pages.first()).into_iter().flat_map(|p| &p.options).map(|o| Value::from(o.label.as_str()));
            e.insert("options".into(), labels.collect());
        }
        let mut index = HashMap::new();
        for section in SECTIONS {
            for (i, e) in all[section].as_array().into_iter().flatten().enumerate() {
                // Entries that wrap a view carry the id inside it.
                let id = ["/id", "/base/id", "/relic/id", "/potion/id"].iter().find_map(|p| e.pointer(p)?.as_str());
                index.insert((section, id.unwrap_or_default().to_string()), i);
            }
        }
        Book { all, index }
    })
}

/// The entries of a section as they are.
pub fn entries(section: &str) -> &'static [Value] {
    book().all.get(section).and_then(Value::as_array).map_or(&[], Vec::as_slice)
}

/// Every card, relic, potion, enemy, status, keyword, event, modifier, loadout and story in the game. All functions are static.
#[derive(GodotClass)]
#[class(no_init, base=RefCounted)]
pub struct TtContent {
    _base: Base<RefCounted>,
}

#[godot_api]
impl TtContent {
    /// All entries of a section, sorted by id: cards, relics, potions, enemies, statuses, keywords, events, modifiers,
    /// loadouts, stories.
    /// Builds a fresh Array each time, so keep it.
    #[func]
    fn all(section: GString) -> VarArray {
        let entries = book().all.get(section.to_string()).and_then(Value::as_array);
        if entries.is_none() {
            godot_error!("TtContent.all: no section {section:?}; there are {SECTIONS:?}");
        }
        entries.into_iter().flatten().map(to_variant).collect()
    }
    /// One entry, or `{}`.
    #[func]
    fn find(section: GString, id: GString) -> VarDictionary {
        let (b, section) = (book(), section.to_string());
        let Some(section) = SECTIONS.iter().find(|s| **s == section) else { return VarDictionary::new() };
        b.index.get(&(*section, id.to_string())).map(|i| dict_of(&b.all[*section][*i])).unwrap_or_default()
    }
    /// How many entries a section has.
    #[func]
    fn count(section: GString) -> i64 {
        book().all.get(section.to_string()).and_then(Value::as_array).map_or(0, |a| a.len() as i64)
    }
    /// What a Bond level (1 to 5) adds for a class: `[{level, kind, id}]`, `kind` being a section.
    #[func]
    fn bond_unlocks(class: GString, level: i32) -> VarArray {
        let class = crate::client::parse_class(&class.to_string());
        class.into_iter().flat_map(|c| crate::profile_api::unlocks(c, level)).map(|d| d.to_variant()).collect()
    }
    #[func]
    fn protocol_version() -> i64 {
        i64::from(tt_core::protocol::PROTOCOL_VERSION)
    }
    #[func]
    fn version() -> GString {
        GString::from(env!("CARGO_PKG_VERSION"))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn events_know_their_first_options() {
        let events = entries("events");
        assert!(!events.is_empty());
        for e in events {
            let def = &tt_core::content::content().events[e["id"].as_str().unwrap()];
            assert_eq!(crate::client::strings(&e["options"]), def.pages[0].options.iter().map(|o| o.label.clone()).collect::<Vec<_>>());
        }
    }
}
