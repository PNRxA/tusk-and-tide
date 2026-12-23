class_name PartyDialog
extends Modal
## Who else is in the party of a game on this computer, and a way to send somebody away: from the menu of a run on the same
## network. `rows` also fills the `OnlineDialog`.

var _list: VBoxContainer
var _key := ""

func _init() -> void:
	super()
	var t := Ui.label("Your party", "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	_list = MenuKit.vbox(2)
	_list.custom_minimum_size.x = 300
	body.add_child(_list)
	body.add_child(MenuKit.para("Seats of friends who are away stay theirs. Send somebody away to make room.", 300, "text", MenuKit.SOFT))
	var ok := Ui.button("Done", cancel, 70)
	ok.theme_type_variation = "Primary"
	ok.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.add_child(ok)
	set_meta("first_focus", ok)

func _process(_delta: float) -> void:
	var key := key_of([])
	if key != _key:
		_key = key
		fill(_list, [])
		frame.reset_size()

## Everybody in the room but me: {id, name, class, connected, ...}.
static func others() -> Array:
	var all: Array = Game.lobby.get("players", []) if not Game.lobby.is_empty() else Game.view.get("players", [])
	var me := Client.player_id() if Game.view.is_empty() else Game.my_id()
	return all.filter(func(p: Dictionary) -> bool: return int(p.id) != me)

## Changes when the rows have to be made anew.
static func key_of(guests: Array) -> String:
	return JSON.stringify([others().map(func(p: Dictionary) -> Array: return [p.id, p.name, p["class"], p.connected]), guests.map(func(g: Dictionary) -> Array: return [g.id, g.get("player", 0)])])

## One line each: the party, then whoever is at the door. `guests` as in `online_host()`.
static func fill(list: Control, guests: Array) -> void:
	MenuKit.clear(list)
	for p: Dictionary in others():
		var mine := guests.filter(func(g: Dictionary) -> bool: return int(g.get("player", 0)) == int(p.id))
		list.add_child(_row(p, mine[0] if not mine.is_empty() else {}))
	for g: Dictionary in guests:
		if not others().any(func(p: Dictionary) -> bool: return int(p.id) == int(g.get("player", 0))):
			list.add_child(_row({}, g))
	refresh(list, guests)

## The pings, which change all the time.
static func refresh(list: Control, guests: Array) -> void:
	for l: Label in list.find_children("Way*", "Label", true, false):
		for g: Dictionary in guests:
			if str(g.id) == l.get_meta("guest"):
				l.text = Online.way(g)

static func _row(p: Dictionary, g: Dictionary) -> Control:
	var box := Ui.panel("panel_dark")
	var r := MenuKit.hbox(8)
	r.custom_minimum_size.y = 20
	r.mouse_filter = MOUSE_FILTER_STOP
	box.add_child(r)
	if not p.is_empty():
		var hd := MenuKit.head(p["class"], Vector2(16, 16))
		hd.size_flags_vertical = SIZE_SHRINK_CENTER
		hd.modulate.a = 1.0 if p.connected else 0.4
		r.add_child(hd)
	var n := Ui.label(str(p.get("name", "Somebody at the door")), "text", Pal.TEXT if p.get("connected", true) else Pal.DIM)
	n.clip_text = true
	n.custom_minimum_size.x = 120
	n.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(n)
	r.add_child(MenuKit.gap())
	var w := Ui.label("Away" if not p.get("connected", true) else "Same network" if g.is_empty() else "", "text", Pal.DIM if not p.get("connected", true) else MenuKit.SOFT)
	w.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(w)
	if not g.is_empty() and p.get("connected", true):
		w.name = "Way"
		w.set_meta("guest", str(g.id))
		Ui.tip(r, func() -> Array: return [{"title": "", "text": Online.way_help(g)}])
	if not p.is_empty() or not g.is_empty():
		var b := Ui.button("Remove", remove.bind(p if not p.is_empty() else {"guest": str(g.id)}), 60)
		b.size_flags_vertical = SIZE_SHRINK_CENTER
		r.add_child(b)
	return box

## May we send people away? Whoever's computer the game runs on.
static func may() -> bool:
	return Client.is_local() or Online.is_hosting()

## Whether another code would keep them out: not those who are here by the same network.
static func _has_code(p: Dictionary) -> bool:
	return Online.on_air() and (not p.has("id") or not p.get("connected", true) \
		or Online.host().get("guests", []).any(func(g: Dictionary) -> bool: return int(g.get("player", 0)) == int(p.id)))

static func remove(p: Dictionary) -> void:
	var id := int(p.get("id", 0))
	var m := RemoveDialog.new()
	m.build(str(p.get("name", "")), _has_code(p))
	Ui.open(m)
	var how: Variant = await m.closed
	if how == null:
		return
	# Whoever came by code is sent away as a guest. They may have come back in the meantime, as another one.
	for g: Dictionary in Online.host().get("guests", []):
		if int(g.get("player", 0)) == id if id > 0 else str(g.id) == str(p.get("guest", "")):
			Client.remove_online_guest(g.id, how == "keep_out")
			return
	if id > 0:
		if how == "keep_out":
			Client.new_online_code()
		Client.remove_player(id)
