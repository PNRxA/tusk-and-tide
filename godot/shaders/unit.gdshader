shader_type canvas_item;
uniform vec4 flash_color : source_color = vec4(1.0);
uniform float flash : hint_range(0.0, 1.0) = 0.0;
uniform vec4 outline : source_color = vec4(0.0);
uniform float grey : hint_range(0.0, 1.0) = 0.0;
uniform float dissolve : hint_range(0.0, 1.0) = 0.0;

// COLOR already holds the texture in fragment(), so keep the plain modulate.
varying vec4 tint;

void vertex() { tint = COLOR; }

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (outline.a > 0.0 && c.a < 0.5) {
		vec2 p = TEXTURE_PIXEL_SIZE;
		float n = max(max(texture(TEXTURE, UV + vec2(p.x, 0.0)).a, texture(TEXTURE, UV - vec2(p.x, 0.0)).a),
			max(texture(TEXTURE, UV + vec2(0.0, p.y)).a, texture(TEXTURE, UV - vec2(0.0, p.y)).a));
		if (n > 0.5) { c = outline; }
	}
	c.rgb = mix(c.rgb, vec3(dot(c.rgb, vec3(0.3, 0.55, 0.15))), grey);
	c.rgb = mix(c.rgb, flash_color.rgb, flash);
	if (dissolve > 0.0) {
		vec2 cell = floor(UV / TEXTURE_PIXEL_SIZE / 2.0);
		float h = hash(cell);
		if (h < dissolve * 1.1) { c.a = 0.0; }
		else if (h < dissolve * 1.1 + 0.12) { c.rgb = vec3(0.98, 0.82, 0.42); }
	}
	COLOR = c * tint;
}
