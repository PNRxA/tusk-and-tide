extends Control
## The screen during a run: bars and pop-ups around the current room. Every update from the server goes
## through a queue, so a room finishes animating one before it sees the next.

const MUSIC := {"map": "map", "shop": "shop", "rest": "shop_rest", "event": "event", "treasure": "treasure", "toll": "endless"}
## How far the background sound steps back, in dB: a fight is loud enough.
const AIR_FIGHT := -6.0

var room: Control
var room_type := ""
## Where the room is: after a lost connection the next view may be of another room of the same kind.
var _room_at := []
var _room_layer: Control
var _bar: TopBar
var _party: PartyPanel
var _chat: ChatBox
var _queue := []
var _pumping := false
## Between two rooms: the old one hears nothing more, the new one everything in order.
var _swapping := false
var _choice: Modal
var _choice_key := ""

func _ready() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	_room_layer = Control.new()
	_room_layer.set_anchors_preset(PRESET_FULL_RECT)
	_room_layer.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_room_layer)
	var hud := CanvasLayer.new()
	hud.layer = 10
	add_child(hud)
	_bar = TopBar.new()
	hud.add_child(_bar)
	_party = PartyPanel.new()
	hud.add_child(_party)
	_chat = ChatBox.new()
	hud.add_child(_chat)
	_bar.map_pressed.connect(show_map)
	_bar.deck_pressed.connect(show_deck)
	_bar.menu_pressed.connect(show_menu)
	_bar.chat_pressed.connect(func() -> void: _chat.open())
	_bar.emote_pressed.connect(func() -> void: _chat.toggle_wheel())
	_bar.potion_chosen.connect(_potion_menu)
	var c := Game.client
	c.chat.connect(_chat.add_line)
	c.emote.connect(_on_emote)
	c.ping.connect(_on_ping)
	c.presence.connect(_on_presence)
	c.turn_timer.connect(_on_timer)
	c.error.connect(_on_error)
	c.connected.connect(_on_connected)
	Game.updated.connect(_on_update)
	if not Game.view.is_empty():
		_on_update([], Game.view)

func _exit_tree() -> void:
	Ui.close_all()
	Audio.air("", 0.0, 0.5)

# ------------------------------------------------------------------ updates

func _on_update(events: Array, view: Dictionary) -> void:
	var now := room is CombatScreen and not _swapping
	_queue.append([events, view])
	if now:
		room.backlog = _queue.size() - 1
		room.peek(events, view)
	if not _pumping:
		_pump()

func _pump() -> void:
	_pumping = true
	while not _queue.is_empty() and is_inside_tree():
		var events: Array = _queue[0][0]
		var view: Dictionary = _queue[0][1]
		if room is CombatScreen:
			room.backlog = _queue.size() - 1
		var kind: String = view.room.t
		# Two fights in a row are still two rooms.
		var changed := kind != room_type or events.any(func(e: Dictionary) -> bool: return e.e == "combat_started") or _where(view) != _room_at
		var leaving := changed and room is CombatScreen
		if leaving:
			await room.play(events, view)
		if changed:
			var new_act := events.any(func(e: Dictionary) -> bool: return e.e == "act_started") or (kind == "map" and room_type == "event" and int(view.floor) == 0)
			_swapping = true
			await _swap(view, new_act)
		if not is_inside_tree():
			return
		_react(events)
		if room is CombatScreen:
			if changed:
				_catch_up()
			_swapping = false
			await room.play(events, view)
		else:
			_swapping = false
			if room.has_method("on_events"):
				room.on_events(events)
			if room.has_method("update_view"):
				room.update_view(view)
		if not is_inside_tree():
			return
		_bar.update_view(view)
		_party.update_view(view)
		_queue.pop_front()
		# Again if need be: after a slow frame a timer ends too soon.
		while _queue.is_empty() and view.me.get("choice") != null and room.has_method("hold") and room.hold() > 0.0:
			await get_tree().create_timer(room.hold()).timeout
			if not is_inside_tree():
				return
		if _queue.is_empty():
			_show_choice(view.me.get("choice"))
	_pumping = false

func _where(view: Dictionary) -> Array:
	var kind: String = view.room.t
	return [] if kind in ["combat", "map", "over"] else [kind, int(view.floor), str(view.room.get("id", ""))]

## A new fight has seen nothing of what came on the way into it. In order and once each: a peek must never go back in time.
func _catch_up() -> void:
	for i in _queue.size():
		var q: Array = _queue[i]
		if i > 0 and q[0].any(func(e: Dictionary) -> bool: return e.e == "combat_started"):
			return	# the fight after this one
		room.peek(q[0], q[1])
		if q[1].room.t != "combat":
			return

func _swap(view: Dictionary, new_act := false) -> void:
	var kind: String = view.room.t
	var first := room == null
	if not first:
		if room.has_method("leave"):
			await room.leave()
		await Router.cover()
		if not is_inside_tree():
			return
		room.queue_free()
		_room_layer.remove_child(room)
		room = null
		if new_act:
			await ActCard.show_for(self, view)
			if not is_inside_tree():
				return
	Ui.close_all()
	room_type = kind
	_room_at = _where(view)
	# The last screen shows everything itself.
	_bar.visible = kind != "over"
	_party.visible = kind != "over"
	room = _make_room(kind)
	_room_layer.add_child(room)
	if room is CombatScreen:
		room.relic_fired.connect(func(player: int, id: String) -> void:
			if Game.is_me(player): _bar.relic_fired(id))
	if room.has_method("update_view"):
		room.update_view(view)
	_bar.update_view(view)
	_party.update_view(view)
	_music(view)
	if not first:
		if room is CombatScreen:
			await Router.uncover()
		else:
			Router.uncover()

func _make_room(kind: String) -> Control:
	var path := "res://scenes/run/combat/combat.tscn" if kind == "combat" else "res://scenes/run/rooms/%s.tscn" % kind
	if ResourceLoader.exists(path):
		return load(path).instantiate()
	var c := Control.new()
	c.set_anchors_preset(PRESET_FULL_RECT)
	var l := Ui.label("%s\n(not built yet)" % kind.capitalize(), "title")
	l.set_anchors_preset(PRESET_FULL_RECT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	c.add_child(l)
	return c

func _music(view: Dictionary) -> void:
	var kind: String = view.room.t
	match kind:
		"over": Audio.air("")
		"rest": Audio.air("air_campfire")
		"combat": Audio.air(Regions.air(Regions.of(view)), AIR_FIGHT, 0.8)
		_: Audio.air(Regions.air(Regions.of(view)))
	match kind:
		"combat":
			match view.room.combat.tier:
				"Boss": Audio.music(Regions.boss_music(Regions.of(view)), 0.5)
				"Elite": Audio.music("elite", 0.6)
				_: Audio.music(Regions.music(Regions.of(view)))
		"over": Audio.music("victory" if view.room.victory else "defeat", 0.6)
		_:
			if kind == "event" and view.room.get("chapter") != null:
				Audio.music("journal", 1.6)
			elif kind == "map" and int(view.get("loop", 0)) > 0:
				Audio.music("endless")
			elif MUSIC.has(kind):
				Audio.music(MUSIC[kind])

## Sounds and notes that do not depend on the room.
func _react(events: Array) -> void:
	for e: Dictionary in events:
		var mine: bool = e.get("player") != null and Game.is_me(e.player)
		match e.e:
			"player_joined":
				if not mine:
					Audio.sfx("player_join")
					Ui.toast("%s has joined the climb." % e.name, "good")
			"relic_gained":
				if mine:
					Audio.sfx("relic")
			"potion_gained":
				if mine:
					Audio.sfx("potion")
			"deck_upgraded":
				if mine:
					Audio.sfx("upgrade")
			"deck_added":
				if mine:
					Audio.sfx("card_draw")
			"gold_changed":
				if mine and not room is CombatScreen:
					Audio.sfx("coin")
			"story_advanced":
				if not mine and int(e.chapter) < 5:
					Ui.toast("%s has finished a chapter of their own story." % Game.player(int(e.player)).get("name", "A friend"), "info")
			"toll_taken":
				Audio.sfx("toll")
				Ui.toast("The toll is paid: %s." % e.name, "gold")
			"room_entered":
				Audio.sfx("footsteps")

# ------------------------------------------------------------------ choices

func _show_choice(choice: Variant) -> void:
	var key := _key_of(choice) if choice != null else ""
	if key == _choice_key:
		if is_instance_valid(_choice) and _choice.has_method("update"):
			_choice.update(choice)
		return
	_choice_key = key
	if is_instance_valid(_choice):
		var old := _choice
		_choice = null
		old.close(null)
	if choice == null:
		return
	if room.has_method("handles_choice") and room.handles_choice(choice):
		return
	# Fights get a dialog that can be hidden to look at the board.
	var path := "res://scenes/run/choice_overlay.gd" if room is CombatScreen else "res://scenes/run/rooms/choice_dialog.gd"
	var d: Modal = load(path).new()
	d.build(choice)
	_choice = d
	d.closed.connect(func(picks: Variant) -> void:
		if _choice != d:
			return
		_choice = null
		if picks is Array:
			Game.client.choose(picks)
		else:
			# Swept away unanswered, as when the party walks on while a latecomer still picks: ask again.
			_choice_key = "")
	Ui.open(d)

## The same for as long as the question is the same, though numbers on its cards may change meanwhile.
func _key_of(choice: Dictionary) -> String:
	if int(choice.get("id", 0)) > 0:
		return str(choice.id)
	return JSON.stringify([choice.prompt, choice.min, choice.max, choice.options.map(func(o: Dictionary) -> Variant: return o.card.uid if o.t == "card" else o)])

## A refused or lost answer leaves the question open: ask again. An open dialog stays as it is.
func _on_error(_code: String, _message: String) -> void:
	if is_instance_valid(_choice) or Game.view.is_empty():
		return
	_choice_key = ""
	if not _pumping and room:
		_show_choice(Game.view.me.get("choice"))

## The state that follows a reconnection asks again.
func _on_connected(_id: int, _resumed: bool) -> void:
	if not is_instance_valid(_choice):
		_choice_key = ""

# ------------------------------------------------------------------ bars

func show_deck() -> void:
	if not Ui.has_popup():
		Ui.show_cards("Your Deck", Game.view.me.deck)

func show_map() -> void:
	if room_type == "map" or Ui.has_popup():
		return
	var path := "res://scenes/run/rooms/map.tscn"
	if not ResourceLoader.exists(path):
		return
	var m := Modal.new()
	var map: Control = load(path).instantiate()
	map.set_meta("overlay", true)
	m.frame.get_parent().visible = false
	m.add_child(map)
	var back := Ui.button("Back", m.cancel, 60)
	back.position = Vector2(572, 330)
	m.add_child(back)
	Ui.open(m)
	map.update_view(Game.view)

func show_menu() -> void:
	if Ui.has_popup():
		return
	var m := Modal.new()
	var solo: bool = Game.client.is_local()
	var t := Ui.label("Paused" if solo and Game.view.players.size() == 1 else "Menu", "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	m.body.add_child(t)
	m.body.add_child(Ui.button("Resume", m.cancel, 150))
	m.body.add_child(Ui.button("Settings", func() -> void: Ui.open(SettingsDialog.new())))
	if not Game.view.get("twists", []).is_empty():
		m.body.add_child(Ui.button("Rules of This Climb", _bar.show_rules))
	if solo or (not Online.guest().is_empty() and not Net.dedicated):
		var h := Online.host()
		m.body.add_child(_online_line(h, m) if solo and Online.on_air() else Online.host_button("Friends Online", 0, m.close.bind(null)) if solo else _online_line(Online.guest(), m))
	if solo and not Game.client.is_lan() and not Online.on_air():
		m.body.add_child(Ui.button("Open to Friends (LAN)", func() -> void:
			m.close(null)
			if Game.client.set_lan(true):
				var at: Dictionary = Game.client.lan_info()
				Ui.toast("Friends nearby see it under Join a Game, or join %s with code %s." % [at.addresses[0], at.code], "good")
			else:
				Ui.toast("Could not open the game to the network.", "bad")))
	elif Game.client.is_lan() and not Online.on_air():
		var at: Dictionary = Game.client.lan_info()
		var l := Ui.rich("[center]Friends nearby find this climb under Join a Game, or at\n[color=#f4d069]%s[/color]\nwith code [color=#f4d069]%s[/color][/center]" % [" or ".join(at.addresses.slice(0, 2)), at.code])
		l.custom_minimum_size.x = 150
		m.body.add_child(l)
	if solo and Game.view.players.size() > 1 and not Online.on_air():
		m.body.add_child(Ui.button("Your Party", func() -> void: Ui.open(PartyDialog.new())))
	m.body.add_child(Ui.button("Save and Quit" if solo else "Leave (Keep Seat)", func() -> void:
		m.close(null)
		Game.client.disconnect_from_server()
		Game.view = {}
		Router.go("title")))
	var give_up := Ui.button("Abandon Run" if solo else "Give Up Seat", func() -> void:
		if await Ui.confirm("Abandon this run?", "It cannot be continued."):
			Net.leave())
	give_up.theme_type_variation = "Red"
	m.body.add_child(give_up)
	Ui.open(m)
	_follow_code(m)

## The code can change or go while the menu is open.
func _follow_code(m: Modal) -> void:
	var was := [Online.code(), Online.host().get("status")]
	var look := func(_news: Variant) -> void:
		if [Online.code(), Online.host().get("status")] == was or not Ui.modals.has(m):
			return
		var on_top: bool = Ui.modals.back() == m
		m.close(null)
		if on_top:
			show_menu()
	Client.online_host_changed.connect(look)
	Client.server_url_changed.connect(look)
	m.closed.connect(func(_r: Variant) -> void:
		Client.online_host_changed.disconnect(look)
		Client.server_url_changed.disconnect(look), CONNECT_ONE_SHOT)

## The code and a way to everything about it.
func _online_line(g: Dictionary, menu: Modal) -> Control:
	var v := MenuKit.vbox(3)
	var top := MenuKit.hbox(6)
	top.alignment = BoxContainer.ALIGNMENT_CENTER
	var code := str(g.get("code", ""))
	top.add_child(Ui.label(code if code != "" else Online.word(g), "title" if code != "" else "text", Pal.GOLD if code != "" else MenuKit.SOFT))
	if code != "":
		top.add_child(Online.copy_button(Online.code))
	v.add_child(top)
	if g.has("route"):
		var l := Ui.label("Your friend's game: " + Online.way(g), "text", MenuKit.SOFT)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(l)
	else:
		v.add_child(Online.host_button("Friends Online", 0, menu.close.bind(null)))
	return v

func _potion_menu(slot: int) -> void:
	var p: Variant = Game.view.me.potions[slot]
	if p == null or Ui.has_popup():
		return
	var m := Modal.new()
	var h := HBoxContainer.new()
	h.add_child(Ui.icon(Assets.potion(p.id), Vector2(32, 32)))
	var v := VBoxContainer.new()
	v.add_child(Ui.label(p.name, "title", Pal.of_rarity(p.rarity)))
	var r := Ui.rich(p.text)
	r.custom_minimum_size.x = 170
	v.add_child(r)
	h.add_child(v)
	m.body.add_child(h)
	var use := Ui.button("Drink" if p.targeting != "Enemy" else "Throw", func() -> void:
		m.close(null)
		if p.targeting == "None" or not room is CombatScreen:
			Game.client.use_potion(slot)
		else:
			room.aim_potion(slot, p, _bar.potion_rect(slot).get_center()))
	use.theme_type_variation = "Primary"
	use.disabled = not p.usable
	m.body.add_child(use)
	for q: Dictionary in Game.view.players:
		if not Game.is_me(q.id):
			m.body.add_child(Ui.button("Give to %s" % q.name, func() -> void:
				m.close(null)
				Game.client.give_potion(slot, q.id)))
	m.body.add_child(Ui.button("Throw Away", func() -> void:
		m.close(null)
		Game.client.discard_potion(slot)))
	Ui.open(m)

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouse or not e.is_pressed() or e.is_echo() or Ui.has_popup():
		return
	if e.is_action_pressed("ui_cancel"):
		show_menu()
	elif e.is_action_pressed("show_deck"):
		show_deck()
	elif e.is_action_pressed("show_map"):
		show_map()
	elif room is CombatScreen and Net.hit(e, "ui_up"):
		if _bar.focus_potions():
			room._hand.rest_pick()
	elif room is CombatScreen and Net.hit(e, "ui_down"):
		get_viewport().gui_release_focus()
		room._hand._browse(0)
	else:
		return
	get_viewport().set_input_as_handled()

# ------------------------------------------------------------------ social

func _on_emote(player: int, id: String) -> void:
	var at := Vector2.INF
	if room is CombatScreen:
		at = room.bubble_at(player)
	if at == Vector2.INF:
		at = _party.bubble_at(player)
	if at == Vector2.INF:
		at = Vector2(320, 80)
	_chat.bubble(at, id)

func _on_ping(player: int, unit: int, node: int) -> void:
	if unit >= 0 and room is CombatScreen:
		room.show_ping(player, unit)
	elif node >= 0 and room and room.has_method("show_ping"):
		room.show_ping(player, node)

func _on_presence(player: int, player_name: String, what: String) -> void:
	# Joining is also an event of the run, see `_react`.
	if Game.is_me(player) or what == "joined":
		return
	Audio.sfx("player_join" if what in ["joined", "reconnected"] else "player_leave")
	Ui.toast("%s %s." % [player_name, {"joined": "joined", "left": "left", "disconnected": "lost the connection", "reconnected": "is back"}.get(what, what)],
		"good" if what in ["joined", "reconnected"] else "info")

func _on_timer(waiting_for: Array, seconds: int) -> void:
	if room and room.has_method("turn_timer"):
		room.turn_timer(waiting_for, seconds)
	elif waiting_for.any(Game.is_me):
		Ui.toast("Everybody waits for you: %d seconds." % seconds, "bad")
