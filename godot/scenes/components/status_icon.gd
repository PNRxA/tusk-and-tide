class_name StatusIcon
extends Control
## A 12x12 status with its amount and tooltip.

var status := {}
var _count: Label
var _tex: TextureRect
var _shape: TextureRect

static func make(s: Dictionary) -> StatusIcon:
	var i := StatusIcon.new()
	i._tex = Ui.icon(Assets.status(s.id), Vector2(12, 12))
	i.add_child(i._tex)
	i._count = Ui.label("", "text", Pal.WHITE, 4)
	i._count.mouse_filter = MOUSE_FILTER_IGNORE
	i.add_child(i._count)
	i.set_status(s)
	Ui.tip(i, func() -> Array: return [i.section()])
	return i

func set_status(s: Dictionary) -> void:
	status = s
	var n := int(s.get("amount", 0))
	_count.text = str(n) if s.get("show_amount", true) else ""
	_count.add_theme_color_override("font_color", Pal.WHITE if n >= 0 else Pal.RED_LIGHT)
	_mark(str(s.get("kind", "")) if TtProfile.setting("status_shapes", false) else "")
	var w := _count.get_minimum_size()
	_count.size = w
	_count.position = Vector2(9, 1)
	custom_minimum_size = Vector2(12 + (w.x - 1 if _count.text != "" else 0.0), 13)
	size = custom_minimum_size

## The setting "Shapes on statuses": an arrow up for buffs, down for debuffs.
func _mark(kind: String) -> void:
	if _shape:
		_shape.free()
		_shape = null
	if not kind in ["Buff", "Debuff"]:
		return
	if not _marks.has(kind):
		var img := Image.create(9, 6, false, Image.FORMAT_RGBA8)
		for y in 6:
			for x in 9:
				var row := y if kind == "Buff" else 5 - y
				var side := absi(x - 4)
				if side <= row and row < 6 and side <= 4:
					img.set_pixel(x, y, Pal.INK if side == row or row == 5 or side == 4 else (Pal.GREEN if kind == "Buff" else Pal.RED_LIGHT))
		_marks[kind] = ImageTexture.create_from_image(img)
	_shape = Ui.icon(_marks[kind])
	_shape.position = Vector2(-3, 8)
	add_child(_shape)
	move_child(_shape, 1)

static var _marks := {}

func section() -> Dictionary:
	return {"title": status.get("name", ""), "text": status.get("text", ""), "icon": _tex.texture,
		"color": Pal.GREEN if status.get("kind") == "Buff" else Pal.RED_LIGHT}

func pulse() -> void:
	if Fx.reduced:
		return
	_tex.pivot_offset = Vector2(6, 6)
	_tex.scale = Vector2(2, 2)
	create_tween().tween_property(_tex, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
