extends RoomBase
## One chest each.

var _chest: Button
var _open: TextureRect
var _done: Button
var _was_open := false
var _shown := false
var _prize: Control
var _t := 0.0

func _build() -> void:
	add_child(MenuKit.bg("treasure"))
	add_child(MenuKit.motes("motes", 30))
	stand([[Vector2(196, 276), false], [Vector2(450, 276), true], [Vector2(130, 296), false], [Vector2(516, 296), true]])
	_open = Ui.icon(Assets.tex("rooms/chest_open.png"))
	_open.position = Vector2(274, 176)
	_open.hide()
	add_child(_open)
	_chest = Button.new()
	_chest.theme_type_variation = "Flat"
	_chest.position = Vector2(276, 202)
	_chest.size = Vector2(92, 70)
	_chest.set_meta("silent", true)
	_chest.mouse_default_cursor_shape = CURSOR_POINTING_HAND
	_chest.pressed.connect(func() -> void: Client.open_chest())
	add_child(_chest)
	var hint := chip(Vector2(321, 172))
	hint.name = "Hint"
	set_chip(hint, "Open it", Pal.GOLD)
	_done = done_button("Onward")
	add_child(_done)

func _refresh() -> void:
	if room.opened and not _was_open:
		_was_open = true
		_chest.hide()
		get_node("Hint").hide()
		_reveal()
	set_done(_done, "Onward" if room.opened else "Leave it shut")
	_done.theme_type_variation = "Primary" if room.opened else "Button"
	set_meta("first_focus", _done if room.opened else _chest)

func signature() -> String:
	return super() + str(i_am_done())

func _reveal() -> void:
	_open.show()
	Audio.sfx("chest")
	if not Fx.reduced:
		_open.pivot_offset = Vector2(48, 96)
		_open.scale = Vector2(1.12, 0.8)
		create_tween().tween_property(_open, "scale", Vector2.ONE, 0.35).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_ELASTIC)
	Fx.flash(Pal.GOLD, 0.3, 0.4)
	Fx.burst(self, Vector2(321, 206), [Pal.WHITE, Pal.GOLD, Pal.GOLD_DARK], {"count": 46, "speed": 170.0, "gravity": 300.0, "life": 0.9, "dir": Vector2.UP, "spread": 55.0})
	if int(room.gold) > 0:
		Fx.float_text(self, Vector2(321, 180), "+%d Gold" % room.gold, Pal.GOLD)
	if room.relic == null:
		return
	var r: Dictionary = room.relic
	_prize = RelicIcon.make(r, 3)
	_prize.position = Vector2(297, 190)
	add_child(_prize)
	var t := create_tween()
	t.tween_property(_prize, "position:y", 122.0, 0.7 if not Fx.reduced else 0.05).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_BACK)
	await t.finished
	_shown = true
	var p := Ui.panel("tooltip")
	p.mouse_filter = MOUSE_FILTER_IGNORE
	var v := MenuKit.vbox(2)
	var n := Ui.label(r.name, "title", Pal.of_rarity(r.rarity))
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(n)
	var x := Ui.rich("[center]%s[/center]" % r.text)
	x.custom_minimum_size.x = 230
	v.add_child(x)
	p.add_child(v)
	add_child(p)
	await get_tree().process_frame
	p.position = Vector2(321 - p.size.x / 2, 116 - p.size.y).round()

func _process(delta: float) -> void:
	_t += delta
	if _shown and not Fx.reduced:
		_prize.position.y = roundf(122 + sin(_t * 2.4) * 2.0)
