//! What makes one run different from another: modifiers and tolls, the rules of a day or a week,
//! loops of an Endless run, councils, and the chapters of a hero's story.
use crate::{content::Content, model::*, protocol::*, run::*, schema::*, tune};

/// Seeds of daily and weekly runs start with these; the rest is the date or the week.
pub const DAILY: &str = "DAILY-";
pub const WEEKLY: &str = "WEEKLY-";
/// Modifiers of a daily or weekly run.
const DRAWN: usize = 3;
/// Chapters one run can tell, at most one an act.
pub const CHAPTERS_A_RUN: usize = 2;
/// Tolls on offer between two loops.
const TOLLS: usize = 3;

// ---------------------------------------------------------------- weeks

fn year_start(y: i64) -> i64 { let y = y - 1; 365 * (y - 1969) + (y / 4 - y / 100 + y / 400) - 477 }
/// ISO week of a day (UTC, counted from 1970-01-01): "2026-W52". It belongs to the year its Thursday is in.
pub fn week_of(day: i64) -> String {
    let thursday = day - (day + 3).rem_euclid(7) + 3;
    let mut y = 1970 + thursday.div_euclid(366);
    while year_start(y + 1) <= thursday { y += 1; }
    format!("{y:04}-W{:02}", (thursday - year_start(y)) / 7 + 1)
}
/// The Monday a week starts on, as a day since 1970-01-01. None unless it is written exactly like `week_of` does.
pub fn week_start(week: &str) -> Option<i64> {
    let (y, w) = week.split_once("-W")?;
    let (y, w): (i64, i64) = (y.parse().ok()?, w.parse().ok()?);
    if !(1970..=9999).contains(&y) || !(1..=53).contains(&w) { return None; }
    let january4 = year_start(y) + 3;
    let monday = january4 - (january4 + 3).rem_euclid(7) + (w - 1) * 7;
    (week_of(monday) == week).then_some(monday)
}
pub fn weekly_seed(week: &str) -> String { format!("{WEEKLY}{week}") }

// ---------------------------------------------------------------- choosing rules

/// Of these ids, the ones that make sense together: known, no tolls, each once, one of a group.
pub fn legal(db: &Content, ids: &[Id]) -> Vec<Id> {
    let mut out: Vec<&ModifierDef> = vec![];
    for d in ids.iter().filter_map(|i| db.modifiers.get(i)).filter(|d| !d.toll) {
        if !out.iter().any(|o| o.id == d.id || (d.group.is_some() && o.group == d.group)) { out.push(d); }
    }
    out.into_iter().map(|d| d.id.clone()).collect()
}
/// What a score is multiplied by.
pub fn score_pct(db: &Content, ids: &[Id]) -> i32 { (100 + ids.iter().filter_map(|i| db.modifiers.get(i)).map(|d| d.score_pct).sum::<i32>()).max(10) }
/// Modifiers as clients see them: in order, each once, with how often it was taken.
pub fn twist_views(db: &Content, ids: &[Id]) -> Vec<TwistView> {
    let mut out: Vec<TwistView> = vec![];
    for d in ids.iter().filter_map(|i| db.modifiers.get(i)) {
        match out.iter_mut().find(|t| t.id == d.id) {
            Some(t) => t.count += 1,
            None => out.push(TwistView { id: d.id.clone(), name: d.name.clone(), text: d.text.clone(), score_pct: d.score_pct, toll: d.toll, count: 1 }),
        }
    }
    out
}

/// A few modifiers that go together; a weekly run has at least one harder and one strange.
fn draw(db: &Content, rng: &mut Rand, weekly: bool) -> Vec<Id> {
    let all: Vec<&ModifierDef> = db.modifiers.values().filter(|d| !d.toll && !d.party_only).collect();
    let mut out: Vec<Id> = vec![];
    for i in 0..DRAWN {
        let feel = match i { 0 if weekly => Some(Feel::Harder), 1 if weekly => Some(Feel::Strange), _ => None };
        let fits: Vec<&Id> = all.iter().filter(|d| feel.is_none_or(|f| d.feel == f)).map(|d| &d.id)
            .filter(|id| { let mut v = out.clone(); v.push((*id).clone()); legal(db, &v).len() == v.len() }).collect();
        if let Some(id) = pick(rng, &fits) { out.push((*id).clone()); }
    }
    out
}

impl RunConfig {
    /// Fill in what the mode decides by itself, and drop what it does not allow. A lobby shows the same rules this way
    /// that the run will have.
    pub fn settle(mut self, db: &Content) -> RunConfig {
        match self.mode {
            Mode::Daily => { self.extinction = 0; self.modifiers = draw(db, &mut stream(&self.seed, "twists"), false); }
            Mode::Weekly => {
                let mut rng = stream(&self.seed, "week");
                self.modifiers = draw(db, &mut rng, true);
                self.extinction = rand::Rng::random_range(&mut rng, 0..=5);
            }
            Mode::Custom => self.modifiers = legal(db, &self.modifiers),
            Mode::Standard | Mode::Endless => self.modifiers.clear(),
        }
        self.extinction = self.extinction.clamp(0, 15);
        self.endless = self.mode == Mode::Endless || (self.mode == Mode::Custom && self.endless);
        self
    }
}

/// A council in session: who chose what once it is decided.
#[derive(Clone, Debug, Default, PartialEq, serde::Serialize, serde::Deserialize)]
pub struct Decided { pub reveal: Vec<(PlayerId, u32)>, pub winner: Option<u32> }

impl Run {
    // ------------------------------------------------------------ modifiers

    pub(crate) fn rules(&self) -> impl Iterator<Item = &'static Rule> + use<'_> { let db = self.db; self.mods.iter().filter_map(|m| db.modifiers.get(m)).flat_map(|d| d.rules.iter()) }
    pub(crate) fn rule_sum(&self, f: impl Fn(&Rule) -> Option<i32>) -> i32 { self.rules().filter_map(f).sum() }
    pub(crate) fn has_rule(&self, r: &Rule) -> bool { self.rules().any(|x| x == r) }
    pub(crate) fn forced_rarity(&self) -> Option<Rarity> { self.rules().find_map(|r| match r { Rule::CardRarity(r) => Some(*r), _ => None }) }
    /// Effects for everybody from rules of one kind.
    pub(crate) fn rule_effects(&self, f: impl Fn(&'static Rule) -> Option<&'static Vec<RunEffect>>) -> Vec<RunEffect> { self.rules().filter_map(f).flatten().cloned().collect() }
    pub(crate) fn share_rules(&mut self) { for p in &mut self.players { p.rules.clone_from(&self.mods); } }

    /// Whoever gives up a seat before the first floor takes along what they brought: they get it again with a new one.
    pub(crate) fn take_back(&mut self, id: PlayerId) {
        let Some(n) = self.brought.remove(&id).filter(|_| self.floor == 0 && self.has_rule(&Rule::SharedPurse)) else { return };
        self.common = (self.common - n).clamp(0, BIG);
        for p in &mut self.players { p.gold = self.common; }
    }

    /// One purse for all: whatever anybody gained or spent since the last time, everybody did.
    pub(crate) fn share_purse(&mut self) {
        if !self.has_rule(&Rule::SharedPurse) { return; }
        let mut sum = self.common;
        for p in &self.players {
            sum += p.gold - self.common;
            if self.floor == 0 { *self.brought.entry(p.id).or_default() += p.gold - self.common; }
        }
        self.common = sum.clamp(0, BIG);
        for p in &mut self.players { p.gold = self.common; }
    }

    // ------------------------------------------------------------ loops

    /// The act a region belongs to: what its fights and events are listed under, wherever a loop puts it.
    pub(crate) fn land(&self) -> i32 { region_act(self.region()) }

    /// After the last boss of an Endless run.
    pub(crate) fn crossroads(&mut self) {
        // Paying with something that is already so would be a present.
        let idle = |d: &ModifierDef| d.rules.iter().all(|r| matches!(r, Rule::Swap(..) | Rule::NoRemoval | Rule::Hero(Modifier::NoSmith)) && self.has_rule(r));
        let taken = |id: &Id| self.mods.iter().filter(|m| *m == id).count() as i32;
        let open: Vec<Id> = self.db.modifiers.values().filter(|d| d.toll && !idle(d) && (d.max <= 0 || taken(&d.id) < d.max) && (!d.party_only || self.players.len() > 1)).map(|d| d.id.clone()).collect();
        let v = sample(&mut self.map_rng, &open, TOLLS);
        if v.is_empty() { return self.next_act(); }
        self.room = Room::Toll(v);
    }

    /// Everybody has voted: stay, or pay and climb on. Those who would rather stay leave the choice to the others.
    pub(crate) fn pass_toll(&mut self, votes: &[u32]) {
        let Room::Toll(offer) = &self.room else { return };
        let offer = offer.clone();
        let on: Vec<u32> = votes.iter().filter(|v| **v != REST).copied().collect();
        if on.is_empty() { return self.over(true, None); }
        let Some(id) = majority(&mut self.map_rng, &on).and_then(|i| offer.get(i as usize).cloned()) else { return };
        for p in &mut self.players { p.here = Here::default(); }
        self.room = Room::Map;
        self.take_toll(&id);
        self.next_act();
    }

    fn take_toll(&mut self, id: &str) {
        let Some(d) = self.db.modifiers.get(id) else { return };
        self.mods.push(id.into());
        self.share_rules();
        self.ev.push(GameEvent::TollTaken { id: id.into(), name: d.name.clone() });
        for p in self.players() {
            self.resize_potions(p);
            for r in &d.rules { if let Rule::Start(e) = r { self.effects(p, e); } }
        }
    }

    // ------------------------------------------------------------ councils

    pub(crate) fn council(&self) -> Option<(&'static EventDef, &'static Council)> {
        let Room::Event(id) = &self.room else { return None };
        let e = self.db.events.get(id)?;
        Some((e, e.council.as_ref()?))
    }
    /// A council that still has to decide.
    pub(crate) fn debating(&self) -> bool { self.decided.is_none() && self.council().is_some() }

    pub(crate) fn decide_council(&mut self) {
        let Some((event, council)) = self.council() else { return };
        let Some(page) = event.pages.first() else { return };
        let reveal: Vec<(PlayerId, u32)> = self.players.iter().filter_map(|p| Some((p.id, p.here.vote?))).collect();
        let votes: Vec<u32> = reveal.iter().map(|v| v.1).collect();
        let winner = if matches!(council, Council::Vote { .. }) { majority(&mut self.event_rng, &votes) } else { None };
        self.decided = Some(Decided { reveal: reveal.clone(), winner });
        self.ev.push(GameEvent::CouncilDecided { winner });
        for p in &mut self.players { p.here.page = None; }
        for id in self.players() {
            let mine = reveal.iter().find(|v| v.0 == id).map(|v| v.1);
            let mut text: Vec<String> = vec![];
            let mut option = |run: &mut Run, i: u32| if let Some(o) = page.options.get(i as usize) {
                let out = run.effects(id, &o.effects);
                text.push(out.result.unwrap_or(o.result.clone()));
            };
            match council {
                Council::Vote { consolation, outvoted } => {
                    if let Some(w) = winner { option(self, w); }
                    if mine.is_some() && mine != winner { self.effects(id, consolation); text.push(outvoted.clone()); }
                }
                Council::Secret { outcomes } => {
                    if let Some(i) = mine { option(self, i); }
                    if let Some(o) = outcomes.iter().find(|o| o.when.iter().all(|c| counts(c, &votes))) {
                        text.push(o.text.clone());
                        if let Some(i) = mine {
                            self.effects(id, &o.everyone);
                            for (_, e) in o.choosers.iter().filter(|c| c.0 == i as i32) { self.effects(id, e); }
                        }
                    }
                }
            }
            text.retain(|t| !t.is_empty());
            if let Some(p) = self.p(id) { p.here.result = Some(text.join("\n\n")); }
        }
    }

    pub(crate) fn council_view(&self, id: PlayerId) -> Option<CouncilView> {
        let (_, c) = self.council()?;
        let d = self.decided.clone();
        Some(CouncilView {
            kind: if matches!(c, Council::Vote { .. }) { "vote" } else { "secret" }.into(),
            voted: match &d { Some(d) => d.reveal.iter().map(|v| v.0).collect(), None => self.players.iter().filter(|p| p.here.vote.is_some()).map(|p| p.id).collect() },
            mine: match &d { Some(d) => d.reveal.iter().find(|v| v.0 == id).map(|v| v.1), None => self.pr(id).and_then(|p| p.here.vote) },
            winner: d.as_ref().and_then(|d| d.winner), reveal: d.map(|d| d.reveal).unwrap_or_default(),
        })
    }

    // ------------------------------------------------------------ stories

    /// The event this player is at: their own chapter, or the one everybody sees.
    pub(crate) fn event_of(&self, p: &Player) -> Option<&'static EventDef> {
        let Room::Event(room) = &self.room else { return None };
        self.db.events.get(p.here.chapter.as_ref().unwrap_or(room))
    }

    /// The next chapter of this player's story, if this is the place for it.
    pub(crate) fn next_chapter(&self, p: &Player) -> Option<&'static EventDef> {
        if self.cfg.mode.shared() || self.floor == 0 || p.told.len() >= CHAPTERS_A_RUN || p.told.contains(&(self.loop_, self.act)) || self.council().is_some() { return None; }
        let want = Some((p.class, p.story.chapter + 1));
        self.db.events.values().find(|e| e.story == want && self.fits_here(e) && e.requires.as_ref().is_none_or(|c| self.holds(p.id, c)))
    }
    /// The party moves on: a chapter that somebody did not finish was not told, and what they chose in it will be asked again.
    pub(crate) fn untell(&mut self) {
        for (id, flags) in std::mem::take(&mut self.half_told) { if let Some(p) = self.p(id) { p.story.flags = flags; } }
    }
    /// Does an event belong in this act and region?
    pub(crate) fn fits_here(&self, e: &EventDef) -> bool { (e.acts.is_empty() || e.acts.contains(&self.land())) && e.region.as_deref().is_none_or(|r| r == self.region()) }

    pub(crate) fn advance_story(&mut self, id: PlayerId) {
        let here = (self.loop_, self.act);
        self.half_told.remove(&id);
        let Some(p) = self.p(id) else { return };
        p.story.chapter += 1;
        p.told.push(here);
        let e = GameEvent::StoryAdvanced { player: id, class: p.class, chapter: p.story.chapter, flags: p.story.flags.clone() };
        self.ev.push(e);
    }
    /// The run is won: chapter 5 for everybody who has come that far.
    pub(crate) fn endings(&mut self) {
        if self.cfg.mode.shared() { return; }
        for id in self.players() {
            let Some(p) = self.pr(id).filter(|p| p.story.chapter == 4) else { continue };
            if self.db.story_of(p.class).is_none() { continue; }
            self.advance_story(id);
            if let Some(p) = self.p(id) { p.here.ending = true; }
        }
    }
    pub(crate) fn ending_view(&self, p: &Player) -> Option<EndingView> {
        let s = self.db.story_of(p.class).filter(|_| p.here.ending)?;
        Some(EndingView { id: s.id.clone(), name: s.chapters.get(4).map_or(s.name.clone(), |c| c.name.clone()), title: s.title.clone(), pages: s.ending.iter().map(|x| flagged(&x.text, &x.if_flag, &p.story.flags)).collect() })
    }
    /// Title and other colours of a hero whose story is over.
    pub(crate) fn honours(&self, p: &Player) -> (Option<String>, bool) {
        if p.story.chapter < 5 { return (None, false); }
        (self.db.story_of(p.class).map(|s| s.title.clone()).filter(|t| !t.is_empty()), p.story.alt)
    }
}

/// `here.vote` of someone who wants to stay between loops.
pub(crate) const REST: u32 = u32::MAX;

/// The choice with the most votes, ties by lot.
pub(crate) fn majority(rng: &mut Rand, votes: &[u32]) -> Option<u32> {
    let count = |n: &u32| votes.iter().filter(|v| *v == n).count();
    let best = votes.iter().map(count).max()?;
    let mut top: Vec<u32> = votes.iter().filter(|v| count(v) == best).copied().collect();
    top.sort_unstable();
    top.dedup();
    pick(rng, &top).copied()
}

pub(crate) fn counts(c: &Count, votes: &[u32]) -> bool {
    let n = |i: i32| votes.iter().filter(|v| i64::from(**v) == i64::from(i)).count() as i32;
    let all = votes.len() as i32;
    match c {
        Count::All(i) => n(*i) == all,
        Count::Nobody(i) => n(*i) == 0,
        Count::AtLeast(i, k) => n(*i) >= *k,
        Count::Exactly(i, k) => n(*i) == *k,
        Count::Most(i) => n(*i) > 0 && votes.iter().all(|v| i64::from(*v) == i64::from(*i) || n(*v as i32) < n(*i)),
        Count::Alike => votes.windows(2).all(|w| w[0] == w[1]),
        Count::AllDifferent => votes.iter().enumerate().all(|(i, v)| !votes[..i].contains(v)),
    }
}

/// A page with the paragraphs its reader has earned.
pub fn flagged(text: &str, extra: &[(Id, String)], flags: &[Id]) -> String {
    let mut out = text.to_string();
    for (_, t) in extra.iter().filter(|x| flags.contains(&x.0)) { out += "\n\n"; out += t; }
    out
}

/// Clamp what a client says about its story.
pub(crate) fn honest(mut s: StoryProgress) -> StoryProgress {
    s.chapter = s.chapter.clamp(0, 5);
    s.flags.retain(|f| f.len() <= 48);
    s.flags.truncate(48);
    s.alt &= s.chapter == 5;
    s
}

/// Enemy numbers of a loop: (HP %, damage %, extra hits of multi-hit attacks), for a region of act `land` climbed as act `act`.
pub(crate) fn loop_growth(loop_: i32, act: i32, land: i32) -> (i32, i32, i32) { if loop_ <= 0 { (100, 0, 0) } else { tune::loop_growth(loop_, act, land) } }
