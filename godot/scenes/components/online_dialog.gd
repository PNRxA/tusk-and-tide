class_name OnlineDialog
extends Modal
## Our own game, online for friends anywhere: the code, how it is going, who is here. From the lobby, and from the menu
## of a run, so that a friend can still come along later. Goes online by itself when it opens; a guest sees their line.

var _code: Label
var _copy: Button
var _state: Label
var _spin: TextureRect
var _why: Label
var _list: VBoxContainer
var _again: Button
var _lan: Button
var _stop: Button
var _said: Label
var _open: CheckBox
var _hide: CheckBox
var _hide_note: Label
var _status := ""
var _key := ""
var _age := 1.0
var _t := 0.0

func _init() -> void:
	super()
	body.add_theme_constant_override("separation", 6)
	var t := Ui.label("Play with friends anywhere", "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	var plate := Ui.panel("panel_dark")
	body.add_child(plate)
	var row := MenuKit.hbox(12)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.custom_minimum_size = Vector2(300, 40)
	plate.add_child(row)
	_code = Ui.label("", "huge", Pal.GOLD, 4)
	_code.size_flags_vertical = SIZE_SHRINK_CENTER
	row.add_child(_code)
	_copy = Online.copy_button(Online.code)
	row.add_child(_copy)
	var line := MenuKit.hbox(6)
	line.alignment = BoxContainer.ALIGNMENT_CENTER
	_spin = Ui.icon(Assets.tex("ui/nearby.png"))
	_spin.size_flags_vertical = SIZE_SHRINK_CENTER
	line.add_child(_spin)
	_state = Ui.label("")
	line.add_child(_state)
	_open = CheckBox.new()
	_open.text = "Open to new guests"
	_open.toggled.connect(func(on: bool) -> void: Client.set_online_open(on))
	Ui.tip(_open, func() -> Array: return [{"title": "", "text": "While closed, the code lets nobody in, not even a friend who has just lost the connection."}])
	line.add_child(_open)
	body.add_child(line)
	_hide = Online.hide_box(Online.HIDE_HOST + " The online server still sees every address.")
	_hide.toggled.connect(_set_hiding)
	body.add_child(_hide)
	_hide_note = _text(Pal.DIM)
	_hide_note.text = Online.HIDE_HOST
	_why = _text(Pal.TEXT)
	_said = _text(MenuKit.SOFT)
	_list = MenuKit.vbox(2)
	body.add_child(_list)
	var foot := MenuKit.hbox(8)
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	_stop = Ui.button("Stop hosting", _end, 90)
	_stop.theme_type_variation = "Red"
	foot.add_child(_stop)
	_lan = Ui.button("Same network", _to_lan, 96)
	foot.add_child(_lan)
	_again = Ui.button("Try again", _start, 80)
	foot.add_child(_again)
	var ok := Ui.button("Done", cancel, 70)
	ok.theme_type_variation = "Primary"
	foot.add_child(ok)
	body.add_child(foot)

func _text(color: Color) -> Label:
	var l := MenuKit.para("", 320, "text", color)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(l)
	return l

func _ready() -> void:
	super()
	Client.online_host_changed.connect(_changed)
	Client.server_url_changed.connect(func(_url: String) -> void: _draw_all())
	if _hosts() and not Online.is_hosting():
		_start()
	_draw_all()

func _hosts() -> bool:
	return Client.is_local() or Online.is_hosting()

func _changed(_info: Dictionary) -> void:
	_draw_all()

func _start() -> void:
	# A refusal comes as an `error`, which is a toast.
	if not Online.fake.has("host"):
		Client.host_online()
	_draw_all()

func _draw_all() -> void:
	var h := Online.host() if _hosts() else Online.guest()
	_status = str(h.get("status", "failed"))
	var code := str(h.get("code", ""))
	_code.text = code if code != "" else "- - - -" if _status in ["starting", "retrying"] else "No code"
	_code.add_theme_color_override("font_color", Pal.GOLD if code != "" and _status in ["online", "connected"] else Pal.DIM)
	_copy.visible = code != ""
	_state.text = Online.word(h) if _hosts() else Online.WORDS.get(_status, Online.way_alone(h))
	_state.add_theme_color_override("font_color", Online.color(_status))
	_spin.visible = _status in ["starting", "retrying"]
	_why.text = str(h.get("error", ""))
	_why.visible = _why.text != ""
	_again.visible = _hosts() and _status == "failed"
	_lan.visible = _hosts() and code == "" and _status in ["failed", "retrying"] and not Client.is_lan()
	_stop.visible = _hosts() and _status != "failed"
	_open.visible = _hosts() and _status in ["online", "retrying"]
	_open.set_pressed_no_signal(h.get("open", true))
	_hide.visible = _hosts()
	# With a full party there is no room for both; the box says it, too, when pointed at.
	_hide_note.visible = _hosts() and not _why.visible
	_hide.set_pressed_no_signal(Online.hides_all() if Online.on_air() else Online.will_hide())
	_said.text = _words(h)
	_list.visible = _hosts()
	var guests := Online.guests() if _hosts() else []
	var key := PartyDialog.key_of(guests)
	if key != _key:
		_key = key
		PartyDialog.fill(_list, guests)
	else:
		PartyDialog.refresh(_list, guests)
	set_meta("first_focus", _copy if _copy.visible else _again if _again.visible else _stop)
	frame.reset_size()

func _words(h: Dictionary) -> String:
	if not _hosts():
		return "This code leads to your friend's game. Others can join with it, too." + (" " + Online.way_help(h) if h.get("relay_only", false) or h.get("hide", false) else "")
	if Online.cannot_hide(h):
		return "To play now, untick the box. Addresses can be seen then."
	match _status:
		"failed":
			return "Your game goes on. Friends on this network still find it under Join a Game." if Client.is_lan() \
				else "Your game goes on. You can also open it to friends on the same network."
		"retrying":
			return "The code stays good." + ("" if Online.hides_all() else " Friends with a direct line play on.") if str(h.code) != "" else "Meanwhile you can open your game to friends on the same network."
		"online" when not h.get("open", true):
			return "Closed. Nobody can join now, not even a friend who has just lost the connection."
		"online":
			return ("Friends choose Join with Code and type this." + (" On this network it can still be joined by address." if Online.hides_all() and Client.is_lan() else " Nothing else is needed, now or halfway up.")) if PartyDialog.others().size() < 3 else "Your party is full. Seats of friends who are away stay theirs until you remove them."
	return ""

func _process(delta: float) -> void:
	_t += delta
	if _spin.visible and not Fx.reduced:
		_spin.modulate.a = 0.75 + 0.25 * sin(_t * 4.0)
	_age += delta
	if _age < 0.5:
		return
	_age = 0.0
	# Pings change without a signal.
	var h := Online.host() if _hosts() else Online.guest()
	if str(h.get("status", "failed")) != _status or PartyDialog.key_of(Online.guests()) != _key:
		_draw_all()
	elif not _hosts():
		_state.text = Online.way_alone(h)
	else:
		PartyDialog.refresh(_list, Online.guests())

func _end() -> void:
	var n := Online.guests().size()
	if n > 0 and not await Ui.confirm("Stop hosting?", "%s cut off. Your game goes on." % ("Your friend is" if n == 1 else "Your friends are"), "Stop", "Keep it"):
		return
	Client.stop_hosting_online()
	close(null)

## Whoever is here is connected the old way, so it takes a new start and a new code.
func _set_hiding(on: bool) -> void:
	if not Online.on_air():
		Online.keep_hiding(on)
		return
	var n := Online.guests().size()
	if n > 0 and not await Ui.confirm("Hide IP addresses?" if on else "Stop hiding IP addresses?", "%s cut off and can come back with a new code." % ("Your friend is" if n == 1 else "Your friends are"), "Change it", "Leave it"):
		_draw_all()
		return
	Online.keep_hiding(on)
	if not Online.fake.has("host"):
		Client.stop_hosting_online()
	_start()

func _to_lan() -> void:
	Client.stop_hosting_online()
	if Client.set_lan(true):
		Ui.toast("Friends nearby see it under Join a Game.", "good")
		close(null)
	else:
		_draw_all()
