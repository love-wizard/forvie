shader_type canvas_item;

void fragment() {
	vec4 pixel = texture(TEXTURE, UV);
	vec2 front = (UV - vec2(0.23, 0.58)) / vec2(0.19, 0.20);
	vec2 rear = (UV - vec2(0.56, 0.58)) / vec2(0.20, 0.19);
	float cover = max(1.0 - smoothstep(0.58, 1.0, length(front)),
		1.0 - smoothstep(0.58, 1.0, length(rear)));
	pixel.a *= cover;
	COLOR = pixel;
}
