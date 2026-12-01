shader_type canvas_item;

uniform float head_react : hint_range(-1.0, 1.0) = 0.0;
uniform float tail_time = 0.0;
uniform float breathe = 0.0;

void fragment() {
	vec2 source_uv = UV;
	float head_mask = (1.0 - smoothstep(0.30, 0.55, UV.y))
		* (1.0 - smoothstep(0.54, 0.70, UV.x));
	source_uv.x += head_react * head_mask * (0.5 - UV.y) * 0.025;
	float tail_mask = smoothstep(0.53, 0.73, UV.x)
		* smoothstep(0.42, 0.67, UV.y);
	source_uv.y += sin(UV.x * 9.0 + tail_time) * tail_mask * 0.010;
	float chest_mask = smoothstep(0.26, 0.40, UV.y)
		* (1.0 - smoothstep(0.58, 0.78, UV.y))
		* smoothstep(0.10, 0.24, UV.x)
		* (1.0 - smoothstep(0.46, 0.60, UV.x));
	source_uv.y += breathe * chest_mask * 0.006;
	COLOR = texture(TEXTURE, clamp(source_uv, vec2(0.0), vec2(1.0)));
}
