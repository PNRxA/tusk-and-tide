class_name PotionIcon
extends Control
## A potion, or an empty slot when given null. `pressed` on click.

signal pressed

var potion: Variant

static func make(p: Variant, k := 1) -> PotionIcon:
	var i := PotionIcon.new()
	i.potion = p
	i.custom_minimum_size = Vector2(16, 16) * k
	i.size = i.custom_minimum_size
	if p == null:
		var s := Panel.new()
		s.add_theme_stylebox_override("panel", Ui.box("slot"))
		s.size = i.size
		s.modulate.a = 0.6
		s.mouse_filter = MOUSE_FILTER_IGNORE
		i.add_child(s)
		Ui.tip(i, func() -> Array: return [{"title": "Empty potion slot", "text": ""}])
	else:
		i.add_child(Ui.icon(Assets.potion(p.id), i.size))
		i.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		Ui.tip(i, func() -> Array: return [{"title": p.name, "text": p.text, "color": Pal.of_rarity(p.rarity)}])
	return i

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT and potion != null:
		pressed.emit()
