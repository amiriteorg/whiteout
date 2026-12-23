shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
// White Veil: a turning dome of blown snow. Nearly opaque from outside, thin from inside.
uniform float open : hint_range(0.0, 1.0) = 1.0;
uniform vec4 lit : source_color = vec4(0.97, 0.95, 0.99, 1.0);
uniform vec4 shade : source_color = vec4(0.70, 0.74, 0.91, 1.0);

float h21(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x * 7.13);
}
float vn(vec2 p, float wrap_) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float x0 = mod(i.x, wrap_);
	float x1 = mod(i.x + 1.0, wrap_);
	return mix(mix(h21(vec2(x0, i.y)), h21(vec2(x1, i.y)), f.x), mix(h21(vec2(x0, i.y + 1.0)), h21(vec2(x1, i.y + 1.0)), f.x), f.y);
}

void vertex() {
	// No clean outline: the dome billows, and its rim dissolves (see fragment).
	float n = sin(UV.x * TAU * 3.0 + TIME * 2.1 + UV.y * 9.0) + 0.6 * sin(UV.x * TAU * 7.0 - TIME * 3.4 + UV.y * 5.0);
	VERTEX += NORMAL * n * 0.055;
}

void fragment() {
	vec2 q = vec2(UV.x * 12.0, UV.y * 9.0);
	float slow = vn(q + vec2(TIME * 1.4 + UV.y * 4.0, -TIME * 0.4), 12.0);
	float fast = vn(q * vec2(4.0, 2.0) + vec2(TIME * 6.0 + UV.y * 14.0, 0.0), 48.0);
	float n = slow * 0.62 + fast * 0.38;
	ALBEDO = mix(shade.rgb, lit.rgb, smoothstep(0.25, 0.7, n + (0.5 - UV.y) * 0.3));
	float body = smoothstep(0.10, 0.62, n);
	float edge = smoothstep(0.52, 0.44, UV.y) * smoothstep(0.0, 0.08, UV.y);
	float rim = smoothstep(0.02, 0.55, abs(dot(NORMAL, VIEW)));
	ALPHA = (FRONT_FACING ? mix(0.72, 0.99, body) * rim * smoothstep(0.02, 0.3, n + rim * 0.4) : body * 0.30) * edge * open;
}
