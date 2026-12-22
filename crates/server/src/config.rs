use std::{path::PathBuf, time::Duration};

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
            chaos: false,
        }
    }
}

impl Config {
    /// For the server inside the game client: a save lasts until it is finished or abandoned.
    pub fn embedded(data_dir: PathBuf) -> Self {
        Config { data_dir: Some(data_dir), max_connections: 32, max_rooms: 16, room_ttl: Duration::from_secs(10 * 365 * 86_400), ..Config::default() }
    }
}
