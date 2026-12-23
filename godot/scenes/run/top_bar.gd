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
var _daily: Button
var _rules: HBoxContainer
var _rules_key := ""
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
	_daily = _button(row, null, "", Signal())
	Ui.tip(_daily, _mode_help)
	_daily.pressed.connect(show_rules)
	_rules = MenuKit.hbox(3)
	_rules.mouse_filter = MOUSE_FILTER_IGNORE
	row.add_child(_rules)
	_gap(row, 3)
	_place = _label(row, Pal.TEXT)
	_place.mouse_filter = MOUSE_FILTER_STOP
	Ui.tip(_place, _place_help)
	_gap(row, 0, true)
	_code = Button.new()
	_code.theme_type_variation = "Flat"
	_code.focus_mode = FOCUS_NONE
	_code.add_theme_color_override("font_color", Pal.BLUE_LIGHT)
	_code.pressed.connect(func() -> void:
		DisplayServer.clipboard_set(_code.text)
		Ui.toast("Code copied. Send it to a friend." if Online.by_code() else "Room code copied.", "good"))
	Ui.tip(_code, _code_help)
	row.add_child(_code)
	Client.online_host_changed.connect(_show_code)
	Client.server_url_changed.connect(func(_url: String) -> void: _show_code())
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
	if not sig.is_null():
		b.pressed.connect(func() -> void: sig.emit())
		Ui.tip(b, func() -> Array: return [{"title": title, "text": "", "color": Pal.TEXT}])
	row.add_child(b)
	return b

## A friend needs one code: the one for playing online if there is one, else that of the room.
func _show_code(_info := {}) -> void:
	if _view.is_empty():
		return
	var code := Online.code() if Online.by_code() else ""
	_code.text = code if code != "" else str(_view.code)
	_code.add_theme_color_override("font_color", Pal.BLUE_LIGHT if str(Online.host().get("status", "online")) == "online" else Pal.DIM)
	_code.visible = code != "" if Online.by_code() else _view.players.size() > 1 or not Game.client.is_local() or Game.client.is_lan()

func _code_help() -> Array:
	var friend := Online.guest()
	var out := []
	if Online.by_code() and not friend.is_empty():
		out.append({"title": _code.text, "text": "Your friend's game. Others can join with this code, too. Click to copy."})
	elif Online.by_code():
		var h := Online.host()
		out.append({"title": _code.text, "text": "Friends anywhere join with this code, at any time. Click to copy."})
		if h.status == "retrying":
			out.append({"title": Online.WORDS.retrying, "text": h.error, "color": Pal.GOLD})
	if not friend.is_empty():
		out.append({"title": Online.way(friend).capitalize(), "text": Online.way_help(friend), "color": MenuKit.SOFT})
	if Online.by_code():
		return out
	var at: Dictionary = Game.client.lan_info()
	return out + [{"title": "Room %s" % _view.get("code", ""), "text": "Friends can join with this code at any time%s. Click to copy." % (
		", on the same network at [b]%s[/b]" % " or ".join(at.addresses.slice(0, 2)) if not at.is_empty() else "")}]

## What sort of climb this is; its rules are listed by the icons beside it, and all of them by a press.
func _mode_help() -> Array:
	var m := MenuKit.mode(_view.get("mode", "Standard"))
	var out := [{"title": m.name, "text": m.line if _view.get("twists", []).is_empty() else "Press to read all the rules.", "color": Pal.TEAL}]
	if int(_view.get("loop", 0)) > 0:
		out.append({"title": "Loop %d" % _view.loop, "text": "Climbs finished in this run. Enemies grow with every one.", "icon": Assets.tex("ui/endless.png")})
	if int(_view.get("score_pct", 100)) != 100:
		out.append({"title": "", "text": "Score %d%%" % _view.score_pct, "color": Pal.TEAL})
	return out

func show_rules() -> void:
	if not Ui.has_popup() or Ui.modals.size() == 1:
		Ui.open(RulesDialog.new().with(MenuKit.mode(_view.get("mode", "Standard")).name, _view.get("twists", []), int(_view.get("score_pct", 100))))

func _draw_rules() -> void:
	var mode := str(_view.get("mode", "Standard"))
	var tw: Array = _view.get("twists", [])
	var most := 3 if _view.players.size() > 1 else 5
	var key := JSON.stringify([mode, _view.get("loop", 0), most, tw])
	if key == _rules_key:
		return
	_rules_key = key
	_daily.visible = mode != "Standard" or not tw.is_empty()
	_daily.icon = Assets.tex("ui/%s.png" % MenuKit.mode(mode).icon)
	MenuKit.clear(_rules)
	if int(_view.get("loop", 0)) > 0:
		var l := Ui.label("Loop %d" % _view.loop, "text", Pal.PURPLE)
		l.size_flags_vertical = SIZE_SHRINK_CENTER
		_rules.add_child(l)
		most -= 1
	_rules.add_child(RuleStrip.line(tw, most))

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
	_draw_rules()
	var coop: bool = view.players.size() > 1
	_show_code()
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
