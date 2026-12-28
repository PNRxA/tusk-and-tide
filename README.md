# Tusk & Tide

A pixel-art deckbuilding roguelike for one to four players. A dinosaur, a seal, a hyrax, a pterosaur and
a mammoth climb a mountain that grows out of the sea, to have a word with the star that has been falling on it for sixty-six million years.

![Title screen](docs/screenshots/title.png)

- **Solo and co-op are the same game.** Friends join with a code at any moment, even in the middle of a fight. Leave, lose
  the connection or restart the server: the seat and the run are still there. Everyone plays at the same time.
- **Five climbers, three ways to set out with each.** Rexa bites and hatches eggs, Marlow turns the tides, Pip brings a thousand cousins,
  Kite, who is not technically a dinosaur, gains height and hoards other people's spoons, and Hilda knits, remembers, and starts avalanches.
- **Five ways to climb.** The mountain as it is; one of the **day** and one of the **week**, the same for everybody, with leaderboards; your
  own rules out of 36 in a **Custom** climb; and **Endless**, which begins again at the top and asks a toll every time.
- **Stories.** Every climber has five chapters of their own, told a page at a time over many climbs. Friends vote in councils, keep secrets
  from each other, and find cards that only exist for the two of them.
- **Never quite the same mountain.** Every act takes one of two ways up: the Fernwild or the Saltmarsh, the Frostbite Shelf or the Sunless
  Trench, Emberpeak or the Boneyard, the Long Night or the Hollow Star. Each has its own enemies, meetings, bosses and music.
- **A lot of it.** 400 cards that all upgrade, 148 relics, 42 potions, 87 meetings, 118 enemies, 17 bosses, 15 Extinction levels,
  65 achievements, a compendium and a Journal.
- **Reasons to come back.** Every run deepens your Bond with its climber, which unlocks new cards, relics and potions. Stories bring
  keepsakes, titles and other clothes.
- Mouse, keyboard or gamepad.

| | |
|---|---|
| ![Four players against Grandfather Mud](docs/screenshots/boss-party.png) | ![Kite in the Saltmarsh](docs/screenshots/saltmarsh.png) |
| ![The King of the Deep, in the Sunless Trench](docs/screenshots/king-of-the-deep.png) | ![The Skeleton Crew, in the Boneyard](docs/screenshots/boneyard.png) |
| ![The Long Night](docs/screenshots/long-night.png) | ![The First Morning, in the Hollow Star](docs/screenshots/first-morning.png) |
| ![An avalanche](docs/screenshots/avalanche.png) | ![A chapter of Rexa's story](docs/screenshots/story.png) |
| ![A council](docs/screenshots/council.png) | ![Rules for a Custom climb](docs/screenshots/rules.png) |
| ![The Last Dodo's shop](docs/screenshots/shop.png) | ![Choosing climbers](docs/screenshots/lobby.png) |

Some of these were taken with extra HP or damage for testing, hence the healthy climbers and the large numbers.

## Quick start

You need [Rust](https://rustup.rs) 1.94 or newer and [Godot](https://godotengine.org/download) 4.6 (standard edition) as `godot` on your `PATH`.

```sh
make run        # build the extension and play
make play2      # two copies side by side, to try co-op on one computer
make            # everything else
```

If Godot has another name: `make run GODOT=/path/to/godot`. Solo play needs no server and no network.

### Controls

| | Mouse | Keys | Gamepad |
|---|---|---|---|
| Play a card | Click or drag it, then the target | 1 to 0, arrows to aim, Enter | Left and right, A, aim, A |
| End turn | End Turn | E | Y |
| Potions | Click one | Up | Up |
| Deck, map, piles | Click them | V, M, D, F, X | X, Back, shoulder buttons |
| Chat, emote | Buttons at the top | T, G | |
| Menu | Gear | Esc | Start |

## Playing together

| | Host | Friends |
|---|---|---|
| **Anywhere** | Play Together, Host Game, **With a code**, and send the code to your friends | **Join with Code** |
| **Same network** | Play Together, Host Game, **Same network**. Or open a running solo game from its menu | **Join a Game**: it is in the list of games nearby. If not, choose **Same network** and type the address and code from the host's screen |
| **On a game server** | Everyone enters the same server under Settings. Then Host Game, **Game server** | **Join a Game** with the code, Quick Play or Browse Rooms |

If you leave or the game closes, the title screen offers to rejoin.

Everyone should have the same version. With a code, friends on 1.5.0 or older cannot join a host with a newer one.

**Hide my IP address** is a box when you host with a code and when you join with one. A host who ticks it hides everybody's address from the others, and everybody needs a version after 1.4.0 and the Lilypad server 0.1.5 or newer; a guest who ticks it hides their own from the host. It is slower, as everything goes by way of the online server, which still sees every address.

### Running a server

```sh
make server                        # port 7777, saves in ./data
docker build -t tusk-and-tide-server .
docker run -p 7777:7777 -v tt-data:/data tusk-and-tide-server
```

For the internet, put TLS in front. `deploy/compose.yaml` does it with Caddy on any machine with Docker and a domain, and
`deploy/fly.toml` on Fly.io; both files begin with the commands to run. Players then type the bare name, such as `play.example.com`.
Without TLS they type the address and port, such as `203.0.113.5:7777`. `tt-server --help` lists the limits you can set. Run one
process per address: rooms live in memory and are saved to disk as they are played.

Players can also get in with a code, without a domain or an open port, through a [Lilypad](https://github.com/PNRxA/lilypad) server: set
`LILYPAD_SERVER` to its address and look for the code in the log. It stays the same as long as `lilypad.key` in the data directory does
(or the file named by `LILYPAD_IDENTITY`): include it in backups, and never use it for two servers at once.

## How it is built

| Path | |
|---|---|
| `crates/core` | The rules: deterministic, no I/O. Cards, enemies and events are data in `content/*.ron` |
| `crates/server` | Rooms over WebSocket. Runs alone, or inside the game for solo and LAN |
| `crates/client` | The Godot extension ([godot-rust](https://godot-rust.github.io)): networking, profile, compendium |
| `godot` | Scenes and GDScript. They show the state and send intentions, nothing more |
| `tools` | Generators for the art and the audio |
| `docs` | [Design](docs/DESIGN.md), [interface](docs/UI.md), [client API](docs/CLIENT_API.md) |

```sh
make test       # rules, server and client; whole simulated runs, so a few minutes
make lint       # format, clippy, and whether every id has its art
make smoke      # the extension in headless Godot
make tour       # a robot plays the real interface and takes pictures
make export     # a Linux build in dist/ (needs Godot's export templates)
```

CI builds the server and the game for Linux and Windows on every push to `main`; the builds are attached to the run. macOS is only built for
releases and by a trial run of the Release workflow. The builds are not signed, so Windows and macOS will ask before opening them.

**Releasing:** set the version in `Cargo.toml` and `godot/project.godot` (`scripts/version.sh` checks that they agree), then either
run the workflow "Release" on `main` with `publish` ticked, which makes the tag and the release once everything has been built and tested, or publish a
release with a tag such as `v1.2.0` on GitHub yourself, and the same files are attached to it. Without `publish` it is a trial that publishes nothing.
What the release says goes into `release-notes/v1.2.0.md` beforehand, or into the field `notes`, which wins but takes only one line in the browser
(from a terminal: `gh workflow run release.yml -f publish=true -F notes=@notes.md`). GitHub's list of changes follows below it.
The download for macOS follows by itself when GitHub has had a Mac free for it. If that fails, the rest of the release stays, and "Re-run failed jobs" tries the Mac again.
The downloads come with the address of our Lilypad server, for online play with a code: `ONLINE_SERVER` in `ci.yml`. To use another one,
set the repository variable `LILYPAD_SERVER`. Your own builds have none unless `LILYPAD_SERVER` is set when compiling; set when starting the
game, it goes before the player's setting and the built-in address.

### Art and audio

The pictures are drawn by Python code: `pip install pillow numpy scipy`, then `make art`. Run it after adding a card, relic or enemy.
Sounds come from ElevenLabs through `tools/audio/generate.py`. That costs credits and never gives the same take twice, so the committed
files are the originals; see [tools/audio](tools/audio/README.md).

## Credits and licences

- **Code, writing and art:** no licence has been chosen yet, so for now all rights are reserved.
- **Music and sound effects:** made with [ElevenLabs](https://elevenlabs.io), under its terms. They may be used in this game but not passed on as a
  sound library. Details are in [tools/audio](tools/audio/README.md#licence). Marlow's call is real sea lions,
  [recorded by Felix Blume](https://freesound.org/s/146075) and given to the public domain (CC0).
- **Fonts:** Tiny5, Jersey 10 and Pixelify Sans, under the SIL Open Font License 1.1; the texts are next to the files in
  `godot/assets/fonts`. The latter two are modified and renamed.
- Made with [Godot](https://godotengine.org) (MIT) and [godot-rust](https://github.com/godot-rust/gdext) (MPL 2.0).
