shader_type canvas_item;

uniform float hop_amount : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec2 offset = UV * 2.0 - 1.0;
	float falloff = exp(-5.0 * offset.x * offset.x - 4.0 * offset.y * offset.y);
	COLOR = vec4(0.06, 0.09, 0.04, 0.24 * falloff * (1.0 - 0.58 * hop_amount));
}
