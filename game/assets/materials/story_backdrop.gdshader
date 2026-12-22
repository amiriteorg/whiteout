shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled;
// Distant massifs carry baked light and haze in COLOR_0; the story relights them with a tint and a haze veil.
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 haze : source_color = vec3(0.8, 0.73, 0.87);
uniform float veil = 0.0;

// COLOR_0 is stored linear (glTF); Compatibility shows ALBEDO as it is, so encode once, per vertex.
vec3 to_screen(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}

void vertex() {
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = to_screen(COLOR.rgb);
	}
}

void fragment() {
	ALBEDO = mix(COLOR.rgb * tint, haze, veil);
}
