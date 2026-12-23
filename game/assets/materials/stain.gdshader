shader_type spatial;
render_mode depth_draw_never, specular_disabled, shadows_disabled, cull_disabled;
// Marks that stay: blood on the snow (fresh to dried) and cracks running through ice. One quad each, all in one draw.
// INSTANCE_CUSTOM: x = when it was made, y = its own number, z = 0 blood, 1 crack, 2 scuffed snow, w = how strong.
uniform float clock = 0.0;
uniform vec4 fresh : source_color = vec4(0.557, 0.125, 0.176, 1.0);   // #8E202D
uniform vec4 dried : source_color = vec4(0.282, 0.082, 0.118, 1.0);   // #48151E
uniform vec4 crack : source_color = vec4(0.86, 0.95, 0.98, 1.0);
uniform vec4 scuff : source_color = vec4(0.46, 0.50, 0.70, 1.0);
varying flat vec4 mark;

float h11(float p) {
	p = fract(p * 0.1031);
	p *= p + 33.33;
	return fract(p * (p + p));
}

void vertex() {
	mark = INSTANCE_CUSTOM;
}

// A pool with a broken edge and a few drops flung past it, all with straight sides.
float splash(vec2 p, float n) {
	float d = 10.0;
	for (int i = 0; i < 7; i++) {
		float k = float(i);
		float a = h11(n * 17.0 + k * 3.7) * 6.2832;
		float r = i == 0 ? 0.0 : mix(0.18, 0.82, h11(n * 5.0 + k * 9.1));
		float size = i == 0 ? 0.40 : mix(0.20, 0.05, r);
		vec2 q = p - vec2(cos(a), sin(a)) * r;
		float turn = a * 2.0;
		q = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * q;
		float side = atan(q.y, q.x) / 6.2832 * 7.0;
		float facet = cos((fract(side) - 0.5) * 0.8976) * (0.82 + 0.36 * h11(floor(side) + n * 31.0 + k));
		d = min(d, length(q) * facet - size);
	}
	return d;
}

float cracks(vec2 p, float n) {
	float r = length(p);
	float a = atan(p.y, p.x) / 6.2832 + 0.5;
	float best = 1.0;
	for (int i = 0; i < 7; i++) {
		float k = float(i);
		float at = (k + 0.7 * h11(n * 3.0 + k)) / 7.0;
		float bend = (h11(floor(r * 7.0) + k * 13.0 + n) - 0.5) * 0.10;
		float off = abs(fract(a - at - bend * r + 0.5) - 0.5) * 6.2832 * r;
		float far = 0.45 + 0.55 * h11(k * 7.0 + n * 11.0);
		best = min(best, off + smoothstep(far * 0.8, far, r));
	}
	float hoop = abs(r - 0.34 - 0.06 * h11(floor(a * 9.0) + n));
	return min(best, hoop * 1.6 + step(0.5, h11(floor(a * 9.0) * 3.1 + n)));
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float age = max(clock - mark.x, 0.0);
	float grow = smoothstep(0.0, 0.35, age);
	if (mark.z < 0.5) {
		float d = splash(p / mix(0.4, 1.0, grow), mark.y);
		float edge = max(fwidth(d), 0.004);
		float dry = smoothstep(6.0, 120.0, age);
		ALBEDO = mix(fresh.rgb, dried.rgb, dry) * mix(0.78, 1.0, smoothstep(-0.02, -0.09, d));
		ALPHA = (1.0 - smoothstep(-edge, edge, d)) * mix(0.94, 0.80, dry) * mark.w;
	} else if (mark.z < 1.5) {
		float d = cracks(p, mark.y);
		float edge = max(fwidth(d), 0.006);
		ALBEDO = crack.rgb;
		ALPHA = (1.0 - smoothstep(0.012, 0.012 + edge * 1.5, d)) * step(length(p), grow) * mark.w;
	} else {
		float d = splash(p, mark.y);
		ALBEDO = scuff.rgb;
		ALPHA = (1.0 - smoothstep(-0.14, 0.02, d)) * 0.42 * mark.w;
	}
}
