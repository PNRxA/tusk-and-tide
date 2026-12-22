class_name BondDialog
extends Modal
## A new Bond level after a run: the bar fills up, then what it unlocked turns over one by one.
## `Ui.open(BondDialog.new().with(TtProfile.last_bond()))`. A click or key hurries it along, then the button closes it.

const MAX_CARDS := 5
var _gain := {}
var _bar: BondBar
var _row: HBoxContainer
var _things: HFlowContainer
var _what: Label
var _ok: Button
var _hurry := false

func with(gain: Dictionary) -> BondDialog:
	_gain = gain.duplicate(true)
	cancellable = false
	var h := MenuKit.hero(gain["class"])
	body.add_theme_constant_override("separation", 6)
	var title := Ui.label("%s trusts you more" % h.name, "title", Pal.of_class(gain["class"]))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(title)
	_bar = BondBar.make(gain["class"], 260, _gain.before)
	_bar.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.add_child(_bar)
	_what = Ui.label(" ", "text", MenuKit.SOFT)
	_what.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(_what)
	_row = MenuKit.hbox(8)
	_row.alignment = BoxContainer.ALIGNMENT_CENTER
	_row.custom_minimum_size = Vector2(440, 0)
	body.add_child(_row)
	_things = HFlowContainer.new()
	_things.alignment = FlowContainer.ALIGNMENT_CENTER
	_things.add_theme_constant_override("h_separation", 10)
	body.add_child(_things)
	var cards: Array = _gain.unlocked.filter(func(u: Dictionary) -> bool: return u.kind == "cards")
	if not cards.is_empty():
		_row.custom_minimum_size.y = Hand.CARD.y
	if cards.size() < _gain.unlocked.size() or cards.size() > MAX_CARDS:
		_things.custom_minimum_size.y = 32
	_ok = Ui.button("Wonderful", close.bind(null), 110)
	_ok.theme_type_variation = "Primary"
	_ok.size_flags_horizontal = SIZE_SHRINK_CENTER
	_ok.modulate.a = 0.0
	_ok.disabled = true
	body.add_child(_ok)
	return self

func _ready() -> void:
	super()
	_play()

func _wait(t: float) -> void:
	var left := t
	while left > 0.0 and not _hurry and is_inside_tree():
		await get_tree().process_frame
		left -= get_process_delta_time()

func _play() -> void:
	await _wait(0.35)
	await _bar.run_to(_gain.after, 1.4 if not Fx.reduced else 0.3, func(_l: int) -> void: await _wait(0.5))
	if not is_inside_tree():
		return
	_what.text = "These can turn up from now on." if not _gain.unlocked.is_empty() else ""
	var n := 0
	for u: Dictionary in _gain.unlocked:
		await _wait(0.45)
		if not is_inside_tree():
			return
		var x := Game.thing(u.kind, u.id)
		if x.is_empty():
			continue
		n += 1
		var c: Control
		if u.kind == "cards" and _row.get_child_count() < MAX_CARDS:
			var v := CardView.make(x)
			v.hover_preview = true
			_row.add_child(v)
			c = v
		else:
			c = _thing(u.kind, x)
			_things.add_child(c)
		_turn_over(c, n)
	await _wait(0.5)
	_ok.modulate.a = 1.0
	_ok.disabled = false
	set_meta("first_focus", _ok)

func _thing(kind: String, x: Dictionary) -> Control:
	var h := MenuKit.hbox(6)
	match kind:
		"relics": h.add_child(RelicIcon.make(x, 2))
		"potions": h.add_child(PotionIcon.make(x, 2))
		_:
			h.add_child(Ui.icon(Assets.tex("ui/draw_pile.png")))
			h.mouse_filter = MOUSE_FILTER_STOP
			Ui.tip(h, func() -> Array: return [{"card": x}])
	var l := Ui.label(x.name, "text", Pal.of_rarity(x.rarity))
	l.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(l)
	return h

func _turn_over(c: Control, n: int) -> void:
	Audio.sfx("unlock", -3.0, 1.0 + n * 0.04)
	if Fx.reduced:
		return
	c.modulate = Color(3, 3, 2.6, 0.0)
	c.create_tween().tween_property(c, "modulate", Color.WHITE, 0.35)
	await get_tree().process_frame
	if is_instance_valid(c) and is_inside_tree():
		Fx.burst(self, c.global_position + c.size / 2, [Pal.WHITE, Pal.GOLD, Pal.PINK], {"count": 18, "speed": 110.0, "life": 0.6, "box": c.size / 3})

func _input(e: InputEvent) -> void:
	if (e is InputEventMouseButton and e.pressed) or (e is InputEventKey and e.pressed and not e.echo) or (e is InputEventJoypadButton and e.pressed):
		if not _hurry and _ok.disabled:
			_hurry = true
			get_viewport().set_input_as_handled()
