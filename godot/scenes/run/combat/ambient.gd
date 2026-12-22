class_name Ambient
extends CPUParticles2D
## Drifting leaves, snow, embers or stars, depending on the act.

func setup(act: int) -> void:
	z_index = 5
	lifetime = 9.0
	emission_shape = EMISSION_SHAPE_RECTANGLE
	spread = 14.0
	scale_amount_min = 1.0
	scale_amount_max = 2.0
	gravity = Vector2.ZERO
	var colors: Array
	var many: int
	match act:
		2:
			colors = [Color("f3f8f0"), Color("dbf6fa"), Color("bfd5dd")]
			many = 70
			_flow(Vector2(420, -10), Vector2(420, 4), Vector2(-0.35, 1), 26.0, 46.0)
		3:
			colors = [Color("fcbb41"), Color("f27e2a"), Color("c74522")]
			many = 44
			lifetime = 6.0
			_flow(Vector2(300, 290), Vector2(330, 30), Vector2(0.15, -1), 22.0, 60.0)
		4:
			colors = [Color("f3d3f5"), Color("b9aef0"), Color("fff4e4"), Color("9850a8")]
			many = 40
			_flow(Vector2(320, 120), Vector2(330, 120), Vector2(-1, 0.15), 3.0, 14.0)
		_:
			colors = [Color("9ccb4c"), Color("55a045"), Color("e2ee86"), Color("a9ab52")]
			many = 26
			_flow(Vector2(400, -8), Vector2(400, 4), Vector2(-0.6, 1), 16.0, 34.0)
	amount = many if not Fx.reduced else many / 3
	preprocess = lifetime
	var g := Gradient.new()
	g.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	g.offsets = PackedFloat32Array(range(colors.size()).map(func(i: int) -> float: return float(i) / colors.size()))
	g.colors = PackedColorArray(colors)
	color_initial_ramp = g
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.1, 0.85, 1.0])
	fade.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 0.9), Color(1, 1, 1, 0.8), Color(1, 1, 1, 0)])
	color_ramp = fade

func _flow(pos: Vector2, ext: Vector2, dir: Vector2, slow: float, fast: float) -> void:
	position = pos
	emission_rect_extents = ext
	direction = dir
	initial_velocity_min = slow
	initial_velocity_max = fast
