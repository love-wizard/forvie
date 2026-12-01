shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha;

uniform sampler2D character_texture : source_color, filter_linear_mipmap;
uniform int region_mode = 0;
uniform float head_react : hint_range(-1.0, 1.0) = 0.0;
uniform float tail_time = 0.0;
uniform float breathe = 0.0;

void vertex() {
	float head_mask = (1.0 - smoothstep(0.30, 0.55, UV.y))
		* (1.0 - smoothstep(0.54, 0.70, UV.x));
	VERTEX.x += head_react * head_mask * (0.5 - UV.y) * 0.18;
	VERTEX.z += head_mask * abs(head_react) * 0.025;
	float tail_mask = smoothstep(0.55, 0.75, UV.x)
		* smoothstep(0.43, 0.67, UV.y);
	VERTEX.y += sin(UV.x * 9.0 + tail_time) * tail_mask * 0.042;
	float body_mask = smoothstep(0.30, 0.46, UV.y)
		* (1.0 - smoothstep(0.72, 0.88, UV.y));
	VERTEX.z += body_mask * breathe * 0.014;
}

void fragment() {
	vec4 color = texture(character_texture, UV);
	float head_region = (1.0 - smoothstep(0.43, 0.52, UV.y))
		* (1.0 - smoothstep(0.53, 0.63, UV.x));
	float tail_region = smoothstep(0.58, 0.69, UV.x)
		* smoothstep(0.49, 0.59, UV.y);
	float region = 1.0;
	if (region_mode == 0) {
		region = 1.0 - max(head_region, tail_region);
	} else if (region_mode == 1) {
		region = head_region;
	} else {
		region = tail_region;
	}
	ALBEDO = color.rgb;
	ALPHA = color.a * region;
	ALPHA_SCISSOR_THRESHOLD = 0.15;
	ROUGHNESS = 0.88;
	SPECULAR = 0.20;
	EMISSION = color.rgb * 0.24;
}
