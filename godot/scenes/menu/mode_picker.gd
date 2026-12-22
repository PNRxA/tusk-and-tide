class_name ModePicker
extends Modal
## The ways to climb, side by side; one press picks one. `closed` carries its id ("Standard", "Daily"...) or null.
## `Ui.open(ModePicker.new().with(true))` for a party.

const CARD := Vector2(118, 236)
var _cards := {}

func with(together := false) -> ModePicker:
	(get_child(0) as ColorRect).color.a = 0.88
	frame.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	body.add_theme_constant_override("separation", 10)
	var t := Ui.label("How will you all climb?" if together else "How will you climb?", "title", Pal.GOLD, 4)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	var row := MenuKit.hbox(6)
	body.add_child(row)
	var items: Array[Control] = []
	for id: String in MenuKit.MODES:
		var c := _card(id, together)
		_cards[id] = c
		row.add_child(c)
		items.append(c)
	var back := Ui.button("Back", cancel, 70)
	back.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.add_child(back)
	var foot: Array[Control] = [back]
	MenuKit.wire(items, items.size(), foot, back)
	set_meta("first_focus", items[0])
	return self

static func open(id: String) -> bool:
	return bool(TtProfile.mode_allowed(id))

func _card(id: String, together: bool) -> Button:
	var m := MenuKit.mode(id)
	var free := open(id)
	var b := MenuKit.plaque(CARD, func() -> void: _pick(id))
	b.toggle_mode = false
	b.add_theme_stylebox_override("pressed", Ui.box("panel"))
	var hold := Control.new()
	hold.clip_contents = true
	hold.position = Vector2(5, 5)
	hold.size = Vector2(CARD.x - 10, 72)
	hold.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(hold)
	var pic := Ui.icon(Assets.bg(m.bg if Assets.has("bg/%s.png" % m.bg) else "act4"))
	pic.position = -(m.at as Vector2)
	pic.modulate = Color.WHITE if free else Color(0.4, 0.38, 0.55)
	hold.add_child(pic)
	var line := ColorRect.new()
	line.color = Pal.GOLD_DARK if free else Color("382f41")
	line.position = Vector2(5, 77)
	line.size = Vector2(CARD.x - 10, 1)
	line.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(line)
	var v := MenuKit.vbox(4)
	v.position = Vector2(9, 84)
	v.size = Vector2(CARD.x - 18, CARD.y - 92)
	v.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(v)
	var head := MenuKit.hbox(5)
	head.mouse_filter = MOUSE_FILTER_IGNORE
	var ic := Ui.icon(Assets.tex("ui/%s.png" % m.icon))
	ic.size_flags_vertical = SIZE_SHRINK_CENTER
	head.add_child(ic)
	head.add_child(Ui.label(str(m.name).trim_suffix(" Climb"), "title", Pal.GOLD if free else Pal.DIM))
	v.add_child(head)
	v.add_child(MenuKit.para(m.line, CARD.x - 18, "text", Pal.TEXT if free else Pal.DIM))
	var low := MenuKit.gap()
	low.size_flags_vertical = SIZE_EXPAND_FILL
	v.add_child(low)
	var note := _status(id, together)
	if note[0] != "":
		var n := MenuKit.hbox(4)
		n.mouse_filter = MOUSE_FILTER_IGNORE
		if not free:
			var l := Ui.icon(Assets.tex("ui/lock_small.png"))
			l.size_flags_vertical = SIZE_SHRINK_CENTER
			n.add_child(l)
		n.add_child(MenuKit.para(note[0], CARD.x - (18 if free else 36), "text", note[1]))
		v.add_child(n)
	return b

## A word about how things stand: [text, colour].
func _status(id: String, together: bool) -> Array:
	match id:
		"Standard":
			if int(TtProfile.lifetime().runs) == 0:
				return ["Start here.", Pal.GREEN]
		"Daily":
			return ["Done for today", Pal.GREEN] if TtProfile.daily_done() and not together else ["New every midnight, UTC", MenuKit.SOFT]
		"Weekly":
			var w: Dictionary = TtProfile.weekly()
			var best: Variant = w.get("best_party" if together else "best_solo")
			var left := "%s left" % MenuKit.until(int(w.get("ends_at", 0)))
			return ["Best %d\n%s" % [best.score, left], Pal.TEAL] if best != null else [left, MenuKit.SOFT]
		"Custom":
			var best: Variant = TtProfile.custom().get("best")
			return ["Best %d" % best.score, Pal.TEAL] if best != null else ["No feats here, just fun", MenuKit.SOFT]
		"Endless":
			if not open(id):
				return ["Win any climb but Custom to open it", MenuKit.SOFT]
			var n := int(TtProfile.endless().best_loop)
			return ["Best: loop %d" % n, Pal.TEAL] if n > 0 else ["Unclimbed", MenuKit.SOFT]
	return ["", MenuKit.SOFT]

func _pick(id: String) -> void:
	if not open(id):
		Audio.sfx("ui_error")
		Ui.toast("Reach the summit once, in any climb but Custom. Then the mountain goes on.")
		return
	close(id)
