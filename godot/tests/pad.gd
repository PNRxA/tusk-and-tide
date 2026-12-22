extends Node
## Plays with nothing but a gamepad (or --keys: arrows, Enter, Escape and E), to prove that no screen needs a mouse.
##   xvfb-run -a godot --path godot res://tests/pad.tscn -- --profile=PAD --out=/tmp/dir [--keys] [--floors=8]

const Shot := preload("res://tests/shot.gd")
const PAD := {"up": JOY_BUTTON_DPAD_UP, "down": JOY_BUTTON_DPAD_DOWN, "left": JOY_BUTTON_DPAD_LEFT, "right": JOY_BUTTON_DPAD_RIGHT,
	"ok": JOY_BUTTON_A, "back": JOY_BUTTON_B, "end": JOY_BUTTON_Y}
const KEYS := {"up": KEY_UP, "down": KEY_DOWN, "left": KEY_LEFT, "right": KEY_RIGHT, "ok": KEY_ENTER, "back": KEY_ESCAPE, "end": KEY_E}
var opt := {}
var shots := {}
var seen := {}

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	get_tree().current_scene = null
	seed(7)
	Engine.time_scale = 3.0
	_run.call_deferred()

func tap(id: String) -> void:
	for down in [true, false]:
		if opt.has("keys"):
			var k := InputEventKey.new()
			k.keycode = KEYS[id]
			k.physical_keycode = KEYS[id]
			k.pressed = down
			Input.parse_input_event(k)
		else:
			var j := InputEventJoypadButton.new()
			j.button_index = PAD[id]
			j.pressed = down
			Input.parse_input_event(j)
		await get_tree().process_frame
		await get_tree().process_frame
	await wait(0.12)

func wait(t: float) -> void:
	await get_tree().create_timer(t).timeout

func shoot(id: String) -> void:
	if not shots.has(id):
		shots[id] = true
		await Shot.save(self, "%s/%s.png" % [opt.get("out", "user://"), id])

func focus() -> Control:
	return get_viewport().gui_get_focus_owner()

## Walk down a menu to the button with this text and press it.
func choose(text: String) -> bool:
	for i in 14:
		await tap("down")
		var b := focus() as Button
		if b and b.text.begins_with(text):
			await shoot("focus_" + text.to_snake_case().replace(" ", "_"))
			await tap("ok")
			return true
	printerr("PAD: cannot reach ", text, ", at ", focus())
	return false

func _run() -> void:
	TtProfile.set_player_name("Pad")
	TtProfile.set_setting("seen_howto", true)
	TtClient.delete_local_save()
	Router.go("title", {}, true)
	await wait(1.5)
	if not await choose("Play Solo"):
		Audio.quit_game(1)
		return
	await wait(2.0)
	await tap("down")
	await shoot("lobby")
	if not (focus() is Button and focus().text == "Set out") and not await choose("Set out"):
		Audio.quit_game(1)
		return
	if Router.current == "lobby":
		await tap("ok")
	await wait(2.0)
	var idle := 0
	var last := ""
	var potions := 0
	for step in 4000:
		if Router.current != "run" or Router.busy or Game.view.is_empty():
			await wait(0.2)
			continue
		var v: Dictionary = Game.view
		var key := JSON.stringify([v.room, v.me, v.map]).md5_text()
		idle = idle + 1 if key == last else 0
		last = key
		seen[v.room.t] = int(seen.get(v.room.t, 0)) + 1
		if idle > 80:
			printerr("PAD FAILED: stuck in ", v.room.t, ", focus ", focus(), ", popup ", Ui.has_popup())
			await shoot("stuck")
			Audio.quit_game(1)
			return
		if v.room.t == "over" or int(v.floor) >= int(opt.get("floors", "8")):
			break
		var room: Variant = get_tree().current_scene.get("room")
		if room is CombatScreen and v.room.t == "combat" and not Ui.has_popup():
			var hand: Hand = room._hand
			if hand.locked or room._deferred > 0:
				await wait(0.2)
			elif room.aiming_potion():
				await tap("right")
				await shoot("potion_aim")
				await tap("ok")
				potions += 1
			elif v.me.potions.any(func(p: Variant) -> bool: return p != null and p.usable) and randf() < 0.3:
				await tap("up")
				await shoot("potion_focus")
				await tap("ok")
			elif not hand.any_playable() or idle > 25:
				await tap("end")
				await wait(0.4)
			else:
				await tap("right")
				if hand._hover and hand._hover.card.playable:
					await shoot("hover")
					await tap("ok")
					await shoot("held")
					if randf() < 0.3:
						await tap("right")
					await tap("ok")
			continue
		for i in 1 + randi() % 2:
			await tap(["down", "right", "left", "up", "down"][randi() % 5])
		if opt.has("v"):
			print(v.room.t, " popup ", Ui.has_popup(), " focus ", focus(), " ", focus().get("text") if focus() else "")
		await shoot(("popup_" if Ui.has_popup() else "") + str(v.room.t))
		await tap("ok")
		await wait(0.2)
	print("rooms by step: ", seen, ", potions aimed: ", potions, ", floor ", Game.view.floor)
	print("PAD OK")
	Audio.quit_game(0)
