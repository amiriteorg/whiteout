shader_type spatial;
render_mode depth_draw_never, specular_disabled, shadows_disabled, cull_disabled;
// Marks that stay: blood on the snow (fresh to dried), cracks running through ice, and what a shot or a blade leaves in whatever it meets.
// One quad each, all in one draw.
// INSTANCE_CUSTOM: x = when it was made, y = its own number, w = how strong,
// z = 0 blood, 1 crack, 2 scuffed snow, 3 a hole in snow, 4 split wood, 5 a pock in stone, 6 a dent in iron, 7 a crater of broken snow.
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

// A ring with straight sides: how far `p` is outside it, 1 across.
float cut(vec2 p, float n, float sides) {
	float a = (atan(p.y, p.x) / 6.2832 + 0.5) * sides;
	float k = floor(a);
	float r = mix(0.72 + 0.28 * h11(k + n * 7.0), 0.72 + 0.28 * h11(mod(k + 1.0, sides) + n * 7.0), fract(a));
	return length(p) / r;
}

// What was struck, not what fell on it. rgb and how much of it there is.
vec4 wound(vec2 p, float kind, float n) {
	if (kind < 3.5) {  // punched through the crust: a blue floor, its lit wall, crumbs round the edge
		float d = cut(p * 1.7, n, 7.0);
		float floor_ = smoothstep(1.0, 0.94, d);
		vec3 c = mix(vec3(0.62, 0.69, 0.90), vec3(0.33, 0.42, 0.68), smoothstep(-0.35, 0.45, p.y + p.x * 0.4));
		float crumb = smoothstep(1.62, 1.55, d) * step(0.45, h11(floor(atan(p.y, p.x) * 3.2) + floor(d * 5.0) * 7.0 + n));
		return vec4(mix(vec3(0.97, 0.97, 1.0), c, floor_), max(floor_, crumb * 0.8));
	}
	if (kind < 4.5) {  // the grain opened lengthwise, pale inside, with a dark slot down the middle
		float jag = 0.10 * (h11(floor(p.y * 9.0) + n) - 0.5) + 0.05 * (h11(floor(p.y * 23.0) + n * 3.0) - 0.5);
		float wide = 0.34 * (1.0 - pow(abs(p.y), 1.5)) * (0.55 + 0.45 * h11(floor(p.x * 7.0) + n));
		float d = abs(p.x + jag);
		return vec4(mix(vec3(0.80, 0.62, 0.42), vec3(0.10, 0.06, 0.05), smoothstep(0.10, 0.06, d) * step(abs(p.y), 0.62)), smoothstep(wide, wide - 0.05, d) * step(abs(p.y), 0.96));
	}
	if (kind < 5.5) {  // a flake struck off: paler stone under the skin, darkest where it went in
		float d = cut(p * vec2(1.25, 1.7), n, 5.0);
		float line = min(abs(p.x * 0.5 - p.y + 0.3 * (h11(n) - 0.5)), abs(p.x + p.y * 0.4)) + 0.09 * step(length(p), 0.3);
		return vec4(mix(mix(vec3(0.66, 0.64, 0.67), vec3(0.46, 0.45, 0.51), step(0.0, p.x + p.y * 0.6)), vec3(0.24, 0.23, 0.28), smoothstep(0.36, 0.28, d)), max(smoothstep(1.0, 0.95, d), smoothstep(0.022, 0.012, line) * step(length(p), 0.95) * 0.7));
	}
	if (kind < 6.5) {  // bright metal in a dark dish, and a scratch each way
		float d = cut(p * 2.2, n, 8.0);
		float ray = min(abs(p.x * 0.35 - p.y), abs(p.x + p.y * 0.8)) + 0.03 * length(p);
		return vec4(mix(vec3(0.80, 0.78, 0.76), vec3(0.07, 0.07, 0.11), smoothstep(0.72, 0.66, d)), max(smoothstep(1.0, 0.95, d), smoothstep(0.035, 0.022, ray) * step(length(p), 0.9)));
	}
	// Somebody came down here: a shallow dish in shade, its rim thrown up in slabs, and furrows running out of it.
	float r = length(p);
	float a = (atan(p.y, p.x) / 6.2832 + 0.5) * 15.0;
	float slab = h11(floor(a) + n * 3.0);
	float rim = 0.56 + 0.09 * slab;
	float inner = smoothstep(rim, rim - 0.02, r);
	float lip = step(rim, r) * step(r, rim + 0.10 + 0.12 * slab) * step(0.06, abs(fract(a) - 0.5) * 2.0 * -1.0 + 1.0);
	float furrow = step(rim, r) * smoothstep(1.0, 0.60, r) * smoothstep(0.30 * (1.15 - r), 0.0, abs(fract(a * 1.6 + slab) - 0.5)) * 0.5;
	vec3 dish = mix(vec3(0.42, 0.50, 0.74), vec3(0.63, 0.70, 0.90), step(0.5, h11(floor(a * 0.6) + floor(r * 5.0) * 3.0 + n)) * 0.6 + 0.4 * r);
	return vec4(mix(mix(vec3(0.45, 0.52, 0.76), vec3(1.0, 0.99, 1.0), lip), dish, inner), max(inner * 0.50, max(lip * 0.95, furrow)));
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
	} else if (mark.z < 2.5) {
		float d = splash(p, mark.y);
		ALBEDO = scuff.rgb;
		ALPHA = (1.0 - smoothstep(-0.14, 0.02, d)) * 0.42 * mark.w;
	} else {
		vec4 w = wound(p, mark.z, mark.y);
		ALBEDO = w.rgb;
		ALPHA = w.a * mark.w;
	}
}
