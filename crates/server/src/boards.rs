//! The leaderboards: `<data>/daily/<YYYY-MM-DD>.json` and `<data>/weekly/<YYYY-Www>.json`, one file per UTC day or
//! ISO week, written atomically. The server records results itself. Of each identity only the first finished attempt of
//! a day counts, and the best of a week, alone and in a party separately.
use crate::{hub::lock, store::write_atomic, util};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs, io,
    path::{Path, PathBuf},
    sync::Mutex,
};
use tt_core::protocol::{DailyEntry, DailyPlayer, MAX_PLAYERS, ServerMsg};

const DAY: u64 = 86_400;

/// What sort of climb a set of boards is for.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    Daily,
    Weekly,
}
impl Kind {
    /// Directory, and the name for the log.
    fn name(self) -> &'static str {
        match self {
            Kind::Daily => "daily",
            Kind::Weekly => "weekly",
        }
    }
    /// Length of a period in seconds, and how many are kept, the current one included.
    fn periods(self) -> (u64, u64) {
        match self {
            Kind::Daily => (DAY, 60),
            Kind::Weekly => (7 * DAY, 26),
        }
    }
    /// Id of the period around this time. Later ones sort after earlier ones.
    fn at(self, unix: u64) -> String {
        match self {
            Kind::Daily => util::daily_date(unix),
            Kind::Weekly => util::iso_week(unix),
        }
    }
    fn looks_like_one(self, s: &str) -> bool {
        let shape: &[u8] = match self {
            Kind::Daily => b"dddd-dd-dd",
            Kind::Weekly => b"dddd-Wdd",
        };
        s.len() == shape.len() && s.bytes().zip(shape).all(|(b, s)| if *s == b'd' { b.is_ascii_digit() } else { b == *s })
    }
    fn oldest(self, now: u64) -> String {
        let (length, keep) = self.periods();
        self.at(now.saturating_sub((keep - 1) * length))
    }
    fn on_offer(self, id: &str, now: u64) -> bool {
        let (length, keep) = self.periods();
        self.looks_like_one(id) && (0..keep).any(|i| self.at(now.saturating_sub(i * length)) == id)
    }
    fn answer(self, id: String, solo: Vec<DailyEntry>, party: Vec<DailyEntry>, mine: Option<DailyEntry>) -> ServerMsg {
        match self {
            Kind::Daily => ServerMsg::Daily { date: id, solo, party, mine },
            Kind::Weekly => ServerMsg::Weekly { week: id, solo, party, mine },
        }
    }
}

/// What goes over the wire: the message of the protocol, and the player's own entry on each of the two boards.
/// `mine` in the message can only be one of them, but a week ranks the same player alone and in a party.
#[derive(Serialize)]
pub struct Answer {
    #[serde(flatten)]
    pub board: ServerMsg,
    pub mine_solo: Option<DailyEntry>,
    pub mine_party: Option<DailyEntry>,
}

/// Entries sent per board.
const SHOWN: usize = 100;
/// Entries remembered per board, for "you are number 734" and to know who has played.
const KEPT: usize = 2000;
const FORMAT: u32 = 1;

/// A finished climb.
pub struct Result {
    pub score: i32,
    pub floors: i32,
    pub victory: bool,
    /// Everybody who took part, also those who left on the way.
    pub players: Vec<DailyPlayer>,
    /// Token hashes of those who finished.
    pub identities: Vec<String>,
}

#[derive(Clone, Serialize, Deserialize)]
struct Entry {
    score: i32,
    floors: i32,
    victory: bool,
    players: Vec<DailyPlayer>,
    /// Token hashes of the players whose attempt this was. Never leaves the server.
    owners: Vec<String>,
}
impl Entry {
    fn worth(&self) -> (i32, bool, i32) {
        (self.score, self.victory, self.floors)
    }
    fn is_of(&self, identity: &str) -> bool {
        self.owners.iter().any(|o| o == identity)
    }
}

#[derive(Clone, Default, Serialize, Deserialize)]
struct Period {
    format: u32,
    /// Best first; of equals, whoever was first.
    solo: Vec<Entry>,
    party: Vec<Entry>,
}
impl Period {
    fn has(&self, identity: &str) -> bool {
        self.solo.iter().chain(&self.party).any(|e| e.is_of(identity))
    }
}

#[derive(Default)]
struct State {
    periods: BTreeMap<String, Period>,
    /// Periods not written yet.
    dirty: BTreeSet<String>,
}

pub struct Boards {
    kind: Kind,
    /// `None` = memory only.
    dir: Option<PathBuf>,
    state: Mutex<State>,
    /// One writer at a time, so that an older state never replaces a newer one.
    writing: Mutex<()>,
}

impl Boards {
    pub fn open(kind: Kind, data_dir: Option<&Path>, now: u64) -> io::Result<Boards> {
        let dir = data_dir.map(|d| d.join(kind.name()));
        let mut state = State::default();
        if let Some(d) = &dir {
            fs::create_dir_all(d)?;
            let oldest = kind.oldest(now);
            for path in fs::read_dir(d)?.flatten().map(|e| e.path()).filter(|p| p.extension().is_some_and(|x| x == "json")) {
                let Some(id) = path.file_stem().and_then(|s| s.to_str()).filter(|s| kind.looks_like_one(s)) else { continue };
                if id < oldest.as_str() {
                    let _ = fs::remove_file(&path);
                    continue;
                }
                let period = fs::read(&path).map_err(|e| e.to_string()).and_then(|b| serde_json::from_slice::<Period>(&b).map_err(|e| e.to_string()));
                match period {
                    Ok(p) if p.format == FORMAT => drop(state.periods.insert(id.into(), p)),
                    other => {
                        tracing::warn!(board = kind.name(), id, error = other.err().unwrap_or("another format".into()), "board does not load; set aside");
                        let _ = fs::rename(&path, path.with_extension("json.bad"));
                    }
                }
            }
        }
        Ok(Boards { kind, dir, state: Mutex::new(state), writing: Mutex::new(()) })
    }

    /// Enter a result. False if it does not count: too old, or for none of the players the first (daily) or a better (weekly) one.
    /// Call `write` some time after a true.
    pub fn record(&self, id: &str, r: Result, now: u64) -> bool {
        if !self.kind.on_offer(id, now) || r.players.is_empty() {
            return false;
        }
        let mut st = lock(&self.state);
        let period = st.periods.entry(id.into()).or_insert_with(|| Period { format: FORMAT, ..Period::default() });
        let players = r.players.into_iter().take(MAX_PLAYERS).map(|p| DailyPlayer { name: util::clean_name(&p.name), class: p.class }).collect::<Vec<_>>();
        let mut e = Entry { score: r.score, floors: r.floors, victory: r.victory, players, owners: vec![] };
        let party = e.players.len() > 1;
        // A veteran helping a friend does not spoil the friend's attempt, but gains nothing by it.
        e.owners = match self.kind {
            Kind::Daily => r.identities.into_iter().filter(|i| !period.has(i)).collect(),
            Kind::Weekly => {
                let board = if party { &period.party } else { &period.solo };
                r.identities.into_iter().filter(|i| board.iter().find(|x| x.is_of(i)).is_none_or(|x| x.worth() < e.worth())).collect()
            }
        };
        if e.owners.is_empty() {
            return false;
        }
        let board = if party { &mut period.party } else { &mut period.solo };
        // What they did before no longer counts for them; it still may for those they did it with.
        for x in board.iter_mut() {
            x.owners.retain(|o| !e.owners.contains(o));
        }
        board.retain(|x| !x.owners.is_empty());
        let at = board.partition_point(|x| x.worth() >= e.worth());
        board.insert(at, e);
        board.truncate(KEPT);
        st.dirty.insert(id.into());
        let oldest = self.kind.oldest(now);
        if st.periods.first_key_value().is_some_and(|(d, _)| *d < oldest) {
            let recent = st.periods.split_off(&oldest);
            for d in std::mem::replace(&mut st.periods, recent).into_keys() {
                st.dirty.insert(d); // written = removed
            }
        }
        true
    }

    /// The answer to `GetDaily` or `GetWeekly`. An empty id means today or this week. `None` = not on offer.
    pub fn show(&self, id: &str, identity: &str, now: u64) -> Option<Answer> {
        let id = if id.is_empty() { self.kind.at(now) } else { id.to_string() };
        if !self.kind.on_offer(&id, now) {
            return None;
        }
        let st = lock(&self.state);
        let ranked = |board: &'_ [Entry], i: usize| {
            let e = &board[i];
            DailyEntry { rank: i as u32 + 1, score: e.score, floors: e.floors, victory: e.victory, players: e.players.clone() }
        };
        let top = |board: &[Entry]| (0..board.len().min(SHOWN)).map(|i| ranked(board, i)).collect::<Vec<_>>();
        let (mut solo, mut party, mut mine_solo, mut mine_party) = (vec![], vec![], None, None);
        if let Some(p) = st.periods.get(&id) {
            (solo, party) = (top(&p.solo), top(&p.party));
            let own = |board: &[Entry]| board.iter().position(|e| e.is_of(identity)).map(|i| ranked(board, i));
            (mine_solo, mine_party) = (own(&p.solo), own(&p.party));
        }
        drop(st);
        let mine = match (&mine_solo, &mine_party) {
            (Some(a), Some(b)) => Some(if b.score > a.score { b } else { a }),
            (a, b) => a.as_ref().or(b.as_ref()),
        };
        Some(Answer { board: self.kind.answer(id, solo, party, mine.cloned()), mine_solo, mine_party })
    }

    /// Write what has changed. Blocks on the disk. False if some of it could not be written: call again later.
    pub fn write(&self) -> bool {
        let Some(dir) = &self.dir else { return true };
        let _one = lock(&self.writing);
        let dirty = std::mem::take(&mut lock(&self.state).dirty); // apart, or the loop would hold the lock
        let mut all = true;
        for id in dirty {
            let path = dir.join(format!("{id}.json"));
            let bytes = lock(&self.state).periods.get(&id).map(serde_json::to_vec);
            let done = match bytes {
                Some(b) => b.map_err(io::Error::from).and_then(|b| write_atomic(&path, &b)),
                None => fs::remove_file(&path).or_else(|e| if e.kind() == io::ErrorKind::NotFound { Ok(()) } else { Err(e) }),
            };
            if let Err(error) = done {
                tracing::error!(board = self.kind.name(), id, %error, "could not write the board; will try again");
                lock(&self.state).dirty.insert(id);
                all = false;
            }
        }
        all
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use tt_core::schema::Class;

    /// Noon on 2026-12-31.
    const NOW: u64 = 1_798_675_200 + 43_200;

    fn daily() -> Boards {
        Boards::open(Kind::Daily, None, NOW).unwrap()
    }
    fn result(score: i32, who: &[&str]) -> Result {
        let players = who.iter().map(|w| DailyPlayer { name: format!("[{w}]"), class: Class::Seal }).collect();
        Result { score, floors: 9, victory: false, players, identities: who.iter().map(|w| w.to_string()).collect() }
    }
    type Shown = (Vec<(u32, i32)>, Vec<(u32, i32)>, Option<(u32, i32)>);
    fn shown(b: &Boards, date: &str, who: &str, now: u64) -> Option<Shown> {
        let (ServerMsg::Daily { solo, party, mine, .. } | ServerMsg::Weekly { solo, party, mine, .. }) = b.show(date, who, now)?.board else { unreachable!() };
        let short = |v: Vec<DailyEntry>| v.iter().map(|e| (e.rank, e.score)).collect();
        Some((short(solo), short(party), mine.map(|e| (e.rank, e.score))))
    }

    #[test]
    fn the_first_attempt_counts_and_boards_are_sorted() {
        let b = daily();
        let today = "2026-12-31";
        assert!(b.record(today, result(100, &["ann"]), NOW));
        assert!(b.record(today, result(300, &["bob"]), NOW));
        assert!(b.record(today, result(300, &["cat"]), NOW), "equal scores: first come first");
        assert!(!b.record(today, result(999, &["ann"]), NOW), "a second attempt");
        assert!(!b.record(today, result(999, &["ann", "bob"]), NOW), "not with a friend either");
        assert_eq!(shown(&b, today, "cat", NOW).unwrap(), (vec![(1, 300), (2, 300), (3, 100)], vec![], Some((2, 300))));
        // With a newcomer it is the newcomer's entry.
        assert!(b.record(today, result(500, &["ann", "dan"]), NOW));
        assert_eq!(shown(&b, today, "dan", NOW).unwrap().2, Some((1, 500)));
        assert_eq!(shown(&b, "", "ann", NOW).unwrap(), (vec![(1, 300), (2, 300), (3, 100)], vec![(1, 500)], Some((3, 100))));
        assert!(b.record("2026-12-30", result(1, &["ann"]), NOW), "another day");
        let ServerMsg::Daily { solo, .. } = b.show(today, "", NOW).unwrap().board else { unreachable!() };
        assert_eq!(solo[0].players[0].name, "bob", "names are cleaned");
    }

    #[test]
    fn a_long_board_is_cut_but_ranks_everybody() {
        let b = daily();
        for i in 0..150 {
            assert!(b.record("2026-12-31", result(1000 - i, &[&format!("p{i}")]), NOW));
        }
        let (solo, _, mine) = shown(&b, "", "p149", NOW).unwrap();
        assert_eq!((solo.len(), mine), (SHOWN, Some((150, 851))));
    }

    #[test]
    fn only_real_recent_days_exist() {
        let b = daily();
        for bad in ["2027-01-01", "2026-11-01", "2026-12-32", "2026-12-3", "../../etc/x", "2026-12-31 ", "２026-12-3", "x"] {
            assert!(shown(&b, bad, "", NOW).is_none(), "{bad}");
            assert!(!b.record(bad, result(1, &["ann"]), NOW));
        }
        assert_eq!(shown(&b, "2026-11-02", "", NOW).unwrap(), (vec![], vec![], None));
        let b = Boards::open(Kind::Weekly, None, NOW).unwrap();
        for bad in ["2027-W01", "2026-W54", "2026-W00", "2026-W27", "2026-12-31", "2026-w53", "../2026-W53"] {
            assert!(shown(&b, bad, "", NOW).is_none(), "{bad}");
            assert!(!b.record(bad, result(1, &["ann"]), NOW));
        }
        assert!(shown(&b, "2026-W28", "", NOW).is_some() && shown(&b, "2026-W53", "", NOW).is_some());
        // Half a year on, over the turn of a year with 53 weeks.
        let later = NOW + 25 * 7 * DAY;
        assert!(shown(&b, "2026-W53", "", later).is_some() && shown(&b, "2027-W25", "", later).is_some());
        assert!(shown(&b, "2026-W52", "", later).is_none() && shown(&b, "2026-W54", "", later).is_none());
    }

    #[test]
    fn the_best_attempt_of_a_week_counts() {
        let b = Boards::open(Kind::Weekly, None, NOW).unwrap();
        let record = |score, who: &[&str]| b.record("2026-W53", result(score, who), NOW);
        assert!(record(100, &["ann"]) && record(200, &["bob"]));
        assert!(!record(90, &["ann"]) && !record(100, &["ann"]), "no better");
        assert!(record(300, &["ann"]));
        assert!(record(250, &["ann", "bob"]), "a party is another matter");
        assert_eq!(shown(&b, "", "ann", NOW).unwrap(), (vec![(1, 300), (2, 200)], vec![(1, 250)], Some((1, 300))));
        assert_eq!(shown(&b, "", "bob", NOW).unwrap().2, Some((1, 250)), "the better of the two");
        // Each board can point out the player's own entry on it, however far down it is.
        let own = |who| serde_json::to_value(b.show("", who, NOW).unwrap()).unwrap();
        let ann = own("ann");
        assert_eq!(
            (&ann["t"], &ann["mine"]["score"], &ann["mine_solo"]["score"], &ann["mine_party"]["score"]),
            (&"weekly".into(), &300.into(), &300.into(), &250.into())
        );
        assert!(own("eve")["mine_solo"].is_null() && own("eve")["mine_party"].is_null());
        // Ann climbs higher with Cat; the climb with Bob stays on the board for Bob.
        assert!(record(400, &["ann", "cat"]));
        assert_eq!(shown(&b, "", "bob", NOW).unwrap().1, vec![(1, 400), (2, 250)]);
        assert!(record(500, &["bob", "cat"]), "now nobody is left to claim the first, and only Ann the second");
        assert_eq!(shown(&b, "", "ann", NOW).unwrap(), (vec![(1, 300), (2, 200)], vec![(1, 500), (2, 400)], Some((2, 400))));
    }

    #[test]
    fn boards_survive_restarts_and_old_ones_go() {
        let dir = tempfile::tempdir().unwrap();
        let open = |now| Boards::open(Kind::Daily, Some(dir.path()), now).unwrap();
        let file = |d: &str| dir.path().join(format!("daily/{d}.json"));
        let b = open(NOW);
        b.record("2026-12-30", result(1, &["ann"]), NOW);
        b.record("2026-12-31", result(2, &["ann"]), NOW);
        assert!(b.write());
        fs::write(file("2026-12-29"), "{ nope").unwrap();
        let b = open(NOW);
        assert!(file("2026-12-29").with_extension("json.bad").exists());
        assert_eq!(shown(&b, "2026-12-31", "ann", NOW).unwrap().2, Some((1, 2)));
        assert!(!b.record("2026-12-31", result(9, &["ann"]), NOW));
        // Sixty days on: the older one goes while the server runs...
        let later = NOW + 59 * DAY;
        assert!(b.record("2027-02-28", result(3, &["bob"]), later));
        assert!(b.write());
        assert!(!file("2026-12-30").exists() && file("2026-12-31").exists() && file("2027-02-28").exists());
        // ...or when it starts.
        open(later + DAY);
        assert!(!file("2026-12-31").exists() && file("2027-02-28").exists());
    }
}
