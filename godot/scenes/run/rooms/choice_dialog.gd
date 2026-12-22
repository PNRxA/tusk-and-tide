class_name ChoiceDialog
extends Modal
## A decision outside of combat: pick from a few big cards or relics, or from the whole deck.
## `closed` carries the picked indices, or null if the server moved on.

var _picks: Array[int] = []
var _choice := {}
var _items: Array[Control] = []
var _rings: Array[Control] = []
var _ok: Button
var _note: Label
var _after: Control
var _live := false

func build(choice: Dictionary) -> void:
	_choice = choice
	cancellable = false
	var few: bool = choice.options.size() <= 5
	var t := Ui.label(choice.prompt, "title", Pal.GOLD, 4)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	body.add_theme_constant_override("separation", 8)
	if few:
		(get_child(0) as ColorRect).color.a = 0.9
		frame.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
		_spread()
	else:
		_deck()
	if not _items.is_empty():
		set_meta("first_focus", _items[0])
	var foot := MenuKit.hbox(10)
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	_note = Ui.label("", "text", Pal.DIM)
	_note.size_flags_vertical = SIZE_SHRINK_CENTER
	foot.add_child(_note)
	_ok = Ui.button("Take", _confirm, 96)
	_ok.theme_type_variation = "Primary"
	if few and int(choice.max) == 1:
		_ok.visible = int(choice.min) == 0
	foot.add_child(_ok)
	body.add_child(foot)
	var below: Array[Control] = [_ok]
	MenuKit.wire(_items, _items.size() if few else (4 if _is_upgrade() else 6), below, _ok)
	_update()

func _ready() -> void:
	super()
	# A click that was meant for the button below should not pick a card.
	await get_tree().create_timer(0.35).timeout
	_live = true

func _spread() -> void:
	var row := MenuKit.hbox(12)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	body.add_child(row)
	var n: int = _choice.options.size()
	for i in n:
		var o: Dictionary = _choice.options[i]
		var hold := Control.new()
		var c: Control
		match o.t:
			"card":
				var k := 2 if n <= 3 else 1
				c = CardView.make(o.card, k)
				hold.custom_minimum_size = c.size
				if k == 1:
					c.hover_preview = true
				else:
					c.mouse_entered.connect(func() -> void: Ui.show_tip(c.get_global_rect(), Ui.card_sections(o.card), c))
					c.mouse_exited.connect(func() -> void: Ui.hide_tip(c))
			"relic":
				c = _relic(o.relic)
				hold.custom_minimum_size = c.custom_minimum_size
			"potion":
				c = _relic(o.potion, true)
				hold.custom_minimum_size = c.custom_minimum_size
			_:
				c = Ui.button(o.label, Callable(), 150)
				hold.custom_minimum_size = Vector2(150, 24)
		hold.add_child(c)
		row.add_child(hold)
		_items.append(c)
		c.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		c.focus_mode = FOCUS_ALL
		c.pivot_offset = hold.custom_minimum_size / 2
		c.gui_input.connect(func(e: InputEvent) -> void:
			if (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT) or e.is_action_pressed("ui_accept"):
				c.accept_event()
				_toggle(i))
		c.mouse_entered.connect(_lift.bind(i, true))
		c.mouse_exited.connect(_lift.bind(i, false))
		c.focus_entered.connect(_lift.bind(i, true))
		c.focus_exited.connect(_lift.bind(i, false))
		_deal(c, i)

func _lift(i: int, on: bool) -> void:
	var c := _items[i]
	if on:
		Audio.sfx("card_hover")
	if c is CardView and not _picks.has(i):
		c.glow = Color(Pal.WHITE, 0.7) if on else Color.TRANSPARENT
	if not Fx.reduced:
		c.create_tween().tween_property(c, "position:y", -5.0 if on else 0.0, 0.08)

## Dealt one by one from below, turning over.
func _deal(c: Control, i: int) -> void:
	c.modulate.a = 0.0
	if not c.is_inside_tree():
		await c.tree_entered
	var t := c.create_tween()
	t.tween_interval(0.08 + i * 0.11)
	t.tween_callback(Audio.sfx.bind("card_draw"))
	if Fx.reduced:
		t.tween_property(c, "modulate:a", 1.0, 0.1)
		return
	c.scale = Vector2(0.05, 1)
	c.position.y = 40
	t.set_parallel()
	t.tween_property(c, "modulate:a", 1.0, 0.06)
	t.tween_property(c, "scale", Vector2.ONE, 0.2).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	t.tween_property(c, "position:y", 0.0, 0.26).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_BACK)

func _relic(r: Dictionary, potion := false) -> Control:
	var p := Ui.panel("panel")
	p.custom_minimum_size = Vector2(178, 176)
	p.size = p.custom_minimum_size
	var v := MenuKit.vbox(6)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.mouse_filter = MOUSE_FILTER_IGNORE
	p.add_child(v)
	var i := Ui.icon(Assets.potion(r.id) if potion else Assets.relic(r.id), Vector2(48, 48))
	i.size_flags_horizontal = SIZE_SHRINK_CENTER
	v.add_child(i)
	var n := MenuKit.para(r.name, 150, "title", Pal.of_rarity(r.rarity))
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(n)
	var t := Ui.rich("[center]%s[/center]" % r.text)
	t.custom_minimum_size.x = 150
	v.add_child(t)
	if str(r.get("flavor", "")) != "":
		var f := MenuKit.para(r.flavor, 150, "text", Pal.DIM)
		f.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(f)
	for c in v.get_children():
		(c as Control).mouse_filter = MOUSE_FILTER_IGNORE
	return p

# ------------------------------------------------------------------ from the deck

func _is_upgrade() -> bool:
	return "upgrade" in str(_choice.prompt)

func _deck() -> void:
	var row := MenuKit.hbox(8)
	body.add_child(row)
	var wide := 4 if _is_upgrade() else 6
	var scroll := MenuKit.scroll(Vector2(wide * 86 + 16, 236))
	row.add_child(scroll)
	var pad := MarginContainer.new()
	for s in ["left", "top", "right", "bottom"]:
		pad.add_theme_constant_override("margin_" + s, 6)
	scroll.add_child(pad)
	var grid := GridContainer.new()
	grid.columns = wide
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 9)
	pad.add_child(grid)
	for i in _choice.options.size():
		var o: Dictionary = _choice.options[i]
		var v := CardView.make(o.card)
		v.mouse_filter = MOUSE_FILTER_PASS
		v.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		v.focus_mode = FOCUS_ALL
		v.pressed.connect(func(_v: CardView) -> void: _toggle(i))
		v.gui_input.connect(func(e: InputEvent) -> void:
			if e.is_action_pressed("ui_accept"):
				_toggle(i))
		if _is_upgrade():
			v.mouse_entered.connect(_show_after.bind(i))
			v.focus_entered.connect(_show_after.bind(i))
		else:
			v.hover_preview = true
		grid.add_child(v)
		_items.append(v)
	if _is_upgrade():
		_after = Control.new()
		_after.custom_minimum_size = Vector2(156, 236)
		row.add_child(_after)
		_show_after(-1)

## What the card would become.
func _show_after(i: int) -> void:
	MenuKit.clear(_after)
	if i < 0:
		var l := MenuKit.para("Point at a card to see it upgraded.", 140, "text", Pal.DIM)
		l.position = Vector2(8, 96)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_after.add_child(l)
		return
	var card: Dictionary = _choice.options[i].card
	var up: Variant = Game.content("cards", card.id).get("upgraded")
	if up is Dictionary:
		var v := CardView.make(up, 2)
		v.position = Vector2(0, 10)
		_after.add_child(v)

# ------------------------------------------------------------------ picking

func _toggle(i: int) -> void:
	if not _live:
		return
	Audio.sfx("ui_click")
	if _picks.has(i):
		_picks.erase(i)
	else:
		if _picks.size() >= int(_choice.max):
			_picks.pop_front()
		_picks.append(i)
	if _after:
		_show_after(i)
	elif int(_choice.max) == 1 and _choice.options.size() <= 5 and _picks.size() == 1:
		_chosen(i)
		return
	_update()

## The pick flies up, the rest fall away.
func _chosen(i: int) -> void:
	_live = false
	Ui.hide_tip()
	Audio.sfx("reward")
	for k in _items.size():
		var t := _items[k].create_tween().set_parallel()
		t.tween_property(_items[k], "position:y", -26.0 if k == i else 30.0, 0.2).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
		t.tween_property(_items[k], "modulate:a", 0.0, 0.22).set_delay(0.14 if k == i else 0.0)
	await get_tree().create_timer(0.3 if not Fx.reduced else 0.05).timeout
	close([i])

func _confirm() -> void:
	close(_picks.duplicate())

func _update() -> void:
	for i in _items.size():
		if _items[i] is CardView:
			_items[i].selected = _picks.has(i)
	var least := int(_choice.min)
	var most := int(_choice.max)
	_ok.disabled = _picks.size() < least
	var skip := _picks.is_empty() and least == 0
	_ok.text = "Skip" if skip else "Confirm"
	_ok.theme_type_variation = "Button" if skip else "Primary"
	_note.text = "%d of %d" % [_picks.size(), most] if most > 1 else ""
	_note.visible = most > 1
