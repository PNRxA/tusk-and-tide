class_name CouncilTable
extends Control
## The party round the table: who has chosen, and once everybody has, who chose what. Lies between story and options.

const HIGH := 24
var reveal_next := false
var _host: RoomBase
var _w := 0.0
var _row: HBoxContainer
var _labels := []
var _state := ""
var _shown := false
var _pause := 0.0

static func make(host: RoomBase, width: float) -> CouncilTable:
	var t := CouncilTable.new()
	t._host = host
	t._w = width
	t.size = Vector2(width, HIGH)
	t.mouse_filter = MOUSE_FILTER_IGNORE
	t._row = MenuKit.hbox(6)
	t._row.size = Vector2(width, HIGH)
	t._row.mouse_filter = MOUSE_FILTER_IGNORE
	t.add_child(t._row)
	return t

func update_view(view: Dictionary) -> void:
	var c: Dictionary = view.room.council
	if not view.room.options.is_empty():
		_labels = view.room.options.map(func(o: Dictionary) -> String: return o.label)
	elif _labels.is_empty():
		_labels = Game.content("events", view.room.id).get("options", [])
	if view.room.done and not c.reveal.is_empty():
		if not _shown:
			_shown = true
			_reveal(view, c)
		return
	var s := JSON.stringify([c.voted, view.players.map(func(p: Dictionary) -> Array: return [p.name, p.connected])])
	if s == _state:
		return
	_state = s
	_ask(view, c)

## How long the reveal takes from now; asked once.
func pause() -> float:
	var t := _pause
	_pause = 0.0
	return t

func _ask(view: Dictionary, c: Dictionary) -> void:
	MenuKit.clear(_row)
	var secret: bool = c.kind == "secret"
	var i := Ui.icon(Assets.tex("ui/secret.png" if secret else "ui/council.png"))
	i.size_flags_vertical = SIZE_SHRINK_CENTER
	_row.add_child(i)
	var l := Ui.label("Everybody chooses in secret" if secret else "Decide together: most votes win", "text", Pal.GOLD, 3)
	l.mouse_filter = MOUSE_FILTER_STOP
	Ui.tip(l, func() -> Array: return [{"title": "A secret council" if secret else "A council", "text":
		"Nobody sees what you pick until all have picked. What happens depends on all of it together." if secret else "What most of you want happens to everybody. A tie is settled by lot, and whoever is outvoted gets a small consolation.", "icon": i.texture}])
	_row.add_child(l)
	_row.add_child(MenuKit.gap())
	for k in view.players.size():
		var p: Dictionary = view.players[k]
		var has: bool = c.voted.any(func(id: Variant) -> bool: return int(id) == int(p.id))
		_row.add_child(_seat(p, k, "ui/ready.png" if has else "", "%s has chosen." % p.name if has else ("%s is away." if not p.connected else "%s is still thinking.") % p.name, has))

func _seat(p: Dictionary, k: int, mark: String, tip: String, lit: bool) -> Control:
	var b := Ui.panel("panel_dark")
	b.custom_minimum_size = Vector2(26, HIGH)
	Ui.tip(b, func() -> Array: return [{"title": "", "text": tip, "color": Pal.PLAYER[k % 4]}])
	var hold := Control.new()
	hold.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(hold)
	var f := MenuKit.head(p["class"])
	f.position = Vector2(-1, -2)
	f.modulate = Color.WHITE if lit else Color(0.45, 0.42, 0.6)
	hold.add_child(f)
	if mark != "":
		var m := Ui.icon(Assets.tex(mark))
		m.position = Vector2(9, 6)
		hold.add_child(m)
	return b

## Everybody's choice, one after the other, then what came of it.
func _reveal(view: Dictionary, c: Dictionary) -> void:
	MenuKit.clear(_row)
	var play := reveal_next and not Fx.reduced
	reveal_next = false
	_row.queue_free()
	var by := {}
	for r: Array in c.reveal:
		by.get_or_add(int(r[1]), []).append(int(r[0]))
	var picks := by.keys()
	picks.sort_custom(func(a: int, b: int) -> bool: return by[a].size() > by[b].size() if by[a].size() != by[b].size() else a < b)
	var high := 27
	var n := 0
	var said := 0.0
	for o: int in picks:
		var won: bool = c.winner != null and int(c.winner) == o
		var plate := Ui.panel("panel_dark")
		plate.position = Vector2(0, n * (high + 2))
		plate.custom_minimum_size = Vector2(_w, high)
		plate.size = plate.custom_minimum_size
		plate.mouse_filter = MOUSE_FILTER_IGNORE
		add_child(plate)
		var h := MenuKit.hbox(8)
		h.mouse_filter = MOUSE_FILTER_IGNORE
		plate.add_child(h)
		var l := Ui.label(Ui.plain(str(_labels[o])) if o < _labels.size() else "Choice %d" % (o + 1), "text", Pal.GOLD if won and not play else Pal.TEXT)
		l.size_flags_vertical = SIZE_SHRINK_CENTER
		h.add_child(l)
		if won:
			var w := Ui.label("It is decided", "text", Pal.TEAL)
			w.size_flags_vertical = SIZE_SHRINK_CENTER
			h.add_child(w)
			if play:
				w.modulate.a = 0.0
				w.create_tween().tween_property(w, "modulate:a", 1.0, 0.2).set_delay(0.6 + c.reveal.size() * 0.32)
		h.add_child(MenuKit.gap())
		for id: int in by[o]:
			var k := _host.seat(id)
			var one := MenuKit.hbox(3)
			one.mouse_filter = MOUSE_FILTER_IGNORE
			one.add_child(MenuKit.head(view.players[k]["class"]))
			if by[o].size() < 3:
				var who := Ui.label("You" if Game.is_me(id) else str(view.players[k].name), "text", Pal.PLAYER[k % 4])
				who.clip_text = true
				who.custom_minimum_size.x = minf(74, Ui.font("text").get_string_size(who.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x + 2)
				one.add_child(who)
			h.add_child(one)
			if play:
				one.modulate.a = 0.0
				var t := one.create_tween()
				t.tween_interval(0.35 + said * 0.32)
				t.tween_callback(func() -> void:
					Audio.sfx("council_vote")
					if one.is_inside_tree():
						Fx.burst(_host, one.get_global_rect().get_center(), [Pal.PLAYER[k % 4], Pal.WHITE], {"count": 7, "speed": 36.0}))
				t.tween_property(one, "modulate:a", 1.0, 0.1)
				said += 1.0
		if c.winner != null:
			var settle := func() -> void:
				if won:
					plate.add_theme_stylebox_override("panel", MenuKit.hot())
					l.add_theme_color_override("font_color", Pal.GOLD)
				else:
					plate.modulate = Color(0.62, 0.6, 0.75)
			if play:
				create_tween().tween_callback(settle).set_delay(0.6 + c.reveal.size() * 0.32)
			else:
				settle.call()
		n += 1
	var last := create_tween()
	last.tween_interval(0.6 + said * 0.32)
	if play:
		_pause = 0.8 + said * 0.32
	last.tween_callback(func() -> void: Audio.sfx("council_reveal"))
