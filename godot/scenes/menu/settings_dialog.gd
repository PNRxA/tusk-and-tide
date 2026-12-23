class_name SettingsDialog
extends Modal
## All settings; opens from the title and during a run: `Ui.open(SettingsDialog.new())`.
## Everything is saved in the profile as it changes. Keys: volume_*, fullscreen, window_scale, screen_shake,
## reduced_motion, fast_mode, text_speed, status_shapes, server, lilypad_server, online_relay_only (always),
## online_host_relay_only (the choice in the windows for hosting).

var _pages := {}
var _tabs := {}
var _box: VBoxContainer
var _name: LineEdit
var _server: LineEdit
var _lily: LineEdit
var _lily_says: Label

## Window settings at start-up and on change.
static func apply_window() -> void:
	if DisplayServer.get_name() == "headless" or OS.has_feature("web"):
		return
	var full := bool(TtProfile.setting("fullscreen", false))
	var now := DisplayServer.window_get_mode()
	if full:
		if now != DisplayServer.WINDOW_MODE_FULLSCREEN:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
		return
	if now == DisplayServer.WINDOW_MODE_FULLSCREEN:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	var k := int(TtProfile.setting("window_scale", 0))
	if k > 0:
		DisplayServer.window_set_size(Vector2i(640, 360) * k)

func _init() -> void:
	super()
	body.add_theme_constant_override("separation", 6)
	var t := Ui.label("Settings", "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	var tabs := MenuKit.hbox(2)
	tabs.alignment = BoxContainer.ALIGNMENT_CENTER
	body.add_child(tabs)
	for n in ["Sound", "Display", "Play", "Online", "Account"]:
		var b := MenuKit.tab(n, _show.bind(n), 62)
		_tabs[n] = b
		tabs.add_child(b)
	var hold := PanelContainer.new()
	hold.add_theme_stylebox_override("panel", Ui.box("panel_dark"))
	hold.custom_minimum_size = Vector2(330, 166)
	body.add_child(hold)
	_sound(_page(hold, "Sound"))
	_display(_page(hold, "Display"))
	_play(_page(hold, "Play"))
	_online(_page(hold, "Online"))
	_account(_page(hold, "Account"))
	var ok := Ui.button("Done", cancel, 90)
	ok.theme_type_variation = "Primary"
	ok.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.add_child(ok)
	_show("Sound")

func _page(into: Control, id: String) -> VBoxContainer:
	var v := MenuKit.vbox(7)
	into.add_child(v)
	_pages[id] = v
	return v

func _show(id: String) -> void:
	for p in _pages:
		_pages[p].visible = p == id
		_tabs[p].set_pressed_no_signal(p == id)

func _row(v: Control, text: String, c: Control, note := "") -> void:
	var h := MenuKit.hbox(8)
	var l := Ui.label(text)
	l.custom_minimum_size.x = 108
	h.add_child(l)
	h.add_child(c)
	v.add_child(h)
	if note != "":
		var n := Ui.label(note, "text", Pal.DIM)
		n.size_flags_horizontal = SIZE_EXPAND_FILL
		h.add_child(n)

func _toggle(v: Control, text: String, key: String, def: bool, note := "", then := Callable()) -> void:
	var c := CheckBox.new()
	c.text = text
	c.button_pressed = bool(TtProfile.setting(key, def))
	c.toggled.connect(func(on: bool) -> void:
		TtProfile.set_setting(key, on)
		if then.is_valid():
			then.call(on))
	v.add_child(c)
	if note != "":
		c.tooltip_text = ""
		var n := Ui.label(note, "text", Pal.DIM)
		var m := MarginContainer.new()
		m.add_theme_constant_override("margin_left", 20)
		m.add_theme_constant_override("margin_top", -8)
		m.add_child(n)
		v.add_child(m)

func _choice(v: Control, text: String, key: String, names: Array, values: Array, def: Variant, then := Callable()) -> void:
	var row := MenuKit.hbox(2)
	var all: Array[Button] = []
	for i in names.size():
		var b := Ui.button(names[i], func() -> void:
			TtProfile.set_setting(key, values[i])
			for k in all.size():
				all[k].set_pressed_no_signal(k == i)
			if then.is_valid():
				then.call())
		b.toggle_mode = true
		b.button_pressed = TtProfile.setting(key, def) == values[i]
		all.append(b)
		row.add_child(b)
	_row(v, text, row)

# ------------------------------------------------------------------ pages

func _sound(v: Control) -> void:
	for e in [["Everything", "master", 0.9], ["Music", "music", 0.6], ["Sound effects", "sfx", 0.8]]:
		var s := HSlider.new()
		s.max_value = 100
		s.step = 5
		s.value = float(TtProfile.setting("volume_" + e[1], e[2])) * 100.0
		s.custom_minimum_size = Vector2(150, 14)
		s.size_flags_vertical = SIZE_SHRINK_CENTER
		var n := Ui.label("%d" % s.value, "text", Pal.GOLD)
		n.custom_minimum_size.x = 24
		s.value_changed.connect(func(x: float) -> void:
			n.text = "%d" % x
			Audio.set_volume(e[1], x / 100.0)
			if e[1] != "music":
				Audio.sfx("coin"))
		var h := MenuKit.hbox(8)
		h.add_child(s)
		h.add_child(n)
		_row(v, e[0], h)
	v.add_child(MenuKit.para("All music, animal noises and effects were made with ElevenLabs.", 290, "text", Pal.DIM))

func _display(v: Control) -> void:
	_toggle(v, "Fullscreen", "fullscreen", false, "", func(_on: bool) -> void: apply_window())
	_choice(v, "Window size", "window_scale", ["x1", "x2", "x3", "x4"], [1, 2, 3, 4], 2, apply_window)
	_toggle(v, "Screen shake", "screen_shake", true, "", func(on: bool) -> void:
		if "shake_on" in Fx:
			Fx.set("shake_on", on))
	_toggle(v, "Reduced motion", "reduced_motion", false, "Fewer particles, flashes and moving screens.", Fx.set_reduced)
	_toggle(v, "Shapes on statuses", "status_shapes", false, "Marks buffs and debuffs with shapes, not only colour.")

func _play(v: Control) -> void:
	_toggle(v, "Fast mode", "fast_mode", false, "Shorter animations in fights.")
	_choice(v, "Story text", "text_speed", ["Slow", "Normal", "Fast", "Instant"], ["slow", "normal", "fast", "instant"], "normal")
	var row := MenuKit.hbox(6)
	row.add_child(Ui.button("How to Play", func() -> void: Ui.open(HowToPlay.new()), 90))
	row.add_child(Ui.button("Show hints again", func() -> void:
		TtProfile.set_setting("hints_seen", [])
		Ui.toast("Your next fight points things out again.", "good"), 110))
	v.add_child(row)

func _account(v: Control) -> void:
	_name = LineEdit.new()
	_name.max_length = 16
	_name.text = TtProfile.player_name()
	_name.custom_minimum_size.x = 170
	_name.focus_exited.connect(_save_name)
	_name.text_submitted.connect(func(_t: String) -> void: _save_name())
	_row(v, "Your name", _name)
	var r := Ui.button("Reset progress", _reset)
	r.theme_type_variation = "Red"
	r.size_flags_horizontal = SIZE_SHRINK_BEGIN
	r.disabled = Router.current == "run"
	v.add_child(r)

func _online(v: Control) -> void:
	v.add_theme_constant_override("separation", 5)
	_server = LineEdit.new()
	_server.placeholder_text = "Such as play.example.com"
	_server.text = str(TtProfile.setting("server", ""))
	_server.custom_minimum_size.x = 170
	_server.text_changed.connect(func(t: String) -> void: TtProfile.set_setting("server", t.strip_edges()))
	_row(v, "Game server", _server)
	v.add_child(MenuKit.para("For the leaderboard and public rooms. Friends with a code need none.", 290, "text", Pal.DIM))
	# Part of the address is a secret, so it is not for everybody who looks over the shoulder.
	_lily = LineEdit.new()
	_lily.secret = true
	_lily.placeholder_text = "Leave empty for the usual one"
	_lily.text = str(TtProfile.setting("lilypad_server", ""))
	_lily.custom_minimum_size.x = 170
	_lily.text_changed.connect(func(t: String) -> void:
		TtProfile.set_setting("lilypad_server", t.strip_edges())
		_check_lily())
	_row(v, "Lilypad server", _lily)
	_lily_says = MenuKit.para("", 306, "text", Pal.DIM)
	v.add_child(_lily_says)
	_check_lily()
	_toggle(v, "Always relay only", "online_relay_only", false, "Hides your internet address from friends, also when you join.\nSlower. For one game, choose it when you host.")

func _check_lily() -> void:
	var why := Online.problem()
	_lily_says.text = "Brings friends together who play with a code." if why == "" else why
	_lily_says.add_theme_color_override("font_color", Pal.DIM if why == "" else Pal.RED_LIGHT)

func _save_name() -> void:
	if _name.text.strip_edges() != "" and _name.text != TtProfile.player_name():
		_name.text = TtProfile.set_player_name(_name.text)

func close(result: Variant) -> void:
	_save_name()
	super(result)

func _reset() -> void:
	if await Ui.confirm("Forget everything?", "Statistics, discoveries and achievements will be gone for good.", "Reset", "Keep"):
		TtProfile.reset_progress()
		Ui.toast("Progress reset.", "info")
