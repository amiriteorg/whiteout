shader_type spatial;
render_mode specular_disabled, depth_draw_always;
#include "air.gdshaderinc"
#include "snow.gdshaderinc"
#include "brush.gdshaderinc"
#include "cel.gdshaderinc"
// Lake: clear plates over dark water, wind-laid snow with crisp edges, white cracks with emerald light hanging under them,
// and a mirror of whatever stands on the far side: the frame drawn so far, looked up where the bounced ray leaves it.
// 1 - COLOR.a = how much snow has gathered (1 at the shore).
uniform vec3 snow : source_color = vec3(0.925, 0.918, 0.945);
uniform vec3 sky_tint : source_color = vec3(0.80, 0.78, 0.92);
uniform vec3 sun_tint : source_color = vec3(1.0, 0.76, 0.70);
uniform float streak = 0.55;
uniform float drift = 0.10;
uniform vec3 to_sun = vec3(-0.80661, 0.40674, -0.42888);
uniform float ramp_lo = 0.0;
uniform float ramp_hi = 0.40;

uniform sampler2D frame : hint_screen_texture, filter_linear, repeat_disable;
uniform vec3 sky_low : source_color = vec3(0.95, 0.72, 0.74);  // what the mirror shows when the ray leaves the frame
uniform float mirror = 0.80;
uniform vec3 emerald : source_color = vec3(0.16, 0.90, 0.84);
uniform vec3 deep_water : source_color = vec3(0.03, 0.36, 0.46);

varying vec3 wpos;
varying float glint;
varying float ragged;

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
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// Plates: x = distance to the nearest crack in cells, y = which plate.
vec2 plates(vec2 p) {
	vec2 cell = floor(p), f = p - cell;
	float d1 = 9.0, d2 = 9.0, id = 0.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 o = vec2(float(x), float(y));
			float h = h21(cell + o + 3.7);
			vec2 at = o + 0.5 + 0.42 * vec2(sin(h * 91.0), cos(h * 57.0)) - f;
			float d = dot(at, at);
			if (d < d1) { d2 = d1; d1 = d; id = h; }
			else if (d < d2) { d2 = d; }
		}
	}
	return vec2(sqrt(d2) - sqrt(d1), id);
}

void fragment() {
	vec2 q = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * wpos.xz;
	float far = length(VERTEX);
	vec4 b = brush_at(q * vec2(0.8, 1.3), far);
	ragged = b.g - 0.5;
	// Snow the wind has left: broad flat floes, thick at the shore, thin streaks further out.
	float n = vn(q * vec2(0.034, 0.095)) * 0.66 + vn(q * vec2(0.12, 0.34) + 9.1) * 0.34;
	float s = smoothstep(0.0, 0.022, n + ragged * 0.030 + (1.0 - COLOR.a) * 0.62 + drift - 0.80);
	vec2 bent = wpos.xz + (texture(snow_detail, wpos.xz * 0.021).aa - 0.5) * vec2(7.0, -7.0);
	vec2 plate = plates(bent * 0.115);
	float worn = smoothstep(0.40, 0.56, texture(snow_detail, wpos.xz * 0.013 + 0.17).a);  // where a crack has frozen shut again
	float wide = 0.004 + 0.052 * worn * smoothstep(0.47, 0.72, texture(snow_detail, wpos.xz * 0.009 + 0.4).a);
	float aa = clamp(far * 0.0011, 0.004, 0.10);
	float crack = smoothstep(wide + aa, wide * 0.4, plate.x + ragged * 0.018) * mix(0.92, 0.34, smoothstep(14.0, 110.0, far)) * mix(0.30, 1.0, worn);
	vec2 hair = plates(bent * 0.41 + 5.3);                                     // hairlines inside the plates, here and there
	crack = max(crack, smoothstep(0.010 + aa * 2.0, 0.0, hair.x + ragged * 0.02) * smoothstep(0.50, 0.60, texture(snow_detail, wpos.xz * 0.017 + 0.7).b) * smoothstep(42.0, 14.0, far) * 0.55);
	Snow laid = snow_at(wpos, far, VIEW, s);
	NORMAL = normalize(NORMAL - (VIEW_MATRIX * vec4(laid.lean, 0.0)).xyz);
	glint = laid.glint;

	// Under the surface. The deeper something hangs, the more it slides as you pass over it.
	vec3 down = wpos - CAMERA_POSITION_WORLD;
	vec2 slide = down.xz / max(-down.y, 0.6);
	float close = smoothstep(75.0, 10.0, far);
	vec3 tint = min(COLOR.rgb * vec3(1.05, 1.04, 1.12) + vec3(0.08, 0.05, 0.06), vec3(1.0));
	vec3 ice = pigment(mix(deep_water, tint * vec3(0.72, 1.06, 1.08), 0.20 + 0.34 * plate.y * close + 0.30 * (1.0 - close)), b, 0.30);
	ice += emerald * (exp(-plate.x * 8.0) * 0.20 * worn + 0.05 * plate.y) * close;  // light runs along the broken edges
	vec2 below = plates((bent + slide * 0.42) * 0.115);                       // the same crack, seen half a metre down
	float sheet = smoothstep(0.24, 0.20, below.x) * (0.30 + 0.30 * step(below.x, 0.13) + 0.40 * step(below.x, 0.055));
	float facet = step(0.45, fract(below.y * 13.0));
	float glow = sheet * close * (0.30 + 0.70 * facet) * (1.0 - s);
	ice = mix(ice, emerald, glow * mix(0.40, 0.66, to_sun_dark.w));
	vec4 lower = texture(snow_detail, wpos.zx * 0.021 + slide.yx * 0.016 + 0.4);
	ice = mix(ice, ice * vec3(0.62, 0.76, 0.84), smoothstep(0.42, 0.60, lower.a) * close * 0.7);
	vec2 b_at = wpos.xz * 5.0 + slide * 0.6;
	float b_pick = h21(floor(b_at));
	float bubble = step(0.92, b_pick) * smoothstep(0.55, 0.66, lower.b + 0.2) * smoothstep(0.10 + 0.22 * fract(b_pick * 91.0), 0.05, length(fract(b_at) - 0.5));
	ice = mix(ice, vec3(0.86, 0.95, 0.97), bubble * smoothstep(20.0, 5.0, far) * 0.5);

	// The mirror. Long brushed streaks: the further the bounced ray travels, the more it is drawn out up and down.
	vec3 v = normalize(VIEW);
	vec3 flat_up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	vec3 lie = normalize(flat_up + (VIEW_MATRIX * vec4((lower.x - 0.5) * 0.10 + ragged * 0.020, 0.0, (lower.y - 0.5) * 0.05 + ragged * 0.030, 0.0)).xyz);
	vec3 bounce = reflect(-v, lie);
	vec4 seen = PROJECTION_MATRIX * vec4(VERTEX + bounce * 170.0, 1.0);
	vec2 at = seen.xy / max(seen.w, 0.001) * 0.5 + 0.5;
	vec3 up_way = (INV_VIEW_MATRIX * vec4(bounce, 0.0)).xyz;
	vec3 sky = mix(sky_low, sky_tint, smoothstep(0.03, 0.42, up_way.y));
	float inside = smoothstep(0.0, 0.10, at.x) * smoothstep(1.0, 0.90, at.x) * smoothstep(1.0, 0.86, at.y) * step(0.0, at.y) * step(0.0, seen.w);
	vec3 shown = mix(sky, (textureLod(frame, at, 0.0).rgb + textureLod(frame, at + vec2(0.0, 0.012), 0.0).rgb) * 0.5, inside);
	float edge = 1.0 - clamp(dot(flat_up, v), 0.0, 1.0);
	float f = mirror * mix(0.10, 1.0, smoothstep(0.35, 0.97, edge)) * (1.0 - s) * (1.0 - crack) * (1.0 - glow * 0.45);
	vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-v, lie), 0.0)).xyz;
	float g = clamp(dot(normalize(vec3(r.x, r.y * 0.22, r.z)), normalize(vec3(to_sun.x, to_sun.y * 0.22, to_sun.z))), 0.0, 1.0);
	g = pow(g, 420.0) * smoothstep(0.30, 0.62, b.r + lower.b * 0.4) * 1.5 + pow(g, 40.0) * 0.45;  // a broken path of sun over the ice

	vec3 white = pigment(snow, b, 0.12) * laid.tone;
	ALBEDO = mix(mix(ice, mix(vec3(0.62, 0.95, 0.96), vec3(1.0, 1.05, 1.08), smoothstep(0.35, 0.85, crack)), crack), white, s) * (1.0 - f);
	EMISSION = shown * mix(vec3(0.62, 0.98, 1.04), vec3(1.04), smoothstep(0.75, 0.98, edge)) * f + sun_tint * (g * streak * (1.0 - s) * 0.5) + emerald * glow * (0.20 + 0.16 * to_sun_dark.w);
	ROUGHNESS = 1.0;
	FOG = air(CAMERA_POSITION_WORLD, wpos);
}

void light() {
	float n = dot(NORMAL, LIGHT);
	float lit = LIGHT_IS_DIRECTIONAL ? tone(n + ragged * 0.12, 0.5 * (ramp_lo + ramp_hi), 0.04) * tone(ATTENUATION + ragged * 0.44, 0.49, 0.07) * cloud_light(wpos)
		: pools(ATTENUATION * (0.25 + 0.75 * smoothstep(-0.25, 0.55, n)), ragged);
	DIFFUSE_LIGHT += LIGHT_COLOR * (lit / PI) * (1.0 + glint * 6.0);
}
