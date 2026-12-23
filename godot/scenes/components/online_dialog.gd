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
var _status := ""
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
	body.add_child(line)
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
	set_meta("first_focus", _copy)

func _text(color: Color) -> Label:
	var l := MenuKit.para("", 320, "text", color)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(l)
	return l

func _ready() -> void:
	super()
	Client.online_host_changed.connect(_changed)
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
	_state.text = Online.WORDS.get(_status, Online.way(h).capitalize() if not _hosts() else "")
	_state.add_theme_color_override("font_color", Online.color(_status))
	_spin.visible = _status in ["starting", "retrying"]
	_why.text = str(h.get("error", ""))
	_why.visible = _why.text != ""
	_again.visible = _hosts() and _status == "failed"
	_lan.visible = _hosts() and code == "" and _status in ["failed", "retrying"] and not Client.is_lan()
	_stop.visible = _hosts() and _status != "failed"
	_said.text = _words(h)
	MenuKit.clear(_list)
	_list.visible = _hosts() and _status != "failed" and not h.get("guests", []).is_empty()
	if _list.visible:
		for i in h.guests.size():
			_list.add_child(_guest(h.guests[i], i))
	frame.reset_size()

func _words(h: Dictionary) -> String:
	if not _hosts():
		return "This code leads to your friend's game. Others can join with it, too."
	match _status:
		"failed":
			return "Your game goes on. Friends on this network still find it under Join a Game." if Client.is_lan() \
				else "Your game goes on. You can also open it to friends on the same network."
		"retrying":
			return "The code stays good. Friends with a direct line play on." if str(h.code) != "" else "Meanwhile you can open your game to friends on the same network."
		"online":
			return "Friends choose Join with Code and type this. Nothing else is needed, now or halfway up." if h.guests.size() < int(h.max_guests) else "Your party is full."
	return ""

## One line per friend's computer. The place at the right is for sending somebody away, once Lilypad can.
func _guest(g: Dictionary, i: int) -> Control:
	var p := Ui.panel("panel_dark")
	var r := MenuKit.hbox(8)
	r.custom_minimum_size.y = 18
	r.mouse_filter = MOUSE_FILTER_STOP
	p.add_child(r)
	var n := Ui.label(_name_of(g, i))
	n.clip_text = true
	n.custom_minimum_size.x = 120
	n.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(n)
	r.add_child(MenuKit.gap())
	var w := Ui.label(Online.way(g), "text", MenuKit.SOFT)
	w.name = "Way"
	w.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(w)
	Ui.tip(r, func() -> Array: return [{"title": "", "text": Online.way_help(g)}])
	return p

func _name_of(g: Dictionary, i: int) -> String:
	# Not in the room yet, or no longer: 0.
	for p: Dictionary in Game.lobby.get("players", []) + Game.view.get("players", []):
		if int(p.id) == int(g.get("player", 0)):
			return p.name
	return "Friend %d" % (i + 1)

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
	if str(h.get("status", "failed")) != _status or (_list.visible and h.get("guests", []).size() != _list.get_child_count()):
		_draw_all()
	elif not _hosts():
		_state.text = Online.way(h).capitalize()
	elif _list.visible:
		for i in h.guests.size():
			_list.get_child(i).find_child("Way", true, false).text = Online.way(h.guests[i])

func _end() -> void:
	var n: int = Online.host().get("guests", []).size()
	if n > 0 and not await Ui.confirm("Stop hosting?", "%s cut off. Your game goes on." % ("Your friend is" if n == 1 else "Your friends are"), "Stop", "Keep it"):
		return
	Client.stop_hosting_online()
	close(null)

func _to_lan() -> void:
	Client.stop_hosting_online()
	if Client.set_lan(true):
		Ui.toast("Friends nearby see it under Join a Game.", "good")
		close(null)
	else:
		_draw_all()
