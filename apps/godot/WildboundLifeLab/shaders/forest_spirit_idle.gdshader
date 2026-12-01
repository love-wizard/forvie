shader_type canvas_item;

uniform float motion_strength : hint_range(0.0, 1.0) = 1.0;
uniform float nod_amount : hint_range(0.0, 1.0) = 0.0;
uniform float shake_amount : hint_range(-1.0, 1.0) = 0.0;
uniform sampler2D groom_texture : source_color, filter_linear_mipmap;
uniform float groom_mix : hint_range(0.0, 1.0) = 0.0;
uniform float crouch_amount : hint_range(0.0, 1.0) = 0.0;
uniform sampler2D airborne_texture : source_color, filter_linear_mipmap;
uniform float airborne_mix : hint_range(0.0, 1.0) = 0.0;
uniform sampler2D blink_texture : source_color, filter_linear_mipmap;
uniform float blink_mix : hint_range(0.0, 1.0) = 0.0;
void fragment() {
	vec2 source_uv = UV;
	float head = (1.0 - smoothstep(0.34, 0.58, UV.y))
		* (1.0 - smoothstep(0.52, 0.69, UV.x));
	float tail = smoothstep(0.60, 0.88, UV.x)
		* smoothstep(0.43, 0.62, UV.y)
		* (1.0 - smoothstep(0.88, 1.0, UV.y));
	float chest = smoothstep(0.32, 0.43, UV.y)
		* (1.0 - smoothstep(0.61, 0.73, UV.y))
		* (1.0 - smoothstep(0.36, 0.52, UV.x));
	source_uv.x -= motion_strength * head * 0.006 * sin(TIME * 0.82);
	source_uv.y -= motion_strength * head * 0.003 * sin(TIME * 1.15);
	source_uv.x -= head * shake_amount * 0.030;
	source_uv.y -= head * nod_amount * 0.025;
	source_uv.y -= motion_strength * tail * 0.012 * sin(TIME * 1.48);
	source_uv.y -= motion_strength * chest * 0.002 * sin(TIME * 1.60);
	float leg_bend = exp(-pow((UV.y - 0.81) / 0.085, 2.0));
	float front_legs = exp(-pow((UV.x - 0.27) / 0.13, 2.0));
	float back_legs = exp(-pow((UV.x - 0.56) / 0.15, 2.0));
	source_uv.x += crouch_amount * leg_bend * (front_legs - back_legs) * 0.018;
	source_uv.y -= crouch_amount * (1.0 - smoothstep(0.66, 0.95, UV.y)) * 0.026;
	vec4 pixel = texture(TEXTURE, source_uv);
	if (blink_mix > 0.0) {
		vec2 eye_offset = (UV - vec2(0.315, 0.29)) / vec2(0.17, 0.09);
		float eye_mask = 1.0 - smoothstep(0.70, 1.0, length(eye_offset));
		pixel = mix(pixel, texture(blink_texture, source_uv), blink_mix * eye_mask);
	}
	if (groom_mix > 0.0) {
		vec2 mouth_offset = (UV - vec2(0.205, 0.49)) / vec2(0.105, 0.11);
		float mouth_mask = 1.0 - smoothstep(0.58, 1.0, length(mouth_offset));
		pixel = mix(pixel, texture(groom_texture, source_uv), groom_mix * mouth_mask);
	}
	if (airborne_mix > 0.0) {
		pixel = mix(pixel, texture(airborne_texture, source_uv), airborne_mix);
	}
	bool red_fringe = pixel.r > 0.70 && pixel.r > pixel.g * 1.6 && pixel.b < 0.40;
	bool yellow_fringe = pixel.r > 0.75 && pixel.g > 0.62 && pixel.b < 0.35;
	if (pixel.a < 0.13 && (red_fringe || yellow_fringe)) {
		pixel.a = 0.0;
	}
	COLOR = pixel;
}
