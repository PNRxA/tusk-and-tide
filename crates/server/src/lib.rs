//! Authoritative room server for Tusk & Tide: library (embeddable in the game) and `tt-server` binary.
//!
//! Layout: [`conn`] talks to one client, [`hub`] knows who and what exists, [`room`] is an actor that
//! owns one party's lobby and run, [`engine`] fences calls into the rules, [`rules`] settles what a lobby agrees on, [`store`] keeps room files,
//! [`boards`] the leaderboards.
mod boards;
mod config;
mod conn;
mod embedded;
mod engine;
mod hub;
mod room;
mod rules;
mod store;
pub mod util;

pub use config::{Config, DevBoost, TrustProxy};
pub use embedded::Embedded;
pub use store::{RoomHeader, SavedSeat, delete_saved_rooms, saved_runs, write_atomic};

use std::{future::Future, net::SocketAddr, sync::Arc, time::Duration};
use tokio::net::TcpListener;

/// Default port for dedicated servers and LAN games.
pub const DEFAULT_PORT: u16 = 7777;

/// A bound server, ready to run.
pub struct Server {
    listener: TcpListener,
    hub: Arc<hub::Hub>,
    drained: tokio::sync::mpsc::Receiver<()>,
}

impl Server {
    /// Bind and restore saved rooms.
    pub async fn bind(addr: SocketAddr, cfg: Config) -> std::io::Result<Server> {
        let listener = TcpListener::bind(addr).await?;
        if let Some(b) = cfg.dev_boost {
            tracing::warn!("DEV BOOST IS ON: private rooms get +{} max HP and +{} Might per player. Never run a real server like this.", b.hp, b.might);
        }
        let (hub, drained) = hub::Hub::new(cfg)?;
        Ok(Server { listener, hub, drained })
    }

    pub fn local_addr(&self) -> std::io::Result<SocketAddr> {
        self.listener.local_addr()
    }

    /// Serve until `stop` resolves, then save every room, say goodbye and return.
    pub async fn run(mut self, stop: impl Future<Output = ()>) {
        tokio::pin!(stop);
        loop {
            tokio::select! {
                () = &mut stop => break,
                c = self.listener.accept() => match c {
                    Ok((tcp, peer)) => {
                        tokio::spawn(conn::handle(self.hub.clone(), tcp, peer));
                    }
                    Err(error) => {
                        // Typically out of file descriptors: wait for some to free up.
                        tracing::warn!(%error, "accept failed");
                        tokio::time::sleep(Duration::from_millis(200)).await;
                    }
                }
            }
        }
        drop(self.listener);
        self.hub.begin_shutdown();
        // Resolves to None once every room and connection task has dropped its guard.
        if tokio::time::timeout(Duration::from_secs(10), self.drained.recv()).await.is_err() {
            tracing::warn!("some connections did not finish in time");
        }
        self.hub.write_boards();
        tracing::info!("stopped");
    }
}
