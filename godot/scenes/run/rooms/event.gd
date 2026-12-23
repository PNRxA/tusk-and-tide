extends RoomBase
## A meeting: picture, story, options. The text writes itself; a click shows the rest at once.
## Three kinds: ordinary ones; councils, where the party decides together (`room.council`, see CouncilTable); and chapters of
## a hero's own story (`room.chapter`), told in a book, by candle light, with time to breathe.

const CHAPTERS := ["", "Chapter One", "Chapter Two", "Chapter Three", "Chapter Four", "Epilogue"]
var _text: Teller
var _scroll: ScrollContainer
var _options: VBoxContainer
var _done: Button
var _pic: TextureRect
var _book: StoryBook
var _table: CouncilTable
var _last_text := ""
var _said := false
## An answer is on its way: another press would answer a page nobody has read yet.
var _sent := false
var _held_until := 0
var _writing: bool:
	get: return _text != null and _text.writing

func is_story() -> bool:
	return room.get("chapter") != null

func is_council() -> bool:
	return room.get("council") != null

func music() -> String:
	return "journal" if is_story() else "map"

func _ready() -> void:
	Client.error.connect(func(_c: String, _m: String) -> void: _sent = false)
	Client.connected.connect(func(_id: int, _resumed: bool) -> void: _sent = false)

func _build() -> void:
	if is_story():
		_build_story()
	else:
		_build_meeting()
	_text.told.connect(_told)

func _build_meeting() -> void:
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
	v.add_child(MenuKit.para(room.name, paper.custom_minimum_size.x - 24, "title", Color("7c2324")))
	_page(v, paper.custom_minimum_size.x - 34)
	_options = MenuKit.vbox(2)
	_options.position = Vector2(x, 207)
	_options.size.x = (632 if coop else 588) - x
	add_child(_options)
	if is_council():
		_table = CouncilTable.make(self, _options.size.x)
		_table.position = Vector2(x, 207)
		add_child(_table)
		_options.position.y += CouncilTable.HIGH + 2
	_done = done_button("Onward")
	add_child(_done)

func _build_story() -> void:
	var coop: bool = view.players.size() > 1
	var x := 100 if coop else 54
	add_child(MenuKit.bg(Regions.bg(Regions.of(view)), 0.74))
	add_child(_candle(Vector2(x + 266, 150)))
	add_child(MenuKit.motes("motes", 8))
	_book = StoryBook.make(Vector2(x, 44))
	add_child(_book)
	var rim := ColorRect.new()
	rim.color = Color("35203a")
	rim.position = Vector2(2, 2)
	rim.size = Vector2(242, 137)
	rim.mouse_filter = MOUSE_FILTER_IGNORE
	_book.left.add_child(rim)
	_pic = Ui.icon(Assets.event_art(room.id), Vector2(240, 135))
	_pic.position = Vector2(3, 3)
	_book.left.add_child(_pic)
	var low := MenuKit.vbox(1)
	low.position = Vector2(3, 143)
	low.size.x = 240
	_book.left.add_child(low)
	var top := MenuKit.hbox(6)
	top.add_child(Ui.label(CHAPTERS[clampi(int(room.chapter), 0, 5)], "text", Color("8a6440")))
	top.add_child(MenuKit.gap())
	var s := StoryBook.stars(int(room.chapter) - 1, int(room.chapter))
	s.size_flags_vertical = SIZE_SHRINK_CENTER
	top.add_child(s)
	low.add_child(top)
	low.add_child(MenuKit.para(room.name, 240, "title", Color("7c2324")))
	var v := MenuKit.vbox(0)
	v.position = Vector2(2, 0)
	v.size = _book.right.size - Vector2(2, 0)
	_book.right.add_child(v)
	v.name = "Words"
	_page(v, v.size.x - 12)
	_text.quiet = true
	_options = MenuKit.vbox(2)
	_options.position = Vector2(x, 251)
	_options.size.x = StoryBook.SIZE.x
	add_child(_options)
	_done = done_button("Close the book")
	add_child(_done)
	if coop:
		var note := chip(Vector2(x + 266, 284))
		note.name = "Apart"
	Audio.sfx("page_turn")

func _page(into: VBoxContainer, width: float) -> void:
	_scroll = ScrollContainer.new()
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.size_flags_vertical = SIZE_EXPAND_FILL
	into.add_child(_scroll)
	_text = Teller.make(width)
	_text.size_flags_horizontal = SIZE_EXPAND_FILL
	_scroll.add_child(_text)

## As tall as the options leave room for: most pages of a story are long, and most have one answer.
func _fit_book() -> void:
	var tall := StoryBook.SIZE.y + (28 if room.options.size() < 3 else 0)
	_book.resize(tall)
	(_book.right.get_node("Words") as Control).size.y = _book.right.size.y
	_options.position.y = _book.position.y + tall + 4

## Warm light around the book.
func _candle(at: Vector2) -> TextureRect:
	var t := TextureRect.new()
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.0, 0.5)
	g.width = 640
	g.height = 360
	g.gradient = Gradient.new()
	g.gradient.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	g.gradient.offsets = PackedFloat32Array([0.0, 0.6, 0.78, 0.94])
	g.gradient.colors = PackedColorArray([Color(1, 0.72, 0.38, 0.17), Color(1, 0.62, 0.3, 0.1), Color(1, 0.55, 0.25, 0.05), Color(1, 0.5, 0.2, 0.0)])
	t.texture = g
	t.position = at - Vector2(320, 180)
	t.mouse_filter = MOUSE_FILTER_IGNORE
	if not Fx.reduced:
		var tw := t.create_tween().set_loops()
		for a in [0.86, 1.0, 0.92, 1.0]:
			tw.tween_property(t, "modulate:a", a, 0.7)
	return t

func signature() -> String:
	return JSON.stringify(room) + str(i_am_done())

func _refresh() -> void:
	_sent = false
	var focused := _focused()
	MenuKit.clear(_options)
	_done.visible = room.done
	set_done(_done, "Close the book" if is_story() else ("Onward" if int(view.floor) > 0 else "Begin the climb"))
	for i in room.options.size():
		_options.add_child(_option(i, room.options[i]))
	if _table:
		_table.update_view(view)
	if _book:
		_fit_book()
	var first: Control = _done if room.done else (_options.get_child(maxi(focused, 0)) if _options.get_child_count() > maxi(focused, 0) else null)
	set_meta("first_focus", first)
	if focused >= 0 and first and first.is_inside_tree():
		first.grab_focus()
	if room.text != _last_text:
		var fresh := _last_text == ""
		_last_text = room.text
		if _book and not fresh:
			_book.turn()
		_scroll.scroll_vertical = 0
		var wait := _table.pause() if _table else 0.0
		if wait > 0.0:
			_held_until = Time.get_ticks_msec() + int(wait * 1000 / Engine.time_scale)
			# First who chose what, then what came of it.
			_text.text = ""
			get_tree().create_timer(wait).timeout.connect(_tell.bind(room.text))
		else:
			_tell(room.text)
	var apart := get_node_or_null("Apart") as PanelContainer
	if apart:
		set_chip(apart, "This is your own story. The others have a meeting of their own meanwhile." if room.done and not i_am_done() else "", MenuKit.SOFT)

## Seconds until everybody has seen who chose what; a question that comes of it waits as long.
func hold() -> float:
	return maxf(0.0, (_held_until - Time.get_ticks_msec()) / 1000.0 * Engine.time_scale)

func _tell(text: String) -> void:
	if text != _last_text or not is_inside_tree():
		return
	_text.tell(text)
	if _text.writing:
		_options.modulate.a = 0.35

## In a council the party waits for votes, not for "Onward".
func busy(p: Dictionary) -> bool:
	if is_council() and not room.done:
		return p.connected and not room.council.voted.any(func(id: Variant) -> bool: return int(id) == int(p.id))
	return super(p)

## Tall lists of options reach down to the note about who is awaited; in a council the seats above them say it anyway.
func _show_waiting() -> void:
	super()
	if _wait:
		_wait.visible = (_wait.get_child(0) as Label).text != "" and (room.done or not is_council() and room.options.size() < (2 if _book else 5))

## The option under the keyboard, so that a vote by somebody else does not take it away.
func _focused() -> int:
	var f := get_viewport().gui_get_focus_owner() if is_inside_tree() else null
	return f.get_index() if f and f.get_parent() == _options else -1

func _option(i: int, o: Dictionary) -> Button:
	var council := is_council()
	var b := MenuKit.plaque(Vector2(_options.size.x, 30 if room.options.size() < (4 if council else 5) else 27), func() -> void:
		if council:
			# What is lit is what the server knows.
			for k in _options.get_child_count():
				(_options.get_child(k) as Button).set_pressed_no_signal(_my_vote() == k)
		if _writing:
			_finish()
			return
		if council:
			Audio.sfx("council_vote")
		elif _sent:
			return
		else:
			_send_once()
		Client.pick_event_option(i))
	b.toggle_mode = council
	if council:
		b.add_theme_stylebox_override("pressed", MenuKit.hot())
		b.add_theme_stylebox_override("hover_pressed", MenuKit.hot())
		b.set_pressed_no_signal(room.council.get("mine") != null and int(room.council.mine) == i)
	else:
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
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	for e in [[Ui.plain(o.label), Pal.WHITE if o.enabled else Color("786a75")], [Ui.plain(str(o.hint)), Pal.GOLD if o.enabled else Color("6b6173")]]:
		if str(e[0]) != "":
			var l := Ui.label(e[0], "text", e[1])
			l.clip_text = true
			v.add_child(l)
	row.add_child(v)
	if council and room.council.get("mine") != null and int(room.council.mine) == i:
		var m := Ui.label("Your vote" if room.council.kind == "vote" else "Your secret", "text", Pal.GOLD)
		m.size_flags_vertical = SIZE_SHRINK_CENTER
		row.add_child(m)
	b.add_child(row)
	return b

func _my_vote() -> int:
	return int(room.council.mine) if is_council() and room.council.get("mine") != null else -1

## Until the next page, a refusal, a new connection, or long enough for a page that says the same again.
func _send_once() -> void:
	_sent = true
	get_tree().create_timer(4.0).timeout.connect(func() -> void: _sent = false)

func _finish() -> void:
	_text.finish()

func _told() -> void:
	create_tween().tween_property(_options, "modulate:a", 1.0, 0.15)

func _input(e: InputEvent) -> void:
	if _writing and not Ui.has_popup() and ((e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT) or e.is_action_pressed("ui_accept")):
		_finish()
		# This press was for the text, not for the option under it.
		get_viewport().set_input_as_handled()

## A page longer than the book: arrows go on reading where there is no other option to go to, Page Up and Down anywhere.
func _shortcut_input(e: InputEvent) -> void:
	if Ui.has_popup() or _writing or not e.is_pressed():
		return
	var at := get_viewport().gui_get_focus_owner()
	var last := _options.get_child_count() - 1
	var on: int = at.get_index() if at and at.get_parent() == _options else -1
	if e.is_action_pressed("ui_page_down", true) or (e.is_action_pressed("ui_down", true) and (on == last or on < 0)):
		_scroll.scroll_vertical += 30
	elif e.is_action_pressed("ui_page_up", true) or (e.is_action_pressed("ui_up", true) and on <= 0):
		_scroll.scroll_vertical -= 30

func on_events(events: Array) -> void:
	for e: Dictionary in events:
		if e.e == "council_decided" and _table:
			_table.reveal_next = true
		if e.get("player") == null or not Game.is_me(e.player):
			continue
		match e.e:
			"story_advanced":
				if not _said:
					_said = true
					_chapter_done(int(e.chapter))
			"hp_changed":
				if int(e.delta) < 0:
					Fx.flash(Pal.RED, 0.3)
					Audio.sfx("hit_light")
				else:
					Audio.sfx("heal")
				Fx.float_text(self, Vector2(78, 44), "%+d HP" % e.delta, Pal.GREEN if int(e.delta) > 0 else Pal.RED_LIGHT)

## A ribbon across the foot of the book: the Journal has a new page.
func _chapter_done(chapter: int) -> void:
	Audio.sfx("chapter_done")
	var p := Ui.panel("panel")
	p.mouse_filter = MOUSE_FILTER_IGNORE
	var h := MenuKit.hbox(8)
	p.add_child(h)
	h.add_child(Ui.icon(Assets.tex("ui/journal.png")))
	h.add_child(Ui.label("%s is in your Journal" % CHAPTERS[clampi(chapter, 0, 5)], "text", Pal.GOLD))
	if chapter == 4:
		var id := str(TtProfile.story(str(me()["class"])).get("keepsake", ""))
		if id != "":
			h.add_child(Ui.icon(Assets.relic(id)))
			h.add_child(Ui.label("Yours to keep: %s" % Game.thing("relics", id).get("name", "a keepsake"), "text", Pal.TEAL))
	add_child(p)
	p.reset_size()
	var x: float = (_book.position.x + _book.size.x / 2) if _book else 320.0
	p.position = Vector2(roundf(x - p.size.x / 2), 296)
	p.modulate.a = 0.0
	var t := p.create_tween()
	t.tween_property(p, "modulate:a", 1.0, 0.25)
	if not Fx.reduced:
		Fx.burst(self, Vector2(x, 296), [Pal.GOLD, Pal.WHITE, Pal.TEAL], {"count": 12, "speed": 40.0})
