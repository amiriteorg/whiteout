shader_type spatial;
render_mode specular_disabled, ambient_light_disabled;
#include "air.gdshaderinc"
#include "brush.gdshaderinc"
#include "cel.gdshaderinc"
// People and animals: soft polygons. The models carry rounded normals; the planes are put back here, half as hard as they are cut.
// Light wraps far round, shadow is never black, and cloth keeps its own colour whatever the sun does.
// COLOR.rgb = linear albedo with AO multiplied in; COLOR.a = 1 - emission.
uniform float facets : hint_range(0.0, 1.0) = 0.55;   // 0 = clay, 1 = cut paper
uniform float lift = 1.10;                            // people must stand out from the world
uniform float own : hint_range(0.0, 1.0) = 0.66;      // how much of the light's colour is ignored
uniform float shade : hint_range(0.0, 1.0) = 0.62;    // how deep a cast shadow goes
uniform float grain = 0.15;                           // pigment, laid along the cloth (UV in metres on the bind pose)
uniform float rim = 0.40;
uniform float turn = 0.10;                            // where the light ends on a form
uniform float bite = 0.035;                           // and how sharply
uniform float dark : hint_range(0.0, 1.0) = 0.06;     // what is left of the sun beyond that
uniform float half_ = 0.26;                           // how much less the planes get that only graze it
uniform float top = 0.14;                             // how much more the planes get that face it
uniform float emission_strength = 1.0;
uniform float drained : hint_range(0.0, 1.0) = 0.0;   // 1 = what is painted in blood is dark ice instead
instance uniform float cracked : hint_range(0.0, 1.0) = 0.0;  // how far a Still One has come apart (Battle): 0 whole, 1 about to break
instance uniform vec4 moonlit = vec4(0.0);  // the light an animal gives off after dark (Creatures.OWN_LIGHT): rgb, a = how much. Nobody else has any
uniform sampler2D painted : hint_default_white, filter_linear_mipmap, repeat_disable;  // the heroes carry a picture, everybody else only vertex colours

global uniform vec4 people_light;  // the sky's light as people take it (Atmosphere): rgb, a = how far warm colours keep it off

varying float cloud;
varying float blood;

vec3 to_screen(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}

vec2 h22(vec2 p) {
	vec3 q = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.xx + q.yz) * q.zy);
}

// Lines between the cells of a broken plate, straight between their corners. `p` in cells. x: how far from the nearest line, y: which it is.
vec2 breaks(vec2 p) {
	vec2 home = floor(p);
	vec2 near = vec2(8.0);
	float first = 8.0;
	float second = 8.0;
	float who = 0.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 c = home + vec2(float(x), float(y));
			vec2 h = h22(c);
			float d = distance(p, c + 0.1 + 0.8 * h);
			if (d < first) {
				second = first;
				first = d;
				who = h.x + h.y;
			} else if (d < second) {
				second = d;
			}
		}
	}
	return vec2(second - first, who * 0.5);
}

void vertex() {
	// The reds of blood lean towards blue; rust, leather and bone lean towards yellow.
	blood = drained * smoothstep(1.8, 2.6, COLOR.r / max(max(COLOR.g, COLOR.b), 0.0005)) * smoothstep(0.85, 1.05, COLOR.b / max(COLOR.g, 0.0005));
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = to_screen(COLOR.rgb);
	}
	cloud = cloud_light((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	float glow = 1.0 - COLOR.a;
	float round_edge = 1.0 - abs(dot(normalize(NORMAL), VIEW));
	vec3 plane = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	plane *= sign(dot(plane, VIEW));
	NORMAL = normalize(mix(NORMAL, plane, facets));
	vec3 up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	float sky = 0.5 + 0.5 * dot(NORMAL, up);
	vec3 base = COLOR.rgb * texture(painted, UV).rgb;
	base = mix(base, vec3(0.32, 0.50, 0.72) * base.r, blood);
	vec3 c = pigment(base, brush_at(UV * 2.6, length(VERTEX)), grain * (1.0 - glow));
	// Under the chin, the arm, the hem: a little deeper and a little warmer, as a painter would.
	c *= mix(vec3(0.80, 0.72, 0.68), vec3(1.05, 1.06, 0.98), smoothstep(0.05, 0.95, sky));
	float light = max(c.r, max(c.g, c.b));
	ALBEDO = c * (1.0 - glow) * mix(lift, 1.14, light * light);  // skin and fur are what the eye goes to: the lightest things in the picture, short of white
	ROUGHNESS = 1.0;
	float inside = 0.0;
	if (cracked > 0.0) {
		vec2 b = breaks(UV * vec2(5.5, 4.5));
		float wide = mix(0.025, 0.075, cracked) * smoothstep(0.98 - 0.85 * cracked, 1.12 - 0.85 * cracked, b.y);
		float soft = fwidth(b.x) + 0.004;
		inside = smoothstep(wide + soft, wide - soft * 0.2, b.x) * step(0.001, wide);
		ALBEDO = mix(ALBEDO * mix(1.0, 0.45, smoothstep(wide * 3.2 + soft, wide, b.x) * step(0.001, wide)), vec3(0.02), inside);
	}
	// The valley's light is blue, and blue on skin is grey. The warmer a colour is by itself, the warmer the light it is filled with.
	float warm = smoothstep(0.08, 0.42, (c.r - c.b) / max(c.r, 0.02)) * people_light.a;
	float even = dot(people_light.rgb, vec3(0.30, 0.45, 0.25));
	vec3 fill = mix(mix(people_light.rgb, vec3(even), 0.34), even * vec3(1.02, 0.98, 1.30), warm);
	EMISSION = c * glow * emission_strength + ALBEDO * fill + vec3(0.40, 0.78, 0.86) * inside * (0.38 + 0.30 * cracked);
	if (moonlit.a > 0.0) {
		// Round the outline, on what is pale or painted to shine, and a breath of it in the coat. The Still Ones have none of it.
		float late = moonlit.a * smoothstep(0.35, 0.85, to_sun_dark.w);
		float ring = 0.45 * tone(mix(round_edge, 1.0 - abs(dot(NORMAL, VIEW)), 0.35), 0.62, 0.10) + 0.25 * round_edge * round_edge;
		float pale = smoothstep(0.30, 0.75, light);
		float shed = late * (0.18 + 0.30 * pale);  // it takes the place of what falls on them, or white fur would only be whiter
		ALBEDO *= 1.0 - shed;
		EMISSION = EMISSION * (1.0 - shed) + moonlit.rgb * late * (ring + light * (0.15 + 0.35 * pale) + 0.03) + c * glow * late * 0.35;
	}
	FOG = air(CAMERA_POSITION_WORLD, (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void light() {
	float n = dot(NORMAL, LIGHT);
	if (!LIGHT_IS_DIRECTIONAL) {
		DIFFUSE_LIGHT += mix(LIGHT_COLOR, vec3(dot(LIGHT_COLOR, vec3(0.30, 0.55, 0.15))), 0.35) * 0.72 * pools(ATTENUATION * (0.25 + 0.75 * smoothstep(-0.45, 0.65, n)), 0.0) / PI;
	} else {
		vec3 sun = mix(LIGHT_COLOR, vec3(dot(LIGHT_COLOR, vec3(0.30, 0.55, 0.15))), own);
		float open = mix(1.0 - shade, 1.0, tone(ATTENUATION, 0.5, 0.24)) * cloud;
		// Turned away, half in the light, in it, and the plane that looks straight into it.
		float r = mix(dark, 1.0 - half_, tone(n, turn, bite)) + half_ * tone(n, 0.52, bite) + top * tone(n, 0.86, bite);
		float edge = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
		vec3 lit = sun * (r * open / PI);
		lit += LIGHT_COLOR * (rim * open / PI) * tone(edge, 0.72, 0.06) * tone(n, 0.0, 0.10);
		DIFFUSE_LIGHT += lit;
	}
}
