shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D base_color_texture : source_color;
uniform sampler2D normal_texture : hint_normal;
uniform float moss_strength : hint_range(0.0, 1.0) = 0.78;

vec3 rgb_to_hsv(vec3 c) {
    vec4 k = vec4(0.0, -1.0 / 3.0, 2.0 / 3.0, -1.0);
    vec4 p = mix(vec4(c.bg, k.wz), vec4(c.gb, k.xy), step(c.b, c.g));
    vec4 q = mix(vec4(p.xyw, c.r), vec4(c.r, p.yzx), step(p.x, c.r));
    float d = q.x - min(q.w, q.y);
    float e = 1.0e-10;
    return vec3(abs(q.z + (q.w - q.y) / (6.0 * d + e)), d / (q.x + e), q.x);
}

vec3 hsv_to_rgb(vec3 c) {
    vec3 p = abs(fract(c.xxx + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0);
    return c.z * mix(vec3(1.0), clamp(p - 1.0, 0.0, 1.0), c.y);
}

void fragment() {
    vec4 base = texture(base_color_texture, UV);
    float orange_mask = smoothstep(0.10, 0.27, base.r - base.g);
    vec3 hsv = rgb_to_hsv(base.rgb);
    hsv.x = fract(hsv.x + 0.20);
    hsv.y *= 0.58;
    ALBEDO = mix(base.rgb, hsv_to_rgb(hsv), orange_mask * moss_strength);
    NORMAL_MAP = texture(normal_texture, UV).rgb;
    METALLIC = 0.0;
    ROUGHNESS = 0.82;
}
