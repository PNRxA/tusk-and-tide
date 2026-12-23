//! Pure, deterministic rules engine for Tusk & Tide. No IO, no async, no clocks.
//!
//! `run::Run` is the whole game; `compendium::compendium` lists all content for browsing.
pub mod bond;
#[doc(hidden)]
pub mod bot;
pub mod combat;
pub mod compendium;
pub mod content;
pub mod describe;
mod dev;
mod loot;
pub mod map;
pub mod model;
pub mod modes;
pub mod protocol;
pub mod run;
pub mod schema;
pub mod tune;
pub mod validate;
pub mod view;

#[cfg(test)]
mod tests;
#[cfg(test)]
mod modes_tests;
#[cfg(test)]
mod duo_tests;
#[cfg(test)]
mod aim_tests;
