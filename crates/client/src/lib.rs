//! GDExtension bridge between Godot and the Rust game. See docs/DESIGN.md.
use godot::prelude::*;
struct TuskAndTide;
#[gdextension]
unsafe impl ExtensionLibrary for TuskAndTide {}
