class_name CardGrid
extends Modal
## A scrolling grid of cards to look at or choose from. See `Ui.show_cards` and `Ui.pick_cards`.
## `closed` carries the picked indices (Array), or null.

var picks: Array[int] = []
var _opts := {}
var _views: Array[CardView] = []
var _ok: Button
var _hint: Label

## opts: note, pick (bool), min, max, cancel, columns, confirm (button text)
func build(title: String, cards: Array, opts := {}) -> void:
	_opts = opts
	var pick: bool = opts.get("pick", false)
	cancellable = not pick or opts.get("cancel", false)
	var head := HBoxContainer.new()
	body.add_child(head)
	head.add_child(Ui.label(title, "title", Pal.GOLD))
	var sp := Control.new()
	sp.size_flags_horizontal = SIZE_EXPAND_FILL
	head.add_child(sp)
	head.add_child(Ui.label("%d cards" % cards.size() if cards.size() != 1 else "1 card", "text", Pal.DIM))
	if str(opts.get("note", "")) != "":
		body.add_child(Ui.label(opts.note, "text", Pal.DIM))
	var cols: int = clampi(opts.get("columns", mini(6, maxi(cards.size(), 3))), 1, 6)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var rows := ceili(float(cards.size()) / cols)
	scroll.custom_minimum_size = Vector2(cols * 88 + 14, clampi(rows * 118 + 10, 60, 246))
	body.add_child(scroll)
	var pad := MarginContainer.new()
	for s in ["left", "top", "right", "bottom"]:
		pad.add_theme_constant_override("margin_" + s, 6)
	pad.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.add_child(pad)
	if cards.is_empty():
		var e := Ui.label("Nothing here.", "text", Pal.DIM)
		e.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		pad.add_child(e)
	var grid := GridContainer.new()
	grid.columns = cols
	grid.add_theme_constant_override("h_separation", 10)
	grid.add_theme_constant_override("v_separation", 10)
	grid.size_flags_horizontal = SIZE_SHRINK_CENTER
	pad.add_child(grid)
	for i in cards.size():
		var v := CardView.make(cards[i])
		v.mouse_filter = MOUSE_FILTER_PASS
		v.hover_preview = true
		if pick:
			v.pressed.connect(_toggle.bind(i))
			v.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		grid.add_child(v)
		_views.append(v)
	var foot := HBoxContainer.new()
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	foot.add_theme_constant_override("separation", 10)
	body.add_child(foot)
	if cancellable:
		foot.add_child(Ui.button("Back" if not pick else "Cancel", cancel, 70))
	if pick:
		_hint = Ui.label("", "text", Pal.DIM)
		foot.add_child(_hint)
		_ok = Ui.button(opts.get("confirm", "Confirm"), func() -> void: close(picks.duplicate()), 80)
		_ok.theme_type_variation = "Primary"
		foot.add_child(_ok)
		_refresh()

func _toggle(_v: CardView, i: int) -> void:
	var most: int = _opts.get("max", 1)
	Audio.sfx("ui_click")
	if picks.has(i):
		picks.erase(i)
	else:
		if picks.size() >= most:
			picks.pop_front()
		picks.append(i)
	_refresh()

func _refresh() -> void:
	for i in _views.size():
		_views[i].selected = picks.has(i)
	var least: int = _opts.get("min", 1)
	var most: int = _opts.get("max", 1)
	_ok.disabled = picks.size() < least
	_hint.text = "%d / %d" % [picks.size(), most] if most > 1 else ""
	if least == 0 and picks.is_empty():
		_ok.text = "Skip"
	else:
		_ok.text = _opts.get("confirm", "Confirm")
