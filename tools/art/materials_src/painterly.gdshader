shader_type spatial;
render_mode specular_disabled;
// The one material for painted geometry: vertex colour, a soft two-tone light ramp with a rose terminator,
// lilac ambient from the environment, optional wind sway, optional rim.
// COLOR.rgb = linear albedo with AO multiplied in (converted for display in vertex()).
// COLOR.a   = 1 - emission (buildings, props), or baked sun visibility when baked_sun = 1 (terrain, outer landscape).
uniform float ramp_lo : hint_range(-1.0, 1.0) = -0.05;
uniform float ramp_hi : hint_range(-1.0, 1.0) = 0.30;
uniform vec3 terminator : source_color = vec3(1.0, 0.62, 0.62);
uniform float rim = 0.0;
uniform float emission_strength = 1.0;
uniform float bounce = 0.35;          // sunlight thrown back up by the snow; keeps shaded walls readable
uniform float drift_tone = 0.0;       // wind-laid tone streaks in open snow (terrain only)
uniform float baked_sun : hint_range(0.0, 1.0) = 0.0;
uniform float sway = 0.0;          // metres of lean per metre of height squared
uniform float sway_speed = 1.1;
uniform float flutter = 0.0;

varying float sun_vis;
varying float up_facing;
varying vec3 wpos;

// COLOR_0 is stored linear (glTF). Compatibility reads ALBEDO/EMISSION as sRGB, so encode once, per vertex.
vec3 to_screen(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}

float h21(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x * 7.13);
}
float vn(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = to_screen(COLOR.rgb);
	}
	sun_vis = mix(1.0, COLOR.a, baked_sun);
	up_facing = normalize(mat3(MODEL_MATRIX) * NORMAL).y;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (sway > 0.0) {
		vec3 w = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
		float ph = w.x * 0.37 + w.z * 0.23;
		float h = max(VERTEX.y, 0.0);
		// A tree the camera backs into folds up to its trunk instead of filling the screen with needles.
		VERTEX.xz *= mix(0.12, 1.0, smoothstep(0.9, 2.6, distance(INV_VIEW_MATRIX[3].xz, w.xz)));
		float s = sin(TIME * sway_speed + ph) + 0.4 * sin(TIME * sway_speed * 2.7 + ph * 3.1);
		VERTEX.x += s * sway * h * h;
		VERTEX.z += 0.5 * s * sway * h * h + flutter * h * sin(TIME * 5.0 + VERTEX.x * 9.0 + ph);
	}
}

void fragment() {
	float glow = (1.0 - COLOR.a) * (1.0 - baked_sun);
	vec3 c = COLOR.rgb;
	if (drift_tone > 0.0) {
		vec2 q = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * wpos.xz;
		float n = vn(q * vec2(0.10, 0.52)) * 0.65 + vn(q * vec2(0.37, 1.9) + 4.7) * 0.35;
		c *= mix(vec3(1.0), vec3(0.86, 0.89, 0.98), smoothstep(0.46, 0.66, n) * drift_tone * smoothstep(0.75, 0.9, up_facing) * smoothstep(70.0, 15.0, length(VERTEX)));
	}
	ALBEDO = c * (1.0 - glow);
	ROUGHNESS = 1.0;
	EMISSION = c * glow * emission_strength;
}

void light() {
	float n = dot(NORMAL, LIGHT);
	float r = smoothstep(ramp_lo, ramp_hi, n);
	float a = ATTENUATION * smoothstep(0.25, 0.75, sun_vis);
	vec3 lit = LIGHT_COLOR * (r * a / PI) * mix(terminator, vec3(1.0), r);
	float edge = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	lit += LIGHT_COLOR * (rim * a / PI) * smoothstep(0.55, 0.95, edge) * smoothstep(-0.35, 0.3, n);
	lit += LIGHT_COLOR * (bounce * (0.75 - 0.5 * up_facing) / PI) * vec3(1.0, 0.92, 1.0);
	DIFFUSE_LIGHT += lit;
}
