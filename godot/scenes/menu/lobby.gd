extends Control
## Choosing a climber, for every way of playing: solo, daily, hosting, joining (also a run that is already
## under way) and quick play. When a room exists it is also the lobby.
## setup({mode: solo|daily|host|join|quick, code, address, lan, seed, public})

var _mode := "solo"
var _with := {}
var _class := "Dino"
var _extinction := 0
## Our room, once there is one.
var _lobby := {}
var _asked := false
var _busy := false

var _tabs := {}
var _stage: Control
var _hero: UnitSprite
var _shadow: Control
var _info: PanelContainer
var _head: HBoxContainer
var _bottom: Control
var _go: Button
var _seed: LineEdit
var _tide := 0.0

func _ready() -> void:
	# Over the climber rather than over the text beside it.
	Ui.shift_toasts(-104)
	tree_exited.connect(Ui.shift_toasts.bind(0))
	Audio.music("title")
	_class = str(TtProfile.setting("last_class", "Dino"))
	if not MenuKit.HEROES.has(_class):
		_class = "Dino"
	add_child(MenuKit.bg("event", 0.5))
	add_child(MenuKit.motes("motes", 18))
	_head = MenuKit.header("Choose your climber", _leave)
	add_child(_head)
	_stage = Control.new()
	_stage.position = Vector2(118, 34)
	_stage.size = Vector2(196, 236)
	add_child(_stage)
	var y := 34
	for c: String in MenuKit.CLASSES:
		var b := _tab(c)
		b.position = Vector2(8, y)
		add_child(b)
		y += 57
	_info = Ui.panel("panel")
	_info.position = Vector2(318, 34)
	_info.custom_minimum_size = Vector2(314, 226)
	_info.size = _info.custom_minimum_size
	add_child(_info)
	_bottom = Control.new()
	_bottom.position = Vector2(0, 264)
	_bottom.size = Vector2(640, 96)
	add_child(_bottom)
	Game.lobby_changed.connect(_on_lobby)
	Client.error.connect(func(_c: String, _m: String) -> void:
		_busy = false
		if _lobby.is_empty():
			_asked = false
		_refresh())
	Client.presence.connect(_on_presence)
	_pick(_class, false)
	_refresh()

## A method, not a lambda: one that does not use `self` would outlive this screen.
func _on_presence(_id: int, who: String, what: String) -> void:
	if what in ["joined", "left"]:
		Audio.sfx("player_join" if what == "joined" else "player_leave")
		Ui.toast("%s %s." % [who, "is here" if what == "joined" else "left"], "good" if what == "joined" else "info")

func setup(args: Dictionary) -> void:
	_with = args
	_mode = args.get("mode", "solo")
	if args.is_empty() and not Game.lobby.is_empty():
		_mode = "host"
	_extinction = 0
	if not Game.lobby.is_empty():
		_on_lobby(Game.lobby)
	elif _mode == "host":
		_open_room()
	elif _mode in ["join", "quick"]:
		_connect_first()
	_show_class()
	_refresh()

func in_room() -> bool:
	return not _lobby.is_empty()

func _connect_first() -> void:
	Net.go_online(str(_with.get("address", "")))

func _open_room() -> void:
	_asked = true
	if _with.get("lan", false):
		# The saved run was given up in the dialog; it should not open instead.
		TtClient.forget_local_save()
		if not Client.start_local(true):
			Ui.toast("Could not open a room on this computer.", "bad")
			return
	else:
		Net.go_online()
	Client.create_room(_class, 0, _with.get("seed", ""), _with.get("public", false), false)

func _on_lobby(l: Dictionary) -> void:
	var had := in_room()
	_lobby = l
	_busy = false
	for p in l.players:
		if int(p.id) == Client.player_id():
			if str(p["class"]) != _class:
				_class = str(p["class"])
				_show_class()
	if not had:
		Audio.sfx("player_join")
	_extinction = int(l.extinction)
	_refresh()

func _me() -> Dictionary:
	for p in _lobby.get("players", []):
		if int(p.id) == Client.player_id():
			return p
	return {}

## A room of our own on this computer that nobody else can reach.
func _alone() -> bool:
	return in_room() and Client.is_local() and not Client.is_lan()

func is_host() -> bool:
	return in_room() and int(_lobby.host) == Client.player_id()

# ------------------------------------------------------------------ actions

func _leave() -> void:
	Audio.sfx("ui_back")
	if in_room() and _lobby.players.size() > 1 and not await Ui.confirm("Leave the room?", "", "Leave", "Stay"):
		return
	Net.leave()

func _pick(c: String, say := true) -> void:
	if _me().get("ready", false):
		Ui.toast("Unready first to change climber.")
		return
	if say and c != _class:
		Audio.sfx(MenuKit.hero(c).bark)
	_class = c
	TtProfile.set_setting("last_class", c)
	if in_room():
		Client.set_class(c)
	_extinction = mini(_extinction, _cap()) if not in_room() else _extinction
	_show_class()
	_refresh()

func _cap() -> int:
	return int(TtProfile.max_extinction(_class))

func _start() -> void:
	if _busy:
		return
	if in_room():
		Client.set_ready(not _me().get("ready", false))
		return
	_busy = true
	match _mode:
		"solo":
			_busy = Client.play_solo(_class, _extinction, _seed.text.strip_edges() if _seed else "", false)
		"daily":
			if _online_daily():
				_daily_room()
			else:
				_busy = Client.play_solo(_class, 0, "", true)
		"join":
			_connect_first()
			Client.join_room(_with.get("code", ""), _class)
		"quick":
			_connect_first()
			Client.quick_play(_class)
		"host":
			_open_room()
	_refresh()

func _set_extinction(to: int) -> void:
	_extinction = clampi(to, 0, _cap())
	if in_room():
		Client.set_extinction(_extinction)
	_refresh()

# ------------------------------------------------------------------ left: tabs, middle: hero

func _tab(c: String) -> Button:
	var h := MenuKit.hero(c)
	var b := MenuKit.plaque(Vector2(104, 55), _pick.bind(c))
	var v := MenuKit.vbox(-3)
	v.mouse_filter = MOUSE_FILTER_IGNORE
	v.set_anchors_preset(PRESET_FULL_RECT)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	var pic := MenuKit.head(c, Vector2(32, 32))
	pic.size_flags_horizontal = SIZE_SHRINK_CENTER
	v.add_child(pic)
	var l := Ui.label(h.name, "title", Pal.of_class(c), 2)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(l)
	b.add_child(v)
	_tabs[c] = b
	return b

func _show_class() -> void:
	for c in _tabs:
		_tabs[c].set_pressed_no_signal(c == _class)
	var h := MenuKit.hero(_class)
	MenuKit.clear(_stage)
	MenuKit.shadow(_stage, Vector2(98, 172), 104)
	_hero = UnitSprite.make(h.id)
	_hero.scale = Vector2(2, 2)
	_hero.position = Vector2(98, 172)
	_stage.add_child(_hero)
	if not Fx.reduced:
		_hero.position.x -= 30
		_hero.create_tween().tween_property(_hero, "position:x", 98.0, 0.22).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_BACK)
	_hero.play("cast")
	MenuKit.centered(_stage, h.name, Vector2(98, 178), "huge", Pal.of_class(_class), 6)
	MenuKit.centered(_stage, h.title, Vector2(98, 210), "text", Pal.TEXT, 2)
	_fill_info(h)

func _fill_info(h: Dictionary) -> void:
	MenuKit.clear(_info)
	var v := MenuKit.vbox(5)
	_info.add_child(v)
	var top := MenuKit.hbox(6)
	top.add_child(Ui.label("\"%s\"" % h.quote, "title", Pal.of_class(_class)))
	v.add_child(top)
	v.add_child(MenuKit.para(h.lore, 288))
	for w in h.ways:
		v.add_child(_way(w[0], w[1]))
	var stats := MenuKit.hbox(6)
	stats.add_child(Ui.label("Toughness", "text", Pal.DIM))
	stats.add_child(MenuKit.pips(h.tough, 5, Pal.RED))
	stats.add_child(MenuKit.gap())
	stats.add_child(Ui.label(MenuKit.EASY[h.easy], "text", Pal.DIM))
	stats.add_child(MenuKit.pips(h.easy, 3, Pal.GOLD))
	v.add_child(stats)
	var r := MenuKit.hbox(7)
	var relic: Dictionary = Game.thing("relics", h.relic)
	if not relic.is_empty():
		var i := RelicIcon.make(relic)
		i.size_flags_vertical = SIZE_SHRINK_CENTER
		r.add_child(i)
		var t := Ui.rich("[color=#f4d069]%s.[/color] %s" % [relic.name, relic.text])
		t.custom_minimum_size.x = 196
		t.size_flags_vertical = SIZE_SHRINK_CENTER
		r.add_child(t)
	r.add_child(MenuKit.gap())
	var d := Ui.button("Deck", _starter_deck)
	d.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(d)
	v.add_child(r)
	var low := MenuKit.gap()
	low.size_flags_vertical = SIZE_EXPAND_FILL
	v.add_child(low)
	v.add_child(BondBar.make(_class, 288))

func _way(name_: String, text: String) -> Control:
	var r := Ui.rich("[color=#85deb1]%s.[/color] %s" % [name_, text])
	r.custom_minimum_size.x = 288
	return r

func _starter_deck() -> void:
	var cards := []
	for e in TtContent.all("cards"):
		if e.base.pool == _class and e.base.rarity == "Starter":
			cards.append(e.base)
	Ui.show_cards("%s starts with" % MenuKit.hero(_class).name, cards, "Some of them more than once.")

# ------------------------------------------------------------------ bottom: difficulty, party, go

func _refresh() -> void:
	if not is_node_ready():
		return
	for c in _head.get_children().slice(2):
		_head.remove_child(c)
		c.queue_free()
	_head.add_child(MenuKit.gap())
	(_head.get_child(1) as Label).text = {"daily": "Daily Climb", "join": "Join room %s" % _with.get("code", ""), "quick": "Quick Play"}.get(_mode, "Choose your climber") if not in_room() else "Daily Climb" if _lobby.get("daily", false) else ("Choose your climber" if _alone() else "The party gathers")
	if _mode == "daily" and not in_room():
		_head.add_child(Ui.button("Leaderboard", func() -> void: Net.visit("leaderboard", {"back": "daily"}), 90))
	if in_room() and not _alone():
		_head.add_child(_code_plate())
	MenuKit.clear(_bottom)
	var bar := Ui.panel("panel_dark")
	bar.position = Vector2(8, 0)
	bar.custom_minimum_size = Vector2(624, 90)
	_bottom.add_child(bar)
	var row := MenuKit.hbox(10)
	bar.add_child(row)
	if _alone():
		row.add_child(_daily_blurb() if _lobby.get("daily", false) else _difficulty(300, true))
		row.add_child(MenuKit.gap())
	elif in_room():
		row.add_child(_party())
		row.add_child(MenuKit.gap())
		if not _lobby.get("daily", false):
			row.add_child(_difficulty(140, is_host()))
	else:
		match _mode:
			"solo":
				row.add_child(_difficulty(300, true))
				row.add_child(MenuKit.gap())
				row.add_child(_seed_box())
			"daily":
				row.add_child(_daily_choice())
				row.add_child(MenuKit.gap())
			"join":
				row.add_child(_blurb("Pick who you will be. If the party is already climbing you get cards, relics and Gold to match, and join them where they are."))
				row.add_child(MenuKit.gap())
			"quick":
				row.add_child(_blurb("Joins an open party, or opens a room for others to find. You may land in the middle of a run; you will be given what you need to keep up."))
				row.add_child(MenuKit.gap())
			"host":
				row.add_child(_blurb("Opening the room..." if _asked else "The room could not be opened. Is the server running? Its address is under Settings."))
				row.add_child(MenuKit.gap())
	row.add_child(_go_box())

func _blurb(t: String) -> Control:
	var l := MenuKit.para(t, 400)
	l.size_flags_vertical = SIZE_SHRINK_CENTER
	return l

func _daily_choice() -> Control:
	var v := MenuKit.vbox(3)
	v.size_flags_vertical = SIZE_SHRINK_CENTER
	v.add_child(_daily_blurb())
	var c := CheckBox.new()
	c.text = "Climb online, for the leaderboard. Friends can come along." if Net.has_server() else "Climb online: " + Net.NO_SERVER[0].to_lower() + Net.NO_SERVER.substr(1)
	c.disabled = not Net.has_server()
	c.button_pressed = _online_daily()
	c.toggled.connect(func(on: bool) -> void: TtProfile.set_setting("daily_online", on))
	v.add_child(c)
	return v

func _online_daily() -> bool:
	return Net.has_server() and bool(TtProfile.setting("daily_online", true))

## The daily on the server, where the leaderboard is. Without an answer it is climbed here.
func _daily_room() -> void:
	if not await Net.settle_seat():
		_busy = false
		if is_inside_tree():
			_refresh()
		return
	# Still signed in after a refused room: nothing to wait for.
	var ok: Variant = true
	if not Net.is_online_at_server():
		Net.quiet = true
		Net.go_online()
		ok = await Net.signed_in()
		Net.quiet = false
	# Back and "Give up" cut the line as well, and mean it.
	if not is_inside_tree() or Router.current != "lobby":
		return
	if ok == null:
		_busy = Client.play_solo(_class, 0, "", true)
		Ui.toast("The leaderboard does not answer. Climbing without it.")
	else:
		Client.create_room(_class, 0, "", false, true)

func _daily_blurb() -> Control:
	return _blurb("One mountain a day, the same for everybody. Three twists change the rules; you see them once you set out. Today: %s." % str(TtProfile.daily_seed()).trim_prefix("DAILY-"))

func _go_box() -> Control:
	var v := MenuKit.vbox(5)
	v.size_flags_vertical = SIZE_SHRINK_CENTER
	var ready_ := bool(_me().get("ready", false))
	var text := "Set out"
	if in_room():
		text = "Set out" if _alone() else ("Not ready" if ready_ else "Ready!")
	elif _mode == "join":
		text = "Join"
	elif _mode == "quick":
		text = "Find a party"
	elif _mode == "host":
		text = "Try again"
	if _busy:
		text = "One moment..."
	_go = Ui.button(text, _start, 116)
	_go.theme_type_variation = "Primary" if not ready_ else "Button"
	_go.custom_minimum_size.y = 34
	_go.add_theme_font_override("font", Ui.font("title"))
	_go.add_theme_font_size_override("font_size", 16)
	_go.disabled = _busy or (_mode == "host" and not in_room() and _asked)
	# Every change in the room rebuilds this, so do not wait for the release.
	_go.action_mode = BaseButton.ACTION_MODE_BUTTON_PRESS
	set_meta("first_focus", _go)
	v.add_child(_go)
	if in_room() and not _alone():
		var waiting := []
		for p in _lobby.players:
			if not p.ready and p.connected:
				waiting.append(p.name if int(p.id) != Client.player_id() else "you")
		var l := Ui.label("Waiting for %s" % (waiting[0] if waiting.size() == 1 else "%d players" % waiting.size()) if not waiting.is_empty() else "Here we go!", "text", Pal.DIM)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.custom_minimum_size.x = 116
		l.clip_text = true
		v.add_child(l)
	return v

func _difficulty(width: int, can_change: bool) -> Control:
	var v := MenuKit.vbox(3)
	v.size_flags_vertical = SIZE_SHRINK_CENTER
	var row := MenuKit.hbox(4)
	row.add_child(Ui.label("Extinction", "title", Pal.GOLD))
	var cap := _cap()
	if can_change:
		var a := _arrow("arrow_left", func() -> void: _set_extinction(_extinction - 1))
		a.disabled = _extinction <= 0
		row.add_child(a)
	var n := Ui.label(str(_extinction), "title", Pal.WHITE)
	n.custom_minimum_size.x = 18
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	row.add_child(n)
	if can_change:
		var b := _arrow("arrow_right", func() -> void: _set_extinction(_extinction + 1))
		b.disabled = _extinction >= cap
		row.add_child(b)
	v.add_child(row)
	var text: String = MenuKit.EXTINCTION[_extinction]
	if _extinction > 1:
		text += " And everything from the levels below."
	v.add_child(MenuKit.para(text, width))
	if can_change and cap < 15 and not in_room():
		v.add_child(MenuKit.para("Win at %d as %s to unlock %d." % [cap, MenuKit.hero(_class).name, cap + 1] if cap > 0 else "Win once as %s to unlock level 1." % MenuKit.hero(_class).name, width, "text", Pal.DIM))
	return v

func _arrow(id: String, act: Callable) -> Button:
	var b := Ui.button("", act)
	b.icon = Assets.tex("ui/%s.png" % id)
	b.custom_minimum_size = Vector2(22, 18)
	return b

func _seed_box() -> Control:
	var v := MenuKit.vbox(3)
	v.size_flags_vertical = SIZE_SHRINK_CENTER
	v.add_child(Ui.label("Seed", "title", Pal.GOLD))
	var old := _seed.text if is_instance_valid(_seed) else ""
	_seed = LineEdit.new()
	_seed.text = old
	_seed.max_length = 24
	_seed.placeholder_text = "Random"
	_seed.custom_minimum_size.x = 140
	v.add_child(_seed)
	v.add_child(Ui.label("Same seed, same mountain.", "text", Pal.DIM))
	return v

func _code_plate() -> Control:
	var h := MenuKit.hbox(6)
	if is_host() and not Client.is_local():
		var c := CheckBox.new()
		c.text = "Public"
		c.button_pressed = _lobby["public"]
		c.toggled.connect(func(on: bool) -> void: Client.set_public(on))
		h.add_child(c)
	elif Client.is_lan():
		var near := Ui.icon(Assets.tex("ui/nearby.png"))
		near.size_flags_vertical = SIZE_SHRINK_CENTER
		near.mouse_filter = MOUSE_FILTER_STOP
		Ui.tip(near, func() -> Array: return [{"title": "Seen nearby", "text": "Everybody on this network has this game in their list under Join a Game. Address and code work too."}])
		h.add_child(near)
	if Client.is_local() and str(Client.lan_address()) != "":
		h.add_child(Ui.label("Address %s" % Client.lan_address(), "text", MenuKit.SOFT, 2))
	h.add_child(Ui.label("Room code", "text", MenuKit.SOFT, 2))
	var l := Ui.label(_lobby.code, "huge", Pal.GOLD, 4)
	# The big letters may stand taller than the bar without pushing it down.
	var slot := Control.new()
	slot.custom_minimum_size = Vector2(Ui.font("huge").get_string_size(_lobby.code, HORIZONTAL_ALIGNMENT_LEFT, -1, 32).x, 24)
	l.position = Vector2(0, -7)
	slot.add_child(l)
	h.add_child(slot)
	var b := Ui.button("Copy", func() -> void:
		DisplayServer.clipboard_set(_lobby.code)
		Ui.toast("Code copied. Send it to a friend.", "good"))
	b.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(b)
	return h

func _party() -> Control:
	var h := MenuKit.hbox(4)
	for i in 4:
		var p := Ui.panel("slot")
		p.custom_minimum_size = Vector2(72, 72)
		h.add_child(p)
		var v := MenuKit.vbox(1)
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		p.add_child(v)
		if i >= _lobby.players.size():
			var e := Ui.label("Open", "text", Color("544857"))
			e.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			v.add_child(e)
			continue
		var pl: Dictionary = _lobby.players[i]
		var hd := MenuKit.head(pl["class"])
		hd.size_flags_horizontal = SIZE_SHRINK_CENTER
		hd.modulate.a = 1.0 if pl.connected else 0.4
		v.add_child(hd)
		var n := Ui.label(pl.name, "text", Pal.PLAYER[i])
		n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		n.clip_text = true
		n.custom_minimum_size.x = 70
		v.add_child(n)
		var st := "Host" if int(pl.id) == int(_lobby.host) else "Choosing"
		var col := Pal.DIM
		if not pl.connected:
			st = "Away"
		elif pl.ready:
			st = "Ready"
			col = Pal.GREEN
		var s := MenuKit.hbox(2)
		s.alignment = BoxContainer.ALIGNMENT_CENTER
		if pl.ready:
			var tick := Ui.icon(Assets.tex("ui/ready.png"))
			tick.size_flags_vertical = SIZE_SHRINK_CENTER
			s.add_child(tick)
		s.add_child(Ui.label(st, "text", col))
		v.add_child(s)
	return h

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel") and not Ui.has_popup():
		get_viewport().set_input_as_handled()
		_leave()
