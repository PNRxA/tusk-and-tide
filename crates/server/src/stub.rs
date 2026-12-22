// TEMPORARY: stands in for tt_core::run until the engine lands.
use serde::{Deserialize, Serialize};
use tt_core::{protocol::*, schema::*};
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct RunConfig {
    pub code: String,
    pub seed: String,
    pub extinction: i32,
    pub daily: bool,
}
#[derive(Debug)]
pub struct CmdError {
    pub code: String,
    pub message: String,
}
#[derive(Clone, Serialize, Deserialize)]
pub struct Run {
    cfg: RunConfig,
    turn: i32,
    seats: Vec<(PlayerId, String, Class, bool, bool)>,
}
impl Run {
    pub fn new(cfg: RunConfig) -> Self {
        Run { cfg, turn: 0, seats: vec![] }
    }
    pub fn add_player(&mut self, id: PlayerId, name: &str, class: Class) -> Vec<GameEvent> {
        self.seats.push((id, name.into(), class, true, false));
        vec![]
    }
    pub fn set_connected(&mut self, id: PlayerId, on: bool) -> Vec<GameEvent> {
        for s in &mut self.seats {
            if s.0 == id {
                s.3 = on
            }
        }
        self.adv();
        vec![]
    }
    pub fn remove_player(&mut self, id: PlayerId) -> Vec<GameEvent> {
        self.seats.retain(|s| s.0 != id);
        self.adv();
        vec![]
    }
    fn adv(&mut self) {
        if self.seats.iter().any(|s| s.3) && self.seats.iter().all(|s| !s.3 || s.4) {
            self.turn += 1;
            for s in &mut self.seats {
                s.4 = false
            }
        }
    }
    pub fn apply(&mut self, id: PlayerId, c: Command) -> Result<Vec<GameEvent>, CmdError> {
        match c {
            Command::EndTurn { ready } => {
                for s in &mut self.seats {
                    if s.0 == id {
                        s.4 = ready
                    }
                }
                self.adv();
                Ok(vec![])
            }
            _ => Err(CmdError { code: "nope".into(), message: "nope".into() }),
        }
    }
    pub fn is_over(&self) -> bool {
        false
    }
    pub fn view(&self, _id: PlayerId) -> GameView {
        unimplemented!()
    }
}
