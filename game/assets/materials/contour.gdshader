shader_type spatial;
render_mode unshaded, blend_mul, cull_disabled, depth_test_disabled, depth_draw_never, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
// The pen over the world: a fine dark line where one thing ends in front of another, read out of the depths of the picture itself.
// One over the distance runs straight along any flat surface, however it is turned, so only where it breaks is there an edge.
uniform sampler2D depths : hint_depth_texture, filter_nearest, repeat_disable;
uniform float pen = 1.5;                      // pixels on a picture 720 lines high
uniform float strength : hint_range(0.0, 1.0) = 0.62;
uniform vec3 colour : source_color = vec3(0.20, 0.19, 0.30);
uniform float near_fade = 22.0;               // metres: here it starts to thin...
uniform float far_fade = 110.0;               // ...and here it is gone

void vertex() {
	POSITION = vec4(VERTEX.xy * 2.0, 1.0, 1.0);
}

float away(vec2 at, mat4 inv) {
	vec4 v = inv * vec4(at * 2.0 - 1.0, textureLod(depths, at, 0.0).r * 2.0 - 1.0, 1.0);
	return -v.w / v.z;  // one over the distance
}

// An edge is on the near side of a break, with more of itself on its other side: what is thinner than the pen gets no line, or it would be all line.
float broken(float here, float a, float b) {
	float da = (here - a) / here;
	float db = (here - b) / here;
	float lap = abs(da + db);
	return smoothstep(0.05, 0.11, max(da, db)) * (1.0 - smoothstep(0.03, 0.07, min(da, db))) * smoothstep(0.03, 0.08, lap);
}

void fragment() {
	vec2 px = max(VIEWPORT_SIZE.y / 720.0 * pen, 1.0) / VIEWPORT_SIZE;
	float here = away(SCREEN_UV, INV_PROJECTION_MATRIX);
	float far = 1.0 / max(here, 0.0001);
	float line = 0.0;
	if (far < far_fade) {
		float l = away(SCREEN_UV - vec2(px.x, 0.0), INV_PROJECTION_MATRIX);
		float r = away(SCREEN_UV + vec2(px.x, 0.0), INV_PROJECTION_MATRIX);
		float d = away(SCREEN_UV - vec2(0.0, px.y), INV_PROJECTION_MATRIX);
		float u = away(SCREEN_UV + vec2(0.0, px.y), INV_PROJECTION_MATRIX);
		line = max(broken(here, l, r), broken(here, d, u)) * (1.0 - smoothstep(near_fade, far_fade, far));
	}
	if (line > 0.0) {
		// Whatever haze, mist or driving snow lies in between has covered the line as well.
		vec4 at = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, textureLod(depths, SCREEN_UV, 0.0).r * 2.0 - 1.0, 1.0);
		line *= 1.0 - air(CAMERA_POSITION_WORLD, (INV_VIEW_MATRIX * vec4(at.xyz / at.w, 1.0)).xyz).a;
	}
	ALBEDO = mix(vec3(1.0), colour, line * strength);
}
