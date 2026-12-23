extends Control
## Who and what made this.

const LINES := [
	["huge", "Tusk & Tide"],
	["text", "A climb for one to four, before the star comes down."],
	["", ""],
	["title", "Sound"],
	["text", "Music and sound effects made with ElevenLabs."],
	["text", "Marlow's voice: sea lions in the port of Iquique, Chile, recorded by Felix Blume."],
	["", ""],
	["title", "Built with"],
	["text", "Godot Engine. Copyright 2014-present Godot Engine contributors. MIT licence."],
	["text", "godot-rust (gdext). Mozilla Public License 2.0."],
	["text", "Rust, and the crates listed in Cargo.lock."],
	["", ""],
	["title", "Type"],
	["text", "Tiny5. Copyright 2022-2024 The Tiny5 Project Authors."],
	["text", "Jersey 10. Copyright 2023 The Soft Type Project Authors."],
	["text", "Pixelify Sans, letters redrawn. Copyright 2021 The Pixelify Sans Project Authors."],
	["text", "All three under the SIL Open Font License 1.1. The licence texts ship with the game."],
	["", ""],
	["title", "With thanks to"],
	["text", "Every hyrax, for the noise."],
	["text", "Every seal, for the applause."],
	["text", "Every dinosaur, for trying."],
	["", ""],
	["text", "No extinctions were caused in the making of this game."],
]
var _roll: Control
var _y := 0.0
var _height := 0.0
var _hold := 1.5

func _ready() -> void:
	Audio.music("title")
	add_child(MenuKit.bg("victory", 0.74))
	add_child(MenuKit.motes("motes", 30))
	_roll = Control.new()
	_roll.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_roll)
	var y := 56.0
	for l in LINES:
		if l[0] == "":
			y += 18
			continue
		MenuKit.centered(_roll, l[1], Vector2(320, y), l[0], Pal.GOLD if l[0] != "text" else Pal.TEXT, 2 if l[0] == "text" else 5, 600)
		y += {"huge": 44, "title": 24, "text": 17}[l[0]]
	_height = y
	add_child(MenuKit.header("Credits", _back))

func _process(delta: float) -> void:
	_hold -= delta
	var fast := 5.0 if Input.is_action_pressed("ui_accept") or Input.is_action_pressed("ui_down") else 1.0
	if _hold < 0.0 or fast > 1.0:
		_y += delta * 16.0 * fast
	if _y > _height:
		_y = -340.0
	_roll.position.y = -roundf(_y)

func _back() -> void:
	Router.go("title")

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel"):
		accept_event()
		_back()
