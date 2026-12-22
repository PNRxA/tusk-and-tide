class_name HostDialog
extends Modal
## Where to host, optional seed. `closed` carries the lobby screen's arguments.

var _lan := false
var _tabs: Array[Button] = []
var _note: Label
var _seed: LineEdit
var _public: CheckBox
var _set: Button
var _ok: Button

func _init() -> void:
	super()
	body.add_theme_constant_override("separation", 7)
	var t := Ui.label("Host a game", "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	var row := MenuKit.hbox(6)
	for e in [["Online", false], ["Same network", true]]:
		var b := MenuKit.tab(e[0], func() -> void: _pick(e[1]), 118)
		_tabs.append(b)
		row.add_child(b)
	body.add_child(row)
	_note = MenuKit.para("", 242, "text", MenuKit.SOFT)
	_note.custom_minimum_size.y = 28
	body.add_child(_note)
	_set = Ui.button("Settings", _settings, 90)
	_set.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.add_child(_set)
	_public = CheckBox.new()
	_public.text = "Show in the public room list"
	body.add_child(_public)
	var s := MenuKit.hbox(6)
	s.add_child(Ui.label("Seed"))
	_seed = LineEdit.new()
	_seed.placeholder_text = "Leave empty for a new mountain"
	_seed.max_length = 24
	_seed.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(_seed)
	body.add_child(s)
	var foot := MenuKit.hbox(8)
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	foot.add_child(Ui.button("Cancel", cancel, 70))
	_ok = Ui.button("Open the room", _go, 100)
	_ok.theme_type_variation = "Primary"
	foot.add_child(_ok)
	body.add_child(foot)
	_pick(not Net.has_server())

func _settings() -> void:
	await Net.ask_for_server()
	_pick(_lan)

func _pick(lan: bool) -> void:
	_lan = lan
	_tabs[0].set_pressed_no_signal(not lan)
	_tabs[1].set_pressed_no_signal(lan)
	var nowhere := not lan and not Net.has_server()
	_set.visible = nowhere
	_ok.disabled = nowhere
	_public.disabled = lan or nowhere
	_public.modulate.a = 0.45 if _public.disabled else 1.0
	_note.text = Net.NO_SERVER if nowhere else "Runs on this computer. Everybody on this network finds the game under Join a Game, now or halfway up." if lan \
		else "Runs on the server in Settings. Friends anywhere join with the code, now or halfway up."

func _go() -> void:
	if _lan and not TtClient.local_save().is_empty() and not await Ui.confirm("Start over?", "Your saved solo run will be abandoned.", "Host", "Keep it"):
		return
	close({"mode": "host", "lan": _lan, "seed": _seed.text.strip_edges(), "public": _public.button_pressed and not _lan})
