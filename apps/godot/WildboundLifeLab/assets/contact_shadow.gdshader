shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never;
uniform float strength : hint_range(0.0, 1.0) = 1.0;

void fragment() {
	float radius = length((UV - vec2(0.5)) * vec2(1.0, 1.8));
	ALBEDO = vec3(0.10, 0.18, 0.10);
	ALPHA = (1.0 - smoothstep(0.05, 0.50, radius)) * 0.31 * strength;
}
