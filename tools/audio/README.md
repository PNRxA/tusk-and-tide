# Audio

All sounds are built by `generate.py` from `manifest.json` into `godot/assets/audio/{music,sfx}/{id}.ogg`.

```sh
pip install numpy                                   # also needs ffmpeg with libvorbis
export ELEVENLABS_API_KEY=...                       # not needed where a proxy adds it
python3 tools/audio/generate.py                     # make whatever is missing
python3 tools/audio/generate.py --dry-run           # show the plan and its cost
python3 tools/audio/generate.py --only boss --force # redo post-processing, free if raw/ has the take
python3 tools/audio/generate.py --only boss --reroll # pay for a new take
python3 tools/audio/generate.py --check             # verify the committed files
```

Raw downloads are cached in `raw/`, which is git-ignored. A new take never sounds the same as the old one, so the
committed `.ogg` files are the originals: do not delete them to "rebuild".

**Credits.** Music costs about 30 credits a second and sound effects about 10 (December 2026).
The script stops before a request that could leave under 2,000 credits (`--floor`). ElevenLabs' own counter lags by
minutes, so the script also keeps a ledger in `raw/ledger.json` and trusts the lower figure.

**In Godot.** Every music file except `victory` and `defeat` is a loop, and its `.import` file sets `loop=true`,
with loop offset 0. Loops are a whole number of bars. The end is already crossfaded into the start.
`campfire` is a one-shot; overlap plays or crossfade it for a bed.

**Fixes in post-processing.** Optional manifest keys, free to change: `seam_lift` (dB) raises a dip just before a loop
point, `highpass` (Hz) removes inaudible rumble from an effect.

**Levels.** Music is -18 LUFS. Every effect peaks at -3 dB, tiny ones included, so turn `ui_hover`, `card_hover` and
`footsteps` well down in the mix.

**The motif** is D F# A G A (D F A G A in minor). All music prompts ask for it, and the synthesised `player_join` plays it.
The checks are numeric (length, level, clipping, silence, seam). They cannot say whether a sound is any good: listen.

## Licence

Made with ElevenLabs on a paid Starter plan, apart from the `synth` sounds, which this repository's own code makes.
Checked in December 2026, not legal advice: the [Music Terms](https://elevenlabs.io/music-terms) allow commercial use on
Starter without attribution, but not in a "Studio Game". An Indie Game is exempt: under $500,000 lifetime revenue for the
game, from a developer or publisher with under $1,000,000 a year from games. Past that, a different plan is needed.
Output may not be offered to third parties as a music library, so **do not put the music under the open-source licence
of the code**: it is here as part of this game only. Sound effects fall under the general
[terms of service](https://elevenlabs.io/terms-of-use).

## Prompts

Added to every music prompt: “Chiptune-tinged orchestral folk, clean retro video game mix. Instrumental, no lead vocals, no lyrics.”

Added to every effect prompt: “close, dry, retro fantasy video game sound effect, no music, no speech”

### music

| Id | Seconds asked | Prompt |
|---|---|---|
| `title` | 54 | Main theme of a pixel art adventure about a dinosaur, a seal and a hyrax climbing a mountain that grows out of the sea. D major, 96 BPM, 4/4. Wood flute states the motif D-F#-A-G-A, a soft square-wave lead answers it, over warm strings, plucked folk guitar, marimba and light hand drums. Hopeful, wry, a bit mythic. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `map` | 34 | Map screen music for choosing a path up a mountain. D major, 84 BPM, 4/4. Sparse pizzicato strings, marimba and a soft chiptune arpeggio, wood flute hinting at the motif D-F#-A-G-A. Curious, light, unhurried, plenty of space. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `act1` | 54 | Card battle music in a prehistoric fern jungle. D minor with dorian colour, 112 BPM, 4/4. Marimba ostinato, wood flute melody built on the motif D-F-A-G-A, hand drums, shakers, upright bass, small square-wave lead accents. Playful, adventurous, thoughtful enough to loop for hours. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `act2` | 54 | Card battle music on a moonlit ice shelf. D minor, 100 BPM, 4/4. Glassy bells and celesta play the motif D-F-A-G-A, low wordless humming choir pad, soft cello, triangle-wave bass, brushed frosty percussion. Cold, beautiful, quietly tense. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `act3` | 54 | Card battle music on an erupting volcano. D phrygian, 126 BPM, 4/4. Taiko drums, distorted chiptune square bass riff, low brass, frantic marimba, the motif D-F-A-G-A in horns. Hot, dangerous, propulsive. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `act4` | 46 | Card battle music beneath a falling star frozen over a mountain summit. D minor, 104 BPM, 4/4. Cosmic pipe organ chords, fast glittering chiptune arpeggios, deep synth bass, distant timpani, the motif D-F-A-G-A slow and huge. Vast, eerie, resolute. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `saltmarsh` | 50 | Card battle music on a grey-gold tidal saltmarsh of mangroves and wrecked boats. D minor with dorian colour, 92 BPM, 4/4. Wheezy concertina plays the motif D-F-A-G-A, plucked bouzouki and pizzicato strings roll underneath like a slow tide, upright bass, soft frame drum and shaker, small square-wave lead accents. Salty, sly, wistful, steady enough to loop for hours. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `trench` | 50 | Card battle music on a sunless deep sea floor beside a drowned city. D minor, 88 BPM, 4/4. A steady repeating groove: warm triangle-wave bass and muted low drum, sonar-like echoing plucks in constant eighth notes, soft bubbling percussion, deep bells playing the motif D-F-A-G-A every four bars, low wordless choir pads. All instruments play throughout at the same volume, repeating one eight-bar phrase with small variations, no build-up. Dark, mysterious, glowing. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `boneyard` | 50 | Card battle music in a white desert of giant restless fossils at dusk. D minor with phrygian colour, 108 BPM, 4/4. Dry bone rattles, woodblocks and frame drum groove, breathy bone flute plays the motif D-F-A-G-A, dusty twanging acoustic guitar riff, upright bass, gritty square-wave accents. Parched, swaggering, haunted, wry. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `elite` | 36 | Elite enemy battle music, short and fierce. D minor, 138 BPM, 4/4. Driving hand drums and low toms, staccato strings, gritty square-wave bass, wood flute stabs quoting the motif D-F-A-G-A. Stalking, tense, dangerous. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `boss` | 54 | Boss battle music for a pixel art fantasy game. D minor, 148 BPM, 4/4. Driving taiko and snare, galloping string ostinato, heroic horns and square-wave lead trading the motif D-F-A-G-A, pumping chip bass. Relentless, heroic, high stakes. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `final_boss` | 52 | Final boss battle music against a falling star that ends the age of dinosaurs. D minor, 152 BPM, 4/4. Full orchestra, thunderous taiko, pipe organ, blazing chiptune arpeggios, low wordless choir, the motif D-F-A-G-A as a huge brass theme. Apocalyptic, defiant, epic. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `shop_rest` | 44 | Cosy campfire and shop music. D major, 76 BPM, 3/4 waltz. Fingerpicked nylon guitar, soft accordion, wood flute gently playing the motif D-F#-A-G-A, music box, light triangle-wave bass. Warm, sleepy, safe, a little funny. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `victory` | 10 | Short victory fanfare sting for a pixel art fantasy adventure game. Chiptune-tinged orchestral folk in D major, 100 BPM: wood flute and square-wave lead play a rising five-note motif D-F#-A-G-A, answered by warm brass, marimba and hand drums, ending on one bright held final chord. Triumphant, warm, a little wry. |
| `defeat` | 10 | Short defeat sting for a pixel art fantasy adventure game. D minor, 66 BPM: lone wood flute plays the motif D-F-A-G-A falling and slowing, over low strings, one soft bell and a fading triangle-wave bass, ending on a quiet held chord. Sad, gentle, dignified, a little wry. |

### sfx

| Id | Seconds asked | Prompt |
|---|---|---|
| `card_draw` | 0.5 | Single playing card drawn from a deck, quick papery slide |
| `card_play` | 0.6 | Playing card snapped down onto a wooden table with a soft magical whoosh |
| `card_hover` |  | Synthesised in `generate.py`, no API |
| `card_discard` | 0.6 | Playing card flicked away onto a pile, papery swish |
| `card_exhaust` | 1 | Paper card burning up into ash, quick fizzle and crackle |
| `shuffle` | 1 | Deck of cards riffle shuffled quickly |
| `hit_light` | 0.5 | Light claw swipe and small impact, quick thwack |
| `hit_heavy` | 0.8 | Heavy beast bite and body slam impact, deep punchy thud |
| `hit_blocked` | 0.6 | Attack blocked by a sturdy wooden and bone shield, dull clack |
| `block_gain` | 0.7 | Raising a protective shield, solid leathery thump with a short shimmer |
| `block_break` | 0.8 | Shield of bone and ice shattering |
| `buff` | 0.9 | Power-up, rising warm chime with bright 8-bit sparkle |
| `debuff` | 0.9 | Curse applied, descending wobbly murky 8-bit tone |
| `heal` | 1 | Gentle healing magic, soft bells and warm shimmer |
| `venom` | 0.8 | Venom dripping and bubbling, wet toxic hiss |
| `chill` | 0.9 | Frost magic, ice crystals quickly forming and crackling |
| `burn` | 0.9 | Burst of flame igniting, quick fiery whoosh |
| `stun` | 0.9 | Cartoon dizzy stun, bonk followed by wobbling bell |
| `energy` |  | Synthesised in `generate.py`, no API |
| `turn_start` |  | Synthesised in `generate.py`, no API |
| `turn_end` |  | Synthesised in `generate.py`, no API |
| `enemy_die` | 1 | Small fantasy monster defeated, short grunt and poof of dust |
| `boss_die` | 2.5 | Giant monster collapses, long dying groan, crashing earth-shaking fall and settling rubble |
| `coin` | 0.6 | A few gold coins clinking |
| `buy` | 0.9 | Shop purchase, coins dropped on a wooden counter and a small bell ding |
| `potion` | 1 | Uncorking a small glass bottle and gulping a potion |
| `relic` | 1.5 | Ancient relic discovered, mysterious resonant chime with sparkle |
| `chest` | 1.4 | Old wooden treasure chest creaking open with a magical glint |
| `upgrade` | 1.1 | Blacksmith hammer strikes twice on an anvil, bright magical ring |
| `ui_click` |  | Synthesised in `generate.py`, no API |
| `ui_hover` |  | Synthesised in `generate.py`, no API |
| `ui_back` |  | Synthesised in `generate.py`, no API |
| `ui_error` |  | Synthesised in `generate.py`, no API |
| `map_move` | 0.8 | Travel marker stamped on a parchment map, paper rustle and soft thump |
| `vote` |  | Synthesised in `generate.py`, no API |
| `player_join` |  | Synthesised in `generate.py`, no API |
| `player_leave` |  | Synthesised in `generate.py`, no API |
| `emote` |  | Synthesised in `generate.py`, no API |
| `ping` |  | Synthesised in `generate.py`, no API |
| `roar_dino` | 1.5 | Small tyrannosaur roar, throaty and proud, slightly comic |
| `bark_seal` | 1 | Single sea seal bark, noble and slightly comic, honking |
| `bark_hyrax` | 1 | Rock hyrax sharp squeaky warning bark, small furry animal |
| `egg_crack` | 0.7 | Large egg cracking open, shell splitting |
| `splash` | 0.9 | Water splash, wave slap |
| `footsteps` | 1.5 | Four brisk footsteps walking on gravel, evenly spaced, step step step step |
| `campfire` | 3 | Campfire crackling, wood popping, cosy |
| `thunder` | 2.2 | Thunder crack followed by a rolling rumble |
| `summon` | 1.1 | Creature summoned, swirling magical whoosh ending in a pop |
| `reward` | 1.4 | Reward collected, cheerful short rising jingle of marimba and 8-bit chime |
| `ptero_cry` | 1.2 | Young pterosaur cry, sharp vain screech with a slightly comic crack at the end |
| `dive` | 0.9 | Flying creature dives steeply, fast falling whistling whoosh |
| `gust` | 1.1 | Sudden gust of wind rushing past, airy hissing whoosh, bright and breathy |
| `shiny` | 0.7 | Small shiny metal trinket picked up, bright glinting tinkle |
| `bond_up` | 1.6 | Friendship level up, warm rising marimba and wooden flute flourish ending in a bright 8-bit chime |
| `unlock` | 1.3 | New item unlocked, cheerful rising 8-bit arpeggio chime with a sparkling, ringing last note |
