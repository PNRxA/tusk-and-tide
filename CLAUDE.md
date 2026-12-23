# Tusk & Tide

Co-op deckbuilding roguelike for 1-4 players. Rust rules, server and Godot extension; GDScript draws.

## Commands
- `make` lists targets. `make run` plays, `make play2` opens two copies, `make server` runs a dedicated server.
- `make test`, `make lint`, `make smoke` are what CI runs. `tt-core` tests play hundreds of whole runs and take a few minutes;
  `cargo test -p tt-core --lib` is quick.
- After changing Rust used by the game: `make ext`. After adding files under `godot/`: `godot --headless --path godot --import`.
- `make tour` lets a robot play the real interface and saves screenshots. See the end of `docs/UI.md`.

## Where things are
- `crates/core`: deterministic engine. `schema.rs` (content format) and `protocol.rs` (wire and views) are the contracts.
  Content is RON in `crates/core/content`, numbers for party size in `tune.rs`, a bot in `bot.rs`, balance tools in `examples/`.
- `crates/server`: WebSocket rooms, a library that the game embeds for solo and LAN, plus the `tt-server` binary.
- `crates/client`: `TtClient`, `TtProfile`, `TtContent` for GDScript. See `docs/CLIENT_API.md`.
- `godot/`: scenes and GDScript. See `docs/UI.md`. World, rules, ids and art direction: `docs/DESIGN.md`.
- `tools/art`, `tools/audio`: generators. Their output under `godot/assets` is committed.

- `docs/EXPANSION.md`: history, the plan of the second content wave. `docs/DESIGN.md` is what holds now.
- `docs/EXPANSION2.md`: history, the plan of the third content wave (modes, loadouts, stories, Hilda, the Hollow Star, duo cards, councils).

## Conventions
- **Content is data.** A new card, relic, enemy or event is RON, not Rust. Extend the schema only for a new kind of effect.
  Card text is generated from the effects; never write numbers into names or flavour.
- **No rules in GDScript.** Screens draw `Game.view`; events only animate. Drawing from the view alone must be right.
- **The server decides.** Clients send intentions. Never trust a client, never `unwrap` on what it sent.
- **Determinism.** The engine uses only the run's own RNG streams: no clocks, no hash-map order. Same seed and commands, same run.
- Changing `Run` or the protocol: old saves must still load (`#[serde(default)]`) or `PROTOCOL_VERSION` goes up.
- After adding ids: `make art`. Every id needs its picture and `tools/art/check.py` fails without it.
- Pixel art stays on the pixel grid: whole-number positions and scales, fonts only at their own size. Text must fit at 640x360.
- `cargo fmt` only `tt-server` and `tt-client`; the engine keeps a denser layout by hand.
- Do not regenerate audio casually: it costs ElevenLabs credits, and the committed `.ogg` files are the originals.
