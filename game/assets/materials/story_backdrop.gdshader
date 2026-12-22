shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled;
#include "air.gdshaderinc"
#include "brush.gdshaderinc"
// Distant massifs carry baked light and haze in COLOR_0; the story relights them with a tint and a haze veil.
uniform vec3 tint : source_color = vec3(1.0);
uniform float veil = 0.0;

// COLOR_0 is stored linear (glTF); Compatibility shows ALBEDO as it is, so encode once, per vertex.
vec3 to_screen(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = to_screen(COLOR.rgb);
	}
}

void fragment() {
	vec3 way = normalize(wpos - CAMERA_POSITION_WORLD);
	vec3 tone = air_tone(way);
	float turn_ = atan(wpos.x, -wpos.z) / TAU + 0.5;
	vec3 own = pigment(COLOR.rgb, textureLod(brush, vec2(turn_ * 15.0, wpos.y / 340.0), 0.5), 0.34);
	own = mix(own, vec3(dot(own, vec3(0.3, 0.59, 0.11))), to_sun_dark.w * 0.8);  // moonlight has no warm side
	vec3 c = mix(own * tint, tone, veil);
	c = mix(c, tone, 0.55 * smoothstep(0.13, -0.02, way.y));  // the air is thickest where the mountains stand in it
	float wall = squall.w > 0.0 ? 1.0 - exp(-squall_path(CAMERA_POSITION_WORLD, wpos, length(wpos - CAMERA_POSITION_WORLD)) * squall.w) : 0.0;
	ALBEDO = mix(c, mix(tone, vec3(0.80, 0.84, 0.90), 0.45 * (1.0 - to_sun_dark.w)), wall);
}
