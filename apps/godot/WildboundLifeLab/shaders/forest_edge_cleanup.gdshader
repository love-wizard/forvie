shader_type canvas_item;

void fragment() {
	vec4 pixel = texture(TEXTURE, UV);
	bool red_fringe = pixel.r > 0.70 && pixel.r > pixel.g * 1.6 && pixel.b < 0.40;
	bool yellow_fringe = pixel.r > 0.75 && pixel.g > 0.62 && pixel.b < 0.35;
	if (pixel.a < 0.13 && (red_fringe || yellow_fringe)) {
		pixel.a = 0.0;
	}
	COLOR = pixel;
}
