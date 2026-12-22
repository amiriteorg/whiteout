shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
// Soft additive billboard or ribbon for tracers, clue glints, embers and updraft streaks.
uniform vec4 colour : source_color = vec4(1.0, 0.8, 0.6, 1.0);
uniform float strength = 1.0;
uniform int shape = 0;  // 0 disc, 1 ribbon along V, 2 ring
void fragment() {
	float a;
	if (shape == 0) {
		a = pow(max(1.0 - length(UV - 0.5) * 2.0, 0.0), 2.0);
	} else if (shape == 1) {
		a = pow(max(1.0 - abs(UV.x - 0.5) * 2.0, 0.0), 1.5) * smoothstep(0.0, 0.25, UV.y) * smoothstep(1.0, 0.75, UV.y);
	} else {
		float r = length(UV - 0.5) * 2.0;
		a = smoothstep(0.80, 0.94, r) * smoothstep(1.0, 0.95, r);
	}
	ALBEDO = colour.rgb * strength * COLOR.rgb;
	ALPHA = a * colour.a * COLOR.a;
}
