//! The ways into a server, and who is taken to come through them.
use crate::{
    accept_loop,
    claim::HostId,
    config::{Config, TrustProxy},
    hub::{Hub, lock},
    room::RoomMsg,
};
use std::{
    io,
    net::{IpAddr, Ipv4Addr, Ipv6Addr, SocketAddr, TcpListener},
    sync::{Arc, Mutex},
};
use tokio::sync::oneshot;
use tt_core::protocol::PlayerId;

/// Turns the address a connection comes from into the one that counts for limits. `None`: that is nobody's guest, and is not let in.
pub type Who = Arc<dyn Fn(SocketAddr) -> Option<IpAddr> + Send + Sync>;

/// Who the host is at this moment, as the carrier knows it: Lilypad's public key. Asked anew for each guest. `None`: nobody, and nobody can
/// come back to a seat.
pub type Host = Arc<dyn Fn() -> Option<HostId> + Send + Sync>;

/// Connections of one guest in a game at somebody's home. All guests together must leave room for the player at this
/// computer among `Config::max_connections`.
const HOME_CONNECTIONS_PER_IP: usize = 4;
/// What all guests of a dedicated server together count as when they open rooms: each could be somebody new as often as they like.
const GUESTS: IpAddr = IpAddr::V6(Ipv6Addr::new(0x2001, 0xdb8, 0, 0, 0, 0, 0, 0));

pub(crate) struct Door {
    /// `None`: the main listener, where addresses are what they seem.
    guests: Option<Who>,
    /// Guests of a game at somebody's home.
    home: Option<Home>,
    /// Who is signed in through here: connection, address, player.
    inside: Mutex<Vec<(u64, IpAddr, PlayerId)>>,
}

struct Home {
    host: Host,
    /// The code of the room the host is in, "" for none.
    room: Mutex<String>,
}

impl Door {
    pub fn main() -> Door {
        Door { guests: None, home: None, inside: Mutex::default() }
    }
    pub fn who(&self, from: SocketAddr) -> Option<IpAddr> {
        let ip = match &self.guests {
            Some(who) => who(from)?,
            None => from.ip(),
        };
        Some(ip.to_canonical())
    }
    /// Whose a room is that somebody opens who has come through here, and how many with nobody in them they may have.
    pub fn opener(&self, ip: IpAddr, cfg: &Config) -> (IpAddr, usize) {
        if self.is_main() { (ip, cfg.max_idle_rooms_per_ip) } else { (GUESTS, cfg.max_rooms.div_ceil(4)) }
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
    pub fn signed_in(&self, conn: u64, ip: IpAddr, id: PlayerId) {
        lock(&self.inside).push((conn, ip, id));
    }
    pub fn gone(&self, conn: u64) {
        lock(&self.inside).retain(|i| i.0 != conn);
    }
    /// See `Claim::host`.
    pub fn host(&self) -> Option<HostId> {
        (self.home.as_ref()?.host)()
    }
    /// The main listener: LAN, and the player at this computer.
    pub fn is_main(&self) -> bool {
        self.guests.is_none()
    }
    pub fn is_home(&self) -> bool {
        self.home.is_some()
    }
    /// The host's room, "" for none; `None` where there is no host.
    pub fn leads_to(&self) -> Option<String> {
        Some(lock(&self.home.as_ref()?.room).clone())
    }
}

/// Opens guests' doors to a server that is running already.
#[derive(Clone)]
pub(crate) struct Doors(pub Arc<Hub>);

impl Doors {
    /// Must be called in the server's runtime.
    /// `host`: for a game at somebody's home.
    pub fn open(&self, who: Who, host: Option<Host>) -> io::Result<GuestDoor> {
        let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0))?;
        listener.set_nonblocking(true)?;
        let listener = tokio::net::TcpListener::from_std(listener)?;
        let addr = listener.local_addr()?;
        let home = host.map(|host| Home { host, room: Mutex::default() });
        let door = Arc::new(Door { guests: Some(who), home, inside: Mutex::default() });
        let (open, closed) = oneshot::channel::<()>();
        let (hub, way_in) = (self.0.clone(), door.clone());
        tokio::spawn(async move {
            let mut shutdown = hub.shutdown.subscribe();
            tokio::select! {
                _ = closed => {}
                _ = shutdown.wait_for(|s| *s) => {}
                () = accept_loop(&hub, &listener, way_in) => {}
            }
        });
        Ok(GuestDoor { addr, hub: self.0.clone(), door, told: Mutex::default(), _open: open })
    }
}

/// A listener for guests only. Dropping it lets nobody else in; those who are inside stay.
pub struct GuestDoor {
    addr: SocketAddr,
    hub: Arc<Hub>,
    door: Arc<Door>,
    /// Which room has heard which code.
    told: Mutex<(String, String)>,
    _open: oneshot::Sender<()>,
}

impl GuestDoor {
    /// For the carrier of the guests' connections, and for nobody else.
    pub fn addr(&self) -> SocketAddr {
        self.addr
    }
    /// For a game at home: the room that guests are led to; "" while there is none.
    pub fn lead_to(&self, code: &str) {
        if let Some(mut room) = self.door.home.as_ref().map(|h| lock(&h.room))
            && *room != code
        {
            *room = code.into();
        }
    }
    /// The code that guests come with, "" while there is none. The members of a party at home are told: call this again and again, in case
    /// they could not be reached.
    pub fn known_as(&self, code: &str) {
        if code.is_empty() {
            return;
        }
        let Some(room) = self.door.leads_to() else { return };
        let mut told = lock(&self.told);
        if (told.0 != room || told.1 != code)
            && let Some(r) = self.hub.room(&room)
            && r.tx.try_send(RoomMsg::Online { code: code.into() }).is_ok()
        {
            *told = (room, code.into());
        }
    }
    /// The player whom the guest with this address (as `who` said it) is, if they have a seat in the room `code`.
    pub fn player(&self, ip: IpAddr, code: &str) -> Option<PlayerId> {
        self.players(ip, code).into_iter().next()
    }
    /// All of them: a guest can have more than one connection.
    pub fn players(&self, ip: IpAddr, code: &str) -> Vec<PlayerId> {
        let mut here: Vec<PlayerId> = lock(&self.door.inside).iter().filter(|i| i.1 == ip).map(|i| i.2).collect();
        here.retain(|id| self.hub.is_seated(*id, code));
        here
    }
}
