//! `TtProfile`: the local profile for scripts. Everything is static: `TtProfile.name()`.
use crate::{
    client::{parse_class, parse_mode, strings},
    content::entries,
    convert::{dict_of, from_variant, to_variant},
    profile::{ACHIEVEMENTS, Achievement, CHAPTERS, CustomRules, MAX_EXTINCTION, Profile, ProfileFile, class_key},
};
use godot::{classes::Os, prelude::*};
use serde_json::json;
use std::{
    path::PathBuf,
    sync::{Mutex, MutexGuard, OnceLock, PoisonError},
};
use tt_core::{
    bond,
    content::content,
    modes,
    protocol::{Mode, TwistView},
    run::RunConfig,
    schema::Class,
};
use tt_server::util;

/// `user://`, or `user://profiles/<NAME>` when the game was started with `-- --profile=NAME`
/// (handy for playing two copies on one computer).
pub fn data_dir() -> PathBuf {
    static DIR: OnceLock<PathBuf> = OnceLock::new();
    DIR.get_or_init(|| {
        let base = PathBuf::from(Os::singleton().get_user_data_dir().to_string());
        let args = Os::singleton().get_cmdline_user_args();
        let name = args.as_slice().iter().find_map(|a| a.to_string().strip_prefix("--profile=").map(tt_server::util::clean_code));
        match name {
            Some(n) if !n.is_empty() => base.join("profiles").join(n),
            _ => base,
        }
    })
    .clone()
}

fn file() -> MutexGuard<'static, ProfileFile> {
    static FILE: OnceLock<Mutex<ProfileFile>> = OnceLock::new();
    FILE.get_or_init(|| Mutex::new(ProfileFile::open(data_dir().join("profile.json")))).lock().unwrap_or_else(PoisonError::into_inner)
}

pub fn with<T>(f: impl FnOnce(&mut Profile) -> T) -> T {
    f(&mut file().profile)
}

pub fn save() {
    if let Err(e) = file().save() {
        godot_warn!("could not save the profile: {e}");
    }
}

pub fn achievement_dict(a: &Achievement, p: &Profile) -> VarDictionary {
    let at = p.achievements.get(a.id);
    let (progress, target) = match a.goal {
        Some((count, target)) => (if at.is_some() { target } else { count(p).min(target) }, target),
        None => (i32::from(at.is_some()), 1),
    };
    vdict! { "id" => a.id, "name" => a.name, "description" => a.description, "unlocked" => at.is_some(), "unlocked_at" => at.copied().unwrap_or(0) as i64, "progress" => progress, "target" => target }
}

/// Level, total and progress, as `TtProfile.bond` shows them.
fn bond_state(score: i32) -> VarDictionary {
    let (level, into, needed) = bond::progress(score);
    vdict! { "level" => level, "max_level" => bond::MAX, "score" => score, "into" => into, "needed" => needed }
}

/// `TtProfile.last_bond()`.
pub fn bond_dict(p: &Profile) -> VarDictionary {
    let Some(g) = &p.last_bond else { return VarDictionary::new() };
    let Some(class) = parse_class(&g.class) else { return VarDictionary::new() };
    let unlocked: VarArray = (bond::level_for(g.before) + 1..=bond::level_for(g.after)).flat_map(|l| unlocks(class, l)).map(|d| d.to_variant()).collect();
    vdict! { "class" => g.class.as_str(), "gained" => g.after - g.before, "before" => &bond_state(g.before), "after" => &bond_state(g.after), "unlocked" => &unlocked }
}

/// What a Bond level adds: `{level, kind, id}`.
pub fn unlocks(class: Class, level: i32) -> Vec<VarDictionary> {
    let u = bond::unlocked_at(class, level);
    let all = [("cards", u.cards), ("relics", u.relics), ("potions", u.potions)];
    all.into_iter().flat_map(|(kind, ids)| ids.into_iter().map(move |id| vdict! { "level" => level, "kind" => kind, "id" => id.as_str() })).collect()
}

fn twists(ids: &[String]) -> Vec<TwistView> {
    modes::twist_views(content(), ids)
}

/// Local player profile, kept in `user://profile.json`. All functions are static.
#[derive(GodotClass)]
#[class(no_init, base=RefCounted)]
pub struct TtProfile {
    _base: Base<RefCounted>,
}

#[godot_api]
impl TtProfile {
    /// Player name, "" until chosen.
    #[func]
    fn player_name() -> GString {
        with(|p| GString::from(p.name.as_str()))
    }
    /// Cleaned up the same way the server does it; returns the result.
    #[func]
    fn set_player_name(name: GString) -> GString {
        let n = tt_server::util::clean_name(&name.to_string());
        with(|p| p.name = n.clone());
        save();
        GString::from(n.as_str())
    }
    /// Any JSON-like value stored under `key`, or `default`.
    #[func]
    fn setting(key: GString, default: Variant) -> Variant {
        with(|p| p.settings.get(&key.to_string()).map(to_variant)).unwrap_or(default)
    }
    #[func]
    fn set_setting(key: GString, value: Variant) {
        let v = from_variant(&value);
        with(|p| p.settings.insert(key.to_string(), v));
        save();
    }
    /// `{runs, wins, best_score, best_floor, max_extinction, best_win, best_loop}` for a class.
    #[func]
    fn class_stats(class: GString) -> VarDictionary {
        dict_of(&with(|p| p.class(&crate::client::class_name(&class.to_string()))))
    }
    /// Bond with a class: `{level, max_level, score, into, needed}`.
    #[func]
    fn bond(class: GString) -> VarDictionary {
        bond_state(with(|p| p.bond(&crate::client::class_name(&class.to_string())).1))
    }
    /// What the last finished run did for the Bond: `{class, gained, before, after, unlocked: [{level, kind, id}]}`, or `{}`.
    #[func]
    fn last_bond() -> VarDictionary {
        with(|p| bond_dict(p))
    }
    /// The gain has been shown.
    #[func]
    fn clear_last_bond() {
        with(|p| p.last_bond = None);
        save();
    }
    /// Can this card, relic or potion be offered yet? Without a class: class items by their own class, neutral ones by the best Bond.
    #[func]
    fn is_unlocked(kind: GString, id: GString, #[opt(default = "")] class: GString) -> bool {
        with(|p| p.is_unlocked(&kind.to_string(), &id.to_string(), parse_class(&class.to_string())))
    }
    /// May this mode be chosen? Endless opens with the first victory.
    #[func]
    fn mode_allowed(mode: GString) -> bool {
        parse_mode(&mode.to_string()).is_some_and(|m| m != Mode::Endless || with(|p| p.endless.opened_by.is_some()))
    }
    /// A week, "2026-W52" or "" for this one: `{week, seed, extinction, modifiers, ends_at, attempts, best_solo, best_party}`.
    #[func]
    fn weekly(#[opt(default = "")] week: GString) -> VarDictionary {
        let mut week = week.to_string();
        if week.is_empty() {
            week = util::iso_week(util::unix_now());
        }
        let Some(monday) = modes::week_start(&week) else { return VarDictionary::new() };
        let rules = RunConfig::new("", &modes::weekly_seed(&week), 0, Mode::Weekly).settle(content());
        let mine = with(|p| p.weeks.get(&week).cloned()).unwrap_or_default();
        dict_of(&json!({
            "week": week, "seed": rules.seed, "extinction": rules.extinction, "modifiers": twists(&rules.modifiers), "ends_at": (monday + 7) * 86_400,
            "attempts": mine.attempts, "best_solo": mine.best_solo, "best_party": mine.best_party,
        }))
    }
    /// Custom runs so far: `{runs, wins, best_loop, best}`.
    #[func]
    fn custom() -> VarDictionary {
        dict_of(&with(|p| p.custom.clone()))
    }
    /// The rules the picker was left at: `{modifiers, extinction, endless}`.
    #[func]
    fn custom_rules() -> VarDictionary {
        dict_of(&with(|p| p.custom_rules.clone()))
    }
    #[func]
    fn set_custom_rules(rules: VarDictionary) {
        let v = from_variant(&rules.to_variant());
        let rules = CustomRules {
            modifiers: modes::legal(content(), &strings(&v["modifiers"])),
            extinction: v["extinction"].as_f64().unwrap_or(0.0).clamp(0.0, f64::from(MAX_EXTINCTION)) as i32,
            endless: v["endless"].as_bool().unwrap_or(false),
        };
        with(|p| p.custom_rules = rules);
    }
    /// Of these modifiers, those that can be played together, as a server would have them.
    #[func]
    fn legal_modifiers(modifiers: Variant) -> VarArray {
        modes::legal(content(), &strings(&from_variant(&modifiers))).iter().map(|m| m.to_variant()).collect()
    }
    /// What a score would be multiplied by with these modifiers, in percent.
    #[func]
    fn score_pct(modifiers: Variant) -> i32 {
        modes::score_pct(content(), &modes::legal(content(), &strings(&from_variant(&modifiers))))
    }
    /// `{open, opened_by, runs, best_loop, best_score}`. `opened_by`: the first victory, `{class, time, score}`.
    #[func]
    fn endless() -> VarDictionary {
        with(|p| {
            let e = &p.endless;
            dict_of(&json!({ "open": e.opened_by.is_some(), "opened_by": e.opened_by, "runs": e.runs, "best_score": e.best_score, "best_loop": p.best_loop() }))
        })
    }

    /// Entries of `TtContent`'s `loadouts` for a class, the classic first, each with `unlocked` and `chosen`.
    #[func]
    fn loadouts(class: GString) -> VarArray {
        let Some(c) = parse_class(&class.to_string()) else { return VarArray::new() };
        let (bond, chosen) = with(|p| (p.bond(class_key(c)).0, p.loadout(c).map(|l| l.id.clone())));
        let mine = entries("loadouts").iter().filter(|l| l["class"] == class_key(c));
        mine.map(|l| {
            let mut d = dict_of(l);
            d.set("unlocked", l["bond"].as_i64().unwrap_or(0) <= i64::from(bond));
            d.set("chosen", l["id"].as_str() == chosen.as_deref());
            d.to_variant()
        })
        .collect()
    }
    /// Id of the chosen loadout.
    #[func]
    fn loadout(class: GString) -> GString {
        let id = parse_class(&class.to_string()).and_then(|c| with(|p| p.loadout(c).map(|l| l.id.clone())));
        GString::from(id.unwrap_or_default().as_str())
    }
    /// Remember a loadout for this class. In a lobby the server hears of it by itself. False if it is locked or unknown.
    #[func]
    fn set_loadout(class: GString, id: GString) -> bool {
        let ok = parse_class(&class.to_string()).is_some_and(|c| with(|p| p.set_loadout(c, &id.to_string())));
        save();
        ok
    }

    /// `{id, class, name, chapter, chapters, title, keepsake, keepsake_on, alt, alt_open}`; `title` and `keepsake` (a relic id) are "" until earned.
    #[func]
    fn story(class: GString) -> VarDictionary {
        let Some(c) = parse_class(&class.to_string()) else { return VarDictionary::new() };
        let s = with(|p| p.story(c));
        let def = content().story_of(c);
        let told = s.chapter >= CHAPTERS;
        dict_of(&json!({
            "id": tt_core::model::class_sprite(c), "class": class_key(c), "name": def.map(|d| d.name.as_str()).unwrap_or_default(),
            "chapter": s.chapter, "chapters": CHAPTERS, "title": def.filter(|_| told).map(|d| d.title.as_str()).unwrap_or_default(),
            "keepsake": def.filter(|_| s.chapter >= 4).and_then(|d| d.keepsake.as_deref()).unwrap_or_default(),
            "keepsake_on": !s.keepsake_at_home, "alt": s.alt && told, "alt_open": told,
        }))
    }
    /// Carry the keepsake of the story, or leave it at home.
    #[func]
    fn set_keepsake(class: GString, on: bool) {
        if let Some(c) = parse_class(&class.to_string()) {
            with(|p| p.story_mut(c).keepsake_at_home = !on);
            save();
        }
    }
    /// Wear the other colours; false (and nothing happens) until the story is told.
    #[func]
    fn set_alt(class: GString, on: bool) -> bool {
        let Some(c) = parse_class(&class.to_string()).filter(|c| with(|p| p.story(*c).chapter >= CHAPTERS)) else { return false };
        with(|p| p.story_mut(c).alt = on);
        save();
        true
    }
    /// Five entries `{chapter, name, summary, done, time, pages}`, the last one the ending.
    #[func]
    fn journal(class: GString) -> VarArray {
        let c = parse_class(&class.to_string());
        c.into_iter().flat_map(|c| with(|p| p.journal(c))).map(|e| dict_of(&e).to_variant()).collect()
    }
    /// The ending shared by all: `{open, seen, told, name, pages}`.
    #[func]
    fn morning() -> VarDictionary {
        let name = content().stories.get("morning").map(|s| s.name.as_str()).unwrap_or_default();
        with(|p| {
            let open = p.morning();
            dict_of(
                &json!({ "open": open, "seen": p.morning_seen, "told": p.stories_told(), "name": name, "pages": if open { p.morning_pages() } else { vec![] } }),
            )
        })
    }
    #[func]
    fn set_morning_seen() {
        with(|p| p.morning_seen = true);
        save();
    }
    /// Highest Extinction level this class may choose.
    #[func]
    fn max_extinction(class: GString) -> i32 {
        with(|p| p.class(&crate::client::class_name(&class.to_string())).max_extinction)
    }
    /// Totals over all runs.
    #[func]
    fn lifetime() -> VarDictionary {
        dict_of(&with(|p| p.lifetime.clone()))
    }
    /// Finished runs, newest first.
    #[func]
    fn runs() -> VarArray {
        with(|p| p.runs.iter().map(|r| dict_of(r).to_variant()).collect())
    }
    /// Has this been met yet? `kind`: cards, relics, potions, enemies, events.
    #[func]
    fn is_seen(kind: GString, id: GString) -> bool {
        with(|p| p.seen.kind(&kind.to_string()).is_some_and(|s| s.contains(&id.to_string())))
    }
    #[func]
    fn seen(kind: GString) -> PackedStringArray {
        with(|p| p.seen.kind(&kind.to_string()).map(|s| s.iter().map(|i| GString::from(i.as_str())).collect()).unwrap_or_default())
    }
    /// All achievements: `{id, name, description, unlocked, unlocked_at, progress, target}`.
    #[func]
    fn achievements() -> VarArray {
        with(|p| ACHIEVEMENTS.iter().map(|a| achievement_dict(a, p).to_variant()).collect())
    }
    /// Has a daily run with today's seed (UTC) been finished?
    #[func]
    fn daily_done() -> bool {
        let today = Self::daily_seed().to_string();
        with(|p| p.runs.iter().any(|r| r.daily && r.seed == today))
    }
    /// Seed of today's daily run, "DAILY-2026-12-22".
    #[func]
    fn daily_seed() -> GString {
        GString::from(tt_server::util::daily_seed(tt_server::util::unix_now()).as_str())
    }
    /// Write now. Happens by itself after runs, achievements and changes to settings.
    #[func]
    fn save() {
        save();
    }
    /// Forget everything except the name and settings.
    #[func]
    fn reset_progress() {
        with(|p| *p = Profile { name: std::mem::take(&mut p.name), settings: std::mem::take(&mut p.settings), ..Default::default() });
        save();
    }
    /// Where the profile and local saves live (absolute path).
    #[func]
    fn data_path() -> GString {
        GString::from(data_dir().to_string_lossy().as_ref())
    }
}
