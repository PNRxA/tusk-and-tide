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

/// Which header to believe about where a client is. The others are whatever the client made up.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum TrustProxy {
    /// Nobody: use the address of the connection.
    #[default]
    No,
    /// `Fly-Client-IP`, set by Fly.io.
    Fly,
    /// The last entry of `X-Forwarded-For`, added by Caddy, nginx and most others.
    Xff,
}

impl FromStr for TrustProxy {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, String> {
        match s.trim().to_ascii_lowercase().as_str() {
            "" | "no" | "false" | "0" => Ok(TrustProxy::No),
            "fly" => Ok(TrustProxy::Fly),
            "xff" | "true" | "1" => Ok(TrustProxy::Xff),
            _ => Err("expected fly, xff or no".into()),
        }
    }
}

/// All server knobs. `Default` suits an internet-facing server.
#[derive(Clone, Debug)]
pub struct Config {
    /// Where rooms are kept; `None` = memory only.
    pub data_dir: Option<PathBuf>,
    pub max_connections: usize,
    pub max_connections_per_ip: usize,
    /// When there are this many, a new room takes the place of one that nobody is in.
    pub max_rooms: usize,
    /// Rooms with nobody in them that one address may have; creating more drops the least of them.
    pub max_idle_rooms_per_ip: usize,
    /// Which proxy header carries the client address. Only behind a proxy that sets it.
    pub trust_proxy: TrustProxy,
    /// Act for a connected player who is the hold-up and has done nothing for this long. Zero = never.
    pub afk_timeout: Duration,
    /// How long one round takes in a fight that only fallen players are left to watch.
    pub abandoned_round: Duration,
    /// Keep an unfinished run with nobody connected for this long.
    pub room_ttl: Duration,
    /// The same for a run that has barely begun.
    pub fresh_ttl: Duration,
    /// The same for a run whose last player left it on purpose while a friend was away.
    pub deserted_ttl: Duration,
    /// Close such a run at once instead.
    pub close_when_deserted: bool,
    /// A game at home, with other players only as long as its owner lets them in. It has another address every time.
    pub at_home: bool,
    /// Keep a finished run with nobody connected for this long.
    pub finished_ttl: Duration,
    /// Keep a disconnected player's place in a lobby for this long.
    pub lobby_grace: Duration,
    /// After a restart, wait this long for players who were here before treating them as absent.
    pub restart_grace: Duration,
    /// Server ping interval; a connection silent for three of these is dropped.
    pub heartbeat: Duration,
    /// Largest client message in bytes.
    pub max_message: usize,
    /// Sustained client messages per second (bursts of twice that).
    pub messages_per_sec: f64,
    /// Outgoing messages queued per client before it is considered stuck and dropped.
    pub send_queue: usize,
    /// Keep leaderboards of the Daily and Weekly Climbs.
    pub daily_board: bool,
    /// Try again after this long when a leaderboard could not be written.
    pub daily_retry: Duration,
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
            max_idle_rooms_per_ip: 50,
            trust_proxy: TrustProxy::No,
            afk_timeout: Duration::from_secs(90),
            abandoned_round: Duration::from_secs(4),
            room_ttl: Duration::from_secs(7 * 86_400),
            fresh_ttl: Duration::from_secs(3600),
            deserted_ttl: Duration::from_secs(86_400),
            close_when_deserted: false,
            at_home: false,
            finished_ttl: Duration::from_secs(600),
            lobby_grace: Duration::from_secs(60),
            restart_grace: Duration::from_secs(45),
            heartbeat: Duration::from_secs(15),
            max_message: 16 * 1024,
            messages_per_sec: 25.0,
            send_queue: 128,
            daily_board: true,
            daily_retry: Duration::from_secs(30),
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
        let ages = Duration::from_secs(10 * 365 * 86_400);
        Config {
            data_dir: Some(data_dir),
            max_connections: 32,
            max_rooms: 16,
            room_ttl: ages,
            fresh_ttl: ages,
            // Once the player at this computer has left, nobody can come back to the run.
            close_when_deserted: true,
            at_home: true,
            restart_grace: Duration::from_secs(20),
            // Among one or two friends there is nothing to compare, and no server to trust.
            daily_board: false,
            dev_boost,
            ..Config::default()
        }
    }
}
