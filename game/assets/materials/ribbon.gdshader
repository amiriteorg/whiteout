shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
// A living band of light between two world points: Aurora Thread, the tails of spirits, the air behind a manta.
// The mesh is a strip along V; everything happens here, so the script only moves the two ends.
uniform vec3 from_point = vec3(0.0);
uniform vec3 to_point = vec3(0.0, 1.0, 0.0);
uniform float width = 0.22;
uniform float wave = 0.35;
uniform float strength = 1.0;
uniform float reach : hint_range(0.0, 1.0) = 1.0;  // grows from the hand
uniform vec4 near_colour : source_color = vec4(0.33, 0.93, 0.80, 1.0);
uniform vec4 far_colour : source_color = vec4(0.55, 0.45, 0.98, 1.0);

void vertex() {
	float t = UV.y * reach;
	vec3 axis = to_point - from_point;
	vec3 dir = normalize(axis + vec3(0.0, 0.0001, 0.0));
	vec3 side = normalize(cross(dir, vec3(0.02, 1.0, 0.03)));
	vec3 lift = cross(side, dir);
	float loose = sin(t * PI) * wave;
	vec3 p = from_point + axis * t;
	p += side * loose * sin(t * 9.0 - TIME * 3.1) + lift * loose * (0.8 * sin(t * 6.0 - TIME * 2.3 + 1.0) + 0.5);
	vec3 face = normalize(cross(dir, INV_VIEW_MATRIX[3].xyz - p));
	p += face * (UV.x - 0.5) * width * (0.45 + 0.9 * sin(t * PI) + 0.25 * sin(t * 21.0 - TIME * 6.0));
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
}

void fragment() {
	float across = 1.0 - abs(UV.x - 0.5) * 2.0;
	float core = smoothstep(0.55, 1.0, across);
	float strands = 0.6 + 0.4 * sin(UV.x * 26.0 + UV.y * 8.0 - TIME * 4.0);
	vec3 c = mix(near_colour.rgb, far_colour.rgb, UV.y + 0.15 * sin(UV.y * 12.0 - TIME * 2.0));
	ALBEDO = mix(c, vec3(0.93, 1.0, 0.98), core * 0.8);
	ALPHA = clamp(pow(across, 1.3) * mix(strands, 1.0, core) * strength, 0.0, 1.0) * smoothstep(0.0, 0.05, UV.y) * smoothstep(1.0, 0.94, UV.y);
}
