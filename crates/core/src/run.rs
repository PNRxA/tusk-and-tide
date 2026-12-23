//! A whole run: seats, map, rooms, and the command interface the server uses.
use crate::{combat::*, content::{Content, content}, map::Map, model::*, modes::*, protocol::*, schema::*, tune, view::*};
use rand::Rng;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct RunConfig {
    pub code: String, pub seed: String, pub extinction: i32,
    /// Old saves said `daily: true` or `false`.
    #[serde(alias = "daily", deserialize_with = "mode_or_daily")] pub mode: Mode,
    /// Modifier ids of a Custom run. Daily and Weekly runs work out their own.
    #[serde(default)] pub modifiers: Vec<Id>,
    /// Custom: go on after act 4.
    #[serde(default)] pub endless: bool,
}
impl RunConfig {
    pub fn new(code: &str, seed: &str, extinction: i32, mode: Mode) -> RunConfig { RunConfig { code: code.into(), seed: seed.into(), extinction, mode, modifiers: vec![], endless: false } }
}
fn mode_or_daily<'de, D: serde::Deserializer<'de>>(d: D) -> Result<Mode, D::Error> {
    #[derive(Deserialize)]
    #[serde(untagged)]
    enum Any { Daily(bool), Mode(Mode) }
    Ok(match Any::deserialize(d)? { Any::Daily(true) => Mode::Daily, Any::Daily(false) => Mode::Standard, Any::Mode(m) => m })
}
/// Old saves named twists like the variants of an enum: `BigGame` is `big_game` now.
fn modifiers_or_twists<'de, D: serde::Deserializer<'de>>(d: D) -> Result<Vec<Id>, D::Error> {
    let snake = |s: String| s.char_indices().flat_map(|(i, c)| (i > 0 && c.is_uppercase()).then_some('_').into_iter().chain(c.to_lowercase())).collect();
    Ok(Vec::<String>::deserialize(d)?.into_iter().map(snake).collect())
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CmdError { pub code: String, pub message: String }
pub(crate) fn err<T>(code: &str, message: &str) -> Result<T, CmdError> { Err(CmdError { code: code.into(), message: message.into() }) }

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub enum Room {
    Map,
    Combat(Box<Combat>),
    Rewards { boss: bool },
    Shop,
    Rest,
    Event(Id),
    Treasure,
    /// Between loops: these tolls are on offer.
    Toll(Vec<Id>),
    Over { victory: bool, killed_by: Option<String> },
}

/// The complete, serialisable state of a run. Same seed and same calls give the same run.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Run {
    #[serde(skip, default = "content")]
    pub(crate) db: &'static Content,
    pub(crate) cfg: RunConfig,
    pub(crate) act: i32,
    /// Region id of the act. Empty in old saves: the original one.
    #[serde(default)] pub(crate) region: String,
    pub(crate) floor: i32,
    pub(crate) map: Map,
    /// Encounter id of this act's boss.
    pub(crate) boss: Id,
    /// A second act boss still to come (Extinction 15).
    pub(crate) encore: Option<Id>,
    pub(crate) room: Room,
    pub(crate) players: Vec<Player>,
    pub(crate) seats: u32,
    pub(crate) uid: CardUid,
    /// Modifiers and tolls, in the order they came.
    #[serde(alias = "twists", deserialize_with = "modifiers_or_twists")] pub(crate) mods: Vec<Id>,
    /// Endless: how often the mountain has been climbed, and the regions of this climb.
    #[serde(default, rename = "loop")] pub(crate) loop_: i32,
    #[serde(default)] pub(crate) route: Vec<String>,
    /// What everybody has under `Rule::SharedPurse`.
    #[serde(default)] pub(crate) common: i32,
    /// What each player added to it before the first floor.
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")] pub(crate) brought: BTreeMap<PlayerId, i32>,
    /// Story flags of those in the middle of a chapter, from before it.
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")] pub(crate) half_told: BTreeMap<PlayerId, Vec<Id>>,
    /// `Player::told` of those who gave up their seat, in case they come back.
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")] pub(crate) heard: BTreeMap<PlayerId, Vec<(i32, i32)>>,
    /// The council in this room has decided.
    #[serde(default)] pub(crate) decided: Option<Decided>,
    /// Normal fights so far this act.
    pub(crate) fights: i32,
    pub(crate) seen_events: Vec<Id>,
    pub(crate) seen_fights: Vec<Id>,
    /// An event fight waiting for everyone to finish the event, and what winning it pays.
    pub(crate) brawl: Option<(Id, Vec<RunEffect>)>,
    pub(crate) purse: Vec<RunEffect>,
    pub(crate) slain: [i32; 3],
    pub(crate) map_rng: Rand,
    pub(crate) fight_rng: Rand,
    pub(crate) event_rng: Rand,
    #[serde(skip)]
    pub(crate) ev: Vec<GameEvent>,
    #[serde(skip)]
    pub(crate) depth: u8,
    /// A bot is only thinking: nobody will see the cards it plays.
    #[serde(skip)]
    pub(crate) quiet: bool,
}

pub(crate) fn not_fighting(held: bool) -> &'static str { if held { "You sit this fight out: the seat's last owner left during it." } else { "You join the fight next turn." } }

impl Run {
    pub fn new(cfg: RunConfig) -> Run { Run::with_content(cfg, content()) }

    pub fn with_content(cfg: RunConfig, db: &'static Content) -> Run {
        let cfg = cfg.settle(db);
        let seed = cfg.seed.clone();
        let mut run = Run {
            db, act: 0, region: String::new(), floor: 0, map: Map { nodes: vec![], at: None, visited: vec![] }, boss: String::new(), encore: None, room: Room::Map, players: vec![], seats: 0, uid: 0,
            mods: cfg.modifiers.clone(), loop_: 0, route: vec![], common: 0, brought: BTreeMap::new(), half_told: BTreeMap::new(), heard: BTreeMap::new(), decided: None, fights: 0, seen_events: vec![], seen_fights: vec![], brawl: None, purse: vec![], slain: [0; 3],
            map_rng: stream(&seed, "map"), fight_rng: stream(&seed, "combat"), event_rng: stream(&seed, "events"), ev: vec![], depth: 0, quiet: false, cfg,
        };
        run.next_act();
        run.ev.clear();
        let blessings: Vec<Id> = db.events.values().filter(|e| e.acts.contains(&0)).map(|e| e.id.clone()).collect();
        if let Some(id) = pick(&mut run.event_rng, &blessings).cloned() { run.room = Room::Event(id); }
        run
    }

    pub fn victory(&self) -> bool { matches!(self.room, Room::Over { victory: true, .. }) }
    /// Extra max HP, so test bots see the late game.
    #[doc(hidden)]
    pub fn toughen(&mut self, id: PlayerId, hp: i32) { if let Some(p) = self.players.iter_mut().find(|p| p.id == id) { p.max_hp += hp; p.hp += hp; } }
    /// Average HP of the party, for simulations.
    #[doc(hidden)]
    pub fn party_hp(&self) -> i64 { self.players.iter().map(|p| i64::from(p.hp)).sum::<i64>() / self.players.len().max(1) as i64 }
    /// ((act, tier, encounter), turn) of the current fight.
    /// Everything about the players, for balance tools.
    #[doc(hidden)]
    pub fn state_players(&self) -> &[Player] { &self.players }
    #[doc(hidden)]
    pub fn fight_info(&self) -> Option<((i32, String, String), i32)> {
        match &self.room { Room::Combat(c) => Some(((self.act, format!("{:?}", c.tier), c.encounter.clone()), c.turn)), _ => None }
    }
    pub fn is_over(&self) -> bool { matches!(self.room, Room::Over { .. }) }
    pub fn twists(&self) -> Vec<TwistView> { twist_views(self.db, &self.mods) }
    pub fn config(&self) -> &RunConfig { &self.cfg }
    pub fn players(&self) -> Vec<PlayerId> { self.players.iter().map(|p| p.id).collect() }
    fn ids(&self) -> Vec<PlayerId> { self.players() }

    // ------------------------------------------------------------ seats

    /// Seat a player at any time. Latecomers get cards, relics and gold to match the party.
    pub fn add_player(&mut self, id: PlayerId, name: &str, class: Class) -> Vec<GameEvent> { self.add_climber(id, name, &Climber::new(class)) }

    /// The same for a player with their own Bond, loadout and story. Daily and Weekly runs ignore those.
    pub fn add_climber(&mut self, id: PlayerId, name: &str, who: &Climber) -> Vec<GameEvent> {
        if self.players.len() >= MAX_PLAYERS || self.is_over() || self.pr(id).is_some() { return vec![]; }
        let db = self.db;
        let class = who.class;
        let ext = self.cfg.extinction;
        let shared = self.cfg.mode.shared();
        let avg = |f: &dyn Fn(&Player) -> i32| if self.players.is_empty() { None } else { Some(self.players.iter().map(f).sum::<i32>() / self.players.len() as i32) };
        let own = self.rules().find_map(|r| match r { Rule::StartGold(n) => Some(*n), _ => None }).unwrap_or(tune::START_GOLD);
        let gold = match avg(&|p| p.gold).filter(|_| self.floor > 0) { Some(n) => n, None if self.has_rule(&Rule::SharedPurse) => if self.floor > 0 { self.common } else { own + self.common }, None => own };
        let mut p = Player::new(id, name, class, self.seats, &self.cfg.seed);
        self.seats += 1;
        p.gold = gold;
        p.bond = if shared { crate::bond::MAX } else { who.bond.clamp(0, crate::bond::MAX) };
        if !shared { p.story = honest(who.story.clone()); }
        let loadout = db.loadout(class, if shared { "" } else { &who.loadout }, p.bond);
        if let Some(l) = loadout { p.loadout.clone_from(&l.id); p.max_hp = (p.max_hp + l.hp).max(1); }
        p.rules.clone_from(&self.mods);
        // Rules that change max HP come before Extinction takes its share.
        let start = self.rule_effects(|r| match r { Rule::Start(e) => Some(e), _ => None });
        for e in &start { if let RunEffect::MaxHp(n) = e { p.max_hp = (p.max_hp + n).max(1); } }
        if ext >= 14 { p.max_hp -= p.max_hp / 12; }
        // What the floors so far have cost everybody else.
        for e in self.rule_effects(|r| match r { Rule::EachFloor(e) => Some(e), _ => None }) { if let RunEffect::MaxHp(n) = e { p.max_hp = (p.max_hp + n * self.floor).max(1); } }
        p.hp = if ext >= 6 && self.floor == 0 { (p.max_hp * 9 / 10).max(1) } else { p.max_hp };
        for (card, n) in loadout.map_or(&[][..], |l| &l.deck) { for _ in 0..*n { if db.cards.contains_key(card) { self.uid += 1; p.deck.push(Card::new(self.uid, card, 0)); } } }
        if let Some(l) = loadout && db.relics.contains_key(&l.relic) { p.relics.push(Relic { id: l.relic.clone(), hooks: vec![] }); }
        if let Some(k) = db.story_of(class).and_then(|s| s.keepsake.as_ref()) && p.story.chapter >= 4 && p.story.keepsake && !p.has_relic(k) { p.relics.push(Relic { id: k.clone(), hooks: vec![] }); }
        p.told = self.heard.remove(&id).unwrap_or_default();
        self.players.push(p);
        let deck = self.rule_sum(|r| match r { Rule::RandomDeck(n) => Some(*n), _ => None });
        if deck > 0 {
            if let Some(p) = self.p(id) { p.deck.clear(); }
            for _ in 0..deck { self.effects(id, &[RunEffect::RandomCard { pool: None, rarity: None }]); }
        }
        self.resize_potions(id);
        self.ev.push(GameEvent::PlayerJoined { player: id, name: name.chars().take(24).collect(), class });

        let mut extra = vec![];
        if ext >= 10 { extra.push(RunEffect::RandomCard { pool: Some(Pool::Curse), rarity: None }); }
        // The party's average Gold already is what the rules left of it.
        extra.extend(start.into_iter().filter(|e| !matches!(e, RunEffect::MaxHp(_)) && (self.floor == 0 || !matches!(e, RunEffect::Gold(_)))));
        for _ in 0..self.floor / 6 { extra.push(RunEffect::RandomRelic(None)); }
        for _ in 0..self.floor / 2 { extra.push(RunEffect::CardReward { pool: None, rarity: None, upgraded: false }); }
        let acts = 4 * self.loop_ + self.act - 1;
        if acts > 0 { extra.push(RunEffect::UpgradeCards(2 * acts)); }
        self.effects(id, &extra);
        if self.floor > 0 && let Some(p) = self.p(id) { p.catching_up = !p.choices.is_empty(); }
        self.welcome(id);
        self.with_fight(|f| f.newcomer(id));
        self.finish_call()
    }

    /// Call every few seconds while someone is connected. Time only matters in a fight where all who
    /// still stand are away and a downed team-mate watches: each call plays one round of it.
    pub fn tick(&mut self) -> Vec<GameEvent> {
        self.with_fight(|f| f.tick());
        self.finish_call()
    }

    /// Connected players somebody else is waiting for right now.
    pub fn holdups(&self) -> Vec<PlayerId> {
        let late: Vec<PlayerId> = match &self.room {
            Room::Over { .. } => vec![],
            Room::Combat(c) => Look { c, players: &self.players, db: self.db }.holdups(),
            _ => self.awaited().into_iter().filter(|p| !self.is_ready(p)).map(|p| p.id).collect(),
        };
        if self.players.iter().any(|p| p.connected && !late.contains(&p.id)) { late } else { vec![] }
    }

    /// Give one player their private share of the current room.
    pub(crate) fn welcome(&mut self, id: PlayerId) {
        match &self.room {
            // A council that has decided has nothing left to ask.
            Room::Event(_) if self.decided.is_some() => {}
            Room::Event(e) => {
                let own = self.pr(id).and_then(|p| self.next_chapter(p)).map(|e| e.id.clone());
                let page = self.db.events.get(own.as_ref().unwrap_or(e)).and_then(|e| e.pages.first()).map(|p| p.id.clone());
                if own.is_some() && let Some(f) = self.pr(id).map(|p| p.story.flags.clone()) { self.half_told.insert(id, f); }
                if let Some(p) = self.p(id) { p.here.page = page; p.here.chapter = own; }
            }
            Room::Shop => self.stock_shop(id),
            Room::Treasure => self.fill_chest(id),
            _ => {}
        }
    }

    pub fn set_connected(&mut self, id: PlayerId, on: bool) -> Vec<GameEvent> {
        let seated = matches!(&self.room, Room::Combat(c) if c.fighter(id).is_some());
        let Some(p) = self.p(id) else { return vec![] };
        if p.connected == on { return vec![]; }
        p.connected = on;
        // Picks queued up while away must not hold the others up.
        if on && !seated && !p.choices.is_empty() && !matches!(self.room, Room::Event(_)) && let Some(p) = self.p(id) { p.catching_up = true; }
        if let Room::Combat(c) = &mut self.room && let Some(f) = c.fighters.iter_mut().find(|f| f.player == id) { f.ready = f.ended; }
        if !on { self.with_fight(|f| f.auto_resolve(id)); }
        self.finish_call()
    }

    pub fn remove_player(&mut self, id: PlayerId) -> Vec<GameEvent> {
        if self.pr(id).is_none() { return vec![]; }
        self.with_fight(|f| f.drop_player(id));
        if let Some(told) = self.pr(id).map(|p| p.told.clone()).filter(|t| !t.is_empty()) { self.heard.insert(id, told); }
        self.half_told.remove(&id);
        self.players.retain(|p| p.id != id);
        self.take_back(id);
        self.finish_call()
    }

    // ------------------------------------------------------------ commands

    /// Apply one command. On `Err` nothing has changed.
    pub fn apply(&mut self, id: PlayerId, cmd: Command) -> Result<Vec<GameEvent>, CmdError> {
        self.command(id, cmd)?;
        Ok(self.finish_call())
    }

    pub(crate) fn finish_call(&mut self) -> Vec<GameEvent> {
        // An empty party freezes the run; the next player to join picks it up.
        self.share_purse();
        if !self.players.is_empty() { self.settle(); }
        self.share_purse();
        std::mem::take(&mut self.ev)
    }

    /// Run something inside the current fight, if there is one.
    fn with_fight<T>(&mut self, f: impl FnOnce(&mut Fight) -> T) -> Option<T> {
        let Room::Combat(c) = &mut self.room else { return None };
        let mut fight = Fight { c, players: &mut self.players, db: self.db, ev: &mut self.ev, uid: &mut self.uid, fired: vec![], steps: 0, depth: 0, via: None, reacting: false, acting: None, spared: vec![], quiet: self.quiet };
        let out = f(&mut fight);
        // Units own HP during a fight; mirror it for everyone else.
        for x in &c.fighters {
            if let (Some(u), Some(p)) = (c.unit(x.unit), self.players.iter_mut().find(|p| p.id == x.player)) { p.hp = u.hp; }
        }
        Some(out)
    }

    #[cfg(test)]
    pub(crate) fn command_fight_apply(&mut self, id: PlayerId, status: &str, n: i32) {
        self.with_fight(|f| if let Some(u) = f.c.fighter(id).map(|x| x.unit) { f.apply(None, u, status, n); });
    }

    fn command(&mut self, id: PlayerId, cmd: Command) -> Result<(), CmdError> {
        let db = self.db;
        let Some(p) = self.pr(id) else { return err("not_in_run", "You are not in this run.") };
        if self.is_over() { return err("over", "This run is over."); }
        let asked = matches!(&self.room, Room::Combat(c) if c.fighter(id).is_some_and(|f| f.pending.is_some()));
        if (asked || !p.choices.is_empty()) && !matches!(cmd, Command::Choose { .. } | Command::GivePotion { .. } | Command::DiscardPotion { .. }) {
            return err("choice_pending", "Make your choice first.");
        }
        match cmd {
            Command::Choose { picks } => {
                let bounds = match p.choices.front() {
                    Some(c) => Some(self.bounds(p, c)),
                    None => match &self.room { Room::Combat(c) => c.fighter(id).and_then(|f| f.pending.as_ref()).map(|x| (x.ask.min, x.ask.max, x.ask.options.len() as i32)), _ => None },
                };
                let Some((min, max, len)) = bounds else { return err("no_choice", "There is nothing to choose.") };
                let n = picks.len() as i64;
                if n < i64::from(min) || n > i64::from(max) { return err("bad_pick", "Wrong number of picks."); }
                if picks.iter().enumerate().any(|(i, x)| i64::from(*x) >= i64::from(len) || picks[..i].contains(x)) { return err("bad_pick", "That is not one of the options."); }
                if p.choices.is_empty() { self.with_fight(|f| f.answer(id, &picks)); } else { self.decide(id, &picks); }
                Ok(())
            }
            Command::PlayCard { card, target } => match self.with_fight(|f| f.play(id, card, target)) {
                None => err("no_fight", "There is no fight."),
                Some(Err((code, msg))) => err(code, msg),
                Some(Ok(())) => Ok(()),
            },
            Command::EndTurn { ready } => {
                let Room::Combat(c) = &mut self.room else { return err("no_fight", "There is no fight.") };
                if c.side != Side::Players { return err("not_your_turn", "Not your turn."); }
                let Some(f) = c.fighters.iter_mut().find(|f| f.player == id) else { return err("not_fighting", not_fighting(c.held.contains(&id))) };
                if f.ended && !ready { return err("turn_over", "Your turn has ended."); }
                f.ready = ready;
                Ok(())
            }
            Command::UsePotion { slot, target } => self.use_potion(id, slot as usize, target),
            Command::DiscardPotion { slot } => {
                if self.potion_at(id, slot as usize).is_none() { return err("no_potion", "There is no potion there."); }
                if let Some(s) = self.p(id).and_then(|p| p.potions.get_mut(slot as usize)) { *s = None; }
                Ok(())
            }
            Command::GivePotion { slot, to } => {
                let Some(potion) = self.potion_at(id, slot as usize) else { return err("no_potion", "There is no potion there.") };
                let Some(friend) = self.pr(to).filter(|p| p.id != id) else { return err("bad_target", "Give it to a team-mate.") };
                if friend.has_mod(db, &Modifier::NoPotions) || friend.potions.iter().all(Option::is_some) { return err("potions_full", "They have no room for it."); }
                if let Some(s) = self.p(id).and_then(|p| p.potions.get_mut(slot as usize)) { *s = None; }
                self.give_potion(to, &potion);
                Ok(())
            }
            Command::VoteNode { node } => {
                if !matches!(self.room, Room::Map) { return err("not_now", "You are not on the map."); }
                if !self.map.options().contains(&node) { return err("bad_node", "You cannot go there."); }
                if let Some(p) = self.p(id) { p.here.vote = Some(node); }
                Ok(())
            }
            Command::VoteToll { .. } | Command::VoteRest => {
                let Room::Toll(offer) = &self.room else { return err("not_now", "There is no toll to pay here.") };
                let vote = match cmd { Command::VoteToll { index } if (index as usize) < offer.len() => index, Command::VoteRest => REST, _ => return err("bad_pick", "That is not one of the tolls.") };
                if let Some(p) = self.p(id) { p.here.vote = Some(vote); }
                Ok(())
            }
            Command::TakeReward { index } => self.take_reward(id, index as usize),
            Command::BuyItem { index } => if matches!(self.room, Room::Shop) { self.buy(id, index as usize) } else { err("not_now", "There is no shop here.") },
            Command::BuyRemoval => {
                if !matches!(self.room, Room::Shop) { return err("not_now", "There is no shop here."); }
                let price = self.removal_cost(p);
                if self.has_rule(&Rule::NoRemoval) { return err("not_allowed", "Nobody removes cards on this climb."); }
                if p.here.removal_used { return err("sold", "Only one card per visit."); }
                if p.gold < price { return err("poor", "Not enough Gold."); }
                if p.deck.is_empty() { return err("no_card", "Your deck is empty."); }
                self.ask(id, RunChoice::Remove { n: 1, paid: Some(price) });
                Ok(())
            }
            Command::Rest { action } => self.rest(id, action),
            Command::PickEventOption { index } => self.event_option(id, index as usize),
            Command::OpenChest => {
                if !matches!(self.room, Room::Treasure) { return err("not_now", "There is no chest here."); }
                if p.here.opened { return err("done", "It is empty now."); }
                let (gold, relic) = (p.here.chest_gold, p.here.chest_relic.clone());
                if let Some(p) = self.p(id) { p.here.opened = true; }
                self.gold(id, gold);
                if let Some(r) = relic { self.give_relic(id, &r); }
                self.fire(id, Trigger::ChestOpened, gold, None);
                Ok(())
            }
            Command::Proceed => {
                match &self.room {
                    Room::Rewards { .. } | Room::Shop | Room::Rest | Room::Treasure => {}
                    Room::Event(_) if p.here.page.is_none() => {}
                    Room::Event(_) => return err("not_done", "Pick an option first."),
                    _ => return err("not_now", "You cannot leave yet."),
                }
                if let Some(p) = self.p(id) { p.here.done = true; }
                Ok(())
            }
        }
    }

    fn potion_at(&self, id: PlayerId, slot: usize) -> Option<Id> { self.pr(id)?.potions.get(slot)?.clone() }

    /// Only plain healing and gold work between fights.
    pub(crate) fn works_outside(def: &PotionDef) -> bool {
        !def.effects.is_empty() && def.effects.iter().all(|e| matches!(e,
            Effect::Heal { amount: Amount::N(_), to: Who::Me | Who::Target | Who::AllAllies | Who::OtherAllies } | Effect::GainGold { amount: Amount::N(_) }))
    }

    fn use_potion(&mut self, id: PlayerId, slot: usize, target: Option<UnitId>) -> Result<(), CmdError> {
        let Some(potion) = self.potion_at(id, slot) else { return err("no_potion", "There is no potion there.") };
        let Some(def) = self.db.potions.get(&potion) else { return err("no_potion", "Unknown potion.") };
        if self.pr(id).is_some_and(|p| p.has_mod(self.db, &Modifier::NoPotions)) { return err("no_potions", "You can no longer use potions. A team-mate still can."); }
        if let Room::Combat(c) = &self.room {
            let Some(f) = c.fighter(id) else { return err("not_fighting", not_fighting(c.held.contains(&id))) };
            if !c.alive(f.unit) { return err("downed", "You are down. Your team can still win this."); }
            if c.side != Side::Players { return err("not_your_turn", "Not your turn."); }
            let (unit, targeting) = (f.unit, def.targeting);
            let aim = match self.with_fight(|f| f.aim(targeting, unit, target)) { Some(Ok(t)) => t, Some(Err((c, m))) => return err(c, m), None => return err("no_fight", "There is no fight.") };
            if let Some(s) = self.p(id).and_then(|p| p.potions.get_mut(slot)) { *s = None; }
            self.with_fight(|f| f.potion(id, &potion, aim));
            return Ok(());
        }
        if !Run::works_outside(def) { return err("combat_only", "That only works in a fight."); }
        if let Some(s) = self.p(id).and_then(|p| p.potions.get_mut(slot)) { *s = None; }
        self.ev.push(GameEvent::PotionUsed { player: id, id: potion, target: None });
        for e in &def.effects {
            match e {
                Effect::Heal { amount: Amount::N(n), to } => match to {
                    Who::AllAllies => for p in self.ids() { self.hp(p, *n); },
                    Who::OtherAllies => for p in self.ids() { if p != id { self.hp(p, *n); } },
                    // Out of a fight there are no units to aim at: a targeted potion goes to the drinker.
                    _ => self.hp(id, *n),
                },
                Effect::GainGold { amount: Amount::N(n) } => self.gold(id, *n),
                _ => {}
            }
        }
        Ok(())
    }

    fn take_reward(&mut self, id: PlayerId, i: usize) -> Result<(), CmdError> {
        let db = self.db;
        if !matches!(self.room, Room::Rewards { .. }) { return err("not_now", "There are no rewards here."); }
        let Some(p) = self.p(id) else { return err("not_in_run", "You are not in this run.") };
        match p.here.rewards.get(i).cloned() {
            None => return err("no_item", "There is nothing there."),
            Some(Reward::Card(cards)) => { self.ask(id, RunChoice::Cards { cards, from_reward: true }); return Ok(()); }
            Some(Reward::Potion(x)) => {
                if p.has_mod(db, &Modifier::NoPotions) { return err("no_potions", "You cannot carry potions."); }
                if p.potions.iter().all(Option::is_some) { return err("potions_full", "Your potion slots are full."); }
                p.here.rewards.remove(i);
                self.give_potion(id, &x);
            }
            Some(Reward::Gold(n)) => { p.here.rewards.remove(i); self.gold(id, n); }
            Some(Reward::Relic(r)) => { p.here.rewards.remove(i); self.give_relic(id, &r); }
        }
        Ok(())
    }

    // ------------------------------------------------------------ rest

    pub(crate) fn rest_options(&self, p: &Player) -> Vec<RestOption> {
        let db = self.db;
        let has = |m: Modifier| p.has_mod(db, &m);
        let bonus = p.sum(db, |m| match m { Modifier::RestHealPct(n) => Some(*n), _ => None });
        let heal = p.max_hp * (tune::REST_HEAL_PCT + bonus) / 100;
        let free = !p.here.rested;
        let opt = |action, name: &str, text: String, enabled: bool| RestOption { action, name: name.into(), text, enabled: enabled && free };
        let mut v = vec![
            opt(RestAction::Rest, "Rest", format!("Heal {heal} HP."), !has(Modifier::NoRest)),
            opt(RestAction::Smith, "Practise", "Upgrade a card.".into(), !has(Modifier::NoSmith) && p.deck.iter().any(|c| c.upgradable(db))),
        ];
        for o in self.players.iter().filter(|o| o.id != p.id) {
            v.push(opt(RestAction::Mend { to: o.id }, &format!("Mend {}", o.name), format!("Heal {} for {} HP.", o.name, o.max_hp * tune::MEND_HEAL_PCT / 100), o.hp < o.max_hp));
        }
        match p.class {
            Class::Dino => v.push(opt(RestAction::Lift, "Lift Rocks", format!("Start every fight with 1 more Might. ({}/{} times)", p.lifts, tune::MAX_LIFTS), p.lifts < tune::MAX_LIFTS)),
            Class::Ptero => v.push(opt(RestAction::Dig, "Scavenge", "Find 30 Gold and a random potion.".into(), true)),
            Class::Seal => v.push(opt(RestAction::Dig, "Go Diving", "Find 30 Gold and a random potion.".into(), true)),
            Class::Hyrax => v.push(opt(RestAction::Dig, "Dig a Burrow", "Find 30 Gold and a random potion.".into(), true)),
            Class::Mammoth => v.push(opt(RestAction::Dig, "Dig up Roots", "Find 30 Gold and a random potion.".into(), true)),
        }
        v
    }

    fn rest(&mut self, id: PlayerId, action: RestAction) -> Result<(), CmdError> {
        if !matches!(self.room, Room::Rest) { return err("not_now", "There is no campfire here."); }
        let Some(p) = self.pr(id) else { return err("not_in_run", "You are not in this run.") };
        if p.here.rested { return err("done", "You have already used this campfire."); }
        if !self.rest_options(p).iter().any(|o| o.action == action && o.enabled) { return err("not_allowed", "You cannot do that here."); }
        let bonus = p.sum(self.db, |m| match m { Modifier::RestHealPct(n) => Some(*n), _ => None });
        let heal = p.max_hp * (tune::REST_HEAL_PCT + bonus) / 100;
        match action {
            RestAction::Smith => { self.ask(id, RunChoice::Upgrade { n: 1, smith: true }); return Ok(()); }
            RestAction::Rest => self.hp(id, heal),
            RestAction::Mend { to } => { let n = self.pr(to).map_or(0, |o| o.max_hp * tune::MEND_HEAL_PCT / 100); self.hp(to, n); }
            RestAction::Dig => { self.effects(id, &[RunEffect::Gold(30), RunEffect::RandomPotion]); }
            RestAction::Lift => if let Some(p) = self.p(id) { p.lifts += 1; },
        }
        if let Some(p) = self.p(id) { p.here.rested = true; }
        self.fire(id, Trigger::RestTaken, 1, None);
        Ok(())
    }

    // ------------------------------------------------------------ events

    pub(crate) fn page(&self, p: &Player) -> Option<&'static EventPage> {
        self.event_of(p)?.pages.iter().find(|x| Some(&x.id) == p.here.page.as_ref())
    }

    fn event_option(&mut self, id: PlayerId, i: usize) -> Result<(), CmdError> {
        if !matches!(self.room, Room::Event(_)) { return err("not_now", "Nothing is happening here."); }
        let Some(page) = self.pr(id).and_then(|p| self.page(p)) else { return err("done", "This is over.") };
        let Some(o) = page.options.get(i) else { return err("bad_pick", "That is not one of the options.") };
        if o.requires.as_ref().is_some_and(|c| !self.holds(id, c)) { return err("not_allowed", "You cannot do that."); }
        if self.debating() {
            if let Some(p) = self.p(id) { p.here.vote = Some(i as u32); }
            return Ok(());
        }
        let out = self.effects(id, &o.effects);
        let text = out.result.or((!o.result.is_empty()).then(|| o.result.clone()));
        let Some(p) = self.p(id) else { return Ok(()) };
        p.here.page = out.page;
        p.here.result = text;
        if p.here.page.is_none() && p.here.chapter.is_some() { self.advance_story(id); }
        Ok(())
    }

    // ------------------------------------------------------------ flow

    /// Players the party waits for.
    fn awaited(&self) -> Vec<&Player> { self.players.iter().filter(|p| p.connected && !p.catching_up).collect() }

    /// Advance until a decision is needed.
    fn settle(&mut self) {
        for _ in 0..12 {
            for i in 0..self.players.len() {
                self.skip_questions(self.players[i].id);
                if self.players[i].choices.is_empty() { self.players[i].catching_up = false; }
            }
            match &self.room {
                Room::Over { .. } => return,
                Room::Map => {
                    let a = self.awaited();
                    if a.is_empty() || a.iter().any(|p| p.here.vote.is_none()) { return; }
                    let votes: Vec<u32> = a.iter().filter_map(|p| p.here.vote).collect();
                    let Some(node) = majority(&mut self.map_rng, &votes) else { return };
                    self.enter(node);
                }
                Room::Combat(_) => match self.with_fight(|f| f.settle()) {
                    Some(Outcome::Won) => self.won(),
                    Some(Outcome::Lost) => {
                        let (killed_by, slain) = match &self.room { Room::Combat(c) => (c.killed_by.clone(), c.slain), _ => (None, 0) };
                        self.slain[0] += slain;
                        self.over(false, killed_by);
                    }
                    _ => return,
                },
                Room::Toll(_) => {
                    let a = self.awaited();
                    let votes: Vec<u32> = a.iter().filter_map(|p| p.here.vote).collect();
                    if a.is_empty() || votes.len() < a.len() { return; }
                    self.pass_toll(&votes);
                }
                Room::Event(_) if self.debating() => {
                    let a = self.awaited();
                    if a.is_empty() || a.iter().any(|p| p.here.vote.is_none() || !p.choices.is_empty()) { return; }
                    // Once more round: what it did may ask questions that nobody can answer.
                    self.decide_council();
                }
                _ => {
                    let a = self.awaited();
                    if a.is_empty() || a.iter().any(|p| !p.here.done || !p.choices.is_empty()) { return; }
                    self.leave();
                }
            }
        }
    }

    fn enter(&mut self, node: u32) {
        let Some(kind) = self.map.node(node).map(|n| n.kind) else { return };
        self.map.at = Some(node);
        self.map.visited.push(node);
        self.floor += 1;
        for p in &mut self.players { p.here = Here::default(); }
        self.decided = None;
        self.ev.push(GameEvent::RoomEntered { kind });
        let toll = self.rule_effects(|r| match r { Rule::EachFloor(e) => Some(e), _ => None });
        for p in self.ids() { self.fire(p, Trigger::RoomEntered, self.floor, None); self.effects(p, &toll); }
        match kind {
            NodeKind::Combat => {
                let tier = if self.fights < tune::EASY_FIGHTS && self.act < 4 && self.loop_ == 0 { Tier::Easy } else { Tier::Normal };
                self.fights += 1;
                let id = self.draw_encounter(tier);
                self.fight(id);
            }
            NodeKind::Elite => { let id = self.draw_encounter(Tier::Elite); self.fight(id); }
            NodeKind::Boss => { let id = self.boss.clone(); self.fight(Some(id)); }
            NodeKind::Rest => self.room = Room::Rest,
            NodeKind::Shop => {
                self.room = Room::Shop;
                for p in self.ids() { self.fire(p, Trigger::ShopEntered, 1, None); self.stock_shop(p); }
            }
            NodeKind::Treasure => { self.room = Room::Treasure; for p in self.ids() { self.fill_chest(p); } }
            NodeKind::Event => match self.draw_event() {
                Some(id) => { self.room = Room::Event(id); for p in self.ids() { self.welcome(p); } }
                None => { let id = self.draw_encounter(Tier::Normal); self.fight(id); }
            },
        }
    }

    fn fill_chest(&mut self, id: PlayerId) {
        let relic = self.roll_relic(id, None, &[]);
        if let Some(p) = self.p(id) { p.here.chest_gold = p.rng.random_range(25..=50); p.here.chest_relic = relic; }
    }

    pub(crate) fn draw_encounter(&mut self, tier: Tier) -> Option<Id> {
        let all: Vec<&EncounterDef> = self.db.encounters.values().filter(|e| self.lives_here(e) && e.tier == tier).collect();
        let fresh: Vec<&EncounterDef> = all.iter().filter(|e| !self.seen_fights.contains(&e.id)).copied().collect();
        let v = if fresh.is_empty() { all } else { fresh };
        let w: Vec<i32> = v.iter().map(|e| e.weight.unwrap_or(10)).collect();
        let e = v.get(weighted(&mut self.fight_rng, &w)?)?;
        self.seen_fights.push(e.id.clone());
        Some(e.id.clone())
    }

    pub(crate) fn draw_event(&mut self) -> Option<Id> {
        let party = self.awaited().len() > 1;
        // The finale has no events of its own. Where one takes the place of its shop, act 3 lends one.
        let bare = self.land() == 4 && !self.db.events.values().any(|e| self.fits_here(e) && !e.acts.contains(&0) && e.story.is_none());
        let ok = |e: &&EventDef, seen: bool| {
            (self.fits_here(e) || (bare && e.region.is_none() && e.acts.contains(&3))) && !e.acts.contains(&0) && e.story.is_none() && (party || e.council.is_none()) && (seen || !self.seen_events.contains(&e.id))
                && e.requires.as_ref().is_none_or(|c| self.players.iter().any(|p| self.holds(p.id, c)))
        };
        let mut v: Vec<Id> = self.db.events.values().filter(|e| ok(e, false)).map(|e| e.id.clone()).collect();
        if v.is_empty() { v = self.db.events.values().filter(|e| ok(e, true)).map(|e| e.id.clone()).collect(); }
        let id = pick(&mut self.event_rng, &v)?.clone();
        self.seen_events.push(id.clone());
        Some(id)
    }

    pub(crate) fn fight(&mut self, id: Option<Id>) {
        let Some(def) = id.and_then(|id| self.db.encounters.get(&id)) else {
            // Content without a suitable encounter: treat the room as won.
            self.room = Room::Rewards { boss: false };
            return;
        };
        for p in &mut self.players { p.here = Here::default(); }
        let seated = self.players.iter().filter(|p| !p.catching_up).count();
        // When everyone is busy choosing, whoever is here will be along.
        let party = if seated > 0 { seated } else { self.players.iter().filter(|p| p.connected).count().max(1) } as i32;
        let ext = self.cfg.extinction;
        let (dmg_at, hp_at) = match def.tier { Tier::Elite => (3, 8), Tier::Boss => (4, 9), _ => (2, 7) };
        let mut hp = 100 + tune::coop_hp_pct(def.act, def.tier, party);
        let mut damage = tune::coop_damage_pct(def.act, party);
        if ext >= hp_at { hp += hp * tune::EXT_HP_PCT / 100; }
        if ext >= dmg_at { damage += tune::EXT_DAMAGE_PCT; }
        let here = |t: &Option<Tier>| t.is_none_or(|t| t == def.tier || (t == Tier::Normal && !matches!(def.tier, Tier::Elite | Tier::Boss)));
        hp += scale(hp, self.rule_sum(|r| match r { Rule::EnemyHpPct(n, t) if here(t) => Some(*n), _ => None }).max(-90));
        damage += self.rule_sum(|r| match r { Rule::EnemyDamagePct(n, t) if here(t) => Some(*n), _ => None });
        let (more, harder, extra_hits) = loop_growth(self.loop_, self.act, def.act);
        hp = scale(hp, more);
        damage = scale(100 + damage, 100 + harder) - 100;
        let start = self.rules().filter_map(|r| match r { Rule::EnemyStart(s, n) => Some((s.clone(), *n)), _ => None }).collect();
        let hero_start = self.rules().filter_map(|r| match r { Rule::HeroStart(s, n) => Some((s.clone(), *n)), _ => None }).collect();
        let restless = self.rules().filter_map(|r| match r { Rule::Restless(t, n) => Some((*t, *n)), _ => None }).collect();
        let rng = stream(&format!("{}:{}", self.cfg.seed, self.fight_rng.random::<u64>()), "fight");
        self.ev.push(GameEvent::CombatStarted { encounter: def.name.clone(), tier: def.tier });
        self.room = Room::Combat(Box::new(Combat::new(def, rng, party)));
        self.with_fight(|f| f.begin(def, Setup { hp_pct: hp, damage_pct: damage, extra_hits, start, hero_start, restless }));
    }

    fn won(&mut self) {
        self.with_fight(|f| f.finish());
        let Room::Combat(c) = &self.room else { return };
        let (tier, slain) = (c.tier, c.slain);
        self.slain[0] += slain;
        match tier { Tier::Elite => self.slain[1] += 1, Tier::Boss => self.slain[2] += 1, _ => {} }
        self.ev.push(GameEvent::CombatWon);
        for p in self.ids() {
            if let Some(x) = self.p(p).filter(|x| x.hp <= 0) {
                x.hp = (1 + x.max_hp * tune::REVIVE_PCT / 100).min(x.max_hp);
                self.ev.push(GameEvent::PlayerRevived { player: p });
            }
        }
        if tier == Tier::Boss && self.act >= 4 && !self.cfg.endless { return self.over(true, None); }
        self.room = Room::Rewards { boss: tier == Tier::Boss };
        let purse = std::mem::take(&mut self.purse);
        let after = self.rule_effects(|r| match r { Rule::AfterBoss(e) => Some(e), _ => None });
        for p in self.ids() {
            if let Some(x) = self.p(p) { x.here = Here::default(); }
            self.fire(p, Trigger::CombatEnd, 1, None);
            self.fight_rewards(p, tier);
            if tier == Tier::Boss { self.effects(p, &after); }
            self.effects(p, &purse);
        }
    }

    pub(crate) fn over(&mut self, victory: bool, killed_by: Option<String>) {
        self.room = Room::Over { victory, killed_by };
        for p in &mut self.players { p.choices.clear(); }
        if victory { self.endings(); }
        self.ev.push(GameEvent::RunOver { victory });
    }

    /// Everyone is done here.
    pub(crate) fn leave(&mut self) {
        self.untell();
        for p in self.ids() { self.collect_leftovers(p); }
        for p in &mut self.players {
            p.here = Here::default();
            // Whoever is away or still catching up answers these later, without holding up the rest.
            if !p.choices.is_empty() { p.catching_up = true; }
        }
        let boss = self.room == Room::Rewards { boss: true };
        if let Some((id, rewards)) = self.brawl.take() {
            self.purse = rewards;
            return self.fight(Some(id));
        }
        self.room = Room::Map;
        if boss {
            if let Some(id) = self.encore.take() { self.floor += 1; return self.fight(Some(id)); }
            if self.act >= 4 { self.crossroads(); } else { self.next_act(); }
        }
    }

    pub(crate) fn next_act(&mut self) {
        self.act += 1;
        if self.act > 4 { self.begin_loop(); }
        self.fights = 0;
        self.seen_fights.clear();
        self.region = match self.route.get(self.act as usize - 1) { Some(r) => r.clone(), None => self.draw_region() };
        self.map = Map::generate(&mut self.map_rng, self.act, self.cfg.extinction >= 1);
        for r in self.rules().collect::<Vec<_>>() {
            // No elite waits before row 5, whatever it takes the place of.
            if let Rule::Swap(a, b) = r { for n in &mut self.map.nodes { if n.kind == *a && *a != NodeKind::Boss && (*b != NodeKind::Elite || n.row >= 5 || self.act >= 4) { n.kind = *b; } } }
        }
        let bosses: Vec<Id> = self.db.encounters.values().filter(|e| self.lives_here(e) && e.tier == Tier::Boss)
            // The last boss is what the last region is about: its ending has to be true.
            .filter(|e| self.act < 4 || e.region() == self.region()).map(|e| e.id.clone()).collect();
        let order = sample(&mut self.map_rng, &bosses, 2);
        self.boss = order.first().cloned().unwrap_or_default();
        self.encore = if (self.act == 3 && self.cfg.extinction >= 15) || (self.act <= 3 && self.has_rule(&Rule::SecondBoss)) { order.get(1).cloned() } else { None };
        if self.act > 1 || self.loop_ > 0 {
            let usual = if self.cfg.extinction >= 5 { tune::ACT_HEAL_PCT.1 } else { tune::ACT_HEAL_PCT.0 };
            let pct = self.rules().find_map(|r| match r { Rule::ActHealPct(n) => Some(*n), _ => None }).unwrap_or(usual);
            let dues = self.rule_effects(|r| match r { Rule::EachAct(e) => Some(e), _ => None });
            for p in self.ids() { let n = self.pr(p).map_or(0, |p| (p.max_hp - p.hp) * pct / 100); self.hp(p, n); self.effects(p, &dues); }
        }
        self.ev.push(GameEvent::ActStarted { act: self.act, name: region_name(self.region()).into() });
    }

    /// The mountain again: three regions of acts 1 to 3 in any order, then one of the last two.
    fn begin_loop(&mut self) {
        self.act = 1;
        self.loop_ += 1;
        let all: Vec<String> = REGIONS.iter().filter(|r| r.0 < 4 && self.usable(r.0, r.1)).map(|r| r.1.to_string()).collect();
        self.route = sample(&mut self.map_rng, &all, 3);
        self.ev.push(GameEvent::LoopStarted { loop_: self.loop_ });
    }

    /// Is this fight met in the current region? With `MixedRegions` in its siblings too.
    fn lives_here(&self, e: &EncounterDef) -> bool { e.act == self.land() && (e.region() == self.region() || self.has_rule(&Rule::MixedRegions)) }

    /// Does the content have fights of every kind for a region?
    fn usable(&self, act: i32, region: &str) -> bool {
        let tiers: &[Tier] = if act >= 4 { &[Tier::Elite, Tier::Boss] } else { &[Tier::Easy, Tier::Normal, Tier::Elite, Tier::Boss] };
        tiers.iter().all(|t| self.db.encounters.values().any(|e| e.act == act && e.region() == region && e.tier == *t))
    }

    pub fn region(&self) -> &str { if self.region.is_empty() { home_region(self.act) } else { &self.region } }

    /// One of the act's regions, each as likely as the other. Content without fights for one never goes there.
    fn draw_region(&mut self) -> String {
        let act = self.act.clamp(1, 4);
        let v: Vec<&str> = REGIONS.iter().filter(|r| r.0 == act && self.usable(act, r.1)).map(|r| r.1).collect();
        if v.len() < 2 { return v.first().copied().unwrap_or(home_region(act)).into(); }
        pick(&mut self.map_rng, &v).copied().unwrap_or_default().into()
    }

    // ------------------------------------------------------------ views

    pub fn view(&self, id: PlayerId) -> GameView {
        let db = self.db;
        let fight = match &self.room { Room::Combat(c) => Some(Look { c, players: &self.players, db }), _ => None };
        let me = self.pr(id);
        GameView {
            code: self.cfg.code.clone(), seed: self.cfg.seed.clone(), act: self.act, act_name: region_name(self.region()).into(), region: self.region().into(), floor: self.floor, extinction: self.cfg.extinction,
            boss: db.encounters.get(&self.boss).map(|e| e.name.clone()).unwrap_or_default(),
            me: PlayerView {
                id, deck: me.map(|p| p.deck.iter().map(|c| plain_card(db, c)).collect()).unwrap_or_default(),
                potions: me.map(|p| p.potions.iter().map(|x| x.as_ref().map(|x| potion_view(db, x, !p.has_mod(db, &Modifier::NoPotions) && (fight.is_some() || db.potions.get(x).is_some_and(Run::works_outside))))).collect()).unwrap_or_default(),
                choice: me.and_then(|p| self.choice_view(p)).or(fight.and_then(|l| l.ask_view(id))),
                removal_cost: me.map_or(tune::REMOVAL_COST, |p| self.removal_cost(p)),
                story: me.map(|p| p.story.clone()).unwrap_or_default(),
            },
            players: self.players.iter().map(|p| self.summary_of(p)).collect(),
            map: MapView {
                nodes: self.map.nodes.clone(), at: self.map.at, visited: self.map.visited.clone(), options: if matches!(self.room, Room::Map) { self.map.options() } else { vec![] },
                votes: if matches!(self.room, Room::Map) { self.players.iter().filter_map(|p| p.here.vote.map(|v| (p.id, v))).collect() } else { vec![] },
            },
            room: self.room_view(id, fight),
            twists: self.twists(), mode: self.cfg.mode, endless: self.cfg.endless, loop_: self.loop_, score_pct: score_pct(self.db, &self.mods),
        }
    }

    /// Done here, with nothing left to answer.
    fn is_ready(&self, p: &Player) -> bool {
        !p.connected || (p.choices.is_empty() && match &self.room {
            Room::Map | Room::Toll(_) => p.here.vote.is_some(),
            Room::Event(_) if self.debating() => p.here.vote.is_some(),
            Room::Combat(c) => c.fighter(p.id).is_some_and(|f| (f.ready && f.pending.is_none()) || !c.alive(f.unit)),
            _ => p.here.done,
        })
    }

    fn summary_of(&self, p: &Player) -> PlayerSummary {
        let ready = self.is_ready(p);
        let (title, alt) = self.honours(p);
        PlayerSummary {
            loadout: p.loadout.clone(), title, alt,
            id: p.id, name: p.name.clone(), class: p.class, hp: p.hp, max_hp: p.max_hp, gold: p.gold, connected: p.connected, ready,
            relics: p.relics.iter().map(|r| relic_view(self.db, r)).collect(), potions: p.potions.clone(), deck_size: p.deck.len() as i32,
            deck: p.deck.iter().map(|c| plain_card(self.db, c)).collect(),
        }
    }

    fn choice_view(&self, p: &Player) -> Option<ChoiceView> {
        let c = p.choices.front()?;
        let (min, max, _) = self.bounds(p, c);
        let n = |n: i32| if n == 1 { "a card".to_string() } else { format!("{n} cards") };
        let prompt = match c {
            RunChoice::Cards { .. } => "Choose a card to add to your deck".into(),
            RunChoice::Relics { .. } => "Choose a relic".into(),
            RunChoice::Remove { .. } => format!("Choose {} to remove", n(max)),
            RunChoice::Upgrade { .. } => format!("Choose {} to upgrade", n(max)),
            RunChoice::Transform { .. } => format!("Choose {} to transform", n(max)),
            RunChoice::Duplicate => "Choose a card to copy".into(),
            RunChoice::Potion { .. } => "No room for another potion: choose one to leave behind".into(),
            RunChoice::Then(_) => return None,
        };
        let options = match c {
            RunChoice::Relics { relics } => relics.iter().map(|r| ChoiceOption::Relic { relic: relic_id_view(self.db, r) }).collect(),
            RunChoice::Potion { .. } => self.spare_potions(p, c).iter().map(|(_, x)| ChoiceOption::Potion { potion: potion_view(self.db, x, false) }).collect(),
            c => self.candidates(p, c).iter().map(|c| ChoiceOption::Card { card: plain_card(self.db, c) }).collect(),
        };
        // Even outside a fight, odd in one, so the two can never be mistaken for each other.
        Some(ChoiceView { id: p.questions.wrapping_add(1).wrapping_mul(2), prompt, options, min, max })
    }

    fn room_view(&self, id: PlayerId, fight: Option<Look>) -> RoomView {
        let db = self.db;
        let nobody = Here::default();
        let me = self.pr(id);
        let here = me.map_or(&nobody, |p| &p.here);
        match &self.room {
            Room::Map => RoomView::Map,
            Room::Combat(_) => match fight { Some(l) => RoomView::Combat { combat: Box::new(l.combat_view(id)) }, None => RoomView::Map },
            Room::Rewards { boss } => RoomView::Rewards {
                boss: *boss,
                rewards: here.rewards.iter().map(|r| match r {
                    Reward::Gold(n) => RewardView::Gold { amount: *n }, Reward::Card(_) => RewardView::Card,
                    Reward::Relic(r) => RewardView::Relic { relic: relic_id_view(db, r) }, Reward::Potion(x) => RewardView::Potion { potion: potion_view(db, x, false) },
                }).collect(),
            },
            Room::Shop => RoomView::Shop {
                items: here.stock.iter().map(|s| ShopItem { price: s.price, sale: s.sale, sold: s.sold, item: match &s.goods {
                    Goods::Card(c) => ChoiceOption::Card { card: plain_card(db, c) }, Goods::Relic(r) => ChoiceOption::Relic { relic: relic_id_view(db, r) }, Goods::Potion(x) => ChoiceOption::Potion { potion: potion_view(db, x, false) },
                } }).collect(),
                removal_cost: me.map_or(tune::REMOVAL_COST, |p| self.removal_cost(p)), removal_available: me.is_some_and(|p| !p.here.removal_used && !p.deck.is_empty()) && !self.has_rule(&Rule::NoRemoval),
            },
            Room::Rest => RoomView::Rest { actions: me.map(|p| self.rest_options(p)).unwrap_or_default(), taken: here.rested },
            Room::Event(e) => {
                let def = me.map_or_else(|| db.events.get(e), |p| self.event_of(p));
                let flags = me.map_or(&[][..], |p| &p.story.flags);
                let page = me.and_then(|p| self.page(p));
                // The outcome of the last option comes first, then the new page.
                let mut text = here.result.clone().unwrap_or_default();
                if let Some(p) = page { if !text.is_empty() { text += "\n\n"; } text += &flagged(&p.text, &p.if_flag, flags); }
                RoomView::Event {
                    id: def.map_or(e.clone(), |d| d.id.clone()), name: def.map_or(e.clone(), |d| d.name.clone()), art: def.map_or(String::new(), |d| d.art.clone()), text,
                    options: page.map(|p| p.options.iter().map(|o| EventOptionView { label: o.label.clone(), hint: o.hint.clone(), enabled: o.requires.as_ref().is_none_or(|c| self.holds(id, c)) }).collect()).unwrap_or_default(),
                    done: page.is_none(), chapter: def.and_then(|d| d.story).map(|s| s.1), council: self.council_view(id),
                }
            }
            Room::Treasure => RoomView::Treasure { opened: here.opened, relic: here.chest_relic.as_ref().filter(|_| here.opened).map(|r| relic_id_view(db, r)), gold: if here.opened { here.chest_gold } else { 0 } },
            Room::Toll(offer) => RoomView::Toll {
                next: self.loop_ + 1, options: twist_views(db, offer),
                votes: self.players.iter().filter_map(|p| Some((p.id, p.here.vote.filter(|v| *v != REST)?))).collect(), rest: self.players.iter().filter(|p| p.here.vote == Some(REST)).map(|p| p.id).collect(),
            },
            Room::Over { victory, .. } => RoomView::Over { victory: *victory, summary: self.summary(), ending: me.and_then(|p| self.ending_view(p)) },
        }
    }

    pub fn summary(&self) -> RunSummary {
        let (victory, killed_by) = match &self.room { Room::Over { victory, killed_by } => (*victory, killed_by.clone()), _ => (false, None) };
        // A mountain climbed to the top is worth the same whether the run ends there or goes on. At the crossroads that climb is not counted in `loop_` yet.
        let climbed = self.loop_ + i32::from(victory || matches!(self.room, Room::Toll(_)));
        let base = self.floor * 5 + self.slain[0] * 2 + self.slain[1] * 20 + self.slain[2] * 60 + (self.loop_ * 3 + self.act - 1) * 25 + climbed * 250;
        let base = base + base * self.cfg.extinction * 6 / 100;
        let pct = score_pct(self.db, &self.mods);
        RunSummary {
            score: scale(base, pct), bond_score: scale(base, pct.min(100)), score_pct: pct, modifiers: self.twists(), mode: self.cfg.mode, endless: self.cfg.endless, loop_: self.loop_, region: self.region().into(), floors: self.floor, act: self.act, enemies_slain: self.slain[0], elites_slain: self.slain[1], bosses_slain: self.slain[2],
            extinction: self.cfg.extinction, killed_by, daily: self.cfg.mode == Mode::Daily, seed: self.cfg.seed.clone(),
            players: self.players.iter().map(|p| PlayerStats {
                id: p.id, name: p.name.clone(), class: p.class, damage_dealt: p.tally.damage_dealt, damage_taken: p.tally.damage_taken, block_gained: p.tally.block_gained,
                cards_played: p.tally.cards_played, healing: p.tally.healing, deck: p.deck.iter().map(|c| plain_card(self.db, c)).collect(), relics: p.relics.iter().map(|r| relic_view(self.db, r)).collect(),
            }).collect(),
        }
    }
}
