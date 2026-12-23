shader_type spatial;
render_mode unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
#include "brush.gdshaderinc"
#include "fold.gdshaderinc"
// Banks of cloud that lie below the peaks: heaps cut from the painted sky, turned to the eye, lit by the same sun. They thin out before anyone gets inside.
uniform sampler2D cloudscape : repeat_enable, filter_linear_mipmap;
uniform vec3 lit = vec3(1.0, 0.90, 0.86);
uniform vec3 shade = vec3(0.70, 0.68, 0.86);
uniform float amount = 1.0;
uniform float veil = 0.0;  // how much of the far country the weather hides
// All of them are one draw. INSTANCE_CUSTOM: which heap, as u, v, width, height. COLOR: r how far it drifts, g how solid it is.
varying flat vec4 cut;
varying flat float solid;
varying vec3 at;
varying vec3 side;

void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	foot.xz += vec2(sin(TIME * 0.011 + foot.z), cos(TIME * 0.009 + foot.x)) * 26.0 * COLOR.r;
	cut = INSTANCE_CUSTOM;
	solid = COLOR.g;
	vec3 to_eye = INV_VIEW_MATRIX[3].xyz - foot;
	side = normalize(vec3(to_eye.z, 0.0, -to_eye.x));
	at = foot + side * (UV.x - 0.5) * length(MODEL_MATRIX[0].xyz) + vec3(0.0, (1.0 - UV.y) * length(MODEL_MATRIX[1].xyz), 0.0);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(folded(at, INV_VIEW_MATRIX[3].xyz), 1.0);
	if (PROJECTION_MATRIX[3][3] == 1.0 && COLOR.r < 0.5) {
		POSITION = vec4(0.0);  // no whale's cloud on the map's picture
	}
}

void fragment() {
	vec4 dabs = textureLod(brush, at.xy * 0.011 + at.z * 0.007, 1.0);
	vec4 k = texture(cloudscape, cut.xy + (UV + (dabs.rg - 0.5) * 0.03) * cut.zw);
	vec3 way = normalize(at - CAMERA_POSITION_WORLD);
	vec3 n = vec3(k.rg * 2.0 - 1.0, 0.0);
	n.z = sqrt(max(1.0 - dot(n.xy, n.xy), 0.0));
	vec3 out_ = normalize(side * n.x + vec3(0.0, n.y, 0.0) - way * n.z);
	float open = clamp(dot(out_, to_sun_dark.xyz) * 0.62 + 0.42 + n.y * 0.16, 0.0, 1.0);
	vec3 c = mix(shade, lit, smoothstep(0.14, 0.76, open));
	c = pigment(c, dabs, 0.16);
	float far = distance(CAMERA_POSITION_WORLD, at);
	ALBEDO = mix(c, air_tone(way), 0.30 + 0.20 * smoothstep(200.0, 1400.0, far) + 0.12 * smoothstep(1400.0, 2400.0, far));
	float wall = squall.w > 0.0 ? 1.0 - exp(-squall_path(CAMERA_POSITION_WORLD, at, far) * squall.w) : 0.0;
	ALBEDO = mix(ALBEDO, mix(air_tone(way), vec3(0.80, 0.84, 0.90), 0.45 * (1.0 - to_sun_dark.w)), wall);
	float rim = smoothstep(0.0, 0.10, UV.x) * smoothstep(1.0, 0.90, UV.x);
	ALPHA = smoothstep(0.25, 0.75, k.b) * smoothstep(0.0, 0.35, k.a + (dabs.b - 0.5) * 0.25) * rim * smoothstep(0.0, 0.35, 1.0 - UV.y + 0.05) * smoothstep(45.0, 150.0, far) * 0.86 * amount * solid * (1.0 - veil * smoothstep(300.0, 900.0, far));
}
