shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
// Fire in flat tones: tongues that lick upwards, pale in the middle and red at the edge. Every fire and lantern in the valley is an instance of
// one of two meshes (Hearths), so nothing here is moved by a script.
// COLOR.r = how far up its tongue a point is, COLOR.g = which tongue, COLOR.b = 1: the dark glass of a lantern that is out.
// INSTANCE_CUSTOM.x = 0 fire, 1 lantern; .y = its own time.
uniform float dark = 0.0;                     // Atmosphere: how much a flame matters now
uniform vec4 pursuer = vec4(0.0);             // where it stands, and how much of it is in the air: fire dies there
uniform vec2 reach = vec2(9.0, 30.0);         // metres from it: out, and untouched

varying float up;
varying float glass;
varying float far;
varying float lantern;

void vertex() {
	vec3 home = MODEL_MATRIX[3].xyz;
	float left = 1.0 - pursuer.w * (1.0 - smoothstep(reach.x, reach.y, distance(home, pursuer.xyz)));
	float lamp = step(0.5, INSTANCE_CUSTOM.x);
	float burn = mix(mix(0.5, 1.0, dark), smoothstep(0.08, 0.45, dark), lamp) * left;
	lantern = lamp;
	up = COLOR.r;
	glass = COLOR.b;
	far = distance(home, CAMERA_POSITION_WORLD);
	if (glass > 0.5) {
		VERTEX *= step(burn, 0.35);
	} else {
		float t = TIME + INSTANCE_CUSTOM.y * 17.0;
		float own = COLOR.g * 6.283;
		float lick = 0.5 + 0.5 * sin(t * (6.0 + COLOR.g * 5.0) + own);
		VERTEX.y *= burn * (0.80 + 0.34 * lick);
		VERTEX.xz *= burn * (1.0 - 0.10 * lick);
		vec2 sway = vec2(sin(t * 3.7 + own - up * 2.6), cos(t * 2.9 + own * 1.7 - up * 2.2));
		VERTEX.xz += sway * up * up * burn * mix(0.17, 0.012, lamp);
		// A lantern's flame is painted before its glass, which is not one to be seen through.
		VERTEX += transpose(mat3(MODEL_MATRIX)) * normalize(CAMERA_POSITION_WORLD - home) * 0.13 * lamp;
	}
}

void fragment() {
	float facing = abs(dot(normalize(NORMAL), VIEW)) - up * 0.50 - 0.16 - lantern * 0.22;
	float edge = 0.03 + min(far * 0.004, 0.3);
	vec3 c = mix(vec3(0.90, 0.33, 0.13), vec3(1.0, 0.60, 0.20), smoothstep(0.24 - edge, 0.24 + edge, facing));
	c = mix(c, vec3(1.0, 0.89, 0.56), smoothstep(0.58 - edge, 0.58 + edge, facing));
	ALBEDO = mix(c, mix(vec3(0.25, 0.28, 0.35), vec3(0.09, 0.11, 0.18), dark), step(0.5, glass));
}
