use std::{path::PathBuf, str::FromStr, time::Duration};

/// A cheat for testing the late game: every player gets extra max HP and starts fights with extra Might.
/// Private rooms only; never the default. Written `hp=900,might=6`, or `1` for those numbers.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct DevBoost {
    pub hp: i32,
    pub might: i32,
}

impl FromStr for DevBoost {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, String> {
        let mut b = DevBoost { hp: 900, might: 6 };
        for part in s.split(',').map(str::trim).filter(|p| !p.is_empty() && *p != "1") {
            let (k, v) = part.split_once('=').ok_or("expected hp=N,might=N")?;
            let v = v.parse::<i32>().map_err(|e| e.to_string())?.clamp(0, 9999);
            match k {
                "hp" => b.hp = v,
                "might" => b.might = v,
                _ => return Err(format!("unknown boost {k:?}")),
            }
        }
        Ok(b)
    }
}

/// All server knobs. `Default` suits an internet-facing server.
#[derive(Clone, Debug)]
pub struct Config {
    /// Where rooms are kept; `None` = memory only.
    pub data_dir: Option<PathBuf>,
    pub max_connections: usize,
    pub max_connections_per_ip: usize,
    pub max_rooms: usize,
    /// Take the client address from `Fly-Client-IP` / `X-Forwarded-For`. Only behind a proxy that sets them.
    pub trust_proxy: bool,
    /// Act for a connected player who is the hold-up and has done nothing for this long. Zero = never.
    pub afk_timeout: Duration,
    /// Keep an unfinished run with nobody connected for this long.
    pub room_ttl: Duration,
    /// Keep a finished run with nobody connected for this long.
    pub finished_ttl: Duration,
    /// Keep a disconnected player's place in a lobby for this long.
    pub lobby_grace: Duration,
    /// Server ping interval; a connection silent for three of these is dropped.
    pub heartbeat: Duration,
    /// Largest client message in bytes.
    pub max_message: usize,
    /// Sustained client messages per second (bursts of twice that).
    pub messages_per_sec: f64,
    /// Outgoing messages queued per client before it is considered stuck and dropped.
    pub send_queue: usize,
    /// Strengthen everybody in private rooms, to test the late game.
    pub dev_boost: Option<DevBoost>,
    /// Test hook: `use_potion` with slot 666 makes the engine call panic.
    #[doc(hidden)]
    pub chaos: bool,
}

impl Default for Config {
    fn default() -> Self {
        Config {
            data_dir: None,
            max_connections: 2000,
            max_connections_per_ip: 32,
            max_rooms: 1000,
            trust_proxy: false,
            afk_timeout: Duration::from_secs(90),
            room_ttl: Duration::from_secs(7 * 86_400),
            finished_ttl: Duration::from_secs(600),
            lobby_grace: Duration::from_secs(60),
            heartbeat: Duration::from_secs(15),
            max_message: 16 * 1024,
            messages_per_sec: 25.0,
            send_queue: 128,
            dev_boost: None,
            chaos: false,
        }
    }
}

impl Config {
    /// For the server inside the game client: a save lasts until it is finished or abandoned.
    /// Debug builds honour `TT_DEV_BOOST`; what players get does not.
    pub fn embedded(data_dir: PathBuf) -> Self {
        let dev_boost = if cfg!(debug_assertions) { std::env::var("TT_DEV_BOOST").ok().and_then(|s| s.parse().ok()) } else { None };
        Config {
            data_dir: Some(data_dir),
            max_connections: 32,
            max_rooms: 16,
            room_ttl: Duration::from_secs(10 * 365 * 86_400),
            dev_boost,
            ..Config::default()
        }
    }
}
