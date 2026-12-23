shader_type spatial;
render_mode specular_disabled, unshaded;
#include "air.gdshaderinc"
// Open water between the ice: black, moving a little, and a mirror of whatever stands behind it.
uniform sampler2D frame : hint_screen_texture, filter_linear, repeat_disable;
uniform vec3 sky_tint : source_color = vec3(0.80, 0.78, 0.92);
uniform vec3 sky_low : source_color = vec3(0.95, 0.72, 0.74);
uniform vec3 deep : source_color = vec3(0.012, 0.085, 0.125);
varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float far = length(VERTEX);
	vec2 a = texture(snow_detail, wpos.xz * 0.055 + vec2(TIME * 0.011, TIME * 0.006)).xy;
	vec2 b = texture(snow_detail, wpos.zx * 0.130 - vec2(TIME * 0.016, TIME * 0.009)).xy;
	vec2 lean = (a + b - 1.0) * 0.13;
	vec3 v = normalize(VIEW);
	vec3 flat_up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	vec3 up = normalize(flat_up + (VIEW_MATRIX * vec4(lean.x, 0.0, lean.y, 0.0)).xyz);
	vec3 bounce = reflect(-v, up);
	vec4 seen = PROJECTION_MATRIX * vec4(VERTEX + bounce * 120.0, 1.0);
	vec2 at = seen.xy / max(seen.w, 0.001) * 0.5 + 0.5;
	vec3 up_way = (INV_VIEW_MATRIX * vec4(bounce, 0.0)).xyz;
	vec3 sky = mix(sky_low, sky_tint, smoothstep(0.03, 0.42, up_way.y));
	float inside = smoothstep(0.0, 0.10, at.x) * smoothstep(1.0, 0.90, at.x) * smoothstep(1.0, 0.86, at.y) * step(0.0, at.y) * step(0.0, seen.w);
	vec3 shown = mix(sky, textureLod(frame, at, 0.0).rgb, inside);
	float edge = 1.0 - clamp(dot(up, v), 0.0, 1.0);
	float f = mix(0.05, 0.85, smoothstep(0.40, 0.98, edge));
	float glint = smoothstep(0.985, 0.998, dot(normalize(vec3(up_way.x, up_way.y * 0.3, up_way.z)), normalize(vec3(to_sun_dark.x, to_sun_dark.y * 0.3, to_sun_dark.z))));
	ALBEDO = mix(deep, shown, f) + sky_low * glint * 0.5;
	FOG = air(CAMERA_POSITION_WORLD, wpos);
}
