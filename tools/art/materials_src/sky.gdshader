shader_type sky;
// Painted gradient sky: pink-peach band, lilac body, glacier zenith, a few flat clouds and a low pale sun.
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

void sky() {
	vec3 d = EYEDIR;
	float y = d.y;
	vec3 s = normalize(to_sun);
	float az = 0.5 + 0.5 * dot(normalize(d.xz + vec2(1e-5)), normalize(s.xz));
	vec3 b = mix(band, band_sun, az * az);
	vec3 c = mix(b, body, smoothstep(0.04, 0.30, y));
	c = mix(c, zenith, smoothstep(0.22, 0.75, y));
	c = mix(c, ground, smoothstep(0.02, -0.10, y));
	// sun: crisp pale disc in a wide soft glow
	float sd = dot(d, s);
	c += sun_col * vec3(1.0, 0.62, 0.45) * pow(max(sd, 0.0), 10.0) * 0.16;
	c = mix(c, vec3(1.0, 0.80, 0.68), pow(max(sd, 0.0), 90.0) * 0.6);
	// flat clouds: stretched noise in azimuth/height, cut to hard-ish painted shapes
	float an = atan(d.x, -d.z);
	vec2 q = vec2(an * 4.2, y * 17.0);
	float n = vn(q) * 0.60 + vn(q * vec2(2.3, 2.1) + 7.3) * 0.28 + vn(q * vec2(5.1, 4.3) + 1.7) * 0.12;
	float n2 = vn(q + vec2(0.0, 0.55)) * 0.60 + vn((q + vec2(0.0, 0.55)) * vec2(2.3, 2.1) + 7.3) * 0.28 + 0.06;
	float win = smoothstep(0.10, 0.20, y) * smoothstep(0.62, 0.34, y);
	float m = smoothstep(0.560, 0.605, n) * win * cloud_amount;
	float shade = smoothstep(-0.06, 0.12, n2 - n + 0.02);
	vec3 cc = mix(cloud_lit, cloud_shade, shade * (1.0 - 0.5 * az));
	c = mix(c, cc, m * 0.80);
	c = mix(c, sun_col, smoothstep(0.99885, 0.99905, sd));
	COLOR = c;
}
