extends Node
## Plays through the real interface with synthetic mouse and keyboard input against a real server.
##   godot --path godot res://tests/play.tscn -- --profile=A --class=Dino --shots=/tmp/dir
##       [--host=2 | --join=CODE] [--connect=localhost:7799] [--seed=X] [--fights=1]
## `--host=N` waits for N players in the lobby. Prints "CODE xxxx" for the others. Exits 0 when the fights are done.

const Shot := preload("res://tests/shot.gd")

var opt := {}
var shots := ""
var won := 0
var plays := 0
var turns := 0
var _shot_n := {}

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	shots = opt.get("shots", "")
	get_tree().current_scene = null
	get_tree().create_timer(float(opt.get("limit", "240"))).timeout.connect(func() -> void:
		printerr("PLAY FAILED: out of time in ", Game.view.get("room", {}).get("t"))
		get_tree().quit(1))
	_run.call_deferred()

func _sleep(t: float) -> void:
	await get_tree().create_timer(t).timeout

func _snap(name_: String, limit := 1) -> void:
	if shots == "" or int(_shot_n.get(name_, 0)) >= limit:
		return
	_shot_n[name_] = int(_shot_n.get(name_, 0)) + 1
	await Shot.save(self, "%s/%s%s_%d.png" % [shots, opt.get("tag", ""), name_, _shot_n[name_]])

func _run() -> void:
	var c := Game.client
	var cls: String = opt.get("class", "Dino")
	TtProfile.set_player_name(opt.get("name", cls))
	c.error.connect(func(code: String, m: String) -> void: print("error signal: ", code, " ", m))
	Router.go("test_lobby", {}, true)
	if opt.has("connect"):
		c.connect_to(opt.connect)
		if opt.has("join"):
			c.join_room(opt.join, cls)
		else:
			c.create_room(cls, 0, opt.get("seed", ""))
		while Game.lobby.is_empty() and Game.view.is_empty():
			await _sleep(0.1)
		if not Game.lobby.is_empty():
			print("CODE ", Game.lobby.code)
			while Game.view.is_empty() and Game.lobby.players.size() < int(opt.get("host", "1")):
				await _sleep(0.1)
			c.set_ready(true)
	else:
		c.play_solo(cls, 0, opt.get("seed", ""))
	while Game.view.is_empty():
		await _sleep(0.1)
	await _sleep(1.2)
	var fights := int(opt.get("fights", "1"))
	while won < fights:
		await _step()
	await _sleep(2.0)
	await _snap("after")
	print("PLAY OK fights=%d plays=%d turns=%d" % [won, plays, turns])
	c.disconnect_from_server()
	await _sleep(0.3)
	get_tree().quit()

func _shell() -> Node:
	return get_tree().current_scene

## Presses a visible button by its text.
func _press(text: String) -> bool:
	for b: Button in get_tree().root.find_children("*", "Button", true, false):
		if b.text == text and b.is_visible_in_tree() and not b.disabled:
			await Shot.click(self, b.get_global_rect().get_center())
			return true
	return false

func _step() -> void:
	var v := Game.view
	var c := Game.client
	if v.me.choice != null:
		await _choose(v)
		return
	match v.room.t:
		"combat": await _fight()
		"map":
			if not v.map.options.is_empty():
				await _sleep(0.6)
				await _snap("map")
				var opts: Array = v.map.options
				var pick: int = opts[0]
				for n: Dictionary in v.map.nodes:
					if n.id in opts and n.kind == opt.get("want", "combat"):
						pick = n.id
				c.vote_node(pick)
			await _sleep(1.0)
		"event":
			await _sleep(0.8)
			await _snap("event")
			if v.room.done or v.room.options.is_empty():
				c.proceed()
			else:
				for i in range(v.room.options.size() - 1, -1, -1):
					if v.room.options[i].enabled:
						c.pick_event_option(i)
						break
			await _sleep(0.8)
		"rewards":
			await _sleep(1.0)
			await _snap("rewards")
			c.proceed()
			await _sleep(0.6)
		"over":
			await _sleep(1.0)
			await _snap("over")
			printerr("the run is over")
			won = 999
		_:
			c.proceed()
			await _sleep(0.8)

func _choose(v: Dictionary) -> void:
	var before := JSON.stringify(v.me.choice)
	await _sleep(1.2)
	await _snap("choice", 3)
	var d: Array = get_tree().root.find_children("*", "ChoiceDialog", true, false)
	if d.is_empty():
		await _sleep(0.3)
		return
	var need: int = maxi(1, v.me.choice.min)
	for i in mini(need, d[0]._items.size()):
		await Shot.click(self, d[0]._items[i].get_global_rect().get_center())
	await _sleep(0.15)
	await _press("Confirm")
	for i in 20:
		await _sleep(0.1)
		if JSON.stringify(Game.view.me.choice) != before:
			return
	printerr("PLAY: the choice did not go away")

func _fight() -> void:
	var room: Variant = _shell().get("room") if _shell() else null
	if not room is CombatScreen or room._hand == null:
		await _sleep(0.1)
		return
	var hand: Hand = room._hand
	var cv: Dictionary = Game.view.room.combat
	await _snap("fight_start")
	if hand.locked or room._deferred > 0:
		await _sleep(0.15)
		if room._deferred > 0 and cv.turn > 1:
			await _snap("enemy_turn", 3)
		return
	var card := _best(cv, hand)
	if card == null:
		turns += 1
		await _snap("turn_end", 2)
		print("turn %d ends: hp %s, enemies %s" % [cv.turn, cv.allies.map(func(a: Dictionary) -> int: return a.hp), cv.enemies.map(func(a: Dictionary) -> int: return a.hp)])
		if turns % 2 == 0:
			await Shot.key(self, KEY_E)
		else:
			await Shot.click(self, room._end.get_global_rect().get_center())
		await _sleep(0.6)
		if Game.view.room.t == "combat" and room and room._i_am_ready() and room._deferred == 0:
			await _snap("waiting")
		return
	if card.position.y < 250 or card.scale.x < 1.0 or not card.visible:
		await Shot.move(self, Vector2(320, 100))
		await _sleep(0.05)
		return
	plays += 1
	var uid: int = card.card.uid
	var targeted: bool = card.card.targeting != "None"
	var at := card.position + Vector2(20, 50)
	var target := Vector2(320, 150)
	if targeted:
		var ids: Array = room.targets(card.card.targeting)
		target = room.unit_center(ids[0]) + Vector2(0, 4)
	match plays % 3:
		0: # keyboard
			await Shot.key(self, (KEY_1 + hand._views.find(card)) as Key)
			await _sleep(0.15)
			await _snap("keyboard")
			await Shot.key(self, KEY_ENTER)
		1: # click, click
			await Shot.move(self, at)
			await _sleep(0.3)
			await _snap("hover", 3)
			await Shot.click(self, at)
			await Shot.move(self, target)
			await _sleep(0.2)
			await _snap("aim", 2)
			await Shot.click(self, target)
		2: # drag
			await Shot.move(self, at)
			await Shot.button(self, at, true)
			for k in 6:
				await Shot.move(self, at.lerp(target, (k + 1) / 6.0))
			await _snap("drag", 2)
			await Shot.button(self, target, false)
	await _sleep(0.12)
	await _snap("played", 4)
	for i in 20:
		if Game.view.room.t != "combat" or not Game.view.room.combat.hand.any(func(x: Dictionary) -> bool: return x.uid == uid):
			break
		await _sleep(0.1)
		if i == 19:
			printerr("PLAY: card was not played: %s, mode %d, held %s, locked %s, hover %s, at %s, popup %s, hand %d" % [card.card.name if is_instance_valid(card) else str(uid), plays % 3,
				hand.held.card.name if hand.held else "-", hand.locked, hand._hover.card.name if hand._hover else "-", at, Ui.has_popup(), hand._views.size()])
			await _snap("stuck", 5)
	await _sleep(0.25)
	await _snap("hit", 4)
	if Game.view.room.t != "combat":
		won += 1
		print("won fight ", won)

func _best(cv: Dictionary, hand: Hand) -> CardView:
	var threat := 0
	for e: Dictionary in cv.enemies:
		if e.intent != null and e.intent.damage != null:
			threat += int(e.intent.damage) * int(e.intent.times)
	var block := 0
	for a: Dictionary in cv.allies:
		if a.id == cv.me:
			block = a.block
	var best: CardView = null
	var top := -1.0
	for v in hand._views:
		if not v.card.playable or (v.card.targeting != "None" and hand.fight.targets(v.card.targeting).is_empty()):
			continue
		var score := randf()
		if v.card.kind == "Attack":
			score += 2.0
		if v.card.kind == "Power":
			score += 4.0
		if "Block" in v.card.text and threat > block + 3:
			score += 3.0
		if score > top:
			top = score
			best = v
	return best
