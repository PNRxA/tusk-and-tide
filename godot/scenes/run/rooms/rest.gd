extends RoomBase
## A night at the fire: everyone picks one thing to do.

const ICONS := {"rest": "ui/hp.png", "smith": "ui/draw_pile.png", "mend": "emotes/help.png", "dig": "ui/coin.png", "lift": "statuses/might.png"}
var _heroes := {}
var _row: HFlowContainer
var _title: Label
var _done: Button
var _glow: TextureRect
var _t := 0.0

func _build() -> void:
	add_child(MenuKit.bg("rest"))
	_glow = TextureRect.new()
	var g := GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.0, 0.5)
	g.width = 320
	g.height = 160
	g.gradient = Gradient.new()
	g.gradient.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	g.gradient.offsets = PackedFloat32Array([0.0, 0.35, 0.65, 0.98])
	g.gradient.colors = PackedColorArray([Color(1, 0.75, 0.35, 0.16), Color(1, 0.6, 0.25, 0.1), Color(1, 0.5, 0.2, 0.05), Color(1, 0.5, 0.2, 0.0)])
	_glow.texture = g
	_glow.position = Vector2(160, 195)
	_glow.pivot_offset = Vector2(160, 80)
	_glow.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_glow)
	add_child(_flames())
	_heroes = stand([[Vector2(232, 278), false], [Vector2(418, 280), true], [Vector2(150, 304), false], [Vector2(494, 306), true]])
	_title = MenuKit.centered(self, "", Vector2(352, 50), "title", Pal.GOLD, 3)
	_row = HFlowContainer.new()
	_row.position = Vector2(104, 74)
	_row.size = Vector2(496, 100)
	_row.alignment = FlowContainer.ALIGNMENT_CENTER
	_row.add_theme_constant_override("h_separation", 6)
	_row.add_theme_constant_override("v_separation", 6)
	add_child(_row)
	_done = done_button("Onward")
	add_child(_done)
	Audio.sfx("campfire")

func _flames() -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.position = Vector2(320, 278)
	p.amount = 34 if not Fx.reduced else 8
	p.lifetime = 1.1
	p.preprocess = 1.0
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(13, 3)
	p.direction = Vector2.UP
	p.spread = 14.0
	p.gravity = Vector2(0, -50)
	p.initial_velocity_min = 14.0
	p.initial_velocity_max = 42.0
	p.scale_amount_min = 1.0
	p.scale_amount_max = 3.0
	var g := Gradient.new()
	g.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	g.offsets = PackedFloat32Array([0.0, 0.25, 0.5, 0.8])
	g.colors = PackedColorArray([Color("fff2a0"), Color("fcbb41"), Color("f27e2a"), Color("c74522")])
	p.color_ramp = g
	return p

func _refresh() -> void:
	MenuKit.clear(_row)
	_title.text = "The fire is warm. What will you do?" if not room.taken else "You feel ready for the road."
	var first: Button = null
	for a: Dictionary in room.actions:
		if room.taken:
			break
		var kind: String = a.action if a.action is String else a.action.keys()[0]
		var b := MenuKit.plaque(Vector2(160, 46), func() -> void: Client.rest(a.action))
		b.toggle_mode = false
		b.add_theme_stylebox_override("pressed", Ui.box("panel_dark"))
		b.add_theme_stylebox_override("hover", MenuKit.hot())
		b.add_theme_stylebox_override("disabled", Ui.box("panel_dark"))
		b.disabled = not a.enabled
		b.modulate = Color.WHITE if a.enabled else Color(0.5, 0.5, 0.6)
		var row := MenuKit.hbox(8)
		row.set_anchors_preset(PRESET_FULL_RECT)
		row.offset_left = 10
		row.mouse_filter = MOUSE_FILTER_IGNORE
		var ic := Ui.icon(Assets.tex(ICONS.get(kind, "map/rest.png")), Vector2(16, 16))
		ic.size_flags_vertical = SIZE_SHRINK_CENTER
		row.add_child(ic)
		var v := MenuKit.vbox(0)
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.mouse_filter = MOUSE_FILTER_IGNORE
		var n := Ui.label(a.name, "text", Pal.GOLD)
		n.clip_text = true
		n.custom_minimum_size.x = 118
		v.add_child(n)
		var t := MenuKit.para(a.text, 118)
		t.add_theme_constant_override("line_spacing", -1)
		v.add_child(t)
		row.add_child(v)
		b.add_child(row)
		_row.add_child(b)
		if first == null and a.enabled:
			first = b
	set_done(_done, "Onward" if room.taken else "Move on")
	_done.theme_type_variation = "Primary" if room.taken else "Button"
	set_meta("first_focus", first if first else _done)

func signature() -> String:
	return super() + str(i_am_done())

func on_events(events: Array) -> void:
	for e: Dictionary in events:
		var id := int(e.get("player", -1)) if e.get("player") != null else -1
		var u: UnitSprite = _heroes.get(id)
		if u == null:
			continue
		var at := u.position + Vector2(0, -u.bounds.size.y - 6)
		match e.e:
			"hp_changed":
				if int(e.delta) > 0:
					Audio.sfx("heal")
					u.flash(Pal.GREEN, 0.4)
					Fx.burst(self, at + Vector2(0, 30), [Pal.WHITE, Pal.GREEN], {"count": 14, "speed": 50.0, "gravity": -60.0})
				Fx.float_text(self, at, "%+d" % e.delta, Pal.GREEN if int(e.delta) > 0 else Pal.RED_LIGHT)
			"deck_upgraded":
				u.play("cast")
				Fx.burst(self, at + Vector2(0, 24), [Pal.WHITE, Pal.GOLD, Pal.EMBER], {"count": 20})
				Fx.float_text(self, at, "Upgraded!", Pal.GOLD, "word")
			"gold_changed":
				Fx.float_text(self, at, "%+d Gold" % e.delta, Pal.GOLD, "word")

func _process(delta: float) -> void:
	_t += delta
	if _glow and not Fx.reduced:
		_glow.modulate.a = 0.85 + 0.15 * sin(_t * 9.0) * sin(_t * 5.3)
