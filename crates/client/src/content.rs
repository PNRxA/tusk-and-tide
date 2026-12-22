//! `TtContent`: the compendium for scripts.
use crate::convert::dict_of;
use godot::prelude::*;

/// Every card, relic, potion, status, enemy and event in the game. All functions are static.
#[derive(GodotClass)]
#[class(no_init, base=RefCounted)]
pub struct TtContent {
    _base: Base<RefCounted>,
}

#[godot_api]
impl TtContent {
    #[func]
    fn protocol_version() -> i64 {
        i64::from(tt_core::protocol::PROTOCOL_VERSION)
    }
    #[func]
    fn version() -> GString {
        GString::from(env!("CARGO_PKG_VERSION"))
    }
    #[func]
    fn todo() -> VarDictionary {
        dict_of(&serde_json::json!({}))
    }
}
