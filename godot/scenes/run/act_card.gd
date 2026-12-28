class_name ActCard
extends CanvasLayer
## A new part of the mountain: its view, its name and who waits at the end. Any key or click moves on.

var _skip := false

static func show_for(parent: Node, view: Dictionary) -> void:
	var c := ActCard.new()
	c._build(view)
	parent.add_child(c)
	Audio.music(Regions.music(Regions.of(view)))
	Audio.air(Regions.air(Regions.of(view)))
	Audio.sfx("thunder" if int(view.act) == 4 else "reward")
	await Router.uncover()
	var left := 1.2 if Fx.reduced else 2.4
	while left > 0.0 and not c._skip and is_instance_valid(parent) and parent.is_inside_tree():
		left -= c.get_process_delta_time()
		await c.get_tree().process_frame
	await Router.cover()
	c.queue_free()

func _build(view: Dictionary) -> void:
	layer = 20
	var region := Regions.of(view)
	var loop := int(view.get("loop", 0))
	add_child(MenuKit.bg(Regions.bg(region)))
	var air := Ambient.new()
	air.setup(region)
	add_child(air)
	var band := ColorRect.new()
	band.color = Color(Pal.NIGHT, 0.72)
	band.position = Vector2(0, 118)
	band.size = Vector2(640, 112)
	add_child(band)
	for y in [118, 229]:
		var line := ColorRect.new()
		line.color = Pal.GOLD_DARK
		line.position = Vector2(0, y)
		line.size = Vector2(640, 1)
		add_child(line)
	var box := Control.new()
	box.set_anchors_preset(Control.PRESET_FULL_RECT)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(box)
	MenuKit.centered(box, "Act %d" % view.act if loop == 0 else "Loop %d, act %d" % [loop, view.act], Vector2(320, 126), "title", Pal.TEXT, 3)
	MenuKit.centered(box, view.act_name, Vector2(320, 146), "huge", Pal.GOLD, 6, 620)
	MenuKit.centered(box, Regions.info(region).line, Vector2(320, 186), "text", Pal.TEXT, 2, 620)
	MenuKit.centered(box, "At the end: %s" % view.boss, Vector2(320, 206), "text", Pal.RED_LIGHT, 2, 620)

func _input(e: InputEvent) -> void:
	if (e is InputEventMouseButton or e is InputEventKey or e is InputEventJoypadButton) and e.is_pressed():
		_skip = true
		get_viewport().set_input_as_handled()
