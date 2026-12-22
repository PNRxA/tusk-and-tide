class_name ChatBox
extends Control
## Chat lines that fade away, an input line (T or Enter) and the emote wheel (G).

const EMOTES := ["wave", "thanks", "wow", "laugh", "sad", "help", "attack", "defend"]

## Top right, above most enemies.
const W_LEFT := 420
const WIDTH := 214

var _lines: VBoxContainer
var _input_line: LineEdit
var _wheel: Control

func _ready() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	_lines = VBoxContainer.new()
	_lines.position = Vector2(W_LEFT, 46)
	_lines.size = Vector2(WIDTH, 10)
	_lines.add_theme_constant_override("separation", 0)
	_lines.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_lines)
	_input_line = LineEdit.new()
	_input_line.position = Vector2(W_LEFT, 26)
	_input_line.size = Vector2(WIDTH, 18)
	_input_line.max_length = 200
	_input_line.placeholder_text = "Say something..."
	_input_line.visible = false
	_input_line.text_submitted.connect(_send)
	_input_line.focus_exited.connect(func() -> void: _input_line.visible = false)
	add_child(_input_line)

func open() -> void:
	_input_line.visible = true
	_input_line.grab_focus()

func _send(text: String) -> void:
	if text.strip_edges() != "":
		Game.client.send_chat(text.strip_edges())
	_input_line.clear()
	_input_line.release_focus()

func add_line(player: int, from: String, text: String) -> void:
	var seat := 0
	var ps: Array = Game.view.get("players", [])
	for i in ps.size():
		if ps[i].id == player:
			seat = i
	var r := Ui.rich("")
	r.text = "[color=#%s]%s[/color] %s" % [Pal.PLAYER[seat % 4].lightened(0.25).to_html(false), TtClient.escape_bbcode(from), TtClient.escape_bbcode(text)]
	r.custom_minimum_size.x = WIDTH
	var back := StyleBoxFlat.new()
	back.bg_color = Color(Pal.INK, 0.72)
	back.set_content_margin_all(2)
	back.content_margin_left = 5
	r.add_theme_stylebox_override("normal", back)
	r.add_theme_constant_override("outline_size", 3)
	r.add_theme_color_override("font_outline_color", Pal.INK)
	_lines.add_child(r)
	while _lines.get_child_count() > 4:
		_lines.get_child(0).free()
	if not Game.is_me(player):
		Audio.sfx("ui_hover", 8.0)
	var t := r.create_tween()
	t.tween_interval(8.0)
	t.tween_property(r, "modulate:a", 0.0, 1.0)
	t.tween_callback(r.queue_free)

## A speech bubble at `at` (its bottom middle).
func bubble(at: Vector2, emote: String) -> void:
	Audio.sfx("emote")
	var i := Ui.icon(Assets.tex("emotes/%s.png" % emote))
	i.size *= 2
	i.custom_minimum_size = i.size
	i.position = (at - Vector2(i.size.x / 2, i.size.y)).round()
	i.pivot_offset = Vector2(i.size.x / 2, i.size.y)
	add_child(i)
	var t := i.create_tween()
	if not Fx.reduced:
		i.scale = Vector2(0.1, 0.1)
		t.tween_property(i, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.tween_interval(1.8)
	t.tween_property(i, "modulate:a", 0.0, 0.25)
	t.tween_callback(i.queue_free)

func toggle_wheel() -> void:
	if is_instance_valid(_wheel):
		_wheel.queue_free()
		_wheel = null
		return
	_wheel = Control.new()
	_wheel.set_anchors_preset(PRESET_FULL_RECT)
	_wheel.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed:
			toggle_wheel())
	add_child(_wheel)
	for k in EMOTES.size():
		var id: String = EMOTES[k]
		var b := Button.new()
		b.icon = Assets.tex("emotes/%s.png" % id)
		b.custom_minimum_size = Vector2(32, 28)
		b.size = b.custom_minimum_size
		b.focus_mode = FOCUS_NONE
		b.position = (Vector2(320, 150) + Vector2.from_angle(k * TAU / 8.0 - PI / 2) * Vector2(66, 54) - b.size / 2).round()
		b.pressed.connect(func() -> void:
			Game.client.send_emote(id)
			toggle_wheel())
		Ui.tip(b, func() -> Array: return [{"title": id.capitalize(), "text": "", "color": Pal.TEXT}])
		_wheel.add_child(b)

func _unhandled_key_input(e: InputEvent) -> void:
	if not e.is_pressed() or e.is_echo() or Game.view.get("players", []).size() < 2 or Ui.has_popup():
		return
	if e.is_action_pressed("chat"):
		open()
	elif e.is_action_pressed("emote_wheel"):
		toggle_wheel()
	elif e.is_action_pressed("ui_cancel") and is_instance_valid(_wheel):
		toggle_wheel()
	else:
		return
	get_viewport().set_input_as_handled()

func _input(e: InputEvent) -> void:
	if _input_line.visible and e.is_action_pressed("ui_cancel"):
		_input_line.release_focus()
		get_viewport().set_input_as_handled()
