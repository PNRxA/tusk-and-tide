class_name Slash
extends Node2D
## A quick drawn hit: "slash" crescent, "claw" marks or an "impact" star.

const LIFE := 0.2

var kind := "slash"
var color := Pal.WHITE
var reach := 24.0
var _t := 0.0
var _flip := 1.0

static func at(parent: Node, pos: Vector2, kind_: String, color_: Color, big := 1.0) -> void:
	var s := Slash.new()
	s.kind = kind_
	s.color = color_
	s.reach = 24.0 * big
	s.position = pos.round()
	s.z_index = 30
	s._flip = -1.0 if randf() < 0.5 else 1.0
	parent.add_child(s)

func _process(d: float) -> void:
	_t += d
	if _t > LIFE:
		queue_free()
	queue_redraw()

func _draw() -> void:
	var p := clampf(_t / LIFE, 0.0, 1.0)
	match kind:
		"slash":
			_arc(-0.9 + p * 0.6, 0.6 + p * 0.9, reach, (1.0 - p) * 7.0, color)
			_arc(-0.8 + p * 0.7, 0.5 + p * 0.8, reach - 1.0, (1.0 - p) * 3.0, Pal.WHITE)
		"claw":
			for i in range(-1, 2):
				var a := Vector2(-reach * 0.6 * _flip + i * 9, -reach * 0.7 + absi(i) * 4)
				var b := Vector2(reach * 0.4 * _flip + i * 9, reach * 0.7 - absi(i) * 4)
				var head := a.lerp(b, minf(1.0, p * 2.2))
				var tail := a.lerp(b, maxf(0.0, p * 2.0 - 1.0))
				_line(tail, head, 3, color)
				_line(tail, head, 1, Pal.WHITE)
		_:
			var r := reach * (0.35 + p * 0.75)
			for i in 8:
				var v := Vector2.from_angle(i * PI / 4 + 0.2)
				_line(v * r * (0.35 + p * 0.5), v * r * (1.0 if i % 2 == 0 else 0.7), 3 if p < 0.5 else 1, color)

func _arc(a: float, b: float, r: float, w: float, c: Color) -> void:
	if w < 0.5:
		return
	for i in 26:
		var t := i / 25.0
		var ang := lerpf(a, b, t)
		var thick := maxf(1.0, w * sin(t * PI))
		var v := Vector2(cos(ang) * _flip, sin(ang)) * r
		draw_rect(Rect2((v - Vector2(thick, thick) / 2).round(), Vector2(thick, thick).round()), c)

func _line(a: Vector2, b: Vector2, w: int, c: Color) -> void:
	var n := maxi(1, int(a.distance_to(b) / 1.5))
	for i in n + 1:
		draw_rect(Rect2((a.lerp(b, float(i) / n) - Vector2(w, w) / 2.0).round(), Vector2(w, w)), c)
