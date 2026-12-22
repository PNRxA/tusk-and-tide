class_name AimArrow
extends Node2D
## Curved dotted arrow from a card to the pointer.

var from := Vector2.ZERO
var to := Vector2.ZERO
var hot := false

func aim(a: Vector2, b: Vector2, on_target: bool) -> void:
	from = a
	to = b
	hot = on_target
	visible = true

func _process(_d: float) -> void:
	if visible:
		queue_redraw()

func _draw() -> void:
	var dot := Assets.tex("ui/aim_dot.png")
	var tip := Assets.tex("ui/aim_head.png")
	var mid := Vector2(lerpf(from.x, to.x, 0.25), minf(from.y, to.y) - 34.0)
	var n := clampi(int(from.distance_to(to) / 15.0), 3, 26)
	var tint := Color.WHITE if hot else Color(0.8, 0.78, 0.85)
	var phase := 0.0 if Fx.reduced else fmod(Time.get_ticks_msec() / 500.0, 1.0)
	for i in n:
		var t := (i + phase) / n
		if t > 0.94:
			continue
		var p := from.lerp(mid, t).lerp(mid.lerp(to, t), t)
		draw_texture(dot, (p - Vector2(4, 4)).round(), tint)
	# The head snaps to quarter turns so its pixels stay square.
	var turn := roundf(((to - mid).angle() + PI / 2) / (PI / 2)) * (PI / 2)
	draw_set_transform(to.round(), turn)
	draw_texture(tip, Vector2(-8, -4), tint)
	draw_set_transform(Vector2.ZERO)
