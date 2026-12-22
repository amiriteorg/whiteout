shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled;
// Mountains carry their own painted sunlight and haze in COLOR_0. tint moves them with the mood of the sky.
uniform vec3 tint : source_color = vec3(1.0);

// COLOR_0 is stored linear (glTF). Compatibility reads ALBEDO/EMISSION as sRGB, so encode once, per vertex.
vec3 to_screen(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}

void vertex() {
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = to_screen(COLOR.rgb);
	}
}
void fragment() {
	ALBEDO = COLOR.rgb * tint;
}
