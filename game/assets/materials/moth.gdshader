shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// Lantern Moths: flocks that drift along a trail. The script only says where the trail runs.
uniform float strength = 1.0;
varying float glow;

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	vec3 home = MODEL_MATRIX[3].xyz;
	float t = TIME * (0.5 + r.x * 0.4) + r.y * 40.0;
	vec3 centre = home + vec3(sin(t * 1.3) + 0.4 * sin(t * 3.1), 0.55 * sin(t * 1.9 + r.z * 6.0), cos(t * 1.1) + 0.4 * cos(t * 2.7)) * (0.6 + r.w);
	vec3 heading = normalize(vec3(cos(t * 1.3), 0.0, -sin(t * 1.1)) + vec3(0.001));
	vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), heading));
	float beat = sin(TIME * (13.0 + 5.0 * r.x) + r.y * 20.0) * 1.05;
	float w = abs(VERTEX.x);
	vec3 local = right * sign(VERTEX.x) * w * cos(beat) + vec3(0.0, 1.0, 0.0) * (VERTEX.y + w * sin(beat)) + heading * VERTEX.z;
	float far_ = distance(INV_VIEW_MATRIX[3].xyz, centre);
	glow = 0.75 + 0.25 * sin(t * 2.0);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(centre + local * (1.0 + far_ * 0.035), 1.0)).xyz;
}

void fragment() {
	ALBEDO = mix(vec3(1.0, 0.72, 0.36), vec3(1.0, 0.95, 0.76), glow);
	ALPHA = strength;
}
