class_name RulePicker
extends Modal
## The rules of a Custom climb: pick modifiers, Extinction, a seed and whether it ever ends.
## `RulePicker.new().with(rules, live)`; `closed` carries `{modifiers, extinction, endless, seed}`. Every change is also sent to `changed`,
## so that the party in the lobby sees it as it happens.

signal changed(rules: Dictionary)

const FEELS := ["All", "Harder", "Easier", "Strange", "Chosen"]
const W := 604
var _all := []
var _picked: Array[String] = []
var _extinction := 0
var _endless := false
var _cap := 15
var _feel := "All"
var _tabs := {}
var _grid: GridContainer
var _scroll: ScrollContainer
var _items := {}
var _pct: Label
var _ext: Label
var _less: Button
var _more: Button
var _loop: CheckBox
var _seed: LineEdit
var _note: Label
var _none: Label
var _done_b: Button

func with(rules: Dictionary, cap := 15, seed_ := "", party := 1) -> RulePicker:
	_cap = cap
	_extinction = clampi(int(rules.get("extinction", 0)), 0, cap)
	# A room handed on may be endless though its new host has not opened that yet: it stays as it is.
	_endless = bool(rules.get("endless", false))
	var order := ["Harder", "Easier", "Strange"]
	_all = TtContent.all("modifiers").filter(func(m: Dictionary) -> bool: return not m.toll)
	_all.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return order.find(a.feel) < order.find(b.feel) if a.feel != b.feel else str(a.name) < str(b.name))
	var known := _all.map(func(m: Dictionary) -> String: return m.id)
	for id in rules.get("modifiers", []):
		if str(id) in known and not str(id) in _picked:
			_picked.append(str(id))
	frame.custom_minimum_size = Vector2(628, 340)
	body.add_theme_constant_override("separation", 5)
	var top := MenuKit.hbox(4)
	body.add_child(top)
	top.add_child(Ui.label("Your rules", "title", Pal.GOLD))
	top.add_child(MenuKit.gap())
	for f: String in FEELS:
		var b := MenuKit.tab(f, show_feel.bind(f), 58)
		_tabs[f] = b
		top.add_child(b)
	top.add_child(MenuKit.gap())
	_pct = Ui.label("", "title", Pal.TEAL)
	_pct.custom_minimum_size.x = 92
	_pct.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_pct.mouse_filter = MOUSE_FILTER_STOP
	Ui.tip(_pct, func() -> Array: return [{"title": "Score", "text": "What this climb's score is multiplied by. Harder rules raise it, kinder ones lower it. For Bond it never counts more than 100%.", "color": Pal.TEAL}])
	top.add_child(_pct)
	_scroll = MenuKit.scroll(Vector2(W, 232))
	body.add_child(_scroll)
	var pad := MarginContainer.new()
	pad.size_flags_horizontal = SIZE_EXPAND_FILL
	_scroll.add_child(pad)
	_grid = GridContainer.new()
	_grid.columns = 2
	_grid.add_theme_constant_override("h_separation", 4)
	_grid.add_theme_constant_override("v_separation", 4)
	pad.add_child(_grid)
	_none = MenuKit.para("Nothing chosen yet: the climb as it was meant to be.", 400, "text", MenuKit.SOFT)
	pad.add_child(_none)
	_note = Ui.label("", "text", Pal.GOLD)
	_note.custom_minimum_size.y = 13
	_note.clip_text = true
	body.add_child(_note)
	body.add_child(_low(seed_))
	for m: Dictionary in _all:
		_items[m.id] = _rule(m, party)
		_grid.add_child(_items[m.id])
	show_feel("All")
	_refresh()
	return self

func rules() -> Dictionary:
	return {"modifiers": _picked.duplicate(), "extinction": _extinction, "endless": _endless, "seed": _seed.text.strip_edges()}

func _low(seed_: String) -> Control:
	var h := MenuKit.hbox(4)
	h.add_child(Ui.label("Extinction", "text", Pal.RED_LIGHT))
	_less = _step("arrow_left", -1)
	h.add_child(_less)
	_ext = Ui.label("", "title", Pal.WHITE)
	_ext.custom_minimum_size.x = 20
	_ext.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_ext.mouse_filter = MOUSE_FILTER_STOP
	Ui.tip(_ext, func() -> Array: return [{"title": "Extinction %d" % _extinction, "text": MenuKit.EXTINCTION[_extinction] + (" And everything from the levels below." if _extinction > 1 else ""), "color": Pal.RED_LIGHT}])
	h.add_child(_ext)
	_more = _step("arrow_right", 1)
	h.add_child(_more)
	h.add_child(MenuKit.gap())
	_loop = CheckBox.new()
	_loop.text = "Endless"
	_loop.button_pressed = _endless
	_loop.disabled = not ModePicker.open("Endless")
	_loop.toggled.connect(func(on: bool) -> void:
		_endless = on
		_refresh()
		changed.emit(rules()))
	Ui.tip(_loop, func() -> Array: return [{"title": "Endless", "text": "After the summit the mountain begins again, a little worse every time." if not _loop.disabled else "Win any climb but Custom to open it.",
		"icon": Assets.tex("ui/endless.png")}])
	h.add_child(_loop)
	h.add_child(MenuKit.gap())
	h.add_child(Ui.label("Seed", "text", MenuKit.SOFT))
	_seed = LineEdit.new()
	_seed.max_length = 24
	_seed.placeholder_text = "Random"
	_seed.text = seed_
	_seed.custom_minimum_size.x = 116
	h.add_child(_seed)
	h.add_child(MenuKit.gap())
	h.add_child(Ui.button("Clear", func() -> void:
		_picked.clear()
		_note.text = ""
		_refresh()
		changed.emit(rules()), 50))
	_done_b = Ui.button("Done", func() -> void: close(rules()), 70)
	_done_b.theme_type_variation = "Primary"
	h.add_child(_done_b)
	# Left and right stay in this row; the list above is close enough to steal them.
	var row: Array[Control] = [_less, _more, _loop, _seed, h.get_child(h.get_child_count() - 2), _done_b]
	MenuKit.chain.call_deferred(row)
	return h

func _step(id: String, by: int) -> Button:
	var b := Ui.button("", func() -> void:
		_extinction = clampi(_extinction + by, 0, _cap)
		_refresh()
		changed.emit(rules()))
	b.icon = Assets.tex("ui/%s.png" % id)
	b.custom_minimum_size = Vector2(22, 18)
	return b

func _rule(m: Dictionary, party: int) -> Button:
	var size_ := Vector2(W / 2 - 8, 40)
	var b := MenuKit.plaque(size_, func() -> void: _toggle(m))
	var h := MenuKit.hbox(7)
	h.set_anchors_preset(PRESET_FULL_RECT)
	h.offset_left = 9
	h.offset_right = -8
	h.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(h)
	var i := Ui.icon(Assets.modifier(m.id), Vector2(16, 16))
	i.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(i)
	var v := MenuKit.vbox(-1)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.mouse_filter = MOUSE_FILTER_IGNORE
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	h.add_child(v)
	var top := MenuKit.hbox(4)
	top.mouse_filter = MOUSE_FILTER_IGNORE
	top.add_child(Ui.label(m.name, "text", Pal.FEEL.get(m.feel, Pal.TEXT)))
	if m.party_only and party < 2:
		top.add_child(Ui.label("Needs company", "text", Pal.DIM))
	v.add_child(top)
	var text := MenuKit.para(m.text, size_.x - 74)
	text.add_theme_constant_override("line_spacing", -1)
	v.add_child(text)
	var n := Ui.label(RuleStrip.pct(int(m.score_pct)) if int(m.score_pct) != 0 else "-", "text", MenuKit.SOFT)
	n.custom_minimum_size.x = 28
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	n.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(n)
	# As tall as its text needs.
	var lines := Ui.font("text").get_multiline_string_size(m.text, HORIZONTAL_ALIGNMENT_LEFT, size_.x - 74, 11).y
	var tick := Ui.icon(Assets.tex("ui/ready.png"))
	tick.name = "Tick"
	tick.position = Vector2(size_.x - 14, 4)
	tick.hide()
	b.add_child(tick)
	b.custom_minimum_size.y = maxf(34.0, ceilf(lines) + 24.0)
	return b

## Two of a group exclude each other: the new one takes the old one's place, and says so.
func _toggle(m: Dictionary) -> void:
	_note.text = ""
	if m.id in _picked:
		_picked.erase(m.id)
	else:
		for o: Dictionary in _all:
			if o.id in _picked and m.get("group") != null and o.get("group") == m.group:
				_picked.erase(o.id)
				_note.text = "%s takes the place of %s. They do not go together." % [m.name, o.name]
		_picked.append(m.id)
	_refresh()
	changed.emit(rules())

func show_feel(f: String) -> void:
	_feel = f
	for k: String in _tabs:
		_tabs[k].set_pressed_no_signal(k == f)
	_sift()
	_scroll.scroll_vertical = 0

func _sift() -> void:
	var shown: Array[Control] = []
	for m: Dictionary in _all:
		var b: Button = _items[m.id]
		b.visible = _feel == "All" or m.feel == _feel or (_feel == "Chosen" and m.id in _picked)
		if b.visible:
			shown.append(b)
	_none.visible = shown.is_empty()
	set_meta("first_focus", shown[0] if not shown.is_empty() else _done_b)

func _refresh() -> void:
	for id: String in _items:
		_items[id].set_pressed_no_signal(id in _picked)
		_items[id].get_node("Tick").visible = id in _picked
	_tabs.Chosen.text = "Chosen %d" % _picked.size() if not _picked.is_empty() else "Chosen"
	_pct.text = "Score %d%%" % int(TtProfile.score_pct(_picked))
	_ext.text = str(_extinction)
	_less.disabled = _extinction <= 0
	_more.disabled = _extinction >= _cap

## Leaving is as good as Done: nothing picked is lost.
func cancel() -> void:
	Audio.sfx("ui_back")
	close(rules())
