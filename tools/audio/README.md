# Audio

All sounds are built by `generate.py` from `manifest.json` into `godot/assets/audio/{music,sfx,voice,air}/{id}.ogg`.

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

**Credits.** Music costs about 30 credits a second and sound effects about 40, by what the account lost (December 2026).
The script stops before a request that could leave under 2,000 credits (`--floor`). ElevenLabs' own counter lags by
minutes, so the script also keeps a ledger in `raw/ledger.json` and trusts the lower figure.

**Kinds.** `music` and `sfx` as ever. `voice` holds what enemies say: two takes for each family of `godot/scripts/voices.gd`
(`enemy_<family>_a`, `_b`) and a roar for every boss (`roar_<id>`). `air` holds the background sounds: `air_<region>` and
`air_campfire`, loops of 22 seconds that play quietly under the music.

**In Godot.** Every `air` file is a loop, too. Every music file except `victory` and `defeat` is a loop, and its `.import` file sets `loop=true`,
with loop offset 0. Loops are a whole number of bars. The end is already crossfaded into the start.
`campfire` is a one-shot; overlap plays or crossfade it for a bed.

**Fixes in post-processing.** Optional manifest keys, free to change: `seam_lift` (dB) raises a dip just before a loop
point, `highpass` (Hz) removes inaudible rumble from an effect. `"loop": [start, end]` (seconds in the raw take) sets
the loop points by hand where the automatic search is not good enough. `morning_boss` needs it: it swells from a quiet
opening to a huge finish and dissolves back into the opening at the loop point, so its first seconds are much quieter
than its -18 LUFS average.

For `voice` and `air` there are more: `start` (seconds of the raw take to skip), `trim` (dB, where a voice ends), `style` (another
line of `style` in the manifest), and for background sounds `even` (0 to 1, how much slow swells are flattened) and `roll`
(seconds, where in the loop it begins: better in a calm moment than in a wave). Their faint steady tones at multiples of 200 Hz,
which the generator leaves behind, are taken out.

**Levels.** Voices are -17 LUFS, or quieter where their peak would go over -3 dB. Background sounds are -24 LUFS. Music is -18 LUFS. Every effect peaks at -3 dB, tiny ones included, so turn `ui_hover`, `card_hover` and
`footsteps` well down in the mix.

**The motif** is D F# A G A (D F A G A in minor). All music prompts ask for it, and the synthesised `player_join` plays it.
The checks are numeric (length, level, clipping, silence, seam). They cannot say whether a sound is any good: listen.

### Longer pieces

The map and the eight regions have a `long` entry in the manifest: the loop they had at first is part A, unchanged, and new
parts B and C follow it. `generate.py` does it like this:

1. A is built from `raw/<id>.mp3` as ever and uploaded (`POST /v1/music/upload`).
2. A composition plan for `/v1/music` (`music_v2_5`) keeps all of A, generates B and C as whole beats of A's own tempo, and ends
   with the first 8 beats of A. So the generator hears both sides and leads back. The answer is cached as `raw/<id>_long.mp3`.
3. What it keeps comes back re-encoded, a few milliseconds off, so the script finds A's end and A's return in the take by their
   onsets. A itself then stays the old sound; B and C are cut in between. Both crossfades (0.2 s) lie where the take plays A
   too, so they are between two copies of the same bar. The second one is at the head of the file.
4. `levels` (`[[second, dB], ...]`) takes a louder part down. `hold` (seconds) lets A go on into its own beginning where B starts with
   a hole; only `saltmarsh` needs it.

`--reroll` of such a piece pays for new B and C only. `"adherence": "low"` gives really new parts, but the piece may leave its key
or stop; `"high"` mostly says A again. Look at tempo, key and levels of a take before keeping it.

| Id | A (beats) | B from | C from | Whole | B asked for |
|---|---|---|---|---|---|
| `map` | 25.51 s (36) | 25.51 s | 53.85 s | 76.56 s | D major, 84.66 BPM, 4/4; middle section that leaves the home chord: B minor, G major, D major, A major, one chord every bar; clearly different melody from the opening theme; the marimba takes a new wandering melody that answers the first one; pizzicato strings; soft chiptune arpeggio; wood flute held notes; curious, light, unhurried; plenty of space |
| `act1` | 38.58 s (72) | 38.58 s | 64.30 s | 90.00 s | D minor with dorian colour, 112 BPM, 4/4; marimba ostinato goes on, new wood flute counter-melody, playful and winding; hand drums and shakers; upright bass; small square-wave lead accents; adventurous |
| `act2` | 38.40 s (64) | 38.40 s | 62.40 s | 86.40 s | D minor, 100 BPM, 4/4; middle section that leaves the home chord: B flat major, F major, G minor, A major, one chord every two bars; clearly different melody from the opening theme; a new slow cello melody under the glassy bells; celesta; low humming choir pad; triangle-wave bass; brushed frosty percussion; cold, beautiful, quietly tense |
| `act3` | 41.90 s (88) | 41.90 s | 64.75 s | 87.60 s | D phrygian, 126 BPM, 4/4; middle section that leaves the home chord: G minor, E flat major, D, one chord every two bars, bass follows the chords; clearly different melody from the opening theme; distorted chiptune square bass riff varied, new menacing low brass melody; taiko drums; frantic marimba; hot, dangerous, propulsive |
| `act4` | 36.92 s (64) | 36.92 s | 64.61 s | 92.29 s | D minor, 104 BPM, 4/4; middle section that leaves the home chord: B flat major, F major, C major, G minor, one chord every two bars, organ and bass follow the chords; clearly different melody from the opening theme; new solemn pipe organ progression, slow and huge; fast glittering chiptune arpeggios; deep synth bass; distant timpani; vast, eerie, resolute |
| `saltmarsh` | 39.15 s (60) | 39.15 s | 65.25 s | 91.32 s | D minor with dorian colour, 92 BPM, 4/4; middle section that leaves the home chord: F major, C major, G major, D minor, one chord every bar; clearly different melody from the opening theme; plucked bouzouki takes a new sly melody, wheezy concertina holds chords; pizzicato strings rolling like a slow tide; upright bass; soft frame drum and shaker; salty, wistful |
| `trench` | 36.80 s (54) | 36.80 s | 59.97 s | 87.24 s | D minor, 88 BPM, 4/4; middle section that leaves the home chord: B flat major, G minor, C minor, D minor, one chord every two bars; clearly different melody from the opening theme; the same steady groove, deep bells play a new slow answering phrase; warm triangle-wave bass and muted low drum; sonar-like echoing plucks in eighth notes; soft bubbling percussion; low choir pads; dark, mysterious, glowing |
| `boneyard` | 35.54 s (64) | 35.54 s | 62.20 s | 88.80 s | D minor with phrygian colour, 108 BPM, 4/4; middle section that leaves the home chord: G minor, E flat major, C minor, D, one chord every two bars, bass follows the chords; clearly different melody from the opening theme; dusty twanging acoustic guitar takes a new swaggering melody; dry bone rattles, woodblocks and frame drum groove; upright bass; gritty square-wave accents; parched, haunted, wry |
| `hollow_star` | 35.99 s (48) | 35.99 s | 65.98 s | 90.00 s | D lydian drifting to B minor, 80 BPM, 4/4; middle section that leaves the home chord: G major, E minor, B minor, A major, one chord every two bars; clearly different melody from the opening theme; glass harmonica sings a new slow melody of wonder; bowed glass; slow choir pads; soft pulsing triangle-wave bass and gentle heartbeat drum; slow glittering chiptune arpeggio; vast, luminous, weightless |

### Several takes of an effect

`<id>_2` and `<id>_3` are ordinary effects with `"like": "<id>"`: they are brought to the loudness of the first one. The game picks
one at random, never the same twice running; code only ever names `<id>`. To add one, give it the next number.

## Licence

Made with ElevenLabs on a paid plan, apart from the `synth` sounds, which this repository's own code makes. The first
takes were made on Starter; the account is on **Creator** now. Terms read on 2026-12-22; a summary, not legal advice.

**Music** ([Music Terms](https://elevenlabs.io/music-terms), last updated 9 October 2026)
- Creator allows "all online and offline commercial use", except film, TV, radio and "Studio Games". No attribution is
  required. Streaming distribution of the music is permitted, which it is not on Starter.
- An **Indie Game** is not a Studio Game: under $500,000 revenue since first release, all versions and DLC together, and
  made or published by an entity with under $1,000,000 from all games in its last financial year (net of store fees and
  refunds, affiliates included). A game that outgrows this has 60 days to get a plan that covers Studio Games; in the
  table only the full Enterprise Music plan does. Copies distributed before then may keep the music.
- Creator is "For Individual Use Only". Companies need Scale, Business or Enterprise, depending on their size.
- After an upgrade, output already in the account falls under the new plan. After a downgrade or cancellation, output
  keeps the plan that was in effect when it was made.
- Output may not be put into a "Music Library": any collection made available to others to use, license, download or put
  into their own content, paid or not.
- Prompts may not name artists, songwriters, songs, albums, publishers or labels, or quote lyrics.

**Sound effects** ([ElevenCreative Terms](https://elevenlabs.io/creative-terms), Exhibit 4, last updated 18 December 2026,
on top of the general [terms of service](https://elevenlabs.io/terms-of-use), last updated 9 October 2026)
- May be used, changed and distributed inside games, and commercially on a plan that allows commercial use; paid plans
  do. The exhibit has no revenue limit and no Studio Game rule.
- Only combined with other material: not sold, licensed or distributed on their own, as isolated files or samples, or as
  part of a sound library.

**So do not put the music or the sound effects under the open-source licence of the code**: they are here as part of this
game only.

**Unclear**
- Whether `.ogg` files lying openly in a public repository count as a "Music Library" or as "isolated audio files". The
  terms do not mention source repositories. Ask ElevenLabs, or keep the audio out of a public repository.
- Whether "Individual Use Only" fits several people making the game together, or a sole trader. It is not defined there.
- Whether takes made through the API count as "output in your account" for the upgrade rule. Starter and Creator have the
  same rights for use in a game, so this matters only for streaming the Starter-era music.

## Prompts

Added to every music prompt: “Chiptune-tinged orchestral folk, clean retro video game mix. Instrumental, no lead vocals, no lyrics.”

Added to every effect prompt: “close, dry, retro fantasy video game sound effect, no music, no speech”

Added to voices: “cute stylised cartoon creature voice, close, dry, retro fantasy video game sound effect, starts at once, no music, no speech”, or for those marked * “stylised game creature sound, close, dry, retro fantasy video game sound effect, no music, no speech”. The voices of the first round (the first 19 below) had “, no dog, no goose” after that in
part, which did more harm than good.

Added to background sounds: “background ambience for a retro fantasy video game, constant even level, calm, no music, no melody, no voices, no sudden loud events”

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
| `shop` | 76 | Music for a cheeky travelling merchant's stall. D major, 112 BPM, 4/4, bouncy swing. Plucky pizzicato strings and staccato bassoon trade a sly little tune around the motif D-F#-A-G-A, bright mandolin off-beats, xylophone, small square-wave lead with grace notes, light triangle-wave bass, finger snaps and tambourine. Mischievous, charming, haggling, good-humoured. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `event` | 76 | Music for a curious chance meeting on a mountain path, to read a short story by. D dorian, 76 BPM, 4/4. Soft harp and celesta arpeggio, low clarinet hinting at the motif D-F-A-G-A, muted pizzicato strings, a quiet warm chiptune pad, light triangle-wave bass, now and then a small wooden chime. Curious, a little mysterious, calm, sparse, lots of air, nothing startling. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `treasure` | 46 | Music for opening a treasure chest in a hidden cave. D lydian, 92 BPM, 4/4. Twinkling glockenspiel and harp arpeggios, warm soft strings, wood flute gently singing the motif D-F#-A-G-A, sparkling chiptune arpeggio, soft triangle-wave bass. Wonder, warm golden glow, delighted, light. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `victory` | 10 | Short victory fanfare sting for a pixel art fantasy adventure game. Chiptune-tinged orchestral folk in D major, 100 BPM: wood flute and square-wave lead play a rising five-note motif D-F#-A-G-A, answered by warm brass, marimba and hand drums, ending on one bright held final chord. Triumphant, warm, a little wry. |
| `defeat` | 10 | Short defeat sting for a pixel art fantasy adventure game. D minor, 66 BPM: lone wood flute plays the motif D-F-A-G-A falling and slowing, over low strings, one soft bell and a fading triangle-wave bass, ending on a quiet held chord. Sad, gentle, dignified, a little wry. |
| `hollow_star` | 44 | Card battle music inside a hollow fallen star, a cathedral of cooled light and floating stones. D lydian drifting to B minor, 80 BPM, 4/4. Glass harmonica and bowed glass, slow wordless choir pads, crystal bells playing the motif D-F#-A-G-A, a soft pulsing triangle-wave bass and gentle heartbeat drum, slow glittering chiptune arpeggio. Awe and wonder, vast, luminous, weightless, never menacing. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `morning_boss` | 46 | Final boss battle music against a huge gentle bird of dawn that does not know its strength. D major, 120 BPM, 4/4. Opens tender but moving, with harp, felt piano, wood flute on the motif D-F#-A-G-A and a light hand drum pulse; strings and a square-wave lead join; then it becomes huge, with full orchestra, soaring horns on the motif, taiko, wordless choir and bright chiptune arpeggios; in the last four bars it settles back to the tender opening texture so the piece repeats. Hopeful, radiant, brave, moving, never dark. Seamless game loop: starts at once, constant tempo, no final chord, no fade. |
| `endless` | 44 | Card battle music for an endless climb that goes round again and again. D dorian, 116 BPM, 4/4. Interlocking marimba ostinato over tribal percussion: log drums, djembe, low toms, shakers and wooden claps; plucked upright bass, wood flute fragments of the motif D-F-A-G-A, small square-wave accents. Driving, patient, hypnotic, determined. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `journal` | 42 | Very quiet solo kalimba with a little soft felt piano, for reading an old journal by candlelight. D major, 66 BPM, 4/4. Slow, sparse, simple melody around the motif D-F#-A-G-A over a gentle constant rocking accompaniment. Only kalimba and felt piano: no drums, no strings, no other instruments. Intimate, tender, close, unhurried. Seamless game loop: begins at once, the same quiet level throughout, no intro, no build-up, no ending, no fade. |
| `ending` | 44 | Ending music of a pixel art adventure, the morning after the long climb, coming home. The hopeful main theme heard again, slower and warmer. D major, 84 BPM, 4/4. Wood flute sings the motif D-F#-A-G-A, a soft square-wave lead answers, over warm strings, plucked folk guitar, marimba, soft horns and light hand drums. Warm, grateful, full circle, a little wry. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `boss_fernwild` | 50 | Boss battle music in a prehistoric fern jungle, against an ancient crocodile, a haughty terror bird and a king of brambles. D minor with dorian colour, 144 BPM, 4/4. Pounding log drums and djembe, fast interlocking marimba and kalimba ostinato, growling bassoon and low clarinet riff, overblown wood flute and a square-wave lead trading the motif D-F-A-G-A, plucked upright bass. Whole band plays from the first second at full energy. Wild, bounding, cheeky, dangerous. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `boss_frostbite` | 48 | Boss battle music on a frozen sea shelf at night, against a leviathan, a mammoth queen and a kraken under the ice. D minor, 132 BPM, 4/4. Racing icy celesta and glass bell arpeggios, driving cello and viola tremolo ostinato, huge slow low horns calling the motif D-F-A-G-A, sleigh bells, deep frame drums and cracking icy percussion, triangle-wave bass. Majestic, freezing, urgent, sorrowful. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `boss_emberpeak` | 48 | Boss battle music in the crater of an erupting volcano, against a tyrannosaur king and the volcano's living heart. D phrygian, 160 BPM, 4/4. Thundering taiko, ringing anvil hits, distorted square-wave bass riff in relentless sixteenth notes, snarling trombones and tuba, trumpets blaring the motif D-F-A-G-A, frantic chiptune arpeggios. Furious, blazing, crushing, unstoppable. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `boss_saltmarsh` | 48 | Boss battle music in a stormy tidal saltmarsh of shipwrecks, against a giant turtle admiral with a fort on its back and a smiling undertow. D minor with dorian colour, fast 6/8 sea shanty stomp, 126 dotted-quarter BPM. Pumping concertina and scraping folk fiddle play the motif D-F-A-G-A, strummed bouzouki, military snare drum and foot stomps, bosun's tin whistle, upright bass, small square-wave lead accents. Swashbuckling, sly, storm-tossed, urgent. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `boss_trench` | 48 | Boss battle music on a sunless deep sea floor by a drowned city, against a ghostly giant shark and an old drowned king. D minor, 120 BPM, 4/4. Throbbing triangle-wave sub bass pulse in constant eighth notes like a hunting heartbeat, deep timpani and muffled tribal toms, sonar pings, echoing electric-piano and chiptune arpeggios, large bronze bells and low contrabassoon playing the motif D-F-A-G-A, low wordless choir pads. Full rhythm section throughout. Crushing, hunted, luminous, tragic. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |
| `boss_boneyard` | 48 | Boss battle music in a white desert of walking fossils at dusk, against a pirate skeleton crew and a sandstone titan. D phrygian dominant colour, 152 BPM, 4/4 gallop. Rattling bone xylophone in fast runs, castanets, clapping and frame drums, furiously strummed dusty acoustic guitar, twanging baritone guitar bass, lone mariachi-like trumpet and breathy bone flute trading the motif D-F-A-G-A, gritty square-wave accents. Swaggering, macabre, sun-scorched, high-noon showdown. Seamless game loop: full arrangement from the very first beat, steady tempo and energy, no intro, no ending, no fade. |

### sfx

| Id | Seconds asked | Prompt |
|---|---|---|
| `card_draw` | 0.5 | Single playing card drawn from a deck, quick papery slide |
| `card_draw_2` | 0.5 | One playing card slid off a deck, quick papery flick |
| `card_draw_3` | 0.5 | Single card pulled from a deck, short dry paper slide |
| `card_play` | 0.6 | Playing card snapped down onto a wooden table with a soft magical whoosh |
| `card_play_2` | 0.6 | Playing card slapped onto a wooden table with a tiny magical whoosh |
| `card_play_3` | 0.6 | Card snapped down on wood, crisp, with a soft airy sparkle |
| `card_hover` |  | Synthesised in `generate.py`, no API |
| `card_discard` | 0.6 | Playing card flicked away onto a pile, papery swish |
| `card_discard_2` | 0.6 | Playing card tossed onto a pile, soft papery swish |
| `card_discard_3` | 0.6 | One card flicked aside, light paper flutter |
| `card_exhaust` | 1 | Paper card burning up into ash, quick fizzle and crackle |
| `shuffle` | 1 | Deck of cards riffle shuffled quickly |
| `shuffle_2` | 1 | Pack of cards shuffled quickly by hand, papery riffle |
| `shuffle_3` | 1 | Quick riffle and bridge of a deck of cards |
| `hit_light` | 0.5 | Light claw swipe and small impact, quick thwack |
| `hit_light_2` | 0.5 | Light claw slash and small impact, quick smack |
| `hit_light_3` | 0.5 | Small quick claw strike on hide, light thwack |
| `hit_heavy` | 0.8 | Heavy beast bite and body slam impact, deep punchy thud |
| `hit_heavy_2` | 0.8 | Heavy beast body slam impact, punchy meaty thud with crunch and snap |
| `hit_heavy_3` | 0.8 | Heavy tail whack on hide and armour, loud meaty smack with crunch |
| `hit_blocked` | 0.6 | Attack blocked by a sturdy wooden and bone shield, dull clack |
| `hit_blocked_2` | 0.6 | Blow stopped by a thick wooden and bone shield, dull knock |
| `hit_blocked_3` | 0.6 | Strike glancing off a bone shield, dry clack |
| `block_gain` | 0.7 | Raising a protective shield, solid leathery thump with a short shimmer |
| `block_gain_2` | 0.7 | Leather and wood shield raised and braced, solid thump, creak of leather, short shimmer |
| `block_gain_3` | 0.7 | Hide shield slapped into place, leathery thump, short bright shimmer |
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
| `enemy_die_2` | 1 | Small monster collapses into dust, soft crumbling thump and airy poof, no voice |
| `enemy_die_3` | 1 | Little monster bursting into a puff of dust and falling pebbles |
| `boss_die` | 2.5 | Giant monster collapses, long dying groan, crashing earth-shaking fall and settling rubble |
| `coin` | 0.6 | A few gold coins clinking |
| `coin_2` | 0.6 | Two or three gold coins clinking together |
| `coin_3` | 0.6 | A few coins dropped into a purse, bright clink |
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
| `map_move_2` | 0.8 | Wooden marker set down on a parchment map, soft thump and paper rustle |
| `map_move_3` | 0.8 | Travel marker stamped on a parchment map, paper rustle, then soft thump |
| `vote` |  | Synthesised in `generate.py`, no API |
| `player_join` |  | Synthesised in `generate.py`, no API |
| `player_leave` |  | Synthesised in `generate.py`, no API |
| `emote` |  | Synthesised in `generate.py`, no API |
| `ping` |  | Synthesised in `generate.py`, no API |
| `roar_dino` | 1.5 | Small tyrannosaur roar, throaty and proud, slightly comic |
| `bark_seal` |  | Real sea lions, cut from [a recording by Felix Blume](https://freesound.org/s/146075) (CC0), see `recordings/` |
| `bark_hyrax` | 1 | Rock hyrax sharp squeaky warning bark, small furry animal |
| `egg_crack` | 0.7 | Large egg cracking open, shell splitting |
| `splash` | 0.9 | Water splash, wave slap |
| `footsteps` | 1.5 | Four brisk footsteps walking on gravel, evenly spaced, step step step step |
| `footsteps_2` | 1.5 | Boots walking on gravel, four separate short crunchy steps at a brisk even pace, step, step, step, step |
| `footsteps_3` | 1.5 | Someone walks four steps on a gravel path at a brisk even pace, each step clearly heard |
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
| `mammoth_trumpet` | 1.6 | Woolly mammoth trumpeting, big, warm and slightly shy, brassy elephant call |
| `stomp` | 0.9 | Huge mammoth foot stomps the ground once, deep heavy thud with a little gravel |
| `rumble_break` | 2 | Avalanche breaks loose, sharp crack of rock and ice, then a crashing roar of boulders |
| `knit` | 0.9 | Two wooden knitting needles clicking quickly together, soft woolly rustle |
| `remember` | 1.5 | Soft low brass bell struck once, then a warm hazy shimmer swells and fades like a memory returning |
| `duo` | 1.4 | Two friends join forces, two marimba notes one after the other in warm harmony, then a ringing bright 8-bit chime chord |
| `council_vote` | 0.6 | Small smooth stone dropped into a wooden bowl, single clear clack |
| `council_reveal` | 1.5 | Stones tumble out onto a wooden table, quick drum tap, then one bright revealing chime |
| `toll` | 3 | One toll of a huge deep old church bell, very low pitch, solemn, long resonant ring |
| `page_turn` | 0.7 | Single page of a thick old book turned, crisp papery rustle |
| `chapter_done` | 1.8 | Story chapter finished, gentle kalimba and wooden flute phrase resolving to a warm soft final chime |

### voice

| Id | Seconds asked | Prompt |
|---|---|---|
| `enemy_raptor_a` | 1.0 | Small feathered raptor dinosaur, quick rising throaty chirrup then a raspy little snarl, cheeky |
| `enemy_raptor_b` | 1.0 | Little raptor dinosaur, two fast trilled clicking chirps and a sharp hiss, sneaky and eager |
| `enemy_bird_a` | 1.0 | Old vulture, one long raspy hissing croak, dry gravelly throat, indignant |
| `enemy_bird_b` | 1.1 | Red-tailed hawk style screech, hoarse, falling in pitch, a little too dramatic * |
| `enemy_bug_a` | 0.9 | Beetle mandibles clicking rapidly, dry insect stridulation rasp, short low buzz of wing cases * |
| `enemy_bug_b` | 1.1 | Swarm of tiny bugs all chattering at once, high squeaky clicking burst, excited |
| `enemy_crab_a` | 0.8 | Crab claws snapping shut twice, sharp hollow shell clack clack, then wet bubbles popping |
| `enemy_crab_b` | 1.0 | Rapid bubbly popping from a crab's mouth, legs skittering on shell, ending in one hard claw snap |
| `enemy_fish_a` | 1.0 | Giant fish gulps underwater, one deep wet swallow, big jaws clomp, three large low bubbles * |
| `enemy_fish_b` | 1.1 | Young shark monster, jaws snap shut with a watery whoosh and a goofy burbling grunt |
| `enemy_golem_a` | 1.3 | Rock golem, heavy boulders grinding slowly with a very deep sleepy bass groan, gravel falling |
| `enemy_golem_b` | 1.2 | Stone golem wakes up, boulders scrape together into a short rumbling hum-like grunt, surprised |
| `enemy_skeleton_a` | 1.0 | Comic skeleton, quick rattle of hollow bones and teeth chattering like a xylophone |
| `enemy_skeleton_b` | 1.1 | Skeleton jaw snaps open and shut, dry bones clatter and settle, wooden hollow rattle with a dusty breath of air * |
| `enemy_ghost_a` | 1.3 | Small playful ghost, airy wobbling whistle-like moan that slides up, breathy and shy |
| `enemy_ghost_b` | 1.3 | Wind spirit, hollow whispering whoosh with a spooky theremin-like wail sliding down, mischievous |
| `roar_tyrant` | 2.4 | Enormous tyrannosaur king, very deep low-pitched bass roar with long rumbling chest growl, huge size, proud and epic |
| `roar_leviathan` | 2.4 | Colossal sea leviathan call from the deep, huge resonant whale-like moan rising into a watery roar, majestic |
| `roar_sandstone_titan` | 2.4 | Gigantic sandstone titan awakens, mountain of rock grinding and cracking into a deep thunderous stone bellow |
| `enemy_saurian_a` | 1.4 | Huge plant-eating dinosaur, one very deep gravelly throat rumble, slow vocal fry like a giant frog, chest vibration * |
| `enemy_saurian_b` | 1.3 | Huge ancient reptile, deep rolling crocodile bellow with a rough hissing breath at the end |
| `enemy_furry_a` | 1.0 | Small round furry animal, short raspy growl that rises into a squeaky cross chitter |
| `enemy_furry_b` | 1.2 | Angry badger, one continuous low snuffling raspy growl through the nose, rolling and grumpy, then a short puff of breath * |
| `enemy_plant_a` | 1.1 | Bramble monster stirs, dry leaves rustle, twigs creak and a woody stem bends with a groan * |
| `enemy_plant_b` | 1.0 | Carnivorous plant pod snaps, leafy rustle, wet pop and a puff of spores * |
| `enemy_witch_a` | 1.2 | Old sea witch, one low wheezy amused cackle without words, theatrical |
| `enemy_witch_b` | 1.1 | Mysterious robed sorcerer, short breathy humming mutter without words, sly |
| `enemy_slug_a` | 1.2 | Giant slug, slow wet squelch and a lazy bubbling sticky slurp * |
| `enemy_slug_b` | 1.1 | Slime blob wobbles, gloopy jelly bounce with a low sleepy blub * |
| `enemy_squid_a` | 1.1 | Squid monster, slippery suckers popping loose one after another and a wet tentacle flop * |
| `enemy_squid_b` | 1.2 | Jellyfish creature, soft watery wobbling warble, floaty and strange |
| `enemy_seal_a` | 1.3 | Huge walrus-like sea beast, low blubbery gargling rumble with a wet snort |
| `enemy_seal_b` | 1.2 | Whale-like sea creature, one smooth low sliding moan ending in a curious upward whoop |
| `enemy_penguin_a` | 0.9 | Small penguin, soft fast rattling purr, dry throaty trill like a rolled r * |
| `enemy_penguin_b` | 1.0 | Young penguin chick, high peeping whistles in quick succession, indignant |
| `enemy_mimic_a` | 1.1 | Wooden treasure chest monster, lid creaks open and snaps shut hard with teeth, coins rattle inside * |
| `enemy_mimic_b` | 1.2 | Living wooden chest, slow hinge creak like a hungry growl, then a wooden chomp * |
| `enemy_snake_a` | 1.1 | Rattlesnake, dry tail rattle then one sharp hiss * |
| `enemy_snake_b` | 1.0 | Fat little newt, wet throaty croaking gurgle and a tiny hiss |
| `roar_old_crocodile` | 2.4 | Giant crocodile bellow, extremely deep infrasonic rumbling growl, water droplets dancing on its back, slow and mighty * |
| `roar_terror_bird` | 2.0 | Giant terror bird, furious piercing raptor screech over a deep guttural rattle, haughty |
| `roar_bramble_king` | 2.4 | King made of thorn bushes awakens, thick branches cracking and creaking into a hollow woody groan, leaves shaking * |
| `roar_mammoth_queen` | 2.5 | Ancient ghostly mammoth queen, long mournful low trumpeting call through ice, deep and echoing, sorrowful and huge |
| `roar_kraken` | 2.4 | Kraken rises, gigantic wet gurgling growl, water pouring off tentacles, deep rumbling and menacing |
| `roar_volcano_heart` | 2.5 | Living volcano heart, deep molten rumble swelling into a fiery bursting blast, rocks cracking * |
| `roar_pterodactyl_twins` | 2.0 | Two giant pterosaurs scream together, one high and one lower, long harsh leathery screeches overlapping, dramatic |
| `roar_the_undertow` | 2.4 | Whirlpool monster, water sucking down in a huge swirling roar with a deep gulping gurgle * |
| `roar_admiral_archelon` | 2.4 | Colossal old sea turtle, slow very deep creaky groan like a wooden ship, ending in a proud gruff bellow |
| `roar_king_of_the_deep` | 2.5 | Ghost king of the sea, enormous deep gargling walrus-like roar echoing underwater, weary and noble |
| `roar_the_pale_shark` | 2.2 | Ghostly giant shark, low rushing water surge rising into a hollow cold growl and one huge jaw snap * |
| `roar_skeleton_crew` | 2.2 | Pirate skeletons rise, big clatter of bones and teeth, hollow dry rattling wheeze and a cutlass scraping * |
| `roar_long_night` | 2.5 | Cosmic star monster, immense dark low drone splitting into a distorted otherworldly howl, vast and cold * |
| `roar_the_first_morning` | 2.5 | Gigantic gentle bird of dawn, long radiant warbling call, warm, resonant and slightly clumsy, majestic |

### air

| Id | Seconds asked | Prompt |
|---|---|---|
| `air_fernwild` | 24 | Prehistoric fern jungle, continuous soft rustle of big leaves in a light breeze, a gentle stream trickling, a few distant small birds and soft frogs |
| `air_frostbite` | 24 | Continuous steady icy wind over a snowfield, soft airy hiss of blowing snow, even strength without gusts, no whistling |
| `air_emberpeak` | 24 | Boiling mud pot, thick bubbles plopping and bursting, steam vent hissing softly, fire embers crackling, close and detailed |
| `air_saltmarsh` | 24 | Continuous gentle water lapping along a marsh shore, soft steady distant surf wash, reeds rustling in a light breeze, even level |
| `air_trench` | 24 | Underwater ambience on the deep sea floor, clear soft streams of bubbles rising past, gentle water movement, low muffled current |
| `air_boneyard` | 24 | Dry desert wind over dunes, soft sand hissing, sparse gentle hollow bone wind chimes clicking far away |
| `air_campfire` | 24 | Cosy small campfire burning steadily, soft flame flutter and regular gentle wood crackle, warm, no crickets, no insects |
| `air_long_night` | 24 | Night breeze over bare rock high on a mountain, continuous airy hushing wind, breathy and even, soft whisper of dust, lonely and vast |
| `air_hollow_star` | 24 | Huge crystal cave, continuous soft airy breeze, delicate tiny glass chimes shimmering randomly and quietly high above, sparkling and spacious |
