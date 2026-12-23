//! A Lilypad server for this computer only, for trying online play and for tests/online_api.gd:
//!   cargo run -p tt-server --example lilypad
//! Prints what to set LILYPAD_SERVER to, and runs until it is stopped.
use lilypad_server::{Config, Server};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let server = Server::start(Config::new(([127, 0, 0, 1], 0).into(), iroh_base::SecretKey::generate())).await?;
    println!("{}", server.address("127.0.0.1"));
    tokio::signal::ctrl_c().await?;
    server.shut_down().await;
    Ok(())
}
