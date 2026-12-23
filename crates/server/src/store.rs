//! Room files: `<data>/rooms/<CODE>.json`, written atomically (temp file, fsync, rename).
use serde::{Deserialize, Serialize};
use serde_json::value::RawValue;
use std::{
    fs, io,
    io::Write,
    path::{Path, PathBuf},
    sync::Arc,
};
use tt_core::{
    protocol::{DailyPlayer, Mode, PlayerId, StoryProgress},
    schema::{Class, Id},
};

pub const SAVE_FORMAT: u32 = 1;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct SavedSeat {
    pub id: PlayerId,
    pub name: String,
    pub class: Class,
    /// SHA-256 of the player's token. The token itself never touches the disk on the server.
    pub token_hash: String,
    /// The player's public key for this party, see `claim`.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub key: Option<String>,
    /// Bond with the class, for what a run offers.
    #[serde(default = "tt_core::bond::everything")]
    pub bond: i32,
    /// Loadout id; empty = the classic.
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub loadout: Id,
    #[serde(default)]
    pub story: StoryProgress,
    /// Was here when the room was saved.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub connected: bool,
}

/// A climber who has left a daily or weekly run.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Departed {
    #[serde(flatten)]
    pub player: DailyPlayer,
    /// To know them if they come back. Empty in older saves.
    #[serde(default)]
    pub token_hash: String,
}

/// Everything about a saved room except the run itself; cheap to read for a "Continue" button.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct RoomHeader {
    pub format: u32,
    pub code: String,
    /// The private key of this party, see `claim`. Older saves have none and get one.
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub party_key: String,
    pub host: PlayerId,
    /// A game at home: the player on whose computer it runs.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub owner: Option<PlayerId>,
    pub public: bool,
    /// `mode` is Daily. All that older saves say about the mode.
    pub daily: bool,
    #[serde(default)]
    pub mode: Mode,
    /// Modifier ids of a Custom room.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub modifiers: Vec<Id>,
    #[serde(default)]
    pub endless: bool,
    pub extinction: i32,
    pub seed: Option<String>,
    pub saved_at: u64,
    #[serde(default)]
    pub act: i32,
    #[serde(default)]
    pub floor: i32,
    #[serde(default, rename = "loop")]
    pub loop_: i32,
    #[serde(default)]
    pub over: bool,
    #[serde(default)]
    pub started: bool,
    /// Played with the dev boost: must stay private.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub boosted: bool,
    /// Climbers of a daily or weekly run who have left it.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub departed: Vec<Departed>,
    pub seats: Vec<SavedSeat>,
}
impl RoomHeader {
    /// Does the owner of this token have a seat here?
    pub fn seats_token(&self, token: &str) -> bool {
        let hash = crate::util::hash_token(token);
        self.seats.iter().any(|s| s.token_hash == hash)
    }
}

#[derive(Serialize)]
struct RoomFileOut<'a> {
    header: &'a RoomHeader,
    run: Option<&'a RawValue>,
}
#[derive(Deserialize)]
struct RoomFileIn {
    header: RoomHeader,
    run: Option<Box<RawValue>>,
}
#[derive(Deserialize)]
struct HeaderOnly {
    header: RoomHeader,
}

#[derive(Clone, Debug)]
pub struct Store {
    /// `None` = nothing is kept (tests, throwaway servers).
    rooms: Option<PathBuf>,
    /// Held for the life of the server: two servers on one directory would overwrite each other.
    _lock: Option<Arc<fs::File>>,
}

impl Store {
    pub fn open(dir: Option<&Path>) -> io::Result<Store> {
        let rooms = dir.map(|d| d.join("rooms"));
        let Some(r) = &rooms else { return Ok(Store { rooms: None, _lock: None }) };
        fs::create_dir_all(r)?;
        let lock = fs::File::create(r.join("server.lock"))?;
        match lock.try_lock() {
            Err(fs::TryLockError::WouldBlock) => Err(io::Error::new(io::ErrorKind::ResourceBusy, "these saves are in use by another running game or server")),
            // Some file systems cannot lock; that is no reason not to play.
            _ => Ok(Store { rooms, _lock: Some(Arc::new(lock)) }),
        }
    }

    fn path(&self, code: &str) -> Option<PathBuf> {
        Some(self.rooms.as_ref()?.join(format!("{code}.json")))
    }

    pub fn save(&self, header: &RoomHeader, run: Option<&str>) -> io::Result<()> {
        let Some(path) = self.path(&header.code) else { return Ok(()) };
        let run = run.map(serde_json::from_str::<&RawValue>).transpose()?;
        write_atomic(&path, &serde_json::to_vec(&RoomFileOut { header, run })?)
    }

    pub fn delete(&self, code: &str) {
        if let Some(p) = self.path(code) {
            let _ = fs::remove_file(p);
        }
    }

    /// Set a room that will not load aside instead of deleting somebody's run.
    pub fn quarantine(&self, code: &str) {
        if let Some(p) = self.path(code) {
            let _ = fs::rename(&p, p.with_extension("json.bad"));
        }
    }

    /// Load every readable room; unreadable ones are quarantined.
    pub fn load_all(&self) -> Vec<(RoomHeader, Option<String>)> {
        let mut out = vec![];
        for (path, code) in room_files(self.rooms.as_deref()) {
            let parsed = fs::read(&path).map_err(|e| e.to_string()).and_then(|b| serde_json::from_slice::<RoomFileIn>(&b).map_err(|e| e.to_string()));
            match parsed {
                Ok(f) if f.header.format == SAVE_FORMAT && f.header.code == code => out.push((f.header, f.run.map(|r| r.get().to_string()))),
                Ok(_) => {
                    tracing::warn!(%code, "room file has another format; set aside");
                    self.quarantine(&code);
                }
                Err(error) => {
                    tracing::warn!(%code, %error, "unreadable room file; set aside");
                    self.quarantine(&code);
                }
            }
        }
        out
    }
}

fn room_files(dir: Option<&Path>) -> Vec<(PathBuf, String)> {
    let Some(Ok(rd)) = dir.map(fs::read_dir) else { return vec![] };
    rd.flatten()
        .map(|e| e.path())
        .filter(|p| p.extension().is_some_and(|x| x == "json"))
        .filter_map(|p| Some((p.clone(), p.file_stem()?.to_str()?.to_string())))
        .collect()
}

/// Headers of resumable runs in a data dir, newest first. Works without a running server.
pub fn saved_runs(data_dir: &Path) -> Vec<RoomHeader> {
    let mut v: Vec<RoomHeader> = room_files(Some(&data_dir.join("rooms")))
        .into_iter()
        .filter_map(|(p, _)| read_header(&p))
        .filter(|h| h.format == SAVE_FORMAT && h.started && !h.over)
        .collect();
    v.sort_by_key(|h| std::cmp::Reverse(h.saved_at));
    v
}

/// Remove saved rooms, finished or not, from a data dir: all of them, or those `doomed` picks.
/// Fails while a server is running on it.
pub fn delete_saved_rooms(data_dir: &Path, doomed: impl Fn(&RoomHeader) -> bool) -> io::Result<()> {
    let s = Store::open(Some(data_dir))?;
    for (path, _) in room_files(s.rooms.as_deref()) {
        if read_header(&path).is_some_and(|h| doomed(&h)) {
            fs::remove_file(path)?;
        }
    }
    Ok(())
}

fn read_header(path: &Path) -> Option<RoomHeader> {
    Some(serde_json::from_slice::<HeaderOnly>(&fs::read(path).ok()?).ok()?.header)
}

pub fn write_atomic(path: &Path, bytes: &[u8]) -> io::Result<()> {
    let tmp = path.with_extension("tmp");
    let mut f = fs::File::create(&tmp)?;
    f.write_all(bytes)?;
    f.sync_all()?;
    drop(f);
    fs::rename(&tmp, path)
}
