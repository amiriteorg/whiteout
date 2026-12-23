shader_type spatial;
render_mode unshaded, blend_premul_alpha, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
// Light that lasts a moment, and can be seen against sunlit snow as well as in the dark: it covers what is behind it as much as it adds to it.
uniform vec4 colour : source_color = vec4(1.0, 0.8, 0.6, 1.0);
uniform float strength = 1.0;
uniform float solid = 0.85;  // how much it covers: 0 = only adds
uniform int shape = 0;       // 0 a ribbon with its head at the top of V, 1 a star with cut points that faces the camera, 2 a soft disc that does
uniform float tail = 0.0;    // how much of a ribbon is left at its far end
uniform float turn = 0.0;    // which star

float h11(float p) {
	p = fract(p * 0.1031);
	p *= p + 33.33;
	return fract(p * (p + p));
}

void vertex() {
	if (shape > 0) {
		float size = length(MODEL_MATRIX[0].xyz);
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * size, INV_VIEW_MATRIX[1] * size, INV_VIEW_MATRIX[2] * size, MODEL_MATRIX[3]);
	}
}

void fragment() {
	float a;
	float hot;
	if (shape == 0) {
		float across = abs(UV.x - 0.5) * 2.0;
		float along = mix(1.0, tail, UV.y);
		hot = smoothstep(0.55, 0.05, across) * along;
		a = (0.75 * smoothstep(0.60, 0.20, across) + 0.35 * pow(1.0 - across, 2.0)) * along * smoothstep(0.0, 0.03, UV.y);
	} else {
		vec2 p = UV * 2.0 - 1.0;
		float r = length(p);
		if (shape == 1) {
			float at = (atan(p.y, p.x) / 6.2832 + 0.5) * 9.0 + turn;
			float point = abs(fract(at) * 2.0 - 1.0);
			float reach = mix(0.26, 0.55 + 0.45 * h11(mod(floor(at + 0.5), 9.0) + floor(turn * 7.0)), pow(1.0 - point, 1.6));
			a = smoothstep(reach, reach * 0.86, r);
			hot = smoothstep(reach * 0.74, reach * 0.60, r);
		} else {
			a = pow(max(1.0 - r, 0.0), 2.0);
			hot = a * a;
		}
	}
	a *= colour.a;
	ALBEDO = mix(colour.rgb, vec3(1.0), hot * 0.75) * a * strength;
	ALPHA = clamp(a * strength * solid, 0.0, 1.0);
}
