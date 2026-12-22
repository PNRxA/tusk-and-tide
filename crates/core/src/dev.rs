//! Cheats for looking at the late game. Only a server started with a dev boost uses them.
use crate::{protocol::PlayerId, run::Run};

impl Run {
    /// More max HP, and Might at the start of every fight.
    pub fn dev_boost(&mut self, id: PlayerId, hp: i32, might: i32) {
        self.toughen(id, hp);
        if let Some(p) = self.players.iter_mut().find(|p| p.id == id) { p.lifts += might; }
    }
}
