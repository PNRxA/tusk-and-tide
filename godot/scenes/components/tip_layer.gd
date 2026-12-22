class_name TipLayer
extends Control
## Draws tooltips. Used through `Ui.tip`, `Ui.show_tip` and `Ui.preview`.

const W := 132

var _box: HBoxContainer
var _who: Object

func _init() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE

func show_for(anchor: Rect2, sections: Array, who: Object, avoid: Array = []) -> void:
	hide_for(null)
	_who = who
	if sections.is_empty():
		return
	_box = HBoxContainer.new()
	_box.mouse_filter = MOUSE_FILTER_IGNORE
	_box.add_theme_constant_override("separation", 2)
	_box.modulate.a = 0.0
	var col := _column()
	for s: Dictionary in sections:
		if s.has("card"):
			var v := CardView.make(s.card)
			v.mouse_filter = MOUSE_FILTER_IGNORE
			v.size_flags_horizontal = SIZE_SHRINK_BEGIN
			col.add_child(v)
			continue
		col.add_child(_section(s))
	add_child(_box)
	var b := _box
	await get_tree().process_frame
	if not is_instance_valid(b):
		return
	b.reset_size()
	var screen := get_viewport_rect().size
	if b.size.y > screen.y - 6:
		_split(col, screen.y - 6)
		await get_tree().process_frame
		if not is_instance_valid(b):
			return
		b.reset_size()
	var size_ := b.size
	var best := Vector2.ZERO
	var spots := [
		Vector2(anchor.end.x + 4, anchor.position.y), Vector2(anchor.position.x - size_.x - 4, anchor.position.y),
		Vector2(anchor.get_center().x - size_.x / 2, anchor.position.y - size_.y - 4), Vector2(anchor.get_center().x - size_.x / 2, anchor.end.y + 4)]
	if anchor.size.x < 40 and anchor.position.y < 60:
		spots = [spots[3], spots[2], spots[0], spots[1]]
	elif anchor.size.x < 40:
		spots = [spots[2], spots[3], spots[0], spots[1]]
	var best_cost := INF
	for i in 4:
		var p: Vector2 = spots[i].clamp(Vector2(3, 3), (screen - size_ - Vector2(3, 3)).max(Vector2(3, 3))).round()
		var r := Rect2(p, size_)
		var cost := r.intersection(anchor).get_area() * 4.0 + i
		for a: Rect2 in avoid:
			cost += r.intersection(a).get_area()
		if cost < best_cost:
			best_cost = cost
			best = p
	b.position = best
	b.modulate.a = 1.0

func _column() -> VBoxContainer:
	var v := VBoxContainer.new()
	v.mouse_filter = MOUSE_FILTER_IGNORE
	v.add_theme_constant_override("separation", 2)
	_box.add_child(v)
	return v

## More than the screen is tall: go on in another column.
func _split(col: VBoxContainer, height: float) -> void:
	var y := 0.0
	var into := col
	for c: Control in col.get_children():
		if y > 0.0 and y + c.size.y > height:
			into = _column()
			y = 0.0
		y += c.size.y + 2
		if into != col:
			c.reparent(into, false)

func hide_for(who: Object) -> void:
	if who and who != _who:
		return
	_who = null
	if is_instance_valid(_box):
		_box.queue_free()
	_box = null

func _section(s: Dictionary) -> Control:
	var p := Ui.panel("tooltip")
	p.mouse_filter = MOUSE_FILTER_IGNORE
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 1)
	v.mouse_filter = MOUSE_FILTER_IGNORE
	p.add_child(v)
	var color: Color = s.get("color", Pal.GOLD)
	if str(s.get("title", "")) != "":
		var h := HBoxContainer.new()
		h.mouse_filter = MOUSE_FILTER_IGNORE
		if s.get("icon"):
			h.add_child(Ui.icon(s.icon))
		h.add_child(Ui.label(s.title, "text", color))
		v.add_child(h)
	if str(s.get("text", "")) != "":
		var r := Ui.rich(s.text, "text", Pal.TEXT if str(s.get("title", "")) != "" else color)
		r.custom_minimum_size.x = minf(W, Ui.font("text").get_string_size(Ui.plain(s.text), HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x + 2)
		v.add_child(r)
	return p
