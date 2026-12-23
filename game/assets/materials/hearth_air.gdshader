shader_type spatial;
render_mode unshaded, blend_premul_alpha, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled, skip_vertex_transform;
#include "air.gdshaderinc"
// What hangs in the air round a fire: its halo, embers and a little smoke, all of one fire in one mesh. Light is added, embers and smoke cover.
// Quads that turn to the eye: UV = the corner, UV2.x = 0 halo, 1 ember, 2 smoke; UV2.y = its own time. INSTANCE_CUSTOM as in flame.gdshader.
uniform float dark = 0.0;
uniform vec4 pursuer = vec4(0.0);
uniform vec2 reach = vec2(9.0, 30.0);

varying float kind;
varying float strength;

void vertex() {
	vec3 home = MODEL_MATRIX[3].xyz;
	float left = 1.0 - pursuer.w * (1.0 - smoothstep(reach.x, reach.y, distance(home, pursuer.xyz)));
	float lamp = step(0.5, INSTANCE_CUSTOM.x);
	float size = length(MODEL_MATRIX[0].xyz);
	float t = TIME + INSTANCE_CUSTOM.y * 17.0;
	float far = distance(home, CAMERA_POSITION_WORLD);
	kind = UV2.x;
	vec3 at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float wide;
	float near = 0.0;
	if (kind < 0.5) {
		// It keeps some size however far off it is: a lantern is what one steers by.
		wide = mix(max(1.9 * size, far * 0.060), max(0.85, far * 0.034), lamp) * (1.0 + 0.05 * sin(t * 7.0) + 0.03 * sin(t * 17.0));
		float haze = 0.45 * smoothstep(air_range.x, air_range.y, far);
		float wall = squall.w > 0.0 ? exp(-squall_path(CAMERA_POSITION_WORLD, home, far) * squall.w) : 1.0;
		strength = smoothstep(0.08, 0.6, dark) * left * (1.0 - haze) * wall * (0.94 + 0.06 * sin(t * 11.0)) * mix(mix(0.42, 0.75, lamp), 1.5, smoothstep(6.0, 40.0, far));
		near = min(0.5, far * 0.3);
	} else {
		bool ember = kind < 1.5;
		float age = fract(t * (ember ? 0.42 + 0.2 * fract(UV2.y * 7.3) : 0.16) + UV2.y);
		float a = UV2.y * 40.0;
		vec2 lean = vec2(0.35, 0.22) * age * age;
		at.y += size * (ember ? 0.35 + 1.9 * age : 0.95 + 2.6 * age);
		at.xz += size * ((ember ? 0.24 : 0.14) * vec2(sin(a + t * 1.3 + age * 4.0), cos(a * 1.7 + t + age * 3.0)) * (0.4 + age) + lean * (ember ? 1.0 : 2.4));
		wide = size * (ember ? 0.032 * (1.0 - 0.5 * age) : 0.16 + 0.42 * age);
		strength = left * smoothstep(0.0, 0.12, age) * (ember ? smoothstep(1.0, 0.7, age) * mix(0.35, 1.0, dark) : (1.0 - age) * mix(0.22, 0.34, dark)) * smoothstep(75.0, 55.0, far);
	}
	vec3 seen = (VIEW_MATRIX * vec4(at, 1.0)).xyz;
	seen *= 1.0 - near / max(length(seen), 0.01);
	seen.xy += (UV * 2.0 - 1.0) * wide * step(0.004, strength);
	VERTEX = seen;
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	if (kind < 0.5) {
		float d = length(p);
		float soft = max(1.0 - d, 0.0);
		// Two flat rings under a soft one: painted light, not a lens.
		float a = soft * soft * 0.62 + 0.07 * smoothstep(0.52, 0.47, d) + 0.10 * smoothstep(0.25, 0.21, d);
		ALBEDO = mix(vec3(1.0, 0.50, 0.17), vec3(1.0, 0.76, 0.40), soft * soft) * a * strength;
		ALPHA = 0.0;
	} else if (kind < 1.5) {
		float a = step(abs(p.x) + abs(p.y), 1.0) * strength;
		ALBEDO = vec3(1.0, 0.52, 0.16) * a;
		ALPHA = a;
	} else {
		vec2 q = abs(p);
		float d = max(max(q.x, q.y), (q.x + q.y) * 0.72);
		float a = strength * smoothstep(0.95, 0.80, d);
		ALBEDO = mix(vec3(0.80, 0.83, 0.90), vec3(0.40, 0.42, 0.56), dark) * a;
		ALPHA = a;
	}
}
