extends Node
## Screen shake, flashes, floating text and pixel particles. Honours the "reduced_motion" setting.

var reduced := false
## The node that shakes. The combat screen sets its stage; nothing shakes without one.
var shaker: CanvasItem
var _shake := 0.0
var _flash: ColorRect
var _flash_tween: Tween
var _freeze_until := 0

func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	reduced = bool(TtProfile.setting("reduced_motion", false))
	var layer := CanvasLayer.new()
	layer.layer = 60
	add_child(layer)
	_flash = ColorRect.new()
	_flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_flash.visible = false
	layer.add_child(_flash)

func set_reduced(on: bool) -> void:
	reduced = on
	TtProfile.set_setting("reduced_motion", on)

## `strength` in pixels.
func shake(strength: float) -> void:
	if not reduced and TtProfile.setting("screen_shake", true):
		_shake = minf(maxf(_shake, strength), 9.0)

func _process(delta: float) -> void:
	if not is_instance_valid(shaker):
		_shake = 0.0
		return
	if _shake <= 0.0:
		return
	_shake = maxf(0.0, _shake - delta * (10.0 + _shake * 5.0))
	var o := Vector2(randf_range(-_shake, _shake), randf_range(-_shake, _shake)).round() if _shake > 0.4 else Vector2.ZERO
	shaker.set("position", o)

func flash(color: Color, strength := 0.4, time := 0.25) -> void:
	if reduced:
		strength *= 0.35
	if _flash_tween:
		_flash_tween.kill()
	_flash.visible = true
	_flash.color = Color(color, strength)
	_flash_tween = create_tween()
	_flash_tween.tween_property(_flash, "color:a", 0.0, time)
	_flash_tween.tween_callback(_flash.hide)

## A number or word that pops up at `pos` (local to `parent`) and drifts away.
## `style`: "big" (damage), "num", "word".
func float_text(parent: Node, pos: Vector2, text: String, color: Color, style := "num", drift := Vector2.INF) -> Label:
	var l := Ui.label(text, {"big": "huge", "num": "title", "word": "text"}.get(style, "title"), color, 6 if style == "big" else 4)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.z_index = 50
	parent.add_child(l)
	var size := l.get_minimum_size()
	l.size = size
	l.pivot_offset = (size / 2).round()
	l.position = (pos - size / 2).round()
	if drift == Vector2.INF:
		drift = Vector2(randf_range(-14, 14), -26) if style != "word" else Vector2(0, -20)
	var life := 0.95 if style != "word" else 1.15
	var t := l.create_tween().set_parallel()
	if not reduced:
		l.scale = Vector2(2, 2)
		t.tween_property(l, "scale", Vector2.ONE, 0.09)
	t.tween_property(l, "position", (l.position + drift).round(), life).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUINT)
	t.tween_property(l, "modulate:a", 0.0, 0.3).set_delay(life - 0.3)
	t.chain().tween_callback(l.queue_free)
	return l

## A one-off burst of square pixels. opts: count, speed, gravity, life, size, spread (degrees), dir.
func burst(parent: Node, pos: Vector2, colors: Array, opts := {}) -> void:
	var p := CPUParticles2D.new()
	p.position = pos.round()
	p.z_index = int(opts.get("z", 40))
	p.one_shot = true
	p.explosiveness = float(opts.get("explosive", 0.95))
	p.amount = maxi(1, int(opts.get("count", 14)) / (3 if reduced else 1))
	p.lifetime = float(opts.get("life", 0.55))
	p.direction = opts.get("dir", Vector2.UP)
	p.spread = float(opts.get("spread", 180.0))
	var speed := float(opts.get("speed", 90.0))
	p.initial_velocity_min = speed * 0.35
	p.initial_velocity_max = speed
	p.gravity = Vector2(0, float(opts.get("gravity", 220.0)))
	p.damping_min = float(opts.get("damping", 0.0))
	p.damping_max = p.damping_min
	if opts.has("box"):
		p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
		p.emission_rect_extents = opts.box
	p.scale_amount_min = 1.0
	p.scale_amount_max = float(opts.get("size", 2.0))
	var g := Gradient.new()
	g.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	g.offsets = range(colors.size()).map(func(i: int) -> float: return float(i) / colors.size())
	g.colors = PackedColorArray(colors)
	p.color_ramp = g
	p.finished.connect(p.queue_free)
	parent.add_child(p)
	p.emitting = true
