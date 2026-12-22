# Interface guide

Screens are drawn in GDScript from `Game.view` (a `GameView`, see `crates/core/src/protocol.rs`). They contain no rules.
The viewport is **640x360**. Fonts are pixel-exact only at their own size, so use the four label styles and never scale text.

| Autoload | |
|---|---|
| `Game` | `client` (send commands), `view`, `lobby`, signals `updated(events, view)`, `lobby_changed(lobby)`; `my_id()`, `player(id)`, `name_of(section, id)`, `help(id)`, `thing(section, id)` |
| `Router` | `go("title")` opens `scenes/title/title.tscn` behind a pixel transition; `args` reach the screen's `setup(args)`. The first `game_updated` opens `run` by itself. Without a server a `disconnected` signal returns to `title` |
| `Ui` | `label(text, style, color)`, `rich(markup)`, `button(text, callable)`, `panel(box)` (`panel`, `panel_dark`, `panel_wood`, `panel_parchment`, `tooltip`, `slot`, `ribbon`), `icon(texture)`, `tip(control, func(): return [{title, text}])`, `toast(text, kind)`, `await confirm(...)`, `show_cards(title, cards)`, `await pick_cards(...)`, `open(modal)` |
| `Assets` | `card(id)`, `relic(id)`, `potion(id)`, `status(id)`, `intent(kind)`, `map_icon(kind)`, `event_art(id)`, `bg(name)`, `sheet(id)`; missing art falls back |
| `Audio` | `music(id)` crossfades, `sfx(id)`. Buttons already have hover and click sounds |
| `Fx` | `shake`, `flash`, `float_text`, `burst`; `Fx.reduced` is the reduced-motion setting |

Label styles: `huge` (32), `title` (16), `text` (11, default), `small` (8). Button variations (`theme_type_variation`): `Primary`, `Blue`, `Red`, `Green`, `Tab` (toggle), `Flat`. Colours: `Pal`.

Components (`scenes/components`, made in code): `CardView.make(card, scale, compact)`, `RelicIcon.make(relic)`, `PotionIcon.make(potion_or_null)`,
`StatusIcon.make(status)`, `UnitSprite.make(id)` (origin at the feet), `Modal`, `CardGrid`, `ConfirmDialog`.

## Rooms

`scenes/run/run.tscn` owns the top bar, party panel, chat, choices, and the room for `view.room.t`: `scenes/run/rooms/<t>.tscn`
(`map, rewards, shop, rest, event, treasure, over`) or `scenes/run/combat/combat.tscn`. A room is a full-rect Control:

- `func update_view(view: Dictionary)`: draw everything from the view. Also called right after the room is created.
- `func on_events(events: Array)` (optional): what just happened, before `update_view`.
- `func leave()` (optional, may `await`): last animation before the room goes away.

The top bar and relic row cover y 0-44. The party panel sits at the left edge below them, only in co-op (x 0-92, y 46-120); keep important controls out of there.
`Game.view.me.choice` is handled by the shell for all rooms.

## Looking at screens

All of these need a display (`xvfb-run -a` provides one) and take `--profile=NAME`, which keeps them away from your own save.

- One screen: `godot --path godot res://tests/shot.tscn -- --profile=SHOT --out=/tmp/x.png --screen=title`, or `--fixture=combat`,
  with `--mouse=x,y`, `--click=x,y`, `--wait=s`. `tests/make_fixtures.py` writes the combat fixtures; `r_*.json` are recorded rooms.
- Whole runs: `godot --path godot res://tests/tour.tscn -- --profile=BOT --out=/tmp/dir --class=Seal --seed=QA9 --speed=3` plays
  with real mouse and keyboard input and saves a picture of everything it meets. `--film` adds strips of phases, summons and
  deaths. `--host --party=3` and `--join=@` play together, `--via=Continue`, `--via=Rejoin`, `--via="Quick Play"`, `--via="Browse Rooms"` start
  from those buttons. It prints cards that did not play and the time from release to answer.
- The robot is a poor climber. `TT_DEV_BOOST=hp=900,might=6` in the environment gives everybody that much more, in debug builds of the
  game and on `tt-server --dev-boost hp=900,might=6`. Boosted rooms cannot be made public, and the server logs a warning.
- `res://tests/pad.tscn` climbs with a gamepad only, or with `--keys` the keyboard only.
- Seeds that meet every boss between them: `QA0`, `QA9`, `QA15` (until content changes).
