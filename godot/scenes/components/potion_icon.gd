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
		i.add_child(Ui.icon(Assets.tex("ui/potion_slot.png"), i.size))
		Ui.tip(i, func() -> Array: return [{"title": "Empty potion slot", "text": ""}])
	else:
		i.add_child(Ui.icon(Assets.potion(p.id), i.size))
		i.focus_mode = FOCUS_ALL
		i.focus_entered.connect(i.queue_redraw)
		i.focus_exited.connect(i.queue_redraw)
		i.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		Ui.tip(i, func() -> Array: return [{"title": p.name, "text": p.text, "color": Pal.of_rarity(p.rarity)}])
	return i

func _draw() -> void:
	if has_focus():
		draw_rect(Rect2(Vector2(-0.5, -0.5), size + Vector2.ONE), Pal.GOLD, false, 1.0)

func _gui_input(e: InputEvent) -> void:
	if potion != null and ((e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT) or Net.hit(e, "ui_accept")):
		pressed.emit()
