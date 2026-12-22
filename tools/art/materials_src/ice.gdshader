shader_type spatial;
render_mode specular_disabled;
#include "air.gdshaderinc"
#include "snow.gdshaderinc"
#include "brush.gdshaderinc"
// Lake: painted plates, wind-laid snow with crisp edges, sky tint at grazing angles, one broad warm sun streak.
// 1 - COLOR.a = how much snow has gathered (1 at the shore).
uniform vec3 snow : source_color = vec3(0.925, 0.918, 0.945);
uniform vec3 sky_tint : source_color = vec3(0.80, 0.78, 0.92);
uniform vec3 sun_tint : source_color = vec3(1.0, 0.76, 0.70);
uniform float fresnel_max = 0.42;
uniform float streak = 0.55;
uniform float drift = 0.10;
uniform vec3 to_sun = vec3(-0.80661, 0.40674, -0.42888);
uniform float ramp_lo = 0.0;
uniform float ramp_hi = 0.40;

varying vec3 wpos;
varying float glint;
varying float ragged;

// COLOR_0 is stored linear (glTF). Compatibility reads ALBEDO/EMISSION as sRGB, so encode once, per vertex.
vec3 to_screen(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}

float h21(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x * 7.13);
}
float vn(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = to_screen(COLOR.rgb);
	}
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 q = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * wpos.xz;
	float n = vn(q * vec2(0.045, 0.16)) * 0.62 + vn(q * vec2(0.17, 0.52) + 9.1) * 0.38;
	float n3 = vn(q * vec2(0.37, 1.9) + 4.7);
	float far = length(VERTEX);
	vec4 b = brush_at(q * vec2(0.8, 1.3), far);
	ragged = b.g - 0.5;
	vec4 grain = texture(snow_detail, q * vec2(0.055, 0.11));
	float s = smoothstep(0.0, 0.035, n + ragged * 0.045 + (grain.b - 0.35) * 0.16 * smoothstep(90.0, 12.0, far) + (1.0 - COLOR.a) * 0.62 + drift - 0.80);
	// Pressure seams: long white veins that wander over the lake and swell where they meet.
	vec2 wander = (texture(snow_detail, wpos.xz * 0.019).aa - 0.5) * 0.05;
	float line_a = abs(textureLod(snow_detail, wpos.xz * 0.0053 + wander + 0.13, 0.0).a - 0.50);
	float line_b = abs(textureLod(snow_detail, wpos.zx * 0.0088 - wander + 0.57, 0.0).a - 0.52);
	float seam = max(smoothstep(0.020, 0.010, line_a + ragged * 0.012), smoothstep(0.012, 0.005, line_b + ragged * 0.010) * 0.9);
	s = max(s, seam);
	Snow laid = snow_at(wpos, far, VIEW, s);
	NORMAL = normalize(NORMAL - (VIEW_MATRIX * vec4(laid.lean, 0.0)).xyz);
	glint = laid.glint;
	// Under the surface: veins and trapped air at two depths, which slide against each other as you move.
	vec3 down = wpos - CAMERA_POSITION_WORLD;
	vec2 slide = down.xz / max(-down.y, 0.6);
	float near = smoothstep(46.0, 6.0, far) * (1.0 - s);
	vec4 upper = texture(snow_detail, wpos.xz * 0.045 + slide * 0.010);
	vec4 lower = texture(snow_detail, wpos.zx * 0.021 + slide.yx * 0.016 + 0.4);
	float vein = smoothstep(0.014, 0.0, abs(upper.a - 0.50)) * 0.55 + smoothstep(0.012, 0.0, abs(lower.a - 0.47)) * 0.30;
	float deep = smoothstep(0.36, 0.66, lower.a);
	vec2 b_at = wpos.xz * 5.0 + slide * 0.6;
	float b_pick = h21(floor(b_at));
	float bubble = step(0.90, b_pick) * smoothstep(0.62, 0.72, upper.a + 0.12) * smoothstep(0.10 + 0.22 * fract(b_pick * 91.0), 0.05, length(fract(b_at) - 0.5));
	vec3 v = normalize(VIEW);
	float up = clamp(dot(NORMAL, v), 0.0, 1.0);
	float f = pow(1.0 - up, 4.0) * fresnel_max * (1.0 - s);
	vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-v, NORMAL), 0.0)).xyz;
	float g = pow(clamp(dot(normalize(vec3(r.x, r.y * 0.3, r.z)), normalize(vec3(to_sun.x, to_sun.y * 0.3, to_sun.z))), 0.0, 1.0), 20.0);
	vec3 ice = pigment(min(COLOR.rgb * vec3(1.22, 1.14, 1.16) + vec3(0.05, 0.03, 0.05), vec3(1.0)), b, 0.26);
	ice = mix(ice, ice * vec3(0.66, 0.80, 0.86), deep * near * 0.85);
	ice = mix(ice, vec3(0.86, 0.95, 0.97), clamp(vein + bubble * 0.7, 0.0, 1.0) * near * 0.7);
	ALBEDO = mix(ice, pigment(snow, b, 0.12) * laid.tone * mix(vec3(1.0), vec3(0.92, 0.94, 0.98), smoothstep(0.45, 0.70, n3)), s) * (1.0 - f);
	EMISSION = sky_tint * f * 0.80 + sun_tint * (g * streak * (1.0 - s) * (0.2 + f));
	ROUGHNESS = 1.0;
	FOG = air(CAMERA_POSITION_WORLD, wpos);
}

void light() {
	DIFFUSE_LIGHT += LIGHT_COLOR * (smoothstep(ramp_lo, ramp_hi, dot(NORMAL, LIGHT)) * smoothstep(0.30, 0.68, ATTENUATION + ragged * 0.6) * (LIGHT_IS_DIRECTIONAL ? cloud_light(wpos) : 1.0) / PI) * (1.0 + glint * 6.0);
}
