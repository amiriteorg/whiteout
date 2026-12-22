shader_type spatial;
render_mode unshaded, shadows_disabled, depth_draw_never, fog_disabled;
// What a place remembers: a figure with an outline and no face.
uniform float strength : hint_range(0.0, 1.0) = 1.0;
uniform vec4 body_colour : source_color = vec4(0.20, 0.27, 0.52, 1.0);
uniform vec4 edge_colour : source_color = vec4(0.62, 0.93, 0.98, 1.0);
varying vec3 at;

float h31(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 1.6);
	vec3 q = at * 14.0 - vec3(0.0, TIME * 1.2, 0.0);
	float grain = h31(floor(q));
	ALBEDO = mix(body_colour.rgb, edge_colour.rgb, edge);
	ALPHA = clamp((0.42 + 0.58 * edge) * strength * step(grain, 0.35 + 0.65 * strength), 0.0, 1.0);
}
