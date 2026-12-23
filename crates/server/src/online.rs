//! Joining a dedicated server with a code, through Lilypad.
use lilypad::{HostOptions, HostStatus, Lilypad};
use std::{path::PathBuf, sync::Arc, time::Duration};
use tokio::sync::oneshot;
use tt_core::protocol::PROTOCOL_VERSION;
use tt_server::{GuestDoor, Server};

pub struct Online {
    lily: Lilypad,
    _door: GuestDoor,
    /// Hosting ends when this is dropped.
    _stop: oneshot::Sender<()>,
}

impl Online {
    /// Waits for nothing: the server has to start just the same while the Lilypad server is away.
    pub fn open(server: &Server, address: &str, identity: Option<PathBuf>, max_guests: usize) -> anyhow::Result<Online> {
        // The same name as in the client.
        let lily = Lilypad::new(lilypad::Config { server: address.parse()?, game: "tusk-and-tide".into(), version: PROTOCOL_VERSION.to_string() })?;
        let peers = lily.peers();
        let door = server.open_guests(Arc::new(move |from| peers.get(from).map(|p| p.stand_in_ip())))?;
        let hosting = lily.host(door.addr(), HostOptions { max_guests, identity, ..Default::default() });
        let (stop, mut stopped) = oneshot::channel::<()>();
        tokio::spawn(async move {
            let mut told = None;
            let mut look = tokio::time::interval(Duration::from_millis(500));
            loop {
                tokio::select! {
                    _ = &mut stopped => return,
                    _ = look.tick() => {}
                }
                let now = (hosting.status(), hosting.code());
                if told.as_ref() == Some(&now) {
                    continue;
                }
                match &now {
                    (HostStatus::Starting, _) => tracing::info!("asking the Lilypad server for a code"),
                    (HostStatus::Online, Some(code)) => tracing::info!("players can join with the code {code}"),
                    (HostStatus::Online, None) => {}
                    (HostStatus::Retrying(e), _) => tracing::warn!("nobody new can join with a code for now, trying again: {e}"),
                    (HostStatus::Failed(e), _) => tracing::error!("nobody can join with a code any more: {e}"),
                }
                told = Some(now);
            }
        });
        Ok(Online { lily, _door: door, _stop: stop })
    }

    /// Blocks for a moment, until the players have been told.
    pub fn close(self) {
        self.lily.shut_down(Duration::from_millis(500));
    }
}
