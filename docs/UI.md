# Interface guide

Screens are drawn in GDScript from `Game.view` (a `GameView`, see `crates/core/src/protocol.rs`). They contain no rules.
The viewport is **640x360**. Fonts are pixel-exact only at their own size, so use the four label styles and never scale text.

| Autoload | |
|---|---|
| `Game` | `client` (send commands), `view`, `lobby`, signals `updated(events, view)`, `lobby_changed(lobby)`; `my_id()`, `player(id)`, `name_of(kind, id)`, `help(id)` |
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

The top bar covers y 0-24. The party panel sits at the left edge below it and only in co-op (x 0-92); keep important controls out of there,
and out of the bottom-left corner (chat button, 24x24). `Game.view.me.choice` is handled by the shell for all rooms.

## Looking at screens

`xvfb-run -a godot --path godot res://tests/shot.tscn -- --profile=SHOT --out=/tmp/x.png --screen=title`, or `--fixture=combat`
(`tests/make_fixtures.py` writes those), with `--mouse=x,y`, `--click=x,y`, `--wait=s`.
