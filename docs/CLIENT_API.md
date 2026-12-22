# Client API for GDScript

The extension (`crates/client`, built with `make ext`) adds three classes. Scenes only draw state and send
intentions; the server decides everything.

| Class | Use |
|---|---|
| `TtClient` (Node) | The connection. One instance, the autoload **`Client`** |
| `TtProfile` (static) | Name, settings, statistics, discoveries, achievements. In `user://profile.json` |
| `TtContent` (static) | Compendium data |

Wire data arrives as plain Dictionaries and Arrays with the field names of
[`crates/core/src/protocol.rs`](../crates/core/src/protocol.rs), which is the reference for every shape below.
Integers are ints, missing values are `null`. Tagged enums carry their tag in the dictionary: `view.room.t`
(`"map"`, `"combat"`, ...), `event.e` (`"damage"`, ...), `reward.t`, `option.t`. Plain enums are Strings: `card.kind == "Attack"`,
`unit.intent.kind == "AttackBuff"`, `node.kind == "elite"`.

## Quick start

```gdscript
func _ready():
    Client.game_updated.connect(_on_game)
    Client.error.connect(func(code, message): toast(message))
    Client.play_solo("Hyrax")

func _on_game(events: Array, view: Dictionary):
    for e in events:
        match e.e:
            "damage": await show_hit(e.to, e.amount, e.blocked)
            "card_played": await fly_card(e.card, e.target)
            # ignore what you do not know
    redraw(view)   # always the full truth: drawing from `view` alone is correct
```

`game_updated` fires as messages arrive, also while you are still animating the previous one: queue them.
After a reconnect or a drop-in, `events` is empty and `view` is everything. A scene that appears later can
start from `Client.view()` / `Client.lobby()`.

## Screens

| Situation | Call | Then |
|---|---|---|
| Continue button | `TtClient.local_save()`: `{}` or `{code, act, floor, extinction, daily, saved_at, seats:[{id,name,class}]}`. Only runs the local player has a seat in | `Client.start_local()`, then `connected(_, true)`. If it says `false`, the save did not load: `disconnect_from_server()`, `TtClient.forget_local_save()` |
| Delete the local save | `TtClient.forget_local_save()`; false (and nothing happens) while a local game is running | |
| New solo run | `Client.play_solo(class, extinction := 0, seed := "", daily := false)` replaces the local save: confirm first | `game_updated` |
| Play with friends at home | `Client.start_local(true)`, then `create_room(...)`; show `Client.lan_info()` | `lobby_updated` |
| Open a running solo game to LAN | `Client.set_lan(true)` | brief reconnect, then `game_updated` |
| Online | `Client.connect_to("play.example.com", name := "")`; an empty name uses the profile's | `connected(player_id, resumed)` |
| Rejoin button | `Net.seat()`: `{}` or `{url, code, class, act, floor}` of the last seat on somebody else's server | `await Net.rejoin()` |
| Join, quick play or browse while `Net.seat()` is on that server | Ask first. Rejoin, or give it up: `Client.connect_to(url, "", true)`, then `join_room(...)`, `quick_play(...)` or `list_rooms()` right behind it | `connected(_, false)`, `left("requested")`, then the new room. Nothing of the old room is shown |
| Browse / quick play | `list_rooms()` -> `rooms`; `quick_play(class)` | `lobby_updated` or `game_updated` |
| Join by code | `join_room(code, class)`, any time, even in the middle of a fight | `lobby_updated` or `game_updated` |
| Go again | `return_to_lobby()` once `view.room.t == "over"` | everybody gets `lobby_updated` (never a daily: that has been played); keep showing the results until the player moves on |
| Quit to title | `disconnect_from_server()` keeps the seat; `await Net.leave()` gives it up (solo: abandons the run) and waits until the server has heard it | |

Requests made while still connecting are sent as soon as the connection stands, so
`Client.connect_to(url); Client.join_room(code, "Seal")` just works. In-game commands are never queued.
If `connected` says `resumed`, the player is back in their old room and its state follows at once; joining or
creating another room gives up the old seat, but the old room is shown first. `connect_to(url, name, true)` avoids that: it
gives the kept seat back and hides whatever the old room still says.

While a game is open to LAN, `Client.lan_info()` is `{addresses, port, code}`, at any time (also right after `set_lan(true)`), else `{}`.
`addresses` are ready to type (`"192.168.1.5:7777"`), the likeliest first.

`Client.server_url()` is the online server in use, `""` offline or in a local game.

Joining a friend on the LAN is `connect_to("192.168.1.5:7777")`. Bare names use `wss://`; bare IP addresses and `localhost` use `ws://` and port 7777.

## `TtClient` signals

| Signal | |
|---|---|
| `connected(player_id: int, resumed: bool)` | Signed in |
| `reconnecting(attempt: int, delay: float, reason: String)` | Trying again by itself; show a small notice, keep the scene |
| `disconnected(code: String, reason: String)` | Gave up. `unreachable`, `version_mismatch`, `replaced` (signed in elsewhere), `kicked`, `bad_hello`, `internal`. Not sent for your own `disconnect_from_server()` |
| `lobby_updated(lobby: Dictionary)` | `LobbyView`: `code, host, players:[{id,name,class,ready,connected}], extinction, public, daily, seed` |
| `game_updated(events: Array, view: Dictionary)` | `GameEvent`s to animate, then the resulting `GameView` |
| `left(reason: String)` | No longer in a room, so leave its screen. `requested` (`leave_room()` or `connect_to(..., true)`), `closed` (the server closed the room), `seat_lost` (reconnected, but the seat is gone; comes right after `connected(_, false)`). Handlers must take the argument |
| `rooms(rooms: Array)` | `RoomInfo`: `code, host, players, max_players, act, floor, extinction, started` |
| `chat(player_id, player_name, text)` | Includes your own. Use `TtClient.escape_bbcode(text)` in RichTextLabels; names are already safe |
| `emote(player_id, emote)` | wave, thanks, help, wow, sad, laugh, attack, defend |
| `ping(player_id, unit, node)` | One of the two is -1 |
| `presence(player_id, player_name, what)` | joined, left, disconnected, reconnected |
| `turn_timer(waiting_for: Array, seconds: int)` | Everybody waits for these idle players; in `seconds` the server acts for them. An empty list cancels |
| `achievement_unlocked(achievement: Dictionary)` | Right after the `game_updated` that earned it |
| `error(code: String, message: String)` | A refused request; `message` is fit to show. After a refused in-game command `game_updated([], view)` follows with the unchanged state, so that an open choice can be asked again. A command given while offline fails with `offline`; the state then comes after `connected` |

Useful error codes: `offline`, `local_server`, `bad_address`, `no_such_room`, `room_full`, `run_over`, `not_host`, `rate_limited`,
`server_full`, `server_restarting`, plus the rules engine's own (not enough energy and so on).

## `TtClient` methods

State: `state()` ("offline", "connecting", "online", "reconnecting"), `is_online()`, `is_local()`, `is_lan()`, `lan_address()`, `lan_info()`, `latency_ms()`, `player_id()`, `room_code()`, `view()`, `lobby()`.

Lobby: `create_room(class, extinction := 0, seed := "", public := false, daily := false)`, `join_room`, `quick_play`, `list_rooms`, `leave_room`, `return_to_lobby`,
`set_class(class)`, `set_ready(bool)`, and for the host `set_extinction(level)`, `set_public(bool)` (also during a run). The run starts when every connected player is ready.

Social: `send_chat(text)`, `send_emote(id)`, `ping_unit(unit)`, `ping_node(node)`.

In a run:

| Method | |
|---|---|
| `play_card(uid, target := -1)` | `card.targeting`: "None" needs no target; "Enemy", "Ally", "Player" need a unit id. Only offer cards with `card.playable`; `card.why` says why not |
| `end_turn(ready := true)` | `false` takes it back while others are still playing |
| `choose(picks)` | Answers `view.me.choice` (`prompt, options, min, max`) with option indices. While a choice is open it comes before everything else |
| `use_potion(slot, target := -1)`, `discard_potion(slot)`, `give_potion(slot, player_id)` | |
| `vote_node(node_id)` | From `view.map.options`; may be changed until all have voted |
| `take_reward(i)`, `buy_item(i)`, `buy_removal()`, `open_chest()`, `pick_event_option(i)` | Index into the room's list |
| `rest(action)` | Pass `view.room.actions[i].action` back unchanged |
| `proceed()` | Done with this room |

`view.me` is your private state, `view.players` everybody's public state. In combat, `view.room.combat.me` is your *unit* id;
units are what cards target, player ids are what `give_potion` and chat use. `UnitView.player` links them.

## `TtProfile`

`player_name()`, `set_player_name(name)` (returns the cleaned name), `setting(key, default)`, `set_setting(key, value)` (any JSON-like value),
`class_stats(class)` (`runs, wins, best_score, best_floor, max_extinction, best_win`), `max_extinction(class)`, `lifetime()`, `runs()` (newest first, with deck, relics and party),
`is_seen(kind, id)` and `seen(kind)` for `cards`, `relics`, `potions`, `enemies`, `events`, `achievements()` (`id, name, description, unlocked, unlocked_at, progress, target`),
`daily_seed()`, `daily_done()`, `save()`, `reset_progress()`, `data_path()`.

`TtClient` feeds the profile and saves it. A damaged file is set aside as `profile.json.damaged` and the backup is used.

## `TtContent`

`all(section)`, `find(section, id)` (or `{}`), `count(section)`, `version()`, `protocol_version()`. Shapes are in
[`crates/core/src/compendium.rs`](../crates/core/src/compendium.rs):

| Section | Entry |
|---|---|
| `cards` | `{base: CardView, upgraded: CardView or null, coop_only}` |
| `relics` | `{pool, coop_only, relic: RelicView}` |
| `potions` | `{pool, potion: PotionView}` |
| `enemies` | `{id, name, hp: [min, max], lore, act, tier, statuses, moves: [{name, intent, text}]}` |
| `statuses`, `keywords` | `{id, name, text}` (+ `kind` for statuses), also for `[kw=id]` tooltips |
| `events` | `{id, name, acts, art, text}` |
| `twists` | `{name, text}`: rule changes that daily runs draw from |

`all` builds a new Array every time: call it once and keep it. Combine with `TtProfile.is_seen("cards", id)` to hide what has not been met.

## Developing

- `make ext` after changing Rust, `make run` to play, `make smoke` to check the extension in headless Godot.
- `make play2` starts two copies with separate profiles (`-- --profile=ONE`); without that, a second copy on the same computer would share the first one's identity.
- `make server` runs a dedicated server; connect to `localhost`.
