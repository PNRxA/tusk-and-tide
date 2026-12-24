class_name CodeDialog
extends Modal
## Join a friend anywhere: their code, who to be, and off. It connects by itself and stays until there is a room or a
## reason why not. A code can also belong to a server of its own; then its open rooms are listed here.

var _code: LineEdit
var _heads := {}
var _class := "Dino"
var _entry: VBoxContainer
var _hide: CheckBox
var _hide_note: Label
## Our own choice for this game. Remembered for the next ones if it was made here.
var _hiding: bool = TtProfile.setting("online_join_relay_only", false)
var _chosen := false
var _hides_all := false
var _note: Label
var _go: Button
var _back: Button
var _wait: HBoxContainer
var _spin: TextureRect
var _rooms_box: VBoxContainer
var _list: VBoxContainer
var _room: LineEdit
var _state := "typing"	# connecting, rooms, asking (for a room)
var _t := 0.0
var _age := 0.0
var _start_now := false

## `hide`: 1 or 0 as this game was joined before, -1 as remembered.
func with(code: String, now := false, hide := -1) -> CodeDialog:
	_code.text = code
	if hide >= 0:
		_hiding = hide > 0
	_start_now = now
	_refresh()
	return self

func _init() -> void:
	super()
	body.add_theme_constant_override("separation", 7)
	var t := Ui.label("Join with a code", "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	_entry = MenuKit.vbox(7)
	body.add_child(_entry)
	var row := MenuKit.hbox(6)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	_code = LineEdit.new()
	_code.max_length = 60
	_code.placeholder_text = "7K3M-QX9D"
	_code.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_code.custom_minimum_size = Vector2(236, 44)
	_code.add_theme_font_override("font", Ui.font("huge"))
	_code.add_theme_font_size_override("font_size", 32)
	_code.add_theme_color_override("font_color", Pal.GOLD)
	_code.text_changed.connect(_typed)
	_code.text_submitted.connect(func(_x: String) -> void: _join())
	row.add_child(_code)
	var paste := Ui.button("Paste", _paste, 54)
	paste.size_flags_vertical = SIZE_SHRINK_CENTER
	row.add_child(paste)
	_entry.add_child(row)
	var who := MenuKit.hbox(4)
	who.alignment = BoxContainer.ALIGNMENT_CENTER
	var as_ := Ui.label("Climb as")
	as_.size_flags_vertical = SIZE_SHRINK_CENTER
	who.add_child(as_)
	for c: String in MenuKit.CLASSES:
		var b := MenuKit.plaque(Vector2(42, 40), _pick.bind(c))
		var pic := MenuKit.head(c, Vector2(32, 32))
		pic.position = Vector2(5, 4)
		b.add_child(pic)
		Ui.tip(b, func() -> Array: return [{"title": MenuKit.hero(c).name, "text": MenuKit.hero(c).title, "color": Pal.of_class(c)}])
		_heads[c] = b
		who.add_child(b)
	_entry.add_child(who)
	_hide = Online.hide_box("The online server still sees your address.")
	_hide.toggled.connect(func(on: bool) -> void:
		_hiding = on
		_chosen = true)
	_entry.add_child(_hide)
	_hide_note = MenuKit.para("", 300, "text", Pal.DIM)
	_hide_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_entry.add_child(_hide_note)
	_rooms_box = _rooms_page()
	body.add_child(_rooms_box)
	_note = MenuKit.para("", 300, "text", MenuKit.SOFT)
	_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_note.custom_minimum_size.y = 28
	_note.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	body.add_child(_note)
	_wait = MenuKit.hbox(6)
	_wait.alignment = BoxContainer.ALIGNMENT_CENTER
	_wait.custom_minimum_size.y = 28
	_spin = Ui.icon(Assets.tex("ui/nearby.png"))
	_spin.size_flags_vertical = SIZE_SHRINK_CENTER
	_wait.add_child(_spin)
	var c := Ui.label("Connecting...", "text", Pal.GOLD)
	c.size_flags_vertical = SIZE_SHRINK_CENTER
	_wait.add_child(c)
	body.add_child(_wait)
	var foot := MenuKit.hbox(8)
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	_back = Ui.button("Cancel", cancel, 80)
	foot.add_child(_back)
	_go = Ui.button("Join", _join, 80)
	_go.theme_type_variation = "Primary"
	foot.add_child(_go)
	body.add_child(foot)
	_class = str(TtProfile.setting("last_class", "Dino"))
	if not _class in MenuKit.CLASSES:
		_class = "Dino"
	_pick(_class)
	_say("", false)
	_turn("typing")

func _ready() -> void:
	super()
	Game.lobby_changed.connect(_on_lobby)
	Game.updated.connect(func(_e: Array, _v: Dictionary) -> void: _arrive())
	Client.disconnected.connect(_on_end)
	Client.error.connect(_on_error)
	Client.online_rooms.connect(_on_rooms)
	Client.rooms.connect(_on_rooms)
	if _start_now:
		_join.call_deferred()
	else:
		_code.grab_focus.call_deferred()

func _exit_tree() -> void:
	Net.joining = false

func _pick(c: String) -> void:
	_class = c
	TtProfile.set_setting("last_class", c)
	for k: String in _heads:
		_heads[k].set_pressed_no_signal(k == c)
	set_meta("first_focus", _heads[c])

func _paste() -> void:
	_code.text = Online.code_in(DisplayServer.clipboard_get())
	_refresh()
	if not _go.disabled:
		_go.grab_focus()

func _typed(t: String) -> void:
	var at := _code.caret_column
	# Pasted with the keyboard, with more around it.
	_code.text = Online.code_in(t) if t.strip_edges().length() > 12 else t.to_upper()
	_code.caret_column = mini(at, _code.text.length())
	_refresh()

func _refresh() -> void:
	_go.disabled = _state == "typing" and _code.text.strip_edges() == ""
	# Known once the Lilypad server has answered. Such a host leaves no choice, which is no choice of ours to remember.
	var all := _state != "typing" and Online.hides_all()
	_hides_all = all
	_hide.set_pressed_no_signal(all or _hiding)
	_hide.disabled = all or _state != "typing"
	_hide_note.text = Online.HIDE_ALL if all else Online.HIDE_JOIN

const HELP := "Your friend sees the code when they host with a code. You can join at any time, even in the middle of a fight."

func _say(text: String, bad := true) -> void:
	_note.text = text if text != "" else HELP
	_note.add_theme_color_override("font_color", Pal.RED_LIGHT if bad and text != "" else MenuKit.SOFT)

func _turn(to: String) -> void:
	_state = to
	Net.joining = to != "typing"
	var busy := to in ["connecting", "asking"]
	_wait.visible = busy
	_note.visible = not busy
	_rooms_box.visible = to == "rooms"
	_entry.visible = to != "rooms"
	_code.editable = to == "typing"
	for b: Button in _entry.find_children("*", "Button", true, false):
		b.disabled = busy
	_go.visible = not busy
	_go.text = "Join" if to == "typing" else "Open a room"
	_refresh()
	frame.reset_size()
	if busy:
		_back.grab_focus.call_deferred()

func _join() -> void:
	if _state == "rooms":
		_ask(func() -> void: Client.create_room(_class))
		return
	if _state != "typing" or _go.disabled:
		return
	Net.dedicated = false
	_turn("connecting")
	Net.code = _code.text
	Net.hide = int(_hiding)
	if _chosen:
		TtProfile.set_setting("online_join_relay_only", _hiding)
	# A code that cannot be one is refused with an `error`, which says so.
	if not Online.fake.has("problem") and Client.join_online(_code.text, _class, "", false, Net.hide):
		Net.code = str(Online.guest().get("code", _code.text))
		_code.text = Net.code
		Net.dedicated = _on_server()

## A kept seat on a server opens at once, without a list of rooms before it.
func _on_server() -> bool:
	var s := Net.seat()
	return s.get("rooms", false) and str(s.get("url", "")) == str(Client.server_url())

## No room, or none any more. The sentence is the server's or Lilypad's own.
func _failed(why: String) -> void:
	_turn("typing")
	_say(why)
	_code.caret_column = _code.text.length()
	_code.grab_focus.call_deferred()

func _on_end(_code_: String, reason: String) -> void:
	if not _state in ["typing", "done"]:
		_failed(reason)

func _on_error(_code_: String, message: String) -> void:
	if _state == "asking":
		_turn("rooms")
		_say(message)
	elif _state == "connecting":
		_state = "typing"
		Client.disconnect_from_server()
		_failed(message)

func _on_lobby(_l: Dictionary) -> void:
	if _arrive() and Router.current != "lobby":
		Router.go("lobby", {"mode": "join"})

## We are in, and the screen changes. What happens from here on is for the next one to say.
func _arrive() -> bool:
	if _state in ["typing", "done"]:
		return false
	_state = "done"
	Net.joining = false
	return true

func cancel() -> void:
	if _state == "done":
		return
	if _state == "typing":
		super()
		return
	# Back to the code, to correct it.
	Audio.sfx("ui_back")
	_state = "typing"
	Client.disconnect_from_server()
	_turn("typing")
	_say("", false)
	_code.grab_focus.call_deferred()

func _process(delta: float) -> void:
	_t += delta
	if _wait.visible and not Fx.reduced:
		_spin.modulate.a = 0.65 + 0.35 * sin(_t * 5.0)
	if _state in ["connecting", "asking"] and Online.hides_all() != _hides_all:
		_refresh()
	_age += delta
	if _state == "rooms" and _age > 5.0 and Client.is_online():
		_age = 0.0
		Client.list_rooms()

# ------------------------------------------------------------------ a server of its own

func _rooms_page() -> VBoxContainer:
	var v := MenuKit.vbox(6)
	v.visible = false
	var hold := Ui.panel("panel_dark")
	v.add_child(hold)
	var s := MenuKit.scroll(Vector2(320, 128))
	hold.add_child(s)
	_list = MenuKit.vbox(4)
	_list.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(_list)
	var row := MenuKit.hbox(6)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_child(Ui.label("Or a room code"))
	_room = LineEdit.new()
	_room.max_length = 6
	_room.custom_minimum_size.x = 80
	_room.text_changed.connect(func(t: String) -> void:
		var at := _room.caret_column
		_room.text = t.to_upper()
		_room.caret_column = at)
	_room.text_submitted.connect(func(_x: String) -> void: _to_room(_room.text))
	row.add_child(_room)
	row.add_child(Ui.button("Go", func() -> void: _to_room(_room.text), 40))
	v.add_child(row)
	return v

func _to_room(code: String) -> void:
	if _state == "rooms" and code.strip_edges() != "":
		_ask(func() -> void: Client.join_room(code.strip_edges(), _class))

func _ask(what: Callable) -> void:
	_turn("asking")
	what.call()

func _on_rooms(rooms: Array) -> void:
	if not _state in ["connecting", "rooms"]:
		return
	var first := _state == "connecting"
	if first:
		Net.dedicated = true
		_turn("rooms")
	var on := ""
	for b in _list.get_children():
		if b.has_focus():
			on = str(b.get_meta("id"))
	MenuKit.clear(_list)
	for r: Dictionary in rooms:
		var b := JoinDialog.game(r.merged({"compatible": true}), func() -> void: _to_room(r.code), 308)
		b.set_meta("id", r.code)
		_list.add_child(b)
		if on == str(r.code):
			b.grab_focus()
	if first or _note.text == NOBODY or _note.text == SOME:
		_say(NOBODY if rooms.is_empty() else SOME, false)
	if first:
		(_list.get_child(0) if not rooms.is_empty() else _go).grab_focus.call_deferred()

const NOBODY := "This code leads to a server. Nobody has an open room there right now."
const SOME := "This code leads to a server. These rooms are open."
