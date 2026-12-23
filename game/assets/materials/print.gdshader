shader_type spatial;
render_mode specular_disabled, depth_draw_never;
#include "air.gdshaderinc"
#include "brush.gdshaderinc"
// A boot gone through the crust: a deep hole with steep walls, a floor in blue shade and broken snow thrown up round the edge.
// UV runs over the quad in its own metres. COLOR.rgb is what lies in it (white for snow), COLOR.a how deep it went.
uniform vec3 snow : source_color = vec3(0.925, 0.918, 0.945);

varying vec2 at;
varying vec3 wpos;
varying vec3 side;
varying vec3 up;
varying vec3 back;

void vertex() {
	at = VERTEX.xz;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	side = normalize((MODELVIEW_MATRIX * vec4(1.0, 0.0, 0.0, 0.0)).xyz);
	up = normalize((MODELVIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	back = normalize((MODELVIEW_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz);
}

float hole(vec2 p) {
	// sole and heel, run together
	float sole = length((p - vec2(0.0, -0.075)) / vec2(0.100, 0.150)) - 1.0;
	float heel = length((p - vec2(0.0, 0.130)) / vec2(0.080, 0.095)) - 1.0;
	float k = clamp(0.5 + 0.5 * (heel - sole) / 0.5, 0.0, 1.0);
	return (mix(heel, sole, k) - 0.5 * k * (1.0 - k)) * 0.095;
}

void fragment() {
	vec4 b = texture(brush, wpos.xz * 0.9);
	float torn = (b.g - 0.5) * 0.050 + (b.r - 0.5) * 0.040;
	float d = hole(at) + torn;
	vec2 e = vec2(0.012, 0.0);
	vec2 out_ = normalize(vec2(hole(at + e.xy) - hole(at - e.xy), hole(at + e.yx) - hole(at - e.yx)) + 1e-5);
	float wall = smoothstep(-0.050, -0.012, d) * smoothstep(0.010, -0.004, d);   // falls inward
	float lip = smoothstep(0.0, 0.016, d) * smoothstep(0.075, 0.020, d);          // crumbs that fall away outward
	vec2 lean = -out_ * wall * 1.9 + out_ * lip * 0.75;
	vec3 n = normalize(vec3(lean.x, 1.0, lean.y));
	NORMAL = normalize(side * n.x + up * n.y + back * n.z);
	float under = smoothstep(0.004, -0.030, d);
	vec3 c = snow * mix(vec3(1.0), vec3(0.66, 0.70, 0.88), under);
	c *= 1.0 + (b.r - 0.5) * 0.16;
	c = mix(c, COLOR.rgb * mix(0.72, 1.0, b.r), under * step(COLOR.g, 0.8) * smoothstep(0.20, 0.45, b.a * 0.4 + b.g * 0.6));
	ALBEDO = c;
	ALPHA = clamp(max(under, max(wall, lip * smoothstep(0.35, 0.55, b.g + lip * 0.25))), 0.0, 1.0) * COLOR.a * smoothstep(38.0, 24.0, length(VERTEX));
	ROUGHNESS = 1.0;
	FOG = air(CAMERA_POSITION_WORLD, wpos);
}

void light() {
	DIFFUSE_LIGHT += LIGHT_COLOR * (smoothstep(0.12, 0.42, dot(NORMAL, LIGHT)) * ATTENUATION * (LIGHT_IS_DIRECTIONAL ? cloud_light(wpos) : 1.0) / PI);
}
