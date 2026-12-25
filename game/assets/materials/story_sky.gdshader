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
uniform sampler2D cloudscape : repeat_enable, filter_linear_mipmap;  // cut cumulus, painted by tools/art/make_clouds.py
uniform float heaps = 1.0;  // how solid they stand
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
	return texture(snow_detail, at * vec2(0.046, 0.088)).a * 0.54 + texture(snow_detail, at * vec2(0.130, 0.215) + 0.37).a * 0.34 + texture(snow_detail, at * vec2(0.31, 0.52) + 0.71).a * 0.12;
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
	c += sun_col * vec3(1.0, 0.62, 0.45) * pow(max(sd, 0.0), 10.0) * 0.16 * glow * night;
	c = mix(c, vec3(1.0, 0.79, 0.71), min(pow(max(sd, 0.0), 12.0) * 0.56 * glow, 0.85) * (1.0 - night));
	c = mix(c, vec3(1.0, 0.92, 0.80), min(pow(max(sd, 0.0), 42.0) * 0.62 * glow, 0.9) * (1.0 - night));
	c = mix(c, mix(vec3(1.0, 0.80, 0.68), sun_col, night), pow(max(sd, 0.0), 90.0) * 0.25 * glow);

	if (night > 0.01 && y > 0.0) {
		// Two sizes of star, sown on the ceiling of the sky so they do not swell towards the zenith.
		vec3 wide = d * 1.0;
		for (int k = 0; k < 2; k++) {
			float many = k == 0 ? 74.0 : 150.0;
			vec2 g = vec2(atan(wide.x, -wide.z) * many * sqrt(max(1.0 - y * y, 0.05)), asin(clamp(y, -1.0, 1.0)) * many * 1.15);
			float star = h21(floor(g) + float(k) * 17.0);
			float size = k == 0 ? 0.13 + 0.10 * fract(star * 71.0) : 0.15;
			float point = smoothstep(size, size * 0.25, length(fract(g) - 0.3 - 0.4 * vec2(fract(star * 37.0), fract(star * 53.0))));
			c += vec3(0.85, 0.92, 1.0) * step(k == 0 ? 0.955 : 0.93, star) * point * smoothstep(0.03, 0.3, y) * night * (k == 0 ? 0.95 : 0.45) * (0.7 + 0.3 * sin(TIME * 1.5 + star * 900.0));
		}
	}
	if (aurora > 0.01 && y > 0.02) {
		// Three curtains hang across the north and fold as they go: a bright lower hem, tall rays, violet where they thin out.
		vec3 light = vec3(0.0);
		float turn = atan(d.x, -d.z);
		for (int i = 0; i < 3; i++) {
			float k = float(i);
			float a = turn + k * 0.7 - 0.5;
			float fold = 0.09 * sin(a * 2.1 + TIME * 0.05 + k * 2.2) + 0.05 * sin(a * 4.7 - TIME * 0.08 + k) + 0.022 * sin(a * 11.0 + TIME * 0.13);
			float hem = 0.13 + 0.15 * k + fold;
			float tall = 0.44 - 0.07 * k;
			float h = (y - hem) / tall;
			float rays = 0.40 + 0.60 * vn(vec2(a * 30.0 + sin(TIME * 0.11 + a * 3.0) * 1.6, TIME * 0.20 + k * 9.0)) * (0.6 + 0.4 * vn(vec2(a * 84.0, k * 5.0 + TIME * 0.31)));
			float curtain = smoothstep(-0.045, 0.02, h) * pow(max(1.0 - h, 0.0), 1.7) * step(h, 1.0);
			float hot = smoothstep(-0.03, 0.02, h) * smoothstep(0.22, 0.0, h);
			float reach = smoothstep(2.7, 0.9, abs(a - k * 0.5));
			vec3 tone = mix(vec3(0.10, 0.92, 0.50), vec3(0.42, 0.30, 0.78), smoothstep(0.35, 0.95, h));
			light += (tone * curtain * (0.35 + 0.75 * rays) + vec3(0.30, 0.55, 0.38) * hot * rays) * reach * (0.76 - 0.18 * k);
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
		m = smoothstep(0.572, 0.602, n + (low - 1.0) * 0.10) * low * cloud_amount;
		float edge = smoothstep(0.70, 0.59, n);                       // thin towards the rim, where the light comes through
		float facing = clamp(0.5 + (n - n2) * 5.0 + (dabs.r - 0.5) * 0.5, 0.0, 1.0);
		vec3 lit = mix(cloud_lit, sun_col, az * az * 0.45 * (1.0 - night));
		c = mix(c, mix(cloud_shade, lit, clamp(facing * 0.75 + edge * 0.45, 0.0, 1.0)), m * mix(0.86, 0.62, edge));
		// High, thin streaks above them.
		float wisp = texture(snow_detail, at * vec2(0.030, 0.190) + bend * 0.12 + 0.63).a * 0.6 + texture(snow_detail, at * vec2(0.085, 0.46) + 0.11).a * 0.4;
		c = mix(c, mix(cloud_lit, vec3(1.0), 0.35), smoothstep(0.54, 0.74, wisp) * smoothstep(0.16, 0.42, y) * (1.0 - m) * 0.22 * cloud_amount * (1.0 - 0.8 * night));
	}
	// Heaps of cumulus in cut planes, lit by whatever sun or moon the hour has: cream where they face it, burning along the rim before it.
	float solid = 0.0;
	if (y > -0.02 && y < 0.62 && heaps > 0.01) {
		vec4 k = textureLod(cloudscape, vec2(turn_ + TIME * 0.00022 + (dabs.g - 0.5) * 0.0011, (0.62 - y) / 0.64 + (dabs.r - 0.5) * 0.004), 0.0);
		solid = smoothstep(0.30, 0.70, k.b) * heaps * smoothstep(-0.015, 0.05, y) * smoothstep(0.0, 0.30, k.a + (dabs.b - 0.5) * 0.22);  // the underside melts into the air
		vec3 east = normalize(vec3(-d.z, 0.0, d.x));
		vec3 n = vec3(k.rg * 2.0 - 1.0, 0.0);
		n.z = sqrt(max(1.0 - dot(n.xy, n.xy), 0.0));
		vec3 out_ = normalize(east * n.x + cross(east, d) * n.y - d * n.z);
		float near_sun = az * az * az;
		float open = clamp(dot(out_, s) * 0.62 + 0.42 + near_sun * 0.10 + n.y * 0.16, 0.0, 1.0) * (0.55 + 0.45 * smoothstep(0.0, 0.55, k.a));
		vec3 bright = mix(mix(cloud_lit, vec3(1.0, 0.97, 0.92), 0.45 * (1.0 - night)), sun_col, 0.35 * near_sun);
		vec3 heap = mix(mix(cloud_shade, body, 0.55), bright, smoothstep(0.16, 0.74, open));
		heap += sun_col * vec3(1.0, 0.70, 0.45) * near_sun * pow(max(sd, 0.0), 6.0) * (0.10 + 0.30 * smoothstep(0.55, 1.0, k.a) + 0.35 * (1.0 - smoothstep(0.55, 0.95, k.b))) * glow;
		heap = pigment(heap, dabs, 0.16);
		heap = mix(heap, b, 0.62 * smoothstep(0.26, 0.0, y));  // the far ones drown in the air of the horizon
		c = mix(c, heap, solid);
	}
	m = max(m * (1.0 - solid), solid);
	// A pale disc in a coral haze.
	float core = max(sd, 0.0);
	vec3 haze = vec3(1.0, 0.70, 0.40) * (pow(core, 1600.0) * 0.55 + pow(core, 260.0) * 0.26) + vec3(1.0, 0.52, 0.36) * pow(core, 40.0) * 0.12;
	c = 1.0 - (1.0 - min(c, vec3(1.0))) * (1.0 - min(haze * glow * (1.0 - night), vec3(1.0)));  // laid over like light, so it never burns out to pink
	c = mix(c, mix(sun_col, vec3(1.0, 0.99, 0.94), 0.75), smoothstep(0.99962, 0.99972, sd) * (1.0 - night) * min(glow, 1.0) * (1.0 - 0.6 * m));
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
		// From within it is torn: curtains of snow with the sky behind them, more of it the thinner the gust (squall.w).
		float thin = within ? 1.0 - smoothstep(0.018, 0.055, squall.w) : 0.0;
		hidden *= within ? 0.97 - 0.75 * thin * smoothstep(0.05, 0.45, y + 0.3 * (0.5 - ragged)) : 0.94;
		c = mix(c, wall * (0.90 + 0.14 * ragged), hidden);
	}
	COLOR = c;
}
