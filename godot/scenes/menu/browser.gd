extends Control
## Open rooms on the server.

var _list: VBoxContainer
var _note: Label
var _age := 0.0
var _rooms: Array = []

func _ready() -> void:
	Audio.music("title")
	add_child(MenuKit.bg("event", 0.5))
	add_child(MenuKit.motes("motes", 20))
	var head := MenuKit.header("Open Rooms", _back)
	add_child(head)
	head.add_child(MenuKit.gap())
	head.add_child(Ui.button("Join with Code", _code, 100))
	var p := Ui.panel("panel")
	p.position = Vector2(60, 40)
	p.custom_minimum_size = Vector2(520, 274)
	add_child(p)
	var s := MenuKit.scroll(Vector2(496, 250))
	p.add_child(s)
	_list = MenuKit.vbox(4)
	_list.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(_list)
	_note = MenuKit.centered(self, "", Vector2(320, 158), "text", MenuKit.SOFT, 0, 440)
	var foot := MenuKit.hbox(8)
	foot.position = Vector2(60, 324)
	foot.size = Vector2(520, 26)
	foot.add_child(Ui.button("Refresh", _refresh, 90))
	foot.add_child(MenuKit.gap())
	var q := Ui.button("Quick Play", func() -> void: Net.visit("lobby", {"mode": "quick"}), 110)
	q.theme_type_variation = "Primary"
	foot.add_child(q)
	add_child(foot)
	Client.rooms.connect(show_rooms)
	_note.text = "Looking for rooms on %s." % Net.server()
	Net.go_online()
	_refresh()

func _process(delta: float) -> void:
	_age += delta
	if _age > 5.0 and Client.is_online():
		_refresh()

func _refresh() -> void:
	_age = 0.0
	Client.list_rooms()

func show_rooms(rooms: Array) -> void:
	if rooms == _rooms and _list.get_child_count() > 0:
		return
	_rooms = rooms
	MenuKit.clear(_list)
	_note.text = "" if not rooms.is_empty() else "Nobody has an open room right now. Quick Play opens one for you."
	for r: Dictionary in rooms:
		_list.add_child(_row(r))

func _row(r: Dictionary) -> Control:
	var full: bool = r.players >= r.max_players
	var b := MenuKit.plaque(Vector2(486, 38), func() -> void:
		Net.visit("lobby", {"mode": "join", "code": r.code}))
	b.toggle_mode = false
	b.add_theme_stylebox_override("pressed", Ui.box("panel_dark"))
	b.add_theme_stylebox_override("disabled", Ui.box("panel_dark"))
	b.disabled = full
	if full:
		b.modulate = Color(0.6, 0.6, 0.7)
	var h := MenuKit.hbox(8)
	h.set_anchors_preset(PRESET_FULL_RECT)
	h.offset_left = 12
	h.offset_right = -12
	h.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(h)
	var where := "Choosing climbers"
	if r.started:
		where = "Act %d, floor %d. Drop in" % [r.act, r.floor]
	for e in [[r.host, 104, Pal.GOLD], [where + ("." if r.started else ""), 150, Pal.TEXT], [MenuKit.mode_note(r), 84, Pal.TEAL], ["Extinction %d" % r.extinction if int(r.extinction) > 0 else "", 76, Pal.RED_LIGHT]]:
		var l := Ui.label(e[0], "text", e[2])
		l.custom_minimum_size.x = e[1]
		l.clip_text = true
		l.size_flags_vertical = SIZE_SHRINK_CENTER
		h.add_child(l)
	h.add_child(MenuKit.gap())
	if full:
		h.add_child(Ui.label("Full", "text", Pal.DIM))
	var pips := MenuKit.pips(r.players, r.max_players, Pal.TEAL)
	h.add_child(pips)
	return b

func _code() -> void:
	var d := JoinDialog.new()
	Ui.open(d)
	var r: Variant = await d.closed
	if r is Dictionary:
		Net.visit("lobby", r)

func _back() -> void:
	Client.disconnect_from_server()
	Router.go("title")

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel") and not Ui.has_popup():
		accept_event()
		_back()
