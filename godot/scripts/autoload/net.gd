extends CanvasLayer
## Connection comfort: which server to use, the "connecting" and "reconnecting" notices, friendly
## errors, and keyboard/gamepad focus for menus.

const DEFAULT_SERVER := "ws://127.0.0.1:7777"
## What to say when the connection is given up, by code. Anything else shows the server's own words.
const FRIENDLY := {
	"unreachable": ["Nobody answers", "The server could not be reached. Check your connection and the address under Settings, then try again."],
	"version_mismatch": ["Different versions", "This copy of the game and the server do not match. Update both to play together."],
	"replaced": ["Playing elsewhere", "You signed in from another window, so this one stepped aside."],
	"kicked": ["Disconnected", "The server ended your connection."],
	"internal": ["Something broke", "The server had a problem. Your run is saved up to the last step."],
}

## Achievements of the current run, for its last screen.
var earned: Array[Dictionary] = []

var _bar: PanelContainer
var _bar_text: Label
var _bar_spin: TextureRect
var _shown_state := ""
var _since := 0.0
var _delay_until := 0.0
var _attempt := 0

func _ready() -> void:
	layer = 80
	process_mode = PROCESS_MODE_ALWAYS
	SettingsDialog.apply_window()
	var top := MarginContainer.new()
	top.set_anchors_preset(Control.PRESET_FULL_RECT)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(top)
	_bar = Ui.panel("tooltip")
	_bar.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_bar.size_flags_vertical = Control.SIZE_SHRINK_END
	top.add_theme_constant_override("margin_bottom", 26)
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
	Client.achievement_unlocked.connect(func(a: Dictionary) -> void: earned.append(a))
	Client.game_updated.connect(func(_e: Array, v: Dictionary) -> void:
		if int(v.floor) == 0:
			earned.clear())

## The address online play uses.
func server() -> String:
	var s := str(TtProfile.setting("server", DEFAULT_SERVER)).strip_edges()
	return s if s != "" else DEFAULT_SERVER

## Sign in to the online server unless already there.
func go_online() -> void:
	if Client.is_online() and not Client.is_local():
		return
	Client.connect_to(server())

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
	var show_it := (s == "connecting" and _since > 0.6) or s == "reconnecting"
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

func _on_disconnected(code: String, reason: String) -> void:
	var f: Array = FRIENDLY.get(code, ["Disconnected", reason])
	if Router.busy:
		await Router.changed
	Ui.confirm(f[0], f[1], "All right", "")

# ------------------------------------------------------------------ focus

## The first arrow key or stick movement picks something to focus; the mouse lets go of it again.
func _input(e: InputEvent) -> void:
	var vp := get_viewport()
	var owner_ := vp.gui_get_focus_owner()
	if e is InputEventMouseButton and e.pressed and owner_ is BaseButton:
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
		if n.has_meta("first_focus") and is_instance_valid(n.get_meta("first_focus")):
			return n.get_meta("first_focus")
		if n is BaseButton and n.focus_mode == Control.FOCUS_ALL and not n.disabled:
			return n
	for c in n.get_children():
		var f := _first_focus(c)
		if f:
			return f
	return null
