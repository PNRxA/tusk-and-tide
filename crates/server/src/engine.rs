//! The only place that calls the rules engine. Every call is fenced: a panic in the engine becomes
//! an error for that room, which then rolls back to its last good snapshot.
use crate::DevBoost;
use serde::{Deserialize, Serialize};
use std::panic::{AssertUnwindSafe, catch_unwind};
use tt_core::{
    protocol::*,
    run::{Run, RunConfig},
};

pub type Events = Vec<GameEvent>;

/// What went wrong inside an engine call.
#[derive(Debug)]
pub enum Fault {
    /// The rules said no; state is unchanged.
    Refused { code: String, message: String },
    /// The engine panicked; the caller must restore a snapshot.
    Crashed,
}

#[derive(Serialize, Deserialize)]
#[serde(transparent)]
pub struct Game(Run);

fn fenced<T>(what: &str, f: impl FnOnce() -> T) -> Result<T, Fault> {
    catch_unwind(AssertUnwindSafe(f)).map_err(|p| {
        let why = p.downcast_ref::<String>().map(String::as_str).or(p.downcast_ref::<&str>().copied()).unwrap_or("?");
        tracing::error!(what, why, "rules engine panicked");
        Fault::Crashed
    })
}

impl Game {
    pub fn start(cfg: RunConfig, players: &[(PlayerId, String, Climber)]) -> Result<(Game, Events), Fault> {
        fenced("start", || {
            let mut run = Run::new(cfg);
            let mut ev = vec![];
            for (id, name, climber) in players {
                ev.extend(run.add_climber(*id, name, climber));
            }
            (Game(run), ev)
        })
    }
    pub fn add_player(&mut self, id: PlayerId, name: &str, climber: &Climber) -> Result<Events, Fault> {
        fenced("add_player", || self.0.add_climber(id, name, climber))
    }
    pub fn boost(&mut self, id: PlayerId, b: DevBoost) {
        let _ = fenced("boost", || self.0.dev_boost(id, b.hp, b.might));
    }
    pub fn set_connected(&mut self, id: PlayerId, on: bool) -> Result<Events, Fault> {
        fenced("set_connected", || self.0.set_connected(id, on))
    }
    /// Time passes, for fights that nobody is left to fight.
    pub fn tick(&mut self) -> Result<Events, Fault> {
        fenced("tick", || self.0.tick())
    }
    /// Connected players the others are waiting for.
    pub fn holdups(&self) -> Vec<PlayerId> {
        fenced("holdups", || self.0.holdups()).unwrap_or_default()
    }
    pub fn remove_player(&mut self, id: PlayerId) -> Result<Events, Fault> {
        fenced("remove_player", || self.0.remove_player(id))
    }
    pub fn apply(&mut self, id: PlayerId, cmd: Command) -> Result<Events, Fault> {
        fenced("apply", || self.0.apply(id, cmd))?.map_err(|e| Fault::Refused { code: e.code, message: e.message })
    }
    /// Test hook: half-apply something, then blow up.
    pub(crate) fn crash(&mut self) -> Result<Events, Fault> {
        fenced("crash", || panic!("chaos monkey"))
    }
    pub fn view(&self, id: PlayerId) -> Result<GameView, Fault> {
        fenced("view", || self.0.view(id))
    }
    pub fn seed(&self) -> &str {
        &self.0.config().seed
    }
    pub fn is_over(&self) -> bool {
        fenced("is_over", || self.0.is_over()).unwrap_or(false)
    }
    pub fn save(&self) -> Result<String, Fault> {
        fenced("save", || serde_json::to_string(&self.0))?.map_err(|e| {
            tracing::error!(%e, "run does not serialise");
            Fault::Crashed
        })
    }
    pub fn load(text: &str) -> Result<Game, String> {
        match fenced("load", || serde_json::from_str::<Run>(text)) {
            Ok(Ok(r)) => Ok(Game(r)),
            Ok(Err(e)) => Err(e.to_string()),
            Err(_) => Err("engine panicked while loading".into()),
        }
    }
}

/// The least surprising thing to do for a player who has walked away. `None` = nothing sensible.
/// The first `leave` rewards have been tried and cannot be taken.
pub fn auto_command(v: &GameView, leave: usize) -> Option<Command> {
    if let Some(c) = &v.me.choice {
        return Some(Command::Choose { picks: (0..c.min.max(0) as u32).collect() });
    }
    match &v.room {
        RoomView::Map => v.map.options.first().map(|n| Command::VoteNode { node: *n }),
        RoomView::Combat { .. } => Some(Command::EndTurn { ready: true }),
        // The last option is by convention the polite refusal.
        RoomView::Event { options, done: false, .. } if !options.is_empty() => {
            options.iter().rposition(|o| o.enabled).map(|i| Command::PickEventOption { index: i as u32 })
        }
        // Where the others are going; nobody's climb ends because somebody else fell asleep.
        RoomView::Toll { options, votes, rest, .. } => {
            let others = v.players.iter().filter(|p| p.connected && p.id != v.me.id);
            if !rest.is_empty() && others.clone().count() > 0 && others.clone().all(|p| rest.contains(&p.id)) {
                return Some(Command::VoteRest);
            }
            let wanted = |i: u32| votes.iter().filter(|(_, x)| *x == i).count();
            (0..options.len() as u32).rev().max_by_key(|i| wanted(*i)).map(|index| Command::VoteToll { index })
        }
        // Going on forfeits what is left. Which card to add is a matter of taste, so that one is.
        RoomView::Rewards { rewards, .. } => {
            let take = rewards.iter().skip(leave).position(|r| !matches!(r, RewardView::Card)).map(|i| Command::TakeReward { index: (leave + i) as u32 });
            Some(take.unwrap_or(Command::Proceed))
        }
        RoomView::Over { .. } => None,
        _ => Some(Command::Proceed),
    }
}
