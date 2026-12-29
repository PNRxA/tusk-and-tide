extends RoomBase
## The end of a run: score, who did what, what it unlocked, and the way on.

var _left: VBoxContainer
var _again: Button
var _speed := 1.0

func _build() -> void:
	if room.get("ending") != null:
		_epilogue()
	else:
		_results()

## The last chapter comes first and has the evening to itself.
func _epilogue() -> void:
	var black := ColorRect.new()
	black.color = Color.BLACK
	black.set_anchors_preset(PRESET_FULL_RECT)
	add_child(black)
	await get_tree().process_frame
	var d := EndingScreen.new().with(room.ending)
	Ui.open(d)
	await d.closed
	if not is_inside_tree():
		return
	var m: Dictionary = TtProfile.morning()
	if m.open and not m.seen:
		TtProfile.set_morning_seen()
		var e := EndingScreen.new().with({"id": "morning", "name": m.name, "title": "", "pages": m.pages})
		Ui.open(e)
		await e.closed
		if not is_inside_tree():
			return
	black.queue_free()
	Audio.music("victory", 1.0)
	_results()
	Ui.focus_first(self) if Ui.has_method("focus_first") else _again.grab_focus()

func _results() -> void:
	var win: bool = room.victory
	add_child(MenuKit.bg("victory" if win else "defeat", 0.0 if win else 0.1))
	add_child(MenuKit.motes("motes" if win else "snow", 34))
	var s: Dictionary = room.summary
	var loop := int(s.get("loop", 0))
	var rest: bool = win and loop > 0
	var head := ("A Good Place to Rest" if rest else "Dawn") if win else "The Climb Ends"
	MenuKit.centered(self, head, Vector2(320, 12), "huge", Pal.GOLD if win else Pal.PINK, 6, 500)
	var line := ("%s climbed. The next one will still be there tomorrow." % ("%d mountains" % _climbed(s) if _climbed(s) > 1 else "One mountain") if rest else Regions.dawn(str(s.get("region", Regions.of(view))))) if win else _epitaph(s)
	MenuKit.centered(self, line, Vector2(320, 48), "text", Pal.TEXT, 3, 620)
	var a := Ui.panel("panel")
	a.position = Vector2(8, 72)
	a.custom_minimum_size = Vector2(192, 240)
	add_child(a)
	_left = MenuKit.vbox(3)
	a.add_child(_left)
	_rise(a, 0.0)
	var b := Ui.panel("panel")
	b.position = Vector2(206, 72)
	b.custom_minimum_size = Vector2(426, 240)
	add_child(b)
	_rise(b, 0.12)
	_table(b, s)
	var foot := MenuKit.hbox(8)
	foot.position = Vector2(8, 326)
	foot.size = Vector2(624, 26)
	foot.alignment = BoxContainer.ALIGNMENT_END
	add_child(foot)
	var seed_ := Ui.button("Seed %s" % s.seed, func() -> void:
		DisplayServer.clipboard_set(s.seed)
		Ui.toast("Seed copied.", "good"))
	seed_.theme_type_variation = "Flat"
	seed_.add_theme_constant_override("outline_size", 2)
	seed_.add_theme_color_override("font_outline_color", Pal.INK)
	foot.add_child(seed_)
	foot.add_child(MenuKit.gap())
	foot.add_child(Ui.button("Back to Title", _title, 110))
	_again = Ui.button("Climb Again", _climb_again, 120)
	_again.theme_type_variation = "Primary"
	foot.add_child(_again)
	set_meta("first_focus", _again)
	Game.lobby_changed.connect(func(_l: Dictionary) -> void:
		if not _going:
			Ui.toast("The party is getting ready to climb again.", "good"))
	Client.error.connect(_on_error)
	Client.disconnected.connect(_on_end)
	Ui.tip(_again, func() -> Array: return [{"title": "", "text": "The party is no longer connected."}] if Client.state() == "offline" and not Game.offline_view else [])
	_count_up(s)
	tree_exiting.connect(func() -> void: TtProfile.clear_last_bond())

## The room may be gone by now; the results stay.
func _on_error(_code: String, _message: String) -> void:
	_going = false
	_again.disabled = false
	if Client.state() == "offline" and not Game.offline_view:
		_on_end("", "")

func _on_end(_code: String, _reason: String) -> void:
	_going = false
	_again.disabled = true

var _going := false

## Nobody waits for anybody here.
func _show_waiting() -> void:
	pass

## After a win the sunrise has the screen to itself for a moment.
func _linger() -> float:
	return 2.4 if room.victory and not Fx.reduced else 0.0

func _rise(p: Control, late: float) -> void:
	p.modulate.a = 0.0
	p.create_tween().tween_property(p, "modulate:a", 1.0, 0.25).set_delay(_linger() + late)

## Whole mountains: the one a victory ends on is not in `loop` yet.
func _climbed(s: Dictionary) -> int:
	return int(s.get("loop", 0)) + int(bool(room.victory))

func _epitaph(s: Dictionary) -> String:
	if s.get("killed_by") == null:
		return "The Spine keeps its secrets for another day."
	return "Beaten on floor %d%s by %s." % [s.floors, ", in loop %d," % s.loop if int(s.get("loop", 0)) > 0 else "", s.killed_by]

func _climb_again() -> void:
	_going = true
	if Game.lobby.is_empty():
		_again.disabled = true
		if not Game.lobby_changed.is_connected(_to_lobby):
			Game.lobby_changed.connect(_to_lobby, CONNECT_ONE_SHOT)
		Client.return_to_lobby()
	else:
		Router.go("lobby", {"mode": "host"})

func _to_lobby(_l: Dictionary) -> void:
	Router.go("lobby", {"mode": "host"})

func _title() -> void:
	Net.leave()

# ------------------------------------------------------------------ score

func _row(name_: String, value: String, color := Pal.TEXT) -> Label:
	var h := MenuKit.hbox(4)
	h.add_child(Ui.label(name_, "text", MenuKit.SOFT))
	h.add_child(MenuKit.gap())
	var l := Ui.label(value, "text", color)
	h.add_child(l)
	_left.add_child(h)
	return l

func _count_up(s: Dictionary) -> void:
	var rows := [["Floors climbed", s.floors], ["Enemies beaten", s.enemies_slain], ["Elites beaten", s.elites_slain], ["Bosses beaten", s.bosses_slain]]
	if int(s.extinction) > 0:
		rows.append(["Extinction level", s.extinction])
	var climbed := _climbed(s)
	if climbed > 1 or int(s.get("loop", 0)) > 0:
		rows.append(["Mountains climbed", climbed])
	var mode := str(s.get("mode", "Daily" if s.daily else "Standard"))
	if mode != "Standard":
		var h := MenuKit.hbox(5)
		h.add_child(Ui.icon(Assets.tex("ui/%s.png" % MenuKit.mode(mode).icon)))
		h.add_child(Ui.label(MenuKit.mode(mode).name, "text", Pal.TEAL))
		h.add_child(MenuKit.gap())
		if int(s.get("score_pct", 100)) != 100:
			h.add_child(Ui.label("%d%%" % s.score_pct, "text", Pal.TEAL))
		h.mouse_filter = MOUSE_FILTER_STOP
		Ui.tip(h, func() -> Array: return RuleStrip.sections(view.get("twists", [])))
		_left.add_child(h)
	var pace := 0.3 if Fx.reduced else 1.0
	await _after(_linger() + 0.5 * pace)
	for r in rows:
		var l := _row(r[0], "0")
		_roll_to(l, int(r[1]), 0.28 * pace)
		await _after(0.28 * pace)
		if not is_inside_tree():
			return
	_left.add_child(Ui.icon(Assets.tex("ui/divider.png"), Vector2(160, 9)))
	var t := MenuKit.hbox(4)
	t.add_child(Ui.label("Score", "title", Pal.GOLD))
	t.add_child(MenuKit.gap())
	var n := Ui.label("0", "huge", Pal.WHITE)
	t.add_child(n)
	_left.add_child(t)
	_roll_to(n, int(s.score), 0.9 * pace)
	await _after(0.9 * pace)
	if not is_inside_tree():
		return
	Audio.sfx("reward")
	Fx.burst(self, n.global_position + n.size / 2, [Pal.WHITE, Pal.GOLD, Pal.EMBER], {"count": 24, "speed": 100.0})
	var mine := str(me().get("class", "Dino"))
	var gain: Dictionary = TtProfile.last_bond()
	if not gain.is_empty() and int(gain.gained) > 0:
		var bar := BondBar.make(gain["class"], 170, gain.before.duplicate())
		_left.add_child(bar)
		MenuKit.enter(bar)
		if gain.unlocked.is_empty():
			bar.run_to(gain.after, 1.4 * pace)
		else:
			_celebrate(gain, bar)
	var stats: Dictionary = TtProfile.class_stats(mine)
	var notes := []
	if mode != "Custom" and int(stats.get("best_score", 0)) <= int(s.score) and int(s.score) > 0:
		notes.append(["New best for %s" % MenuKit.hero(mine).name, Pal.GOLD])
	# An endless climb can open several, one after the other: the last says it all.
	var opened := 0
	for r: Dictionary in Net.records:
		if r.kind == "extinction":
			opened = maxi(opened, int(r.value))
	if opened > 0:
		notes.append(["Extinction %d unlocked" % opened, Pal.RED_LIGHT])
	for r: Dictionary in Net.records:
		var said := ""
		match str(r.kind):
			"loop": said = "Furthest yet: loop %d" % r.value
			"weekly_solo", "weekly_party": said = "Best of the week"
			"custom": said = "Best custom climb"
			"endless": said = "Endless Climb is open"
		if said != "":
			notes.append([said, Pal.PURPLE if r.kind in ["loop", "endless"] else Pal.GOLD])
	for e: Dictionary in Net.earned:
		notes.append([e.name, Pal.TEAL])
	# As much as fits above the seed; the rest is in the tooltip of the last line.
	var fits := maxi(1, 12 - _left.get_child_count())
	if notes.size() > fits:
		var rest := notes.slice(fits - 1)
		notes = notes.slice(0, fits - 1)
		notes.append(["and %d more" % rest.size(), Pal.TEAL, rest.map(func(e: Array) -> String: return e[0])])
	for one: Array in notes:
		_note(one[0], one[1], one[2] if one.size() > 2 else [])

## A new Bond level gets its own moment.
func _celebrate(gain: Dictionary, bar: BondBar) -> void:
	await _after(0.6)
	if is_inside_tree() and not Ui.has_popup():
		var d := BondDialog.new().with(gain)
		Ui.open(d)
		await d.closed
	if is_instance_valid(bar):
		bar.show_state(gain.after)

func _note(text: String, color: Color, more := []) -> void:
	var h := MenuKit.hbox(4)
	if not more.is_empty():
		h.mouse_filter = MOUSE_FILTER_STOP
		Ui.tip(h, func() -> Array: return [{"title": "Also", "text": "\n".join(more)}])
	var i := Ui.icon(Assets.tex("ui/ready.png"))
	i.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(i)
	h.add_child(Ui.label(text, "text", color))
	_left.add_child(h)
	MenuKit.enter(h)

## A signal to wait for that goes with this screen. Waiting for a tween, a timer of the tree or a function that waits
## itself leaves something behind when the screen is left meanwhile.
func _after(time: float) -> Signal:
	var t := Timer.new()
	t.one_shot = true
	t.autostart = true
	t.wait_time = maxf(time, 0.01)
	t.timeout.connect(t.queue_free)
	add_child(t)
	return t.timeout

func _roll_to(l: Label, to: int, time: float) -> void:
	var t := l.create_tween()
	t.tween_method(func(v: float) -> void:
		var x := str(int(v))
		if x != l.text:
			l.text = x
			Audio.sfx("coin", -10.0), 0.0, float(to), time)
	t.tween_callback(func() -> void: l.text = str(to))

# ------------------------------------------------------------------ the party

func _more_relics(q: Dictionary, shown: int) -> Button:
	var b := Button.new()
	b.theme_type_variation = "Flat"
	b.text = "+%d" % (q.relics.size() - shown)
	b.name = "MoreRelics"
	for st in ["normal", "hover", "pressed", "focus", "hover_pressed", "disabled"]:
		var box := StyleBoxFlat.new()
		box.bg_color = Color("544857") if st in ["hover", "focus", "pressed"] else Color("382f41")
		b.add_theme_stylebox_override(st, box)
	b.custom_minimum_size = Vector2(34, 16)
	b.pressed.connect(func() -> void: Ui.open(RelicList.new().with("%s's Relics" % q.name, q.relics)))
	Ui.tip(b, func() -> Array: return [{"title": "%d more" % (q.relics.size() - shown), "text": ", ".join(q.relics.slice(shown).map(func(r: Dictionary) -> String: return r.name))}])
	return b

func _table(p: Control, s: Dictionary) -> void:
	var v := MenuKit.vbox(5)
	p.add_child(v)
	var solo: bool = s.players.size() == 1
	var many := false
	var best := {}
	for k in ["damage_dealt", "block_gained", "healing", "cards_played"]:
		best[k] = 0
		for q: Dictionary in s.players:
			best[k] = maxi(best[k], int(q[k]))
	for i in s.players.size():
		var q: Dictionary = s.players[i]
		var row := MenuKit.hbox(8)
		var pic := MenuKit.head(q["class"], Vector2(32, 32))
		pic.size_flags_vertical = SIZE_SHRINK_CENTER
		row.add_child(pic)
		var col := MenuKit.vbox(1)
		var top := MenuKit.hbox(6)
		top.add_child(Ui.label(q.name if not solo else MenuKit.hero(q["class"]).name, "title", Pal.PLAYER[i % 4] if not solo else Pal.of_class(q["class"])))
		col.add_child(top)
		var grid := GridContainer.new()
		grid.columns = 6 if solo else 10
		grid.add_theme_constant_override("h_separation", 4)
		grid.add_theme_constant_override("v_separation", 2)
		for e in [["Damage", "damage_dealt"], ["Block", "block_gained"], ["Cards", "cards_played"], ["Healed", "healing"], ["Hurt", "damage_taken"]]:
			grid.add_child(Ui.label(e[0], "text", Pal.DIM))
			var n := Ui.label(str(q[e[1]]), "text", Pal.GOLD if not solo and best.get(e[1], -1) == int(q[e[1]]) and int(q[e[1]]) > 0 else Pal.WHITE)
			grid.add_child(n)
		col.add_child(grid)
		row.add_child(col)
		row.add_child(MenuKit.gap())
		var d := Ui.button("Deck", func() -> void: Ui.show_cards("%s's Deck" % q.name, q.deck))
		d.size_flags_vertical = SIZE_SHRINK_CENTER
		row.add_child(d)
		v.add_child(row)
		if s.players.size() <= 3:
			var flow := HFlowContainer.new()
			# An endless climb collects a lot: two rows alone, one in a party, and the rest behind a "+12".
			var fit := 42 if solo else 21
			many = q.relics.size() > 21
			flow.add_theme_constant_override("h_separation", 3)
			var room_for: int = fit - 2 if q.relics.size() > fit else q.relics.size()
			for r: Dictionary in q.relics.slice(0, room_for):
				flow.add_child(RelicIcon.make(r))
			if q.relics.size() > room_for:
				flow.add_child(_more_relics(q, room_for))
			v.add_child(flow)
		if i < s.players.size() - 1:
			var line := ColorRect.new()
			line.color = Color("382f41")
			line.custom_minimum_size.y = 1
			v.add_child(line)
	if solo:
		v.add_child(Ui.icon(Assets.tex("ui/divider.png"), Vector2(400, 9)))
		var f := HFlowContainer.new()
		f.add_theme_constant_override("h_separation", 6)
		f.add_theme_constant_override("v_separation", 0)
		var counts := {}
		for c: Dictionary in s.players[0].deck:
			counts[c.name] = int(counts.get(c.name, 0)) + 1
		# As many lines as fit above the buttons, with room for "and more" on the last.
		var lines := 8 if many else 9
		var line := 1
		var used := 0.0
		for k: String in counts:
			var said := k if counts[k] == 1 else "%d %s" % [counts[k], k]
			var w := Ui.font("text").get_string_size(said, HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x + 6
			if used + w > (400 if line < lines else 340):
				if line == lines:
					f.add_child(Ui.label("and more", "text", Pal.DIM))
					break
				line += 1
				used = 0.0
			used += w
			f.add_child(Ui.label(said, "text", MenuKit.SOFT))
		v.add_child(f)
