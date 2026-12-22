class_name StoryBook
extends Control
## An open book lying on the screen: `left` and `right` are the pages to fill. Stories are told in it, the Journal is one.

const SIZE := Vector2(532, 204)
const HALF := 266
var left: Control
var right: Control

static func make(at: Vector2, size_ := SIZE) -> StoryBook:
	var b := StoryBook.new()
	b.position = at
	b.size = size_
	b.custom_minimum_size = size_
	b.mouse_filter = MOUSE_FILTER_IGNORE
	b.left = b._page(Rect2(11, 10, size_.x / 2 - 20, size_.y - 20))
	b.right = b._page(Rect2(size_.x / 2 + 10, 10, size_.x / 2 - 20, size_.y - 20))
	return b

func resize(tall: float) -> void:
	size.y = tall
	custom_minimum_size.y = tall
	left.size.y = tall - 20
	right.size.y = tall - 20
	queue_redraw()

func _page(r: Rect2) -> Control:
	var c := Control.new()
	c.position = r.position
	c.size = r.size
	c.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(c)
	return c

func _draw() -> void:
	var w := size.x
	var h := size.y
	var mid := w / 2
	var ink := Color("1c1430")
	draw_rect(Rect2(3, 5, w - 4, h), Color(0, 0, 0, 0.45))
	draw_rect(Rect2(0, 0, w, h), ink)
	draw_rect(Rect2(1, 1, w - 2, h - 2), Color("1f5a5c"))
	draw_rect(Rect2(1, 1, w - 2, 1), Color("3c8f87"))
	draw_rect(Rect2(1, h - 2, w - 2, 1), Color("143c47"))
	for x in [1.0, w - 7.0]:
		for y in [1.0, h - 7.0]:
			draw_rect(Rect2(x, y, 6, 6), Pal.GOLD_DARK)
			draw_rect(Rect2(x, y, 6, 1), Pal.GOLD)
	# Edges of the pages below, then the open ones.
	draw_rect(Rect2(4, 4, w - 8, h - 7), Color("a5835f"))
	draw_rect(Rect2(5, 4, w - 10, h - 8), Color("cdac7e"))
	draw_rect(Rect2(6, 4, w - 12, h - 9), Color("f1ddb0"))
	var shade := Color("35203a")
	for e in [[9.0, 0.07], [5.0, 0.1], [2.0, 0.16]]:
		draw_rect(Rect2(mid - e[0], 4, e[0] * 2, h - 9), Color(shade, e[1]))
	draw_rect(Rect2(mid - 0.0, 4, 1, h - 9), Color(shade, 0.55))
	for x in [6.0, w - 7.0]:
		draw_rect(Rect2(x, 4, 1, h - 9), Color("fbf0cf"))

## A page is turned: a strip of paper sweeps across from the right.
func turn() -> void:
	Audio.sfx("page_turn")
	if Fx.reduced:
		return
	var leaf := ColorRect.new()
	leaf.color = Color("e4cb98")
	leaf.mouse_filter = MOUSE_FILTER_IGNORE
	leaf.position = Vector2(size.x / 2, 4)
	leaf.size = Vector2(size.x / 2 - 6, size.y - 9)
	add_child(leaf)
	var edge := ColorRect.new()
	edge.color = Color("fbf0cf")
	edge.size = Vector2(3, leaf.size.y)
	edge.mouse_filter = MOUSE_FILTER_IGNORE
	leaf.add_child(edge)
	var full := leaf.size.x
	var t := create_tween()
	t.tween_method(func(k: float) -> void:
		var x := roundf(size.x / 2 + full * k)
		leaf.position.x = minf(x, size.x / 2)
		leaf.size.x = absf(x - size.x / 2)
		edge.position.x = leaf.size.x - 3 if k > 0 else 0.0
		leaf.color = Color("e4cb98") if k > 0 else Color("f1ddb0"), 1.0, -1.0, 0.42).set_trans(Tween.TRANS_SINE)
	t.tween_property(leaf, "modulate:a", 0.0, 0.12)
	t.tween_callback(leaf.queue_free)

## Five small stars, one for every chapter; told ones are gold.
static func stars(told: int, now := -1, paper := Color("f1ddb0"), faint := Color("c4a778")) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(5 * 11, 9)
	c.mouse_filter = MOUSE_FILTER_IGNORE
	c.draw.connect(func() -> void:
		for i in 5:
			var at := Vector2(4 + i * 11, 4)
			var on := i < told
			var col := Color("b8762c") if on else (Color("7c2324") if i + 1 == now else faint)
			for r: Rect2 in [Rect2(-1, -4, 3, 9), Rect2(-4, -1, 9, 3), Rect2(-2, -2, 5, 5)]:
				c.draw_rect(Rect2(at + r.position, r.size), col)
			if not on:
				c.draw_rect(Rect2(at + Vector2(-1, -1), Vector2(3, 3)), paper))
	return c
