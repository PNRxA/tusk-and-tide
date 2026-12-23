extends Control
## The title screen: living backdrop, logo and the main menu.

var _menu: VBoxContainer
var _logo: TextureRect
var _star: TextureRect
var _t := 0.0

## Where the falling star is painted in bg/title.png.
const STAR := Vector2(412, 38)

func _ready() -> void:
	Audio.music("title")
	add_child(MenuKit.bg("title"))
	add_child(MenuKit.motes("motes", 30))
	_sparkle()
	var shade := TextureRect.new()
	var g := GradientTexture2D.new()
	g.gradient = Gradient.new()
	g.gradient.colors = PackedColorArray([Color(Pal.NIGHT, 0.0), Color(Pal.NIGHT, 0.7)])
	g.width = 300
	shade.texture = g
	shade.position.x = 340
	shade.size = Vector2(300, 360)
	shade.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(shade)
	_logo = Ui.icon(Assets.tex("ui/logo.png"))
	_logo.position = Vector2(14, 14)
	add_child(_logo)
	_menu = MenuKit.vbox(0)
	_menu.position = Vector2(436, 136)
	add_child(_menu)
	_main()
	var v := Ui.label("Version %s" % TtContent.version(), "small", MenuKit.SOFT, 2)
	v.position = Vector2(588, 346)
	add_child(v)
	var foot := MenuKit.hbox(2)
	foot.position = Vector2(8, 336)
	foot.add_child(_flat("How to Play", func() -> void: Ui.open(HowToPlay.new())))
	foot.add_child(_flat("Credits", func() -> void: Router.go("credits")))
	add_child(foot)
	_first_run()

func _flat(text: String, act: Callable) -> Button:
	var b := Ui.button(text, act)
	b.theme_type_variation = "Flat"
	b.add_theme_constant_override("outline_size", 2)
	b.add_theme_color_override("font_outline_color", Pal.INK)
	return b

## The star breathes and the water under it glitters.
func _sparkle() -> void:
	if Fx.reduced:
		return
	_star = TextureRect.new()
	_star.mouse_filter = MOUSE_FILTER_IGNORE
	var glow := GradientTexture2D.new()
	glow.fill = GradientTexture2D.FILL_RADIAL
	glow.fill_from = Vector2(0.5, 0.5)
	glow.fill_to = Vector2(1.0, 0.5)
	glow.width = 72
	glow.height = 72
	glow.gradient = Gradient.new()
	glow.gradient.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	glow.gradient.offsets = PackedFloat32Array([0.0, 0.3, 0.6, 0.98])
	glow.gradient.colors = PackedColorArray([Color(1, 0.9, 0.85, 0.2), Color(1, 0.7, 0.8, 0.09), Color(1, 0.6, 0.8, 0.04), Color(1, 0.6, 0.8, 0.0)])
	_star.texture = glow
	_star.size = Vector2(72, 72)
	_star.position = STAR - Vector2(36, 36)
	_star.pivot_offset = Vector2(36, 36)
	add_child(_star)
	var p := CPUParticles2D.new()
	p.position = Vector2(404, 296)
	p.amount = 26
	p.lifetime = 0.9
	p.preprocess = 1.0
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(44, 58)
	p.gravity = Vector2.ZERO
	p.scale_amount_min = 1.0
	p.scale_amount_max = 2.0
	p.color = Color("ffc9d6")
	add_child(p)

# ------------------------------------------------------------------ menu

func _item(text: String, act: Callable, note := "", color := Pal.TEXT) -> Button:
	var b := Button.new()
	b.theme_type_variation = "Flat"
	b.text = text
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.add_theme_font_override("font", Ui.font("title"))
	b.add_theme_font_size_override("font_size", 16)
	b.add_theme_color_override("font_color", color)
	b.add_theme_color_override("font_focus_color", Pal.GOLD)
	b.add_theme_constant_override("outline_size", 4)
	b.add_theme_color_override("font_outline_color", Pal.INK)
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	b.custom_minimum_size = Vector2(190, 20)
	b.pressed.connect(act)
	var mark := Ui.icon(Assets.tex("ui/arrow_right.png"))
	mark.position = Vector2(-16, 10 - mark.size.y / 2).round()
	mark.hide()
	b.add_child(mark)
	var on := func(yes: bool) -> void:
		mark.visible = yes and not b.disabled
	b.mouse_entered.connect(on.bind(true))
	b.mouse_exited.connect(func() -> void: on.call(b.has_focus()))
	b.focus_entered.connect(on.bind(true))
	b.focus_exited.connect(on.bind(false))
	if note != "":
		var l := Ui.label(note, "text", MenuKit.SOFT, 2)
		l.mouse_filter = MOUSE_FILTER_IGNORE
		l.position = Vector2(Ui.font("title").get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 12, 4)
		b.add_child(l)
	_menu.add_child(b)
	MenuKit.enter(b, _menu.get_child_count())
	return b

func _main() -> void:
	MenuKit.clear(_menu)
	var save := TtClient.local_save()
	if not save.is_empty():
		var who := ""
		for s in save.get("seats", []):
			who = MenuKit.hero(str(s.get("class", ""))).name if who == "" else who
		_item("Continue", _continue, "%s, %sact %d, floor %d" % [who, "loop %d, " % save.loop if int(save.get("loop", 0)) > 0 else "", save.get("act", 1), save.get("floor", 0)], Pal.GOLD)
	var seat := Net.seat()
	if not seat.is_empty():
		_item("Rejoin %s" % Net.name_of(seat), _rejoin, ("Floor %d" % seat.floor if str(seat.url).begins_with(Net.LILYPAD) else "%s, act %d, floor %d" % [MenuKit.hero(seat["class"]).name, seat.act, seat.floor]) if int(seat.act) > 0 else "In the lobby", Pal.GOLD)
	_item("Play Solo", func() -> void: _new_run({"mode": "solo"}), "", Pal.TEXT if not save.is_empty() or not seat.is_empty() else Pal.GOLD)
	_item("Play Together", _together, "2 to 4 players")
	_item("Other Climbs", _other, "Daily, weekly, your own")
	_item("Compendium", func() -> void: Router.go("compendium"))
	_item("Profile", func() -> void: Router.go("profile"))
	_item("Settings", func() -> void: Ui.open(SettingsDialog.new()))
	if not OS.has_feature("web"):
		_item("Quit", func() -> void: Audio.quit_game())

func _other() -> void:
	var d := ModePicker.new().with()
	Ui.open(d)
	var id: Variant = await d.closed
	if id != null and is_inside_tree():
		_new_run({"mode": "solo", "climb": id})

func _together() -> void:
	MenuKit.clear(_menu)
	var why := Online.problem()
	_item("Host Game", _host, "Share a code" if why == "" else "")
	_off(_item("Join with Code", _join_code, "Friends anywhere" if why == "" else ""), why != "")
	_item("Join a Game", _join, "Nearby or by address")
	var some := Net.has_server()
	for b: Button in [_item("Quick Play", func() -> void: Net.visit("lobby", {"mode": "quick"}), "Any open party" if some else ""),
			_item("Browse Rooms", func() -> void: Net.visit("browser"))]:
		_off(b, not some)
	if not some or why != "":
		var l := MenuKit.para("\n".join([why, "" if some else Net.NO_SERVER].filter(func(t: String) -> bool: return t != "")), 196, "text", MenuKit.SOFT)
		l.add_theme_constant_override("outline_size", 2)
		l.add_theme_color_override("font_outline_color", Pal.INK)
		_menu.add_child(l)
		_item("Settings", _enter_server)
	_item("Back", _main, "", Pal.DIM)

func _off(b: Button, off: bool) -> void:
	if off:
		b.disabled = true
		b.focus_mode = FOCUS_NONE
		b.add_theme_color_override("font_disabled_color", Pal.DIM)

func _enter_server() -> void:
	await Net.ask_for_server()
	if is_inside_tree():
		_together()

func _rejoin() -> void:
	if not await Net.rejoin() and is_inside_tree():
		_main()

func _continue() -> void:
	if Client.state() != "offline":
		return	# pressed twice
	if Client.start_local() and await Net.signed_in() != false:
		return
	# Damaged, or from another version: nothing to go on with.
	Client.disconnect_from_server()
	TtClient.forget_local_save()
	Ui.toast("The saved run could not be opened.", "bad")
	if is_inside_tree():
		_main()

## A new local run replaces the saved one, so ask first.
func _new_run(with: Dictionary) -> void:
	if not TtClient.local_save().is_empty() and not await Ui.confirm("Start over?", "Your saved run will be abandoned.", "New run", "Keep it"):
		return
	Router.go("lobby", with)

func _host() -> void:
	var d := HostDialog.new()
	Ui.open(d)
	var r: Variant = await d.closed
	if r is Dictionary:
		Net.visit("lobby", r)
	elif is_inside_tree():
		_together()	# a server may have been entered meanwhile

func _join_code() -> void:
	Ui.open(CodeDialog.new().with(Net.code))

func _join() -> void:
	var d := JoinDialog.new()
	Ui.open(d)
	var r: Variant = await d.closed
	if r is Dictionary:
		Net.visit("lobby", r)
	elif is_inside_tree():
		_together()	# a server may have been entered meanwhile

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel") and not Ui.has_popup():
		_main()

func _first_run() -> void:
	if OS.get_cmdline_user_args().has("--no-welcome"):
		return
	await get_tree().create_timer(0.7).timeout
	if not is_inside_tree() or Ui.has_popup():
		return
	if TtProfile.player_name() == "":
		var d := NameDialog.new()
		Ui.open(d)
		await d.closed
	# The last screen of the climb that told the fifth story shows it, unless the game was closed there.
	var m: Dictionary = TtProfile.morning()
	if is_inside_tree() and m.open and not m.seen:
		TtProfile.set_morning_seen()
		Ui.open(EndingScreen.new().with({"id": "morning", "name": m.name, "title": "", "pages": m.pages}, true))
		return
	if is_inside_tree() and not bool(TtProfile.setting("seen_howto", false)):
		Ui.open(HowToPlay.new())

func _process(delta: float) -> void:
	_t += delta
	if not Fx.reduced:
		_logo.position.y = 14 + roundf(sin(_t * 1.1) * 1.6)
		if _star:
			_star.scale = Vector2.ONE * (1.0 + 0.12 * sin(_t * 2.3) + 0.05 * sin(_t * 7.1))
