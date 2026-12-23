shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// A beam of low sun through a gap in the peaks. The strip turns about its own length to face the eye, and lets go of whoever walks into it.
global uniform vec4 to_sun_dark;
uniform vec3 tint = vec3(1.0, 0.80, 0.62);
uniform float strength = 0.0;
uniform vec2 clear = vec2(18.0, 90.0);  // metres from the eye: gone at the first, whole at the second

varying float near;

void vertex() {
	vec3 along = to_sun_dark.xyz;
	vec3 foot = MODEL_MATRIX[3].xyz;
	vec3 mid = foot + along * UV.y * MODEL_MATRIX[1].y;
	vec3 side = normalize(cross(along, INV_VIEW_MATRIX[3].xyz - mid));
	vec3 at = mid + side * (UV.x - 0.5) * MODEL_MATRIX[0].x * mix(1.0, 0.55, UV.y);
	near = smoothstep(clear.x, clear.y, distance(INV_VIEW_MATRIX[3].xyz, at));
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
}

void fragment() {
	float x = UV.x - 0.5;
	float across = exp(-x * x * 16.0) * (0.80 + 0.20 * sin(UV.x * 17.0 + TIME * 0.13)) * smoothstep(0.5, 0.36, abs(x));
	float length_ = smoothstep(0.0, 0.50, UV.y) * smoothstep(1.0, 0.35, UV.y);
	ALBEDO = tint * (across * length_ * near * strength * (0.85 + 0.15 * sin(TIME * 0.21 + MODEL_MATRIX[3].x)));
}
