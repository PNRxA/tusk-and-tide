extends Control
## The daily leaderboard of the online server: alone or as a party, today and the days before.
## setup({back: "daily" | "profile"}) says where Back goes.

const DAY := 86400
const DAYS := 14

var _back_to := "daily"
var _party := false
var _day := 0
var _board := {}
var _tabs: Array[Button] = []
var _earlier: Button
var _later: Button
var _date: Label
var _list: VBoxContainer
var _mine: Control
var _note: Label
var _retry: Button
var _today := 0
var _answered := false

func _ready() -> void:
	Audio.music("title")
	add_child(MenuKit.bg("event", 0.5))
	add_child(MenuKit.motes("motes", 20))
	var head := MenuKit.header("Leaderboard", _back)
	head.add_child(MenuKit.gap())
	_earlier = _arrow("arrow_left", 1)
	head.add_child(_earlier)
	_date = Ui.label("", "text", Pal.TEXT, 2)
	_date.custom_minimum_size.x = 80
	_date.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	head.add_child(_date)
	_later = _arrow("arrow_right", -1)
	head.add_child(_later)
	head.add_child(MenuKit.gap())
	for e in [["Alone", false], ["Together", true]]:
		var b := MenuKit.tab(e[0], func() -> void: _show_side(e[1]), 74)
		_tabs.append(b)
		head.add_child(b)
	add_child(head)
	var p := Ui.panel("panel")
	p.position = Vector2(60, 40)
	p.custom_minimum_size = Vector2(520, 254)
	add_child(p)
	var s := MenuKit.scroll(Vector2(496, 230))
	p.add_child(s)
	_list = MenuKit.vbox(3)
	_list.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(_list)
	_note = MenuKit.para("", 420, "text", MenuKit.SOFT)
	_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_note.position = Vector2(110, 130)
	_note.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_note)
	_retry = Ui.button("Try again", _again, 90)
	_retry.position = Vector2(275, 190)
	_retry.hide()
	add_child(_retry)
	_mine = Control.new()
	_mine.position = Vector2(60, 300)
	_mine.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_mine)
	_today = int(Time.get_unix_time_from_datetime_string(str(TtProfile.daily_seed()).trim_prefix("DAILY-"))) / DAY
	Client.daily_board.connect(show_board)
	Client.error.connect(_on_error)
	Client.disconnected.connect(_on_disconnected)
	Net.quiet = true
	tree_exiting.connect(func() -> void: Net.quiet = false)
	_show_side(false)
	_ask()

func setup(args: Dictionary) -> void:
	_back_to = args.get("back", "daily")

func _arrow(id: String, by: int) -> Button:
	var b := Ui.button("", func() -> void:
		_day = clampi(_day + by, 0, DAYS)
		_ask())
	b.icon = Assets.tex("ui/%s.png" % id)
	b.custom_minimum_size = Vector2(22, 18)
	b.size_flags_vertical = SIZE_SHRINK_CENTER
	return b

func date() -> String:
	return Time.get_date_string_from_unix_time((_today - _day) * DAY)

func _ask() -> void:
	_date.text = "Today" if _day == 0 else ("Yesterday" if _day == 1 else date())
	_earlier.disabled = _day >= DAYS
	_later.disabled = _day <= 0
	_board = {}
	_answered = false
	_retry.text = "Try again" if Net.has_server() else "Settings"
	if not Net.has_server():
		_say(Net.NO_SERVER + " Climbs on this computer count for your own records, but are not on the board.", true)
		return
	_say("One moment...")
	Net.go_online()
	Client.request_daily(date())

func _again() -> void:
	if not Net.has_server():
		await Net.ask_for_server()
	if is_inside_tree():
		_ask()

func _on_disconnected(code: String, reason: String) -> void:
	_say("The leaderboard is on the online server, and that does not answer. Climbs on this computer count for your own records, but are not on the board."
		if code == "unreachable" else str(Net.FRIENDLY.get(code, ["", reason])[1]), true)

func _on_error(code: String, message: String) -> void:
	if code == "not_offered":
		_say("This server keeps no leaderboard. Pick another one under Settings.")
	elif code == "bad_date":
		_say("Nothing is known about that day.")
	elif not _answered:
		_say(message, true)

func _say(text: String, again := false) -> void:
	_note.text = text
	_retry.visible = again
	MenuKit.clear(_list)
	MenuKit.clear(_mine)

func show_board(b: Dictionary) -> void:
	if str(b.date) != date():
		return	# of a day we have left again
	var first := not _answered
	_answered = true
	_board = b
	# Nobody here, but a place of our own on the other side: start there.
	if first and b.mine != null and (b.mine.players.size() > 1) != _party and (b.party if _party else b.solo).is_empty():
		_party = not _party
	_show_side(_party)

func _show_side(party: bool) -> void:
	_party = party
	for i in 2:
		_tabs[i].set_pressed_no_signal((i == 1) == party)
	if _board.is_empty():
		return
	_say("")
	var all: Array = _board.party if party else _board.solo
	var mine: Variant = _board.mine
	if mine != null and (mine.players.size() > 1) != party:
		mine = null
	var listed := false
	for i in all.size():
		var e: Dictionary = all[i]
		var me: bool = mine != null and int(e.rank) == int(mine.rank) and str(e.players) == str(mine.players)
		listed = listed or me
		var r := _row(e, me)
		_list.add_child(r)
		if i < 12:
			MenuKit.enter(r, i)
		if me:
			_find.call_deferred(r)
	if all.is_empty():
		_note.text = ("No party has" if party else "Nobody has") + (" finished today's climb yet." if _day == 0 else " finished a climb that day.")
	if mine != null and not listed:
		var r := _row(mine, true)
		r.custom_minimum_size.x = 520
		_mine.add_child(r)
	elif not listed:
		MenuKit.centered(_mine, "Climb online from Daily Climb and your score lands here." if _day == 0 else "You were not on the mountain that day.", Vector2(260, 8), "text", MenuKit.SOFT, 2, 500)

func _find(r: Control) -> void:
	await get_tree().process_frame
	if is_instance_valid(r) and r.is_inside_tree():
		(_list.get_parent() as ScrollContainer).ensure_control_visible(r)

func _row(e: Dictionary, me: bool) -> Control:
	var p := Ui.panel("panel" if me else "panel_dark")
	p.custom_minimum_size = Vector2(486, 32)
	p.focus_mode = FOCUS_ALL
	if me:
		p.self_modulate = Color(1.5, 1.35, 1.1)
	var h := MenuKit.hbox(8)
	p.add_child(h)
	var place := Control.new()
	place.custom_minimum_size = Vector2(26, 16)
	place.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(place)
	if int(e.rank) <= 3:
		var m := Ui.icon(Assets.tex("ui/medal_%d.png" % e.rank))
		m.position.x = 5
		place.add_child(m)
	else:
		var n := Ui.label(str(e.rank), "text", Pal.DIM)
		n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		n.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		n.size = Vector2(26, 16)
		place.add_child(n)
	var wide: int = 250 if e.players.size() == 1 else 310 / e.players.size() - 8
	for q: Dictionary in e.players:
		var one := MenuKit.hbox(3)
		one.add_child(MenuKit.head(q["class"]))
		var l := Ui.label(q.name, "text", Pal.WHITE if me else Pal.TEXT)
		l.clip_text = true
		l.custom_minimum_size.x = wide - 19
		l.size_flags_vertical = SIZE_SHRINK_CENTER
		one.add_child(l)
		h.add_child(one)
	h.add_child(MenuKit.gap())
	if e.victory:
		var c := Ui.icon(Assets.tex("ui/leader_crown.png"))
		c.size_flags_vertical = SIZE_SHRINK_CENTER
		h.add_child(c)
	var f := Ui.label("Dawn" if e.victory else "Floor %d" % e.floors, "text", Pal.GOLD if e.victory else MenuKit.SOFT)
	f.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(f)
	var sc := Ui.label(str(e.score), "title", Pal.GOLD if me else Pal.WHITE)
	sc.custom_minimum_size.x = 44
	sc.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	h.add_child(sc)
	return p

func _back() -> void:
	Client.disconnect_from_server()
	if _back_to == "profile":
		Router.go("profile")
	else:
		Router.go("lobby", {"mode": "daily"})

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel") and not Ui.has_popup():
		accept_event()
		_back()
