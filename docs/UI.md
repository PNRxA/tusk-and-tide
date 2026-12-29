# Interface guide

Screens are drawn in GDScript from `Game.view` (a `GameView`, see `crates/core/src/protocol.rs`). They contain no rules.
The viewport is **640x360**. Fonts are pixel-exact only at their own size, so use the four label styles and never scale text.

| Autoload | |
|---|---|
| `Game` | `client` (send commands), `view`, `lobby`, signals `updated(events, view)`, `lobby_changed(lobby)`; `my_id()`, `player(id)`, `name_of(section, id)`, `help(id)`, `thing(section, id)` |
| `Router` | `go("title")` opens `scenes/title/title.tscn` behind a pixel transition; `args` reach the screen's `setup(args)`. The first `game_updated` opens `run` by itself. Without a server a `disconnected` signal returns to `title` |
| `Ui` | `label(text, style, color)`, `rich(markup)`, `button(text, callable)`, `panel(box)` (`panel`, `panel_dark`, `panel_wood`, `panel_parchment`, `tooltip`, `slot`, `ribbon`), `icon(texture)`, `tip(control, func(): return [{title, text}])`, `toast(text, kind)`, `await confirm(...)`, `show_cards(title, cards)`, `await pick_cards(...)`, `open(modal)` |
| `Assets` | `card(id)`, `relic(id)`, `potion(id)`, `status(id)`, `intent(kind)`, `map_icon(kind)`, `event_art(id)`, `bg(name)`, `sheet(id)`; missing art falls back |
| `Audio` | `music(id)` crossfades; the map and the music of a region go on where they were left, until the title screen. `sfx(id)` picks one of the takes there are (`id`, `id_2`, ...), never the same twice running. Buttons already have hover and click sounds. `air(id, gain)` is the background sound of a place under the music, `""` for none; `run.gd` chooses it (quieter in fights, the campfire at rest sites, nothing outside a run and on the last screens). `voice(id)` lets one enemy speak |
| `Fx` | `shake`, `flash`, `float_text`, `burst`; `Fx.reduced` is the reduced-motion setting |

Label styles: `huge` (32), `title` (16), `text` (11, default), `small` (8). Button variations (`theme_type_variation`): `Primary`, `Blue`, `Red`, `Green`, `Tab` (toggle), `Flat`. Colours: `Pal`.

`Net` watches the connection and the seat we hold online. Open the lobby or the room browser for online play with `Net.visit(screen, args)`:
it asks first when a seat is still kept on that server (`await Net.settle_seat()` asks without going anywhere). A screen that says itself that
nobody answers sets `Net.quiet` meanwhile; otherwise a lost connection ends at the title. `Net.rejoin()`, `Net.leave()` and `await Net.signed_in()` do the rest.

Components (`scenes/components`, made in code): `CardView.make(card, scale, compact)`, `RelicIcon.make(relic)`, `PotionIcon.make(potion_or_null)`,
`StatusIcon.make(status)`, `UnitSprite.make(id)` (origin at the feet), `Modal`, `CardGrid`, `ConfirmDialog`, `Glint.over(control, rect)`,
`BondBar.make(class, width)`, `Teller.make(width)` (text that writes itself), `StoryBook.make(at)`, `RuleStrip.make(twists)`, `RelicList`. Tooltips stay on the screen; one that is taller than the screen goes on in a second column.

## Voices

`Voices` (`scripts/voices.gd`) decides when enemies are heard: one or two when a fight begins, now and then when one acts, briefly when it dies.
A boss roars when its fight begins and when it changes. All of it follows events, never the view, so whoever comes back in the middle of a fight
hears nothing of the past. Voices use the volume of effects; the background has its own ("Background").

## Rooms

`scenes/run/run.tscn` owns the top bar, party panel, chat, choices, and the room for `view.room.t`: `scenes/run/rooms/<t>.tscn`
(`map, rewards, shop, rest, event, treasure, toll, over`) or `scenes/run/combat/combat.tscn`. A room is a full-rect Control:

- `func update_view(view: Dictionary)`: draw everything from the view. Also called right after the room is created.
- `func on_events(events: Array)` (optional): what just happened, before `update_view`.
- `func leave()` (optional, may `await`): last animation before the room goes away.
- `func busy(player) -> bool` (optional): whom the party still waits for. Councils and tolls wait for votes, not for "Onward".

The top bar and relic row cover y 0-44. The party panel sits at the left edge below them, only in co-op (x 0-92, y 46-120); keep important controls out of there.
`Game.view.me.choice` is handled by the shell for all rooms: one dialog per `choice.id`, asked again when the answer was refused or lost.

Everything must work without a mouse. A control that takes clicks needs `focus_mode = FOCUS_ALL` and `ui_accept`, a screen or pop-up names
its `first_focus` as meta, and `MenuKit.wire(items, columns, buttons, down)` makes the arrows follow a grid of cards. Enter belongs to the focused
thing; chat is on T.

## Regions

`Regions` (`scripts/regions.gd`) is the only place that knows how a part of the mountain looks and sounds: name, title line, background, music,
air, tint of the map paper. Ask it with `Regions.of(view)`; art or music that is missing falls back to the act's own. A new region needs an entry
there and, for a new kind of air, one in `Ambient.LOOK`.

## Heroes

Colours are in `Pal.CLASS`, everything else about a hero in `MenuKit.HEROES`; lists go through `MenuKit.CLASSES`. In a fight `altitude` lifts
the sprite by `UnitNode.lift` (use `head()`, `chest()` and `rect()`, which know about it), cards tagged `dive` swoop on their target, cards tagged `shiny` glint, cards tagged `stomp` land heavily.

A hero in other clothes has the sprite `<id>_alt`: compare with `Pal.base(sprite)`, never with the sprite itself. Hilda's `rumble` fills `RumbleBar`;
at 12 `Avalanche` runs over the enemies, and the damage that follows waits for it. `HpBar` knits the part of the Block that `wool` keeps.
A card with `duo` carries the two paws, and `DuoMark` claps when it is played.

## Ways to climb

`MenuKit.MODES` names the five. `ModePicker` offers them (title: "Other Climbs"; hosting: "Climb"), and the lobby takes the pick as `climb`.
Custom rules come from `RulePicker`, which sends every change to the room at once; everybody reads them in `RulesDialog`. During a run the top
bar and the map show them as `RuleStrip`. Extinction goes to 15 in Custom, elsewhere as far as it is unlocked. `LoadoutPicker` shows deck and relic of
each of a hero's three starts; Daily and Weekly start everybody alike. Between two loops of an endless climb stands `rooms/toll`.

## Councils, stories, endings

All are `rooms/event`. `room.council` adds `CouncilTable`, which says who has chosen and, after the event `council_decided`, who chose what.
`room.chapter` tells a chapter in a `StoryBook`, quieter and slower; the first press shows the rest of the page, only the second one chooses.
`room.ending` of the last room opens `EndingScreen` before the results, then "Morning" if it is due. Everything told stays in the `Journal` (profile).

## Bond, leaderboard, games nearby

- `BondBar` shows level and progress. `over.gd` fills it up after a run; a new level opens `BondDialog`, which reveals what it unlocked.
  Locked things in the compendium say "Bond 3 with Kite".
- A fresh copy has no online server. `Net.has_server()` says whether one was entered; without one nothing online is tried: hosting and joining start
  with a code or the same network, the daily is climbed on this computer, and the rest shows `Net.NO_SERVER` and a way to Settings (`Net.ask_for_server()`).
- `scenes/menu/leaderboard.gd` shows the daily and weekly boards of the online server. "Climb online" on the Daily Climb screen opens a daily room there;
  without an answer the daily is climbed on this computer and does not count for the board.
- `JoinDialog` listens for games on the network while it is open.

## Online with a code

Friends anywhere join with one code (Lilypad; the calls are in `docs/CLIENT_API.md`). `Online` (`scripts/online.gd`) is what the screens ask:
`problem()` ("" when it can be offered), `host()`, `guest()`, `code()`, `by_code()`, and it makes the buttons that look the same everywhere.

- `CodeDialog` (title: Join with Code) takes the code and a climber, connects, and shows whatever goes wrong as the sentence that came with it.
  A code that belongs to a server lists its rooms. While it is at work `Net.joining` keeps everybody else quiet.
- `OnlineDialog` is the host's side, from the lobby and from the menu of a run: code, state, who is here and how. `HostDialog` offers "With a code" first.
- "Hide my IP address (slower)" (`Online.hide_box()`) is off at first and remembered, separately for hosting and for joining. Hosting, in `HostDialog` (only with a
  code) and `OnlineDialog`, it hides everybody; changing it while online starts anew with another code, and asks first if somebody is here. `Online.hides_all()` says how the
  present game is. In `CodeDialog` it hides only the guest. If the host hides everybody, which is known
  once the server has answered, it stands on and locked while connecting; that changes no setting.
- `Online.cannot_hide(host)`: the Lilypad server is too old to hide anybody, so there is no code. `OnlineDialog` opens by itself in the lobby and says so; unticking the box
  there hosts without hiding. Nothing else may do that.
- A game is joined again as it was joined before, whatever the box says by now: `Net.hide` for "Try again", `hide` in the kept seat for "Rejoin".
- `PartyDialog` has one line for everybody else in the party, in the `OnlineDialog` too; `RemoveDialog` asks how to send somebody away: "Remove" (they
  can come back with the code) or "Keep out" (a new code; `Net` offers to close the game if the server cannot give one). Friends on the same network only have the first.
- A guest's code can change while they play: `server_url_changed`, which `Net` also writes to the kept seat.
- `Online.on_air()` is hosting that has not been given up; `is_hosting()` also covers the failure, whose reason `host()` keeps. A local game shows its
  room code only while it is open to the network.
- `Net.rejoin()` puts a `WaitDialog` in front of everything. The last screen of a run stays when the connection ends (`Game.at_results()`).
- Who plays by code sees only that code; the room code is for the same network and for servers (`Net.dedicated`).
- `disconnected("online_...", sentence)` ends at the title with that sentence and "Try again". Never show an address there.
- Tests make up every state with `Online.fake`. `LILYPAD_SERVER=... regress.tscn -- --only=online_real,online_relay_real` tries the real thing (`cargo run -p tt-server
  --example lilypad` prints an address), and tours play it: `--host --online --codefile=F` and `--join=@ --online --codefile=F`, also halfway up.
  `--only=online_down --down` wants an address where nobody answers, `--only=online_old_server --old` a Lilypad server 0.1.0. `--only=online_server --server-code=CODE
  --server=ws://...` looks at the rooms of a running `tt-server` that has a code. In tours `--remove=NAME:5` sends a guest away and `--back` comes back after
  a broken connection (`kill -STOP` a guest for 45 s).

## First fights

`Hints` puts four small notes beside what they are about (intent, cards, Block, end of turn), one at a time and each only once ever:
the setting `hints_seen` holds the ids. They never block play, and acting makes them go. Settings, Play, "Show hints again" starts over.
A note waits until the ribbon ("Your Turn") has gone, and `_place` finds it a spot that covers no unit, name, bar or intent.

## The hand

`peek` gives the hand the newest state at once, while the cards still fly. Clicks therefore go by the slot a card belongs to, never by where it
is drawn, and nothing that only animates may take a card out of the player's grip. `tests/deal.tscn` checks this.

A press takes the card on top under the pointer: the lifted one where it is drawn, then the one shown large, then the last in the row. The
large one keeps a resting pointer, whatever slides under it (a team-mate's gifts push the hand aside), and a quick second click belongs to the
card the first one lifted. Buttons win over cards.

Held over an enemy, a card reads as it would hit that one (`CardView.show_text`), and `HitMark` shows the damage beside it: "9", "4x3", "15+6".
Both come ready from `card.aimed`. `Hand._look` sets them when the target or the state changes and at no other time. `HitMark` stands over the
intent, or in a corner of the target marks where there is no room, and covers no name, bar, status or intent; it is green or orange like the text.
Potions have fixed texts and show neither.

Long names take two lines on a small card (`CardView._two_lines`); only a line that is still too long ends in dots.

## Looking at screens

All of these need a display (`xvfb-run -a` provides one) and take `--profile=NAME`, which keeps them away from your own save.

- One screen: `godot --path godot res://tests/shot.tscn -- --profile=SHOT --out=/tmp/x.png --screen=title`, or `--fixture=combat`,
  with `--mouse=x,y`, `--click=x,y`, `--wait=s`. `tests/make_fixtures.py` writes the combat fixtures; `r_*.json` are recorded rooms.
- Whole runs: `godot --path godot res://tests/tour.tscn -- --profile=BOT --out=/tmp/dir --class=Seal --seed=QA9 --speed=3` plays
  with real mouse and keyboard input and saves a picture of everything it meets. `--film` adds strips of phases, summons and
  deaths. `--host --party=3` and `--join=@` play together, `--via=Continue`, `--via=Rejoin`, `--via="Quick Play"`, `--via="Browse Rooms"` start
  from those buttons. `--mode=Custom --rules=big_game,haunted`,
  `--mode=Endless --loops=2`, `--loadout=1` and `--story` (every meeting it can reach) choose the climb. It prints cards that did not play and the time from release to answer.
- The robot is a poor climber. `TT_DEV_BOOST=hp=900,might=6` in the environment gives everybody that much more, in debug builds of the
  game and on `tt-server --dev-boost hp=900,might=6`. Boosted rooms cannot be made public, and the server logs a warning.
- `res://tests/pad.tscn` climbs with a gamepad only, or with `--keys` the keyboard only. `--asks` looks for cards that ask something in a fight.
- `res://tests/regress.tscn` repeats everything that broke once: choices, lost connections, kept seats, dead saves. `--only=choice_lost,hints` runs some,
  `--like=climb` those of `regress_modes.gd`, `--like=sound` those of `regress_sound.gd`. `inside(node, what)` there checks that nothing hangs over the edge; use it for every new screen.
- `res://tests/looks.tscn` takes pictures of what is hard to reach, with made-up data: Bond, leaderboard, games nearby, regions, parties of four,
  stories, councils, rules, Hilda. `--only=board,map` picks some.
- `res://tests/deal.tscn` clicks cards at every moment while the hand is dealt (`--turns=60 --class=Seal --seed=X --speed=2`, best with
  `TT_DEV_BOOST=hp=9000`) and fails if one was not played.
- `--join --nearby=NAME` makes a guest tour pick that host from the games nearby.
- A bad connection: `python3 godot/tests/flaky.py 7812 7811 /tmp/line` stands between a copy of the game and a server, and a guest tour with
  `--server=ws://127.0.0.1:7812 --cut=/tmp/line` loses it whenever a choice is open.
- Seeds that meet every boss between them: `QA0`, `QA9`, `QA15` (until content changes).
