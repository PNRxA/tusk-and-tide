class_name HowToPlay
extends Modal
## A short, hands-on introduction. Opens by itself the first time.

var _at := 0
var _hold: Control
var _dots: HBoxContainer
var _next: Button
var _back: Button
var _title: Label

const TITLES := ["The Climb", "Play a Card", "Watch Their Plans", "Pick Your Path", "Better Together"]

func _init() -> void:
	super()
	body.add_theme_constant_override("separation", 6)
	_title = Ui.label("", "title", Pal.GOLD)
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(_title)
	_hold = PanelContainer.new()
	_hold.add_theme_stylebox_override("panel", Ui.box("panel_dark"))
	_hold.custom_minimum_size = Vector2(440, 214)
	body.add_child(_hold)
	var foot := MenuKit.hbox(10)
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	_back = Ui.button("Back", func() -> void: _go(_at - 1), 70)
	foot.add_child(_back)
	_dots = MenuKit.hbox(5)
	_dots.size_flags_vertical = SIZE_SHRINK_CENTER
	foot.add_child(_dots)
	_next = Ui.button("Next", func() -> void: _go(_at + 1), 70)
	_next.theme_type_variation = "Primary"
	foot.add_child(_next)
	body.add_child(foot)
	_go(0)

func close(result: Variant) -> void:
	TtProfile.set_setting("seen_howto", true)
	super(result)

func _go(i: int) -> void:
	if i >= TITLES.size():
		close(true)
		return
	_at = maxi(i, 0)
	_title.text = TITLES[_at]
	MenuKit.clear(_hold)
	var page := Control.new()
	_hold.add_child(page)
	[_climb, _card, _plans, _path, _party][_at].call(page)
	_back.disabled = _at == 0
	_next.text = "Let me play" if _at == TITLES.size() - 1 else "Next"
	MenuKit.clear(_dots)
	for k in TITLES.size():
		var r := ColorRect.new()
		r.custom_minimum_size = Vector2(6, 6)
		r.color = Pal.GOLD if k == _at else Color("5a4f73")
		_dots.add_child(r)

func _say(p: Control, text: String, pos: Vector2, width: float, color := Pal.TEXT) -> RichTextLabel:
	var r := Ui.rich(text, "text", color)
	r.position = pos
	r.size.x = width
	r.custom_minimum_size.x = width
	p.add_child(r)
	return r

func _unit(p: Control, id: String, pos: Vector2, flip := false) -> UnitSprite:
	var u := UnitSprite.make(id)
	u.position = pos
	if flip:
		u.scale.x = -1
	p.add_child(u)
	return u

func _climb(p: Control) -> void:
	_say(p, "A star has hung over the summit for sixty-six million years, half fallen. Lately it has started to move again.", Vector2(6, 4), 410)
	for e in [["dino", 40, "Rexa", "bites"], ["seal", 116, "Marlow", "waits"], ["hyrax", 200, "Pip", "calls family"], ["ptero", 286, "Kite", "dives"], ["mammoth", 374, "Hilda", "stomps"]]:
		_unit(p, e[0], Vector2(e[1], 126))
		var l := Ui.label("%s %s" % [e[2], e[3]], "text", Pal.of_class(e[0]))
		l.position = Vector2(e[1] - l.get_minimum_size().x / 2, 130).round()
		p.add_child(l)
	_say(p, "Climb the Spine: three acts of fights and strange meetings, then the [b]Long Night[/b] itself. Every fight won adds a card to your deck. When everyone is down, the climb is over, and the next one starts fresh.", Vector2(6, 152), 410)

func _demo_card(id: String) -> CardView:
	var c: Dictionary = Game.thing("cards", id).duplicate()
	c.playable = true
	return CardView.make(c)

func _card(p: Control) -> void:
	_say(p, "Each turn you draw five cards and get three [color=#f4d069]Energy[/color]. The number in the corner is a card's cost.", Vector2(6, 4), 410)
	var foe := _unit(p, "compy", Vector2(350, 134))
	var hp := Ui.label("14 HP", "text", Pal.RED_LIGHT)
	hp.position = Vector2(334, 138)
	p.add_child(hp)
	var tip := _say(p, "Try it: [b]click the card[/b].", Vector2(180, 90), 110)
	var v := _demo_card("bite")
	v.position = Vector2(60, 46)
	v.mouse_default_cursor_shape = CURSOR_POINTING_HAND
	v.glow = Pal.GOLD
	p.add_child(v)
	v.pressed.connect(func(_v: CardView) -> void:
		if v.has_meta("used"):
			return
		v.set_meta("used", true)
		v.glow = Color.TRANSPARENT
		Audio.sfx("card_play")
		var t := v.create_tween()
		t.tween_property(v, "position", Vector2(300, 30), 0.22).set_ease(Tween.EASE_IN)
		t.tween_property(v, "modulate:a", 0.0, 0.1)
		await t.finished
		Audio.sfx("hit_light")
		foe.play("hurt")
		foe.flash()
		Fx.float_text(p, Vector2(350, 90), "6", Pal.WHITE, "big")
		Fx.burst(p, Vector2(350, 112), [Pal.WHITE, Pal.RED_LIGHT, Pal.RED])
		hp.text = "8 HP"
		tip.text = "There. In a fight you can also drag a card onto its target.")
	_say(p, "Attacks hurt. Skills protect and prepare. Powers last all fight. At the end of your turn the rest of your hand is discarded, and new cards come next turn.", Vector2(6, 164), 410)

func _plans(p: Control) -> void:
	_say(p, "Enemies always show what they will do next, and the number is exactly what you would take.", Vector2(6, 4), 410)
	_unit(p, "mossback", Vector2(90, 122))
	var it := Ui.icon(Assets.intent("Attack"))
	it.position = Vector2(74, 48)
	p.add_child(it)
	var n := Ui.label("8", "title", Pal.WHITE, 3)
	n.position = Vector2(94, 46)
	p.add_child(n)
	var x := 176
	for e in [["Attack", "Attack"], ["Defend", "Block"], ["Buff", "Grows stronger"], ["Debuff", "Weakens you"]]:
		var i := Ui.icon(Assets.intent(e[0]))
		i.position = Vector2(x, 44 + 20 * (["Attack", "Defend", "Buff", "Debuff"].find(e[0])))
		p.add_child(i)
		var l := Ui.label(e[1])
		l.position = i.position + Vector2(24, 1)
		p.add_child(l)
	var b := Ui.icon(Assets.tex("ui/block.png"))
	b.position = Vector2(300, 60)
	p.add_child(b)
	_say(p, "[b]Block[/b] soaks up damage, but is gone when your next turn starts.", Vector2(300, 80), 120)
	_say(p, "Point at anything to learn what it does: enemies, statuses, relics, gold words on cards. Potions can be used at any time in your turn and cost nothing.", Vector2(6, 152), 410)

func _path(p: Control) -> void:
	_say(p, "Between fights you choose the way up. The whole act is on the map, so plan ahead.", Vector2(6, 4), 410)
	var rows := [["combat", "Fight", "Gold, a card, perhaps a potion."], ["elite", "Elite", "Dangerous. Always carries a relic."], ["event", "Meeting", "Could be anything."],
		["shop", "The Last Dodo", "Cards, relics, and one card removed."], ["rest", "Campfire", "Heal, or upgrade a card."], ["treasure", "Chest", "A relic, free of charge."]]
	for i in rows.size():
		var y := 38 + i * 20
		var ic := Ui.icon(Assets.map_icon(rows[i][0]))
		ic.position = Vector2(40, y)
		p.add_child(ic)
		var a := Ui.label(rows[i][1], "text", Pal.GOLD)
		a.position = Vector2(64, y + 1)
		p.add_child(a)
		var b := Ui.label(rows[i][2])
		b.position = Vector2(156, y + 1)
		p.add_child(b)
	_say(p, "A boss waits at the top of every act. The map shows you which.", Vector2(6, 172), 410)

func _party(p: Control) -> void:
	var h := [["ptero", 30], ["mammoth", 82], ["hyrax", 136], ["seal", 186]]
	for e in h:
		_unit(p, e[0], Vector2(e[1], 82))
	var x := 226
	_say(p, "Up to four climb together. Friends can join with your room code [b]at any moment[/b], and leave without ending the run.", Vector2(x, 8), 196)
	var lines := ["Everyone plays [b]at the same time[/b]. Enemies act once all are ready.",
		"Enemies are tougher in company, and their attacks hit [b]every[/b] climber.",
		"If you go down, hold on: when the team wins the fight, you get back up.",
		"Rewards, shops and rests are your own. The path is put to a vote.",
		"Point and right-click to ping. Share potions. Wave."]
	for i in lines.size():
		var d := ColorRect.new()
		d.color = Pal.GOLD
		d.size = Vector2(4, 4)
		d.position = Vector2(10, 105 + i * 20)
		p.add_child(d)
		_say(p, lines[i], Vector2(22, 100 + i * 20), 400)
