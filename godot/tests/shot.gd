extends Node
## Screenshot tool. Opens a screen (optionally with a recorded view) and saves PNGs at 1280x720.
##   xvfb-run -a godot --path godot res://tests/shot.tscn -- --out=/tmp/x.png [--fixture=combat] [--screen=title]
##       [--wait=1.0] [--mouse=320,300] [--click=10,10] [--call=method_on_screen] [--gallery]
## Fixture files are tests/fixtures/NAME.json: a GameView, or {events, view}.
## Other tests can use the static `save(node, path)`.

var opt := {}

static func save(n: Node, path: String) -> void:
	await RenderingServer.frame_post_draw
	var img := n.get_viewport().get_texture().get_image()
	img.resize(1280, 720, Image.INTERPOLATE_NEAREST)
	img.save_png(path)
	print("saved ", path)

static func fixture(name_: String) -> Dictionary:
	var d: Dictionary = ints(JSON.parse_string(FileAccess.get_file_as_string("res://tests/fixtures/%s.json" % name_)))
	return d if d.has("view") else {"events": [], "view": d}

## JSON numbers come as floats; the real client delivers ints.
static func ints(v: Variant) -> Variant:
	if v is float and v == floorf(v):
		return int(v)
	if v is Array:
		return v.map(ints)
	if v is Dictionary:
		for k in v:
			v[k] = ints(v[k])
	return v

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	# Survive the screen changes.
	get_tree().current_scene = null
	_run.call_deferred()

func _run() -> void:
	if opt.has("gallery"):
		_gallery()
	elif opt.has("fixture"):
		var f := fixture(opt.fixture)
		Game.view = f.view
		Router.go("run", {}, true)
		await Router.changed
		Game.inject(f.events, f.view)
	elif opt.has("screen"):
		Router.go(opt.screen, {}, true)
	await get_tree().create_timer(float(opt.get("wait", "1.0"))).timeout
	if opt.has("call"):
		get_tree().current_scene.call(opt.call)
	if opt.has("click"):
		await click(self, _vec(opt.click))
	if opt.has("mouse"):
		await move(self, _vec(opt.mouse))
	if opt.has("click") or opt.has("mouse") or opt.has("call"):
		await get_tree().create_timer(float(opt.get("wait2", "0.5"))).timeout
	await save(self, opt.get("out", "user://shot.png"))
	Audio.quit_game()

func _vec(s: String) -> Vector2:
	return Vector2(float(s.get_slice(",", 0)), float(s.get_slice(",", 1)))

## `pos` in viewport pixels (640x360).
static func move(n: Node, pos: Vector2) -> void:
	var e := InputEventMouseMotion.new()
	e.position = pos * _scale(n)
	e.global_position = e.position
	Input.parse_input_event(e)
	await n.get_tree().process_frame
	await n.get_tree().process_frame

static func click(n: Node, pos: Vector2, which := MOUSE_BUTTON_LEFT) -> void:
	await move(n, pos)
	await button(n, pos, true, which)
	await button(n, pos, false, which)

static func button(n: Node, pos: Vector2, down: bool, which := MOUSE_BUTTON_LEFT) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = which
	e.pressed = down
	e.position = pos * _scale(n)
	e.global_position = e.position
	Input.parse_input_event(e)
	await n.get_tree().process_frame
	await n.get_tree().process_frame

static func key(n: Node, code: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = code
		e.keycode = code
		e.pressed = down
		Input.parse_input_event(e)
		await n.get_tree().process_frame
		await n.get_tree().process_frame

static func _scale(n: Node) -> Vector2:
	return Vector2(n.get_window().size) / Vector2(640, 360)

func _gallery() -> void:
	var f := fixture("combat")
	var hand: Array = f.view.room.combat.hand
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(root)
	var x := 6
	for c in hand:
		var v := CardView.make(c)
		v.position = Vector2(x, 8)
		v.hover_preview = true
		root.add_child(v)
		if x < 20:
			v.glow = Pal.BLUE
		x += 84
	var big := CardView.make(hand[0], 2)
	big.position = Vector2(6, 130)
	root.add_child(big)
	var c2 := CardView.make(hand[3], 2)
	c2.position = Vector2(170, 130)
	root.add_child(c2)
	var small := CardView.make(hand[1], 1, true)
	small.position = Vector2(340, 130)
	root.add_child(small)
	var p := Ui.panel()
	p.position = Vector2(430, 130)
	var vb := VBoxContainer.new()
	p.add_child(vb)
	vb.add_child(Ui.label("Title text 123", "title", Pal.GOLD))
	vb.add_child(Ui.label("Body text: 12 of 80 damage, right?"))
	vb.add_child(Ui.label("Small text 0123456789 of 80", "small"))
	vb.add_child(Ui.button("A button"))
	var pr := Ui.button("End turn")
	pr.theme_type_variation = "Primary"
	vb.add_child(pr)
	var h := HBoxContainer.new()
	for r in f.view.players[0].relics:
		h.add_child(RelicIcon.make(r))
	for r in f.view.me.potions:
		h.add_child(PotionIcon.make(r))
	for s in f.view.room.combat.enemies[0].statuses:
		h.add_child(StatusIcon.make(s))
	vb.add_child(h)
	root.add_child(p)
	Ui.toast("A toast", "good")
