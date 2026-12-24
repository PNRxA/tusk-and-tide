extends CanvasLayer
## Connection comfort: which server to use, the "connecting" and "reconnecting" notices, friendly
## errors, and keyboard/gamepad focus for menus.

const DEFAULT_SERVER := "ws://127.0.0.1:7777"
const NO_SERVER := "No game server is set. Enter one under Settings."
## What to say when the connection is given up, by code. Anything else shows the server's own words.
const FRIENDLY := {
	"unreachable": ["Nobody answers", "The server could not be reached. Check your connection and the address under Settings, then try again."],
	"version_mismatch": ["Different versions", "This copy of the game and the server do not match. Update both to play together."],
	"replaced": ["Playing elsewhere", "You signed in from another window, so this one stepped aside."],
	"kicked": ["Disconnected", "The server ended your connection."],
	"internal": ["Something broke", "The server had a problem. Your run is saved up to the last step."],
}

## A screen that says itself what is wrong with the connection sets this.
var quiet := false
## A dialog is on its way into a game and says itself how that goes.
var joining := false
## The last code we joined with, to try it again. "" for none.
var code := ""
## How it was joined, or is being joined: `hide` of `join_online`.
var hide := -1
## The game behind that code is a server with rooms, not a friend's own.
var dedicated := false
## Achievements of the current run, for its last screen.
var earned: Array[Dictionary] = []
## Records it broke, and what it opened: {kind, class, value, before}.
var records: Array[Dictionary] = []

var _bar: PanelContainer
var _bar_text: Label
var _bar_spin: TextureRect
var _shown_state := ""
var _since := 0.0
var _delay_until := 0.0
var _attempt := 0

## What the buttons of a gamepad do, on top of the project's keys. The d-pad and left stick move, as Godot has it.
const PAD := {
	"ui_accept": [JOY_BUTTON_A], "ui_cancel": [JOY_BUTTON_B, JOY_BUTTON_START], "end_turn": [JOY_BUTTON_Y], "show_deck": [JOY_BUTTON_X],
	"draw_pile": [JOY_BUTTON_LEFT_SHOULDER], "discard_pile": [JOY_BUTTON_RIGHT_SHOULDER], "show_map": [JOY_BUTTON_BACK],
}

## A key or gamepad press of `action`; a stick counts once per push.
static func hit(e: InputEvent, action: String) -> bool:
	return not e is InputEventMouse and e.is_action_pressed(action) and (not e is InputEventJoypadMotion or Input.is_action_just_pressed(action))

func _ready() -> void:
	layer = 80
	for a: String in PAD:
		for b: JoyButton in PAD[a]:
			var j := InputEventJoypadButton.new()
			j.device = -1
			j.button_index = b
			InputMap.action_add_event(a, j)
	process_mode = PROCESS_MODE_ALWAYS
	SettingsDialog.apply_window()
	var top := MarginContainer.new()
	top.set_anchors_preset(Control.PRESET_FULL_RECT)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(top)
	_bar = Ui.panel("tooltip")
	_bar.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_bar.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	top.add_theme_constant_override("margin_top", 30)
	top.add_child(_bar)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	_bar.add_child(row)
	_bar_spin = Ui.icon(Assets.tex("ui/disconnected.png"))
	row.add_child(_bar_spin)
	_bar_text = Ui.label("")
	row.add_child(_bar_text)
	var stop := Ui.button("Give up", _give_up)
	row.add_child(stop)
	_bar.hide()
	Client.reconnecting.connect(func(attempt: int, delay: float, _why: String) -> void:
		_attempt = attempt
		_delay_until = Time.get_ticks_msec() / 1000.0 + delay)
	Client.disconnected.connect(_on_disconnected)
	# Signing in can bring back an old seat first. Once the room that was asked for opens, go there.
	Client.lobby_updated.connect(func(_l: Dictionary) -> void:
		if Router.current == "run" and Game.view.get("room", {}).get("t", "") != "over":
			Router.go("lobby", {"mode": "host"}))
	Client.lobby_updated.connect(func(l: Dictionary) -> void:
		for p in l.players:
			if int(p.id) == Client.player_id():
				_remember(l.code, p["class"], 0, 0))
	Client.online_host_changed.connect(_on_hosting)
	Client.server_url_changed.connect(_on_new_code)
	Client.error.connect(_on_error)
	Client.left.connect(func(_reason: String) -> void: _forget())
	Client.achievement_unlocked.connect(func(a: Dictionary) -> void: earned.append(a))
	Client.record_set.connect(func(r: Dictionary) -> void: records.append(r))
	Client.endless_opened.connect(func(_by: Dictionary) -> void: records.append({"kind": "endless"}))
	Client.game_updated.connect(func(_e: Array, v: Dictionary) -> void:
		if int(v.floor) == 0:
			earned.clear()
			records.clear()
		if v.room.t == "over":
			_forget()
		else:
			for p in v.players:
				if int(p.id) == int(v.me.id):
					_remember(v.code, p["class"], int(v.act), int(v.floor)))

## Has the player entered an online server? There is none to begin with. Only typing (or a test) writes the setting,
## so whoever enters their own computer has one, too.
func has_server() -> bool:
	return str(TtProfile.setting("server", "")).strip_edges() != ""

## Settings, open where the server is entered. Returns when they are closed.
func ask_for_server() -> void:
	var d := SettingsDialog.new()
	d._show("Online")
	Ui.open(d)
	await d.closed

## The address online play uses.
func server() -> String:
	var s := str(TtProfile.setting("server", DEFAULT_SERVER)).strip_edges()
	return s if s != "" else DEFAULT_SERVER

## Sign in to the online server, or the one at `address`, unless already there.
func go_online(address := "") -> void:
	var to := address if address != "" else server()
	if Client.state() != "offline" and _is_ours(to):
		return
	Client.connect_to(to, "", _leave_seat)
	_leave_seat = false

## Signed in where `go_online` would go.
func is_online_at_server() -> bool:
	return Client.is_online() and _is_ours(server())

func _is_ours(address: String) -> bool:
	return not _leave_seat and str(Client.server_url()) != "" and _host(Client.server_url()) == _host(address)

## "ws://LOCALHOST:7777/" and "localhost" are the same place.
static func _host(url: String) -> String:
	var s := url.strip_edges().to_lower()
	s = s.get_slice("://", 1) if "://" in s else s
	s = s.trim_suffix("/")
	return s + ":7777" if s == "localhost" or s.is_valid_ip_address() else s

# ------------------------------------------------------------------ the seat we hold online

## Where we last sat on somebody else's server: {url, code, class, act, floor}, or {}.
func seat() -> Dictionary:
	var s: Variant = TtProfile.setting("seat", {})
	return s if s is Dictionary else {}

## Signing in would bring back the seat we hold and its room, so the next sign-in gives it up instead.
var _leave_seat := false

## Open the "lobby" or "browser" screen for playing online. Whoever still has a seat on that server decides first what becomes of it.
func visit(screen: String, with := {}) -> void:
	if with.get("lan", false) or with.get("online", false) or await settle_seat(str(with.get("address", ""))):
		Router.go(screen, with)

## Before signing in at `address`: ask what becomes of a seat we hold there. False when the player goes back to it, or stays here.
func settle_seat(address := "") -> bool:
	var s := seat()
	if not s.is_empty() and _host(s.url) == _host(address if address != "" else server()):
		var m := SeatDialog.new()
		m.build(s)
		Ui.open(m)
		match await m.closed:
			"rejoin":
				rejoin()
				return false
			"leave": _leave_seat = true
			_: return false
	return true

const LILYPAD := "lilypad:"

## What a kept seat is called: the code of a friend's game, else the room.
func name_of(s: Dictionary) -> String:
	return str(s.url).trim_prefix(LILYPAD) if str(s.get("url", "")).begins_with(LILYPAD) and not s.get("rooms", false) else str(s.get("code", ""))

func _remember(code: String, class_: String, act: int, floor_: int) -> void:
	var url := str(Client.server_url())
	if url == "":
		return
	var s := {"url": url, "code": code, "class": class_, "act": act, "floor": floor_, "rooms": dedicated and url.begins_with(LILYPAD)}
	if url.begins_with(LILYPAD):
		s.hide = bool(Online.guest().get("hide", false))
	var old := seat()
	if str(old.get("code", "")) != code or int(old.get("floor", -1)) != floor_ or int(old.get("act", -1)) != act or old.get("url") != url or old.get("hide") != s.get("hide"):
		TtProfile.set_setting("seat", s)

func _forget() -> void:
	if not seat().is_empty() and (Client.server_url() == "" or str(Client.server_url()) == str(seat().url)):
		TtProfile.set_setting("seat", {})

## Whether that game was joined with our address hidden, for `join_online`. An older seat does not say.
func _hide_of(s: Dictionary) -> int:
	return int(s.hide) if s.has("hide") else -1

## Take the old seat again and go there. False when it is gone, after saying so.
func rejoin() -> bool:
	var s := seat()
	if s.is_empty() or _rejoining or not Client.connect_to(s.url, "", false, _hide_of(s)):
		return false
	_rejoining = true
	var there := str(Client.server_url())
	var wait := WaitDialog.new()
	wait.build(name_of(s))
	Ui.open(wait)
	dedicated = s.get("rooms", false)
	if str(s.url).begins_with(LILYPAD):
		code = str(s.url).trim_prefix(LILYPAD)
		hide = _hide_of(s)
	var got: Variant = await signed_in()
	_rejoining = false
	if got is bool and not got and str(Client.server_url()) != there:
		# Not our answer: something else was started in the meantime.
		if is_instance_valid(wait):
			wait.close(null)
		return false
	if got is bool and got:
		# A run opens by itself, a lobby does not.
		var until := Time.get_ticks_msec() + 3000
		while Game.lobby.is_empty() and Game.view.is_empty() and Time.get_ticks_msec() < until:
			await get_tree().process_frame
		if not Game.lobby.is_empty() and Router.current != "lobby":
			Router.go("lobby", {"mode": "host"})
		elif Game.lobby.is_empty() and Game.view.is_empty() and is_instance_valid(wait):
			wait.close(null)
		return true
	if is_instance_valid(wait):
		wait.close(null)
	if got is bool:
		# The server answered, and does not know us any more.
		TtProfile.set_setting("seat", {})
		Client.disconnect_from_server()
		if str(s.url).begins_with(LILYPAD) and not s.get("rooms", false):
			_join_anew(name_of(s), _hide_of(s))
		else:
			Ui.toast("Room %s is closed." % name_of(s))
	return false

## The friend's game is there, only our seat is not. They may have wanted it so, hence the question.
func _join_anew(with_code: String, hidden: int) -> void:
	if await Ui.confirm("Your seat is gone", "The game is still open. You can join it as somebody new.", "Join", "All right") and Router.current == "title":
		Ui.open(CodeDialog.new().with(with_code, false, hidden))

var _rejoining := false

## Wait for the answer to signing in: whether our old seat came with it, or null when there was no answer.
func signed_in() -> Variant:
	var got := [null]
	var on := func(_id: int, resumed: bool) -> void: got[0] = resumed
	var off := func(_c: String, _r: String) -> void: got[0] = 0
	Client.connected.connect(on)
	Client.disconnected.connect(off)
	while got[0] == null and Client.state() != "offline":
		await get_tree().process_frame
	Client.connected.disconnect(on)
	Client.disconnected.disconnect(off)
	return got[0] if got[0] is bool else null

## Give the seat back and go to the title. Waits for the server to hear it, but not for long.
func leave() -> void:
	if str(Client.room_code()) != "" and Client.is_online():
		var heard := [false]
		var on := func(_reason: String) -> void: heard[0] = true
		Client.left.connect(on)
		Client.leave_room()
		var until := Time.get_ticks_msec() + 1200
		while not heard[0] and Time.get_ticks_msec() < until:
			await get_tree().process_frame
		Client.left.disconnect(on)
	Client.disconnect_from_server()
	Game.view = {}
	Game.lobby = {}
	Router.go("title")

func _give_up() -> void:
	Client.disconnect_from_server()
	Game.view = {}
	Game.lobby = {}
	Router.go("title")

func _process(delta: float) -> void:
	var s := str(Client.state())
	if s != _shown_state:
		_shown_state = s
		_since = 0.0
	_since += delta
	# Quick connections need no notice.
	var show_it := (s == "connecting" and _since > 0.6 and not joining and not _rejoining) or s == "reconnecting"
	if show_it != _bar.visible:
		_bar.visible = show_it
	if not show_it:
		return
	var dots := ".".repeat(1 + int(_since * 2.0) % 3)
	if s == "connecting":
		_bar_text.text = "Connecting" + dots
	else:
		var left := ceili(_delay_until - Time.get_ticks_msec() / 1000.0)
		_bar_text.text = "Connection lost. Try %d%s" % [maxi(_attempt, 1), " in %d s" % left if left > 0 else dots]
	_bar_spin.modulate.a = 0.55 + 0.45 * sin(_since * 6.0)

func _on_disconnected(why: String, reason: String) -> void:
	if quiet or joining or Game.at_results():
		return
	if why in ["online_no_such_code", "online_kicked"]:
		_forget_code()
	var f: Array = FRIENDLY.get(why, ["Disconnected", TtClient.escape_bbcode(reason)])
	if why == "online_wrong_party":
		# The seat we hold is with the real one, and was not touched.
		f = ["Somebody else's game", f[1] + ("" if seat().is_empty() else " Your seat with them is safe.")]
	# Also through a change that waits for this one, which would sweep the words away.
	while Router.busy:
		await get_tree().process_frame
	if why.begins_with("online_") and code != "" and not why in ["online_version", "online_wrong_game", "online_wrong_party", "online_kicked"]:
		if await Ui.confirm(f[0], f[1], "Try again", "All right") and Router.current == "title":
			Ui.open(CodeDialog.new().with(code, true, hide))
		return
	Ui.confirm(f[0], f[1], "All right", "")

## There can be no other code, so whoever was sent away still has a good one.
const CODE_STAYS := ["online_server_too_old", "online_code_permanent"]

func _on_error(why: String, message: String) -> void:
	if why in CODE_STAYS and Online.host().get("open", true):
		if await Ui.confirm("The code stays", TtClient.escape_bbcode(message), "Close to new guests", "Leave open"):
			Client.set_online_open(false)

## The friend's game we are in goes by another code from now on.
func _on_new_code(url: String) -> void:
	code = url.trim_prefix(LILYPAD)
	var s := seat()
	if str(s.get("url", "")).begins_with(LILYPAD):
		s = s.duplicate()
		s.url = url
		TtProfile.set_setting("seat", s)

var _hosting := ""

## During a run nothing else would say so.
func _on_hosting(info: Dictionary) -> void:
	Online.note_seats(info)
	var now := str(info.get("status", ""))
	if now != _hosting and Router.current == "run" and not (Ui.has_popup() and Ui.modals.back() is OnlineDialog):
		if now in ["retrying", "failed"]:
			Ui.toast(str(info.error), "bad")
		elif now == "online":
			Ui.toast("Online. Friends join with %s." % info.code, "good")
	_hosting = now

## Codes are new every time, so a seat behind one that is gone is gone, too.
func _forget_code() -> void:
	if str(seat().get("url", "")).begins_with(LILYPAD):
		TtProfile.set_setting("seat", {})

# ------------------------------------------------------------------ focus

## The first arrow key or stick movement picks something to focus; the mouse lets go of it again.
func _input(e: InputEvent) -> void:
	var vp := get_viewport()
	var owner_ := vp.gui_get_focus_owner()
	if e is InputEventMouseButton and e.pressed and (owner_ is BaseButton or owner_ is PotionIcon):
		# At once: losing focus during a press would cancel it.
		owner_.release_focus()
		return
	var moves := false
	for a in ["ui_up", "ui_down", "ui_left", "ui_right", "ui_focus_next"]:
		moves = moves or e.is_action_pressed(a)
	if not moves or Router.busy:
		return
	var root: Node = Ui.modals.back() if Ui.has_popup() else get_tree().current_scene
	if root == null or (owner_ and root.is_ancestor_of(owner_)):
		return
	if not Ui.has_popup() and Router.current == "run" and Game.view.get("room", {}).get("t", "") == "combat":
		return
	var c := _first_focus(root)
	if c:
		c.grab_focus()
		vp.set_input_as_handled()

func _first_focus(n: Node) -> Control:
	if n is Control:
		if not n.visible:
			return null
		var first: Variant = n.get_meta("first_focus") if n.has_meta("first_focus") else null
		if is_instance_valid(first) and first.is_visible_in_tree() and not (first is BaseButton and first.disabled):
			return first
		if n is BaseButton and n.focus_mode == Control.FOCUS_ALL and not n.disabled:
			return n
	for c in n.get_children():
		var f := _first_focus(c)
		if f:
			return f
	return null
