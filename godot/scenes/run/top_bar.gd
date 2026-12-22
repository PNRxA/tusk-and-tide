class_name TopBar
extends Control
## HP, gold, potions, relics, floor, room code and the buttons on the right.

signal potion_chosen(slot: int)
signal map_pressed
signal deck_pressed
signal menu_pressed
signal chat_pressed
signal emote_pressed

var _view := {}
var _hp: Label
var _gold: Label
var _head: TextureRect
var _potions: HBoxContainer
var _relics: HFlowContainer
var _icons := {}
var _place: Label
var _code: Button
var _daily: Label
var _social: Array[Control] = []
var _potion_key := ""
var _shown_gold := -1
var _gold_tween: Tween

func _ready() -> void:
	set_anchors_preset(PRESET_TOP_WIDE)
	mouse_filter = MOUSE_FILTER_IGNORE
	var strip := ColorRect.new()
	strip.color = Color(Pal.INK, 0.94)
	strip.size = Vector2(640, 23)
	add_child(strip)
	var line := ColorRect.new()
	line.color = Pal.GOLD_DARK
	line.position = Vector2(0, 23)
	line.size = Vector2(640, 1)
	add_child(line)
	var row := HBoxContainer.new()
	row.position = Vector2(4, 0)
	row.size = Vector2(632, 23)
	row.add_theme_constant_override("separation", 3)
	row.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(row)
	_head = Ui.icon(Assets.tex("ui/head_dino.png"), Vector2(18, 16))
	row.add_child(_head)
	row.add_child(Ui.icon(Assets.tex("ui/hp.png")))
	_hp = _label(row, Pal.RED_LIGHT)
	_gap(row, 5)
	row.add_child(Ui.icon(Assets.tex("ui/coin.png")))
	_gold = _label(row, Pal.GOLD)
	_gap(row, 5)
	_potions = HBoxContainer.new()
	_potions.add_theme_constant_override("separation", 2)
	_potions.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_child(_potions)
	_gap(row, 0, true)
	_daily = _label(row, Pal.TEAL)
	_daily.text = "Daily"
	_daily.mouse_filter = MOUSE_FILTER_STOP
	Ui.tip(_daily, func() -> Array:
		return _view.get("twists", []).map(func(t: Dictionary) -> Dictionary: return {"title": t.name, "text": t.text, "color": Pal.TEAL}))
	_place = _label(row, Pal.TEXT)
	_place.mouse_filter = MOUSE_FILTER_STOP
	Ui.tip(_place, _place_help)
	_gap(row, 0, true)
	_code = Button.new()
	_code.theme_type_variation = "Flat"
	_code.focus_mode = FOCUS_NONE
	_code.add_theme_color_override("font_color", Pal.BLUE_LIGHT)
	_code.pressed.connect(func() -> void:
		DisplayServer.clipboard_set(str(_view.get("code", "")))
		Ui.toast("Room code copied.", "good"))
	Ui.tip(_code, _code_help)
	row.add_child(_code)
	_social.append(_button(row, Assets.tex("emotes/wave.png"), "Emote [G]", emote_pressed))
	_social.append(_button(row, Assets.tex("ui/chat.png"), "Chat [T]", chat_pressed))
	_button(row, Assets.tex("ui/map.png"), "Map [M]", map_pressed)
	_button(row, Assets.tex("ui/draw_pile.png"), "Your deck [V]", deck_pressed)
	_button(row, Assets.tex("ui/gear.png"), "Menu [Esc]", menu_pressed)
	_relics = HFlowContainer.new()
	_relics.position = Vector2(5, 27)
	_relics.size = Vector2(630, 16)
	_relics.add_theme_constant_override("h_separation", 3)
	_relics.add_theme_constant_override("v_separation", 1)
	_relics.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_relics)

func _label(row: Control, color: Color) -> Label:
	var l := Ui.label("", "text", color)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.size_flags_vertical = SIZE_FILL
	row.add_child(l)
	return l

func _gap(row: Control, w: int, grow := false) -> void:
	var c := Control.new()
	c.custom_minimum_size.x = w
	c.mouse_filter = MOUSE_FILTER_IGNORE
	if grow:
		c.size_flags_horizontal = SIZE_EXPAND_FILL
	row.add_child(c)

func _button(row: Control, tex: Texture2D, title: String, sig: Signal) -> Button:
	var b := Button.new()
	b.theme_type_variation = "Flat"
	b.focus_mode = FOCUS_NONE
	b.icon = tex
	b.custom_minimum_size.x = 20
	b.pressed.connect(func() -> void: sig.emit())
	Ui.tip(b, func() -> Array: return [{"title": title, "text": "", "color": Pal.TEXT}])
	row.add_child(b)
	return b

func _code_help() -> Array:
	var at: Dictionary = Game.client.lan_info()
	return [{"title": "Room %s" % _view.get("code", ""), "text": "Friends can join with this code at any time%s. Click to copy." % (
		", on the same network at [b]%s[/b]" % " or ".join(at.addresses.slice(0, 2)) if not at.is_empty() else "")}]

func _place_help() -> Array:
	var out := [{"title": "%s, floor %d" % [_view.act_name, _view.floor], "text": "Waiting at the end: %s." % Game.name_of("enemies", _view.boss)}]
	if int(_view.extinction) > 0:
		out.append({"title": "Extinction %d" % _view.extinction, "text": "", "color": Pal.RED_LIGHT})
	return out

func update_view(view: Dictionary) -> void:
	_view = view
	var mine := Game.player(view.me.id)
	var hp: int = mine.get("hp", 0)
	var top: int = mine.get("max_hp", 0)
	if view.room.t == "combat":
		for a: Dictionary in view.room.combat.allies:
			if a.get("player") == view.me.id:
				hp = a.hp
				top = a.max_hp
	_hp.text = "%d/%d" % [hp, top]
	_head.texture = Assets.tex("ui/head_%s.png" % str(mine.get("class", "dino")).to_lower())
	_count_gold(mine.get("gold", 0))
	_place.text = "%s  %d" % [view.act_name, view.floor]
	_daily.visible = not view.get("twists", []).is_empty()
	var coop: bool = view.players.size() > 1
	_code.text = view.code
	_code.visible = coop or not Game.client.is_local() or Game.client.is_lan()
	for c in _social:
		c.visible = coop
	_draw_potions(view.me.potions)
	_draw_relics(mine.get("relics", []))

func _count_gold(n: int) -> void:
	if _shown_gold < 0 or Fx.reduced:
		_gold.text = str(n)
	elif n != _shown_gold:
		if _gold_tween:
			_gold_tween.kill()
		_gold_tween = create_tween()
		_gold_tween.tween_method(func(v: int) -> void: _gold.text = str(v), _shown_gold, n, 0.4)
	_shown_gold = n

func _draw_potions(potions: Array) -> void:
	var key := JSON.stringify(potions)
	if key == _potion_key:
		return
	_potion_key = key
	for c in _potions.get_children():
		c.queue_free()
	for i in potions.size():
		var p := PotionIcon.make(potions[i])
		p.size_flags_vertical = SIZE_SHRINK_CENTER
		p.pressed.connect(func() -> void: potion_chosen.emit(i))
		_potions.add_child(p)

## For keys and gamepads. False when there is no potion.
func focus_potions() -> bool:
	for c in _potions.get_children():
		if c is PotionIcon and c.focus_mode == FOCUS_ALL and not c.is_queued_for_deletion():
			c.grab_focus()
			return true
	return false

func potion_rect(slot: int) -> Rect2:
	var c := _potions.get_child(slot) if slot < _potions.get_child_count() else null
	return c.get_global_rect() if c else Rect2(100, 4, 16, 16)

func _draw_relics(relics: Array) -> void:
	var seen := {}
	for r: Dictionary in relics:
		seen[r.id] = true
		if _icons.has(r.id):
			_icons[r.id].set_relic(r)
		else:
			_icons[r.id] = RelicIcon.make(r)
			_relics.add_child(_icons[r.id])
	for id: String in _icons.keys():
		if not seen.has(id):
			_icons[id].queue_free()
			_icons.erase(id)

func relic_fired(id: String) -> void:
	if _icons.has(id):
		_icons[id].pulse()
