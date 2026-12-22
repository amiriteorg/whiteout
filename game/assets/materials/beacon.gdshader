shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, shadows_disabled, depth_draw_never, depth_test_disabled, fog_disabled;
// Snowsight: seen through walls, fades at the top.
uniform vec4 colour : source_color = vec4(0.66, 0.80, 0.91, 1.0);
uniform float strength = 1.0;
void fragment() {
	float edge = pow(max(1.0 - abs(UV.x - 0.5) * 2.0, 0.0), 2.0);
	ALBEDO = colour.rgb;
	ALPHA = edge * pow(UV.y, 1.6) * strength * colour.a;
}
