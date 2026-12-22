extends Node
## Music with crossfades and pooled sound effects. `Audio.music("act1")`, `Audio.sfx("coin")`.
## Volumes are the profile settings "volume_master", "volume_music" and "volume_sfx" (0..1).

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

var current := ""
var _players: Array[AudioStreamPlayer] = []
var _voices: Array[AudioStreamPlayer] = []
var _next := 0
var _last := {}
var _fade: Tween
var _closing := false

func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	for bus in ["Music", "Sfx"]:
		if AudioServer.get_bus_index(bus) < 0:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, bus)
			AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")
	for i in 2:
		_players.append(_player("Music"))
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
	if _fade:
		_fade.kill()
	for p: AudioStreamPlayer in _players + _voices:
		p.stop()
		p.stream = null
	await get_tree().create_timer(0.2, true, false, true).timeout
	get_tree().quit(code)

func _player(bus: String) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.bus = bus
	add_child(p)
	return p

func apply_volumes() -> void:
	for e in [["Master", "volume_master", 0.9], ["Music", "volume_music", 0.6], ["Sfx", "volume_sfx", 0.8]]:
		var v := clampf(float(TtProfile.setting(e[1], e[2])), 0.0, 1.0)
		var i := AudioServer.get_bus_index(e[0])
		AudioServer.set_bus_volume_db(i, linear_to_db(maxf(v * v, 0.0001)))
		AudioServer.set_bus_mute(i, v <= 0.001)

func set_volume(which: String, value: float) -> void:
	TtProfile.set_setting("volume_" + which, value)
	apply_volumes()

## Crossfade to a track. Repeating the current one does nothing; "" fades to silence.
func music(id: String, fade := 1.2) -> void:
	if id == current or _closing:
		return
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
		on.stream = stream
		on.volume_db = -30.0
		on.play()
		_fade.tween_property(on, "volume_db", 0.0, fade * 0.7).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)

## `gain` in dB; `pitch` multiplies, with a small random variation on top.
func sfx(id: String, gain := 0.0, pitch := 1.0) -> void:
	var now := Time.get_ticks_msec()
	if _closing or now - int(_last.get(id, -1000)) < GAP:
		return
	var stream := Assets.sfx(id)
	if stream == null:
		return
	_last[id] = now
	var v := _voices[_next]
	_next = (_next + 1) % VOICES
	v.stream = stream
	v.volume_db = float(GAIN.get(id, 0.0)) + gain
	v.pitch_scale = pitch * randf_range(0.95, 1.06)
	v.play()

func _exit_tree() -> void:
	for p: AudioStreamPlayer in _players + _voices:
		p.stop()
		p.stream = null
