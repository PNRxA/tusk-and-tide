class_name HostDialog
extends Modal
## Where to host, optional seed. `closed` carries the lobby screen's arguments.

## code (friends anywhere), lan (same network) or server.
var _way := "code"
var _lan: bool:
	get: return _way == "lan"
var _tabs: Array[Button] = []
var _note: Label
var _seed: LineEdit
var _public: CheckBox
var _hide: CheckBox
var _hide_note: Label
var _set: Button
var _ok: Button
var _climb := "Standard"
var _how: Button
var _seed_row: Control

func _init() -> void:
	super()
	body.add_theme_constant_override("separation", 7)
	var t := Ui.label("Host a game", "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	var row := MenuKit.hbox(6)
	for e in [["With a code", "code"], ["Same network", "lan"], ["Game server", "server"]]:
		var b := MenuKit.tab(e[0], func() -> void: _pick(e[1]), 92)
		b.set_meta("way", e[1])
		_tabs.append(b)
		row.add_child(b)
	body.add_child(row)
	_note = MenuKit.para("", 288, "text", MenuKit.SOFT)
	_note.custom_minimum_size.y = 28
	body.add_child(_note)
	_set = Ui.button("Settings", _settings, 90)
	_set.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.add_child(_set)
	var c := MenuKit.hbox(6)
	c.add_child(Ui.label("Climb"))
	_how = Ui.button("", _choose, 120)
	_how.size_flags_horizontal = SIZE_EXPAND_FILL
	c.add_child(_how)
	body.add_child(c)
	_public = CheckBox.new()
	_public.text = "Show in the public room list"
	body.add_child(_public)
	_hide = Online.hide_box("The online server still sees every address.")
	_hide.size_flags_horizontal = SIZE_FILL
	_hide.button_pressed = Online.will_hide()
	body.add_child(_hide)
	_hide_note = MenuKit.para(Online.HIDE_HOST, 288, "text", Pal.DIM)
	body.add_child(_hide_note)
	var s := MenuKit.hbox(6)
	s.add_child(Ui.label("Seed"))
	_seed = LineEdit.new()
	_seed.placeholder_text = "Leave empty for a new mountain"
	_seed.max_length = 24
	_seed.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(_seed)
	body.add_child(s)
	_seed_row = s
	var foot := MenuKit.hbox(8)
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	foot.add_child(Ui.button("Cancel", cancel, 70))
	_ok = Ui.button("Open the room", _go, 100)
	_ok.theme_type_variation = "Primary"
	foot.add_child(_ok)
	body.add_child(foot)
	_pick("code" if Online.available() else "server" if Net.has_server() else "lan")

func _choose() -> void:
	var d := ModePicker.new().with(true)
	Ui.open(d)
	var id: Variant = await d.closed
	if id != null and is_inside_tree():
		_climb = id
		_pick(_way)

func _settings() -> void:
	await Net.ask_for_server()
	_pick(_way)

func _pick(way: String) -> void:
	_way = way
	for b in _tabs:
		b.set_pressed_no_signal(b.get_meta("way") == way)
		b.modulate = Color.WHITE if _missing(b.get_meta("way")) == "" else Color(0.6, 0.6, 0.7)
	var m := MenuKit.mode(_climb)
	_how.text = m.name
	_how.icon = Assets.tex("ui/%s.png" % m.icon)
	# Daily, weekly and custom climbs bring their own.
	_seed_row.modulate.a = 1.0 if _climb in ["Standard", "Endless"] else 0.4
	_seed.editable = _climb in ["Standard", "Endless"]
	var nowhere := _missing(way) != ""
	_set.visible = nowhere
	_ok.disabled = nowhere
	_public.disabled = way != "server" or nowhere
	_public.modulate.a = 0.45 if _public.disabled else 1.0
	# Only a code goes by way of a server that could stand in between.
	_hide.visible = way == "code" and not nowhere
	_hide_note.visible = _hide.visible
	_public.visible = not _hide.visible
	frame.reset_size()
	_note.text = _missing(way) if nowhere else {
		"code": "Runs on this computer. You get a code, and friends anywhere join with it, now or halfway up.",
		"lan": "Runs on this computer. Everybody on this network finds the game under Join a Game, now or halfway up.",
		"server": "Runs on the game server in Settings. Friends who play on it, too, join with the room code."}[way]

## What stands in the way of hosting so, as a sentence.
func _missing(way: String) -> String:
	return Online.problem() if way == "code" else Net.NO_SERVER if way == "server" and not Net.has_server() else ""

func _go() -> void:
	if _way != "server" and not TtClient.local_save().is_empty() and not await Ui.confirm("Start over?", "Your saved solo run will be abandoned.", "Host", "Keep it"):
		return
	if _way == "code":
		Online.keep_hiding(_hide.button_pressed)
	close({"mode": "host", "lan": _lan, "online": _way == "code", "climb": _climb, "seed": _seed.text.strip_edges() if _seed.editable else "", "public": _public.button_pressed and _way == "server"})
