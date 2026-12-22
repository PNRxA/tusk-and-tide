class_name Avalanche
extends Node2D
## Rumble breaks: the mountain comes down over the enemies, rolls on and settles. `Avalanche.over(fx, from, to)`.
## The blow lands after `HIT` seconds; everything is gone by itself a little later.

const HIT := 0.5
const RUN := 0.85
const REST := 0.5
const COL := 6
const SNOW := [Color("ffffff"), Color("dff2fb"), Color("b3dcf0"), Color("7fb2dd"), Color("5579b8")]

var _from := 0.0
var _to := 0.0
var _ground := 0.0
var _t := 0.0
var _seed := randf() * 100.0
var _rocks := []

static func over(parent: Node, from: float, to: float, ground: float) -> void:
	var a := Avalanche.new()
	a._from = from
	a._to = to
	a._ground = ground
	a.z_index = 25
	parent.add_child(a)
	a._start()

func _start() -> void:
	Audio.sfx("rumble_break")
	Fx.shake(5.0)
	for i in 9:
		_rocks.append([randf(), randf_range(3.0, 7.0), randf_range(0.2, 0.95), randf_range(0.0, 0.12)])
	if Fx.reduced:
		Fx.flash(SNOW[1], 0.6, 0.6)
		_t = RUN
		return
	for i in 7:
		get_tree().create_timer(i * 0.11).timeout.connect(func() -> void:
			if not is_inside_tree():
				return
			Fx.shake(5.0 + i * 0.6)
			var x := lerpf(_from, _to, _run(_t)) if _t < RUN else _to
			Fx.burst(get_parent(), Vector2(x, _ground - 26), [SNOW[0], SNOW[1], SNOW[2]], {"count": 26, "speed": 150.0, "gravity": 170.0, "life": 0.8, "box": Vector2(16, 26), "dir": Vector2(1, -1.2), "spread": 60.0, "size": 3.0}))
	get_tree().create_timer(HIT).timeout.connect(func() -> void: Fx.flash(SNOW[0], 0.5, 0.35))

func _run(t: float) -> float:
	var k := clampf(t / RUN, 0.0, 1.0)
	return k * k * (3.0 - 2.0 * k)

func _process(delta: float) -> void:
	_t += delta
	if _t > RUN + REST:
		queue_free()
	queue_redraw()

func _noise(x: float) -> float:
	return 0.5 + 0.28 * sin(x * 0.071 + _seed + _t * 7.0) + 0.16 * sin(x * 0.19 - _t * 11.0) + 0.06 * sin(x * 0.53 + _seed)

func _draw() -> void:
	var front := lerpf(_from, _to + 50.0, _run(_t))
	var fade := clampf((_t - RUN) / REST, 0.0, 1.0)
	var sink := fade * fade
	var x := _from
	while x < minf(front, _to + 40.0):
		var behind := front - x
		# Steep at the front, long and low behind.
		var crest := clampf(behind / 26.0, 0.0, 1.0) * (0.42 + 0.58 * exp(-behind / 90.0))
		var fall := clampf((x - _from) / 40.0, 0.0, 1.0)
		var h := roundf((118.0 * crest * (0.62 + 0.5 * _noise(x))) * fall * (1.0 - sink) / 3.0) * 3.0
		if h > 2.0:
			var y := _ground + 8.0 - h
			for i in SNOW.size():
				var top: float = y + h * [0.0, 0.07, 0.22, 0.48, 0.76][i]
				var bump := roundf(_noise(x * 1.7 + i * 40.0) * 5.0)
				draw_rect(Rect2(x, roundf(top + bump * (1.0 if i > 0 else 0.0)), COL, maxf(1.0, _ground + 8.0 - top - bump)), SNOW[i])
		x += COL
	if fade > 0.0:
		return
	for r: Array in _rocks:
		var rx: float = front - 10.0 - float(r[0]) * 90.0
		if rx < _from + 20.0 or rx > _to + 30.0:
			continue
		var ry: float = _ground - 100.0 * float(r[2]) * (0.45 + 0.55 * absf(sin(_t * 8.0 + r[0] * 20.0)))
		var s: float = r[1]
		draw_rect(Rect2(roundf(rx - s), roundf(ry - s + 1), s * 2, s * 2 - 2).abs(), Color("6b5a78"))
		draw_rect(Rect2(roundf(rx - s + 1), roundf(ry - s), s * 2 - 2, s * 2).abs(), Color("6b5a78"))
		draw_rect(Rect2(roundf(rx - s + 1), roundf(ry - s + 1), s, s * 0.7).abs(), Color("a894b0"))
