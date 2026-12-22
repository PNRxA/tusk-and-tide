class_name Ambient
extends Node2D
## What drifts through the air of a region: leaves, seeds and gulls, snow, bubbles and lights, embers, sand, stars.

const LOOK := {
	# colours, how many, seconds, [middle, half size of the source], direction, [slow, fast], biggest pixel
	"leaves": [["9ccb4c", "55a045", "e2ee86", "a9ab52"], 26, 9.0, [400, -8, 400, 4], Vector2(-0.6, 1), [16, 34], 2],
	"seeds": [["fffdec", "f3e7c6", "dcc6a0"], 34, 12.0, [420, 120, 330, 110], Vector2(-1, 0.12), [10, 30], 2],
	"snow": [["f3f8f0", "dbf6fa", "bfd5dd"], 70, 9.0, [420, -10, 420, 4], Vector2(-0.35, 1), [26, 46], 2],
	"bubbles": [["dbf6fa", "8bd4f1"], 26, 9.0, [320, 260, 330, 20], Vector2(0.05, -1), [16, 40], 1],
	"big bubbles": [["dbf6fa", "8bd4f1"], 9, 9.0, [320, 260, 330, 10], Vector2(-0.05, -1), [18, 30], 1],
	"lights": [["85deb1", "bff7dd", "8bd4f1", "cd99e6"], 26, 7.0, [320, 130, 320, 100], Vector2(1, -0.2), [2, 9], 2],
	"embers": [["fcbb41", "f27e2a", "c74522"], 44, 6.0, [300, 290, 330, 30], Vector2(0.15, -1), [22, 60], 2],
	"sand": [["fffdec", "fffdec", "8a5a4a", "fcbb41"], 110, 4.0, [-10, 170, 4, 90], Vector2(1, -0.03), [120, 230], 2],
	"wishes": [["fffdec", "fdf4b8", "f4d069", "f79f97"], 34, 11.0, [320, 300, 330, 40], Vector2(0.1, -1), [8, 26], 2],
	"glimmer": [["fffdec", "fdf4b8", "ffd9a0"], 16, 6.0, [320, 130, 320, 110], Vector2(1, -0.2), [1, 5], 2],
	"stars": [["f3d3f5", "b9aef0", "fff4e4", "9850a8"], 40, 9.0, [320, 120, 330, 120], Vector2(-1, 0.15), [3, 14], 2],
}

## Shapes of what is more than a square.
const SHAPES := {
	"bubbles": [".#.", "#.#", ".#."],
	"big bubbles": [".###.", "#.#.#", "##..#", "#...#", ".###."],
	"sand": ["####"],
}
static var _tex := {}

static func shape(rows: Array) -> Texture2D:
	if not _tex.has(rows):
		var img := Image.create(rows[0].length(), rows.size(), false, Image.FORMAT_RGBA8)
		for y in rows.size():
			for x in rows[y].length():
				if rows[y][x] == "#":
					img.set_pixel(x, y, Color.WHITE)
		_tex[rows] = ImageTexture.create_from_image(img)
	return _tex[rows]

var _gulls: Array[Sprite2D] = []
var _t := randf() * 9.0

## `density` below 1 for places where one should read.
func setup(region: String, density := 1.0) -> void:
	z_index = 5
	var air: String = Regions.info(region).air
	_drift(air, density)
	if air == "bubbles":
		_drift("big bubbles", density)
		_drift("lights", density)
	if air == "wishes":
		_drift("glimmer", density)
	if air == "seeds" and not Fx.reduced:
		_flock()

func _drift(air: String, density: float) -> void:
	var l: Array = LOOK[air]
	var p := CPUParticles2D.new()
	p.lifetime = l[2]
	if SHAPES.has(air):
		p.texture = shape(SHAPES[air])
	p.amount = maxi(4, int(l[1] * density) / (3 if Fx.reduced else 1))
	p.preprocess = p.lifetime
	p.position = Vector2(l[3][0], l[3][1])
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(l[3][2], l[3][3])
	p.direction = l[4]
	p.initial_velocity_min = l[5][0]
	p.initial_velocity_max = l[5][1]
	p.spread = 40.0 if air in ["lights", "glimmer"] else (5.0 if air == "sand" else 14.0)
	p.gravity = Vector2.ZERO
	p.scale_amount_min = 1.0
	p.scale_amount_max = l[6]
	if air in ["seeds", "bubbles", "big bubbles"]:
		p.tangential_accel_min = -6.0
		p.tangential_accel_max = 6.0
	var g := Gradient.new()
	g.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	g.offsets = PackedFloat32Array(range(l[0].size()).map(func(i: int) -> float: return float(i) / l[0].size()))
	g.colors = PackedColorArray(l[0].map(func(c: String) -> Color: return Color(c)))
	p.color_initial_ramp = g
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.1, 0.85, 1.0])
	var top := 0.6 if air == "sand" else 0.9
	fade.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, top), Color(1, 1, 1, top - 0.1), Color(1, 1, 1, 0)])
	if air in ["lights", "glimmer"]:
		# They go on and off.
		fade.offsets = PackedFloat32Array([0.0, 0.3, 0.45, 0.6, 0.8, 1.0])
		fade.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1.3, 1.3, 1.3, 1), Color(1, 1, 1, 0.25), Color(1.3, 1.3, 1.3, 1), Color(1, 1, 1, 0.5), Color(1, 1, 1, 0)])
	p.color_ramp = fade
	add_child(p)

# ------------------------------------------------------------------ gulls over the marsh

const WINGS := [["#.....#", ".#...#.", "..#.#..", "...#..."], [".......", "##...##", "..#.#..", "...#..."], [".......", "...#...", ".##.##.", "#.....#"]]

func _flock() -> void:
	for i in 4:
		var s := Sprite2D.new()
		s.centered = false
		s.set_meta("lane", Vector2(i * 23.0 + randf() * 14.0, 66.0 + (i % 3) * 9.0))
		s.modulate = Color("35303f", 0.8)
		_gulls.append(s)
		add_child(s)

func _process(delta: float) -> void:
	_t += delta
	for i in _gulls.size():
		var lane: Vector2 = _gulls[i].get_meta("lane")
		var x := fposmod(lane.x + _t * 13.0, 900.0) - 60.0
		_gulls[i].position = Vector2(x, lane.y + sin(_t * 0.7 + i) * 5.0).round()
		_gulls[i].texture = shape(WINGS[[0, 1, 2, 1][int(_t * 5.0 + i * 1.7) % 4] if fmod(_t + i * 2.3, 5.0) < 2.4 else 1])
