extends CanvasLayer
## Changes screens behind a pixel transition: `Router.go("title")` opens scenes/title/title.tscn
## (or scenes/title.tscn). `args` are handed to the new screen's `setup(args)` if it has one.

signal changed(screen: String)

const HALF := 0.24

var current := ""
var args := {}
var busy := false
var _cover: ColorRect
var _pending := ""

func _ready() -> void:
	layer = 100
	process_mode = PROCESS_MODE_ALWAYS
	_cover = ColorRect.new()
	_cover.set_anchors_preset(Control.PRESET_FULL_RECT)
	_cover.color = Pal.NIGHT
	_cover.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cover.visible = false
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/transition.gdshader")
	_cover.material = m
	add_child(_cover)

func path_of(screen: String) -> String:
	for p in ["res://scenes/%s/%s.tscn" % [screen, screen], "res://scenes/%s.tscn" % screen, "res://scenes/menu/%s.tscn" % screen]:
		if ResourceLoader.exists(p):
			return p
	return ""

func go(screen: String, with := {}, instant := false) -> void:
	args = with
	if busy:
		_pending = screen
		current = screen
		return
	var path := path_of(screen)
	current = screen
	busy = true
	if not instant:
		await cover()
	Ui.close_all()
	if path == "":
		_placeholder(screen)
	else:
		get_tree().change_scene_to_file(path)
	await get_tree().process_frame
	await get_tree().process_frame
	var s := get_tree().current_scene
	if s and s.has_method("setup"):
		s.setup(args)
	changed.emit(screen)
	busy = false
	if _pending != "" and _pending != screen:
		var next := _pending
		_pending = ""
		go(next, args, true)
		return
	_pending = ""
	if not instant or _cover.visible:
		await uncover()

## Close the curtain. Also useful inside a screen, between rooms.
func cover() -> void:
	_cover.visible = true
	_cover.mouse_filter = Control.MOUSE_FILTER_STOP
	await _sweep(0.0, 1.0, false)

func uncover() -> void:
	_cover.mouse_filter = Control.MOUSE_FILTER_IGNORE
	await _sweep(1.0, 0.0, true)
	_cover.visible = false

func _sweep(from: float, to: float, out: bool) -> void:
	var m: ShaderMaterial = _cover.material
	m.set_shader_parameter("flip", out)
	m.set_shader_parameter("amount", from)
	var t := create_tween()
	t.tween_method(func(v: float) -> void: m.set_shader_parameter("amount", v), from, to, HALF * (0.5 if Fx.reduced else 1.0))
	await t.finished

func _placeholder(screen: String) -> void:
	var c := Control.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	var l := Ui.label("%s\n(not built yet)" % screen.capitalize(), "title", Pal.TEXT)
	l.set_anchors_preset(Control.PRESET_FULL_RECT)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	c.add_child(l)
	var tree := get_tree()
	if tree.current_scene:
		tree.current_scene.queue_free()
	tree.root.add_child(c)
	tree.current_scene = c
