shader_type spatial;
render_mode specular_disabled;
#include "air.gdshaderinc"
#include "snow.gdshaderinc"
#include "brush.gdshaderinc"
#include "cel.gdshaderinc"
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
uniform float gain = 1.0;             // lightens the pigment itself: people must stand out from the world
uniform float depth = 1.0;            // dark pigment is laid on thick: rock and timber go deep, snow stays where it is
uniform float dab = 0.24;             // how plainly the brush shows
uniform float fray : hint_range(0.0, 1.0) = 1.0;  // how dry the brush is along the edge of a shadow
uniform float dab_uv = 0.0;           // 1 = strokes stay on the skin (UV in metres), for what moves
uniform float sway = 0.0;          // metres of lean per metre of height squared
uniform float sway_speed = 1.1;
uniform float flutter = 0.0;
uniform float sheer = 0.0;            // leaves and dry blades let the sun through: how much, for what is yellow enough to be one

varying float sun_vis;
varying float up_facing;
varying vec3 wpos;

// COLOR_0 is stored linear (glTF). Compatibility reads ALBEDO/EMISSION as sRGB, so encode once, per vertex.
vec3 to_screen(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}

global uniform vec4 hero;          // xyz the player this screen follows, w = 1 when it follows nobody

varying float cloud;
varying vec3 form;
varying float ragged;
varying float glint;
varying float leafy;
varying float deep;  // how much of this is dark rock or timber, not snow and hardly needles

void vertex() {
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = to_screen(COLOR.rgb);
	}
	leafy = sheer * smoothstep(0.20, 0.42, COLOR.r - COLOR.b);
	float top = max(COLOR.r, max(COLOR.g, COLOR.b));
	float thin = smoothstep(0.38, 0.84, top);
	deep = depth * (1.0 - thin) * mix(0.3, 1.0, smoothstep(-0.05, 0.03, COLOR.r - COLOR.g));
	COLOR.rgb = mix(vec3(dot(COLOR.rgb, vec3(0.30, 0.55, 0.15))), COLOR.rgb, 1.0 + 0.10 * depth * (1.0 - thin)) * mix(1.0 - 0.20 * depth, 1.0, thin);
	// Windows seen from the room (wo/build.py paints the sky in them lilac) go dark with the sky outside.
	float pane = (1.0 - baked_sun) * step(COLOR.a, 0.04) * step(0.006, min(COLOR.r, COLOR.b) - COLOR.g);
	COLOR.rgb *= mix(vec3(1.0), vec3(0.15, 0.26, 0.46), pane * to_sun_dark.w);
	// Rock is slate: what leans to plum in the dark pigments is brought back to grey. Painted glass is left alone.
	COLOR.g += 0.75 * max(min(COLOR.r, COLOR.b) - COLOR.g, 0.0) * (1.0 - thin) * (1.0 - pane);
	sun_vis = mix(1.0, COLOR.a, baked_sun);
	up_facing = normalize(mat3(MODEL_MATRIX) * NORMAL).y;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	cloud = cloud_light(wpos);
	// Shade is not one colour: planes that see the sky are cool and light, planes that see the ground are deep, and the two sides differ.
	vec3 wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
	form = mix(vec3(0.71, 0.71, 0.78), vec3(1.0), clamp(0.62 + 0.38 * wn.y + 0.16 * dot(wn, vec3(0.62, 0.0, -0.78)), 0.0, 1.0));
	if (sway > 0.0) {
		vec3 w = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
		float ph = w.x * 0.37 + w.z * 0.23;
		float h = max(VERTEX.y, 0.0);
		// A tree between the camera and the player folds away instead of filling the screen with needles.
		vec2 eye = INV_VIEW_MATRIX[3].xz;
		vec2 sight = hero.xz - eye;
		float along = clamp(dot(w.xz - eye, sight) / max(dot(sight, sight), 0.01), 0.0, 1.0);
		VERTEX.xz *= max(smoothstep(1.7, 2.7, distance(eye + sight * along, w.xz)), hero.w);
		float s = sin(TIME * sway_speed + ph) + 0.4 * sin(TIME * sway_speed * 2.7 + ph * 3.1);
		VERTEX.x += s * sway * h * h;
		VERTEX.z += 0.5 * s * sway * h * h + flutter * h * sin(TIME * 5.0 + VERTEX.x * 9.0 + ph);
	}
}

void fragment() {
	float glow = (1.0 - COLOR.a) * (1.0 - baked_sun);
	vec3 c = COLOR.rgb;
	glint = 0.0;
	float far = length(VERTEX);
	vec3 facet = normalize(cross(dFdx(wpos), dFdy(wpos)));
	vec4 b = brush_at(dab_uv > 0.5 ? UV * 2.6 : brush_plane(wpos, facet), far);
	ragged = (b.g - 0.5) * min(dab * 4.0, 1.0) * fray;
	c = pigment(c, b, dab * (1.0 - glow) * (1.0 + 0.9 * deep));
	if (drift_tone > 0.0) {
		Snow s = snow_at(wpos, far, VIEW, smoothstep(0.75, 0.93, up_facing));
		c *= s.tone;
		NORMAL = normalize(NORMAL - (VIEW_MATRIX * vec4(s.lean, 0.0)).xyz);
		glint = s.glint;
	}
	ALBEDO = c * (1.0 - glow) * form * gain;
	ROUGHNESS = 1.0;
	EMISSION = c * glow * emission_strength;
	FOG = air(CAMERA_POSITION_WORLD, wpos);
}

void light() {
	float n = dot(NORMAL, LIGHT);
	// The edge between light and shade is cut, not blended: only the bristles fray it.
	float r = tone(n + ragged * 0.24, 0.5 * (ramp_lo + ramp_hi), 0.12 * (ramp_hi - ramp_lo) + 0.008);
	if (!LIGHT_IS_DIRECTIONAL) {
		// A lantern or a fire: pools with an edge, wrapped a little further round, and nothing beyond its reach.
		DIFFUSE_LIGHT += LIGHT_COLOR * pools(ATTENUATION * (0.25 + 0.75 * smoothstep(-0.25, 0.55, n)), ragged) / PI;
	} else {
		// Shadows end in a dry-brush line, and light bleeds rose along it.
		float open = tone(ATTENUATION + ragged * 0.44, 0.49, 0.07) * tone(sun_vis + ragged * 0.24, 0.49, 0.06);
		float a = open * cloud;
		vec3 lit = LIGHT_COLOR * (r * a / PI) * mix(terminator, vec3(1.0), r * open);
		lit += LIGHT_COLOR * vec3(1.20, 1.42, 0.75) * (leafy * a / PI) * smoothstep(0.02, 0.50, -n);
		lit += LIGHT_COLOR * terminator * (open * (1.0 - open) * r * 0.55 / PI);
		float edge = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
		lit += LIGHT_COLOR * (rim * a / PI) * smoothstep(0.55, 0.95, edge) * smoothstep(-0.35, 0.3, n);
		lit += LIGHT_COLOR * (bounce * (0.75 - 0.5 * up_facing) / PI) * vec3(1.0, 0.92, 1.0) * mix(0.6, 1.0, cloud);
		// A cliff with its back to the sun still has a whole white valley in front of it: warm grey rock, never a navy hole.
		lit += LIGHT_COLOR * (deep * (1.0 - r * a) * (0.80 + ragged) / PI) * vec3(1.0, 0.93, 0.98);
		lit += LIGHT_COLOR * (glint * a * 3.0);
		DIFFUSE_LIGHT += lit;
	}
}
