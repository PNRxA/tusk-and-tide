class_name BondBar
extends Control
## Friendship with a hero: badge, level and progress. `BondBar.make("Ptero", 120)`; `run_to(state)` fills it up.

const H := 24
var state := {}
var _class := ""
var _badge: TextureRect
var _word: Label
var _num: Label
var _frame: NinePatchRect
var _fill: TextureRect
var _room := 0

static func make(class_: String, width: int, state_ := {}) -> BondBar:
	var b := BondBar.new()
	b._class = class_
	b.custom_minimum_size = Vector2(width, H)
	b.size = b.custom_minimum_size
	b._build(width)
	b.show_state(state_ if not state_.is_empty() else TtProfile.bond(class_))
	Ui.tip(b, b.sections)
	return b

func _build(width: int) -> void:
	_badge = Ui.icon(null, Vector2(24, 24))
	add_child(_badge)
	_word = Ui.label("", "text", Pal.PINK, 2)
	_word.position = Vector2(28, -1)
	add_child(_word)
	_num = Ui.label("", "text", MenuKit.SOFT, 2)
	_num.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_num.position = Vector2(28, -1)
	_num.size.x = width - 28
	add_child(_num)
	_frame = NinePatchRect.new()
	_frame.texture = Assets.tex("ui/bond_bar.png")
	for s in [SIDE_LEFT, SIDE_RIGHT]:
		_frame.set_patch_margin(s, 5)
	for s in [SIDE_TOP, SIDE_BOTTOM]:
		_frame.set_patch_margin(s, 4)
	_frame.position = Vector2(26, 12)
	_frame.size = Vector2(width - 26, 12)
	add_child(_frame)
	_room = width - 26 - 6
	_fill = Ui.icon(Assets.tex("ui/bar_fill_bond.png"), Vector2(1, 6))
	_fill.stretch_mode = TextureRect.STRETCH_SCALE
	_fill.position = Vector2(29, 15)
	add_child(_fill)
	for c: Control in [_badge, _word, _num, _frame, _fill]:
		c.mouse_filter = MOUSE_FILTER_IGNORE

func show_state(s: Dictionary) -> void:
	state = s
	_badge.texture = Assets.tex("ui/bond_%d.png" % s.level)
	_word.text = "Bond %d" % s.level
	_put(int(s.into), int(s.needed))

func _put(into: int, needed: int) -> void:
	var part := float(into) / needed if needed > 0 else 1.0
	_num.text = "%d/%d" % [into, needed]
	_num.visible = needed > 0
	var w := roundi(_room * part)
	_fill.size = Vector2(w, 6)
	_fill.visible = w > 0

func sections() -> Array:
	var h := MenuKit.hero(_class)
	var top := int(state.needed) == 0
	var out := [{"title": "Bond %d with %s" % [state.level, h.name], "color": Pal.PINK,
		"text": "The best of friends. Everything of %s's is yours to find." % h.name if top else "Every climb with %s adds its score, won or lost." % h.name}]
	if not top:
		var n: int = TtContent.bond_unlocks(_class, int(state.level) + 1).size()
		out.append({"title": "Bond %d" % (int(state.level) + 1), "text": "%d more points, for %d new things to find on the way up." % [int(state.needed) - int(state.into), n]})
	return out

## Fill up from the state shown to `to`, one level at a time. `level_up` is called with each new level and awaited.
func run_to(to: Dictionary, seconds := 1.2, level_up := Callable()) -> void:
	while is_inside_tree():
		var last := int(state.level) >= int(to.level)
		var goal := int(to.into) if last else int(state.needed)
		var needed := int(state.needed)
		if needed > 0 and goal != int(state.into):
			var exact := _num.visible
			var t := create_tween()
			t.tween_method(func(v: float) -> void:
				if int(v) != int(state.into):
					state.into = int(v)
					_put(int(v), needed)
					_num.visible = exact, float(state.into), float(goal), maxf(0.15, seconds * absf(goal - int(state.into)) / needed))
			await t.finished
		if last:
			break
		var next := int(state.level) + 1
		# Only the level reached at the end is known exactly; the ones passed on the way just fill up.
		show_state({"level": next, "max_level": state.max_level, "score": state.score, "into": 0, "needed": int(to.needed) if next == int(to.level) else 100})
		_num.visible = _num.visible and next == int(to.level)
		pop()
		if level_up.is_valid():
			await level_up.call(next)
	if is_inside_tree():
		show_state(to)

func pop() -> void:
	Audio.sfx("bond_up")
	Fx.burst(self, _badge.position + Vector2(12, 12), [Pal.WHITE, Pal.PINK, Pal.GOLD], {"count": 26, "speed": 90.0, "gravity": 60.0, "life": 0.8})
	if Fx.reduced:
		return
	_badge.pivot_offset = Vector2(12, 12)
	_badge.scale = Vector2(2, 2)
	create_tween().tween_property(_badge, "scale", Vector2.ONE, 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
