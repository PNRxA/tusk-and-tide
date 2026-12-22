//! `TtProfile`: the local profile for scripts. Everything is static: `TtProfile.name()`.
use crate::{
    client::parse_class,
    convert::{dict_of, from_variant, to_variant},
    profile::{ACHIEVEMENTS, Achievement, Profile, ProfileFile},
};
use godot::{classes::Os, prelude::*};
use std::{
    path::PathBuf,
    sync::{Mutex, MutexGuard, OnceLock, PoisonError},
};
use tt_core::{bond, schema::Class};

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
    /// `{runs, wins, best_score, best_floor, max_extinction, best_win}` for "Dino", "Seal", "Hyrax" or "Ptero".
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
