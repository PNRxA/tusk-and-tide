//! What a lobby settles before a run: the mode and its rules, and what every climber brings. Clients say what they like;
//! here it is brought within bounds, and the lobby shows what will really be played.
use crate::util;
use tt_core::{content::content, modes, protocol::*, run::RunConfig, schema::Id};

#[derive(Clone, Debug, Default, PartialEq)]
pub struct RoomOptions {
    pub extinction: i32,
    pub seed: Option<String>,
    pub public: bool,
    pub mode: Mode,
    pub modifiers: Vec<Id>,
    pub endless: bool,
}

impl RoomOptions {
    /// Without what the mode does not leave to the host, and only modifiers that exist and go together.
    pub fn cleaned(self) -> RoomOptions {
        let shared = self.mode.shared();
        let c = RunConfig { modifiers: self.modifiers, endless: self.endless, ..RunConfig::new("", "", self.extinction, self.mode) }.settle(content());
        RoomOptions {
            extinction: if shared { 0 } else { c.extinction },
            seed: self.seed.as_deref().and_then(util::clean_seed).filter(|_| !shared),
            public: self.public,
            mode: self.mode,
            modifiers: if shared { vec![] } else { c.modifiers },
            endless: c.endless,
        }
    }

    /// The seed that a daily or weekly climb has at this time.
    pub fn period(&self, now: u64) -> Option<String> {
        match self.mode {
            Mode::Daily => Some(util::daily_seed(now)),
            Mode::Weekly => Some(util::weekly_seed(now)),
            _ => None,
        }
    }

    /// The run that would start now. Without a seed of its own it gets `seed`.
    pub fn run(&self, code: &str, seed: &str) -> RunConfig {
        RunConfig {
            modifiers: self.modifiers.clone(),
            endless: self.endless,
            ..RunConfig::new(code, self.seed.as_deref().unwrap_or(seed), self.extinction, self.mode)
        }
        .settle(content())
    }
}

/// Bond, loadout and story within bounds. The loadout becomes the id of the one that will be played.
pub fn clean_climber(c: Climber) -> Climber {
    let bond = c.bond.clamp(0, tt_core::bond::MAX);
    let mut story = c.story;
    story.chapter = story.chapter.clamp(0, 5);
    let mut flags: Vec<Id> = vec![];
    for f in story.flags {
        if flags.len() < 48 && (1..=48).contains(&f.len()) && f.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_') && !flags.contains(&f) {
            flags.push(f);
        }
    }
    story.flags = flags;
    story.alt &= story.chapter == 5;
    let loadout = content().loadout(c.class, &c.loadout, bond).map(|l| l.id.clone()).unwrap_or_default();
    Climber { class: c.class, bond, loadout, story }
}

/// How the lobby shows somebody. Climbs that are the same for everybody know no loadouts and no stories.
pub fn lobby_player(id: PlayerId, name: &str, c: &Climber, shared: bool, ready: bool, connected: bool) -> LobbyPlayer {
    let told = c.story.chapter >= 5 && !shared;
    LobbyPlayer {
        id,
        name: name.into(),
        class: c.class,
        ready,
        connected,
        loadout: if shared { content().loadout(c.class, "", 0).map(|l| l.id.clone()).unwrap_or_default() } else { c.loadout.clone() },
        title: content().story_of(c.class).filter(|_| told).map(|s| s.title.clone()).filter(|t| !t.is_empty()),
        alt: told && c.story.alt,
    }
}

pub fn views(modifiers: &[Id]) -> Vec<TwistView> {
    modes::twist_views(content(), modifiers)
}
pub fn score_pct(modifiers: &[Id]) -> i32 {
    modes::score_pct(content(), modifiers)
}

#[cfg(test)]
mod tests {
    use super::*;
    use tt_core::schema::Class;

    #[test]
    fn a_climber_is_brought_within_bounds() {
        let story =
            StoryProgress { chapter: 99, flags: vec!["ok".into(), "ok".into(), "x".repeat(99), "[b]".into(), String::new()], keepsake: true, alt: true };
        let c = clean_climber(Climber { class: Class::Seal, bond: -7, loadout: "x".repeat(5000), story });
        assert_eq!((c.bond, c.story.chapter, c.story.flags, c.story.alt), (0, 5, vec!["ok".to_string()], true));
        assert!(c.loadout.len() < 50);
        let many = StoryProgress { chapter: 3, flags: (0..500).map(|i| format!("f{i}")).collect(), keepsake: true, alt: true };
        let c = clean_climber(Climber { story: many, ..Climber::new(Class::Dino) });
        assert_eq!((c.story.flags.len(), c.story.alt), (48, false));
    }

    #[test]
    fn a_mode_only_takes_what_it_allows() {
        let all: Vec<Id> = content().modifiers.keys().cloned().collect();
        let ask = |mode| RoomOptions {
            extinction: 99,
            seed: Some("a seed".into()),
            public: true,
            mode,
            modifiers: [all.clone(), all.clone(), vec!["nope".into()]].concat(),
            endless: true,
        };
        for mode in [Mode::Standard, Mode::Daily, Mode::Weekly, Mode::Custom, Mode::Endless] {
            let o = ask(mode).cleaned();
            assert_eq!(o.clone().cleaned(), o, "{mode:?}");
            assert_eq!(o.extinction, if mode.shared() { 0 } else { 15 });
            assert_eq!(o.seed.is_none(), mode.shared());
            assert_eq!(o.endless, matches!(mode, Mode::Custom | Mode::Endless));
            assert_eq!(o.period(0).is_some(), mode.shared());
            if mode != Mode::Custom {
                assert!(o.modifiers.is_empty());
            }
            for (i, m) in o.modifiers.iter().enumerate() {
                let d = &content().modifiers[m];
                assert!(!d.toll && !o.modifiers[..i].iter().any(|x| x == m || d.group.is_some() && content().modifiers[x].group == d.group), "{m}");
            }
        }
        // The same week, the same rules, whoever asks.
        let week = |code| ask(Mode::Weekly).cleaned().run(code, "WEEKLY-2026-W52");
        assert_eq!((week("A").extinction, week("A").modifiers), (week("B").extinction, week("B").modifiers));
        assert!((0..=5).contains(&week("A").extinction));
    }
}
