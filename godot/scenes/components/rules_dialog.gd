class_name RulesDialog
extends Modal
## Reads out the rules of a run. With `ask`, the button says "Ready!" and `closed` carries true.

func with(title: String, twists: Array, score_pct: int, note := "", ask := false) -> RulesDialog:
	body.add_theme_constant_override("separation", 6)
	var top := MenuKit.hbox(8)
	top.add_child(Ui.label(title, "title", Pal.GOLD))
	top.add_child(MenuKit.gap())
	if score_pct > 0:
		top.add_child(Ui.label("Score %d%%" % score_pct, "title", Pal.TEAL))
	body.add_child(top)
	if note != "":
		body.add_child(MenuKit.para(note, 396, "text", MenuKit.SOFT))
	var s := MenuKit.scroll(Vector2(400, clampi(twists.size() * 41, 40, 226)))
	body.add_child(s)
	var v := MenuKit.vbox(3)
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	s.add_child(v)
	for t: Dictionary in twists:
		v.add_child(row(t, 386, twists.size() > 5))
	if twists.is_empty():
		v.add_child(MenuKit.para("No special rules.", 380, "text", Pal.DIM))
	var foot := MenuKit.hbox(8)
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	if ask:
		foot.add_child(Ui.button("Not yet", cancel, 80))
	var ok := Ui.button("Ready!" if ask else "Close", func() -> void: close(true), 90)
	ok.theme_type_variation = "Primary"
	foot.add_child(ok)
	body.add_child(foot)
	set_meta("first_focus", ok)
	return self

static func row(t: Dictionary, width: int, focus := false) -> Control:
	var p := Ui.panel("panel_dark")
	p.custom_minimum_size.x = width
	if focus:
		p.focus_mode = FOCUS_ALL	# so that keys can scroll the list
		p.focus_entered.connect(func() -> void: p.self_modulate = Color(1.7, 1.55, 1.75))
		p.focus_exited.connect(func() -> void: p.self_modulate = Color.WHITE)
	var h := MenuKit.hbox(8)
	p.add_child(h)
	var i := Ui.icon(Assets.modifier(str(t.get("id", "")), t.get("toll", false)), Vector2(16, 16))
	i.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(i)
	var v := MenuKit.vbox(0)
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	h.add_child(v)
	var n := int(t.get("count", 1))
	v.add_child(Ui.label(str(t.name) + (" x%d" % n if n > 1 else ""), "text", RuleStrip.feel(t)))
	v.add_child(MenuKit.para(t.text, width - 90))
	var each := int(t.get("score_pct", 0))
	if each != 0:
		var s := Ui.label(RuleStrip.pct(each * maxi(n, 1)), "text", MenuKit.SOFT)
		s.size_flags_vertical = SIZE_SHRINK_CENTER
		h.add_child(s)
	return p
