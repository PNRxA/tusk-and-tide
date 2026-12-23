use clap::Parser;
use std::{net::SocketAddr, path::PathBuf, time::Duration};
use tt_server::{Config, DEFAULT_PORT, DevBoost, Server, TrustProxy};

/// Dedicated server for Tusk & Tide. Speaks WebSocket; GET /health answers on the same port.
#[derive(Parser)]
#[command(version)]
struct Args {
    /// Address to listen on
    #[arg(long, env = "TT_BIND", default_value = "0.0.0.0")]
    bind: std::net::IpAddr,
    #[arg(long, short, env = "PORT", default_value_t = DEFAULT_PORT)]
    port: u16,
    /// Where rooms are saved, so runs survive restarts
    #[arg(long, env = "TT_DATA_DIR", default_value = "data")]
    data_dir: PathBuf,
    /// Keep nothing on disk
    #[arg(long, env = "TT_EPHEMERAL")]
    ephemeral: bool,
    #[arg(long, env = "TT_MAX_CONNECTIONS", default_value_t = 2000)]
    max_connections: usize,
    #[arg(long, env = "TT_MAX_CONNECTIONS_PER_IP", default_value_t = 32)]
    max_connections_per_ip: usize,
    #[arg(long, env = "TT_MAX_ROOMS", default_value_t = 1000)]
    max_rooms: usize,
    /// Rooms with nobody in them that one address may have before the least of them is dropped
    #[arg(long, env = "TT_MAX_IDLE_ROOMS_PER_IP", default_value_t = 50)]
    max_idle_rooms_per_ip: usize,
    /// Seconds before the server acts for an idle player who is holding up the party (0 = never)
    #[arg(long, env = "TT_AFK_SECONDS", default_value_t = 90)]
    afk_seconds: u64,
    /// Hours to keep an unfinished run that nobody is playing
    #[arg(long, env = "TT_ROOM_TTL_HOURS", default_value_t = 168)]
    room_ttl_hours: u64,
    /// Read client addresses from the header of the proxy in front: "fly" for Fly-Client-IP, "xff" for X-Forwarded-For
    #[arg(long, env = "TT_TRUST_PROXY", default_value = "no")]
    trust_proxy: TrustProxy,
    /// Let players join with a code instead of an address, through this Lilypad server: host[:port][/key]. Unset or empty =
    /// off. Better set in the environment: command lines can be read by everybody on this computer
    #[arg(long, env = "LILYPAD_SERVER", hide_env_values = true, default_value = "", hide_default_value = true)]
    lilypad_server: String,
    /// Key file that keeps the code the same for ever; back it up, and never use it twice at once. By default lilypad.key in
    /// the data directory
    #[arg(long, env = "LILYPAD_IDENTITY", default_value = "", hide_default_value = true)]
    lilypad_identity: String, // a PathBuf must not be empty
    /// Testing only: strengthen players in private rooms, for example hp=900,might=6
    #[arg(long, env = "TT_DEV_BOOST", hide = true)]
    dev_boost: Option<DevBoost>,
}

mod online;

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let filter = tracing_subscriber::EnvFilter::try_from_default_env().unwrap_or_else(|_| "info,iroh=error,iroh_relay=error".into());
    tracing_subscriber::fmt().with_ansi(std::io::IsTerminal::is_terminal(&std::io::stdout())).with_env_filter(filter).init();
    let a = Args::parse();
    // Broken content should stop the server here, not the first run.
    tt_core::content::content();
    let identity = Some(a.lilypad_identity).filter(|p| !p.is_empty()).map(PathBuf::from).or_else(|| (!a.ephemeral).then(|| a.data_dir.join("lilypad.key")));
    let cfg = Config {
        data_dir: (!a.ephemeral).then_some(a.data_dir),
        max_connections: a.max_connections,
        max_connections_per_ip: a.max_connections_per_ip,
        max_rooms: a.max_rooms,
        max_idle_rooms_per_ip: a.max_idle_rooms_per_ip,
        afk_timeout: Duration::from_secs(a.afk_seconds),
        room_ttl: Duration::from_secs(a.room_ttl_hours * 3600),
        trust_proxy: a.trust_proxy,
        dev_boost: a.dev_boost,
        ..Config::default()
    };
    let server = Server::bind(SocketAddr::new(a.bind, a.port), cfg).await?;
    tracing::info!(addr = %server.local_addr()?, version = env!("CARGO_PKG_VERSION"), "Tusk & Tide server listening");
    // Players with an address get in whatever becomes of this.
    let online = match a.lilypad_server.trim() {
        "" => None,
        address => online::Online::open(&server, address, identity, a.max_connections)
            .inspect_err(|error| tracing::error!("nobody can join with a code: {error}"))
            .ok(),
    };
    server.run(stop_signal()).await;
    if let Some(online) = online {
        online.close(); // after the server, whose goodbye goes this way
    }
    Ok(())
}

async fn stop_signal() {
    let ctrl_c = async {
        if tokio::signal::ctrl_c().await.is_err() {
            std::future::pending::<()>().await;
        }
    };
    #[cfg(unix)]
    {
        match tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate()) {
            Ok(mut term) => tokio::select! { () = ctrl_c => {}, _ = term.recv() => {} },
            Err(_) => ctrl_c.await,
        }
    }
    #[cfg(not(unix))]
    ctrl_c.await;
}
