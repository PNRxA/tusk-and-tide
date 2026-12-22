extends RoomBase
## The Last Dodo's Emporium.

const HELLO := ["Everything is genuine. Most of it is old.", "You break it, you are it.", "My grandmother sold to your grandmother. She overcharged.", "Extinct? Me? I have been on holiday.",
	"Fresh stock. Fresh for the period, I mean.", "Touch what you like. I count everything twice."]
const THANKS := ["A fine choice. No refunds.", "I was very fond of that one.", "It will outlive us both. It outlived the last owner.", "Pleasure."]
const POOR := ["Come back when your purse is heavier.", "I do not do credit. Not after last time."]
var _shelf: Control
var _done: Button
var _dodo: TextureRect
var _frames: Array[AtlasTexture] = []
var _bubble: PanelContainer
var _talk := 0.0
var _t := 0.0
var _spent := -1
var _last_buy := Vector2.ZERO

func _build() -> void:
	add_child(MenuKit.bg("shop"))
	for i in 5:
		var a := AtlasTexture.new()
		a.atlas = Assets.tex("rooms/dodo.png")
		a.region = Rect2(110 * i, 0, 110, 72)
		_frames.append(a)
	_dodo = Ui.icon(_frames[0], Vector2(110, 72))
	_dodo.position = Vector2(136, 104)
	add_child(_dodo)
	# The goods hang in front of a darker stretch of curtain.
	var back := ColorRect.new()
	back.color = Color(Pal.NIGHT, 0.4)
	back.position = Vector2(238, 44)
	back.size = Vector2(402, 276)
	add_child(back)
	_shelf = Control.new()
	_shelf.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_shelf)
	_done = done_button("Leave")
	add_child(_done)
	say(HELLO[(int(view.floor) * 7 + str(view.seed).length()) % HELLO.size()])

func say(text: String) -> void:
	if is_instance_valid(_bubble):
		_bubble.queue_free()
	_bubble = Ui.panel("panel_parchment")
	_bubble.mouse_filter = MOUSE_FILTER_IGNORE
	_bubble.add_child(MenuKit.para(text, 112, "text", Color("35203a")))
	_bubble.position = Vector2(100, 46)
	add_child(_bubble)
	_talk = 0.5 + text.length() * 0.035
	var b := _bubble
	await get_tree().process_frame
	if is_instance_valid(b):
		b.position.y = maxf(46, 100 - b.size.y)
		var t := b.create_tween()
		t.tween_interval(3.0 + text.length() * 0.05)
		t.tween_property(b, "modulate:a", 0.0, 0.4)

func signature() -> String:
	return super() + str(i_am_done())

func _refresh() -> void:
	MenuKit.clear(_shelf)
	var gold := int(me().get("gold", 0))
	var cards := []
	var relics := []
	var potions := []
	for i in room.items.size():
		var it: Dictionary = room.items[i]
		match it.item.t:
			"card": cards.append(i)
			"relic": relics.append(i)
			_: potions.append(i)
	for k in cards.size():
		var x := 242 + (k % 5) * 79
		var y := 47 + (k / 5) * 133
		_card(cards[k], Vector2(x, y), gold)
	for k in relics.size():
		_thing(relics[k], Vector2(416 + k * 72, 186), gold)
	for k in potions.size():
		_thing(potions[k], Vector2(416 + k * 72, 252), gold)
	_removal(gold)
	set_done(_done, "Leave")
	set_meta("first_focus", _done)
	var sold: int = room.items.filter(func(i: Dictionary) -> bool: return i.sold).size() + (0 if room.removal_available else 1)
	if _spent >= 0 and sold > _spent:
		Audio.sfx("buy")
		say(THANKS.pick_random())
		if _last_buy != Vector2.ZERO:
			Fx.burst(self, _last_buy, [Pal.WHITE, Pal.GOLD, Pal.GOLD_DARK], {"count": 18})
	_spent = sold

func _price(at: Vector2, it: Dictionary, gold: int) -> void:
	var h := MenuKit.hbox(2)
	h.mouse_filter = MOUSE_FILTER_IGNORE
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.position = at - Vector2(39, 0)
	h.size = Vector2(78, 14)
	if it.sold:
		h.add_child(Ui.label("Sold", "text", MenuKit.SOFT, 2))
	else:
		h.add_child(Ui.icon(Assets.tex("ui/coin.png"), Vector2(12, 12)))
		var c := Pal.GOLD if gold >= int(it.price) else Pal.RED_LIGHT
		if it.sale and gold >= int(it.price):
			c = Pal.GREEN
		h.add_child(Ui.label(str(it.price), "text", c, 2))
	_shelf.add_child(h)

func _buy(i: int, at: Vector2) -> void:
	var it: Dictionary = room.items[i]
	if it.sold or i_am_done():
		return
	if int(me().gold) < int(it.price):
		Audio.sfx("ui_error")
		say(POOR.pick_random())
		return
	_last_buy = at
	Client.buy_item(i)

func _sale(at: Vector2) -> void:
	var p := NinePatchRect.new()
	p.texture = Assets.tex("ui/ribbon.png")
	p.patch_margin_left = 16
	p.patch_margin_right = 16
	p.size = Vector2(56, 18)
	p.position = at
	p.mouse_filter = MOUSE_FILTER_IGNORE
	_shelf.add_child(p)
	MenuKit.centered(_shelf, "Sale", at + Vector2(28, 1), "text", Pal.WHITE, 2, 56)

func _card(i: int, at: Vector2, gold: int) -> void:
	var it: Dictionary = room.items[i]
	var v := CardView.make(it.item.card)
	v.position = at
	_shelf.add_child(v)
	if it.sold:
		v.modulate = Color(1, 1, 1, 0.18)
		v.mouse_filter = MOUSE_FILTER_IGNORE
	else:
		v.hover_preview = true
		v.focus_mode = FOCUS_ALL
		v.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		v.pressed.connect(func(_v: CardView) -> void: _buy(i, at + Vector2(39, 54)))
		_focusable(v, i, at + Vector2(39, 54))
		if gold < int(it.price):
			v.set_dim(true)
	_price(at + Vector2(39, 109), it, gold)
	if it.sale and not it.sold:
		_sale(at + Vector2(11, 26))

func _focusable(c: Control, i: int, mid: Vector2) -> void:
	c.gui_input.connect(func(e: InputEvent) -> void:
		if e.is_action_pressed("ui_accept"):
			c.accept_event()
			_buy(i, mid))
	c.focus_entered.connect(func() -> void: c.modulate = Color(1.25, 1.2, 1.1))
	c.focus_exited.connect(func() -> void: c.modulate = Color.WHITE)

func _thing(i: int, at: Vector2, gold: int) -> void:
	var it: Dictionary = room.items[i]
	var relic: bool = it.item.t == "relic"
	var plate := Ui.panel("slot")
	plate.position = at
	plate.custom_minimum_size = Vector2(44, 44)
	plate.size = Vector2(44, 44)
	plate.mouse_filter = MOUSE_FILTER_IGNORE
	_shelf.add_child(plate)
	var ic: Control = RelicIcon.make(it.item.relic, 2) if relic else PotionIcon.make(it.item.potion, 2)
	ic.position = at + Vector2(6, 6)
	_shelf.add_child(ic)
	if it.sold:
		ic.modulate = Color(1, 1, 1, 0.15)
		ic.mouse_filter = MOUSE_FILTER_IGNORE
	else:
		ic.focus_mode = FOCUS_ALL
		ic.mouse_default_cursor_shape = CURSOR_POINTING_HAND
		ic.connect("pressed", _buy.bind(i, at + Vector2(22, 22)))
		_focusable(ic, i, at + Vector2(22, 22))
	_price(at + Vector2(22, 46), it, gold)
	if it.sale and not it.sold:
		_sale(at + Vector2(-6, 28))

func _removal(gold: int) -> void:
	var b := MenuKit.plaque(Vector2(124, 54), func() -> void:
		if int(me().gold) < int(room.removal_cost):
			Audio.sfx("ui_error")
			say(POOR.pick_random())
			return
		_last_buy = Vector2(178, 280)
		Client.buy_removal())
	b.toggle_mode = false
	for st in ["pressed", "disabled"]:
		b.add_theme_stylebox_override(st, Ui.box("panel_dark"))
	b.position = Vector2(104, 254)
	b.disabled = not room.removal_available
	b.modulate = Color.WHITE if room.removal_available else Color(0.55, 0.55, 0.65)
	_shelf.add_child(b)
	var ic := Ui.icon(Assets.tex("keywords/exhaust.png"), Vector2(24, 24))
	ic.position = Vector2(10, 14)
	b.add_child(ic)
	var l := Ui.label("Lose a card" if room.removal_available else "One per visit")
	l.position = Vector2(42, 11)
	b.add_child(l)
	if room.removal_available:
		var h := MenuKit.hbox(2)
		h.position = Vector2(42, 27)
		h.add_child(Ui.icon(Assets.tex("ui/coin.png"), Vector2(12, 12)))
		h.add_child(Ui.label(str(room.removal_cost), "text", Pal.GOLD if gold >= int(room.removal_cost) else Pal.RED_LIGHT))
		b.add_child(h)
	Ui.tip(b, func() -> Array: return [{"title": "Lose a card", "text": "Remove a card from your deck for good. The price goes up every time."}])

func _process(delta: float) -> void:
	_t += delta
	_talk -= delta
	if _frames.is_empty():
		return
	var f := 0
	if _talk > 0.0:
		f = [0, 3, 4, 3][int(_t * 9.0) % 4]
	elif fmod(_t, 4.3) < 0.13:
		f = 2
	else:
		f = 1 if fmod(_t, 1.8) < 0.9 else 0
	_dodo.texture = _frames[f]
