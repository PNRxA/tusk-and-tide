class_name Voices
extends Node
## The voices of enemies in a fight. Every enemy belongs to a family with two takes each (`audio/voice/enemy_<family>_a.ogg`),
## every boss has a roar of its own (`roar_<id>.ogg`). They speak rarely, one at a time, and only when something happens:
## whoever joins or comes back in the middle of a fight hears nothing of what was.

const FAMILY := {
	"raptor": ["compy", "spitter", "fern_stalker", "egg_thief", "twin_raptor_a", "twin_raptor_b", "oviraptor_nomad"],
	"saurian": ["mossback", "matriarch_moss", "old_crocodile", "pachy_monk", "ankylo_guard", "carno_champion", "tyrant", "spinosaur_fisher",
		"skull_tortoise", "admiral_archelon"],
	"bird": ["terror_bird", "ice_skua", "ash_vulture", "marsh_heron", "gull_gang", "vulture_cleric", "phoenix_chick", "pterodactyl_twins_a",
		"pterodactyl_twins_b", "the_first_morning", "first_morning_waking", "first_morning_risen"],
	"penguin": ["penguin_zealot", "penguin_deacon", "penguin_pope"],
	"bug": ["dragonfly", "krill_swarm", "sea_spider", "obsidian_beetle", "bone_beetle", "fire_ant_soldier", "sun_scorpion", "amber_scarab",
		"trilobite_troop", "isopod_roller", "glass_shrimp"],
	"crab": ["mud_crab", "salt_crab", "vent_crab", "hermit_hoarder", "frost_giant_crab"],
	"slug": ["bog_slug", "lava_slime", "lava_slimelet", "tar_thing", "bone_worm"],
	"fish": ["mudskipper", "eel_coil", "gulper", "anglerfish", "ghost_ray", "dunkleosteus", "the_pale_shark"],
	"squid": ["kraken", "kraken_arm", "lamp_squid", "drift_jelly", "ammonite_knight"],
	"golem": ["amber_golem", "snow_golem", "obsidian_colossus", "volcano_heart", "sandstone_titan", "the_hoarfrost_bell"],
	"skeleton": ["fossil_raptor", "fossil_triceratops", "the_skeleton_crew_a", "the_skeleton_crew_b", "drowned_knight", "drowned_page"],
	"ghost": ["ice_wisp", "smoke_djinn", "dust_devil", "reed_wraith", "the_undertow", "star_spawn", "star_shard", "unspent_wish", "wish_eater",
		"the_understudy", "long_night", "long_night_2", "long_night_3"],
	"plant": ["spore_puff", "thornling", "bramble_king", "cactus_ancient", "sea_lily_choir", "barnacle_cluster", "frost_urchin"],
	"furry": ["lost_cub", "mother_beardog", "gorgon_boar", "pack_wolf", "basalt_hound", "cinder_bat", "star_lamb", "void_hyrax",
		"frozen_mammoth_calf", "mammoth_queen"],
	"seal": ["leopard_seal", "narwhal_duelist", "walrus_warlord", "leviathan", "king_of_the_deep"],
	"witch": ["tide_witch", "ash_witch", "choir_mistress", "flint_shaman", "the_paleontologist", "star_shepherd"],
	"mimic": ["wreck_mimic", "molten_mimic"],
	"snake": ["sand_viper", "magma_newt"],
}
## Bosses whose roar is not simply named after them: pairs roar together, later forms as the first.
const ROAR := {
	"pterodactyl_twins_a": "pterodactyl_twins", "pterodactyl_twins_b": "pterodactyl_twins",
	"the_skeleton_crew_a": "skeleton_crew", "the_skeleton_crew_b": "skeleton_crew",
	"long_night_2": "long_night", "long_night_3": "long_night",
	"first_morning_waking": "the_first_morning", "first_morning_risen": "the_first_morning",
}
## In dB, on top of the volume of effects.
const LOUD := -5.0
const DYING := -9.0
## How often an enemy says something when it acts, and how long it is quiet after any voice, in seconds. The second of each is for fast mode.
const CHANCE := [0.3, 0.15]
const REST := [4.0, 8.0]
const STAGGER := 0.5

static var _of := {}

static func family(sprite: String) -> String:
	if _of.is_empty():
		for f: String in FAMILY:
			for id: String in FAMILY[f]:
				_of[id] = f
	return _of.get(sprite, "")

## The id of a take below `audio/voice/`, or "".
static func take(sprite: String) -> String:
	var f := family(sprite)
	return "" if f == "" else "enemy_%s_%s" % [f, ["a", "b"].pick_random()]

## The id of a boss's roar, or "" for everybody else.
static func roar_of(sprite: String) -> String:
	var id: String = "roar_" + ROAR.get(sprite, sprite)
	return id if Assets.voice(id) else ""

## The bigger, the lower.
static func pitch(sprite: String) -> float:
	var s := Assets.sheet(sprite)
	return clampf(pow(75.0 / maxf(float(s.box[3]), 1.0), 0.3), 0.78, 1.25) if s.has("box") else 1.0

static func _fast() -> int:
	return int(bool(TtProfile.setting("fast_mode", false)))

## The fight begins: one or two of them, of different families, one after the other. In fast mode one.
func greet(sprites: Array) -> void:
	var seen := {}
	for s: String in sprites:
		seen[family(s)] = s
	seen.erase("")
	var who := seen.values()
	who.shuffle()
	who.resize(mini(who.size(), 1 if _fast() else 2))
	if who.is_empty():
		return
	Audio.voice(take(who[0]), LOUD, pitch(who[0]))
	if who.size() > 1:
		var t := create_tween()
		t.tween_interval(STAGGER)
		t.tween_callback(func() -> void: Audio.voice(take(who[1]), LOUD - 2.0, pitch(who[1]), true))

## Somebody new in the middle of a fight.
func arrive(sprite: String) -> void:
	if Audio.quiet_for() > 1.5:
		Audio.voice(take(sprite), LOUD, pitch(sprite))

## An enemy does something: now and then it says so.
func act(sprite: String) -> void:
	var f := _fast()
	if Audio.quiet_for() > REST[f] and randf() < CHANCE[f]:
		Audio.voice(take(sprite), LOUD, pitch(sprite))

## Short and low, under the sound of the death itself. A whole group that falls together is heard once.
func die(sprite: String) -> void:
	if not _fast() and Audio.quiet_for() > 0.6:
		Audio.voice(take(sprite), DYING, pitch(sprite) * 0.8, false, 0.4)

## A boss shows itself or changes. Everybody else is quiet then.
func roar(sprite: String) -> void:
	var id := roar_of(sprite)
	Audio.hush()
	if id != "":
		Audio.voice(id)
	else:
		Audio.voice(take(sprite), LOUD, pitch(sprite))
