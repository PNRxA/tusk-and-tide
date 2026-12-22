extends RoomBase
## The spoils after a fight. Cards open a choice (see choice_dialog.gd).

var _list: VBoxContainer
var _panel: PanelContainer
var _done: Button
var _taken := Vector2.ZERO
var _count := -1

func _build() -> void:
	add_child(MenuKit.bg("act%d" % clampi(int(view.act), 1, 4), 0.35))
	add_child(MenuKit.motes({1: "motes", 2: "snow", 3: "embers"}.get(int(view.act), "motes"), 24))
	var heroes := stand([[Vector2(152, 262), false], [Vector2(488, 262), true], [Vector2(94, 284), false], [Vector2(560, 284), true]])
	for u: UnitSprite in heroes.values():
		u.play("cast")
	_panel = Ui.panel("panel")
	_panel.custom_minimum_size = Vector2(232, 0)
	_panel.position = Vector2(204, 92)
	add_child(_panel)
	_list = MenuKit.vbox(4)
	_panel.add_child(_list)
	var rib := NinePatchRect.new()
	rib.texture = Assets.tex("ui/ribbon.png")
	rib.patch_margin_left = 16
	rib.patch_margin_right = 16
	rib.size = Vector2(96, 18)
	rib.scale = Vector2(2, 2)
	rib.position = Vector2(224, 56)
	add_child(rib)
	MenuKit.centered(self, "Boss Defeated" if room.boss else "Victory", Vector2(320, 62), "title", Pal.WHITE, 3)
	MenuKit.enter(_panel, 1)
	_done = done_button("Onward")
	add_child(_done)

func _icon(r: Dictionary) -> Texture2D:
	match r.t:
		"gold": return Assets.tex("ui/coin.png")
		"relic": return Assets.relic(r.relic.id)
		"potion": return Assets.potion(r.potion.id)
	return Assets.tex("ui/draw_pile.png")

func _refresh() -> void:
	MenuKit.clear(_list)
	for i in room.rewards.size():
		var r: Dictionary = room.rewards[i]
		var name_ := ""
		var note := ""
		var color := Pal.TEXT
		match r.t:
			"gold":
				name_ = "%d Gold" % r.amount
				color = Pal.GOLD
			"card":
				name_ = "Add a card to your deck"
			"relic":
				name_ = r.relic.name
				note = r.relic.text
				color = Pal.of_rarity(r.relic.rarity)
			"potion":
				name_ = r.potion.name
				note = r.potion.text
				color = Pal.of_rarity(r.potion.rarity)
		var b := MenuKit.plaque(Vector2(208, 32), Callable())
		b.toggle_mode = false
		b.add_theme_stylebox_override("pressed", Ui.box("panel_dark"))
		b.add_theme_stylebox_override("hover", MenuKit.hot())
		b.pressed.connect(func() -> void:
			_taken = b.global_position + b.size / 2
			Client.take_reward(i))
		var row := MenuKit.hbox(9)
		row.set_anchors_preset(PRESET_FULL_RECT)
		row.offset_left = 10
		row.mouse_filter = MOUSE_FILTER_IGNORE
		var ic := Ui.icon(_icon(r), Vector2(16, 16))
		ic.size_flags_vertical = SIZE_SHRINK_CENTER
		row.add_child(ic)
		var l := Ui.label(name_, "text", color)
		l.size_flags_vertical = SIZE_SHRINK_CENTER
		row.add_child(l)
		b.add_child(row)
		if note != "":
			Ui.tip(b, func() -> Array: return [{"title": name_, "text": note, "color": color}])
		_list.add_child(b)
		if _count < 0:
			MenuKit.enter(b, i + 2)
	if _count > room.rewards.size() and _taken != Vector2.ZERO:
		Fx.burst(self, _taken, [Pal.WHITE, Pal.GOLD, Pal.EMBER], {"count": 16, "speed": 80.0})
	_count = room.rewards.size()
	if room.rewards.is_empty():
		var l := Ui.label("That is everything.", "text", Pal.DIM)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.custom_minimum_size = Vector2(208, 30)
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		_list.add_child(l)
	_panel.reset_size()
	set_done(_done, "Onward" if room.rewards.is_empty() else "Skip the rest")
	_done.theme_type_variation = "Primary" if room.rewards.is_empty() else "Button"
	set_meta("first_focus", _list.get_child(0) if not room.rewards.is_empty() else _done)
	if i_am_done():
		_list.modulate = Color(0.6, 0.6, 0.7)

func signature() -> String:
	return super() + str(i_am_done())
