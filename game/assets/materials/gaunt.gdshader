shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
#include "cel.gdshaderinc"
// What hunts the party: blacker than anything else in the valley, and no haze lightens it, so far away it is a hole in the picture.
// Close by, the sky just finds the top of each form.
uniform float strength : hint_range(0.0, 1.0) = 1.0;
uniform vec4 body_colour : source_color = vec4(0.040, 0.040, 0.052, 1.0);
uniform vec4 top_colour : source_color = vec4(0.215, 0.215, 0.265, 1.0);
uniform vec4 edge_colour : source_color = vec4(0.30, 0.30, 0.42, 1.0);
varying float up;

void vertex() {
	up = (MODEL_NORMAL_MATRIX * NORMAL).y;
}

void fragment() {
	float edge = 0.45 * tone(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 0.74, 0.05);
	// A dull shine from over the lens's shoulder as well, or its front would be a paper cut-out.
	float front = max(dot(NORMAL, normalize(vec3(-0.55, 0.62, 0.56))), 0.0);
	float lit = smoothstep(-0.25, 1.0, up);
	ALBEDO = mix(body_colour.rgb, top_colour.rgb, 0.34 * tone(lit * lit * 0.7 + front * front * front * 0.45, 0.24, 0.03) + 0.42 * tone(lit * lit * 0.7 + front * front * front * 0.45, 0.62, 0.03)) + edge_colour.rgb * edge * lit * 0.55;
	if (strength < 0.999 && fract(52.98 * fract(dot(FRAGCOORD.xy, vec2(0.0671, 0.00584)))) > strength) {
		discard;
	}
}
