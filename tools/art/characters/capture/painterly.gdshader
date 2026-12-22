// Snapshot of tools/art/materials_src/painterly.gdshader plus the linear-to-sRGB step that vertex colours need in Compatibility.
shader_type spatial;
render_mode specular_disabled;
// The one material for painted geometry: vertex colour, a soft two-tone light ramp with a rose terminator,
// lilac ambient from the environment, optional wind sway, optional rim.
// COLOR.rgb = linear albedo with AO multiplied in.
// COLOR.a   = 1 - emission (buildings, props), or baked sun visibility when baked_sun = 1 (terrain, outer landscape).
uniform float ramp_lo : hint_range(-1.0, 1.0) = -0.05;
uniform float ramp_hi : hint_range(-1.0, 1.0) = 0.30;
uniform vec3 terminator : source_color = vec3(1.0, 0.62, 0.62);
uniform float rim = 0.0;
uniform float emission_strength = 1.35;
uniform float baked_sun : hint_range(0.0, 1.0) = 0.0;
uniform float sway = 0.0;          // metres of lean per metre of height squared
uniform float sway_speed = 1.1;
uniform float flutter = 0.0;

varying float sun_vis;

void vertex() {
	sun_vis = mix(1.0, COLOR.a, baked_sun);
	if (sway > 0.0) {
		vec3 w = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
		float ph = w.x * 0.37 + w.z * 0.23;
		float h = max(VERTEX.y, 0.0);
		float s = sin(TIME * sway_speed + ph) + 0.4 * sin(TIME * sway_speed * 2.7 + ph * 3.1);
		VERTEX.x += s * sway * h * h;
		VERTEX.z += 0.5 * s * sway * h * h + flutter * h * sin(TIME * 5.0 + VERTEX.x * 9.0 + ph);
	}
}

void fragment() {
	vec3 c = OUTPUT_IS_SRGB ? mix(pow(COLOR.rgb, vec3(1.0 / 2.4)) * 1.055 - 0.055, COLOR.rgb * 12.92, lessThan(COLOR.rgb, vec3(0.0031308))) : COLOR.rgb;
	ALBEDO = c;
	ROUGHNESS = 1.0;
	EMISSION = c * ((1.0 - COLOR.a) * emission_strength * (1.0 - baked_sun));
}

void light() {
	float n = dot(NORMAL, LIGHT);
	float r = smoothstep(ramp_lo, ramp_hi, n);
	float a = ATTENUATION * smoothstep(0.25, 0.75, sun_vis);
	vec3 lit = LIGHT_COLOR * (r * a / PI) * mix(terminator, vec3(1.0), r);
	float edge = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	lit += LIGHT_COLOR * (rim * a / PI) * smoothstep(0.55, 0.95, edge) * smoothstep(-0.35, 0.3, n);
	DIFFUSE_LIGHT += lit;
}
