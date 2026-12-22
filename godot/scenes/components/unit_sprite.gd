class_name UnitSprite
extends Node2D
## An animated creature. The node's origin is the middle of its feet on the ground line.

signal finished

var id := ""
var sheet := {}
## Bounds of the drawn body relative to the origin.
var bounds := Rect2(-24, -48, 48, 48)
var speed := 1.0
## What it does between other things: "idle", or "cast" for wings spread in the air.
var rest := "idle": set = set_rest
var _spr: Sprite2D
var _anim := "idle"
var _t := 0.0
var _blink := 2.0
var _loop := true
var _mat: ShaderMaterial

static func make(sprite_id: String) -> UnitSprite:
	var u := UnitSprite.new()
	u.set_sprite(sprite_id)
	return u

func set_sprite(sprite_id: String) -> void:
	id = sprite_id
	sheet = Assets.sheet(id)
	if sheet.is_empty():
		sheet = Assets.sheet(Pal.base(id))	# other clothes not sewn yet
	if _spr == null:
		_spr = Sprite2D.new()
		_spr.centered = false
		_mat = ShaderMaterial.new()
		_mat.shader = load("res://shaders/unit.gdshader")
		_spr.material = _mat
		add_child(_spr)
	_t = randf() * 2.0
	_anim = "idle"
	_loop = true
	if sheet.is_empty():
		_spr.texture = Assets.tex("sprites/missing.png")
		var s := _spr.texture.get_size()
		_spr.scale = Vector2(48, 48) / s
		_spr.position = Vector2(-24, -48)
		return
	_spr.texture = sheet.tex
	_spr.region_enabled = true
	var b: Array = sheet.get("box", [0, 0, sheet.w, sheet.h])
	_spr.position = Vector2(-int(b[0] + b[2] / 2.0), -int(sheet.h))
	bounds = Rect2(_spr.position + Vector2(b[0], b[1]), Vector2(b[2], b[3]))
	_frame()

func set_rest(a: String) -> void:
	if rest == a or (a != "idle" and not has_anim(a)):
		return
	var resting := _loop
	rest = a
	if resting:
		_anim = rest

func has_anim(a: String) -> bool:
	return sheet.get("anims", {}).has(a)

## Plays once and returns to idle. Emits `finished`.
func play(a: String) -> void:
	if not has_anim(a):
		a = "attack" if a == "cast" and has_anim("attack") else "idle"
	_anim = a
	_loop = a == "idle"
	if _loop:
		_anim = rest
	_t = 0.0
	_frame()

func length(a: String) -> float:
	var d: Dictionary = sheet.get("anims", {}).get(a, {})
	return float(d.get("frames", 1)) / float(d.get("fps", 6))

func _process(delta: float) -> void:
	if sheet.is_empty():
		return
	_t += delta * speed
	if not _loop and _t >= length(_anim):
		_anim = rest
		_loop = true
		_t = 0.0
		finished.emit()
	if _anim == "idle" and has_anim("blink"):
		_blink -= delta
		if _blink < -0.12:
			_blink = randf_range(2.0, 5.0)
	_frame()

func _frame() -> void:
	var a := "blink" if _anim == "idle" and _blink < 0.0 and has_anim("blink") else _anim
	var d: Dictionary = sheet.anims.get(a, sheet.anims.get("idle", {"row": 0, "frames": 1, "fps": 1}))
	var f := int(_t * float(d.fps)) % int(d.frames)
	_spr.region_rect = Rect2(f * int(sheet.w), int(d.row) * int(sheet.h), sheet.w, sheet.h)

## Tint towards a colour for a moment.
func flash(color := Color.WHITE, time := 0.16) -> void:
	_mat.set_shader_parameter("flash_color", color)
	var t := create_tween()
	t.tween_method(func(v: float) -> void: _mat.set_shader_parameter("flash", v), 1.0 if not Fx.reduced else 0.4, 0.0, time)

func set_outline(color: Color) -> void:
	_mat.set_shader_parameter("outline", color)

func set_ghost(on: bool) -> void:
	_mat.set_shader_parameter("grey", 0.75 if on else 0.0)
	modulate = Color(0.75, 0.75, 0.9, 0.7) if on else Color.WHITE

## Falls apart into pixels.
func dissolve(time := 0.6) -> void:
	var t := create_tween()
	t.tween_method(func(v: float) -> void: _mat.set_shader_parameter("dissolve", v), 0.0, 1.0, time)
	await t.finished

func appear(time := 0.4) -> void:
	var t := create_tween()
	t.tween_method(func(v: float) -> void: _mat.set_shader_parameter("dissolve", v), 1.0, 0.0, time)
