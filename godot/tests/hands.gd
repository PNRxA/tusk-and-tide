extends RefCounted
## Plays a fight with synthetic mouse and keyboard, the way a person would. Used by tour.gd.

const Shot := preload("res://tests/shot.gd")

var node: Node
## func(name: String, limit: int), may await.
var snap: Callable
var plays := 0
var turns := 0
## Cards that were still in the hand long after they had been played.
var misses := 0
## Cards that came back because a team-mate had just beaten their target.
var beaten := 0
## Milliseconds from the click until the server's answer reached the interface.
var latency: Array[int] = []
var social := false
var _tried := {}
var _clicked := 0
var _waiting_for := -1
## What happened during the current play, for the report of a miss.
var _story: Array[String] = []

func _init(n: Node, snap_: Callable) -> void:
	node = n
	snap = snap_
	Game.updated.connect(_on_update)

func _on_update(events: Array, _view: Dictionary) -> void:
	_story.append("%d got %s" % [Time.get_ticks_msec(), " ".join(events.map(func(e: Dictionary) -> String: return e.e))])
	for e: Dictionary in events:
		if e.e == "card_played" and Game.is_me(e.player) and int(e.card.uid) == _waiting_for:
			latency.append(Time.get_ticks_msec() - _clicked)
			_waiting_for = -1

func _note(hand: Hand, what: String) -> void:
	_story.append("%d %s: held %s, pressed %s, dragging %s" % [Time.get_ticks_msec(), what, hand.held.card.name if is_instance_valid(hand) and hand.held else "-", hand._pressed, hand._dragging])

func _on_play(card: Dictionary, target: int) -> void:
	_story.append("%d sent %s at %d" % [Time.get_ticks_msec(), card.name, target])

func _on_error(code: String, message: String) -> void:
	_story.append("%d refused %s: %s" % [Time.get_ticks_msec(), code, message])

func _sleep(t: float) -> void:
	await node.get_tree().create_timer(t).timeout

func press(text: String) -> bool:
	for b: Button in node.get_tree().root.find_children("*", "Button", true, false):
		if b.text == text and b.is_visible_in_tree() and not b.disabled:
			await Shot.click(node, b.get_global_rect().get_center())
			return true
	return false

## One action: a potion, a card or the end of the turn.
func act(shell: Node) -> void:
	var room := shell.get("room") as CombatScreen
	if room == null or room._hand == null:
		await _sleep(0.1)
		return
	var hand: Hand = room._hand
	if hand.locked or room._deferred > 0:
		await _sleep(0.15)
		return
	if await _potion(shell, room):
		return
	if social:
		social = false
		await _be_social(room)
		return
	var cv: Dictionary = Game.view.room.combat
	var card := _best(cv, hand)
	if card == null:
		await _end_turn(room)
		return
	if card.position.y < 250 or card.scale.x < 1.0 or not card.visible:
		await Shot.move(node, Vector2(320, 100))
		await _sleep(0.05)
		return
	await _play(room, hand, card)

func _end_turn(room: CombatScreen) -> void:
	turns += 1
	await snap.call("turn_end", 1)
	if turns % 2 == 0:
		await Shot.key(node, KEY_E)
	else:
		await Shot.click(node, room._end.get_global_rect().get_center())
	await _sleep(0.4)
	if is_instance_valid(room) and Game.view.get("room", {}).get("t") == "combat" and room._i_am_ready() and room._deferred == 0:
		await snap.call("waiting", 1)
		if turns % 3 == 0:
			# Take it back, then end the turn for good.
			await Shot.click(node, room._end.get_global_rect().get_center())
			await _sleep(0.4)
			if is_instance_valid(room) and not room._i_am_ready():
				await snap.call("unready", 1)
				await Shot.key(node, KEY_E)
				await _sleep(0.3)

func _play(room: CombatScreen, hand: Hand, card: CardView) -> void:
	plays += 1
	var uid: int = card.card.uid
	var title: String = card.card.name
	var targeted: bool = card.card.targeting != "None"
	var target := Vector2(320, 150)
	var goal := -1
	if targeted:
		goal = _weakest(room, card.card.targeting)
		target = room.unit_center(goal) + Vector2(0, 4)
	_waiting_for = uid
	_story = []
	if not hand.play.is_connected(_on_play):
		hand.play.connect(_on_play)
	if not Client.error.is_connected(_on_error):
		Client.error.connect(_on_error)
	var way := plays % 3
	if way == 0:
		await Shot.key(node, (KEY_0 + (hand._views.find(card) + 1) % 10) as Key)
		await snap.call("keyboard", 1)
		if targeted:
			for i in 8:
				if hand.held == null or hand._key_target == _weakest(room, card.card.targeting):
					break
				await Shot.key(node, KEY_RIGHT)
		_clicked = Time.get_ticks_msec()
		await Shot.key(node, KEY_ENTER)
	else:
		var at := _grip(hand, card)
		await Shot.move(node, at)
		await _sleep(0.1)
		if not is_instance_valid(card) or hand.locked or not hand._views.has(card):
			return
		if hand._hover != card:
			# The cards were still sliding.
			at = _grip(hand, card)
			await Shot.move(node, at)
		await snap.call("hover", 2)
		if way == 1:
			await Shot.click(node, at)
			_note(hand, "clicked at %s, card at %s" % [at, card.position if is_instance_valid(card) else "-"])
			await Shot.move(node, target)
			await snap.call("aim", 1)
			_note(hand, "aimed")
			_clicked = Time.get_ticks_msec()
			await Shot.click(node, target)
		else:
			await Shot.button(node, at, true)
			_note(hand, "pressed at %s, card at %s" % [at, card.position if is_instance_valid(card) else "-"])
			for k in 4:
				await Shot.move(node, at.lerp(target, (k + 1) / 4.0))
			_note(hand, "dragged")
			await snap.call("drag", 1)
			_clicked = Time.get_ticks_msec()
			await Shot.button(node, target, false)
	await snap.call("played", 2)
	var turn: int = Game.view.room.combat.turn if Game.view.room.t == "combat" else -1
	for i in 30:
		if Game.view.room.t != "combat" or Game.view.room.combat.turn != turn or Game.view.me.choice != null or _waiting_for != uid:
			return
		await _sleep(0.1)
	if _story.any(func(l: String) -> bool: return "refused bad_target" in l):
		# A team-mate was quicker: the target is gone, and the card came back.
		beaten += 1
		return
	misses += 1
	print("MISS: %s, way %d, held %s, locked %s, deferred %d, hover %s, popup %s, cards %d, pending %s, aimed %s at %s now %s" % [title, way, hand.held.card.name if hand.held else "-",
		hand.locked, room._deferred, hand._hover.card.name if hand._hover else "-", Ui.has_popup(), hand._views.size(), hand._pending, goal, target, room.unit_center(goal)])
	print("  story: ", " | ".join(_story))
	await snap.call("miss", 6)
	await Shot.button(node, Vector2(320, 100), true, MOUSE_BUTTON_RIGHT)
	await Shot.button(node, Vector2(320, 100), false, MOUSE_BUTTON_RIGHT)

## A visible bit of a card: the neighbour to the right may cover the rest.
func _grip(hand: Hand, card: CardView) -> Vector2:
	return hand._slot(hand._views.find(card)) - Hand.CARD / 2 + Vector2(14, 40)

func _weakest(room: CombatScreen, kind: String) -> int:
	var ids: Array = room.targets(kind)
	ids.sort_custom(func(a: int, b: int) -> bool: return room.units[a].hp < room.units[b].hp)
	return ids[0] if not ids.is_empty() else -1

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
		var score: float = randf() + {"Attack": 2.0, "Power": 4.0}.get(v.card.kind, 0.0)
		if "Block" in v.card.text and threat > block + 3:
			score += 3.0
		if score > top:
			top = score
			best = v
	return best

## The first potion not tried twice yet, through the top bar. In company every other one is given away.
func _potion(shell: Node, room: CombatScreen) -> bool:
	for i in Game.view.me.potions.size():
		var p: Variant = Game.view.me.potions[i]
		if p == null or not p.usable or int(_tried.get(p.id, 0)) > 1:
			continue
		_tried[p.id] = int(_tried.get(p.id, 0)) + 1
		await Shot.click(node, shell._bar.potion_rect(i).get_center())
		await _sleep(0.3)
		await snap.call("potion_menu", 1)
		if _tried.size() % 2 == 1:
			for q: Dictionary in Game.view.players:
				if not Game.is_me(q.id) and await press("Give to %s" % q.name):
					await _sleep(0.5)
					await snap.call("potion_given", 1)
					print("gave ", p.name, " to ", q.name, ": ", Game.view.me.potions[i] == null)
					return true
		if not await press("Drink"):
			await press("Throw")
		await _sleep(0.2)
		if p.targeting != "None" and room.aiming_potion():
			var at := room.unit_center(room.targets(p.targeting)[0])
			await Shot.move(node, at)
			await snap.call("potion_aim", 1)
			await Shot.click(node, at)
		await _sleep(0.5)
		return true
	return false

func _be_social(room: CombatScreen) -> void:
	var foe: int = room.targets("Enemy")[0]
	await Shot.button(node, room.unit_center(foe), true, MOUSE_BUTTON_MIDDLE)
	await Shot.button(node, room.unit_center(foe), false, MOUSE_BUTTON_MIDDLE)
	await Shot.key(node, KEY_T)
	for ch in "On three!":
		var k := InputEventKey.new()
		k.unicode = ch.unicode_at(0)
		k.pressed = true
		Input.parse_input_event(k)
		await node.get_tree().process_frame
	await _sleep(0.2)
	await Shot.key(node, KEY_ENTER)
	await Shot.key(node, KEY_G)
	await _sleep(0.2)
	await snap.call("wheel", 1)
	await Shot.click(node, Vector2(386, 150))
	await _sleep(0.4)
	await snap.call("social", 1)
	if Game.view.players.size() > 1:
		await Shot.click(node, Vector2(40, 58))
		await _sleep(0.4)
		await snap.call("inspect", 1)
		await Shot.key(node, KEY_ESCAPE)
		await _sleep(0.3)

## Median and worst answer time.
func latency_text() -> String:
	if latency.is_empty():
		return "no plays"
	var l := latency.duplicate()
	l.sort()
	return "median %d ms, 95%% %d ms, worst %d ms over %d plays" % [l[l.size() / 2], l[mini(l.size() * 95 / 100, l.size() - 1)], l[-1], l.size()]
