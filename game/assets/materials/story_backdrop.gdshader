shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled;
// Distant massifs carry baked light and haze in COLOR_0; the story relights them with a tint and a haze veil.
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 haze : source_color = vec3(0.8, 0.73, 0.87);
uniform float veil = 0.0;
void fragment() {
	ALBEDO = mix(COLOR.rgb * tint, haze, veil);
}
