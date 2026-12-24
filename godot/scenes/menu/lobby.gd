extends Control
## Choosing a climber, for every way of playing: solo, daily, hosting, joining (also a run that is already
## under way) and quick play. When a room exists it is also the lobby.
## setup({mode: solo|host|join|quick, climb, code, address, lan, online, seed, public}); `climb` is Standard, Daily, Weekly, Custom or Endless
## and also understood as mode: "daily" is a daily for one.

var _mode := "solo"
var _with := {}
## Which climb, see MenuKit.MODES.
var _climb := "Standard"
## What was picked for a Custom climb; in a room the lobby knows best.
var _rules := {}
var _late: Timer
## "direct, 23 ms", for guests with a code.
var _way_label: Label
var _hosted := ""
var _known_rules := ""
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
var _reading: Modal
## The panel about the climber ends above the bar at the bottom.
const INFO_HIGH := 226.0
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
		y += 46
	_late = Timer.new()
	_late.one_shot = true
	_late.wait_time = 0.35
	_late.timeout.connect(_send_rules)
	add_child(_late)
	_info = Ui.panel("panel")
	_info.position = Vector2(318, 34)
	_info.custom_minimum_size = Vector2(314, INFO_HIGH)
	_info.size = _info.custom_minimum_size
	add_child(_info)
	_bottom = Control.new()
	_bottom.position = Vector2(0, 264)
	_bottom.size = Vector2(640, 96)
	add_child(_bottom)
	Game.lobby_changed.connect(_on_lobby)
	_hosted = _hosting_state(Online.host())
	Client.online_host_changed.connect(_on_hosting)
	Client.server_url_changed.connect(func(_url: String) -> void: _refresh())
	var beat := Timer.new()
	beat.autostart = true
	beat.timeout.connect(func() -> void:
		if is_instance_valid(_way_label):
			_way_label.text = Online.way(Online.guest()))
	add_child(beat)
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

## Of these, two need an answer from us.
func _hosting_state(info: Dictionary) -> String:
	return "cannot_hide" if Online.cannot_hide(info) else str(info.get("status", ""))

func _on_hosting(info: Dictionary) -> void:
	var now := _hosting_state(info)
	if now in ["failed", "cannot_hide"] and _hosted != now and not Ui.has_popup():
		Ui.open(OnlineDialog.new())
	_hosted = now
	_refresh()

func setup(args: Dictionary) -> void:
	_with = args
	_mode = args.get("mode", "solo")
	_climb = args.get("climb", "Standard")
	if _mode.capitalize() in MenuKit.MODES:
		_climb = _mode.capitalize()
		_mode = "solo"
	_rules = TtProfile.custom_rules()
	if args.is_empty() and not Game.lobby.is_empty():
		_mode = "host"
	_extinction = mini(int(_rules.get("extinction", 0)), _cap()) if _climb == "Custom" else 0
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
	if _with.get("lan", false) or _with.get("online", false):
		# The saved run was given up in the dialog; it should not open instead.
		TtClient.forget_local_save()
		if not Client.start_local(_with.get("lan", false)):
			Ui.toast("Could not open a room on this computer.", "bad")
			return
	else:
		Net.go_online()
	Client.create_room_with(_class, _options().merged({"seed": _with.get("seed", ""), "public": _with.get("public", false)}, true))

## What a new climb needs to know.
func _options() -> Dictionary:
	var o := {"mode": _climb, "extinction": _extinction}
	if _climb == "Custom":
		o.merge({"modifiers": _rules.get("modifiers", []), "endless": _rules.get("endless", false), "extinction": _rules.get("extinction", 0)}, true)
	return o

func _on_lobby(l: Dictionary) -> void:
	var had := in_room()
	_lobby = l
	_busy = false
	var climb := str(l.get("mode", "Standard"))
	var redraw := climb != _climb
	_climb = climb
	for p in l.players:
		if int(p.id) == Client.player_id():
			if str(p["class"]) != _class:
				_class = str(p["class"])
				redraw = true
	if redraw:
		_show_class()
	if not had:
		Audio.sfx("player_join")
		if _with.get("online", false) and not Online.is_hosting():
			Client.host_online.call_deferred()
	_extinction = int(l.extinction)
	var now := JSON.stringify([l.get("modifiers", []).map(func(t: Dictionary) -> String: return t.id), l.get("endless", false), l.extinction])
	if had and now != _known_rules and not is_host():
		Ui.toast("%s changed the rules." % _name_of(int(l.host)))
		if is_instance_valid(_reading):
			_reading.close(null)
			_read_rules()
	_known_rules = now
	_refresh()

func _me() -> Dictionary:
	for p in _lobby.get("players", []):
		if int(p.id) == Client.player_id():
			return p
	return {}

func _name_of(id: int) -> String:
	for p in _lobby.get("players", []):
		if int(p.id) == id:
			return p.name
	return "The host"

## A room of our own on this computer that nobody else can reach.
func _alone() -> bool:
	return in_room() and Client.is_local() and not Client.is_lan() and not Online.on_air() and not _with.get("online", false) and _lobby.players.size() < 2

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

## How far Extinction goes here: as far as it is unlocked, or all the way where it counts for nothing.
func _cap() -> int:
	return 15 if _climb == "Custom" else int(TtProfile.max_extinction(_class))

func _room_seed() -> String:
	var s: Variant = _lobby.get("seed")
	return str(s) if s != null else ""

func _start() -> void:
	if _busy:
		return
	if in_room():
		Client.set_ready(not _me().get("ready", false))
		return
	_busy = true
	match _mode:
		"solo":
			if _shared() and _online_daily():
				_board_room()
			else:
				_busy = Client.play_solo_with(_class, _options().merged({"seed": _seed_text()}))
		"join":
			_connect_first()
			Client.join_room(_with.get("code", ""), _class)
		"quick":
			_connect_first()
			Client.quick_play(_class)
		"host":
			_open_room()
	_refresh()

func _seed_text() -> String:
	return _seed.text.strip_edges() if is_instance_valid(_seed) else str(_rules.get("seed", "")) if _climb == "Custom" else ""

## Daily and Weekly: the same for everybody, so nothing to choose.
func _shared() -> bool:
	return _climb in ["Daily", "Weekly"]

func _set_extinction(to: int) -> void:
	_extinction = clampi(to, 0, _cap())
	if in_room():
		Client.set_extinction(_extinction)
	_refresh()

# ------------------------------------------------------------------ the way to climb and its rules

func _choose_climb() -> void:
	if _busy:
		return
	var d := ModePicker.new().with(false)
	Ui.open(d)
	var id: Variant = await d.closed
	if id == null or not is_inside_tree() or in_room() or _busy:
		return
	_climb = id
	_extinction = mini(int(_rules.get("extinction", 0)), _cap()) if _climb == "Custom" else 0
	_show_class()
	_refresh()

func _pick_rules() -> void:
	var now := _rules
	if in_room():
		now = {"modifiers": _lobby.modifiers.map(func(t: Dictionary) -> String: return t.id), "extinction": _lobby.extinction, "endless": _lobby.endless}
	var d := RulePicker.new().with(now, _cap(), _room_seed() if in_room() else str(_rules.get("seed", "")), _lobby.get("players", [1]).size())
	if in_room():
		# The party sees the rules as they are picked, though not every single click of them.
		d.changed.connect(func(r: Dictionary) -> void:
			_rules = r
			_late.start())
	Ui.open(d)
	var r: Variant = await d.closed
	if r is Dictionary:
		_rules = r
		TtProfile.set_custom_rules({"modifiers": r.modifiers, "extinction": r.extinction, "endless": r.endless})
		_extinction = int(r.extinction)
		if is_inside_tree() and in_room():
			_late.stop()
			_send_rules()
	if is_inside_tree():
		_refresh()

func _send_rules() -> void:
	if not is_host() or _lobby.get("mode") != "Custom":
		return
	var had: Array = _lobby.modifiers.map(func(t: Dictionary) -> String: return t.id)
	if had != Array(_rules.modifiers) or bool(_lobby.endless) != bool(_rules.endless) or _room_seed() != str(_rules.get("seed", "")):
		Client.set_rules(_rules.modifiers, _rules.endless, _rules.get("seed", ""))
	if int(_lobby.extinction) != int(_rules.extinction):
		Client.set_extinction(int(_rules.extinction))

func _read_rules() -> void:
	var name_: String = {"Daily": "Rules of the day", "Weekly": "Rules of the week"}.get(_climb, "Rules of this climb")
	_reading = Ui.open(RulesDialog.new().with(name_, _twists(), _score_pct()))

## The rules as they stand: from the room, the week, or our own picks.
func _twists() -> Array:
	if in_room():
		return _lobby.get("modifiers", [])
	match _climb:
		"Weekly":
			return TtProfile.weekly().get("modifiers", [])
		"Custom":
			return _rules.get("modifiers", []).map(func(id: String) -> Dictionary: return Game.content("modifiers", id)).filter(func(m: Dictionary) -> bool: return not m.is_empty())
	return []

func _score_pct() -> int:
	if in_room():
		return int(_lobby.get("score_pct", 100))
	return int(TtProfile.score_pct(_twists().map(func(t: Dictionary) -> String: return t.id)))

func _rule_box(width: int) -> Control:
	var v := MenuKit.vbox(4)
	v.size_flags_vertical = SIZE_SHRINK_CENTER
	var top := MenuKit.hbox(6)
	v.add_child(top)
	var ends: bool = not bool((_lobby if in_room() else _rules).get("endless", false)) or _climb != "Custom"
	var words := [["Extinction %d" % _shown_extinction(), Pal.RED_LIGHT], ["" if ends else "Endless", Pal.PURPLE], ["Score %d%%" % _score_pct(), Pal.TEAL]]
	for e in words:
		if e[0] != "":
			top.add_child(Ui.label(e[0], "text", e[1]))
	var t := _twists()
	if t.is_empty():
		v.add_child(MenuKit.para("No special rules yet." if _climb == "Custom" else "Known once you set out.", width, "text", MenuKit.SOFT))
	else:
		v.add_child(RuleStrip.make(t, width, maxi(3, (width + 4) / 20 * 2 if _climb == "Custom" else 9)))
	if _climb == "Custom" and (is_host() or not in_room()):
		v.add_child(_left_button("Choose the rules", _pick_rules))
	elif not t.is_empty():
		v.add_child(_left_button("Read the rules", _read_rules))
	return v

func _left_button(text: String, act: Callable) -> Button:
	var b := Ui.button(text, act, 100)
	b.size_flags_horizontal = SIZE_SHRINK_BEGIN
	return b

func _shown_extinction() -> int:
	if in_room():
		return int(_lobby.extinction)
	return int(TtProfile.weekly().get("extinction", 0)) if _climb == "Weekly" else (_extinction if _climb != "Daily" else 0)

# ------------------------------------------------------------------ left: tabs, middle: hero

func _tab(c: String) -> Button:
	var h := MenuKit.hero(c)
	var b := MenuKit.plaque(Vector2(104, 44), _pick.bind(c))
	var row := MenuKit.hbox(5)
	row.mouse_filter = MOUSE_FILTER_IGNORE
	row.set_anchors_preset(PRESET_FULL_RECT)
	row.offset_left = 7
	var pic := MenuKit.head(c, Vector2(32, 32))
	pic.size_flags_vertical = SIZE_SHRINK_CENTER
	row.add_child(pic)
	var l := Ui.label(h.name, "title", Pal.of_class(c), 2)
	l.size_flags_vertical = SIZE_SHRINK_CENTER
	row.add_child(l)
	b.add_child(row)
	_tabs[c] = b
	return b

func _show_class() -> void:
	for c in _tabs:
		_tabs[c].set_pressed_no_signal(c == _class)
	var h := MenuKit.hero(_class)
	MenuKit.clear(_stage)
	MenuKit.shadow(_stage, Vector2(98, 172), 104)
	var story: Dictionary = TtProfile.story(_class)
	_hero = UnitSprite.make(MenuKit.sprite({"class": _class, "alt": story.get("alt", false)}))
	_hero.scale = Vector2(2, 2)
	_hero.position = Vector2(98, 172)
	_stage.add_child(_hero)
	if not Fx.reduced:
		_hero.position.x -= 30
		_hero.create_tween().tween_property(_hero, "position:x", 98.0, 0.22).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_BACK)
	_hero.play("cast")
	MenuKit.centered(_stage, h.name, Vector2(98, 178), "huge", Pal.of_class(_class), 6)
	var title := str(story.get("title", ""))
	MenuKit.centered(_stage, title if title != "" else h.title, Vector2(98, 210), "text", Pal.GOLD if title != "" else Pal.TEXT, 2)
	_honours(story)
	_fill_info(h)

## What a hero's own story has brought: the Journal, a keepsake to carry, other clothes.
func _honours(story: Dictionary) -> void:
	var v := MenuKit.vbox(3)
	v.position = Vector2(2, 2)
	_stage.add_child(v)
	if int(story.get("chapter", 0)) > 0:
		var j := _token(Assets.tex("ui/journal.png"), false, func() -> void: Ui.open(Journal.new().with(_class)), "Journal", "%s: %d of 5 chapters told." % [story.name, story.chapter])
		j.toggle_mode = false
		v.add_child(j)
	var keep := str(story.get("keepsake", ""))
	if keep != "":
		var k: Dictionary = Game.thing("relics", keep)
		var home := _shared()
		v.add_child(_token(Assets.relic(keep), story.keepsake_on and not home, func() -> void:
			if home:
				_show_class()
				return
			TtProfile.set_keepsake(_class, not story.keepsake_on)
			_show_class(), k.get("name", "Keepsake"), "%s\n[color=#a894b0]%s[/color]" % [k.get("text", ""), "Stays at home this time: everybody climbs this one alike." if home else "Carried along. Press to leave it at home." if story.keepsake_on else "At home. Press to carry it."]))
	if story.get("alt_open", false):
		v.add_child(_token(Assets.tex("ui/head_%s.png" % MenuKit.hero(_class).id), story.alt, func() -> void:
			TtProfile.set_alt(_class, not story.alt)
			_show_class(), "Other clothes", "%s has earned a change." % MenuKit.hero(_class).name))

func _token(pic: Texture2D, on: bool, act: Callable, title: String, text: String) -> Button:
	var b := MenuKit.plaque(Vector2(26, 26), act)
	b.set_pressed_no_signal(on)
	var i := Ui.icon(pic, Vector2(16, 16))
	i.position = Vector2(5, 5)
	i.modulate = Color.WHITE if on or title == "Journal" else Color(0.55, 0.5, 0.65)
	b.add_child(i)
	Ui.tip(b, func() -> Array: return [{"title": title, "text": text}])
	return b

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
	v.add_child(_bag())
	var low := MenuKit.gap()
	low.size_flags_vertical = SIZE_EXPAND_FILL
	v.add_child(low)
	v.add_child(BondBar.make(_class, 288))
	_squeeze.call_deferred(v)

## A long relic text takes its room from the space between the lines, not from the bar below.
func _squeeze(v: VBoxContainer) -> void:
	var gap := 5
	while is_instance_valid(v) and gap > 1 and _info.get_combined_minimum_size().y > INFO_HIGH:
		gap -= 1
		v.add_theme_constant_override("separation", gap)
	if is_instance_valid(v):
		_info.reset_size()

func _way(name_: String, text: String) -> Control:
	var r := Ui.rich("[color=#85deb1]%s.[/color] %s" % [name_, text])
	r.custom_minimum_size.x = 288
	return r

## The loadout: what is in the bag, and a way to pack another one.
func _bag() -> Control:
	var all: Array = TtProfile.loadouts(_class)
	var mine: Dictionary = all[0] if not all.is_empty() else {}
	for l: Dictionary in all:
		if l.chosen and not _shared():
			mine = l
	var r := MenuKit.hbox(7)
	if mine.is_empty():
		return r
	var i := RelicIcon.make(mine.relic)
	i.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(i)
	var t := Ui.rich("[color=#f4d069]%s.[/color] %s" % [mine.relic.name, mine.relic.text])
	t.custom_minimum_size.x = 184
	t.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(t)
	r.add_child(MenuKit.gap())
	var b := Ui.button("Loadout", _loadouts, 74)
	b.icon = Assets.loadout(mine.id)
	b.size_flags_vertical = SIZE_SHRINK_CENTER
	Ui.tip(b, func() -> Array: return [{"title": mine.name, "text": mine.text}])
	r.add_child(b)
	return r

func _loadouts() -> void:
	if _me().get("ready", false):
		Ui.toast("Unready first to pack again.")
		return
	var d := LoadoutPicker.new().with(_class, _shared())
	Ui.open(d)
	await d.closed
	if is_inside_tree():
		_fill_info(MenuKit.hero(_class))

# ------------------------------------------------------------------ bottom: difficulty, party, go

func _refresh() -> void:
	if not is_node_ready():
		return
	for c in _head.get_children().slice(2):
		_head.remove_child(c)
		c.queue_free()
	_head.add_child(MenuKit.gap())
	var free := not in_room() and _mode == "solo"
	var word := "Choose your climber"
	if in_room() and not _alone():
		word = "The party gathers"
	elif not in_room() and _mode in ["join", "quick"]:
		word = "Join room %s" % _with.get("code", "") if _mode == "join" else "Quick Play"
	(_head.get_child(1) as Label).text = word
	if free and _shared():
		_head.add_child(Ui.button("Leaderboard", func() -> void: Net.visit("leaderboard", {"back": _climb.to_lower(), "board": _climb}), 90))
	if free:
		_head.add_child(_climb_button())
	elif in_room() and _climb != "Standard":
		_head.add_child(_climb_plate())
	if _alone():
		_head.add_child(_offer())
	elif in_room():
		# A room code leads nowhere while the game is on this computer only.
		_head.add_child(_online_plate() if Online.by_code() else _offer() if Client.is_local() and not Client.is_lan() else _code_plate())
	MenuKit.clear(_bottom)
	var bar := Ui.panel("panel_dark")
	bar.position = Vector2(8, 0)
	bar.custom_minimum_size = Vector2(624, 90)
	_bottom.add_child(bar)
	var row := MenuKit.hbox(10)
	bar.add_child(row)
	if _alone():
		_solo_row(row, true)
	elif in_room():
		row.add_child(_party())
		row.add_child(MenuKit.gap())
		if _climb in ["Standard", "Endless"]:
			row.add_child(_difficulty(140, is_host()))
		else:
			row.add_child(_rule_box(140))
	else:
		match _mode:
			"solo":
				_solo_row(row, false)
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

func _solo_row(row: HBoxContainer, room: bool) -> void:
	match _climb:
		"Daily", "Weekly":
			row.add_child(_board_choice(room))
			row.add_child(MenuKit.gap())
			if _climb == "Weekly" or room:
				row.add_child(_rule_box(130))
		"Custom":
			row.add_child(_rule_box(290))
			row.add_child(MenuKit.gap())
			var seed_ := _room_seed() if room else str(_rules.get("seed", ""))
			if seed_ != "":
				var v := MenuKit.vbox(0)
				v.size_flags_vertical = SIZE_SHRINK_CENTER
				v.add_child(Ui.label("Seed", "text", MenuKit.SOFT))
				v.add_child(Ui.label(seed_, "text", Pal.GOLD))
				row.add_child(v)
		_:
			row.add_child(_difficulty(300, true))
			row.add_child(MenuKit.gap())
			if not room:
				row.add_child(_seed_box())

func _climb_button() -> Button:
	var m := MenuKit.mode(_climb)
	var b := Ui.button(m.name, _choose_climb, 116)
	b.icon = Assets.tex("ui/%s.png" % m.icon)
	b.name = "Climb"
	b.disabled = _busy
	Ui.tip(b, func() -> Array: return [{"title": m.name, "text": m.line + "\nPress to climb another way."}])
	return b

func _climb_plate() -> Control:
	var m := MenuKit.mode(_climb)
	var h := MenuKit.hbox(4)
	h.mouse_filter = MOUSE_FILTER_STOP
	var i := Ui.icon(Assets.tex("ui/%s.png" % m.icon))
	i.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(i)
	h.add_child(Ui.label(m.name, "text", Pal.TEAL, 2))
	Ui.tip(h, func() -> Array: return [{"title": m.name, "text": m.line}])
	return h

func _board_choice(room: bool) -> Control:
	var v := MenuKit.vbox(3)
	v.size_flags_vertical = SIZE_SHRINK_CENTER
	var wide := 330 if _climb == "Weekly" or room else 470
	if _climb == "Daily":
		v.add_child(MenuKit.para("One mountain a day, the same for everybody. Three twists change the rules; you see them once you set out. Today: %s." % str(TtProfile.daily_seed()).trim_prefix("DAILY-"), wide))
	else:
		var w: Dictionary = TtProfile.weekly()
		var best: Variant = w.get("best_solo")
		var so := "Not climbed yet." if int(w.get("attempts", 0)) == 0 else ("Best alone: %d." % best.score if best != null else "Climbed %d times." % w.attempts)
		v.add_child(MenuKit.para("The same three rules for everybody, all week. Climb as often as you like: the best one counts. %s left. %s" % [MenuKit.until(int(w.get("ends_at", 0))), so], wide))
	if not room:
		var c := CheckBox.new()
		c.text = "Climb online, for the leaderboard" if Net.has_server() else "Climb online: no online server is set"
		c.disabled = not Net.has_server()
		c.button_pressed = _online_daily()
		c.toggled.connect(func(on: bool) -> void: TtProfile.set_setting("daily_online", on))
		if c.disabled:
			Ui.tip(c, func() -> Array: return [{"title": "", "text": Net.NO_SERVER}])
		v.add_child(c)
	return v

func _online_daily() -> bool:
	return Net.has_server() and bool(TtProfile.setting("daily_online", true))

## The daily or weekly on the server, where the leaderboard is. Without an answer it is climbed here.
func _board_room() -> void:
	var climb := _climb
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
		_busy = Client.play_solo_with(_class, {"mode": climb})
		Ui.toast("The leaderboard does not answer. Climbing without it.")
	else:
		Client.create_room_with(_class, {"mode": climb})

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

## The one code friends need, wherever they are. The room code would only confuse.
func _online_plate() -> Control:
	var h := MenuKit.hbox(6)
	var host := Online.host()
	var status := str(host.get("status", "online"))
	if Client.is_lan():
		h.add_child(_near())
	if host.is_empty():
		_way_plate(h)
	elif status != "online":
		var w := Ui.label(Online.word(host), "text", Online.color(status), 2)
		if str(host.get("error", "")) != "":
			w.mouse_filter = MOUSE_FILTER_STOP
			Ui.tip(w, func() -> Array: return [{"title": "", "text": host.error}])
		h.add_child(w)
	var code := Online.code()
	# There is no room for both words.
	if status == "online" and not host.is_empty() and Online.hides_all():
		var r := Ui.label("IP hidden", "text", MenuKit.SOFT, 2)
		r.mouse_filter = MOUSE_FILTER_STOP
		Ui.tip(r, func() -> Array: return [{"title": "", "text": Online.HIDDEN}])
		h.add_child(r)
	if code != "":
		h.add_child(_big(code, Pal.GOLD if status == "online" else Pal.DIM))
		h.add_child(Online.copy_button(Online.code))
	if not host.is_empty():
		var b := Online.host_button("Friends", 56)
		b.size_flags_vertical = SIZE_SHRINK_CENTER
		h.add_child(b)
	return h

func _offer() -> Button:
	var b := Online.host_button("Host online", 90)
	b.name = "HostOnline"
	return b

func _way_plate(h: Control) -> void:
	_way_label = Ui.label(Online.way(Online.guest()), "text", MenuKit.SOFT, 2)
	_way_label.mouse_filter = MOUSE_FILTER_STOP
	Ui.tip(_way_label, func() -> Array: return [{"title": "", "text": Online.way_help(Online.guest())}])
	h.add_child(_way_label)

func _near() -> Control:
	var near := Ui.icon(Assets.tex("ui/nearby.png"))
	near.size_flags_vertical = SIZE_SHRINK_CENTER
	near.mouse_filter = MOUSE_FILTER_STOP
	Ui.tip(near, func() -> Array: return [{"title": "Seen nearby", "text": "Everybody on this network has this game in their list under Join a Game." + ("" if Online.by_code() else " Address and code work too.")}])
	return near

## The big letters may stand taller than the bar without pushing it down.
func _big(code: String, color: Color) -> Control:
	var slot := Control.new()
	slot.custom_minimum_size = Vector2(Ui.font("huge").get_string_size(code, HORIZONTAL_ALIGNMENT_LEFT, -1, 32).x, 24)
	var l := Ui.label(code, "huge", color, 4)
	l.position = Vector2(0, -7)
	slot.add_child(l)
	return slot

func _code_plate() -> Control:
	var h := MenuKit.hbox(6)
	if not Online.guest().is_empty():
		_way_plate(h)
	if is_host() and not Client.is_local():
		var c := CheckBox.new()
		c.text = "Public"
		c.button_pressed = _lobby["public"]
		c.toggled.connect(func(on: bool) -> void: Client.set_public(on))
		h.add_child(c)
	elif Client.is_lan():
		h.add_child(_near())
	if Client.is_local() and str(Client.lan_address()) != "":
		h.add_child(Ui.label("Address %s" % Client.lan_address(), "text", MenuKit.SOFT, 2))
	h.add_child(Ui.label("Room code", "text", MenuKit.SOFT, 2))
	h.add_child(_big(_lobby.code, Pal.GOLD))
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
		if i < _lobby.players.size() and int(_lobby.players[i].id) != Client.player_id() and PartyDialog.may():
			var x := Ui.button("", PartyDialog.remove.bind(_lobby.players[i]))
			x.name = "Remove%d" % i
			x.theme_type_variation = "Flat"
			x.icon = Assets.tex("ui/close.png")
			x.size_flags_horizontal = SIZE_SHRINK_END
			x.size_flags_vertical = SIZE_SHRINK_BEGIN
			Ui.tip(x, func() -> Array: return [{"title": "", "text": "Remove %s from the party." % _lobby.players[i].name if i < _lobby.players.size() else ""}])
			p.add_child(x)
		if i == _lobby.players.size() and Client.is_lan() and not Online.on_air():
			var b := Online.host_button("Host\nonline", 62)
			b.name = "HostOnline"
			b.size_flags_vertical = SIZE_EXPAND_FILL
			v.add_child(b)
			continue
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
