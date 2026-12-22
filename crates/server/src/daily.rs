//! The daily leaderboard: `<data>/daily/<YYYY-MM-DD>.json`, one file per UTC day, written atomically.
//! The server records results itself. Of each identity only the first finished attempt of a day counts.
use crate::{hub::lock, store::write_atomic, util};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet, HashSet},
    fs, io,
    path::{Path, PathBuf},
    sync::Mutex,
};
use tt_core::protocol::{DailyEntry, DailyPlayer, MAX_PLAYERS, ServerMsg};

/// Days kept, today included.
pub const KEEP_DAYS: u64 = 60;
/// Entries sent per board.
const SHOWN: usize = 100;
/// Entries remembered per board, for "you are number 734" and to know who has played.
const KEPT: usize = 2000;
const FORMAT: u32 = 1;
const PREFIX: &str = "DAILY-";

/// A finished Daily Climb.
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
    /// Token hashes of the players whose first attempt this was. Never leaves the server.
    owners: Vec<String>,
}
impl Entry {
    fn worth(&self) -> (i32, bool, i32) {
        (self.score, self.victory, self.floors)
    }
}

#[derive(Clone, Default, Serialize, Deserialize)]
struct Day {
    format: u32,
    /// Best first; of equals, whoever was first.
    solo: Vec<Entry>,
    party: Vec<Entry>,
}
impl Day {
    fn entries(&self) -> impl Iterator<Item = &Entry> {
        self.solo.iter().chain(&self.party)
    }
    fn has(&self, identity: &str) -> bool {
        self.entries().any(|e| e.owners.iter().any(|o| o == identity))
    }
}

#[derive(Default)]
struct State {
    days: BTreeMap<String, Day>,
    /// Days not written yet.
    dirty: BTreeSet<String>,
    /// Everybody on any board.
    known: HashSet<String>,
}
impl State {
    fn index(&mut self) {
        self.known = self.days.values().flat_map(Day::entries).flat_map(|e| e.owners.iter().cloned()).collect();
    }
}

pub struct Boards {
    /// `None` = memory only.
    dir: Option<PathBuf>,
    state: Mutex<State>,
    /// One writer at a time, so that an older state never replaces a newer one.
    writing: Mutex<()>,
}

/// The day of a run, from its seed; `None` unless this is exactly how the server writes daily seeds.
pub fn day_of_seed(seed: &str) -> Option<&str> {
    seed.strip_prefix(PREFIX).filter(|d| is_date(d))
}

fn is_date(s: &str) -> bool {
    s.len() == 10 && s.bytes().enumerate().all(|(i, b)| if i == 4 || i == 7 { b == b'-' } else { b.is_ascii_digit() })
}

/// The first and last date on offer.
fn window(now: u64) -> (String, String) {
    let day = |t| util::daily_seed(t)[PREFIX.len()..].to_string();
    (day(now.saturating_sub((KEEP_DAYS - 1) * 86_400)), day(now))
}

impl Boards {
    pub fn open(data_dir: Option<&Path>, now: u64) -> io::Result<Boards> {
        let dir = data_dir.map(|d| d.join("daily"));
        let mut state = State::default();
        if let Some(d) = &dir {
            fs::create_dir_all(d)?;
            let (from, _) = window(now);
            for path in fs::read_dir(d)?.flatten().map(|e| e.path()).filter(|p| p.extension().is_some_and(|x| x == "json")) {
                let Some(date) = path.file_stem().and_then(|s| s.to_str()).filter(|s| is_date(s)) else { continue };
                if date < from.as_str() {
                    let _ = fs::remove_file(&path);
                    continue;
                }
                let day = fs::read(&path).map_err(|e| e.to_string()).and_then(|b| serde_json::from_slice::<Day>(&b).map_err(|e| e.to_string()));
                match day {
                    Ok(day) if day.format == FORMAT => drop(state.days.insert(date.into(), day)),
                    other => {
                        tracing::warn!(date, error = other.err().unwrap_or("another format".into()), "daily board does not load; set aside");
                        let _ = fs::rename(&path, path.with_extension("json.bad"));
                    }
                }
            }
        }
        state.index();
        Ok(Boards { dir, state: Mutex::new(state), writing: Mutex::new(()) })
    }

    /// Is this token hash on any board? Then its owner should stay the same person.
    pub fn knows(&self, identity: &str) -> bool {
        lock(&self.state).known.contains(identity)
    }

    /// Enter a result. False if it does not count: too old, or none of the players did this for the first time.
    /// Call `write` some time after a true.
    pub fn record(&self, date: &str, r: Result, now: u64) -> bool {
        let (from, to) = window(now);
        if !is_date(date) || date < from.as_str() || date > to.as_str() || r.players.is_empty() {
            return false;
        }
        let mut st = lock(&self.state);
        let day = st.days.entry(date.into()).or_insert_with(|| Day { format: FORMAT, ..Day::default() });
        // A veteran helping a friend does not spoil the friend's first attempt, but gains nothing by it.
        let owners: Vec<String> = r.identities.into_iter().filter(|i| !day.has(i)).collect();
        if owners.is_empty() {
            return false;
        }
        let players = r.players.into_iter().take(MAX_PLAYERS).map(|p| DailyPlayer { name: util::clean_name(&p.name), class: p.class }).collect::<Vec<_>>();
        let e = Entry { score: r.score, floors: r.floors, victory: r.victory, players, owners: owners.clone() };
        let board = if e.players.len() > 1 { &mut day.party } else { &mut day.solo };
        let at = board.partition_point(|x| x.worth() >= e.worth());
        board.insert(at, e);
        board.truncate(KEPT);
        st.dirty.insert(date.into());
        if st.days.first_key_value().is_some_and(|(d, _)| *d < from) {
            let recent = st.days.split_off(&from);
            for d in std::mem::replace(&mut st.days, recent).into_keys() {
                st.dirty.insert(d); // written = removed
            }
            st.index();
        } else {
            st.known.extend(owners);
        }
        true
    }

    /// The answer to `GetDaily`. An empty date means today. `None` = not a day on offer.
    pub fn show(&self, date: &str, identity: &str, now: u64) -> Option<ServerMsg> {
        let (from, to) = window(now);
        let date = if date.is_empty() { to.as_str() } else { date };
        if !is_date(date) || date < from.as_str() || date > to.as_str() {
            return None;
        }
        let st = lock(&self.state);
        let ranked = |board: &'_ [Entry], i: usize| {
            let e = &board[i];
            DailyEntry { rank: i as u32 + 1, score: e.score, floors: e.floors, victory: e.victory, players: e.players.clone() }
        };
        let top = |board: &[Entry]| (0..board.len().min(SHOWN)).map(|i| ranked(board, i)).collect::<Vec<_>>();
        let (mut solo, mut party, mut mine) = (vec![], vec![], None);
        if let Some(day) = st.days.get(date) {
            (solo, party) = (top(&day.solo), top(&day.party));
            let own = |board: &[Entry]| board.iter().position(|e| e.owners.iter().any(|o| o == identity)).map(|i| ranked(board, i));
            mine = own(&day.solo).or_else(|| own(&day.party));
        }
        Some(ServerMsg::Daily { date: date.into(), solo, party, mine })
    }

    /// Write what has changed. Blocks on the disk.
    pub fn write(&self) {
        let Some(dir) = &self.dir else { return };
        let _one = lock(&self.writing);
        let dirty = std::mem::take(&mut lock(&self.state).dirty); // apart, or the loop would hold the lock
        for date in dirty {
            let path = dir.join(format!("{date}.json"));
            let bytes = lock(&self.state).days.get(&date).map(serde_json::to_vec);
            let done = match bytes {
                Some(b) => b.map_err(io::Error::from).and_then(|b| write_atomic(&path, &b)),
                None => fs::remove_file(&path).or_else(|e| if e.kind() == io::ErrorKind::NotFound { Ok(()) } else { Err(e) }),
            };
            if let Err(error) = done {
                tracing::error!(date, %error, "could not write the daily board; will try again");
                lock(&self.state).dirty.insert(date);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use tt_core::schema::Class;

    /// Noon on 2026-12-31.
    const NOW: u64 = 1_798_675_200 + 43_200;
    const DAY: u64 = 86_400;

    fn result(score: i32, who: &[&str]) -> Result {
        let players = who.iter().map(|w| DailyPlayer { name: format!("[{w}]"), class: Class::Seal }).collect();
        Result { score, floors: 9, victory: false, players, identities: who.iter().map(|w| w.to_string()).collect() }
    }
    type Shown = (Vec<(u32, i32)>, Vec<(u32, i32)>, Option<(u32, i32)>);
    fn shown(b: &Boards, date: &str, who: &str, now: u64) -> Option<Shown> {
        let ServerMsg::Daily { solo, party, mine, .. } = b.show(date, who, now)? else { unreachable!() };
        let short = |v: Vec<DailyEntry>| v.iter().map(|e| (e.rank, e.score)).collect();
        Some((short(solo), short(party), mine.map(|e| (e.rank, e.score))))
    }

    #[test]
    fn the_first_attempt_counts_and_boards_are_sorted() {
        let b = Boards::open(None, NOW).unwrap();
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
        assert!(b.knows("dan") && !b.knows("eve"));
        assert!(b.record("2026-12-30", result(1, &["ann"]), NOW), "another day");
        let ServerMsg::Daily { solo, .. } = b.show(today, "", NOW).unwrap() else { unreachable!() };
        assert_eq!(solo[0].players[0].name, "bob", "names are cleaned");
    }

    #[test]
    fn a_long_board_is_cut_but_ranks_everybody() {
        let b = Boards::open(None, NOW).unwrap();
        for i in 0..150 {
            assert!(b.record("2026-12-31", result(1000 - i, &[&format!("p{i}")]), NOW));
        }
        let (solo, _, mine) = shown(&b, "", "p149", NOW).unwrap();
        assert_eq!((solo.len(), mine), (SHOWN, Some((150, 851))));
    }

    #[test]
    fn only_real_recent_days_exist() {
        let b = Boards::open(None, NOW).unwrap();
        for bad in ["2027-01-01", "2026-11-01", "2026-12-3", "../../etc/x", "2026-12-31 ", "２026-12-3", "x"] {
            assert!(shown(&b, bad, "", NOW).is_none(), "{bad}");
            assert!(!b.record(bad, result(1, &["ann"]), NOW));
        }
        assert_eq!(shown(&b, "2026-11-02", "", NOW).unwrap(), (vec![], vec![], None));
        assert_eq!(day_of_seed("DAILY-2026-12-31"), Some("2026-12-31"));
        assert_eq!((day_of_seed("DAILY-TODAY"), day_of_seed("2026-12-31")), (None, None));
    }

    #[test]
    fn boards_survive_restarts_and_old_ones_go() {
        let dir = tempfile::tempdir().unwrap();
        let open = |now| Boards::open(Some(dir.path()), now).unwrap();
        let file = |d: &str| dir.path().join(format!("daily/{d}.json"));
        let b = open(NOW);
        b.record("2026-12-30", result(1, &["ann"]), NOW);
        b.record("2026-12-31", result(2, &["ann"]), NOW);
        b.write();
        fs::write(file("2026-12-29"), "{ nope").unwrap();
        let b = open(NOW);
        assert!(file("2026-12-29").with_extension("json.bad").exists());
        assert_eq!(shown(&b, "2026-12-31", "ann", NOW).unwrap().2, Some((1, 2)));
        assert!(b.knows("ann") && !b.record("2026-12-31", result(9, &["ann"]), NOW));
        // Sixty days on: the older one goes while the server runs...
        let later = NOW + 59 * DAY;
        assert!(b.record("2027-02-28", result(3, &["bob"]), later));
        b.write();
        assert!(!file("2026-12-30").exists() && file("2026-12-31").exists() && file("2027-02-28").exists());
        // ...or when it starts.
        let b = open(later + DAY);
        assert!(!file("2026-12-31").exists() && !b.knows("ann") && b.knows("bob"));
    }
}
