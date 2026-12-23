// Snapshot of what game/assets/materials/painterly.gdshader does to a character: ramp, rose terminator, cool shade by the way a plane looks, light
// thrown up by the snow, and the brush, laid on the skin (dab_uv = 1). Haze, clouds, sway and open snow are left out.
shader_type spatial;
render_mode specular_disabled;
uniform float ramp_lo : hint_range(-1.0, 1.0) = -0.05;
uniform float ramp_hi : hint_range(-1.0, 1.0) = 0.30;
uniform vec3 terminator : source_color = vec3(1.0, 0.62, 0.62);
uniform float rim = 0.0;
uniform float emission_strength = 1.0;
uniform float bounce = 0.35;
uniform float dab = 0.24;
uniform sampler2D brush : repeat_enable, filter_linear_mipmap;
varying vec3 form;
varying float up_facing;
varying float ragged;

void vertex() {
	vec3 wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
	up_facing = wn.y;
	form = mix(vec3(0.70, 0.66, 0.78), vec3(1.0), clamp(0.62 + 0.38 * wn.y + 0.16 * dot(wn, vec3(0.62, 0.0, -0.78)), 0.0, 1.0));
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = mix(1.055 * pow(max(COLOR.rgb, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, COLOR.rgb * 12.92, vec3(lessThanEqual(COLOR.rgb, vec3(0.0031308))));
	}
}

void fragment() {
	float glow = 1.0 - COLOR.a;
	vec2 at = UV * 2.6;
	vec4 b = texture(brush, at * 0.27);
	b.a = texture(brush, at * 0.052 + 0.31).a;
	float amount = dab * (1.0 - glow);
	ragged = (b.g - 0.5) * min(dab * 4.0, 1.0);
	vec3 c = COLOR.rgb;
	c *= 1.0 + (b.r - 0.5) * amount * vec3(0.92, 0.84, 0.66);
	c *= 1.0 + (b.a - 0.5) * amount * vec3(0.44, 0.04, -0.34);
	ALBEDO = c * (1.0 - glow) * form;
	ROUGHNESS = 1.0;
	EMISSION = c * glow * emission_strength;
}

void light() {
	float n = dot(NORMAL, LIGHT);
	float r = smoothstep(ramp_lo, ramp_hi, n + ragged * 0.34);
	float open = smoothstep(0.30, 0.68, ATTENUATION + ragged * 0.60);
	vec3 lit = LIGHT_COLOR * (r * open / PI) * mix(terminator, vec3(1.0), r * open);
	lit += LIGHT_COLOR * terminator * (open * (1.0 - open) * r * 0.55 / PI);
	float edge = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	lit += LIGHT_COLOR * (rim * open / PI) * smoothstep(0.55, 0.95, edge) * smoothstep(-0.35, 0.3, n);
	lit += LIGHT_COLOR * (bounce * (0.75 - 0.5 * up_facing) / PI) * vec3(1.0, 0.92, 1.0);
	DIFFUSE_LIGHT += lit;
}
