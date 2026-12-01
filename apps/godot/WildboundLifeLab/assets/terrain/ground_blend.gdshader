shader_type spatial;
render_mode depth_prepass_alpha, cull_disabled;

uniform sampler2D ground_albedo : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D ground_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D ground_roughness : repeat_enable, filter_linear_mipmap;
uniform vec3 foliage_tint : source_color = vec3(0.52, 0.70, 0.43);
uniform float tile_scale = 3.0;

varying float world_depth;

void vertex() {
	world_depth = (MODEL_MATRIX * vec4(VERTEX, 1.0)).z;
}

void fragment() {
	vec2 tiled_uv = UV * tile_scale;
	ALBEDO = texture(ground_albedo, tiled_uv).rgb * foliage_tint;
	NORMAL_MAP = texture(ground_normal, tiled_uv).rgb;
	NORMAL_MAP_DEPTH = 0.55;
	ROUGHNESS = texture(ground_roughness, tiled_uv).r;
	ALPHA = 0.55 * smoothstep(-3.0, 0.2, world_depth);
}
