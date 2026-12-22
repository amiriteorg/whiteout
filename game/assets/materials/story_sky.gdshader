shader_type sky;
#include "air.gdshaderinc"
#include "brush.gdshaderinc"
// The painted sky from sky.gdshader, plus what the story needs: stars and an aurora for the night.
uniform vec3 zenith : source_color = vec3(0.55, 0.64, 0.85);
uniform vec3 body : source_color = vec3(0.72, 0.69, 0.87);
uniform vec3 band : source_color = vec3(0.98, 0.74, 0.72);
uniform vec3 band_sun : source_color = vec3(1.0, 0.83, 0.70);
uniform vec3 ground : source_color = vec3(0.71, 0.71, 0.86);
uniform vec3 cloud_lit : source_color = vec3(1.0, 0.82, 0.78);
uniform vec3 cloud_shade : source_color = vec3(0.80, 0.68, 0.82);
uniform vec3 sun_col : source_color = vec3(1.0, 0.95, 0.82);
uniform vec3 to_sun = vec3(-0.80661, 0.40674, -0.42888);
uniform float cloud_amount = 1.0;
uniform float glow = 1.0;
uniform float night = 0.0;
uniform float aurora = 0.0;
uniform float veil = 0.0;  // how far up from the horizon the air hides the sky

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 345.45));
	p += dot(p, p + 34.345);
	return fract(p.x * p.y);
}
float vn(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}

float bank(vec2 at) {
	return texture(snow_detail, at * vec2(0.034, 0.075)).a * 0.60 + texture(snow_detail, at * vec2(0.098, 0.190) + 0.37).a * 0.28 + texture(snow_detail, at * vec2(0.31, 0.52) + 0.71).a * 0.12;
}

void sky() {
	vec3 d = EYEDIR;
	float y = d.y;
	vec3 s = normalize(to_sun);
	float az = 0.5 + 0.5 * dot(normalize(d.xz + vec2(1e-5)), normalize(s.xz));
	vec3 b = mix(band, band_sun, az * az);
	vec3 c = mix(b, body, smoothstep(0.04, 0.30, y));
	c = mix(c, zenith, smoothstep(0.22, 0.75, y));
	c = mix(c, ground, smoothstep(0.02, -0.10, y));
	float sd = dot(d, s);
	c += sun_col * vec3(1.0, 0.62, 0.45) * pow(max(sd, 0.0), 10.0) * 0.16 * glow;
	c = mix(c, mix(vec3(1.0, 0.80, 0.68), sun_col, night), pow(max(sd, 0.0), 90.0) * 0.25 * glow);

	if (night > 0.01 && y > 0.0) {
		vec2 g = vec2(atan(d.x, -d.z) * 60.0, y * 95.0);
		float star = h21(floor(g));
		float point = smoothstep(0.42, 0.05, length(fract(g) - 0.5));
		c += vec3(0.85, 0.9, 1.0) * step(0.972, star) * point * smoothstep(0.03, 0.3, y) * night * (0.55 + 0.45 * sin(TIME * 1.5 + star * 900.0));
	}
	if (aurora > 0.01 && y > 0.02) {
		// Two slow curtains across the north: a bright lower hem fading upward, broken by vertical rays.
		vec3 light = vec3(0.0);
		for (int i = 0; i < 2; i++) {
			float k = float(i);
			float a = atan(d.x, -d.z) + k * 0.9;
			float hem = 0.20 + 0.13 * k + 0.07 * sin(a * 2.3 + TIME * 0.06 + k * 2.0) + 0.05 * sin(a * 5.1 - TIME * 0.09);
			float h = (y - hem) / (0.34 - 0.08 * k);
			float curtain = smoothstep(-0.05, 0.03, h) * pow(max(1.0 - h, 0.0), 2.2) * step(h, 1.0);
			float rays = 0.45 + 0.55 * vn(vec2(a * 26.0 + sin(TIME * 0.11) * 2.0, TIME * 0.22 + k * 9.0));
			float reach = smoothstep(2.4, 0.7, abs(a - k * 0.6));
			light += mix(vec3(0.30, 0.95, 0.72), vec3(0.62, 0.42, 0.95), clamp(h * 1.3, 0.0, 1.0)) * curtain * rays * reach * (0.75 - 0.2 * k);
		}
		c += light * aurora;
	}

	float turn_ = atan(d.x, -d.z) / TAU + 0.5;
	vec4 dabs = textureLod(brush, vec2(turn_ * 9.0, y * 4.6), 0.5);
	c = pigment(c, dabs, 0.13 * smoothstep(-0.02, 0.10, y));
	// Clouds lie on a flat ceiling, so they shrink and crowd together towards the horizon: long wind-drawn banks with a lit edge.
	float m = 0.0;
	if (y > 0.01) {
		vec2 at = mat2(vec2(0.94, 0.34), vec2(-0.34, 0.94)) * (d.xz / (y + 0.17)) + vec2(TIME * 0.0022, 0.0);
		vec2 bend = texture(snow_detail, at * vec2(0.021, 0.034) + 0.21).aa - 0.5;
		float n = bank(at + bend * 1.5) + (dabs.g - 0.5) * 0.050 + (dabs.r - 0.5) * 0.085;
		float n2 = bank(at + bend * 1.5 - normalize(s.xz) * mat2(vec2(0.94, 0.34), vec2(-0.34, 0.94)) * 0.30);
		float low = smoothstep(0.015, 0.10, y) * smoothstep(0.80, 0.30, y);
		m = smoothstep(0.520, 0.560, n + (low - 1.0) * 0.10) * low * cloud_amount;
		float edge = smoothstep(0.66, 0.54, n);                       // thin towards the rim, where the light comes through
		float facing = clamp(0.5 + (n - n2) * 5.0 + (dabs.r - 0.5) * 0.5, 0.0, 1.0);
		vec3 lit = mix(cloud_lit, sun_col, az * az * 0.45 * (1.0 - night));
		c = mix(c, mix(cloud_shade, lit, clamp(facing * 0.75 + edge * 0.45, 0.0, 1.0)), m * mix(0.86, 0.62, edge));
		// High, thin streaks above them.
		float wisp = texture(snow_detail, at * vec2(0.030, 0.190) + bend * 0.12 + 0.63).a * 0.6 + texture(snow_detail, at * vec2(0.085, 0.46) + 0.11).a * 0.4;
		c = mix(c, mix(cloud_lit, vec3(1.0), 0.35), smoothstep(0.54, 0.74, wisp) * smoothstep(0.16, 0.42, y) * (1.0 - m) * 0.42 * cloud_amount * (1.0 - 0.8 * night));
	}
	// A pale disc in a coral haze.
	float core = max(sd, 0.0);
	c += vec3(1.0, 0.50, 0.36) * (pow(core, 260.0) * 0.17 + pow(core, 40.0) * 0.06) * glow * (1.0 - night);
	c = mix(c, sun_col, smoothstep(0.99900, 0.99918, sd) * (1.0 - night) * min(glow, 1.0) * (1.0 - 0.6 * m));
	if (night > 0.01 && sd > 0.98) {
		// The moon: larger than life, cold, with its seas.
		vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), s));
		vec2 face = vec2(dot(d, right), dot(d, cross(s, right))) / 0.052;
		float r2 = length(face);
		float seas = smoothstep(0.42, 0.62, vn(face * 2.3 + 4.0) * 0.65 + vn(face * 5.5 + 1.0) * 0.35);
		vec3 moon = mix(vec3(0.90, 0.95, 0.96), vec3(0.62, 0.73, 0.78), seas * 0.75) * (1.0 - 0.22 * r2 * r2);
		c += vec3(0.42, 0.58, 0.66) * pow(max(1.0 - r2 * 0.26, 0.0), 3.0) * 0.55 * night;
		c = mix(c, moon, smoothstep(1.0, 0.97, r2) * night * (1.0 - 0.55 * m));
	}
	c = mix(c, air_tone(d), veil * smoothstep(0.75, 0.02, y));
	if (squall.w > 0.0) {
		// The wall seen from outside: its height above the horizon grows as it comes.
		float across = dot(normalize(d.xz + vec2(1e-5)), squall.xy);
		float a = dot(POSITION.xz, squall.xy);
		float gap = across < 0.0 ? (a - squall.z) / -across : (squall.z - SQUALL_DEEP - a) / max(across, 0.001);
		bool within = a < squall.z && a > squall.z - SQUALL_DEEP;
		float top = within ? 1.0 : 170.0 / max(gap, 60.0);
		float ragged = vn(vec2(atan(d.x, -d.z) * 9.0 + TIME * 0.05, y * 6.0 - TIME * 0.12)) * 0.6 + vn(vec2(atan(d.x, -d.z) * 24.0, y * 15.0 - TIME * 0.3)) * 0.4;
		float hidden = (gap > 0.0 || within) ? smoothstep(top * (0.65 + 0.6 * ragged), top * (0.25 + 0.4 * ragged), y) : 0.0;
		vec3 wall = mix(air_tone(d), vec3(0.80, 0.84, 0.90), 0.45 * (1.0 - to_sun_dark.w));
		c = mix(c, wall * (0.90 + 0.14 * ragged), hidden * (within ? 0.97 : 0.94));
	}
	COLOR = c;
}
