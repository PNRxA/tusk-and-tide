class_name Glint
extends Control
## Little stars that flash somewhere on a shiny thing. Put it over a picture; it fills `size`.

const STAR := [["#"], [".#.", "###", ".#."], ["..#..", "..#..", "#####", "..#..", "..#.."]]
## Star sizes while one flashes up and goes out.
const FRAMES := [0, 1, 2, 1, 0]

## Pixels per star pixel.
var k := 1
var _t := randf() * 2.0
var _at := Vector2.ZERO
var _shown := -1

static func over(c: Control, rect: Rect2, k_ := 1) -> Glint:
	var g := Glint.new()
	g.k = k_
	g.position = rect.position
	g.size = rect.size
	g.mouse_filter = MOUSE_FILTER_IGNORE
	c.add_child(g)
	return g

func _ready() -> void:
	_place()
	if Fx.reduced:
		_t = 0.2
		set_process(false)

func _place() -> void:
	_at = (Vector2(randf_range(0.15, 0.85), randf_range(0.15, 0.85)) * size / k).floor()

func _process(delta: float) -> void:
	_t += delta
	if _t > 1.3:
		_t = randf_range(-0.3, 0.1)
		_place()
	var f := int(_t / 0.08) if _t >= 0.0 else -1
	if f != _shown:
		_shown = f
		queue_redraw()

func _draw() -> void:
	var f := int(_t / 0.08) if _t >= 0.0 else -1
	if f < 0 or f >= FRAMES.size():
		return
	var s: Array = STAR[FRAMES[f]]
	var half := s.size() / 2
	for y in s.size():
		for x in s.size():
			if s[y][x] == "#":
				draw_rect(Rect2((_at + Vector2(x - half, y - half)) * k, Vector2(k, k)), Color.WHITE if x == half or y == half else Pal.GOLD)
