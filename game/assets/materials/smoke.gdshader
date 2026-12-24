shader_type spatial;
render_mode unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
#include "brush.gdshaderinc"
// Smoke from a chimney: one tall strip that turns to the eye, leans with the wind and breaks up into dabs as it climbs.
uniform vec3 lit = vec3(1.0, 0.90, 0.84);
uniform vec3 shade = vec3(0.62, 0.60, 0.76);
uniform vec2 lean = vec2(0.3, 0.1);
uniform float tall = 17.0;
uniform float wide = 1.0;
uniform float own = 0.0;  // its own light, of a flare: neither the night nor the haze takes it all
varying float phase;
varying vec3 at;

void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	phase = fract(foot.x * 0.137 + foot.z * 0.071) * 10.0;
	float h = UV.y;
	vec3 mid = foot + vec3(0.0, h * tall, 0.0) + vec3(lean.x, 0.0, lean.y) * h * h * tall * 0.55;
	mid.xz += vec2(sin(h * 7.0 - TIME * 0.7 + phase), cos(h * 5.0 - TIME * 0.55 + phase)) * h * 0.75 * wide;
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), INV_VIEW_MATRIX[3].xyz - mid));
	at = mid + side * (UV.x - 0.5) * mix(0.75, 5.2, sqrt(h) * h * 0.6 + h * 0.4) * wide;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
}

void fragment() {
	float h = UV.y;
	float x = (UV.x - 0.5) * 2.0;
	float reps = tall / 17.0;  // the dabs keep their size, however high it stands
	vec4 a = texture(brush, vec2(UV.x * 0.22 + phase, h * 0.75 * reps - TIME * 0.045 + phase));
	vec4 b = texture(brush, vec2(UV.x * 0.10 - phase, h * 0.34 * reps - TIME * 0.026));
	float body = 1.0 - x * x + (a.g - 0.5) * (1.1 + own * 0.9) + (b.r - 0.5) * (0.9 + own * 1.3);
	float cover = smoothstep(0.34, 0.74, body) * smoothstep(0.0, 0.03, h) * (1.0 - h) * mix(0.92, 0.78, own);
	float day = 1.0 - 0.78 * to_sun_dark.w * (1.0 - own);
	ALBEDO = mix(shade, lit, clamp(0.5 - x * 0.45 + (a.r - 0.5) * 0.9, 0.0, 1.0)) * day;
	vec4 f = air(CAMERA_POSITION_WORLD, at);
	ALBEDO = mix(ALBEDO, pow(f.rgb, vec3(1.0 / 2.2)), f.a * mix(0.8, 0.3, own));
	ALPHA = cover;
}
