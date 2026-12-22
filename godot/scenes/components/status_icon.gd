class_name StatusIcon
extends Control
## A 12x12 status with its amount and tooltip.

var status := {}
var _count: Label
var _tex: TextureRect

static func make(s: Dictionary) -> StatusIcon:
	var i := StatusIcon.new()
	i._tex = Ui.icon(Assets.status(s.id), Vector2(12, 12))
	i.add_child(i._tex)
	i._count = Ui.label("", "small", Pal.WHITE, 2)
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
	var w := _count.get_minimum_size()
	_count.size = w
	_count.position = Vector2(10, 13 - w.y + 1)
	custom_minimum_size = Vector2(12 + (w.x - 1 if _count.text != "" else 0.0), 13)
	size = custom_minimum_size

func section() -> Dictionary:
	return {"title": status.get("name", ""), "text": status.get("text", ""), "icon": _tex.texture,
		"color": Pal.GREEN if status.get("kind") == "Buff" else Pal.RED_LIGHT}

func pulse() -> void:
	if Fx.reduced:
		return
	_tex.pivot_offset = Vector2(6, 6)
	_tex.scale = Vector2(2, 2)
	create_tween().tween_property(_tex, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
