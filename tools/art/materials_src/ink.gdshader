shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled;
#include "air.gdshaderinc"
// The line round people, creatures and what they hold: the same mesh a little larger, seen from inside, in the deep of its own colour.
// As wide as a pen at any distance up close, thinner than a hair far off.
uniform float pen = 3.1;       // pixels on a picture 720 lines high
uniform float most = 0.030;    // metres: a face right before the eye keeps a fine line
uniform float behind = 0.05;   // metres
uniform sampler2D painted : hint_default_white, filter_linear_mipmap, repeat_disable;

varying vec3 wpos;

vec3 to_screen(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}

void vertex() {
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = to_screen(COLOR.rgb);
	}
	vec3 at = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 out_ = normalize(mat3(MODELVIEW_MATRIX) * NORMAL);
	float pixel = -at.z * 2.0 / (PROJECTION_MATRIX[1][1] * 720.0);
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	at += out_ * min(pixel * pen, most) * (1.0 - smoothstep(26.0, 44.0, -at.z));
	POSITION = PROJECTION_MATRIX * vec4(at, 1.0);
	// It lies a little further back than it is, so that it shows where a form ends and not where two layers of cloth touch.
	vec4 back = PROJECTION_MATRIX * vec4(at * (1.0 + behind / max(-at.z, 0.2)), 1.0);
	POSITION.z = back.z / back.w * POSITION.w;
}

void fragment() {
	vec3 c = COLOR.rgb * texture(painted, UV).rgb;
	float v = dot(c, vec3(0.30, 0.55, 0.15));
	ALBEDO = mix(vec3(v), c, 1.25) * vec3(0.40, 0.29, 0.36) + vec3(0.018, 0.016, 0.045);
	FOG = air(CAMERA_POSITION_WORLD, wpos);
}
