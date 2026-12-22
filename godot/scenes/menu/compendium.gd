extends Control
## Everything met so far. What has not been met shows as a dark shape.

const TABS := ["Cards", "Relics", "Potions", "Bestiary", "Glossary"]
const POOLS := ["Dino", "Seal", "Hyrax", "Ptero", "Mammoth", "Duo", "Neutral", "All"]
const RARITY := ["Starter", "Common", "Uncommon", "Rare", "Boss", "Shop", "Event", "Special"]
const DARK := Color(0.09, 0.07, 0.17)

var _tab := ""
var _pool := "Dino"
var _find := ""
var _upgraded := false
var _tabs := {}
var _bar: HBoxContainer
var _page: Control
var _flow: Container
var _job := 0
var _count: Label

func _ready() -> void:
	Audio.music("title")
	add_child(MenuKit.bg("event", 0.6))
	var head := MenuKit.header("Compendium", _back)
	add_child(head)
	head.add_child(MenuKit.gap())
	for t in TABS:
		var b := MenuKit.tab(t, open_tab.bind(t), 66)
		head.add_child(b)
		_tabs[t] = b
	open_tab("Cards")

func open_tab(t: String) -> void:
	_tab = t
	_find = ""
	for k: String in _tabs:
		_tabs[k].set_pressed_no_signal(k == t)
	if _page:
		_page.queue_free()
	_page = Control.new()
	_page.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_page)
	_bar = MenuKit.hbox(4)
	_bar.position = Vector2(8, 34)
	_bar.size = Vector2(624, 22)
	_page.add_child(_bar)
	if t == "Cards":
		var group := ButtonGroup.new()
		for p in POOLS:
			var b := MenuKit.tab(MenuKit.hero(p).name if MenuKit.HEROES.has(p) else p, func() -> void:
				_pool = p
				_fill(), 34 if p == "Duo" else 45)
			b.button_group = group
			b.set_pressed_no_signal(p == _pool)
			_bar.add_child(b)
		var up := MenuKit.tab("Upgraded", Callable(), 60)
		up.set_pressed_no_signal(_upgraded)
		up.toggled.connect(func(on: bool) -> void:
			_upgraded = on
			_fill())
		_bar.add_child(up)
	_bar.add_child(MenuKit.gap())
	_count = Ui.label("", "text", MenuKit.SOFT, 2)
	_count.size_flags_vertical = SIZE_SHRINK_CENTER
	_bar.add_child(_count)
	var find := LineEdit.new()
	find.placeholder_text = "Search"
	find.custom_minimum_size.x = 110
	find.clear_button_enabled = true
	find.text_changed.connect(func(s: String) -> void:
		_find = s.to_lower().strip_edges()
		_fill())
	_bar.add_child(find)
	_fill()

func _fill() -> void:
	_job += 1
	for c in _page.get_children():
		if c != _bar:
			c.queue_free()
	match _tab:
		"Cards": _cards()
		"Relics": _things("relics", "relic")
		"Potions": _things("potions", "potion")
		"Bestiary": _beasts()
		"Glossary": _glossary()

func _scroller(at: Vector2, size_: Vector2) -> ScrollContainer:
	var s := MenuKit.scroll(size_)
	s.position = at
	_page.add_child(s)
	return s

func _hit(words: Array) -> bool:
	if _find == "":
		return true
	for w in words:
		if Ui.plain(str(w)).to_lower().contains(_find):
			return true
	return false

func _tally(seen: int, of: int) -> void:
	_count.text = "%d of %d found" % [seen, of]

# ------------------------------------------------------------------ cards

func _cards() -> void:
	var job := _job
	var list := []
	var seen := 0
	for e: Dictionary in TtContent.all("cards"):
		if _pool == "Duo" and e.base.get("duo") == null:
			continue
		if not _pool in ["All", "Duo"] and e.base.pool != _pool:
			continue
		var known := TtProfile.is_seen("cards", e.base.id)
		if _find != "" and not (known and _hit([e.base.name, e.base.text, e.base.kind, e.base.rarity, " ".join(PackedStringArray(e.base.tags))])):
			continue
		seen += int(known)
		list.append([e, known])
	_tally(seen, list.size())
	list.sort_custom(func(a: Array, b: Array) -> bool:
		var x := RARITY.find(a[0].base.rarity)
		var y := RARITY.find(b[0].base.rarity)
		return x < y if x != y else str(a[0].base.name) < str(b[0].base.name))
	var s := _scroller(Vector2(8, 62), Vector2(624, 292))
	var f := HFlowContainer.new()
	f.size_flags_horizontal = SIZE_EXPAND_FILL
	f.add_theme_constant_override("h_separation", 9)
	f.add_theme_constant_override("v_separation", 8)
	s.add_child(f)
	var n := 0
	for e in list:
		var c: Dictionary = e[0].upgraded if _upgraded and e[0].upgraded != null else e[0].base
		if e[1]:
			var v := CardView.make(c)
			v.hover_preview = true
			f.add_child(v)
			if _locked("cards", e[0], e[0].base) != "":
				_padlock(v, Vector2(66, 1))
		else:
			f.add_child(_unknown(_locked("cards", e[0], e[0].base)))
		n += 1
		if n % 14 == 0:
			await get_tree().process_frame
			if job != _job or not is_inside_tree():
				return

## What it takes to find this at all: "Bond 3 with Kite", or "" when it can already turn up.
func _locked(section: String, e: Dictionary, x: Dictionary) -> String:
	if int(e.get("unlock", 0)) == 0 or TtProfile.is_unlocked(section, x.id):
		return ""
	var pool := str(e.get("pool", x.get("pool", "")))
	return "Bond %d with %s" % [e.unlock, MenuKit.hero(pool).name if MenuKit.HEROES.has(pool) else "anybody"]

func _hint(lock: String) -> Array:
	if lock == "":
		return [{"title": "Not found yet", "text": "Come across it on a climb to read it here."}]
	return [{"title": lock, "icon": Assets.tex("ui/lock_small.png"), "color": Pal.PINK, "text": "Turns up once you are that close. Every climb adds to the Bond."}]

func _padlock(on: Control, at: Vector2) -> void:
	var l := Ui.icon(Assets.tex("ui/lock_small.png"))
	l.position = at
	on.add_child(l)

## Where a card would be, without giving it away.
func _unknown(lock := "") -> Control:
	var p := Ui.panel("panel_dark")
	p.custom_minimum_size = Vector2(78, 108)
	p.modulate = Color(0.8, 0.8, 0.9)
	Ui.tip(p, _hint.bind(lock))
	if lock != "":
		var v := MenuKit.vbox(4)
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.mouse_filter = MOUSE_FILTER_IGNORE
		var ic := Ui.icon(Assets.tex("ui/lock.png"), Vector2(32, 32))
		ic.size_flags_horizontal = SIZE_SHRINK_CENTER
		v.add_child(ic)
		var w := MenuKit.para(lock.replace(" with ", "\nwith "), 60, "text", MenuKit.SOFT)
		w.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		w.mouse_filter = MOUSE_FILTER_IGNORE
		v.add_child(w)
		p.add_child(v)
		return p
	var l := Ui.label("?", "huge", Color("4a3f63"))
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	p.add_child(l)
	return p

# ------------------------------------------------------------------ relics and potions

func _things(section: String, key: String) -> void:
	var s := _scroller(Vector2(8, 62), Vector2(624, 292))
	var v := MenuKit.vbox(6)
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(v)
	var by := {}
	var seen := 0
	var total := 0
	for e: Dictionary in TtContent.all(section):
		var x: Dictionary = e[key]
		var known := TtProfile.is_seen(section, x.id)
		if _find != "" and not (known and _hit([x.name, x.text])):
			continue
		total += 1
		seen += int(known)
		if not by.has(x.rarity):
			by[x.rarity] = []
		by[x.rarity].append([x, known, _locked(section, e, x)])
	_tally(seen, total)
	var order: Array = by.keys()
	order.sort_custom(func(a: String, b: String) -> bool: return RARITY.find(a) < RARITY.find(b))
	for r: String in order:
		v.add_child(Ui.label(r, "title", Pal.of_rarity(r), 3))
		var f := HFlowContainer.new()
		f.add_theme_constant_override("h_separation", 4)
		f.add_theme_constant_override("v_separation", 4)
		v.add_child(f)
		for e in by[r]:
			var plate := Ui.panel("slot")
			plate.custom_minimum_size = Vector2(44, 44)
			var ic: Control = RelicIcon.make(e[0], 2) if key == "relic" else PotionIcon.make(e[0], 2)
			ic.size_flags_horizontal = SIZE_SHRINK_CENTER
			ic.size_flags_vertical = SIZE_SHRINK_CENTER
			if not e[1]:
				ic.modulate = DARK
				ic.mouse_filter = MOUSE_FILTER_IGNORE
				Ui.tip(plate, _hint.bind(e[2]))
			plate.add_child(ic)
			if e[2] != "":
				var over := Control.new()
				over.mouse_filter = MOUSE_FILTER_IGNORE
				_padlock(over, Vector2(26, 26))
				plate.add_child(over)
			f.add_child(plate)

# ------------------------------------------------------------------ bestiary

func _beasts() -> void:
	var all: Array = TtContent.all("enemies")
	for e: Dictionary in all:
		if e.get("region") == null:	# called up by others, belongs nowhere
			e.region = Regions.home(int(e.act)) if e.act != null else ""
	var tiers := ["Normal", "Elite", "Boss", "Minion"]
	all.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if a.region != b.region:
			return Regions.order(a.region) < Regions.order(b.region)
		return tiers.find(a.tier) < tiers.find(b.tier) if a.tier != b.tier else str(a.name) < str(b.name))
	var under := Ui.panel("panel_dark")
	under.position = Vector2(8, 62)
	under.size = Vector2(170, 292)
	_page.add_child(under)
	var s := _scroller(Vector2(14, 68), Vector2(160, 280))
	var v := MenuKit.vbox(1)
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(v)
	var group := ButtonGroup.new()
	var region := "?"
	var seen := 0
	var total := 0
	var first := {}
	var first_b: Button
	for e: Dictionary in all:
		var known := TtProfile.is_seen("enemies", e.id)
		if _find != "" and not (known and _hit([e.name, e.lore])):
			continue
		total += 1
		seen += int(known)
		if e.region != region:
			region = e.region
			v.add_child(Ui.label(Regions.info(region).name if Regions.ALL.has(region) else "Elsewhere", "text", Pal.GOLD, 2))
		var b := Ui.button(e.name if known else "Unknown", _beast.bind(e, known))
		b.toggle_mode = true
		b.button_group = group
		b.theme_type_variation = "Flat"
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.clip_text = true
		b.custom_minimum_size = Vector2(146, 17)
		b.add_theme_color_override("font_color", {"Elite": Pal.EMBER, "Boss": Pal.RED_LIGHT}.get(e.tier, Pal.TEXT) if known else Color("8a7f98"))
		b.add_theme_color_override("font_pressed_color", Pal.WHITE)
		b.add_theme_stylebox_override("pressed", Ui.box("panel_dark"))
		v.add_child(b)
		if first.is_empty() or (known and not first[1]):
			first = {0: e, 1: known}
			first_b = b
	_tally(seen, total)
	if first_b:
		first_b.set_pressed_no_signal(true)
		_beast(first[0], first[1])

func _beast(e: Dictionary, known: bool) -> void:
	var old := _page.get_node_or_null("Beast")
	if old:
		old.name = "Old"
		old.queue_free()
	var box := Control.new()
	box.name = "Beast"
	box.mouse_filter = MOUSE_FILTER_IGNORE
	box.position = Vector2(182, 62)
	_page.add_child(box)
	var stage := Ui.panel("panel_dark")
	stage.size = Vector2(450, 162)
	stage.clip_contents = true
	box.add_child(stage)
	var back := Ui.icon(Assets.bg(Regions.bg(str(e.get("region", "")))))
	var holder := Control.new()
	holder.clip_contents = true
	holder.position = Vector2(3, 3)
	holder.size = Vector2(444, 156)
	box.add_child(holder)
	back.position = Vector2(-98, -130)
	back.modulate = Color(0.75, 0.75, 0.85) if known else Color(0.35, 0.33, 0.5)
	holder.add_child(back)
	MenuKit.shadow(holder, Vector2(222, 146), 96)
	var u := UnitSprite.make(e.id)
	u.position = Vector2(222, 148)
	if not known:
		u.modulate = DARK
	holder.add_child(u)
	if known:
		var hit := Button.new()
		hit.theme_type_variation = "Flat"
		hit.position = Vector2(142, 10)
		hit.size = Vector2(160, 140)
		hit.set_meta("silent", true)
		hit.focus_mode = FOCUS_NONE
		hit.pressed.connect(func() -> void: u.play(["attack", "hurt"].pick_random()))
		holder.add_child(hit)
	var p := Ui.panel("panel")
	p.position = Vector2(0, 166)
	p.custom_minimum_size = Vector2(450, 126)
	box.add_child(p)
	var s := MenuKit.scroll(Vector2(426, 102))
	p.add_child(s)
	var v := MenuKit.vbox(3)
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(v)
	if not known:
		v.add_child(Ui.label("Unknown", "title", Pal.DIM))
		v.add_child(MenuKit.para(_whereabouts(e), 410, "text", MenuKit.SOFT))
		return
	var top := MenuKit.hbox(8)
	top.add_child(Ui.label(e.name, "title", {"Elite": Pal.EMBER, "Boss": Pal.RED_LIGHT}.get(e.tier, Pal.WHITE)))
	top.add_child(MenuKit.gap())
	top.add_child(Ui.icon(Assets.tex("ui/hp.png")))
	top.add_child(Ui.label("%d-%d" % [e.hp[0], e.hp[1]] if e.hp[0] != e.hp[1] else str(e.hp[0]), "text"))
	for st: Dictionary in e.statuses:
		top.add_child(StatusIcon.make(st))
	v.add_child(top)
	v.add_child(MenuKit.para(e.lore, 410, "text", MenuKit.SOFT))
	for m: Dictionary in e.moves:
		var t := Ui.rich("[color=#fcbb41]%s.[/color] %s" % [m.name, m.text])
		t.custom_minimum_size.x = 410
		v.add_child(t)

## A hint for whoever has not met it.
func _whereabouts(e: Dictionary) -> String:
	var region := str(e.get("region", ""))
	if not Regions.ALL.has(region):
		return "It comes when something else calls. Nobody has come back with a better description."
	var r := Regions.info(region)
	var how: String = {"Elite": "One of the horned skulls on the map of %s.", "Boss": "Waits at the very end of %s.", "Minion": "Never seen alone. Somebody in %s keeps it company."}.get(e.tier, "Lives in %s.")
	return how % r.name + (" That is act %d." % r.act if region in Regions.HOME else " That is act %d, but not every climb goes that way." % r.act)

# ------------------------------------------------------------------ glossary

func _glossary() -> void:
	var s := _scroller(Vector2(8, 62), Vector2(624, 292))
	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 4)
	g.add_theme_constant_override("v_separation", 4)
	s.add_child(g)
	var n := 0
	var all := []
	for sec in ["keywords", "statuses"]:
		for e: Dictionary in TtContent.all(sec):
			all.append([sec, e])
	all.sort_custom(func(a: Array, b: Array) -> bool: return str(a[1].name) < str(b[1].name))
	for x in all:
		var e: Dictionary = x[1]
		if not _hit([e.name, e.text]):
			continue
		n += 1
		var p := Ui.panel("panel_dark")
		p.custom_minimum_size = Vector2(304, 40)
		p.focus_mode = FOCUS_ALL
		var h := MenuKit.hbox(8)
		p.add_child(h)
		var path := "%s/%s.png" % [x[0], e.id]
		if not Assets.has(path):
			path = "ui/%s.png" % e.id
		var ic := Ui.icon(Assets.tex(path), Vector2(16, 16))
		ic.size_flags_vertical = SIZE_SHRINK_CENTER
		h.add_child(ic)
		var v := MenuKit.vbox(0)
		h.add_child(v)
		v.add_child(Ui.label(e.name, "text", {"Buff": Pal.GREEN, "Debuff": Pal.RED_LIGHT}.get(e.get("kind", ""), Pal.GOLD)))
		var t := Ui.rich(e.text)
		t.custom_minimum_size.x = 250
		v.add_child(t)
		g.add_child(p)
	_count.text = "%d entries" % n

func _back() -> void:
	Router.go("title")

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel") and not Ui.has_popup():
		accept_event()
		_back()
