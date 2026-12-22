shader_type spatial;
render_mode specular_disabled;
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
	float s = smoothstep(0.0, 0.05, n + (1.0 - COLOR.a) * 0.62 + drift - 0.80);
	vec3 v = normalize(VIEW);
	float up = clamp(dot(NORMAL, v), 0.0, 1.0);
	float f = pow(1.0 - up, 4.0) * fresnel_max * (1.0 - s);
	vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-v, NORMAL), 0.0)).xyz;
	float g = pow(clamp(dot(normalize(vec3(r.x, r.y * 0.3, r.z)), normalize(vec3(to_sun.x, to_sun.y * 0.3, to_sun.z))), 0.0, 1.0), 20.0);
	ALBEDO = mix(min(COLOR.rgb * 1.12, vec3(1.0)), snow * mix(vec3(1.0), vec3(0.92, 0.94, 0.98), smoothstep(0.45, 0.70, n3)), s) * (1.0 - f);
	EMISSION = sky_tint * f * 0.80 + sun_tint * (g * streak * (1.0 - s) * (0.2 + f));
	ROUGHNESS = 1.0;
}

void light() {
	DIFFUSE_LIGHT += LIGHT_COLOR * (smoothstep(ramp_lo, ramp_hi, dot(NORMAL, LIGHT)) * ATTENUATION / PI);
}
