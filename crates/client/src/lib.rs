//! GDExtension bridge between Godot and the Rust game: `TtClient`, `TtProfile`, `TtContent`.
//! The script-facing API is described in docs/CLIENT_API.md.
use godot::prelude::*;

mod client;
mod content;
mod convert;
mod lan;
mod net;
mod online;
mod profile;
mod profile_api;

struct TuskAndTide;

#[gdextension]
unsafe impl ExtensionLibrary for TuskAndTide {}
