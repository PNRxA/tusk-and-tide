shader_type canvas_item;
// Diamonds growing over a 16 px grid, left to right.
uniform float amount : hint_range(0.0, 1.0) = 0.0;
uniform bool flip = false;

void fragment() {
	vec2 px = floor(UV * vec2(640.0, 360.0)) + 0.5;
	vec2 cell = floor(px / 16.0);
	vec2 f = abs(mod(px, 16.0) - 8.0) / 8.0;
	float order = cell.x / 40.0 * 0.6 + cell.y / 23.0 * 0.15;
	if (flip) { order = 0.75 - order; }
	float t = clamp((amount * 1.8 - order) / 1.0, 0.0, 1.0) * 2.05;
	COLOR.a = step(f.x + f.y, t);
}
