# Tusk & Tide: design bible

A pixel-art, turn-based deckbuilding roguelike for 1-4 players in seamless drop-in/drop-out co-op.
A dinosaur, a seal and a hyrax climb **the Spine**, a mountain that grows out of the sea, to stop
**the Long Night**: a falling star that has been hanging, half-fallen, over the summit for 66 million years.
Tone: warm, wry, a bit mythic. Hyraxes really are the elephant's small cousins and are insufferable about it.
Humour comes from character, never memes. Everything is original: no names, text or art from other games.

## Pillars
1. **Seamless multiplayer.** Solo and co-op are the same mode. A solo run is a room with one player. Friends join by
   code at any moment, mid-run or mid-combat. Disconnects never lose a seat. Nobody waits long for anybody.
2. **Readable depth.** Every number on screen is the real number. Card text is generated from the data that runs.
3. **Three animals, nine archetypes**, plus cards that care about team-mates.
4. **Lots of stuff**: 220+ cards, 100+ relics, 30+ potions, 55+ enemies, 40+ events, 15 Extinction levels, daily runs, compendium, unlocks.

## Monorepo
| Path | What |
|---|---|
| `crates/core` | Pure deterministic rules engine + RON content. `schema.rs` and `protocol.rs` are the contracts |
| `crates/server` | Authoritative room server (tokio WebSocket): library (embeddable) + `tt-server` binary |
| `crates/client` | gdext GDExtension: networking, embedded solo server, profile, compendium data |
| `godot/` | Godot 4.6 project: scenes + GDScript for presentation only. No rules in GDScript |
| `tools/art`, `tools/audio` | Reproducible asset generators (Python). Outputs are committed under `godot/assets` |

## Core rules
- 3 energy, draw 5, hand max 10. Discard hand at turn end (except Retain). Block expires at the start of owner's turn.
- **All players act simultaneously** in one shared player phase; the server serialises commands. When every living, connected
  player is ready, players' TurnEnd hooks run, then enemies act in order. Un-readying is allowed until then.
- Enemy attacks hit **every living player**; `Who::RandomFoe` etc. for single-target ones. Intent damage is shown per viewer.
- Enemy HP and attack damage grow with the party, fixed when combat starts: for 2 / 3 / 4 players about x2.2 / x3.4 / x4.6 HP and +23% / +46% / +64% damage in act 1,
  x2.2 / x3.8 / x5.2 HP and +23% / +51% / +78% damage after it (big parties start slowly and snowball). Exact numbers in `crates/core/src/tune.rs`. Enemy block-gains scale x(1+0.5 per extra).
- A player at 0 HP is **downed** (out of the fight, hand discarded). If the fight is won they return with 1 HP + 15% max HP.
  If all are downed the run ends. Disconnected players: hidden ready=true, take damage as usual but only half.
- When every hero still standing is away and somebody connected is watching, `Run::tick()` plays one round per call (the server calls it every few seconds),
  so the fight ends one way or the other. With nobody connected at all everything freezes. `Run::holdups()` names the players the party waits for.
- Everyone's Block and Energy are reset before anyone's start-of-turn effects run, so gifts to the party reach every seat.
- Multi-hit attacks land hit by hit: whatever a hit triggers happens before the next one. Energy won outside the player phase is paid out next turn.
- Rewards, shops, events, chests and rest actions are **personal**; every player gets their own. Map path = vote; majority wins,
  tie broken randomly among leaders. Going on from the rewards drops what was not taken. All living-room decisions resolve when every connected player is done.
- **Drop-in**: outside combat a joiner is seated instantly; during combat they enter at the start of the next player turn (enemies do not rescale).
  They get: starter deck, starter relic, gold = party average, one card reward per 2 floors climbed (queued choices), a random relic per 6 floors,
  2 upgrades per act passed, full HP.
- **Leaving** releases the seat; whoever joins a fight that somebody left sits it out (no revival by rejoining); a disconnected seat is kept for the life of the room.
- A question (`ChoiceView`) keeps its options, order and `id` while others act; the `id` changes only with the question. A potion that does not fit asks which one to leave behind.
- Damage order: (base + DamageDealt mods) x percent mods, floor, then target's DamageTaken/percent, then cap, then block, then HP. Min 0.
- Determinism: `Run` owns its RNG streams (map, combat, rewards, events, per-player), serialises completely, same seed + commands = same result.

## Core statuses (ids fixed; content may add more)
`might` (+1 attack damage/stack, can go negative), `hide` (+1 block gained from cards/stack, can go negative), `weary` (deal 25% less, TurnEnd decay),
`exposed` (take 50% more attack damage, TurnEnd decay), `brittle` (gain 25% less block, TurnEnd decay), `venom` (lose HP = stacks at turn start, then -1),
`thorns` (attackers take n), `regen` (heal n at turn end, then -1), `plating` (gain n block at turn end; -1 when attacked for unblocked damage), `ward` (blocks next n debuffs),
`dodge` (negates next n unblocked hits), `stunned` (enemy skips turn, TurnEnd decay), `chill` (at 5 stacks lose them all and become `stunned` 1; for players at 5: lose 1 energy next turn),
`burning` (lose n HP at turn end, halves), `keep_block` (on/off), `next_block`, `next_energy`, `next_draw` (gain at turn start, then clear), `cant_attack`, `intangible` (hits capped at 1).

## Classes
### Dino: Rexa, the Last Rex (80 HP). "Small arms. Big plans."
Archetypes: **Fury** (`fury`: builds up when dealing or losing HP; spenders cash it in), **Apex** (Might scaling, multi-hit bites, heavy costs),
**Hatchery** (cards tagged `egg` with Retain that hatch by `TransformSelf` in-hand after turns, or are cracked by other cards, into powerful hatchlings).
Starter: 5 Bite (`bite`, 6 dmg), 4 Tuck (`tuck`, 5 block), 1 Roar (`roar`). Relic `amber_heart`: heal 6 after combat.
### Seal: Marlow, Knight of the Floe (72 HP). "Honour. Duty. Herring."
Archetypes: **Tides** (exclusive group `tide`: `high_tide` / `low_tide`; shifting between them is rewarded), **Frost** (`chill` -> stun, shatter),
**Shoal** (cards tagged `fish`, 0-cost `herring` tokens; retain, block and balance).
Starter: 4 Flipper Slap (`flipper_slap`), 4 Blubber (`blubber`), 1 Ebb (`ebb`), 1 Flow (`flow`). Relic `old_buoy`.
### Hyrax: Pip, of the Thousand Cousins (70 HP). "Technically, an elephant."
Archetypes: **Colony** (`colony`: cousins that nip a random enemy each turn end; can be sacrificed or huddled for block), **Bask** (`bask`: sun stored turn to turn; 5+ scorches a foe each turn end; spent for burst/energy),
**Venom/Tusk** (many cheap hits, `venom`, discard/draw cycling).
Starter: 4 Nip (`nip`), 4 Scurry (`scurry`), 1 Sentinel Call (`sentinel_call`), 1 Sunpatch (`sunpatch`). Relic `warm_stone`.

## Run structure
Blessing (event act 0, "The Tortoise Who Remembers") -> Act 1 **Fernwild** -> Act 2 **Frostbite Shelf** -> Act 3 **Emberpeak** -> Act 4 **The Long Night** (short: rest, shop, elite, final boss).
Acts 1-3: 15 rows x 7 columns, 6 paths, row 0 combats, row 8 treasure, row 14 rest, then the boss. No elites/rests before row 5; no consecutive elite/rest/shop.
75% of missing HP is healed between acts (60% from Extinction 5). After a boss: boss relic choice of 3 + rare card reward. Floors: combat gold 10-20, elite 25-35, boss 95-105.
First 3 fights of an act are Easy tier. Elites drop a relic. Potion chance 40% +/-10. Card rarity 60/37/3 with pity.
Extinction 1..15, cumulative: 1 more elites; 2 normal enemies +damage; 3 elites +damage; 4 bosses +damage; 5 heal less between acts; 6 start damaged; 7 normal +HP; 8 elites +HP;
9 bosses +HP; 10 start cursed; 11 one less potion slot; 12 fewer upgraded cards; 13 less gold; 14 less max HP; 15 double act-3 boss. Each damage step is +7%, each HP step +5%.

## Enemy roster (ids fixed: art and content both key off these)
**Act 1 Fernwild.** normal: `compy` (tiny green biter, packs), `spitter` (dilophosaur, frill, venom), `mossback` (mossy turtle), `fern_stalker` (camouflaged raptor), `bog_slug` (giant slug), `spore_puff` (walking mushroom),
`dragonfly` (giant meganeura), `thornling` (bramble critter), `egg_thief` (oviraptor with sack, steals gold & flees), `mud_crab`, `lost_cub` (bear-dog cub that calls `mother`), `mother_beardog`.
elites: `gorgon_boar` (entelodont hell pig), `twin_raptor_a`, `twin_raptor_b` (Snick & Snack), `amber_golem` (golem of amber w/ mosquito core), `matriarch_moss` (huge mossy ceratopsian).
bosses: `old_crocodile` (Grandfather Mud, sarcosuchus), `terror_bird` (Duchess Phorus), `bramble_king` (Living thicket with skull) .
**Act 2 Frostbite Shelf.** normal: `ice_skua` (bird thief), `frost_urchin`, `leopard_seal` (thug), `krill_swarm`, `narwhal_duelist`, `snow_golem`, `penguin_zealot` + `penguin_deacon` (cult of the Cold Egg), `frozen_mammoth_calf`,
`anglerfish` (lantern lure), `sea_spider`, `pack_wolf` (dire wolf), `ice_wisp`.
elites: `walrus_warlord`, `frost_giant_crab`, `penguin_pope`, `drowned_knight` (seal knight, corrupted).
bosses: `leviathan` (mosasaur Leviathan), `mammoth_queen` (Queen Under Ice), `kraken` + adds `kraken_arm`.
**Act 3 Emberpeak.** normal: `magma_newt`, `ash_vulture`, `obsidian_beetle`, `lava_slime` + `lava_slimelet` (splits), `pachy_monk` (pachycephalosaur monk), `fire_ant_soldier`, `smoke_djinn`, `cinder_bat`, `ankylo_guard`, `flint_shaman`, `basalt_hound`, `molten_mimic` (chest).
elites: `carno_champion`, `obsidian_colossus`, `phoenix_chick`, `ash_witch` (spinosaur witch).
bosses: `tyrant` (The Tyrant, Rexa's lost brother), `volcano_heart`, `pterodactyl_twins_a`, `pterodactyl_twins_b` (Dusk & Dawn).
**Act 4.** elite: `void_hyrax` (Cousin Zero), `star_spawn`; boss: `long_night` (The Long Night, three phases: meteor egg -> cosmic beast -> dying star), adds `star_shard`.

## Art direction
True low-res pixel art, **viewport 640x360** integer-scaled (Godot stretch mode `viewport`, aspect `keep`, scale mode integer when possible), nearest filter, no rotated/scaled pixels at odd ratios.
One master palette, `tools/art/palette.py` (~48 colours, hue-shifted ramps: cool shadows, warm lights). 1px dark (not black) selective outlines, light from top-left, dithering used sparingly.
Sizes: heroes 64x64 frames; normal enemies 48x48 to 72x72, elites 80x80-96x96, bosses 128x112-160x128 (sprite bottom = ground line, facing LEFT for enemies, RIGHT for heroes).
Spritesheets: horizontal strips, `idle` (4 frames, 160ms), `attack` (3), `hurt` (1), `cast` (2 heroes only), described by `assets/sprites/sprites.json` `{id:{w,h,anims:{idle:{row,frames,fps}}}}`; one row per anim.
Cards are 78x108 in-game frames per pool+kind+rarity with 66x40 art window; relic/potion/status icons 16x16 (status 12x12), map icons 16x16, backgrounds 640x360 (each act: combat bg, boss bg; plus map parchment, title, shop, rest, event frames, treasure).
### Art vocabulary (CardDef.art)
`motif`: claw, bite, tail, stomp, roar, skull, horn, egg, cracked_egg, hatchling, feather, wing, leaf, fern, bone, heart, shield, scale, spike, flipper, fish, herring, wave, whirlpool, bubble, ice_shard, snowflake, iceberg, anchor, bell,
trident, helmet, shell, pearl, moon, sun, sunbeam, star, meteor, hyrax, hyrax_group, tusk, tooth, burrow, rock, boulder, eye, paw, drop, venom_drop, skull_drop, flame, lava, ash, smoke, bolt, spiral, arrow_up, arrow_down, cards, scroll, crown, potion, berry, meal, bed, chain, net, banner, hands, footprints, amber, mushroom, whistle, drum, mirror, hourglass, sword, lantern, ptero, beak, crest, goggles, spoon, button, compass, cloud, kite, whirlwind, nest, map.
`bg`: jungle, swamp, cave, ice, sea, deep, beach, sky, sunset, night, volcano, plain, dawn, void, marsh, trench, dunes.
`fx`: none, slash, triple_slash, impact, sparkle, glow, speed, swirl, drip, embers, snow, rings, cracks, shadow.
Relic/potion/status `icon` = free text description; tools/art hand-draws each.
### Asset paths (keyed by id; client loads by convention, falls back to `missing.png`)
`godot/assets/cards/{card_id}.png` (66x40) · `cards/frames/{pool}_{kind}.png`, `cards/frames/gem_{rarity}.png`, `cards/frames/back.png`, `cards/frames/energy.png` · `relics/{id}.png` · `potions/{id}.png` · `statuses/{id}.png` ·
`intents/{attack,...snake_case Intent}.png` · `sprites/{id}.png` · `map/{node_kind}.png` · `bg/{act1,act1_boss,...,act4_boss,title,map,shop,rest,treasure,victory,defeat,event}.png` ·
`events/{event_id}.png` (240x135) · `ui/*.png` (9-patch panels, buttons, cursors, bars) · `fonts/` · `audio/music/{id}.ogg` · `audio/sfx/{id}.ogg` · `audio/voice/`

## Audio ids
music: title, map, act1, act2, act3, act4, elite, boss, final_boss, shop_rest (loops), stings: victory, defeat.
sfx: card_draw, card_play, card_hover, card_discard, card_exhaust, shuffle, hit_light, hit_heavy, hit_blocked, block_gain, block_break, buff, debuff, heal, venom, chill, burn, stun, energy, turn_start, turn_end, enemy_die, boss_die, coin, buy, potion, relic, chest, upgrade,
ui_click, ui_hover, ui_back, ui_error, map_move, vote, player_join, player_leave, emote, ping, roar_dino, bark_seal, bark_hyrax, egg_crack, splash, footsteps, campfire, thunder, summon, reward.

## Player-facing writing
Plain, short, active. Title Case for names. Rules terms capitalised. Never explain a joke.
