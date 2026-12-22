class_name HpBar
extends Control
## HP bar with a pale "just lost" part that catches up, and a shield with the Block number.
## Block that Wool will keep is knitted: that share of the bar has stitches, and the shield wears teal once all of it is.

const H := 10

var hp := 0
var max_hp := 1
var block := 0
var venom := 0
var wool := 0
var _lag := 0.0
var _lag_wait := 0.0
var _text: Label
var _shield: TextureRect
var _shield_text: Label
var _frame: StyleBox

static func make(width: int) -> HpBar:
	var b := HpBar.new()
	b.size = Vector2(width, H)
	b.custom_minimum_size = b.size
	return b

func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	_frame = Ui.box("bar_frame")
	_text = Ui.label("", "text", Pal.WHITE, 4)
	_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_text.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_text)
	_shield = Ui.icon(Assets.tex("ui/block.png"))
	_shield.position = Vector2(-11, -4)
	add_child(_shield)
	_shield_text = Ui.label("", "text", Pal.WHITE, 4)
	_shield_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_shield_text.position = Vector2(-1, 1)
	_shield_text.size = Vector2(20, 14)
	_shield.add_child(_shield_text)
	_shield.visible = false

func _ready() -> void:
	set_width(int(size.x))
	_lag = hp

func set_width(w: int) -> void:
	custom_minimum_size.x = w
	size = Vector2(w, H)
	_text.position = Vector2(-10, -2)
	_text.size = Vector2(w + 20, 14)
	queue_redraw()

func put(new_hp: int, new_max: int, new_block: int, new_venom := 0, new_wool := 0) -> void:
	if new_hp < hp:
		_lag_wait = 0.45
	var grew := new_block > block
	hp = new_hp
	max_hp = maxi(1, new_max)
	venom = new_venom
	wool = new_wool
	block = new_block
	_text.text = "%d/%d" % [hp, max_hp]
	_shield.visible = block > 0
	_shield.modulate = Color(0.62, 1.0, 0.86) if wool > 0 and wool >= block else Color.WHITE
	_shield_text.text = str(block)
	if grew and is_inside_tree() and not Fx.reduced:
		_shield.pivot_offset = Vector2(9, 9)
		_shield.scale = Vector2(2, 2)
		create_tween().tween_property(_shield, "scale", Vector2.ONE, 0.18)
	queue_redraw()

func _process(delta: float) -> void:
	if _lag_wait > 0.0:
		_lag_wait -= delta
	elif _lag != hp:
		_lag = move_toward(_lag, hp, maxf(max_hp * 0.9, 12.0) * delta) if _lag > hp else float(hp)
		queue_redraw()

func _width(v: float) -> float:
	return ceilf((size.x - 4.0) * clampf(v / max_hp, 0.0, 1.0))

func _fill(tex: String, x: float, w: float) -> void:
	if w > 0.0:
		draw_texture_rect(Assets.tex("ui/bar_fill_%s.png" % tex), Rect2(2.0 + x, 2.0, w, H - 4.0), false)

func _draw() -> void:
	draw_style_box(_frame, Rect2(Vector2.ZERO, size))
	if _lag > hp:
		_fill("ghost", 0.0, _width(_lag))
	if hp <= 0:
		return
	var w := _width(hp)
	_fill("block" if block > 0 else "hp", 0.0, w)
	if block > 0 and wool > 0:
		_knit(ceilf(w * minf(1.0, float(wool) / block)))
	if venom > 0:
		var left := _width(hp - venom) if venom < hp else 0.0
		_fill("venom", left, w - left)

## Rows of little stitches, like the front of a jumper.
func _knit(w: float) -> void:
	var dark := Color("1f6f6c")
	var mid := Color("3fae9b")
	var pale := Color("a5efcf")
	draw_rect(Rect2(2, 2, w, H - 4), mid)
	var x := 0
	while x < int(w):
		for y in 6:
			# A "v" four wide and three high, twice over each other.
			var c := x % 4
			var r := y % 3
			if (c == 0 and r == 0) or (c == 2 and r == 0) or (c == 1 and r == 1):
				draw_rect(Rect2(2 + x, 2 + y, 1, 1), pale)
			elif c == 3 or (c == 1 and r == 2):
				draw_rect(Rect2(2 + x, 2 + y, 1, 1), dark)
		x += 1
	if w < size.x - 5.0:
		draw_rect(Rect2(2 + w, 2, 1, H - 4), Color("fff3d8"))
