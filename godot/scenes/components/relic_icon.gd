class_name RelicIcon
extends Control
## A relic with counter and tooltip. `RelicIcon.make(relic_view, 2)` for double size.

signal pressed

var relic := {}
var _count: Label
var _tex: TextureRect

static func make(r: Dictionary, k := 1) -> RelicIcon:
	var i := RelicIcon.new()
	i.custom_minimum_size = Vector2(16, 16) * k
	i.size = i.custom_minimum_size
	i._tex = Ui.icon(Assets.relic(r.id), i.size)
	i.add_child(i._tex)
	i._count = Ui.label("", "small", Pal.WHITE, 2)
	i._count.mouse_filter = MOUSE_FILTER_IGNORE
	i.add_child(i._count)
	i.set_relic(r)
	Ui.tip(i, i.sections)
	return i

func set_relic(r: Dictionary) -> void:
	relic = r
	_count.text = str(r.counter) if r.get("counter") != null else ""
	_count.reset_size()
	_count.position = size - _count.get_minimum_size() + Vector2(2, 2)
	_tex.modulate = Color(0.45, 0.42, 0.5) if r.get("used_up", false) else Color.WHITE

func sections() -> Array:
	var out := [{"title": relic.name, "text": relic.text, "color": Pal.of_rarity(relic.rarity)}]
	if str(relic.get("flavor", "")) != "":
		out.append({"title": "", "text": relic.flavor, "color": Pal.DIM})
	return out

## Flash when it does something.
func pulse() -> void:
	if Fx.reduced:
		return
	pivot_offset = size / 2
	var t := create_tween()
	t.tween_property(self, "scale", Vector2(2, 2), 0.08)
	t.tween_property(self, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_tex.modulate = Color(2, 2, 1.6)
	t.parallel().tween_property(_tex, "modulate", Color.WHITE, 0.3)

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		pressed.emit()
