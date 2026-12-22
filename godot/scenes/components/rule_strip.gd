class_name RuleStrip
extends HFlowContainer
## The rules of a run as a row of small pictures. `RuleStrip.make(view.twists, 140)`; each explains itself.

static func make(twists: Array, width: int, most := 99) -> RuleStrip:
	var s := RuleStrip.new()
	s.custom_minimum_size.x = width
	s.mouse_filter = MOUSE_FILTER_IGNORE
	s.add_theme_constant_override("h_separation", 4)
	s.add_theme_constant_override("v_separation", 4)
	for i in twists.size():
		if i >= most - 1 and twists.size() > most:
			var l := Ui.label("+%d" % (twists.size() - i), "text", MenuKit.SOFT, 2)
			l.mouse_filter = MOUSE_FILTER_STOP
			var rest := twists.slice(i)
			Ui.tip(l, func() -> Array: return sections(rest))
			s.add_child(l)
			break
		s.add_child(icon(twists[i]))
	return s

## The same in one line, for a bar.
static func line(twists: Array, most := 4) -> HBoxContainer:
	var h := MenuKit.hbox(3)
	h.mouse_filter = MOUSE_FILTER_IGNORE
	var fits := twists.size() if twists.size() <= most else most - 1
	for i in fits:
		var c := icon(twists[i])
		c.size_flags_vertical = SIZE_SHRINK_CENTER
		h.add_child(c)
	if fits < twists.size():
		var l := Ui.label("+%d" % (twists.size() - fits), "text", MenuKit.SOFT, 2)
		l.mouse_filter = MOUSE_FILTER_STOP
		l.size_flags_vertical = SIZE_SHRINK_CENTER
		var rest := twists.slice(fits)
		Ui.tip(l, func() -> Array: return sections(rest))
		h.add_child(l)
	return h

static func icon(t: Dictionary) -> Control:
	var c := Ui.icon(Assets.modifier(str(t.get("id", "")), t.get("toll", false)), Vector2(16, 16))
	c.mouse_filter = MOUSE_FILTER_STOP
	if int(t.get("count", 1)) > 1:
		var n := Ui.label(str(t.count), "text", Pal.WHITE, 4)
		n.position = Vector2(9, 5)
		n.mouse_filter = MOUSE_FILTER_IGNORE
		c.add_child(n)
	Ui.tip(c, func() -> Array: return [section(t)])
	return c

static func feel(t: Dictionary) -> Color:
	var f := str(t.get("feel", Game.content("modifiers", str(t.get("id", ""))).get("feel", "Strange")))
	return Pal.FEEL.get(f, Pal.TEAL)

static func section(t: Dictionary) -> Dictionary:
	var n := int(t.get("count", 1))
	return {"title": str(t.name) + (" x%d" % n if n > 1 else ""), "text": t.text, "color": feel(t), "icon": Assets.modifier(str(t.get("id", "")), t.get("toll", false))}

## Tooltip sections for a whole list; a long one ends in a count.
static func sections(twists: Array, most := 7) -> Array:
	var out := twists.slice(0, most if twists.size() <= most else most - 1).map(section)
	if twists.size() > most:
		out.append({"title": "", "text": "And %d more." % (twists.size() - out.size()), "color": Pal.DIM})
	return out

## "+10%", "-5%".
static func pct(n: int) -> String:
	return "%+d%%" % n
