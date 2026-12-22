extends Node
## Clicks cards while the hand is still being dealt, a little later every time, and expects every one to be played.
##   TT_DEV_BOOST=hp=9000 xvfb-run -a godot --path godot res://tests/deal.tscn -- --profile=DEAL --out=/tmp/dir [--turns=60] [--speed=1] [--class=Hyrax]
## Exits 0 when nothing was lost.

const Shot := preload("res://tests/shot.gd")
const WAYS := ["click twice", "click and point", "drag", "keyboard", "double-click"]

var opt := {}
var _played := {}
var _errors := []
var _lost := 0
var _tries := 0

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	get_tree().current_scene = null
	Engine.time_scale = float(opt.get("speed", "1"))
	Client.error.connect(func(code: String, m: String) -> void: _errors.append("%s: %s" % [code, m]))
	Game.updated.connect(func(events: Array, _v: Dictionary) -> void:
		if opt.has("trace"):
			print("  ", Time.get_ticks_msec(), " ", events.map(func(e: Dictionary) -> String: return e.e + (":" + str(e.card.name) if e.e == "card_played" else "")))
		for e: Dictionary in events:
			if e.e == "card_played" and Game.is_me(e.player):
				_played[int(e.card.uid)] = true)
	_run.call_deferred()

func wait(t: float) -> void:
	await get_tree().create_timer(t, true, false, true).timeout

func _run() -> void:
	TtProfile.set_player_name("Deal")
	TtProfile.set_setting("seen_howto", true)
	TtProfile.set_setting("hints_seen", ["intent", "block", "end_turn", "card"])
	TtClient.forget_local_save()
	Client.play_solo(opt.get("class", "Hyrax"), 0, opt.get("seed", "DEAL"))
	while Game.view.is_empty() or Game.view.room.t != "combat" or not _room():
		_walk()
		await wait(0.4)
	var turns := int(opt.get("turns", "60"))
	for i in turns:
		if Game.view.room.t != "combat":
			print("the fight is over")
			break
		await _turn(i)
	print("DEAL: %d tries, %d lost, refusals: %s" % [_tries, _lost, _errors])
	Client.disconnect_from_server()
	TtClient.forget_local_save()
	Audio.quit_game(mini(_lost, 1))

func _room() -> CombatScreen:
	var s := get_tree().current_scene
	return s.get("room") as CombatScreen if s else null

func _walk() -> void:
	var v := Game.view
	if v.is_empty():
		return
	if v.me.choice != null:
		Client.choose(range(maxi(1, int(v.me.choice.min))))
	elif v.room.t == "map":
		Client.vote_node(v.map.options[0])
	elif v.room.t == "event" and not v.room.done:
		Client.pick_event_option(v.room.options.size() - 1)
	elif v.room.t != "combat":
		Client.proceed()

func _turn(i: int) -> void:
	var room := _room()
	var hand: Hand = room._hand
	# A new hand is on its way as soon as nothing is locked.
	while is_instance_valid(room) and (hand.locked or room._deferred > 0 or hand._views.is_empty()):
		await get_tree().process_frame
	if not is_instance_valid(room):
		return
	var offset := (i * 37) % 420
	var way: String = WAYS[i % WAYS.size()]
	await wait(offset / 1000.0)
	# Some cards ask something back. The question has to be on the screen; it is not what is tested here.
	if Game.view.me.choice != null:
		await wait(1.0)
		if not Ui.has_popup() and Game.view.me.choice != null:
			_lost += 1
			print("LOST turn %d: a choice is pending, but nothing asks for it" % Game.view.room.combat.turn)
		while Game.view.me.choice != null:
			Client.choose(range(maxi(1, int(Game.view.me.choice.min))))
			await wait(0.4)
		await _pass(room)
		return
	var picks := range(hand._views.size()).filter(func(k: int) -> bool: return hand._views[k].card.playable and hand._views[k].card.targeting == "None")
	if picks.is_empty() or Ui.has_popup():
		Ui.close_all()
		await _pass(room)
		return
	var k: int = picks[i % picks.size()]
	var card := hand._views[k]
	var uid := int(card.card.uid)
	# Where the card ends up, on the part that no neighbour covers.
	var at := hand._slot(k) - Hand.CARD / 2 + Vector2(14, 40)
	var said := _errors.size()
	if opt.has("trace"):
		print(Time.get_ticks_msec(), " ", way, " ", card.card.name)
	_tries += 1
	match way:
		"click twice":
			await Shot.click(self, at)
			await wait(0.45)
			await Shot.click(self, hand.held.position + Vector2(39, 50) if hand.held else at)
		"click and point":
			await Shot.click(self, at)
			await Shot.click(self, Vector2(320, 150))
		"double-click":
			for n in 2:
				await Shot.click(self, at)
		"drag":
			await Shot.move(self, at)
			await Shot.button(self, at, true)
			for n in 3:
				await Shot.move(self, at.lerp(Vector2(320, 150), (n + 1) / 3.0))
			await Shot.button(self, Vector2(320, 150), false)
		"keyboard":
			await Shot.key(self, (KEY_0 + (k + 1) % 10) as Key)
			await Shot.key(self, KEY_ENTER)
	var end := Time.get_ticks_msec() + 2500
	while not _played.has(uid) and Time.get_ticks_msec() < end:
		await get_tree().process_frame
	if not _played.has(uid):
		_lost += 1
		print("LOST turn %d: %s, %s after %d ms, held %s, hand %s, refused %s" % [Game.view.room.combat.turn, card.card.name if is_instance_valid(card) else "?", way, offset,
			hand.held.card.name if hand.held else "-", hand._views.map(func(v: CardView) -> String: return v.card.name), _errors.slice(said)])
		await Shot.click(self, Vector2(320, 100), MOUSE_BUTTON_RIGHT)
	_played.clear()
	await _pass(room)

func _pass(room: CombatScreen) -> void:
	await wait(0.05)
	if is_instance_valid(room) and Game.view.room.t == "combat" and Game.view.me.choice == null:
		var turn: int = Game.view.room.combat.turn
		await Shot.key(self, KEY_E)
		var end := Time.get_ticks_msec() + 4000
		while Game.view.room.t == "combat" and Game.view.room.combat.turn == turn and Time.get_ticks_msec() < end:
			await get_tree().process_frame
