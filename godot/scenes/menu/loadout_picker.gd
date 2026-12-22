class_name LoadoutPicker
extends Modal
## Three ways to set out with a hero: what is in the bag, and what opens the ones still closed. The choice is kept in the profile
## at once; `closed` carries its id. `fixed` = only to look (Daily and Weekly start everybody alike).

var _class := ""
var _list := []
var _at := 0
var _fixed := false
var _tabs: Array[Button] = []
var _side: VBoxContainer
var _pick: Button

func with(class_: String, fixed := false) -> LoadoutPicker:
	_class = class_
	_fixed = fixed
	_list = TtProfile.loadouts(class_)
	for i in _list.size():
		if _list[i].chosen and not fixed:
			_at = i
	body.add_theme_constant_override("separation", 7)
	var top := MenuKit.hbox(8)
	top.add_child(MenuKit.head(class_, Vector2(16, 16)))
	top.add_child(Ui.label("How does %s set out?" % MenuKit.hero(class_).name, "title", Pal.GOLD))
	body.add_child(top)
	var row := MenuKit.hbox(8)
	body.add_child(row)
	var left := MenuKit.vbox(4)
	row.add_child(left)
	for i in _list.size():
		var b := _one(i)
		_tabs.append(b)
		left.add_child(b)
	var p := Ui.panel("panel_dark")
	p.custom_minimum_size = Vector2(388, 238)
	row.add_child(p)
	_side = MenuKit.vbox(5)
	p.add_child(_side)
	var foot := MenuKit.hbox(8)
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	foot.add_child(Ui.button("Back", cancel, 80))
	_pick = Ui.button("", _take, 150)
	_pick.theme_type_variation = "Primary"
	foot.add_child(_pick)
	body.add_child(foot)
	show_one(_at)
	set_meta("first_focus", _tabs[_at] if not _tabs.is_empty() else _pick)
	return self

func _one(i: int) -> Button:
	var l: Dictionary = _list[i]
	var b := MenuKit.plaque(Vector2(170, 76), show_one.bind(i))
	b.focus_entered.connect(show_one.bind(i))
	var v := MenuKit.vbox(1)
	v.set_anchors_preset(PRESET_FULL_RECT)
	v.offset_left = 9
	v.offset_right = -8
	v.offset_top = 5
	v.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(v)
	var top := MenuKit.hbox(5)
	top.mouse_filter = MOUSE_FILTER_IGNORE
	var ic := Ui.icon(Assets.loadout(l.id) if l.unlocked else Assets.tex("ui/lock.png"), Vector2(16, 16))
	ic.size_flags_vertical = SIZE_SHRINK_CENTER
	top.add_child(ic)
	var n := Ui.label(l.name, "text", Pal.GOLD if l.unlocked else Pal.DIM)
	n.size_flags_vertical = SIZE_SHRINK_CENTER
	top.add_child(n)
	top.add_child(MenuKit.gap())
	if l.chosen and not _fixed:
		var t := Ui.icon(Assets.tex("ui/ready.png"))
		t.size_flags_vertical = SIZE_SHRINK_CENTER
		top.add_child(t)
	v.add_child(top)
	var text := MenuKit.para(l.text, 152, "text", Pal.TEXT if l.unlocked else Pal.DIM)
	text.add_theme_constant_override("line_spacing", -1)
	v.add_child(text)
	return b

func show_one(i: int) -> void:
	if i >= _list.size():
		return
	_at = i
	for k in _tabs.size():
		_tabs[k].set_pressed_no_signal(k == i)
	var l: Dictionary = _list[i]
	MenuKit.clear(_side)
	var top := MenuKit.hbox(6)
	top.add_child(Ui.icon(Assets.tex("ui/hp.png")))
	top.add_child(Ui.label("%d HP" % l.hp, "text", Pal.TEXT))
	top.add_child(MenuKit.gap())
	top.add_child(Ui.label("%d cards" % l.deck.size(), "text", MenuKit.SOFT))
	_side.add_child(top)
	var by := []
	for c: Dictionary in l.deck:
		var known := by.filter(func(e: Array) -> bool: return e[0].id == c.id)
		if known.is_empty():
			by.append([c, 1])
		else:
			known[0][1] += 1
	var cards := MenuKit.hbox(mini(6, (362 - 78) / maxi(1, by.size() - 1) - 78))
	cards.alignment = BoxContainer.ALIGNMENT_CENTER
	for e: Array in by:
		var hold := Control.new()
		hold.custom_minimum_size = Vector2(78, 124)
		var v := CardView.make(e[0], 1)
		v.mouse_entered.connect(func() -> void: hold.z_index = 1)
		v.mouse_exited.connect(func() -> void: hold.z_index = 0)
		hold.add_child(v)
		var n := Ui.label("x%d" % e[1], "title", Pal.WHITE, 5)
		n.position = Vector2(30, 106)
		hold.add_child(n)
		cards.add_child(hold)
	_side.add_child(cards)
	var r := MenuKit.hbox(7)
	var i2 := RelicIcon.make(l.relic)
	i2.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(i2)
	var t := Ui.rich("[color=#f4d069]%s.[/color] %s" % [l.relic.name, l.relic.text])
	t.custom_minimum_size.x = 340
	r.add_child(t)
	_side.add_child(r)
	if not l.unlocked:
		var bond := int(TtProfile.bond(_class).level)
		var k := MenuKit.hbox(6)
		k.add_child(Ui.icon(Assets.tex("ui/bond_%d.png" % l.bond), Vector2(24, 24)))
		var w := MenuKit.para("Opens at Bond %d. Now: %d. Every climb with %s brings it closer." % [l.bond, bond, MenuKit.hero(_class).name], 330, "text", Pal.PINK)
		w.size_flags_vertical = SIZE_SHRINK_CENTER
		k.add_child(w)
		_side.add_child(k)
	_pick.disabled = _fixed or not l.unlocked
	_pick.text = "The same for everybody" if _fixed else ("Set out like this" if l.unlocked else "Bond %d" % l.bond)

func _take() -> void:
	var l: Dictionary = _list[_at]
	if _fixed or not TtProfile.set_loadout(_class, l.id):
		Audio.sfx("ui_error")
		return
	close(l.id)
