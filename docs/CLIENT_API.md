# Client API for GDScript

The extension (`crates/client`, built with `make ext`) adds three classes. Scenes only draw state and send
intentions; the server decides everything.

| Class | Use |
|---|---|
| `TtClient` (Node) | The connection. One instance, the autoload **`Client`** |
| `TtProfile` (static) | Name, settings, statistics, discoveries, achievements. In `user://profile.json` |
| `TtContent` (static) | Compendium data |

Classes are `"Dino"`, `"Seal"`, `"Hyrax"`, `"Ptero"` and `"Mammoth"` everywhere. Modes are `"Standard"`, `"Daily"`, `"Weekly"`, `"Custom"` and `"Endless"`.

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
| Continue button | `TtClient.local_save()`: `{}` or `{code, act, floor, extinction, mode, modifiers, endless, loop, saved_at, seats:[{id,name,class,loadout}]}` (`modifiers` are ids). Only runs the local player has a seat in | `Client.start_local()`, then `connected(_, true)`. If it says `false`, the save did not load: `disconnect_from_server()`, `TtClient.forget_local_save()` |
| Delete the local save | `TtClient.forget_local_save()`; false (and nothing happens) while a local game is running | |
| New solo run | `Client.play_solo(class, extinction := 0, seed := "", daily := false)` replaces the local save: confirm first | `game_updated` |
| New solo run in any mode | `Client.play_solo_with(class, options)`, see [Modes](#modes) | `game_updated` |
| Play with friends at home | `Client.start_local(true)`, then `create_room(...)`; show `Client.lan_info()` | `lobby_updated` |
| Open a running solo game to LAN | `Client.set_lan(true)` | brief reconnect, then `game_updated` |
| Games on this network | `Client.start_lan_search()` when the join screen opens, `stop_lan_search()` when it closes. Join with `connect_to(g.address)` and `join_room(g.code, class)` | `lan_games(games)` whenever the list changes |
| Weekly leaderboard | `Client.request_weekly(week := "")` while on an online server; `""` is this week (UTC) | `weekly_board(board)`, or `error("not_offered" / "bad_week", ...)` |
| Daily leaderboard | `Client.request_daily(date := "")` while on an online server; `""` is today (UTC) | `daily_board(board)`, or `error("not_offered" / "bad_date", ...)` |
| Online | `Client.connect_to("play.example.com", name := "")`; an empty name uses the profile's | `connected(player_id, resumed)` |
| Play with friends anywhere | Only if `TtClient.online_available()`. `Client.start_local()`, `create_room(...)`, then `Client.host_online()`; see [Online with a code](#online-with-a-code) | `online_host_changed(info)` with the code |
| Join with a friend's code | `Client.join_online(code, class)` and nothing else | `lobby_updated` or `game_updated` in the host's room, or `disconnected("online_...", sentence)` |
| Rejoin button | `Net.seat()`: `{}` or `{url, code, class, act, floor, rooms}`, and `hide` if it was joined with a code, of the last seat on somebody else's server | `await Net.rejoin()` |
| Join, quick play or browse while `Net.seat()` is on that server | Ask first. Rejoin, or give it up: `Client.connect_to(url, "", true)`, then `join_room(...)`, `quick_play(...)` or `list_rooms()` right behind it | `connected(_, false)`, `left("requested")`, then the new room. Nothing of the old room is shown |
| Browse / quick play | `list_rooms()` -> `rooms`; `quick_play(class)` | `lobby_updated` or `game_updated` |
| Join by code | `join_room(code, class)`, any time, even in the middle of a fight | `lobby_updated` or `game_updated` |
| Go again | `return_to_lobby()` once `view.room.t == "over"` | everybody gets `lobby_updated`: a daily becomes a Standard lobby, as that has been played; a weekly stays one, and Custom keeps its rules but not its seed; keep showing the results until the player moves on |
| Quit to title | `disconnect_from_server()` keeps the seat; `await Net.leave()` gives it up (solo: abandons the run) and waits until the server has heard it | |

Requests made while still connecting are sent as soon as the connection stands, so
`Client.connect_to(url); Client.join_room(code, "Seal")` just works. In-game commands are never queued.
If `connected` says `resumed`, the player is back in their old room and its state follows at once; joining or
creating another room gives up the old seat, but the old room is shown first. `connect_to(url, name, true)` avoids that: it
gives the kept seat back and hides whatever the old room still says.

While a game is open to LAN, `Client.lan_info()` is `{addresses, port, code}`, at any time (also right after `set_lan(true)`), else `{}`.
`addresses` are ready to type (`"192.168.1.5:7777"`), the likeliest first.

`Client.server_url()` is the online server in use, `""` offline or in a local game. For a game joined with a code it is
`"lilypad:7K3M-QX9D"`, which `connect_to` takes like an address, so `Net.seat()` and `Net.rejoin()` work with it unchanged.

Such a game also announces itself on the network (UDP broadcast, port 7778) as long as it can be joined: from the lobby or first
view until the run is over or the game is closed. Solo runs that were not opened are never announced.

Joining a friend on the LAN by hand is `connect_to("192.168.1.5:7777")`. Bare names use `wss://`; bare IP addresses and `localhost` use `ws://` and port 7777.

## Online with a code

Friends anywhere join a local game with a code such as `7K3M-QX9D`, through [Lilypad](https://github.com/PNRxA/lilypad). They type
nothing else: no address, no room code. All of this returns at once; read the state whenever you draw.

**Is it there?** `TtClient.online_available()`; if false, `TtClient.online_problem()` is the sentence to show, "Online play is not set up
in this build." for example. Everything else works without. The Lilypad server is the first of these that is not empty: the environment variable
`LILYPAD_SERVER`, the player's own `TtProfile.setting("lilypad_server")`, the one built into the release.

**Hiding IP addresses.** Guests connect to the host and never to each other. In an ordinary game host and guest tell each other their IP addresses; the game never
shows them, but a changed copy could read them. A guest with the setting `online_join_relay_only = true` keeps their own from the host. A host with
the setting `online_host_relay_only = true` (`TtClient.host_relay_only()`) puts the game online so that nobody gets anybody's. Lilypad tells
the guests' games, which use the relay only then, whatever their own settings. It takes Lilypad 0.1.5 on all sides: an older server gives no code (`status`
`"retrying"`, `error_code` `"online_server_cannot_hide"`), and a guest from before is not let in. Never host without hiding instead unless the player says so.
Since Lilypad 0.2.0 no host lets in a guest whose Lilypad is older than that (`online_version`); newer guests can join older hosts.
The marked codes of version 1.4.0 (`R-7K3M-QX9D`) are `online_bad_code` now. The Lilypad server sees everybody's address in any case. If the game is open to
LAN as well (`set_lan(true)` before `host_online()`), players on that network still see each other's address there. The one switch for both up to version 1.4, `online_relay_only`, becomes the two when the profile is read.

**Hosting.** You are in a room of a local game, in the lobby or in the middle of a run, open to LAN or not:

| | |
|---|---|
| `host_online() -> bool` | Put it online. False with an `error`: `not_local`, `no_room`, `online_not_set_up`, `online_bad_server`. Again after `"failed"` = try anew |
| `online_host() -> Dictionary` | `{status, code, open, error, error_code, guests: [{id, player, route, ping}], max_guests, relay_only}`, or `{}` when not hosting online |
| `is_hosting_online()`, `stop_hosting_online()` | Stopping cuts the guests off; the game goes on. Closing the local game stops it, too |
| `remove_online_guest(id, keep_out := false) -> bool` | Send a guest away, see below. False with `no_such_guest` |
| `new_online_code() -> bool` | Another code; the present one lets nobody in from this moment. False with an `error`: `online_server_too_old` (a Lilypad server before 0.1.1), `online_code_permanent`. The code stays then |
| `set_online_open(open)` | Close the game to newcomers, or open it again; `open` in the dictionary says how it is. It starts open each time |
| signal `online_host_changed(info)` | The same as `online_host()`, whenever status, code, open, error or who is there changes; `{}` at the end. Not for every ping |

| `status` | Show |
|---|---|
| `"starting"` | Going online…; also for a moment after `new_online_code()`, with `code` = `""` |
| `"online"` | `code`, large, with a button to copy it |
| `"retrying"` | `error` and "Trying again…". The code stays good, and friends who are connected directly play on. `code` is `""` if there never was one |
| `"failed"` | `error`. It has given up; the game itself goes on. Offer LAN play or another try |

`id` names a guest while they are connected; `player` is their player id in the room, 0 until they have a seat; `route` is `"direct"` or `"relayed"`, `ping` in milliseconds. The code is a new one every time. Guests can only join the room the
host is in, not open others (`not_here`). `set_lan()` is refused while hosting online (`hosting_online`), because it restarts the server; do it before, or after `stop_hosting_online()` or `"failed"`.

`guests` lists connections, not players. Somebody whose game has crashed and who is back already is in there twice for up to half a minute, the old
one with `player` 0; so count the seats and not this list against `max_guests`. The player on whose computer the game runs is always the host of their room,
also after their own connection has blinked.

**Sending somebody away.** `remove_online_guest(id)` with the `id` from `guests` works for everybody listed there, seated or not, and takes their seat as
`remove_player` does. They get `disconnected("online_kicked", "The host removed you from the game.")`, and can come back as somebody new with the
same code. To keep them out: `remove_online_guest(id, true)`, which gets a new code first. If the code has to stay, the guest is sent away all the same,
and an `error` with `online_server_too_old` or `online_code_permanent` says so; offer `set_online_open(false)` then. For friends on the LAN there is only `remove_player`.

After a new code everybody who is in the game plays on, and hears the new code by itself: `server_url_changed(url)`, and `server_url()` is the new one from
then on, so use that and not the one from the beginning for "Rejoin". Who is away at that moment needs the new code from the host, and gets the
old seat with it. While the game is closed nobody comes in, not even a friend who has just lost the connection: they hear `online_not_open`.

**Joining.**

| | |
|---|---|
| `join_online(code, class, name := "", give_up_seat := false, hide := -1) -> bool` | Straight into the host's room. Case, spaces and dashes in the code do not matter. False with an `error` when it was typed wrong (`online_bad_code`), or `online_not_set_up`; the present connection is kept then. `hide`: 1 keeps our address from the host, 0 does not, -1 goes by the setting. `connect_to(url, name, give_up_seat, hide)` is the same for coming back |
| `TtClient.find_online_code(text) -> String` | The code out of whatever was pasted, in capitals; all of the text if there is none |
| `online_join() -> Dictionary` | `{status, code, route, ping, relay_only, hide}` (`relay_only`: the host hides everybody, true once the Lilypad server has said so; `hide`: our own choice for this game); status `"connecting"` (up to some 25 s) or `"connected"`. `{}` when not in a game joined with a code |
| `disconnect_from_server()` | Cancel, or leave and keep the seat |
| signal `online_rooms(rooms)` | The code belongs to a server without a host. Its public rooms: let the player pick one (`join_room`), type a room code, or `create_room` |

`state()`, `connected`, `reconnecting` and `error` work as everywhere; `error("no_such_room", ...)` means the host has no room open: `quick_play(class)`
tries again. `is_local()` is false for guests. When it is over, `disconnected(code, reason)` comes with one of these, and `reason`
is the sentence to show, not a text of your own; nothing is retried:

`online_no_such_code`, `online_host_full`, `online_not_open` (closed to newcomers), `online_kicked` (offer no "Rejoin": the seat is gone), `online_not_used` (nothing was connected for minutes), `online_host_gone` (also in the middle of a game), `online_version`, `online_wrong_game`, `online_timeout`,
`online_wrong_party` (the host pretends to be another party, or somebody sits between us and the real one; the seat there is safe, but the code is a stranger's), `online_unreachable`, `online_not_trusted`, `online_server_full`, `online_too_many` (the Lilypad server), `online_failed`.

**Another day.** The host continues the saved run with `start_local()` and `host_online()`; the code is a new one. A friend who joins with it gets the old seat
back by itself: `connected(_, true)`, then the run, with the same hero. There is nothing to do or to ask. For this the game has a key for each party in `seats.json`, which never leaves
the computer. The host's save has only the public halves: a copy of it is enough to go on with the run, but not to take a friend's seat. This also works for friends who
first came over the LAN, but not the other way round: by address, a seat is only found at the same address. A friend with no seat there (given up with
`leave_room()`, or from a save older than this) joins as a new player.

**A full party.** Seats of absent friends stay theirs, so four seats can be taken with somebody missing (`error("room_full", ...)` for whoever comes). The host makes
room with `remove_player(player_id)`: offer it for `players` with `connected == false`, and for those present, too. It works in the lobby and during a run, only for the player
on whose computer the game runs (else `not_host`). The seat is gone for good. Whoever is there hears `error("removed", sentence)` and `left("closed")`, and could join again as somebody
new while there is a free seat and they have the code.

## `TtClient` signals

| Signal | |
|---|---|
| `connected(player_id: int, resumed: bool)` | Signed in |
| `reconnecting(attempt: int, delay: float, reason: String)` | Trying again by itself; show a small notice, keep the scene |
| `disconnected(code: String, reason: String)` | Gave up. `unreachable`, `version_mismatch`, `replaced` (signed in elsewhere), `kicked`, `bad_hello`, `internal`. Not sent for your own `disconnect_from_server()`. `online_...`: see [Online with a code](#online-with-a-code), and show `reason` |
| `lobby_updated(lobby: Dictionary)` | `LobbyView`: `code, host, players:[{id,name,class,ready,connected,loadout,title,alt}], extinction, public, mode, daily, seed, modifiers, endless, score_pct` |
| `game_updated(events: Array, view: Dictionary)` | `GameEvent`s to animate, then the resulting `GameView` |
| `left(reason: String)` | No longer in a room, so leave its screen. `requested` (`leave_room()` or `connect_to(..., true)`), `closed` (the server closed the room), `seat_lost` (reconnected, but the seat is gone; comes right after `connected(_, false)`). Handlers must take the argument |
| `rooms(rooms: Array)` | `RoomInfo`: `code, host, players, max_players, act, floor, extinction, started, mode` |
| `chat(player_id, player_name, text)` | Includes your own. Use `TtClient.escape_bbcode(text)` in RichTextLabels; names are already safe |
| `emote(player_id, emote)` | wave, thanks, help, wow, sad, laugh, attack, defend |
| `ping(player_id, unit, node)` | One of the two is -1 |
| `presence(player_id, player_name, what)` | joined, left, disconnected, reconnected |
| `turn_timer(waiting_for: Array, seconds: int)` | Everybody waits for these idle players; in `seconds` the server acts for them. An empty list cancels |
| `achievement_unlocked(achievement: Dictionary)` | Right after the `game_updated` that earned it |
| `lan_games(games: Array)` | The whole list each time, joinable ones first: `id, address, code, host, players, max_players, act, floor, extinction, started, mode, daily, compatible`. `compatible == false`: another version of the game, joining will fail. `players == max_players`: full. A game that goes quiet disappears within 7 s. Names are already safe |
| `daily_board(board: Dictionary)` | `date, solo, party, mine`. Entries, best first, at most 100 each: `rank, score, floors, victory, players: [{name, class}]`. `mine` is your own entry or `null`, also when you are too far down for the list; `mine.players.size() > 1` = party board. `rank` starts at 1 |
| `weekly_board(board: Dictionary)` | `week` instead of `date`, otherwise like `daily_board`. Attempts are unlimited and the best one counts, alone and in a party separately. `mine_solo` and `mine_party` are your own entries on either board, each `null` or an entry with its `rank`; `mine` is the better of the two. `daily_board` has both fields too, but there at most one is set. A server from before these fields leaves them out: fall back to `mine` |
| `story_advanced(news: Dictionary)` | A chapter of your own story is finished (and saved): `{class, chapter, name, ending, title, keepsake}`. `ending` is true for chapter 5; `keepsake` is a relic id with chapter 4, else `""`; `title` is set with chapter 5, else `""` |
| `morning_opened()` | All five stories are told: show `TtProfile.morning()` once you like. Right after the `story_advanced` that did it |
| `endless_opened(by: Dictionary)` | The first victory: Endless may be chosen from now on. `TtProfile.endless().opened_by` |
| `record_set(record: Dictionary)` | The run that just ended beat an earlier one: `{kind, class, value, before}`. `kind`: `"loop"` (Endless, per class), `"weekly_solo"`, `"weekly_party"`, `"custom"` (scores), `"extinction"` (this run newly unlocked a level: `value` is the new `max_extinction`, `before` the old one). There may be several for one run |
| `bond_gained(gain: Dictionary)` | Right after the `game_updated` that ended a run: `TtProfile.last_bond()` |
| `error(code: String, message: String)` | A refused request; `message` is fit to show. After a refused in-game command `game_updated([], view)` follows with the unchanged state, so that an open choice can be asked again. A command given while offline fails with `offline`; the state then comes after `connected` |

Useful error codes: `offline`, `local_server`, `bad_address`, `no_such_room`, `room_full`, `run_over`, `not_host`, `rate_limited`,
`server_full`, `server_restarting`, `not_offered`, `bad_date`, `bad_week`, `bad_mode`, `not_custom` (rules only exist in Custom), `fixed_rules` (Daily and Weekly choose their own Extinction), `rules_changed` (a guest pressed ready within half a second of a rule change, too soon to have read it; `lobby_updated` follows), `lan_search`, plus the rules engine's own (not enough energy and so on).

## `TtClient` methods

State: `state()` ("offline", "connecting", "online", "reconnecting"), `is_online()`, `is_local()`, `is_lan()`, `lan_address()`, `lan_info()`, `latency_ms()`, `player_id()`, `room_code()`, `view()`, `lobby()`.

Lobby: `create_room(class, extinction := 0, seed := "", public := false, daily := false)`, `join_room`, `quick_play`, `list_rooms`, `leave_room`, `return_to_lobby`,
`create_room_with(class, options)`, `set_class(class)`, `set_ready(bool)`, and for the host `set_extinction(level)`, `set_rules(modifiers, endless := false, seed := "")` (Custom only), `set_public(bool)` (also during a run). `remove_player(player_id)`: see [Online with a code](#online-with-a-code). The run starts when every connected player is ready.
Whenever the host changes Extinction or the rules, everybody has to ready up again, the host too; so also in a Daily or Weekly lobby when the day or week turns. `quick_play` never leads into a Custom room.

What you bring (Bond, loadout, story, keepsake, colours) is sent along with every class by itself. In a lobby the client also tells the server when
any of it changes, be it by a finished run or by `TtProfile.set_loadout()` and friends: change the profile, the next `lobby_updated` shows it.

LAN and daily: `start_lan_search()` (false if the system does not allow it, with `error("lan_search", ...)`), `stop_lan_search()`, `is_lan_searching()`, `request_daily(date := "")`, `request_weekly(week := "")`.

Social: `send_chat(text)`, `send_emote(id)`, `ping_unit(unit)`, `ping_node(node)`.

In a run:

| Method | |
|---|---|
| `play_card(uid, target := -1)` | `card.targeting`: "None" needs no target; "Enemy", "Ally", "Player" need a unit id. Only offer cards with `card.playable`; `card.why` says why not |
| `end_turn(ready := true)` | `false` takes it back while others are still playing |
| `choose(picks)` | Answers `view.me.choice` (`prompt, options, min, max`) with option indices. While a choice is open it comes before everything else |
| `use_potion(slot, target := -1)`, `discard_potion(slot)`, `give_potion(slot, player_id)` | |
| `vote_node(node_id)` | From `view.map.options`; may be changed until all have voted |
| `vote_toll(i)`, `vote_rest()` | Between loops (`view.room.t == "toll"`): climb on with this toll, or stay and win. Either may be changed until all have voted; resting needs everybody |
| `take_reward(i)`, `buy_item(i)`, `buy_removal()`, `open_chest()`, `pick_event_option(i)` | Index into the room's list |
| `pick_event_option(i)` in a council | `view.room.council != null`: this is a vote, changeable until the last one is in. `council.voted` says who has chosen, `council.mine` what you chose, `council.reveal` everybody's choice once decided |
| `rest(action)` | Pass `view.room.actions[i].action` back unchanged |
| `proceed()` | Done with this room |

`view.me` is your private state, `view.players` everybody's public state. In combat, `view.room.combat.me` is your *unit* id;
units are what cards target, player ids are what `give_potion` and chat use. `UnitView.player` links them.

Cards in `view.room.combat.hand` that are aimed at an enemy may have `aimed`, `[{unit, text, hits}]`: what the card would do to each living enemy as things
stand. Always read it with `get`: other cards, other piles and older hosts leave it out, and so do enemies for which there is nothing to say.

- `text` replaces `card.text` while the card is held over that enemy. It is missing when it would be the same. Only what is aimed at the enemy
  changes in it, not damage to everybody or at random. Numbers are `[up]` or `[down]` compared with the printed ones.
- `hits` is the damage aimed at that enemy, `[{damage, base, times}]`, missing for cards without any. `damage` is per hit after all modifiers and before
  Block (Dodge is not counted either), `base` the number before modifiers, to colour it by. Hits of different sizes are separate entries, in order.
- Statuses the card surely gives its own side before a hit count, here and in every `card.text` in a fight ("Gain High Tide. Deal 7 damage").
  What it changes on the enemy, and what answers to it or to its first hit (hooks of statuses and relics), is not foreseen.

## Modes

`options` of `play_solo_with` and `create_room_with` are all optional; what a mode does not allow is ignored:

```gdscript
Client.create_room_with("Mammoth", {"mode": "Custom", "modifiers": ["big_game", "brambles"], "extinction": 3, "seed": "", "endless": true, "public": false})
Client.play_solo_with("Seal", {"mode": "Weekly"})
```

| Mode | Extinction | Seed | Modifiers | Notes |
|---|---|---|---|---|
| `Standard` | host | host | none | |
| `Daily` | 0 | by date | by date | |
| `Weekly` | by week | by week | by week | `TtProfile.weekly()` tells them. Playable offline, where there is no board |
| `Custom` | host | host | host | `set_rules`. No feats, no Extinction progress; see below |
| `Endless` | host | host | tolls | Offer it once `TtProfile.endless().open` |

`lobby.modifiers` and `view.twists` list the active rules as `{id, name, text, score_pct, toll, count}`; `lobby.score_pct` and `view.score_pct` are what the score is
multiplied by, in percent. The server drops unknown, doubled and excluded modifiers (of one `group` the first stays) and tolls; what `lobby_updated` says is what will be played.
`view.loop` counts finished climbs in an Endless run. Between two loops `view.room.t` is `"toll"`: `{next, options, votes, rest}`, `options` like `view.twists`, `votes` `[[player_id, index]]`, `rest` player ids.

What counts for what:

- Custom runs count for Bond, the history, discoveries, stories and `custom()`, and for nothing else. A feat whose goal is reached by one of those is given with the next run of another mode.
- Extinction progress: a Standard or Endless victory, and every climb finished in an Endless run, as soon as it is. Loops that were finished before you joined count for nothing.
- The first victory outside Custom opens Endless. A profile from an older version that has one starts with it open.
- Daily and Weekly runs tell no stories.

## `TtProfile`

`player_name()`, `set_player_name(name)` (returns the cleaned name), `setting(key, default)`, `set_setting(key, value)` (any JSON-like value),
`class_stats(class)` (`runs, wins, best_score, best_floor, max_extinction, best_win, best_loop`), `max_extinction(class)`, `lifetime()`, `runs()` (newest first, with deck, relics and party),
`is_seen(kind, id)` and `seen(kind)` for `cards`, `relics`, `potions`, `enemies`, `events`, `achievements()` (`id, name, description, unlocked, unlocked_at, progress, target`),
`daily_seed()`, `daily_done()`, `mode_allowed(mode)`, `save()`, `reset_progress()`, `data_path()`.

`TtClient` feeds the profile and saves it. A damaged file is set aside as `profile.json.damaged` and the backup is used.

A run in `runs()` also has `mode, loop, score_pct, modifiers, loadout, region`. Custom runs are in the history and count for Bond, but not in `class_stats()` or `lifetime()`.

### Records of the modes

| Method | |
|---|---|
| `weekly(week := "")` | `{week, seed, extinction, modifiers, ends_at, attempts, best_solo, best_party}`; `""` is this week. `modifiers` like `lobby.modifiers`, `ends_at` in unix time, the bests `null` or `{score, floors, victory, class, time}`. `{}` for something that is no week. Bests are kept for 26 weeks |
| `custom()` | `{runs, wins, best, best_loop}`, `best` being `null` or `{score, floors, victory, class, time, score_pct, modifiers}` |
| `custom_rules()`, `set_custom_rules(rules)` | The rules last picked, `{modifiers, extinction, endless}`, to start the picker with |
| `legal_modifiers(modifiers)` | Those of the ids that the server would keep, for the picker: unknown ones, doubles, tolls and all but the first of a `group` are gone |
| `score_pct(modifiers)` | What the score would be multiplied by, for the picker |
| `endless()` | `{open, opened_by, runs, best_loop, best_score}`. `opened_by` is `null` or `{class, time, score}`: the first victory. `best_loop` per class is in `class_stats(class)` |

### Loadouts

| Method | |
|---|---|
| `loadouts(class)` | The classic first: `[{id, class, name, text, bond, hp, deck, relic, unlocked, chosen}]`. `deck` holds every card as a CardView, `relic` is a RelicView, `hp` the max HP to start with, `bond` the level that unlocks it |
| `loadout(class)` | Id of the chosen one |
| `set_loadout(class, id)` | Remember a choice; false if there is no such loadout or it is still locked |

### Stories and Journal

| Method | |
|---|---|
| `story(class)` | `{id, class, name, chapter, chapters, title, keepsake, keepsake_on, alt, alt_open}`. `chapter` = finished ones, 0 to 5; `title` and `keepsake` are `""` until earned |
| `set_keepsake(class, on)` | Carry the keepsake (default) or leave it at home |
| `set_alt(class, on)` | The other colours; false until the story is told. Draw `{sprite}_alt` for whoever has `alt` in `lobby.players` or `view.players`; `unit.sprite` already says it |
| `journal(class)` | `[{chapter, name, summary, done, time, pages}]`, five entries. `pages` are the texts as they were read, `[]` until done; the last entry is the ending |
| `morning()` | `{open, seen, told, name, pages}`: the ending shared by all. `told` counts finished stories, `pages` is `[]` until `open` |
| `set_morning_seen()` | |

### Bond

Every finished run adds its score to the Bond with its class, level 0 to 5. Cards, relics and potions with `unlock > 0` are offered only
to players whose Bond with *their* class is at least that (daily runs offer everything). Runs from before there was a Bond count.

| Method | |
|---|---|
| `bond(class)` | `{level, max_level, score, into, needed}`: `score` is the total, the bar shows `into` of `needed`; both are 0 at the top |
| `last_bond()` | What the last finished run did, `{}` if there is nothing to show: `{class, gained, before, after, unlocked}`. `before` and `after` are like `bond(class)`; `unlocked` is `[{level, kind, id}]` in the order to reveal them, `kind` being a `TtContent` section. Kept across restarts until `clear_last_bond()` or the next run |
| `clear_last_bond()` | Call it once shown |
| `is_unlocked(kind, id, class := "")` | For the compendium. Without a class: class items by their own class, neutral ones by the best Bond with any |

`TtContent.bond_unlocks(class, level)` lists what one level adds, `[{level, kind, id}]`.

## `TtContent`

`all(section)`, `find(section, id)` (or `{}`), `count(section)`, `version()`, `protocol_version()`. Shapes are in
[`crates/core/src/compendium.rs`](../crates/core/src/compendium.rs):

| Section | Entry |
|---|---|
| `cards` | `{base: CardView, upgraded: CardView or null, coop_only, unlock}` |
| `relics` | `{pool, coop_only, unlock, relic: RelicView}` |
| `potions` | `{pool, unlock, potion: PotionView}` |
| `enemies` | `{id, name, hp: [min, max], lore, act, tier, statuses, moves: [{name, intent, text}]}` |
| `statuses`, `keywords` | `{id, name, text}` (+ `kind` for statuses), also for `[kw=id]` tooltips |
| `events` | `{id, name, acts, region, art, text, options}`; `options` are the labels of the first page, which is what the option numbers in `council.reveal` count |
| `modifiers` | `{id, name, text, score_pct, feel, group, toll, party_only}`: `feel` is `"Harder"`, `"Easier"` or `"Strange"`; two of one `group` exclude each other; `toll` ones are only met between loops |
| `loadouts` | as in `TtProfile.loadouts()`, without `unlocked` and `chosen` |
| `stories` | `{id, class, name, title, keepsake: RelicView or null, chapters: [{name, summary, event, pages: [{text, if_flag}]}], ending}`; `morning` is the shared one. Full of spoilers: show `TtProfile.journal()` |

`all` builds a new Array every time: call it once and keep it. Combine with `TtProfile.is_seen("cards", id)` to hide what has not been met.

## Developing

- `make ext` after changing Rust, `make run` to play, `make smoke` to check the extension in headless Godot.
- `make play2` starts two copies with separate profiles (`-- --profile=ONE`); without that, a second copy on the same computer would share the first one's identity.
- `make server` runs a dedicated server; connect to `localhost`.
- `godot/tests/lan_api.gd` (part of `make smoke`) lets two copies find each other; with `--server=ws://127.0.0.1:7777` it also plays a daily run and reads the leaderboard.
- Online play on one computer: `cargo run -p tt-server --example lilypad` prints what to set `LILYPAD_SERVER` to for `make play2`. `godot/tests/online_api.gd` (part of `make smoke`) does the same by itself.
- macOS and Windows may ask the player before a game listens on the network or calls out to it. If they decline, joining by address or code still works.
- What the server keeps of weekly runs: `<data>/weekly/<week>.json`, 26 weeks. Everybody's best counts, alone and in a party separately.
- What the server keeps of a daily run: `<data>/daily/<date>.json`, 60 days. The first finished attempt of a player counts, alone or in a party; a player who gives up
  before the end has not finished. A run in which somebody helped and left is a party's. With a newcomer, a veteran of the day plays for the newcomer's entry.
