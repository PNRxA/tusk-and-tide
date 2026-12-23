class_name Hand
extends Control
## My cards. Handles hovering, dragging, clicking and the keyboard; asks the fight to play them.
## Cards are matched by uid, so `sync` can be called at any time with the newest hand.

signal play(card: Dictionary, target: int)

const TOP := 256.0
const PLAY_LINE := 236.0
const CENTER := 304.0
const WIDTH := 500.0
const CARD := Vector2(78, 108)

## The combat screen.
var fight: CombatScreen
var pointer := Vector2.ZERO
var held: CardView
var locked := false: set = set_locked
var _views: Array[CardView] = []
var _by_uid := {}
## uid -> ms: played, but the server has not answered yet.
var _pending := {}
var _zoom: CardView
var _hover: CardView
var _press_at := Vector2.ZERO
var _pressed := false
var _held_at := 0
var _dragging := false
## Where the pointer was when it last chose the zoomed card.
var _looked_at := Vector2.INF
var _keyboard := false
var _key_target := -1
## Whom the held card is over, as far as the screen shows it.
var _over := -1
## Cards are being picked with the arrows or a gamepad: which one, else -1.
var _pick := -1

func _init() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_MOUSE_EXIT and is_node_ready():
		_set_hover(null)

func set_locked(on: bool) -> void:
	if on == locked:
		return
	locked = on
	if on:
		cancel()
		_set_hover(null)
	refresh()

## Bring the hand in line with `hand`. Cards whose uid is in `exhausted` burn, others go to the discard pile.
func sync(hand: Array, exhausted := {}) -> void:
	var now := Time.get_ticks_msec()
	var keep := {}
	var order: Array[CardView] = []
	var drawn := 0
	for c: Dictionary in hand:
		if _pending.has(c.uid) and now - int(_pending[c.uid]) < 1500:
			continue
		_pending.erase(c.uid)
		keep[c.uid] = true
		var v: CardView = _by_uid.get(c.uid)
		if v == null:
			v = CardView.make(c)
			v.mouse_filter = MOUSE_FILTER_IGNORE
			add_child(v)
			v.position = fight.draw_pos() - CARD / 2
			v.scale = Vector2(0.25, 0.25)
			v.set_meta("wait", drawn * 0.06)
			_by_uid[c.uid] = v
			drawn += 1
		elif v.card.hash() != c.hash():
			v.set_card(c)
			if _hover == v:
				_make_zoom()
			if held == v:
				_look(_target_now())
		order.append(v)
	for u: int in _pending.keys():
		if not hand.any(func(c: Dictionary) -> bool: return c.uid == u):
			_pending.erase(u)
	for uid: int in _by_uid.keys():
		if not keep.has(uid):
			remove(uid, exhausted.has(uid))
	_views = order
	if _pick >= 0 and held == null and not locked:
		_browse.call_deferred(0)
	for i in mini(drawn, 5):
		get_tree().create_timer(0.02 + i * 0.07).timeout.connect(Audio.sfx.bind("card_draw", 0.0, 0.94 + i * 0.03))
	for i in _views.size():
		move_child(_views[i], i)
	refresh()

func refresh() -> void:
	for v in _views:
		var on: bool = v.card.playable and not locked
		v.glow = Color.TRANSPARENT if not on else (Pal.GOLD if v.card.glow else Color(Pal.BLUE_LIGHT, 0.85))
		v.set_dim(not v.card.playable)

func any_playable() -> bool:
	return _views.any(func(v: CardView) -> bool: return v.card.playable)

## The server has seen this play, so from now on its hand is right about the card (it may have come straight back).
func answered(uid: int) -> void:
	_pending.erase(uid)

## The server said no: allow the cards to come back.
func forgive() -> void:
	_pending.clear()

func remove(uid: int, burn := false) -> void:
	var v: CardView = _by_uid.get(uid)
	if v == null:
		return
	if held == v:
		cancel()
	if _hover == v:
		_set_hover(null)
	_by_uid.erase(uid)
	_views.erase(v)
	fight.send_off(v, "Exhaust" if burn else "Discard")

## The turn is over: the rest goes to the discard pile, one after the other.
func drop_all_but(kept: Dictionary) -> void:
	cancel()
	_set_hover(null)
	for v: CardView in _views.duplicate():
		# The same card may have been drawn again by now: that one stays.
		if is_instance_valid(v) and not kept.has(v.card.uid) and _by_uid.get(v.card.uid) == v:
			remove(v.card.uid)
			if not is_inside_tree():
				return
			await get_tree().create_timer(0.03).timeout

## Played without my hands (or on another copy of the game): hand it over like a normal play.
func remove_for_play(uid: int) -> void:
	var v: CardView = _by_uid.get(uid)
	if v:
		if held == v:
			cancel()
		if _hover == v:
			_set_hover(null)
		_by_uid.erase(uid)
		_views.erase(v)
		fight.fly_played(v)

func _slot(i: int) -> Vector2:
	var n := _views.size()
	var step := minf(CARD.x - 4.0, (WIDTH - CARD.x) / maxf(1.0, n - 1.0))
	var off := i - (n - 1) / 2.0
	var x := CENTER + off * step
	var t := off / maxf(1.0, n / 2.0)
	var h := _views.find(_hover) if _hover else -1
	if h >= 0 and i != h:
		x += signf(i - h) * maxf(0.0, 119.0 - step * absi(i - h)) * 0.4
	return Vector2(x, TOP + 54.0 + t * t * 9.0).round()

func _process(delta: float) -> void:
	var k := 1.0 - exp(-delta * 16.0)
	for i in _views.size():
		var v := _views[i]
		var w: float = v.get_meta("wait", 0.0)
		if w > 0.0:
			v.set_meta("wait", w - delta)
			continue
		var to := _slot(i) - CARD / 2
		if v == held:
			to = (pointer if _dragging and not _needs_target(v) else Vector2(CENTER, 244.0)) - CARD / 2
			v.position = v.position.lerp(to, 1.0 - exp(-delta * 30.0))
		else:
			v.position = v.position.lerp(to, k)
			if v.position.distance_squared_to(to) < 0.6:
				v.position = to
		v.scale = v.scale.lerp(Vector2.ONE, k) if v.scale.x < 0.98 else Vector2.ONE
	if held and _needs_target(held):
		var t := _target_now()
		if t != _over:
			fight.mark_targets(held.card.targeting, t)
			_look(t)
		fight.show_aim(held.position + Vector2(39, 10), pointer, t)

## The held card reads as it would hit `target`, whose damage is shown there, too. -1 for nobody.
func _look(target: int) -> void:
	_over = target
	var at := {}
	for a: Dictionary in held.card.get("aimed", []):
		if a.unit == target:
			at = a
	held.show_text(at.get("text", held.card.text))
	fight.show_hits(target, at.get("hits", []))

func _needs_target(v: CardView) -> bool:
	return v.card.targeting != "None"

func _target_now() -> int:
	if _keyboard:
		return _key_target if fight.targets(held.card.targeting).has(_key_target) else -1
	var t := fight.unit_at(pointer, held.card.targeting)
	return t if t >= 0 or pointer.y > PLAY_LINE else fight.unit_near(pointer, held.card.targeting)

# ------------------------------------------------------------------ hover

## The card on top at `p`: the lifted one where it is drawn, then the one shown large, then the last in the row.
func _card_at(p: Vector2) -> CardView:
	if held and Rect2(held.position, CARD).has_point(p):
		return held
	if p.y < TOP - 2.0:
		return null
	# Where cards belong counts, not where they fly: while the hand is dealt a click takes the card that lands there.
	# The zoomed card keeps the pointer for a while, and for as long as the pointer rests: cards that a team-mate
	# hands me push the others aside, and a press must take the one that is shown large.
	if _hover and p.distance_to(_looked_at) < 4.0:
		return _hover
	if _hover and absf(p.x - _slot(_views.find(_hover)).x) < 30.0:
		_looked_at = p
		return _hover
	for i in range(_views.size() - 1, -1, -1):
		if _views[i] != held and Rect2(_slot(i) - CARD / 2, CARD).grow_individual(1, 1, 1, 12).has_point(p):
			return _views[i]
	return null

func _set_hover(v: CardView) -> void:
	if v == _hover:
		return
	if _hover:
		_hover.visible = true
	_hover = v
	if _zoom:
		_zoom.queue_free()
		_zoom = null
		Ui.hide_tip(self)
	if v:
		Audio.sfx("card_hover")
		_make_zoom()

func _make_zoom() -> void:
	if _zoom:
		_zoom.queue_free()
	_zoom = CardView.make(_hover.card, 2)
	_zoom.mouse_filter = MOUSE_FILTER_IGNORE
	_zoom.z_index = 20
	_zoom.glow = _hover.glow
	add_child(_zoom)
	_hover.visible = false
	_zoom.position = Vector2(clampf(_slot(_views.find(_hover)).x, 80.0, 560.0) - 78.0, 144.0).round()
	Ui.show_tip(Rect2(_zoom.position, Vector2(156, 216)), Ui.card_sections(_hover.card), self)

# ------------------------------------------------------------------ input

func _input(e: InputEvent) -> void:
	if Ui.has_popup() or fight.aiming_potion():
		_set_hover(null)
		return
	if not e is InputEventMouse and held:
		# While a card is up, Enter and Esc belong to it.
		_key(e)
	elif e is InputEventMouseMotion:
		pointer = e.position
		_keyboard = false
		_pick = -1
		if held:
			if _pressed and pointer.distance_to(_press_at) > 7.0:
				_dragging = true
			fight.mark_targets(held.card.targeting, _target_now())
		else:
			var at := null if locked or _over_gui() else _card_at(pointer)
			if at != _hover:
				_looked_at = pointer
			_set_hover(at)
	elif e is InputEventMouseButton:
		pointer = e.position
		if e.button_index == MOUSE_BUTTON_RIGHT and e.pressed and held:
			cancel()
			get_viewport().set_input_as_handled()
		elif e.button_index == MOUSE_BUTTON_LEFT:
			if e.pressed:
				_press()
			else:
				_release()

func _press() -> void:
	if held:
		if _over_gui():
			return	# "Got it", End Turn: the button gets the click
		# Second click of click-to-target. A quick one is for the card the first click lifted out from under it.
		var other := held if _double_click() else _card_at(pointer)
		if other == null or other == held:
			_try_play(true)
			get_viewport().set_input_as_handled()
			return
		cancel()
	var v := null if locked or _over_gui() else _card_at(pointer)
	if v:
		get_viewport().set_input_as_handled()
		_pressed = true
		_dragging = false
		_press_at = pointer
		_hold(v)

## Buttons near the hand win over cards.
func _over_gui() -> bool:
	return get_viewport().gui_get_hovered_control() is BaseButton

func _hold(v: CardView) -> bool:
	if not v.card.playable:
		Audio.sfx("ui_error")
		fight.say(str(v.card.why) if v.card.get("why") else "Cannot be played")
		_pressed = false
		return false
	_set_hover(null)
	held = v
	_over = -1
	_held_at = Time.get_ticks_msec()
	v.set_meta("wait", 0.0)
	v.z_index = 25
	Audio.sfx("card_hover", 4.0)
	fight.mark_targets(v.card.targeting, -1)
	return true

func _release() -> void:
	var was := _pressed
	_pressed = false
	if was and held and _dragging:
		get_viewport().set_input_as_handled()
		_try_play(false)

func _try_play(clicked: bool) -> void:
	if _needs_target(held):
		var t := _target_now()
		if t >= 0:
			_go(t)
		elif not clicked or pointer.y > TOP:
			cancel()
	elif pointer.y < PLAY_LINE or (clicked and (Rect2(held.position, CARD).has_point(pointer) or _double_click())):
		_go(-1)
	else:
		cancel()

## Two quick clicks on a card play it, though it has left its place by the second one.
func _double_click() -> bool:
	return Time.get_ticks_msec() - _held_at < 400 and pointer.distance_to(_press_at) < 6.0

func _go(target: int) -> void:
	var v := held
	held = null
	_dragging = false
	_keyboard = false
	v.z_index = 0
	fight.end_aim()
	_pending[v.card.uid] = Time.get_ticks_msec()
	_by_uid.erase(v.card.uid)
	_views.erase(v)
	fight.fly_played(v)
	play.emit(v.card, target)

func cancel() -> void:
	if held:
		held.z_index = 0
		held.show_text(held.card.text)
		held = null
		fight.end_aim()
	_dragging = false
	_pressed = false
	_keyboard = false

func _unhandled_input(e: InputEvent) -> void:
	if not e is InputEventMouse and held == null and not Ui.has_popup() and not fight.aiming_potion():
		_key(e)

func _key(e: InputEvent) -> void:
	if not e.is_pressed() or e.is_echo():
		return
	for i in 10:
		if e.is_action_pressed("card_%d" % (i + 1)):
			get_viewport().set_input_as_handled()
			if locked or i >= _views.size():
				return
			var v := _views[i]
			if held == v:
				_confirm_key()
				return
			cancel()
			if _hold(v):
				_keyboard = true
				_key_target = -1
				pointer = v.position + Vector2(39, -20)
				if _needs_target(v):
					_step_target(0)
			return
	if held == null:
		if locked or _views.is_empty():
			return
		if Net.hit(e, "ui_right"):
			_browse(1)
		elif Net.hit(e, "ui_left"):
			_browse(-1)
		elif Net.hit(e, "ui_accept") and _pick >= 0 and _hover:
			var v := _hover
			if _hold(v):
				_keyboard = true
				_key_target = -1
				pointer = v.position + Vector2(39, -20)
				if _needs_target(v):
					_step_target(0)
		else:
			return
		get_viewport().set_input_as_handled()
		return
	if Net.hit(e, "ui_cancel"):
		cancel()
		if _pick >= 0:
			_browse(0)
	elif Net.hit(e, "ui_accept"):
		_confirm_key()
	elif Net.hit(e, "ui_right") or Net.hit(e, "ui_focus_next"):
		_step_target(1)
	elif Net.hit(e, "ui_left"):
		_step_target(-1)
	else:
		return
	get_viewport().set_input_as_handled()

## Look at the next card along; 0 = the same place again, after the hand changed.
func _browse(d: int) -> void:
	if _views.is_empty() or locked or held or Ui.has_popup():
		return
	if _pick < 0:
		_pick = 0 if d > 0 else _views.size() - 1
	else:
		_pick = posmod(_pick + d, _views.size()) if d != 0 else mini(_pick, _views.size() - 1)
	_looked_at = Vector2.INF
	_set_hover(_views[_pick])

## Stop picking (the arrows went to the potions).
func rest_pick() -> void:
	_pick = -1
	_set_hover(null)

func _step_target(d: int) -> void:
	var ids := fight.targets(held.card.targeting)
	if ids.is_empty():
		return
	_keyboard = true
	var i := ids.find(_key_target)
	_key_target = ids[0 if i < 0 else posmod(i + d, ids.size())]
	pointer = fight.unit_center(_key_target)
	fight.mark_targets(held.card.targeting, _key_target)

func _confirm_key() -> void:
	if not _needs_target(held):
		_go(-1)
	elif fight.targets(held.card.targeting).has(_key_target):
		_go(_key_target)
