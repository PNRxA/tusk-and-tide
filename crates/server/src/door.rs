//! The ways into a server, and who is taken to come through them.
use crate::{
    accept_loop,
    config::{Config, TrustProxy},
    hub::{Hub, lock},
};
use std::{
    io,
    net::{IpAddr, Ipv4Addr, SocketAddr, TcpListener},
    sync::{Arc, Mutex},
};
use tokio::sync::oneshot;

/// Turns the address a connection comes from into the one that counts for limits.
pub type Who = Arc<dyn Fn(SocketAddr) -> IpAddr + Send + Sync>;

/// Connections of one guest in a game at somebody's home. All guests together must leave room for the player at this
/// computer among `Config::max_connections`.
const HOME_CONNECTIONS_PER_IP: usize = 4;

pub(crate) struct Door {
    /// `None`: the main listener, where addresses are what they seem.
    guests: Option<Who>,
    /// Guests of a game at somebody's home: the code of the room the host is in, "" for none.
    home: Option<Arc<Mutex<String>>>,
}

impl Door {
    pub fn main() -> Door {
        Door { guests: None, home: None }
    }
    pub fn who(&self, from: SocketAddr) -> IpAddr {
        self.guests.as_ref().map_or(from.ip(), |who| who(from)).to_canonical()
    }
    /// Guests can send any header, and there is no proxy of ours before them.
    pub fn trust(&self, cfg: &Config) -> TrustProxy {
        if self.guests.is_some() { TrustProxy::No } else { cfg.trust_proxy }
    }
    pub fn connections_per_ip(&self, cfg: &Config) -> usize {
        let all = cfg.max_connections_per_ip;
        if self.is_home() { all.min(HOME_CONNECTIONS_PER_IP) } else { all }
    }
    /// Behind a proxy everybody has the same address until the header is read.
    pub fn sockets_per_ip(&self, cfg: &Config) -> Option<usize> {
        (self.trust(cfg) == TrustProxy::No).then(|| self.connections_per_ip(cfg))
    }
    pub fn is_home(&self) -> bool {
        self.home.is_some()
    }
    /// The host's room, "" for none; `None` where there is no host.
    pub fn leads_to(&self) -> Option<String> {
        Some(lock(self.home.as_ref()?).clone())
    }
}

/// Opens guests' doors to a server that is running already.
#[derive(Clone)]
pub(crate) struct Doors(pub Arc<Hub>);

impl Doors {
    /// Must be called in the server's runtime.
    pub fn open(&self, who: Who, home: bool) -> io::Result<GuestDoor> {
        let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0))?;
        listener.set_nonblocking(true)?;
        let listener = tokio::net::TcpListener::from_std(listener)?;
        let addr = listener.local_addr()?;
        let room = Arc::new(Mutex::new(String::new()));
        let door = Arc::new(Door { guests: Some(who), home: home.then(|| room.clone()) });
        let (open, closed) = oneshot::channel::<()>();
        let hub = self.0.clone();
        tokio::spawn(async move {
            let mut shutdown = hub.shutdown.subscribe();
            tokio::select! {
                _ = closed => {}
                _ = shutdown.wait_for(|s| *s) => {}
                () = accept_loop(&hub, &listener, door) => {}
            }
        });
        Ok(GuestDoor { addr, room, _open: open })
    }
}

/// A listener for guests only. Dropping it lets nobody else in; those who are inside stay.
pub struct GuestDoor {
    addr: SocketAddr,
    room: Arc<Mutex<String>>,
    _open: oneshot::Sender<()>,
}

impl GuestDoor {
    /// For the carrier of the guests' connections, and for nobody else.
    pub fn addr(&self) -> SocketAddr {
        self.addr
    }
    /// For a game at home: the room that guests are led to; "" while there is none.
    pub fn lead_to(&self, code: &str) {
        let mut room = lock(&self.room);
        if *room != code {
            *room = code.into();
        }
    }
}
