class_name Modal
extends Control
## Base of all pop-ups: dims the screen, centres `body` in a panel, returns a result through `closed`.
## Open with `Ui.open(modal)`. Esc and clicks outside call `cancel()` when `cancellable`.

signal closed(result: Variant)

var cancellable := true
var body: VBoxContainer
var frame: PanelContainer
var _done := false

func _init() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	var dim := ColorRect.new()
	dim.color = Color(Pal.NIGHT, 0.72)
	dim.set_anchors_preset(PRESET_FULL_RECT)
	dim.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
			cancel())
	add_child(dim)
	var center := CenterContainer.new()
	center.set_anchors_preset(PRESET_FULL_RECT)
	center.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(center)
	frame = PanelContainer.new()
	center.add_child(frame)
	body = VBoxContainer.new()
	frame.add_child(body)

func _ready() -> void:
	modulate.a = 0.0
	create_tween().tween_property(self, "modulate:a", 1.0, 0.1)

func cancel() -> void:
	if cancellable:
		Audio.sfx("ui_back")
		close(null)

func close(result: Variant) -> void:
	if _done:
		return
	_done = true
	mouse_filter = MOUSE_FILTER_IGNORE
	closed.emit(result)
	queue_free()
