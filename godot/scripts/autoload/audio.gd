extends Node
## Music with crossfades, pooled sound effects, voices of enemies (see `Voices`) and a background layer under the music.
## `Audio.music("act1")`, `Audio.sfx("coin")`, `Audio.air("air_fernwild")`.
## Volumes are the profile settings "volume_master", "volume_music", "volume_sfx" (voices too) and "volume_air" (0..1).

const VOICES := 14
## Quieter (or louder) than recorded, in dB. Sounds heard constantly must stay in the background.
const GAIN := {
	"ui_hover": -17.0, "card_hover": -15.0, "footsteps": -13.0, "ui_click": -7.0, "ui_back": -7.0,
	"card_draw": -8.0, "card_discard": -10.0, "card_play": -5.0, "shuffle": -7.0, "energy": -8.0, "turn_start": -5.0,
	"turn_end": -7.0, "campfire": -9.0, "vote": -5.0, "emote": -5.0, "ping": -5.0, "hit_heavy": 1.0,
	"buff": -5.0, "debuff": -5.0, "block_gain": -4.0, "coin": -5.0, "gust": -7.0, "shiny": -5.0,
	"knit": -6.0, "stomp": -3.0, "remember": -5.0, "council_vote": -5.0, "page_turn": -4.0, "duo": -3.0,
}
## The same sound is not restarted within this many ms.
const GAP := 45
## Name of the bus, setting and default of each volume.
const VOLUMES := [["Master", "volume_master", 0.9], ["Music", "volume_music", 0.6], ["Sfx", "volume_sfx", 0.8], ["Air", "volume_air", 0.5]]
const SILENT := -50.0

var current := ""
## The background sound that belongs here, also while it is muted.
var air_id := ""
var _players: Array[AudioStreamPlayer] = []
var _voices: Array[AudioStreamPlayer] = []
var _next := 0
var _last := {}
## Which take of a sound was heard last.
var _take := {}
## Where the music of the map and of each region was left, in seconds: it goes on from there.
var _left_at := {}
var _fade: Tween
var _airs: Array[AudioStreamPlayer] = []
var air_gain := 0.0
var _air_fade: Tween
var _throats: Array[AudioStreamPlayer] = []
var _throat_fade: Tween
var _spoke := -100000
var _closing := false

func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	for bus in ["Music", "Sfx", "Air"]:
		if AudioServer.get_bus_index(bus) < 0:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, bus)
			AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")
	for i in 2:
		_players.append(_player("Music"))
		_airs.append(_player("Air"))
		_throats.append(_player("Sfx"))
	for i in VOICES:
		_voices.append(_player("Sfx"))
	apply_volumes()
	get_tree().auto_accept_quit = false

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		quit_game()

## Leave the game. The mixer needs a moment to let go of its sounds, or Godot complains about leaks.
func quit_game(code := 0) -> void:
	_closing = true
	_let_go()
	await get_tree().create_timer(0.2, true, false, true).timeout
	get_tree().quit(code)

func _let_go() -> void:
	for t: Tween in [_fade, _air_fade, _throat_fade]:
		if t:
			t.kill()
	for p: AudioStreamPlayer in _players + _voices + _airs + _throats:
		p.stop()
		p.stream = null

func _player(bus: String) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.bus = bus
	add_child(p)
	return p

func apply_volumes() -> void:
	for e in VOLUMES:
		var v := clampf(float(TtProfile.setting(e[1], e[2])), 0.0, 1.0)
		var i := AudioServer.get_bus_index(e[0])
		AudioServer.set_bus_volume_db(i, linear_to_db(maxf(v * v, 0.0001)))
		AudioServer.set_bus_mute(i, v <= 0.001)
	_play_air(0.4)

func set_volume(which: String, value: float) -> void:
	TtProfile.set_setting("volume_" + which, value)
	apply_volumes()

## Crossfade to a track. Repeating the current one does nothing; "" fades to silence.
func music(id: String, fade := 1.2) -> void:
	if id == current or _closing:
		return
	if _players[0].playing and _goes_on(current):
		_left_at[current] = _players[0].get_playback_position()
	if id == "title":
		_left_at.clear()
	current = id
	var stream := Assets.music(id) if id != "" else null
	_players.reverse()
	var on := _players[0]
	var off := _players[1]
	if _fade:
		_fade.kill()
	_fade = create_tween().set_parallel()
	_fade.tween_property(off, "volume_db", -50.0, fade)
	_fade.tween_callback(off.stop).set_delay(fade)
	if stream:
		# Back so soon that it has not faded out: it just comes up again.
		if not on.playing or on.stream != stream:
			on.stream = stream
			on.volume_db = -30.0
			on.play(fmod(float(_left_at.get(id, 0.0)), maxf(stream.get_length(), 1.0)))
		_fade.tween_property(on, "volume_db", 0.0, fade * 0.7).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)

## Music that is heard again and again during a climb, and long enough to go on instead of starting over.
func _goes_on(id: String) -> bool:
	return id in ["map", "endless"] or Regions.ALL.values().any(func(r: Dictionary) -> bool: return r.music == id)

## The background sound of a place, crossfaded; "" for none. `gain` in dB: less in a fight than on the map.
func air(id: String, gain := 0.0, fade := 1.5) -> void:
	if _closing or (id == air_id and is_equal_approx(gain, air_gain)):
		return
	var same := id == air_id
	air_id = id
	air_gain = gain
	if not same:
		_airs.reverse()
		_airs[0].stop()
	_play_air(fade)

## Make the players do what `air_id` says. Muted, nothing plays at all.
func _play_air(fade: float) -> void:
	if _closing or _airs.is_empty():
		return
	var on := _airs[0]
	var off := _airs[1]
	if _air_fade:
		_air_fade.kill()
	var stream := Assets.air(air_id) if air_id != "" else null
	if AudioServer.is_bus_mute(AudioServer.get_bus_index("Air")) or AudioServer.is_bus_mute(0):
		on.stop()
		off.stop()
		return
	if stream == null:
		on.stop()
	if not off.playing and stream == null:
		return
	_air_fade = create_tween().set_parallel()
	if off.playing:
		_air_fade.tween_property(off, "volume_db", SILENT, fade)
		_air_fade.tween_callback(off.stop).set_delay(fade)
	if stream:
		if not on.playing:
			on.stream = stream
			on.volume_db = SILENT + 20.0
			# Not always the same leaf first.
			on.play(randf() * stream.get_length() * 0.9)
		_air_fade.tween_property(on, "volume_db", air_gain, fade).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)

## An enemy's voice. Only `over` lets a second one in while the first still sounds, never a third. `cut` ends it early, in seconds.
func voice(id: String, gain := 0.0, pitch := 1.0, over := false, cut := 0.0) -> bool:
	var stream := Assets.voice(id) if id != "" and not _closing else null
	var busy := _throats.filter(func(p: AudioStreamPlayer) -> bool: return p.playing).size()
	if stream == null or busy > int(over):
		return false
	var p := _throats[0] if not _throats[0].playing else _throats[1]
	if _throat_fade:
		_throat_fade.kill()
	p.stream = stream
	p.volume_db = gain
	p.pitch_scale = pitch * randf_range(0.94, 1.06)
	p.play()
	_spoke = Time.get_ticks_msec()
	if cut > 0.0:
		_throat_fade = create_tween()
		_throat_fade.tween_interval(cut)
		_throat_fade.tween_property(p, "volume_db", SILENT, 0.2)
		_throat_fade.tween_callback(p.stop)
	return true

## Seconds since the last voice began.
func quiet_for() -> float:
	return (Time.get_ticks_msec() - _spoke) / 1000.0

func hush() -> void:
	if _throat_fade:
		_throat_fade.kill()
	for p in _throats:
		p.stop()

## `gain` in dB; `pitch` multiplies, with a small random variation on top. A sound with several takes (`id_2.ogg`,
## `id_3.ogg`) is never the same twice running.
func sfx(id: String, gain := 0.0, pitch := 1.0) -> void:
	var now := Time.get_ticks_msec()
	if _closing or now - int(_last.get(id, -1000)) < GAP:
		return
	var takes := Assets.sfx_takes(id)
	if takes.is_empty():
		return
	_last[id] = now
	var n := randi() % takes.size()
	if takes.size() > 1 and n == int(_take.get(id, -1)):
		n = (n + randi_range(1, takes.size() - 1)) % takes.size()
	_take[id] = n
	var v := _voices[_next]
	_next = (_next + 1) % VOICES
	v.stream = takes[n]
	v.volume_db = float(GAIN.get(id, 0.0)) + gain
	v.pitch_scale = pitch * randf_range(0.95, 1.06)
	v.play()

func _exit_tree() -> void:
	_let_go()
