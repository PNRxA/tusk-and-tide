extends RoomBase
## Between two loops of an Endless climb: another mountain, and somebody at the gate who wants something for it.
## The party votes for one of three tolls, or to rest here, which ends the climb as a victory if everybody wants it.

const CARD := Vector2(158, 128)
var _row: HBoxContainer
var _rest: Button
var _hint: PanelContainer
## A lone vote settles it, so it is sent once, until the server says no or the line was cut.
var _picked := false

func _ready() -> void:
	Client.error.connect(func(_c: String, _m: String) -> void: _picked = false)
	Client.connected.connect(func(_id: int, _resumed: bool) -> void: _picked = false)

func _build() -> void:
	var bg := MenuKit.bg("loop" if Assets.has("bg/loop.png") else "title", 0.45)
	add_child(bg)
	add_child(MenuKit.motes("motes", 26))
	MenuKit.centered(self, "There is another mountain", Vector2(345 if view.players.size() > 1 else 320, 48), "huge", Pal.GOLD, 6, 560)
	MenuKit.centered(self, "Loop %d is steeper, and it does not come free. Pay one toll, for as long as you climb." % int(room.next), Vector2(345 if view.players.size() > 1 else 320, 84), "text", Pal.TEXT, 3, 520)
	_row = MenuKit.hbox(8)
	_row.position = Vector2(100 if view.players.size() > 1 else 75, 104)
	_row.size = Vector2(490, CARD.y)
	add_child(_row)
	_rest = MenuKit.plaque(Vector2(490, 50), _stay)
	_rest.position = Vector2(_row.position.x, 240)
	add_child(_rest)
	var paid: Array = view.get("twists", []).filter(func(t: Dictionary) -> bool: return t.get("toll", false))
	if not paid.is_empty():
		var h := MenuKit.hbox(6)
		h.add_child(Ui.label("Paid so far", "text", MenuKit.SOFT, 2))
		h.add_child(RuleStrip.make(paid, 240, 12))
		h.position = Vector2(_row.position.x, 297)
		add_child(h)
	_hint = chip(Vector2(320, 316))
	Audio.sfx("toll")

func signature() -> String:
	return JSON.stringify([room, view.players.map(func(p: Dictionary) -> Array: return [p.name, p.connected])])

func _mine() -> int:
	for v in room.votes:
		if Game.is_me(int(v[0])):
			return int(v[1])
	return -1

func _resting() -> bool:
	return room.rest.any(func(id: Variant) -> bool: return Game.is_me(int(id)))

func busy(p: Dictionary) -> bool:
	return p.connected and not room.rest.any(func(id: Variant) -> bool: return int(id) == int(p.id)) and not room.votes.any(func(v: Array) -> bool: return int(v[0]) == int(p.id))

func _refresh() -> void:
	var at := get_viewport().gui_get_focus_owner() if is_inside_tree() else null
	var had := at.get_index() if at and at.get_parent() == _row else -1
	MenuKit.clear(_row)
	for i in room.options.size():
		_row.add_child(_toll(i, room.options[i]))
	_draw_rest()
	set_meta("first_focus", _row.get_child(0) if _row.get_child_count() > 0 else _rest)
	if had >= 0 and had < _row.get_child_count():
		_row.get_child(had).grab_focus()
	var some: int = room.rest.size()
	var on: int = room.votes.size()
	var text := ""
	if view.players.size() > 1:
		if some > 0 and on > 0:
			text = "Not everybody wants to rest, so the climb goes on"
		elif _mine() >= 0 or _resting():
			text = "You can still change your mind"
	set_chip(_hint, text, MenuKit.SOFT)

func _toll(i: int, t: Dictionary) -> Button:
	var b := MenuKit.plaque(CARD, func() -> void:
		# What is lit is what the server knows.
		for k in _row.get_child_count():
			(_row.get_child(k) as Button).set_pressed_no_signal(_mine() == k)
		if _picked:
			return
		Audio.sfx("vote")
		if view.players.size() == 1:
			_picked = true
		Client.vote_toll(i))
	b.add_theme_stylebox_override("pressed", MenuKit.hot())
	b.add_theme_stylebox_override("hover_pressed", MenuKit.hot())
	b.set_pressed_no_signal(_mine() == i)
	var v := MenuKit.vbox(3)
	v.set_anchors_preset(PRESET_FULL_RECT)
	v.offset_left = 10
	v.offset_right = -10
	v.offset_top = 9
	v.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(v)
	var ic := Ui.icon(Assets.modifier(str(t.id), true), Vector2(32, 32))
	ic.size_flags_horizontal = SIZE_SHRINK_CENTER
	v.add_child(ic)
	var n := MenuKit.para(t.name, CARD.x - 20, "title", Pal.GOLD)
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(n)
	var x := MenuKit.para(t.text, CARD.x - 20)
	x.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(x)
	b.add_child(_voters(room.votes.filter(func(e: Array) -> bool: return int(e[1]) == i).map(func(e: Array) -> int: return int(e[0])), Vector2(CARD.x / 2, CARD.y - 18)))
	return b

func _voters(ids: Array, at: Vector2) -> Control:
	var c := Control.new()
	c.mouse_filter = MOUSE_FILTER_IGNORE
	if view.players.size() < 2:
		return c
	for k in ids.size():
		var i := seat(ids[k])
		var h := MenuKit.head(view.players[i]["class"])
		h.position = at + Vector2((k - (ids.size() - 1) / 2.0) * 18 - 8, 0).round()
		c.add_child(h)
		var d := Ui.icon(Assets.tex("ui/vote_%d.png" % (i % 4 + 1)))
		d.position = h.position + Vector2(9, -7)
		c.add_child(d)
	return c

func _draw_rest() -> void:
	MenuKit.clear(_rest)
	_rest.add_theme_stylebox_override("pressed", MenuKit.hot())
	_rest.add_theme_stylebox_override("hover_pressed", MenuKit.hot())
	_rest.set_pressed_no_signal(_resting())
	var h := MenuKit.hbox(10)
	h.set_anchors_preset(PRESET_FULL_RECT)
	h.offset_left = 12
	h.mouse_filter = MOUSE_FILTER_IGNORE
	_rest.add_child(h)
	var i := Ui.icon(Assets.tex("ui/rest_here.png"), Vector2(32, 32))
	i.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(i)
	var v := MenuKit.vbox(0)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.mouse_filter = MOUSE_FILTER_IGNORE
	v.add_child(Ui.label("Rest here", "title", Pal.TEAL))
	v.add_child(Ui.label("End the climb, and call it a victory." + (" Only if all of you want to." if view.players.size() > 1 else ""), "text", Pal.TEXT))
	h.add_child(v)
	_rest.add_child(_voters(room.rest.map(func(id: Variant) -> int: return int(id)), Vector2(446, 17)))

func _stay() -> void:
	_rest.set_pressed_no_signal(_resting())
	if _picked or _resting():
		return
	if view.players.size() == 1 and not await Ui.confirm("Rest here?", "The climb ends as a victory. Loop %d stays unclimbed." % int(room.next), "Rest", "Not yet"):
		return
	if not is_inside_tree():
		return
	_picked = view.players.size() == 1
	Audio.sfx("vote")
	Client.vote_rest()
