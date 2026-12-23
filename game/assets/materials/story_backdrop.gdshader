shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled;
#include "air.gdshaderinc"
#include "brush.gdshaderinc"
// Distant massifs carry baked light and haze in COLOR_0; the story relights them with a tint and a haze veil.
uniform vec3 tint : source_color = vec3(1.0);
uniform float veil = 0.0;
uniform float dusk = 0.0;  // the valley is in shade, but the tips still have the sun

// The ranges behind the first are the same mountains larger, turned and lower. The camera sees 2600 m, so they are drawn nearer than they are,
// on the line from the eye, which looks the same: x and y are the nearest and furthest they are drawn at, z and w the distances that stand for.
uniform vec4 fold = vec4(0.0);
uniform float pale : hint_range(0.0, 1.0) = 0.0;
uniform vec3 pale_tone = vec3(0.74, 0.79, 0.89);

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
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(wpos, 1.0);
	if (fold.y > 0.0) {
		vec3 eye = INV_VIEW_MATRIX[3].xyz;
		float far = distance(wpos, eye);
		vec3 drawn = eye + (wpos - eye) / far * mix(fold.x, fold.y, clamp((far - fold.z) / (fold.w - fold.z), 0.0, 1.0));
		POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(length(VERTEX.xz) < 1050.0 || PROJECTION_MATRIX[3][3] == 1.0 ? eye : drawn, 1.0);  // the lit windows belong to the first ring only, and the map's picture shows no more than that
	}
}

void fragment() {
	vec3 way = normalize(wpos - CAMERA_POSITION_WORLD);
	vec3 tone = air_tone(way);
	float turn_ = atan(wpos.x, -wpos.z) / TAU + 0.5;
	vec3 own = pigment(COLOR.rgb, textureLod(brush, vec2(turn_ * 15.0, wpos.y / 340.0), 0.5), 0.34);
	// Snow stays pale even in its own shade and rock is slate, never navy: a mountain an hour's walk away is painted in three close tones.
	float value = dot(own, vec3(0.3, 0.59, 0.11));
	vec3 soft = mix(mix(vec3(0.45, 0.49, 0.60), vec3(0.74, 0.77, 0.88), smoothstep(0.24, 0.58, value)), vec3(1.0, 0.93, 0.87), smoothstep(0.62, 0.86, value));
	own = mix(own, soft, 0.72 * (1.0 - to_sun_dark.w));
	own = mix(own, vec3(dot(own, vec3(0.3, 0.59, 0.11))) * vec3(0.86, 0.97, 1.12), to_sun_dark.w * (1.0 - 0.75 * dusk));  // moonlight has no warm side
	float tip = dusk * smoothstep(0.55, 0.80, own.r) * smoothstep(60.0, 260.0, wpos.y);
	vec3 c = mix(own * mix(tint, vec3(1.0, 0.72, 0.62), tip), mix(pale_tone, tone, 0.6 * smoothstep(0.10, 0.0, way.y)), pale);
	c = mix(c, tone, veil * (1.0 - tip * 0.7));
	c = mix(c, tone, 0.30 * smoothstep(500.0, 2600.0, length(wpos - CAMERA_POSITION_WORLD)));
	c = mix(c, tone, 0.62 * smoothstep(0.17, -0.02, way.y));  // the air is thickest where the mountains stand in it
	float wall = squall.w > 0.0 ? 1.0 - exp(-squall_path(CAMERA_POSITION_WORLD, wpos, length(wpos - CAMERA_POSITION_WORLD)) * squall.w) : 0.0;
	ALBEDO = mix(c, mix(tone, vec3(0.80, 0.84, 0.90), 0.45 * (1.0 - to_sun_dark.w)), wall);
}
