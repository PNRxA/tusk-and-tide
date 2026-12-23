extends Control
## What this player has done: per climber, every run, achievements.

var _page: Control
var _tabs := {}

func _ready() -> void:
	Audio.music("title")
	add_child(MenuKit.bg("event", 0.5))
	add_child(MenuKit.motes("motes", 16))
	var head := MenuKit.header(TtProfile.player_name() if TtProfile.player_name() != "" else "Profile", _back)
	add_child(head)
	# The row is full: a wide name gives way.
	var who: Label = head.get_child(1)
	who.clip_text = true
	who.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	who.custom_minimum_size.x = minf(124, ceilf(who.get_theme_font("font").get_string_size(who.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x) + 4)
	head.add_child(MenuKit.gap())
	for t in ["Climbers", "Runs", "Achievements"]:
		var b := MenuKit.tab(t, open_tab.bind(t), 82)
		head.add_child(b)
		_tabs[t] = b
	var j := Ui.button("Journal", func() -> void: Ui.open(Journal.new().with(str(TtProfile.setting("last_class", "Dino")))), 76)
	j.icon = Assets.tex("ui/journal.png")
	head.add_child(j)
	head.add_child(Ui.button("Boards", func() -> void: Net.visit("leaderboard", {"back": "profile"}), 60))
	open_tab("Climbers")

func open_tab(t: String) -> void:
	for k: String in _tabs:
		_tabs[k].set_pressed_no_signal(k == t)
	if _page:
		_page.queue_free()
	_page = Control.new()
	_page.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_page)
	match t:
		"Climbers": _climbers()
		"Runs": _runs()
		_: _achievements()

func _pair(into: Control, name_: String, value: String, color := Pal.WHITE) -> void:
	var h := MenuKit.hbox(4)
	h.add_child(Ui.label(name_, "text", MenuKit.SOFT))
	h.add_child(MenuKit.gap())
	h.add_child(Ui.label(value, "text", color))
	into.add_child(h)

func _climbers() -> void:
	var i := 0
	for c: String in MenuKit.CLASSES:
		var s: Dictionary = TtProfile.class_stats(c)
		var p := Ui.panel("panel")
		p.position = Vector2(6 + i * 126, 38)
		p.custom_minimum_size = Vector2(123, 236)
		_page.add_child(p)
		var v := MenuKit.vbox(2)
		p.add_child(v)
		var stage := Control.new()
		stage.custom_minimum_size = Vector2(100, 90)
		v.add_child(stage)
		MenuKit.shadow(stage, Vector2(50, 87), 60)
		var story: Dictionary = TtProfile.story(c)
		var u := UnitSprite.make(MenuKit.sprite({"class": c, "alt": story.get("alt", false)}))
		u.position = Vector2(50, 88)
		stage.add_child(u)
		var top := MenuKit.hbox(4)
		top.add_child(Ui.label(MenuKit.hero(c).name, "title", Pal.of_class(c)))
		top.add_child(MenuKit.gap())
		var st := StoryBook.stars(int(story.get("chapter", 0)), -1, Color("2f2636"), Color("5a4f73"))
		st.size_flags_vertical = SIZE_SHRINK_CENTER
		st.mouse_filter = MOUSE_FILTER_STOP
		Ui.tip(st, func() -> Array: return [{"title": story.get("name", "Story"), "text": "%d of 5 chapters told. The Journal has them." % int(story.get("chapter", 0))}])
		top.add_child(st)
		v.add_child(top)
		var title := str(story.get("title", ""))
		if title != "":
			var sub := Ui.label(title, "text", Pal.GOLD)
			sub.clip_text = true
			v.add_child(sub)
		v.add_child(BondBar.make(c, 100))
		_pair(v, "Won", "%d of %d" % [s.wins, s.runs] if int(s.runs) > 0 else "-")
		_pair(v, "Best score", str(s.best_score), Pal.GOLD)
		var loop := int(s.get("best_loop", 0))
		_pair(v, "Highest" if loop > 0 else "Highest floor", str(s.best_floor) + (", loop %d" % loop if loop > 0 else ""))
		_pair(v, "Extinction", str(s.max_extinction))
		MenuKit.enter(p, i)
		i += 1
	var l: Dictionary = TtProfile.lifetime()
	var p := Ui.panel("panel_dark")
	p.position = Vector2(6, 280)
	p.custom_minimum_size = Vector2(624, 72)
	_page.add_child(p)
	var g := GridContainer.new()
	g.columns = 5
	g.add_theme_constant_override("h_separation", 14)
	g.add_theme_constant_override("v_separation", 3)
	p.add_child(g)
	for e in [["Runs", l.runs], ["Wins", l.wins], ["Climbs together", l.coop_runs], ["Daily climbs", l.dailies],
			["This week", TtProfile.weekly().get("attempts", 0)], ["Floors climbed", l.floors], ["Enemies beaten", l.enemies], ["Elites beaten", l.elites], ["Bosses beaten", l.bosses],
			["Custom climbs", TtProfile.custom().get("runs", 0)], ["Damage dealt", l.damage], ["Block gained", l.block], ["HP healed", l.healing], ["Cards played", l.cards_played], ["Endless climbs", TtProfile.endless().runs]]:
		var c := MenuKit.vbox(0)
		c.custom_minimum_size.x = 108
		_pair(c, e[0], str(e[1]))
		g.add_child(c)

func _empty(text: String) -> void:
	MenuKit.centered(_page, text, Vector2(320, 170), "text", MenuKit.SOFT, 2, 500)

func _runs() -> void:
	var runs: Array = TtProfile.runs()
	if runs.is_empty():
		_empty("Finished climbs are written down here.")
		return
	var s := MenuKit.scroll(Vector2(624, 310))
	s.position = Vector2(8, 42)
	_page.add_child(s)
	var v := MenuKit.vbox(4)
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(v)
	for r: Dictionary in runs:
		v.add_child(_run(r))

func _run(r: Dictionary) -> Control:
	var p := Ui.panel("panel_dark")
	var h := MenuKit.hbox(8)
	p.add_child(h)
	h.add_child(MenuKit.head(r["class"], Vector2(32, 32)))
	var a := MenuKit.vbox(1)
	a.custom_minimum_size.x = 226
	h.add_child(a)
	var how := "Reached the dawn" if r.victory else ("Beaten by %s" % r.killed_by if r.get("killed_by") else "Turned back")
	var t := Ui.label(how, "text", Pal.GOLD if r.victory else Pal.TEXT)
	t.clip_text = true
	t.custom_minimum_size.x = 226
	a.add_child(t)
	var more := "Act %d, floor %d" % [r.act, r.floors]
	if int(r.extinction) > 0:
		more += ", Extinction %d" % r.extinction
	var note := MenuKit.mode_note(r)
	if note != "":
		more += ", " + note.trim_suffix(" Climb").to_lower()
	if int(r.get("loop", 0)) > 0:
		more = "Loop %d, " % r.loop + more.to_lower()
	a.add_child(Ui.label(more, "text", MenuKit.SOFT))
	var rel := MenuKit.hbox(1)
	rel.size_flags_vertical = SIZE_SHRINK_CENTER
	rel.custom_minimum_size.x = 150
	for i in mini(r.relics.size(), 8):
		rel.add_child(RelicIcon.make(Game.thing("relics", r.relics[i])))
	if r.relics.size() > 8:
		rel.add_child(Ui.label("+%d" % (r.relics.size() - 8), "text", MenuKit.SOFT))
	h.add_child(rel)
	h.add_child(MenuKit.gap())
	var sc := Ui.label(str(r.score), "title", Pal.WHITE)
	sc.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(sc)
	var d := Ui.button("Deck", func() -> void:
		var cards := []
		for c: Dictionary in r.deck:
			var e := Game.content("cards", c.id)
			if not e.is_empty():
				cards.append(e.upgraded if int(c.upgrades) > 0 and e.upgraded != null else e.base)
		Ui.show_cards("%s, floor %d" % [MenuKit.hero(r["class"]).name, r.floors], cards))
	d.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(d)
	return p

func _achievements() -> void:
	var all: Array = TtProfile.achievements()
	var got := all.filter(func(a: Dictionary) -> bool: return a.unlocked).size()
	var top := Ui.label("%d of %d" % [got, all.size()], "text", Pal.GOLD, 2)
	top.position = Vector2(12, 38)
	_page.add_child(top)
	var s := MenuKit.scroll(Vector2(624, 296))
	s.position = Vector2(8, 56)
	_page.add_child(s)
	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 4)
	g.add_theme_constant_override("v_separation", 4)
	s.add_child(g)
	for a: Dictionary in all:
		var p := Ui.panel("panel_dark")
		p.custom_minimum_size = Vector2(304, 46)
		p.modulate = Color.WHITE if a.unlocked else Color(0.72, 0.7, 0.8)
		p.focus_mode = FOCUS_ALL
		var h := MenuKit.hbox(8)
		p.add_child(h)
		var ic := Ui.icon(Assets.tex("ui/ready.png"))
		ic.size_flags_vertical = SIZE_SHRINK_CENTER
		ic.modulate = Color.WHITE if a.unlocked else Color(0.15, 0.13, 0.25)
		h.add_child(ic)
		var v := MenuKit.vbox(0)
		h.add_child(v)
		v.add_child(Ui.label(a.name, "text", Pal.GOLD if a.unlocked else Pal.TEXT))
		v.add_child(MenuKit.para(a.description, 206, "text", MenuKit.SOFT))
		if int(a.target) > 1 and not a.unlocked:
			h.add_child(MenuKit.gap())
			var n := Ui.label("%d/%d" % [a.progress, a.target], "text", Pal.TEAL)
			n.size_flags_vertical = SIZE_SHRINK_CENTER
			h.add_child(n)
		g.add_child(p)

func _back() -> void:
	Router.go("title")

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel") and not Ui.has_popup():
		accept_event()
		_back()
