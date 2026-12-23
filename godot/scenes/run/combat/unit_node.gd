class_name UnitNode
extends Node2D
## One combatant on the stage: sprite, shadow, HP, statuses, intent. The origin is on the ground.

signal hovered(unit: UnitNode, on: bool)

var id := 0
var view := {}
var hero := false
var seat := -1
var coop := false
var home := Vector2.ZERO
var sprite: UnitSprite
var body: Node2D
var bar: HpBar
var hit: Control
var hp := 0
var block := 0
var gone := false
var _statuses := {}
var _status_box: HFlowContainer
var _rumble: RumbleBar
var _intent: HBoxContainer
var _intent_key := ""
var _name: Label
var _badge: TextureRect
var _target: NinePatchRect
var _hovering := false
var _time := randf() * 6.0
var _move: Tween
## Pixels above the ground: Altitude.
var lift := 0.0

static func make(v: Dictionary, seat_ := -1, coop_ := false) -> UnitNode:
	var u := UnitNode.new()
	u.seat = seat_
	u.coop = coop_
	u._setup(v)
	return u

func _setup(v: Dictionary) -> void:
	id = v.id
	hero = v.get("player") != null
	body = Node2D.new()
	add_child(body)
	sprite = UnitSprite.make(v.sprite)
	body.add_child(sprite)
	bar = HpBar.make(48)
	add_child(bar)
	_rumble = RumbleBar.make()
	add_child(_rumble)
	_status_box = HFlowContainer.new()
	_status_box.alignment = FlowContainer.ALIGNMENT_CENTER
	_status_box.add_theme_constant_override("h_separation", 2)
	_status_box.add_theme_constant_override("v_separation", 0)
	_status_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_status_box)
	_name = Ui.label(v.name, "text", Pal.PLAYER[seat % 4].lightened(0.45) if seat >= 0 else Pal.WHITE, 4)
	_name.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_name)
	_name.visible = coop and hero
	_intent = HBoxContainer.new()
	_intent.add_theme_constant_override("separation", 1)
	_intent.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_intent)
	_badge = Ui.icon(Assets.tex("ui/ready.png"))
	_badge.visible = false
	add_child(_badge)
	_target = NinePatchRect.new()
	_target.texture = Assets.tex("ui/target.png")
	for s in ["left", "top", "right", "bottom"]:
		_target.set("patch_margin_" + s, 8)
	_target.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_target.visible = false
	add_child(_target)
	hit = Control.new()
	hit.mouse_filter = Control.MOUSE_FILTER_PASS
	hit.mouse_entered.connect(func() -> void: hovered.emit(self, true))
	hit.mouse_exited.connect(func() -> void: hovered.emit(self, false))
	add_child(hit)
	move_child(hit, 0)
	_fit()
	sync(v)

## Arrange everything around the body.
func _fit() -> void:
	var b := sprite.bounds
	var width := clampi(int(b.size.x * 0.9) & ~1, 48, 130)
	bar.set_width(width)
	bar.position = Vector2(-width / 2.0, 4)
	var sw := maxi(width + 14, 70)
	_status_box.size = Vector2(sw, 14)
	_rumble.position = Vector2(-width / 2.0, 12)
	_rumble.size = Vector2(width, RumbleBar.H)
	_status_box.position = Vector2(-sw / 2.0, 18 if _rumble.visible else 15)
	_name.size = _name.get_minimum_size()
	_name.position = Vector2(-_name.size.x / 2, b.position.y - 15).round()
	hit.position = Vector2(b.position.x - 3, b.position.y - 3)
	hit.size = Vector2(b.size.x + 6, 20 - b.position.y)
	queue_redraw()

## A new body (boss phases).
func set_form(sprite_id: String, new_name: String) -> void:
	view = view.duplicate()
	view.sprite = sprite_id
	view.name = new_name
	_name.text = new_name
	sprite.set_sprite(sprite_id)
	_fit()

func place(pos: Vector2, animated: bool) -> void:
	if pos.round() == home:
		return
	home = pos.round()
	if _move:
		_move.kill()
	if animated:
		_move = create_tween()
		_move.tween_property(self, "position", home, 0.3).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	else:
		position = home

func head() -> Vector2:
	return Vector2(0, sprite.bounds.position.y - roundf(lift))

func chest() -> Vector2:
	return Vector2(0, sprite.bounds.position.y * 0.55 - lift).round()

## Bounds on the stage.
func rect() -> Rect2:
	return Rect2(position + sprite.bounds.position - Vector2(0, roundf(lift)), sprite.bounds.size)

## What belongs to it on the stage, piece by piece: body, bars, name and intent.
func space() -> Array[Rect2]:
	var all: Array[Rect2] = [rect(), Rect2(position + bar.position, Vector2(bar.size.x, 12))]
	if _statuses.size() > 0:
		all.append(Rect2(position + _status_box.position, _status_box.size))
	if _name.visible:
		all.append(Rect2(position + _name.position, _name.size))
	if _intent.get_child_count() > 0:
		all.append(intent_rect())
	return all

## Where the intent begins, on the stage and without its bobbing.
func crown() -> float:
	return position.y + _intent_y()

func _intent_y() -> float:
	var y := head().y - 20.0
	if _name.visible and not hero:
		y -= 13.0
	# The tallest bosses reach the bars at the top.
	return maxf(y, 46.0 - position.y)

func intent_rect() -> Rect2:
	return Rect2(position + _intent.position, _intent.size)

func alive() -> bool:
	return not gone and bool(view.get("alive", true))

## Everything as the view says.
func sync(v: Dictionary) -> void:
	if not view.is_empty() and view.sprite != v.sprite:
		set_form(v.sprite, v.name)
	view = v
	hp = v.hp
	block = v.block
	var ids := {}
	for s: Dictionary in v.statuses:
		ids[s.id] = true
		_put_status(s)
	for k: String in _statuses.keys():
		if not ids.has(k):
			_drop_status(k)
	_refresh_bar()
	if hero:
		show_down(not v.alive)
	set_intent(v.get("intent"))

func show_down(down: bool) -> void:
	sprite.set_ghost(down)
	sprite.speed = 0.0 if down else 1.0
	bar.visible = not down
	_status_box.visible = not down
	if down:
		_rumble.hide()

func _refresh_bar() -> void:
	bar.put(hp, view.max_hp, block, _amount("venom"), _amount("wool"))
	_rumble.put(_amount("rumble") if hero and not gone else 0)
	_status_box.position.y = 18 if _rumble.visible else 15

func _amount(sid: String) -> int:
	return int(_statuses[sid].status.amount) if _statuses.has(sid) else 0

func set_hp(n: int) -> void:
	hp = maxi(0, n)
	_refresh_bar()

func set_block(n: int) -> void:
	block = maxi(0, n)
	_refresh_bar()

func _put_status(s: Dictionary) -> StatusIcon:
	var i: StatusIcon = _statuses.get(s.id)
	if i == null:
		i = StatusIcon.make(s)
		_statuses[s.id] = i
		_status_box.add_child(i)
	else:
		i.set_status(s)
	return i

func _drop_status(k: String) -> void:
	if _statuses.has(k):
		_statuses[k].queue_free()
		_statuses.erase(k)

func change_status(s: Dictionary) -> void:
	if int(s.amount) == 0:
		_drop_status(s.id)
	else:
		_put_status(s).pulse()
	_refresh_bar()

func status_view(sid: String) -> Dictionary:
	return _statuses[sid].status if _statuses.has(sid) else {}

func set_intent(i: Variant) -> void:
	var key := JSON.stringify(i)
	if key == _intent_key:
		return
	_clear_intent()
	_intent_key = key
	if i == null:
		return
	_intent.add_child(Ui.icon(Assets.intent(i.kind)))
	if i.get("damage") != null:
		var t := str(i.damage)
		if int(i.times) > 1:
			t += "x%d" % i.times
		var l := Ui.label(t, "title", Pal.WHITE, 3)
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_intent.add_child(l)
	_intent.reset_size()
	if is_inside_tree() and not Fx.reduced:
		_intent.modulate.a = 0.0
		create_tween().tween_property(_intent, "modulate:a", 1.0, 0.25)

func hide_intent() -> void:
	_clear_intent()

func _clear_intent() -> void:
	_intent_key = "?"
	for c in _intent.get_children():
		_intent.remove_child(c)
		c.queue_free()

func set_ready(on: bool) -> void:
	_badge.visible = on and coop and hero and alive()

func set_hover(on: bool) -> void:
	_hovering = on
	_name.visible = on or (coop and hero)
	_outline()

func _outline() -> void:
	var c := Color.TRANSPARENT
	if _target.visible and _target.modulate.a == 1.0:
		c = Pal.GOLD
	elif _hovering:
		c = Pal.WHITE
	sprite.set_outline(c)

## Corner marks: may be picked / is picked.
func set_target(on: bool, picked := false) -> void:
	_target.visible = on
	_target.modulate = Color.WHITE if picked else Color(1, 1, 1, 0.5)
	_outline()

func sections() -> Array:
	var out := []
	var i: Variant = view.get("intent")
	if i != null and alive():
		out.append({"title": i.name, "text": i.text, "icon": Assets.intent(i.kind), "color": Pal.EMBER})
	for k: String in _statuses:
		out.append(_statuses[k].section())
	if hero or out.is_empty():
		out.push_front({"title": view.name, "text": "Down until the fight is won." if hero and not alive() else "", "color": Pal.TEXT if seat < 0 else Pal.PLAYER[seat % 4].lightened(0.3)})
	return out

func _process(delta: float) -> void:
	_time += delta
	_fly(delta)
	var bob := 0.0 if Fx.reduced else roundf(sin(_time * 2.6) * 1.6)
	_intent.position = Vector2(roundf(-_intent.size.x / 2), _intent_y() + bob)
	_badge.position = Vector2(roundf(_name.size.x / 2) + 1, _name.position.y + 1)
	if _target.visible:
		var g := 5.0 if Fx.reduced else roundf(absf(sin(_time * 5.0)) * 2.0) + 4.0
		_target.position = sprite.bounds.position - Vector2(g, g + roundf(lift))
		_target.size = sprite.bounds.size + Vector2(g, g) * 2.0

func altitude() -> int:
	return int(_statuses.altitude.status.amount) if _statuses.has("altitude") else 0

## Whoever has Altitude hovers, higher with every stack.
func _fly(delta: float) -> void:
	var n := altitude()
	var goal := 6.0 + minf(n, 10) * 2.4 if n > 0 and alive() and not gone else 0.0
	if goal == 0.0 and lift == 0.0:
		return
	lift = goal if Fx.reduced or absf(lift - goal) < 0.3 else lerpf(lift, goal, 1.0 - exp(-delta * 7.0))
	sprite.rest = "cast" if lift > 4.0 else "idle"
	var sway := sin(_time * 3.1) * 1.8 if goal > 0.0 and not Fx.reduced else 0.0
	# A dive moves the body down by as much as it was up.
	sprite.position.y = -roundf(maxf(lift + sway, body.position.y))
	_name.position.y = sprite.bounds.position.y - 15.0 - roundf(lift)
	hit.position.y = sprite.bounds.position.y - 3.0 - roundf(lift)
	hit.size.y = 20.0 - sprite.bounds.position.y + roundf(lift)
	queue_redraw()

func _draw() -> void:
	var w := roundi(sprite.bounds.size.x * 0.46 * (1.0 - lift * 0.012))
	if lift > 5.0:
		# The air it stands on.
		for i in 3:
			var k := fposmod(_time * 0.9 + i / 3.0, 1.0) if not Fx.reduced else (i + 0.5) / 3.0
			var half := roundf(6.0 + 12.0 * k)
			var y := -roundf((lift - 3.0) * (1.0 - k))
			draw_rect(Rect2(-half, y, half * 0.7, 1), Color(Pal.WHITE, 0.55 * (1.0 - k)))
			draw_rect(Rect2(roundf(half * 0.3), y + 1, half * 0.7, 1), Color(Pal.WHITE, 0.4 * (1.0 - k)))
	for i in range(-5, 5):
		var r := roundf(sqrt(1.0 - pow((i + 0.5) / 5.0, 2.0)) * w)
		draw_rect(Rect2(-r, i, r * 2, 1), Color(Pal.NIGHT, 0.38))

# ------------------------------------------------------------------ motion

## Dash towards the opponents and back. Returns when the blow should land.
func lunge(speed: float, far := 18.0) -> void:
	sprite.speed = speed
	sprite.play("attack")
	var d := far if hero else -far
	var t := create_tween()
	t.tween_property(body, "position:x", -d * 0.3, 0.09 / speed).set_ease(Tween.EASE_OUT)
	t.tween_property(body, "position:x", d, 0.08 / speed).set_ease(Tween.EASE_IN)
	t.tween_interval(0.1 / speed)
	t.tween_property(body, "position:x", 0.0, 0.22 / speed).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	await get_tree().create_timer(0.17 / speed).timeout

## A heavy step: up a little, down a lot. Returns when the foot lands.
func stomp(speed: float, weight := 1) -> void:
	sprite.speed = speed
	sprite.play("attack")
	var t := create_tween()
	t.tween_property(body, "position", Vector2(8, -16), 0.17 / speed).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	t.tween_property(body, "position", Vector2(16, 0), 0.07 / speed).set_ease(Tween.EASE_IN)
	t.tween_interval(0.12 / speed)
	t.tween_property(body, "position:x", 0.0, 0.25 / speed).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	await get_tree().create_timer(0.24 / speed).timeout
	Audio.sfx("stomp")
	Fx.shake(2.5 + maxi(weight, 1) * 1.4)
	for side in [-1, 1]:
		Fx.burst(self, Vector2(16 + side * 16, 0), [Pal.WHITE, Color("dcc6a0"), Color("988d95")], {"count": 9 + maxi(weight, 1) * 4, "speed": 90.0, "gravity": 110.0, "box": Vector2(8, 2), "dir": Vector2(side, -0.8), "spread": 35.0})

## The ground shook.
func hop() -> void:
	if Fx.reduced or gone:
		return
	var t := create_tween()
	t.tween_property(body, "position:y", -5.0, 0.06).set_ease(Tween.EASE_OUT)
	t.tween_property(body, "position:y", 0.0, 0.08).set_ease(Tween.EASE_IN)

func cast(speed: float) -> void:
	sprite.speed = speed
	sprite.play("cast")
	var t := create_tween()
	t.tween_property(body, "position:y", -5.0, 0.09 / speed).set_ease(Tween.EASE_OUT)
	t.tween_property(body, "position:y", 0.0, 0.12 / speed).set_ease(Tween.EASE_IN)
	await get_tree().create_timer(0.12 / speed).timeout

## Up, then down on somebody at `to` (on the stage), or on the spot if INF. Returns when it lands.
func dive(speed: float, to := Vector2.INF) -> void:
	sprite.speed = speed
	sprite.play("cast")
	var z := z_index
	z_index = 8
	var down := lift
	var at := Vector2(to.x - position.x - signf(to.x - position.x) * 34.0, down) if to != Vector2.INF else Vector2(0, down)
	var t := create_tween()
	t.tween_property(body, "position", Vector2(-10 if to != Vector2.INF else 0, -20), 0.16 / speed).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	t.tween_callback(sprite.play.bind("attack"))
	t.tween_property(body, "position", at.round(), 0.12 / speed).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	t.tween_interval(0.12 / speed)
	t.tween_property(body, "position:x", 0.0, 0.3 / speed).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN_OUT)
	t.parallel().tween_property(body, "position:y", 0.0, 0.3 / speed).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	t.tween_property(self, "z_index", z, 0.0)
	await get_tree().create_timer(0.28 / speed).timeout
	Fx.burst(self, Vector2(at.x, 0), [Pal.WHITE, Color("dcc6a0"), Color("988d95")], {"count": 10 + int(down), "speed": 60.0 + down * 2.0, "gravity": 60.0, "box": Vector2(16, 2), "dir": Vector2.UP, "spread": 80.0})
	Fx.shake(2.0 + down * 0.12)

func recoil(amount: int) -> void:
	sprite.play("hurt")
	sprite.flash(Color.WHITE)
	var d := clampf(4.0 + amount * 0.25, 4.0, 14.0) * (-1.0 if hero else 1.0)
	var t := create_tween()
	t.tween_property(body, "position:x", d, 0.04)
	t.tween_property(body, "position:x", 0.0, 0.2).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)

func _hide_ui() -> void:
	for c: CanvasItem in [bar, _rumble, _status_box, _intent, _name, _target, _badge]:
		c.visible = false
	hit.mouse_filter = Control.MOUSE_FILTER_IGNORE

func die(boss: bool) -> void:
	gone = true
	_hide_ui()
	sprite.speed = 0.0
	var mid := sprite.bounds.get_center()
	if boss:
		for i in 6:
			sprite.flash(Color.WHITE, 0.12)
			Fx.shake(4.0)
			Fx.burst(self, mid + Vector2(randf_range(-40, 40), randf_range(-30, 30)), [Pal.WHITE, Pal.GOLD, Pal.EMBER], {"count": 18})
			await get_tree().create_timer(0.16).timeout
	Fx.burst(self, mid, [Pal.WHITE, Pal.GOLD, Pal.EMBER, Color("6b1f52")], {"count": 60 if boss else 26, "box": sprite.bounds.size * 0.3, "speed": 120.0, "life": 0.8})
	await sprite.dissolve(1.1 if boss else 0.55)
	queue_free()

func flee() -> void:
	gone = true
	_hide_ui()
	sprite.scale.x = -1
	var t := create_tween()
	t.tween_property(self, "position:x", position.x + 260, 0.6).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
	await t.finished
	queue_free()
