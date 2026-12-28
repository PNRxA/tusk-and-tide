extends "res://tests/regress_online.gd"
## Boss themes, voices of enemies and the background layer. `--like=sound` runs only these.

const AIR_OF := {"fernwild": 1, "saltmarsh": 1, "frostbite": 2, "trench": 2, "emberpeak": 3, "boneyard": 3, "long_night": 4, "hollow_star": 4}

func region(id: String) -> Callable:
	return func(v: Dictionary) -> void:
		v.region = id
		v.act = AIR_OF[id]

func speaking() -> int:
	return Audio._throats.filter(func(p: AudioStreamPlayer) -> bool: return p.playing).size()

func airing() -> Array:
	return Audio._airs.filter(func(p: AudioStreamPlayer) -> bool: return p.playing).map(func(p: AudioStreamPlayer) -> String:
		return p.stream.resource_path.get_file().get_basename())

func loops(s: AudioStream) -> bool:
	return s is AudioStreamOggVorbis and s.loop

func test_sound_bosses() -> void:
	for r: String in AIR_OF:
		await run_with("boss", region(r))
		var want: String = {"long_night": "final_boss", "hollow_star": "morning_boss"}.get(r, "boss_" + r)
		check(Audio.current == want, "%s: the boss has %s" % [r, Audio.current])
		check(loops(Assets.music(want)), "%s goes round" % want)
	var path := "audio/music/boss_trench.ogg"
	var had: Variant = Assets._cache.get(path)
	Assets._cache[path] = null
	check(Regions.boss_music("trench") == "boss", "without its file: " + Regions.boss_music("trench"))
	Assets._cache[path] = had
	_done = true

## Everybody in the content has a voice, every boss a roar, and no file lies there unused.
func test_sound_families() -> void:
	var used := {}
	var twice := {}
	for f: String in Voices.FAMILY:
		for t in ["a", "b"]:
			var id := "enemy_%s_%s" % [f, t]
			used[id] = true
			check(Assets.voice(id) != null and not Assets.voice(id).loop, "no " + id)
		for id: String in Voices.FAMILY[f]:
			check(not twice.has(id), id + " has two families")
			twice[id] = true
			check(not Assets.sheet(id).is_empty(), id + " is nobody")
			var p := Voices.pitch(id)
			check(p >= 0.78 and p <= 1.25, "%s at %s" % [id, p])
	var all: Array = TtContent.all("enemies")
	check(all.size() > 100, "the content is there: %d" % all.size())
	for e: Dictionary in all:
		check(Voices.family(e.id) != "", "%s has no voice" % e.id)
		if e.tier == "Boss" and e.id != "kraken_arm":
			check(Voices.roar_of(e.id) != "", "%s does not roar" % e.id)
	for id: String in Voices.FAMILY.values().reduce(func(a: Array, b: Array) -> Array: return a + b, []):
		if Voices.roar_of(id) != "":
			used[Voices.roar_of(id)] = true
	for f in ResourceLoader.list_directory("res://assets/audio/voice"):
		check(used.has(f.get_basename()), "nobody uses " + f)
	check(Voices.pitch("compy") > Voices.pitch("matriarch_moss"), "the bigger, the lower")
	_done = true

func test_sound_voices() -> void:
	TtProfile.set_setting("fast_mode", false)
	# In the middle of a fight, as after coming back: nothing.
	Audio.hush()
	Audio._spoke = -100000
	var run := await run_with("combat")
	await again()
	check(Audio._spoke == -100000 and speaking() == 0, "nobody speaks to whoever comes later")
	# A fight that begins.
	var v := Game.view.duplicate(true)
	var who := ["compy", "bog_slug", "mud_crab", "thornling"]
	for i in v.room.combat.enemies.size():
		v.room.combat.enemies[i].sprite = who[i % who.size()]
	Game.inject([{"e": "combat_started", "encounter": "A Crowd", "tier": "Normal"}], v)
	var most := 0
	var heard := {}
	var t := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t < 4500:
		most = maxi(most, speaking())
		for p in Audio._throats:
			if p.playing:
				heard[p.stream.resource_path] = true
		await get_tree().process_frame
	check(heard.size() == 2 and most <= 2, "two of them say hello: %s, %d at once" % [heard.keys(), most])
	# They act and act: seldom a voice, never two at once.
	var voices: Voices = run.room._voices
	var times := 0
	for i in 200:
		Audio.hush()
		var before := Audio._spoke
		voices.act("compy")
		times += int(Audio._spoke != before)
	check(times <= 1, "a pause after every voice: %d" % times)
	times = 0
	for i in 400:
		Audio.hush()
		Audio._spoke = -100000
		voices.act("compy")
		times += int(Audio._spoke != -100000)
	check(times > 60 and times < 200, "now and then: %d of 400" % times)
	Audio.hush()
	Audio._spoke = -100000
	for i in 4:
		voices.die("compy")
	check(speaking() == 1, "four that fall together are heard once: %d" % speaking())
	await wait(0.9)
	check(speaking() == 0, "and briefly")
	# A boss silences the rest.
	Audio.voice("enemy_bug_a")
	Audio.voice("enemy_bug_b", 0.0, 1.0, true)
	check(speaking() == 2 and not Audio.voice("enemy_crab_a", 0.0, 1.0, true), "never a third")
	voices.roar("long_night_3")
	check(speaking() == 1 and Audio._throats.any(func(p: AudioStreamPlayer) -> bool: return p.playing and p.stream == Assets.voice("roar_long_night")), "the roar is alone")
	# Fast mode: one at most.
	TtProfile.set_setting("fast_mode", true)
	Audio.hush()
	voices.greet(who)
	await wait(0.7)
	Audio._spoke = -100000
	Audio.hush()
	voices.die("compy")
	check(speaking() == 0, "no dying voices in fast mode")
	TtProfile.set_setting("fast_mode", false)
	_done = true

## Bosses roar when the fight begins and when they change, each time once.
func test_sound_roars() -> void:
	await run_with("boss")
	Audio.hush()
	Audio._spoke = -100000
	var foe: Dictionary = Game.view.room.combat.enemies[0]
	var roars := []
	var note := func() -> void:
		for p in Audio._throats:
			if p.playing and "roar_" in p.stream.resource_path and (roars.is_empty() or roars[-1] != Audio._spoke):
				roars.append(Audio._spoke)
	get_tree().process_frame.connect(note)
	Game.inject([{"e": "combat_started", "encounter": "Him", "tier": "Boss"}], Game.view.duplicate(true))
	await wait(4.0)
	check(roars.size() == 1, "one roar at the start: %d" % roars.size())
	Game.inject([{"e": "phase_changed", "unit": foe.id, "sprite": foe.sprite, "name": "Angry"}], Game.view.duplicate(true))
	await wait(3.0)
	check(roars.size() == 2, "one for the new phase: %d" % roars.size())
	get_tree().process_frame.disconnect(note)
	_done = true

func test_sound_background() -> void:
	for r: String in AIR_OF:
		check(loops(Assets.air(Regions.air(r))), "%s has no loop" % r)
	check(loops(Assets.air("air_campfire")), "the campfire goes round")
	Audio.set_volume("air", 0.5)
	await title()
	await wait(0.8)
	check(airing() == [] and Audio.air_id == "", "quiet on the title: %s" % [airing()])
	await run_with("r_map", region("saltmarsh"))
	await wait(1.0)
	check(airing() == ["air_saltmarsh"], "the marsh: %s" % [airing()])
	var on := Audio._airs[0]
	check(absf(on.volume_db) < 0.5, "at full: %.1f dB" % on.volume_db)
	# A fight there: the same sound goes on, further back.
	var from := on.get_playback_position()
	var f := Shot.fixture("combat")
	region("saltmarsh").call(f.view)
	Game.inject([], f.view)
	await wait(2.6)
	check(airing() == ["air_saltmarsh"] and Audio._airs[0] == on and on.get_playback_position() != from, "the same one: %s" % [airing()])
	check(on.volume_db < -5.0, "quieter in a fight: %.1f dB" % on.volume_db)
	# Rest, and on into another part of the mountain.
	Game.inject([], Shot.fixture("r_rest").view)
	await wait(1.4)
	check(Audio._airs[0].stream == Assets.air("air_campfire"), "the fire")
	await wait(2.0)
	check(airing() == ["air_campfire"], "only the fire: %s" % [airing()])
	f = Shot.fixture("r_map")
	region("trench").call(f.view)
	Game.inject([{"e": "act_started", "act": 2, "name": "The Sunless Trench"}], f.view)
	await wait(5.0)
	check(airing() == ["air_trench"], "the deep: %s" % [airing()])
	# Muted means stopped, by either slider, and comes back.
	for which in ["air", "master"]:
		Audio.set_volume(which, 0.0)
		check(airing() == [], "%s at 0 stops it: %s" % [which, airing()])
		Audio.set_volume(which, 0.5)
		check(airing() == ["air_trench"], "and up again: %s" % [airing()])
	Audio.set_volume("master", 0.9)
	# Quick changes leave nothing behind.
	for id in ["air_boneyard", "air_fernwild", "air_boneyard", "air_trench"]:
		Audio.air(id)
		await wait(0.1)
	await wait(1.8)
	check(airing() == ["air_trench"], "one is left: %s" % [airing()])
	# An ending has its own music and nothing else.
	var before := Audio.air_id
	var s := EndingScreen.new().with({"id": "morning", "title": "", "pages": ["One page."]}, true)
	Ui.open(s)
	await wait(1.8)
	check(airing() == [], "quiet during an ending: %s" % [airing()])
	s.close(null)
	await wait(0.3)
	check(airing() == [before], "and back: %s" % [airing()])
	Game.inject([], Shot.fixture("r_over").view)
	await wait(3.0)
	check(airing() == [], "quiet at the end of the run: %s" % [airing()])
	# Leaving a run.
	await run_with("r_map", region("fernwild"))
	check(airing() == ["air_fernwild"], "the ferns: %s" % [airing()])
	await title()
	await wait(0.8)
	check(airing() == [] and Audio.air_id == "", "left behind: %s" % [airing()])
	_done = true

func test_sound_settings() -> void:
	await title()
	var d := SettingsDialog.new()
	Ui.open(d)
	await wait(0.3)
	var s: Array = d._pages.Sound.find_children("*", "HSlider", true, false)
	check(s.size() == 4 and "Background" in labels(d._pages.Sound), "four volumes: " + labels(d._pages.Sound))
	inside(d, "the sound settings")
	await shoot("sound_settings")
	s[3].value = 25
	check(is_equal_approx(float(TtProfile.setting("volume_air", 0.0)), 0.25), "it is saved")
	check(absf(AudioServer.get_bus_volume_db(AudioServer.get_bus_index("Air")) - linear_to_db(0.0625)) < 0.1, "and heard")
	s[3].value = 50
	d.close(null)
	_done = true
