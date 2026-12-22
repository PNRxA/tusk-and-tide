# Expansion 1: "Not Technically a Dinosaur"

Contract for the second wave of content. `DESIGN.md` still holds for everything not mentioned; fold this in there when done.

## Fourth hero
Class `Ptero` (wire `"Ptero"`, sprite/pool id `ptero`): **Kite, Not Technically a Dinosaur** (62 HP). "Pterosaur. It's a whole different branch. There's a chart."
A lanky, vain, sharp-eyed young pterosaur with an oversized crest, aviator scarf and a satchel of stolen shiny things. Colours: magenta/plum with cream belly; card frames plum + brass.
Low HP, high tempo. Archetypes:
- **Altitude** (`altitude`, stacking, max 10): climb by playing Skills; each stack gives +1 Block from cards; being hit for unblocked damage loses 2. **Dive** cards (tag `dive`) spend all Altitude for burst.
- **Gale**: draws, discards and card flow. `gust` (n: next n cards you draw cost 1 less this turn); attacks that scale with cards drawn or discarded this turn.
- **Magpie** (tag `shiny`): 0-cost Exhaust trinkets `shiny_button`, `shiny_spoon`, `shiny_tooth`, `shiny_compass`, each with a small different effect; payoffs for playing, holding or giving them to team-mates.
Starter deck (10): 4 `peck`, 4 `tuck_wings`, 1 `updraft` (climb), 1 `swoop` (dive). Relic `brass_goggles`.
~62 cards, 4 potions, 7 relics, own statuses. Rest action: like Seal/Hyrax (`Dig`).

## Act variants
On entering acts 1-3 the seed picks one of two **regions** (each act 50/50, from the map RNG stream; both must be reachable). Region ids and names:
| Act | Original | New region |
|---|---|---|
| 1 | `fernwild` Fernwild | `saltmarsh` **The Saltmarsh**: tide flats, mangroves, wrecks, low grey-gold light |
| 2 | `frostbite` Frostbite Shelf | `trench` **The Sunless Trench**: deep sea floor, bioluminescence, vents, a drowned city of seals |
| 3 | `emberpeak` Emberpeak | `boneyard` **The Boneyard**: white desert, giant fossils that will not stay still, sandstorms, gold dusk |
Background files: `{region}.png`, `{region}_boss.png` for new regions (originals keep `act1.png`...). Music ids: `saltmarsh`, `trench`, `boneyard`. `GameView.region` tells the client. Encounters and events gain `region: Option<String>` (None on existing encounters of acts 1-3 = the original region; events None = both).
Each new region: 10 normal enemies, 3 elites, 2 bosses, >=5 Easy + >=10 Normal + >=3 Elite encounters, 5 events. Same difficulty baseline as its sibling.

### Roster (ids fixed)
**saltmarsh** normal: `mudskipper` (hopping, cocky), `hermit_hoarder` (hermit crab in a treasure chest), `marsh_heron` (stilt-legged, patient, one huge stab), `barnacle_cluster`, `gull_gang` (three gulls stealing cards), `eel_coil` (electric), `reed_wraith`, `trilobite_troop`, `drift_jelly`, `salt_crab`.
elites: `wreck_mimic` (a shipwreck with teeth), `spinosaur_fisher` (with a net), `tide_witch` (otter-like early whale, Ambulocetus sorceress).
bosses: `the_undertow` (a living whirlpool with a face), `admiral_archelon` (giant turtle carrying a ruined fort).
**trench** normal: `gulper`, `vent_crab`, `lamp_squid`, `ghost_ray`, `ammonite_knight`, `sea_lily_choir` (singing crinoids), `drowned_page` (little drowned seal servant), `isopod_roller`, `bone_worm`, `glass_shrimp`.
elites: `dunkleosteus` (armoured fish), `choir_mistress` (grand crinoid), `the_hoarfrost_bell` (a haunted diving bell).
bosses: `king_of_the_deep` (the drowned seal king, Marlow's grandfather), `the_pale_shark` (megalodon ghost).
**boneyard** normal: `sand_viper`, `fossil_raptor` (reassembles once), `bone_beetle`, `dust_devil`, `oviraptor_nomad` (trader-raider), `tar_thing`, `sun_scorpion`, `skull_tortoise`, `vulture_cleric`, `cactus_ancient`.
elites: `fossil_triceratops`, `the_paleontologist` (a sandstorm-robed hyrax who digs up things and fights with them), `amber_scarab`.
bosses: `the_skeleton_crew_a` + `the_skeleton_crew_b` (two fossils that share bones), `sandstone_titan` (sauropod mountain that wakes).

## Unlocks
Each class has a **Bond** level 0-5, earned from run score (thresholds in tt-core `tune.rs`, e.g. 150/400/800/1400/2200 total score). Cards, relics and potions gain `unlock: i32` (default 0): needs that Bond with the picker's class. About 4 cards of each class + 2 neutral things per level are locked; starters, basics and at least 80% of every pool are at 0.
Existing progress counts (profile backfills from run history). `CreateRoom/JoinRoom/QuickPlay/SetClass` carry the player's Bond (`bond: i32`, serde default 5 = everything), trusted like Extinction. Daily runs: everything unlocked for everyone. Personal rewards filter by that player's Bond. `ptero` is playable from the start.
After a run: a Bond bar fills and new items are revealed one by one.

## Daily leaderboard
Online servers keep the best scores of each UTC day's Daily Climb: solo and party boards, top 100, names sanitised, 60 days kept on disk. Messages `GetDaily { date }` -> `Daily { date, solo, party, mine }`. The server records results itself; clients never submit a score. One entry per identity per day: only the FIRST finished attempt counts. The local embedded server does not offer it.

## LAN discovery
"Same network" hosting announces the room by UDP broadcast; the join screen lists games found nearby with a one-click join. Never announces for solo runs not opened to friends.

## Audio (new ids)
music: saltmarsh, trench, boneyard. sfx: ptero_cry, dive, gust, shiny, bond_up, unlock.
