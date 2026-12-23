class_name JoinDialog
extends Modal
## Games nearby on the left, one click to join; a room code on the right, on a game server or at an address on the same network.
## Friends anywhere else come with `CodeDialog`.
## `closed` carries the lobby screen's arguments.

var _code: LineEdit
var _addr: LineEdit
var _where: OptionButton
var _ok: Button
var _hint: Label
var _set: Button
var _near: VBoxContainer
var _none: Label
var _wave: TextureRect
var _t := 0.0

func _init() -> void:
	super()
	var halves := MenuKit.hbox(14)
	body.add_child(halves)
	if not OS.has_feature("web"):
		halves.add_child(_nearby())
		var line := ColorRect.new()
		line.color = Color("544857")
		line.custom_minimum_size.x = 1
		halves.add_child(line)
	var right := MenuKit.vbox(7)
	halves.add_child(right)
	var t := Ui.label("Join a room", "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	right.add_child(t)
	_code = LineEdit.new()
	_code.max_length = 6
	_code.placeholder_text = "ROOM"
	_code.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_code.custom_minimum_size = Vector2(200, 44)
	_code.add_theme_font_override("font", Ui.font("huge"))
	_code.add_theme_font_size_override("font_size", 32)
	_code.add_theme_color_override("font_color", Pal.GOLD)
	_code.text_changed.connect(_typed)
	_code.text_submitted.connect(func(_t: String) -> void: _go())
	right.add_child(_code)
	var row := MenuKit.hbox(6)
	row.add_child(Ui.label("Where"))
	_where = OptionButton.new()
	_where.add_item("Game server")
	_where.add_item("Same network")
	_where.size_flags_horizontal = SIZE_EXPAND_FILL
	_where.select(0 if Net.has_server() else 1)
	_where.item_selected.connect(func(_i: int) -> void: _refresh())
	row.add_child(_where)
	right.add_child(row)
	_addr = LineEdit.new()
	_addr.placeholder_text = "Host's address, like 192.168.1.5"
	_addr.text = str(TtProfile.setting("lan_address", ""))
	_addr.text_changed.connect(func(_t: String) -> void: _refresh())
	right.add_child(_addr)
	_hint = MenuKit.para("", 200, "text", Pal.DIM)
	right.add_child(_hint)
	_set = Ui.button("Settings", func() -> void:
		await Net.ask_for_server()
		_refresh(), 90)
	_set.size_flags_horizontal = SIZE_SHRINK_CENTER
	right.add_child(_set)
	var foot := MenuKit.hbox(8)
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	foot.add_child(Ui.button("Cancel", cancel, 70))
	_ok = Ui.button("Next", _go, 70)
	_ok.theme_type_variation = "Primary"
	foot.add_child(_ok)
	right.add_child(foot)
	_code.ready.connect(_code.grab_focus.call_deferred)
	_refresh()

# ------------------------------------------------------------------ nearby

const LOOKING := "Looking for games on this network."

func _nearby() -> Control:
	var v := MenuKit.vbox(6)
	var top := MenuKit.hbox(6)
	_wave = Ui.icon(Assets.tex("ui/nearby.png"))
	_wave.size_flags_vertical = SIZE_SHRINK_CENTER
	top.add_child(_wave)
	top.add_child(Ui.label("Games nearby", "title", Pal.GOLD))
	v.add_child(top)
	var hold := PanelContainer.new()
	hold.add_theme_stylebox_override("panel", Ui.box("panel_dark"))
	v.add_child(hold)
	var s := MenuKit.scroll(Vector2(246, 146))
	hold.add_child(s)
	_near = MenuKit.vbox(4)
	_near.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(_near)
	_empty()
	return v

func _empty() -> void:
	_t = 0.0
	_none = MenuKit.para(LOOKING, 236, "text", MenuKit.SOFT)
	_near.add_child(_none)

func _ready() -> void:
	super()
	if _near == null:
		return
	Client.lan_games.connect(show_games)
	if not Client.start_lan_search():
		_none.text = "This computer does not let the game look around the network. The host's address and code still work."

func _exit_tree() -> void:
	if _near and Client.is_lan_searching():
		Client.stop_lan_search()

func _process(delta: float) -> void:
	_t += delta
	if _wave and not Fx.reduced:
		_wave.modulate.a = 0.75 + 0.25 * sin(_t * 4.0)
	if is_instance_valid(_none) and _t > 4.0 and _none.text == LOOKING:
		_none.text = "Nobody yet. A friend on this network can host with \"Same network\", or open a running climb from its menu. It shows up here by itself."

func show_games(games: Array) -> void:
	# Whoever steps through the list with the keyboard stays where they are.
	var on := ""
	for b in _near.get_children():
		if b is Button and b.has_focus():
			on = b.get_meta("id")
	MenuKit.clear(_near)
	if games.is_empty():
		_empty()
	for g: Dictionary in games:
		var b := game(g, func() -> void: close({"mode": "join", "code": g.code, "address": g.address}))
		b.set_meta("id", str(g.id))
		_near.add_child(b)
		if on == str(g.id):
			b.grab_focus()

## One open game: whose, where, how many. `g` as in `lan_games` or `rooms`.
static func game(g: Dictionary, act_: Callable, width := 238) -> Button:
	var full: bool = g.players >= g.max_players
	var b := MenuKit.plaque(Vector2(width, 44), act_)
	b.toggle_mode = false
	b.add_theme_stylebox_override("pressed", Ui.box("panel_dark"))
	b.add_theme_stylebox_override("disabled", Ui.box("panel_dark"))
	b.disabled = full or not g.compatible
	if b.disabled:
		b.modulate = Color(0.65, 0.65, 0.75)
	var h := MenuKit.hbox(6)
	h.set_anchors_preset(PRESET_FULL_RECT)
	h.offset_left = 10
	h.offset_right = -10
	h.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(h)
	var v := MenuKit.vbox(0)
	v.size_flags_vertical = SIZE_SHRINK_CENTER
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	v.mouse_filter = MOUSE_FILTER_IGNORE
	h.add_child(v)
	var who := Ui.label("%s's party" % g.host, "text", Pal.GOLD)
	who.clip_text = true
	v.add_child(who)
	var where := "Choosing climbers" if not g.started else "Act %d, floor %d" % [g.act, g.floor]
	var note := MenuKit.mode_note(g)
	if note != "":
		where += ", " + note
	elif int(g.extinction) > 0:
		where += ", Extinction %d" % g.extinction
	if not g.compatible:
		where = "Another version of the game"
	var w := Ui.label(where, "text", Pal.TEXT)
	w.clip_text = true
	v.add_child(w)
	var side := MenuKit.vbox(3)
	side.size_flags_vertical = SIZE_SHRINK_CENTER
	side.mouse_filter = MOUSE_FILTER_IGNORE
	h.add_child(side)
	var act := Ui.label("Full" if full else ("Join" if g.compatible else "-"), "text", Pal.DIM if b.disabled else Pal.GREEN)
	act.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	side.add_child(act)
	side.add_child(MenuKit.pips(g.players, g.max_players, Pal.TEAL))
	return b

# ------------------------------------------------------------------ code

func _typed(t: String) -> void:
	var at := _code.caret_column
	_code.text = t.to_upper().strip_edges()
	_code.caret_column = at
	_refresh()

func _refresh() -> void:
	_addr.visible = _where.selected == 1
	var nowhere := _where.selected == 0 and not Net.has_server()
	_set.visible = nowhere
	_hint.text = Net.NO_SERVER if nowhere else "You can join at any time, even in the middle of a fight."
	_ok.disabled = nowhere or _code.text.length() < 4 or (_addr.visible and _addr.text.strip_edges() == "")

func _go() -> void:
	if _ok.disabled:
		return
	var a := ""
	if _addr.visible:
		a = _addr.text.strip_edges()
		TtProfile.set_setting("lan_address", a)
	close({"mode": "join", "code": _code.text, "address": a})
