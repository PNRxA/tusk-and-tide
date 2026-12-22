extends RoomBase
## A meeting: picture, story, options. The text writes itself; a click shows the rest at once.

const SPEED := {"slow": 35.0, "normal": 75.0, "fast": 160.0, "instant": 0.0}
var _text: RichTextLabel
var _scroll: ScrollContainer
var _options: VBoxContainer
var _done: Button
var _pic: TextureRect
var _writing := false
var _tween: Tween
var _last_text := ""

func _build() -> void:
	var blessing := str(view.map.at) == "<null>" and int(view.floor) == 0
	var where := Regions.of(view)
	add_child(MenuKit.bg("event", 0.42) if where in Regions.HOME else MenuKit.bg(Regions.bg(where), 0.5))
	add_child(MenuKit.motes("motes", 20))
	var coop: bool = view.players.size() > 1
	var x := 100 if coop else 60
	var frame := Ui.panel("panel_wood")
	frame.position = Vector2(x, 46)
	add_child(frame)
	_pic = Ui.icon(Assets.event_art(room.id), Vector2(240, 135))
	frame.add_child(_pic)
	var paper := Ui.panel("panel_parchment")
	paper.position = Vector2(x + 268, 46)
	paper.custom_minimum_size = Vector2((632 if coop else 588) - (x + 268), 159)
	paper.size = paper.custom_minimum_size
	add_child(paper)
	var v := MenuKit.vbox(4)
	paper.add_child(v)
	var n := MenuKit.para(room.name, paper.custom_minimum_size.x - 24, "title", Color("7c2324"))
	v.add_child(n)
	_scroll = ScrollContainer.new()
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.size_flags_vertical = SIZE_EXPAND_FILL
	v.add_child(_scroll)
	_text = Ui.rich("", "text", Color("35203a"))
	_text.size_flags_horizontal = SIZE_EXPAND_FILL
	_text.custom_minimum_size.x = paper.custom_minimum_size.x - 34
	_scroll.add_child(_text)
	_options = MenuKit.vbox(2)
	_options.position = Vector2(x, 207)
	_options.size.x = (632 if coop else 588) - x
	add_child(_options)
	_done = done_button("Onward")
	add_child(_done)
	if blessing:
		_done.text = "Begin the climb"

func signature() -> String:
	return JSON.stringify(room) + str(i_am_done())

func _refresh() -> void:
	MenuKit.clear(_options)
	_done.visible = room.done
	set_done(_done, "Onward" if int(view.floor) > 0 else "Begin the climb")
	for i in room.options.size():
		_options.add_child(_option(i, room.options[i]))
	set_meta("first_focus", _done if room.done else (_options.get_child(0) if _options.get_child_count() > 0 else null))
	if room.text != _last_text:
		_last_text = room.text
		_write(room.text)

func _option(i: int, o: Dictionary) -> Button:
	var b := MenuKit.plaque(Vector2(_options.size.x, 30 if room.options.size() < 5 else 27), func() -> void:
		if _writing:
			_finish()
			return
		Client.pick_event_option(i))
	b.toggle_mode = false
	b.add_theme_stylebox_override("pressed", Ui.box("panel_dark"))
	b.add_theme_stylebox_override("hover", MenuKit.hot())
	b.add_theme_stylebox_override("disabled", Ui.box("panel_dark"))
	b.disabled = not o.enabled
	var row := MenuKit.hbox(8)
	row.set_anchors_preset(PRESET_FULL_RECT)
	row.offset_left = 10
	row.offset_right = -8
	row.mouse_filter = MOUSE_FILTER_IGNORE
	var v := MenuKit.vbox(-2)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.mouse_filter = MOUSE_FILTER_IGNORE
	v.add_child(Ui.label(o.label, "text", Pal.WHITE if o.enabled else Color("786a75")))
	if str(o.hint) != "":
		v.add_child(Ui.label(o.hint, "text", Pal.GOLD if o.enabled else Color("6b6173")))
	row.add_child(v)
	b.add_child(row)
	return b

func _write(text: String) -> void:
	_text.text = Ui.bb(text)
	_scroll.scroll_vertical = 0
	if _tween:
		_tween.kill()
	var rate: float = SPEED.get(str(TtProfile.setting("text_speed", "normal")), 75.0)
	if rate <= 0.0 or Fx.reduced:
		_finish()
		return
	_writing = true
	_text.visible_ratio = 0.0
	_options.modulate.a = 0.35
	_tween = create_tween()
	var n := Ui.plain(text).length()
	_tween.tween_property(_text, "visible_characters", n, n / rate).from(0)
	_tween.tween_callback(_finish)

func _finish() -> void:
	if _tween:
		_tween.kill()
	_writing = false
	_text.visible_ratio = 1.0
	create_tween().tween_property(_options, "modulate:a", 1.0, 0.15)

func _process(_delta: float) -> void:
	# Follow the writing when the story is longer than the page.
	if _writing and _scroll.get_v_scroll_bar().max_value > _scroll.size.y:
		var line := _text.get_character_line(maxi(0, _text.visible_characters))
		_scroll.scroll_vertical = int(_text.get_line_offset(line) - _scroll.size.y + 28)

func _input(e: InputEvent) -> void:
	if _writing and not Ui.has_popup() and ((e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT) or e.is_action_pressed("ui_accept")):
		_finish()
		# This press was for the text, not for the option under it.
		get_viewport().set_input_as_handled()

func on_events(events: Array) -> void:
	for e: Dictionary in events:
		if e.get("player") == null or not Game.is_me(e.player):
			continue
		match e.e:
			"hp_changed":
				if int(e.delta) < 0:
					Fx.flash(Pal.RED, 0.3)
					Audio.sfx("hit_light")
				else:
					Audio.sfx("heal")
				Fx.float_text(self, Vector2(78, 44), "%+d HP" % e.delta, Pal.GREEN if int(e.delta) > 0 else Pal.RED_LIGHT)
