shader_type canvas_item;

uniform sampler2D closed_texture : source_color, filter_linear_mipmap;
uniform float closed_mix : hint_range(0.0, 1.0) = 0.0;
uniform sampler2D lick_texture : source_color, filter_linear_mipmap;
uniform float lick_mix : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec4 pixel = texture(TEXTURE, UV);
	if (closed_mix > 0.0) {
		vec2 left_eye = (UV - vec2(0.42, 0.43)) / vec2(0.14, 0.085);
		vec2 right_eye = (UV - vec2(0.67, 0.45)) / vec2(0.14, 0.085);
		float mask = max(1.0 - smoothstep(0.65, 1.0, length(left_eye)),
			1.0 - smoothstep(0.65, 1.0, length(right_eye)));
		pixel = mix(pixel, texture(closed_texture, UV), closed_mix * mask);
	}
	if (lick_mix > 0.0) {
		vec2 muzzle = (UV - vec2(0.53, 0.55)) / vec2(0.15, 0.09);
		float mask = 1.0 - smoothstep(0.78, 1.0, length(muzzle));
		pixel = mix(pixel, texture(lick_texture, UV), lick_mix * mask);
	}
	bool red_fringe = pixel.r > 0.70 && pixel.r > pixel.g * 1.6 && pixel.b < 0.40;
	bool yellow_fringe = pixel.r > 0.75 && pixel.g > 0.62 && pixel.b < 0.35;
	if (pixel.a < 0.13 && (red_fringe || yellow_fringe)) {
		pixel.a = 0.0;
	}
	COLOR = pixel;
}
