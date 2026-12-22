class_name ChoiceOverlay
extends Modal
## Asks for `me.choice` during a fight: any mix of cards, relics, potions and texts. `closed` carries the picked indices.
## "Look Around" (also Esc, or a click beside it) hides it for a moment, so the fight can be seen.

var _choice := {}
var _picks: Array[int] = []
var _items: Array[Control] = []
var _ok: Button
var _count: Label
var _peek: Button
var _looking := false

func build(choice: Dictionary) -> void:
	_choice = choice
	cancellable = false
	var options: Array = choice.options
	var most: int = mini(choice.max, options.size())
	var title := Ui.label(choice.prompt, "title", Pal.GOLD)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(title)
	var cards_only := options.all(func(o: Dictionary) -> bool: return o.t == "card")
	var big := cards_only and options.size() <= 3
	var cols := options.size() if big or not cards_only else mini(options.size(), 6)
	if options.any(func(o: Dictionary) -> bool: return o.t == "text"):
		cols = 1
	var rows := ceili(options.size() / maxf(cols, 1))
	var grid := GridContainer.new()
	grid.columns = maxi(cols, 1)
	grid.add_theme_constant_override("h_separation", 12 if not big else 16)
	grid.add_theme_constant_override("v_separation", 10)
	grid.size_flags_horizontal = SIZE_SHRINK_CENTER
	var pad := MarginContainer.new()
	for s in ["left", "top", "right", "bottom"]:
		pad.add_theme_constant_override("margin_" + s, 8)
	pad.add_child(grid)
	pad.size_flags_horizontal = SIZE_EXPAND_FILL
	if cards_only and rows > 2:
		var scroll := ScrollContainer.new()
		scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		scroll.follow_focus = true
		scroll.custom_minimum_size = Vector2(cols * 90 + 26, 240)
		scroll.add_child(pad)
		body.add_child(scroll)
	else:
		body.add_child(pad)
	for i in options.size():
		var c := _item(options[i], big)
		c.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		c.focus_mode = FOCUS_ALL
		c.gui_input.connect(func(e: InputEvent) -> void:
			if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
				_pick(i, e.double_click)
			elif Net.hit(e, "ui_accept") and not e.is_echo():
				c.accept_event()
				# Once more on the card that is already picked takes it.
				_pick(i, most == 1 and _picks.has(i)))
		c.focus_entered.connect(func() -> void:
			set_meta("first_focus", c)
			_refresh())
		c.focus_exited.connect(_refresh)
		grid.add_child(c)
		_items.append(c)
	if not _items.is_empty():
		set_meta("first_focus", _items[0])
	var foot := HBoxContainer.new()
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	foot.add_theme_constant_override("separation", 10)
	body.add_child(foot)
	if int(choice.min) == 0:
		foot.add_child(Ui.button("Skip", func() -> void: close([]), 70))
	_count = Ui.label("", "text", Pal.DIM)
	_count.visible = most > 1
	foot.add_child(_count)
	_ok = Ui.button("Confirm", func() -> void: close(_picks.duplicate()), 80)
	_ok.theme_type_variation = "Primary"
	foot.add_child(_ok)
	foot.add_child(Ui.button("Look Around", _look.bind(true)))
	var below: Array[Control] = []
	for b in foot.get_children():
		if b is Button:
			below.append(b)
	MenuKit.wire(_items, grid.columns, below, _ok)
	_peek = Ui.button("Back to the Choice", _look.bind(false))
	_peek.theme_type_variation = "Primary"
	_peek.visible = false
	_peek.position = Vector2(260, 60)
	add_child(_peek)
	_refresh()

## Newer numbers on the same cards, while my picks stay.
func update(choice: Dictionary) -> void:
	if choice.options.size() != _items.size():
		return
	_choice = choice
	for i in _items.size():
		var o: Dictionary = choice.options[i]
		if _items[i] is CardView and o.t == "card" and _items[i].card.hash() != o.card.hash():
			_items[i].set_card(o.card)
	_refresh()

## It has to be answered, so Esc only makes way for a look at the fight.
func cancel() -> void:
	Audio.sfx("ui_back")
	_look(not _looking)

func _look(on: bool) -> void:
	_looking = on
	var back: Control = get_meta("first_focus") if has_meta("first_focus") and get_meta("first_focus") != _peek else null
	for c in get_children():
		if c is Control:
			c.visible = not on
	_peek.visible = on
	mouse_filter = MOUSE_FILTER_IGNORE if on else MOUSE_FILTER_STOP
	if on:
		set_meta("item", back)
		set_meta("first_focus", _peek)
		_peek.grab_focus()
	elif get_meta("item", null) != null:
		set_meta("first_focus", get_meta("item"))
		get_meta("item").grab_focus()

func _item(o: Dictionary, big: bool) -> Control:
	if o.t == "card":
		var v := CardView.make(o.card, 2 if big else 1)
		if big:
			Ui.tip(v, func() -> Array: return Ui.card_sections(o.card))
		else:
			v.hover_preview = true
			v.mouse_filter = MOUSE_FILTER_PASS
		return v
	var p := Ui.panel("panel_dark")
	if o.t == "text":
		var l := Ui.label(o.label)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.custom_minimum_size.x = 260
		p.add_child(l)
		return p
	var thing: Dictionary = o[o.t]
	var v := VBoxContainer.new()
	v.mouse_filter = MOUSE_FILTER_IGNORE
	v.custom_minimum_size.x = 140
	p.add_child(v)
	var pic := Ui.icon(Assets.relic(thing.id) if o.t == "relic" else Assets.potion(thing.id), Vector2(48, 48))
	pic.size_flags_horizontal = SIZE_SHRINK_CENTER
	v.add_child(pic)
	var n := Ui.label(thing.name, "title", Pal.of_rarity(thing.rarity))
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	n.autowrap_mode = TextServer.AUTOWRAP_WORD
	n.custom_minimum_size.x = 140
	v.add_child(n)
	var t := Ui.rich("[center]%s[/center]" % thing.text)
	t.custom_minimum_size.x = 140
	v.add_child(t)
	return p

func _pick(i: int, twice: bool) -> void:
	Audio.sfx("ui_click")
	var most: int = _choice.max
	if _picks.has(i) and not twice:
		_picks.erase(i)
	elif not _picks.has(i):
		if _picks.size() >= most:
			_picks.pop_front()
		_picks.append(i)
	_refresh()
	if twice and most == 1 and _picks == [i]:
		close(_picks.duplicate())

func _refresh() -> void:
	for i in _items.size():
		var c := _items[i]
		if c is CardView:
			c.selected = _picks.has(i)
		else:
			c.self_modulate = Color(1.7, 1.5, 0.9) if _picks.has(i) else (Color(1.35, 1.35, 1.5) if c.has_focus() else Color.WHITE)
	_ok.disabled = _picks.is_empty() or _picks.size() < int(_choice.min)
	_count.text = "%d / %d" % [_picks.size(), _choice.max]
