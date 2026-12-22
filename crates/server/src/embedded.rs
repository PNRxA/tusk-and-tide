use crate::{Config, Server};
use std::{io, net::SocketAddr, path::Path, sync::mpsc, thread::JoinHandle};
use tokio::sync::oneshot;

/// A server inside another program, on its own threads. Dropping it saves and stops it.
pub struct Embedded {
    addr: SocketAddr,
    stop: Option<oneshot::Sender<()>>,
    thread: Option<JoinHandle<()>>,
}

impl Embedded {
    /// Start on `bind` (port 0 = any free port), keeping rooms under `data_dir`.
    pub fn start(bind: SocketAddr, data_dir: &Path) -> io::Result<Embedded> {
        Self::start_with(bind, Config::embedded(data_dir.to_path_buf()))
    }

    pub fn start_with(bind: SocketAddr, cfg: Config) -> io::Result<Embedded> {
        let (stop, stopped) = oneshot::channel::<()>();
        let (tell, told) = mpsc::channel();
        let thread = std::thread::Builder::new().name("tt-server".into()).spawn(move || {
            let rt = match tokio::runtime::Builder::new_multi_thread().worker_threads(2).thread_name("tt-server").enable_all().build() {
                Ok(rt) => rt,
                Err(e) => return drop(tell.send(Err(e))),
            };
            rt.block_on(async move {
                match Server::bind(bind, cfg).await.and_then(|s| Ok((s.local_addr()?, s))) {
                    Ok((addr, server)) => {
                        let _ = tell.send(Ok(addr));
                        server.run(async { drop(stopped.await) }).await;
                    }
                    Err(e) => drop(tell.send(Err(e))),
                }
            });
        })?;
        let addr = told.recv().map_err(|_| io::Error::other("server thread died"))??;
        Ok(Embedded { addr, stop: Some(stop), thread: Some(thread) })
    }

    pub fn addr(&self) -> SocketAddr {
        self.addr
    }
    pub fn port(&self) -> u16 {
        self.addr.port()
    }

    /// Save everything and wait for the server to finish.
    pub fn stop(self) {}
}

impl Drop for Embedded {
    fn drop(&mut self) {
        self.stop.take();
        if let Some(t) = self.thread.take() {
            let _ = t.join();
        }
    }
}
