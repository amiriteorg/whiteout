shader_type spatial;
render_mode specular_disabled;
#include "air.gdshaderinc"
#include "brush.gdshaderinc"
// People and animals: soft polygons. The models carry rounded normals; the planes are put back here, half as hard as they are cut.
// Light wraps far round, shadow is never black, and cloth keeps its own colour whatever the sun does.
// COLOR.rgb = linear albedo with AO multiplied in; COLOR.a = 1 - emission.
uniform float facets : hint_range(0.0, 1.0) = 0.48;   // 0 = clay, 1 = cut paper
uniform float lift = 1.30;                            // people must stand out from the world
uniform float own : hint_range(0.0, 1.0) = 0.45;      // how much of the light's colour is ignored
uniform float shade : hint_range(0.0, 1.0) = 0.62;    // how deep a cast shadow goes
uniform float grain = 0.15;                           // pigment, laid along the cloth (UV in metres on the bind pose)
uniform float rim = 0.40;
uniform float emission_strength = 1.0;

varying float cloud;

vec3 to_screen(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}

void vertex() {
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = to_screen(COLOR.rgb);
	}
	cloud = cloud_light((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	float glow = 1.0 - COLOR.a;
	vec3 plane = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	plane *= sign(dot(plane, VIEW));
	NORMAL = normalize(mix(NORMAL, plane, facets));
	vec3 up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	float sky = 0.5 + 0.5 * dot(NORMAL, up);
	vec3 c = pigment(COLOR.rgb, brush_at(UV * 2.6, length(VERTEX)), grain * (1.0 - glow));
	// Under the chin, the arm, the hem: a little deeper and a little warmer, as a painter would.
	c *= mix(vec3(0.80, 0.72, 0.68), vec3(1.05, 1.06, 0.98), smoothstep(0.05, 0.95, sky));
	float light = max(c.r, max(c.g, c.b));
	ALBEDO = c * (1.0 - glow) * mix(lift, 0.94, light * light * light);  // dark cloth is lifted, white fur is not burnt out
	ROUGHNESS = 1.0;
	EMISSION = c * glow * emission_strength;
	FOG = air(CAMERA_POSITION_WORLD, (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void light() {
	float n = dot(NORMAL, LIGHT);
	if (!LIGHT_IS_DIRECTIONAL) {
		DIFFUSE_LIGHT += LIGHT_COLOR * (ATTENUATION / PI) * (0.18 + 0.82 * smoothstep(-0.35, 0.75, n));
	} else {
		vec3 sun = mix(LIGHT_COLOR, vec3(dot(LIGHT_COLOR, vec3(0.30, 0.55, 0.15))), own);
		float open = mix(1.0 - shade, 1.0, smoothstep(0.05, 0.95, ATTENUATION)) * cloud;
		float r = smoothstep(-0.50, 0.92, n);
		float edge = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
		DIFFUSE_LIGHT += sun * (r * open / PI);
		DIFFUSE_LIGHT += LIGHT_COLOR * (rim * open / PI) * smoothstep(0.55, 1.0, edge) * smoothstep(-0.35, 0.4, n);
		DIFFUSE_LIGHT += sun * (0.20 / PI) * vec3(0.96, 0.96, 1.05) * mix(0.6, 1.0, cloud);
	}
}
