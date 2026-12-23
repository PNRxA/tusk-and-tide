class_name RelicList
extends Modal
## Everything somebody carries, one under the other: `Ui.open(RelicList.new().with("Kite's Relics", relics))`.

var _scroll: ScrollContainer

func with(title: String, relics: Array) -> RelicList:
	name = "RelicList"
	body.add_child(Ui.label("%s (%d)" % [title, relics.size()], "title", Pal.GOLD))
	_scroll = MenuKit.scroll(Vector2(430, 240))
	body.add_child(_scroll)
	var v := MenuKit.vbox(2)
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	_scroll.add_child(v)
	for r: Dictionary in relics:
		var p := Ui.panel("panel_dark")
		p.focus_mode = FOCUS_ALL
		p.focus_entered.connect(func() -> void: p.self_modulate = Color(1.5, 1.35, 1.1))
		p.focus_exited.connect(func() -> void: p.self_modulate = Color.WHITE)
		var h := MenuKit.hbox(8)
		p.add_child(h)
		var i := RelicIcon.make(r)
		i.size_flags_vertical = SIZE_SHRINK_CENTER
		h.add_child(i)
		var t := Ui.rich("[color=#%s]%s.[/color] %s" % [Pal.of_rarity(r.rarity).to_html(false), r.name, r.text])
		t.custom_minimum_size.x = 370
		h.add_child(t)
		v.add_child(p)
	var b := Ui.button("Close", cancel, 90)
	b.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.add_child(b)
	set_meta("first_focus", v.get_child(0) if v.get_child_count() > 0 else b)
	return self
