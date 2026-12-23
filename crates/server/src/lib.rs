//! Authoritative room server for Tusk & Tide: library (embeddable in the game) and `tt-server` binary.
//!
//! Layout: [`conn`] talks to one client, [`hub`] knows who and what exists, [`room`] is an actor that
//! owns one party's lobby and run, [`engine`] fences calls into the rules, [`rules`] settles what a lobby agrees on, [`store`] keeps room files,
//! [`boards`] the leaderboards, [`door`] the ways in, [`claim`] how a seat is proven to a party that has moved.
mod boards;
pub mod claim;
mod config;
mod conn;
mod door;
mod embedded;
mod engine;
mod hub;
mod room;
mod rules;
mod store;
pub mod util;

pub use config::{Config, DevBoost, TrustProxy};
pub use door::{GuestDoor, Host, Who};
pub use embedded::Embedded;
pub use store::{RoomHeader, SavedSeat, delete_saved_rooms, saved_runs, write_atomic};

use door::{Door, Doors};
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

    /// Another way in, for guests whose connections seem to come from this computer because something here carries them, such
    /// as Lilypad. It listens on a loopback port of its own that only the carrier may be told. `who` says who is behind a
    /// connection; its answer is used for everything, and headers of proxies are not believed. Needs the runtime of `run`.
    pub fn open_guests(&self, who: Who) -> std::io::Result<GuestDoor> {
        self.doors().open(who, None)
    }
    pub(crate) fn doors(&self) -> Doors {
        Doors(self.hub.clone())
    }

    /// Serve until `stop` resolves, then save every room, say goodbye and return.
    pub async fn run(mut self, stop: impl Future<Output = ()>) {
        tokio::select! {
            () = stop => {}
            () = accept_loop(&self.hub, &self.listener, Arc::new(Door::main())) => {}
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

async fn accept_loop(hub: &Arc<hub::Hub>, listener: &TcpListener, door: Arc<Door>) {
    loop {
        match listener.accept().await {
            Ok((tcp, from)) => {
                // For the carrier's guests only. Others have found the port by trying.
                let Some(who) = door.who(from) else { continue };
                tokio::spawn(conn::handle(hub.clone(), tcp, who, door.clone()));
            }
            Err(error) => {
                // Typically out of file descriptors: wait for some to free up.
                tracing::warn!(%error, "accept failed");
                tokio::time::sleep(Duration::from_millis(200)).await;
            }
        }
    }
}
