extends RoomBase
## The act map: a long parchment to scroll, paths of dots, votes of the whole party.
## Also used as a read-only overlay from other rooms (meta "overlay").

const SHEET := Rect2(110, 30, 408, 326)
const STEP := 42
const COL := 48
const BOSS_ART := {"grandfather mud": "old_crocodile", "duchess phorus": "terror_bird", "the bramble king": "bramble_king", "leviathan": "leviathan",
	"the queen under ice": "mammoth_queen", "the kraken": "kraken", "the tyrant": "tyrant", "the volcano's heart": "volcano_heart",
	"dusk & dawn": "pterodactyl_twins_a", "the long night": "long_night", "the skeleton crew": "the_skeleton_crew_a", "the first morning": "the_first_morning"}
const KINDS := {
	"combat": ["Fight", "Gold, a card and sometimes a potion."], "elite": ["Elite", "A hard fight for a relic."],
	"event": ["Meeting", "Somebody, or something, is waiting there."], "shop": ["Shop", "The Last Dodo sells cards, relics and potions."],
	"rest": ["Campfire", "Heal, or improve a card."], "treasure": ["Treasure", "A chest with a relic."], "boss": ["Boss", ""],
}
## Where the party token was, so that it can walk on from there: [act, node]. Acts of later loops count on.
var _last: Array:
	get: return Game.map_token
	set(v): Game.map_token = v

var _clip: Control
var _sheet: Control
var _paths: Control
var _spots := {}
var _pos := {}
var _token: Control
var _marks: Control
var _legend: VBoxContainer
var _height := 0.0
var _scroll := 0.0
var _goal := 0.0
var _drag := false
var _t := 0.0
var _act := -1
var _hint: PanelContainer

func signature() -> String:
	return JSON.stringify([view.map, view.act, _overlay()])

func _overlay() -> bool:
	return has_meta("overlay") or room.get("t") != "map"

func _build() -> void:
	var back := MenuKit.bg("map" if Assets.has("bg/map.png") else "act%d" % view.act, 0.0 if Assets.has("bg/map.png") else 0.5)
	# Every region has its own paper, and its air.
	back.modulate = Regions.info(Regions.of(view)).paper
	add_child(back)
	if not _overlay():
		var air := Ambient.new()
		air.setup(Regions.of(view), 0.4)
		add_child(air)
	if not Assets.has("bg/map.png"):
		var paper := Panel.new()
		paper.add_theme_stylebox_override("panel", Ui.box("panel_parchment"))
		paper.position = SHEET.position
		paper.size = SHEET.size
		add_child(paper)
	_clip = Control.new()
	_clip.clip_contents = true
	_clip.position = SHEET.position + Vector2(6, 6)
	_clip.size = SHEET.size - Vector2(12, 12)
	_clip.gui_input.connect(_on_drag)
	add_child(_clip)
	_sheet = Control.new()
	_sheet.mouse_filter = MOUSE_FILTER_PASS
	_clip.add_child(_sheet)
	var side := Ui.panel("panel_dark")
	side.position = Vector2(522, 48)
	side.custom_minimum_size = Vector2(110, 0)
	add_child(side)
	_legend = MenuKit.vbox(3)
	side.add_child(_legend)
	_hint = chip(Vector2(314, 336))

func _refresh() -> void:
	if _act_of(view) != _act:
		_act = _act_of(view)
		_lay_out()
	_draw_legend()
	var m: Dictionary = view.map
	for id in _spots:
		_dress(id)
	_paths.queue_redraw()
	_place_votes()
	var at := int(m.at) if m.at != null else -1
	if _token == null:
		_token = _make_token()
		_sheet.add_child(_token)
	var from: int = _last[1] if _last[0] == _act else -1
	_token.position = _token_spot(from if from >= 0 and _pos.has(from) else at)
	if from != at:
		_walk(at)
	_last = [_act, at]
	_goal = _scroll_for(at)
	if absf(_scroll - _goal) > 400 or _overlay() or Fx.reduced:
		_scroll = _goal
	var text := "Where to?" if not i_am_done() else "You can still change your vote"
	# At the foot of an act the party stands where the note would be.
	_hint.set_meta("at", Vector2(420 if at < 0 else 314, 336))
	set_chip(_hint, text if not _overlay() else "", Pal.GOLD)

func _act_of(v: Dictionary) -> int:
	return int(v.act) + 4 * int(v.get("loop", 0))

func _rand(n: int) -> float:
	return fposmod(sin(float(n) * 78.233 + float(_act) * 12.9) * 43758.5453, 1.0)

func _lay_out() -> void:
	MenuKit.clear(_sheet)
	_spots.clear()
	_pos.clear()
	_token = null
	var top := 0
	for n in view.map.nodes:
		top = maxi(top, int(n.row))
	_height = maxf(top * STEP + 130.0, _clip.size.y)
	_sheet.size = Vector2(_clip.size.x, _height)
	_paths = Control.new()
	_paths.size = _sheet.size
	_paths.mouse_filter = MOUSE_FILTER_IGNORE
	_paths.draw.connect(_draw_paths)
	_sheet.add_child(_paths)
	for n in view.map.nodes:
		var id := int(n.id)
		var p := Vector2(_sheet.size.x / 2 + (int(n.col) - 3) * COL, _height - 40 - int(n.row) * STEP)
		if n.kind == "boss":
			p = Vector2(_sheet.size.x / 2, 42)
		else:
			p += Vector2((_rand(id) - 0.5) * 18, (_rand(id + 500) - 0.5) * 14)
		_pos[id] = p.round()
	for n in view.map.nodes:
		var s := _spot(n)
		_spots[int(n.id)] = s
		_sheet.add_child(s)
	_marks = Control.new()
	_marks.mouse_filter = MOUSE_FILTER_IGNORE
	_sheet.add_child(_marks)
	# Show the boss first, then come down to the party.
	_scroll = 0.0 if view.map.at == null and not _overlay() and not Fx.reduced else _scroll_for(int(view.map.at) if view.map.at != null else -1)

func _scroll_for(at: int) -> float:
	var y: float = _pos[at].y if _pos.has(at) else _height - 40.0
	return clampf(y - _clip.size.y * 0.72, 0, _height - _clip.size.y)

func _boss_art() -> Texture2D:
	var b := str(view.boss)
	var id: String = BOSS_ART.get(b.to_lower(), b)
	if not Assets.has("map/boss_%s.png" % id):
		for e: Dictionary in TtContent.all("enemies"):
			if e.tier == "Boss" and str(e.name).to_lower() == b.to_lower():
				id = e.id
	return Assets.tex("map/boss_%s.png" % id) if Assets.has("map/boss_%s.png" % id) else Assets.map_icon("boss")

func _spot(n: Dictionary) -> Button:
	var id := int(n.id)
	var boss: bool = n.kind == "boss"
	var s := 68.0 if boss else 24.0
	var b := Button.new()
	b.set_meta("silent", true)
	b.theme_type_variation = "Flat"
	b.size = Vector2(s, s)
	b.position = _pos[id] - b.size / 2
	b.pivot_offset = b.size / 2
	b.mouse_filter = MOUSE_FILTER_PASS
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	var ring := Ui.icon(Assets.tex("map/ring.png"), Vector2(s, s) if not boss else Vector2(72, 72))
	ring.position = (b.size - ring.size) / 2
	ring.name = "Ring"
	b.add_child(ring)
	var i := Ui.icon(_boss_art() if boss else Assets.map_icon(n.kind), Vector2(64, 64) if boss else Vector2(16, 16))
	i.position = (b.size - i.size) / 2
	i.name = "Icon"
	b.add_child(i)
	var done := Ui.icon(Assets.tex("map/done.png"))
	done.position = b.size / 2 - Vector2(2, 2)
	done.name = "Done"
	b.add_child(done)
	b.pressed.connect(_vote.bind(id))
	b.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_RIGHT:
			Client.ping_node(id)
			accept_event())
	var on := func(yes: bool) -> void:
		if yes and _open(id):
			Audio.sfx("ui_hover")
		b.scale = Vector2(1.5, 1.5) if yes and not boss and not Fx.reduced else Vector2.ONE
		b.z_index = 2 if yes else 0
	b.mouse_entered.connect(on.bind(true))
	b.mouse_exited.connect(on.bind(false))
	b.focus_entered.connect(on.bind(true))
	b.focus_exited.connect(on.bind(false))
	Ui.tip(b, func() -> Array:
		var k: Array = KINDS[n.kind]
		if boss:
			return [{"title": view.boss, "text": "The boss of %s." % view.act_name, "color": Pal.RED_LIGHT}]
		var out := [{"title": k[0], "text": k[1]}]
		if view.players.size() > 1 and not _overlay():
			out[0].text += " Right-click to point it out."
		return out)
	return b

func _open(id: int) -> bool:
	return not _overlay() and id in view.map.options

func _dress(id: int) -> void:
	var b: Button = _spots[id]
	var seen: bool = id in view.map.visited
	var open := _open(id)
	b.get_node("Ring").visible = open
	b.get_node("Done").visible = seen and id != view.map.at
	var past := false
	if not open and not seen and view.map.at != null:
		past = _pos[id].y >= _pos[int(view.map.at)].y - 8
	b.get_node("Icon").modulate = Color(1, 1, 1, 0.25) if past else (Color(1.0, 0.82, 0.6, 0.5) if seen else (Color.WHITE if open or _overlay() else Color(0.8, 0.76, 0.78, 0.85)))
	b.focus_mode = FOCUS_ALL if open else FOCUS_NONE
	b.mouse_default_cursor_shape = CURSOR_POINTING_HAND if open else CURSOR_ARROW

func _draw_paths() -> void:
	var visited: Array = view.map.visited
	for n in view.map.nodes:
		for to in n.next:
			var a: Vector2 = _pos[int(n.id)]
			var b: Vector2 = _pos[int(to)]
			var k := visited.find(int(n.id))
			var walked: bool = k >= 0 and k + 1 < visited.size() and int(visited[k + 1]) == int(to)
			var open: bool = _open(int(to)) and int(n.id) == (int(view.map.at) if view.map.at != null else -1)
			var tex := Assets.tex("map/dot_done.png" if walked else ("map/dot_open.png" if open else "map/dot.png"))
			var dir := (b - a).normalized()
			var trim_b := 34.0 if b.y < 60 and _spots[int(to)].size.x > 40 else 13.0
			var length := a.distance_to(b) - 13.0 - trim_b
			var steps := maxi(1, int(length / 8.0))
			var bend := dir.orthogonal() * (_rand(int(n.id) * 31 + int(to)) - 0.5) * 9.0
			for i in steps + 1:
				var t := float(i) / steps
				var p := a + dir * (13.0 + length * t) + bend * sin(t * PI)
				if open and not Fx.reduced:
					p.y -= maxf(0.0, sin(_t * 5.0 - i * 0.9)) * 1.6
				_paths.draw_texture(tex, (p - tex.get_size() / 2).round(), Color(1, 1, 1, (1.0 if walked or open else 0.55) * _edge(p.y)))

	# Plates under the stops: dark where the party has been, glowing where it can go next.
	for id: int in _spots:
		if _spots[id].size.x > 40:
			continue
		var at: Vector2 = _pos[id] + Vector2(0.5, 0.5)
		var a := _edge(at.y)
		if id in visited:
			_paths.draw_circle(at, 12.0, Color(Color("4a2a2c"), 0.85 * a))
			_paths.draw_circle(at, 10.0, Color(Color("8a5a3c"), 0.9 * a))
		elif _open(id):
			var beat := 0.0 if Fx.reduced else 0.5 + 0.5 * sin(_t * 5.0)
			_paths.draw_circle(at, 15.0 + roundf(beat * 4.0), Color(Pal.GOLD, (0.5 - 0.3 * beat) * a))
			_paths.draw_circle(at, 13.0, Color(Pal.EMBER, a))
			_paths.draw_circle(at, 11.0, Color(Color("fff3c9"), a))

func _process(delta: float) -> void:
	if _sheet == null or view.is_empty():
		return
	_t += delta
	if not _drag:
		_scroll = lerpf(_scroll, _goal, 1.0 - exp(-delta * (3.0 if _t < 2.0 else 9.0)))
	if roundf(-_scroll) != _sheet.position.y or not _overlay():
		_paths.queue_redraw()
	_sheet.position.y = roundf(-_scroll)
	for id: int in _spots:
		_spots[id].modulate.a = _edge(_pos[id].y) if _spots[id].size.x < 40 else 1.0
	if not _overlay():
		for id in view.map.options:
			var b: Button = _spots[int(id)]
			if not Fx.reduced and b.z_index == 0 and b.size.x < 40:
				b.scale = Vector2.ONE * (1.1 + 0.15 * sin(_t * 5.0))

## Things fade out towards the ends of the visible part.
func _edge(y: float) -> float:
	var at := y - _scroll
	return clampf(minf(at - 8.0, _clip.size.y - 4.0 - at) / 26.0, 0.0, 1.0)

func _on_drag(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		match e.button_index:
			MOUSE_BUTTON_WHEEL_UP: _roll(-46)
			MOUSE_BUTTON_WHEEL_DOWN: _roll(46)
			MOUSE_BUTTON_LEFT: _drag = e.pressed
	elif e is InputEventMouseMotion and _drag:
		_scroll = clampf(_scroll - e.relative.y, 0, _height - _clip.size.y)
		_goal = _scroll

func _roll(by: float) -> void:
	_goal = clampf(_goal + by, 0, _height - _clip.size.y)
	_t = maxf(_t, 2.0)

# ------------------------------------------------------------------ votes

func _vote(id: int) -> void:
	if not _open(id):
		return
	Audio.sfx("vote")
	Client.vote_node(id)

func _place_votes() -> void:
	MenuKit.clear(_marks)
	if _overlay():
		return
	var per := {}
	for v in view.map.votes:
		var at := int(v[1])
		if not _pos.has(at):
			continue
		var n: int = per.get(at, 0)
		per[at] = n + 1
		var i := seat(int(v[0]))
		var t := Ui.icon(Assets.tex("ui/vote_%d.png" % (i % 4 + 1)))
		var spot: Vector2 = _pos[at] + Vector2(10 + n * 9, -20 - (n % 2) * 3)
		t.position = spot.round()
		_marks.add_child(t)
		if not Fx.reduced:
			t.position.y -= 10
			t.create_tween().tween_property(t, "position:y", spot.round().y, 0.2).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_BOUNCE)

func _make_token() -> Control:
	var c := Control.new()
	c.mouse_filter = MOUSE_FILTER_IGNORE
	c.z_index = 1
	var n: int = view.players.size()
	for i in n:
		var p: Dictionary = view.players[i]
		var h := MenuKit.head(p["class"])
		h.position = Vector2((i - (n - 1) / 2.0) * 11 - 8, -8 + (i % 2) * 3).round()
		c.add_child(h)
	return c

func _token_spot(at: int) -> Vector2:
	if not _pos.has(at):
		return Vector2(_sheet.size.x / 2, _height - 12)
	return _pos[at] + Vector2(0, -14)

func _walk(to: int) -> void:
	var t := _token.create_tween()
	var a := _token.position
	var b := _token_spot(to)
	if Fx.reduced:
		_token.position = b
		return
	Audio.sfx("map_move")
	t.tween_method(func(k: float) -> void: _token.position = (a.lerp(b, k) - Vector2(0, absf(sin(k * PI * 3.0)) * 5.0)).round(), 0.0, 1.0, 0.6)

## The party walks to its next stop before the curtain falls.
func leave() -> void:
	var m: Dictionary = Game.view.get("map", {})
	if m.get("at") == null or _act_of(Game.view) != _act or not _pos.has(int(m.at)):
		return
	var at := int(m.at)
	if at == _last[1]:
		return
	_last = [_act, at]
	_walk(at)
	Fx.burst(_sheet, _pos[at], [Pal.WHITE, Pal.GOLD, Pal.EMBER], {"count": 10, "speed": 50.0})
	await get_tree().create_timer(0.62 if not Fx.reduced else 0.1).timeout

func show_ping(player: int, node: int) -> void:
	if not _pos.has(node):
		return
	Audio.sfx("ping")
	var c: Color = Pal.PLAYER[seat(player) % 4]
	var l := MenuKit.centered(_sheet, Game.player(player).get("name", ""), _pos[node] + Vector2(0, 14), "text", c, 3)
	var p := Ui.icon(Assets.tex("ui/ping.png"))
	p.modulate = c
	p.position = _pos[node] - p.size / 2
	p.pivot_offset = p.size / 2
	_sheet.add_child(p)
	var t := p.create_tween().set_loops(3)
	t.tween_property(p, "scale", Vector2(2, 2), 0.3).from(Vector2.ONE)
	t.parallel().tween_property(p, "modulate:a", 0.0, 0.3).from(1.0)
	if _pos[node].y < _scroll or _pos[node].y > _scroll + _clip.size.y:
		_goal = _scroll_for(node)
	await get_tree().create_timer(1.6).timeout
	if is_instance_valid(l):
		l.queue_free()
		p.queue_free()

# ------------------------------------------------------------------ side panel

func _draw_legend() -> void:
	MenuKit.clear(_legend)
	var loop := int(view.get("loop", 0))
	_legend.add_child(Ui.label("Act %d" % view.act, "title", Pal.GOLD))
	if loop > 0:
		var r := MenuKit.hbox(5)
		r.add_child(Ui.icon(Assets.tex("ui/endless.png")))
		r.add_child(Ui.label("Loop %d" % loop, "text", Pal.PURPLE))
		_legend.add_child(r)
	_legend.add_child(MenuKit.para(view.act_name, 94))
	_legend.add_child(Ui.icon(Assets.tex("ui/divider.png"), Vector2(94, 7)))
	for k: String in ["combat", "elite", "event", "shop", "rest", "treasure"]:
		var r := MenuKit.hbox(5)
		r.add_child(Ui.icon(Assets.map_icon(k)))
		r.add_child(Ui.label(KINDS[k][0]))
		_legend.add_child(r)
	var tw: Array = view.get("twists", [])
	if not tw.is_empty():
		_legend.add_child(Ui.icon(Assets.tex("ui/divider.png"), Vector2(94, 7)))
		_legend.add_child(Ui.label({"Daily": "Today's twists", "Weekly": "This week"}.get(view.get("mode"), "Rules"), "text", Pal.TEAL))
		if tw.size() > 3:
			_legend.add_child(RuleStrip.make(tw, 96, 15))
			return
		for t: Dictionary in tw:
			var l := MenuKit.hbox(4)
			l.mouse_filter = MOUSE_FILTER_STOP
			var ic := Ui.icon(Assets.modifier(str(t.get("id", "")), t.get("toll", false)), Vector2(16, 16))
			l.add_child(ic)
			var n := Ui.label(t.name)
			n.clip_text = true
			n.custom_minimum_size.x = 76
			l.add_child(n)
			Ui.tip(l, func() -> Array: return [RuleStrip.section(t)])
			_legend.add_child(l)
