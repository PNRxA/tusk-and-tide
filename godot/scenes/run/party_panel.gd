class_name PartyPanel
extends VBoxContainer
## Team-mates: class, name, HP, whether they are ready or away. Click one to see their deck and relics.

var _rows := {}

func _ready() -> void:
	position = Vector2(4, 46)
	add_theme_constant_override("separation", 1)
	mouse_filter = MOUSE_FILTER_IGNORE

func update_view(view: Dictionary) -> void:
	var seen := {}
	for i in view.players.size():
		var p: Dictionary = view.players[i]
		if p.id == view.me.id:
			continue
		seen[p.id] = true
		if not _rows.has(p.id):
			_rows[p.id] = _make(p, i)
			add_child(_rows[p.id])
		_fill(_rows[p.id], p, view)
	for id: int in _rows.keys():
		if not seen.has(id):
			_rows[id].queue_free()
			_rows.erase(id)

func _make(p: Dictionary, seat: int) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(88, 22)
	c.mouse_default_cursor_shape = CURSOR_POINTING_HAND
	var bg := ColorRect.new()
	bg.color = Color(Pal.INK, 0.7)
	bg.size = Vector2(88, 22)
	bg.mouse_filter = MOUSE_FILTER_IGNORE
	c.add_child(bg)
	var edge := ColorRect.new()
	edge.color = Pal.PLAYER[seat % 4]
	edge.size = Vector2(2, 22)
	edge.mouse_filter = MOUSE_FILTER_IGNORE
	c.add_child(edge)
	var head := Ui.icon(Assets.tex("ui/head_%s.png" % str(p.class).to_lower()), Vector2(16, 16))
	head.position = Vector2(4, 3)
	c.add_child(head)
	var name_ := Ui.label(p.name, "small", Pal.TEXT)
	name_.position = Vector2(22, 1)
	name_.size = Vector2(52, 9)
	name_.clip_text = true
	c.add_child(name_)
	var bar := HpBar.make(52)
	bar.position = Vector2(22, 10)
	c.add_child(bar)
	var mark := Ui.icon(Assets.tex("ui/ready.png"))
	mark.position = Vector2(75, 5)
	c.add_child(mark)
	c.set_meta("bar", bar)
	c.set_meta("mark", mark)
	c.set_meta("head", head)
	c.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			inspect(p.id))
	Ui.tip(c, _help.bind(p.id))
	return c

func _fill(c: Control, p: Dictionary, view: Dictionary) -> void:
	var hp: int = p.hp
	var top: int = p.max_hp
	if view.room.t == "combat":
		for a: Dictionary in view.room.combat.allies:
			if a.get("player") == p.id:
				hp = a.hp
				top = a.max_hp
	c.get_meta("bar").put(hp, top, 0)
	var mark: TextureRect = c.get_meta("mark")
	mark.visible = p.ready or not p.connected
	mark.texture = Assets.tex("ui/ready.png" if p.connected else "ui/disconnected.png")
	c.get_meta("head").modulate = Color.WHITE if p.connected and hp > 0 else Color(0.5, 0.48, 0.55)

func _help(id: int) -> Array:
	var p := Game.player(id)
	if p.is_empty():
		return []
	var text := "%d gold, %d cards, %d relics." % [p.gold, p.deck_size, p.relics.size()]
	if Game.view.room.t == "combat":
		for a: Dictionary in Game.view.room.combat.allies:
			if a.get("player") == id and a.alive:
				text += " In hand: %d. Energy: %d." % [a.hand_size, a.energy]
	if str(p.get("title", "")) not in ["", "<null>"]:
		text = "%s, %s. " % [MenuKit.hero(p["class"]).name, p.title] + text
	if not p.connected:
		text += " Disconnected; their seat is kept."
	return [{"title": p.name, "text": text + " Click for details."}]

static func inspect(id: int) -> void:
	var p := Game.player(id)
	if p.is_empty():
		return
	Audio.sfx("ui_click")
	var g := CardGrid.new()
	g.build("%s's Deck" % p.name, p.deck)
	var flow := HFlowContainer.new()
	flow.custom_minimum_size.x = 300
	flow.add_theme_constant_override("h_separation", 4)
	for r: Dictionary in p.relics:
		flow.add_child(RelicIcon.make(r))
	for q: Variant in p.potions:
		if q != null:
			var v := Game.thing("potions", q)
			if not v.is_empty():
				flow.add_child(PotionIcon.make(v))
	g.body.add_child(flow)
	g.body.move_child(flow, 1)
	Ui.open(g)

## Middle of a team-mate's row, for speech bubbles.
func bubble_at(id: int) -> Vector2:
	return _rows[id].global_position + Vector2(100, 14) if _rows.has(id) else Vector2.INF
