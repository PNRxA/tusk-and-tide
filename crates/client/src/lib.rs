//! GDExtension bridge between Godot and the Rust game: `TtClient`, `TtProfile`, `TtContent`.
//! The script-facing API is described in docs/CLIENT_API.md.
use godot::prelude::*;

mod client;
mod content;
mod convert;
mod lan;
mod net;
mod online;
mod pasted;
mod profile;
mod profile_api;

struct TuskAndTide;

#[gdextension]
unsafe impl ExtensionLibrary for TuskAndTide {
    fn on_stage_init(stage: InitStage) {
        if stage == InitStage::Core {
            survive_closed_connections();
        }
    }
}

/// Writing to a connection that the other side has closed ends the whole program on Unix, unless this signal is ignored; then it is an ordinary
/// error. Rust programs see to that before `main`, but this is a library in a program that does not.
fn survive_closed_connections() {
    #[cfg(unix)]
    // SAFETY: no code of ours runs in a handler, and one that somebody else has set stays.
    unsafe {
        let before = libc::signal(libc::SIGPIPE, libc::SIG_IGN);
        if before != libc::SIG_DFL && before != libc::SIG_ERR {
            libc::signal(libc::SIGPIPE, before);
        }
    }
}
