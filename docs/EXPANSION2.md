# Expansion 2: "Morning"

*Built. This plan is history now; `DESIGN.md` is what holds.*

Contract for replay modes, hero stories, a fifth hero, a second Act 4 and deeper co-op. Ids here are fixed: engine, content, art, audio and interface all key off them.
`DESIGN.md` still rules wherever this is silent. Old saves and profiles must keep loading (`#[serde(default)]`, fixtures in `crates/core/tests/saves`). `PROTOCOL_VERSION` becomes 3.

## 1. Rules of a run (data: `content/modifiers.ron`)
`ModifierDef { id, name, text, score_pct, group: Option<Id>, icon, rules: [Rule] }`. The daily's `Twist` enum becomes modifiers (same names and behaviour; old saves map over). Two modifiers of one `group` exclude each other. `text` must state exactly what the rules do. `score_pct` is added to 100 (harder = positive, easier = negative, floor 10).
At least 26 modifiers, half of them harder, some just strange, for example: everyone starts with a random relic; bosses come in pairs; no shops; every card reward has 5 options; only commons, but all upgraded; enemies start with Plating; potions refill after bosses; start with 1 HP max less per floor climbed; one shared purse; glass hero; big decks; elites everywhere; draw 7, hand not kept; everything costs 1; all four regions' enemies mixed.
`RunConfig` gains `mode: Mode { Standard, Daily, Weekly, Custom, Endless }`, `modifiers: Vec<Id>`. `GameView` gains `mode`, `loop_: i32` (wire `loop`), and `twists` lists the active modifiers.

- **Custom:** the host picks modifiers, Extinction, seed, and optionally Endless. Lobby shows them live to everybody; all must see them before readying. No feats or Extinction progress; Bond from score with the percentage capped at 100.
- **Weekly:** ISO week id `2026-W52` (UTC) gives seed, 3 modifiers (at least one harder and one strange) and an Extinction level 0-5. Everything unlocked for everybody, default loadouts. Unlimited attempts, **best** score counts. Its own solo and party boards beside the daily ones: 26 weeks kept. Playable offline without a board.
- **Endless:** opens after a first victory (client profile); also a switch in Custom. After Act 4 the mountain begins again: `loop` 1, 2, ... Each loop = three acts from the regions of acts 1-3 (any order, bosses included), then an Act 4. Enemies grow per loop (HP, damage, extra hits from `tune.rs`), and at each loop start the party votes on one of three **Tolls** (modifiers flagged `toll: true`, stackable, at least 12). A run always ends in defeat or by a unanimous "Rest here" vote offered between loops, which counts as victory. Numbers must stay finite and readable up to loop 20. The profile keeps the best loop per class.

## 2. Loadouts (data: `content/loadouts.ron`)
`LoadoutDef { id, class, name, text, deck, relic, hp: i32 (delta), bond }`. Every hero has 3: the present start (`{class}_classic`, Bond 0), a second at Bond 2 and a third at Bond 4, each built round a different archetype and with its own Starter relic. Same average strength as the classic within the bots' noise. Sent as `loadout` with class messages (serde default empty = classic; unknown or locked = classic). Daily and Weekly: classic only.

## 3. Hero stories (data: `content/stories.ron` + events)
Every hero has five chapters, played across several runs. Chapters 1-4 are meetings (`EventDef.story: (class, chapter)`): at an event room a player whose next chapter fits (act, conditions) gets it instead of the common event; team-mates get the ordinary event at the same time. At most two chapters per run, one per act. Chapter 5 is an epilogue shown when that hero wins with chapters 1-4 done. Choices inside a chapter may set a flag that a later chapter mentions. No wrong choices, no lost progress on defeat once a chapter is finished.
The client profile keeps progress; class messages carry `story: { chapter, flags }` (serde default none), trusted like Bond. `GameEvent::StoryAdvanced { player, class, chapter, flags }` tells the client. Off in Daily and Weekly.
Rewards: chapter 2 a story relic for that run, chapter 4 the **keepsake** (a Starter-tier second relic the hero may carry from then on; small), chapter 5 an ending picture, a title under the name, and an alternative colour for the hero sprite. After all five endings: the shared ending **Morning**.
A **Journal** in the profile re-reads finished chapters.

| Hero | Thread |
|---|---|
| Rexa (`dino`) | Is she really the last? 1 a footprint exactly her size. 2 somebody else's nest, still warm. 3 the footprints are her own mother's, in stone. 4 the egg she has carried all along and never mentioned. 5 it hatches. She is not the last; she is the first. |
| Marlow (`seal`) | An oath to a king who drowned. 1 a letter addressed to his grandfather, never sent. 2 the Floe's roll of honour, one name scratched out. 3 the king's own account: he did not fall in battle, he stayed behind to hold a door. 4 Marlow may put the oath down. 5 he goes home and is simply somebody's grandson. Fits the King of the Deep fight and event as they are. |
| Pip (`hyrax`) | A thousand cousins and one nobody mentions. 1 the family count is off by one. 2 an empty place kept at the table. 3 Cousin Zero went up first, to hold the star, so nobody else would have to. 4 a scarf to bring them. 5 a thousand and one. Fits `void_hyrax`. |
| Kite (`ptero`) | Stolen things. 1 somebody recognises their spoon. 2 the chart has a hole where Kite's branch should be. 3 the satchel is a museum: one thing from everyone who has been kind. 4 gives it all back, one item at a time. 5 the chart is redrawn, by hand, with everybody on it. |
| Hilda (`mammoth`) | She remembers everything, for everyone. 1 she knows a song nobody taught her. 2 the herd's names, all of them. 3 the one she has been leaving out: the day the ice took them. 4 the Tortoise Who Remembers asks to share the load. 5 she forgets something small, on purpose, and laughs. |

Tone: the jokes stay, but these are sincere. 60-130 words a page, 2-4 pages, told in second person like the other meetings.

## 4. Fifth hero: Hilda
Class `Mammoth` (wire `"Mammoth"`), sprite and pool id `mammoth`: **Hilda, the Little Cousin** (92 HP). "She was the small one, in her family."
A woolly mammoth, enormous and shy, with a knitted hat between her ears, a brass bell on a ribbon and beautiful manners. Pip's cousin, which Pip will not stop telling people. Colours: russet-brown wool, cream tusks, teal knitwear; frames walnut + teal. Fits the hero sprite box, clearly the largest of the five.
High HP, slow, heavy cards. Archetypes:
- **Avalanche** (`rumble`, max 12): cards that cost 2 or more add Rumble; at 12 it breaks: damage to all enemies, back to 0. Payoffs for holding it, spending it early or breaking it twice. Tag `stomp`.
- **Wool** (`wool` n): up to n of your Block stays at the start of your turn. Knitting it up, sharing it, hitting with it.
- **Memory** (tag `memory`): brings cards back from discard or Exhaust, repeats what was played last turn, `keepsake_card`s that grow each time they return. "She never forgets."
Starter (10): 4 `trunk_swat`, 4 `woolly_hug`, 1 `heavy_step` (2 cost, Rumble), 1 `recollect`. Relic `grandmothers_bell`. About 62 cards, 4 potions, 7 relics, unlock split like the others. Rest action `Dig` like Seal and Hyrax. Loop rule: nothing that returns cards may cost 0 without Exhaust.

## 5. Act 4, second way: The Hollow Star
Region `hollow_star`, 50/50 with `long_night`. Not the summit under the star but the inside of it: a cathedral of cooled light, floating stones, and everything that ever wished on it. Backgrounds `hollow_star.png`, `hollow_star_boss.png`. Same shape: rest, shop, elite, boss.
Elites: `wish_eater` (a moth made of other people's wishes), `the_understudy` (a thing wearing the party's shapes, badly; uses a move for each class present), `star_shepherd` (keeps a flock of small lights).
Boss: `the_first_morning`, three phases: `the_first_morning` a closed eye of gold -> `first_morning_waking` a huge gentle bird of dawn who does not know its strength -> `first_morning_risen` light itself, fading. The star was never falling: it was carrying the next morning, and nobody opened the door. Adds: `unspent_wish`.
Victory text differs per region.

## 6. Together
- **Duo cards:** 20, one for each ordered pair of heroes: in the owner's pool with `duo: Class`; offered only while somebody plays that other hero. They make both archetypes meet (Marlow + Rexa: a fish for the hatchlings). Uncommon, id `duo_{owner}_{partner}`. Tag `duo`. They still work if the partner is downed or has left. Not in Bond locks.
- **Councils** (`EventDef.council`), 10 events, party of 2 or more only:
  - `Vote`: everybody votes, the majority's option happens to all; ties by lot; whoever was outvoted gets a small consolation named in the hint.
  - `Secret`: everybody chooses at the same time without seeing the others; revealed together; the result depends on how many chose what. Hints state every outcome honestly.
  `RoomView::Event` gains `council: Option<CouncilView { kind, voted: [PlayerId], reveal: [(PlayerId, option)] }>`. Disconnected players never hold it up. A council must never cost anybody the run.

## 7. Art
Sprites Hilda + 5 recoloured hero alternatives (`{id}_alt`), `wish_eater`, `the_understudy`, `star_shepherd`, `star_lamb` (adds), `unspent_wish`, the three boss phases. Backgrounds above, `loop.png` (the mountain seen from above itself) and pictures `ending_{dino,seal,hyrax,ptero,mammoth}.png`, `ending_morning.png`. Hilda joins the title, victory and defeat pictures. Card frames, orb, emblem; icons for modifiers `modifiers/{id}.png`, loadouts, tolls, journal, weekly, endless, council, duo mark.

## 8. Audio
music: `hollow_star`, `morning_boss`, `endless`, `journal` (quiet, for chapters), `ending`. sfx: `mammoth_trumpet`, `stomp`, `rumble_break`, `knit`, `remember`, `duo`, `council_vote`, `council_reveal`, `toll`, `page_turn`, `chapter_done`.

## 9. Interface
Mode picker (Climb, Daily, Weekly, Custom, Endless with what opens it), custom rule picker with score percentage, loadout picker on character select, rules strip in lobby and run, toll vote, council room, story meetings, epilogue and endings, Journal, title and alternative colours, weekly board, duo mark on cards. Five heroes everywhere. Everything by mouse, keyboard and gamepad.
