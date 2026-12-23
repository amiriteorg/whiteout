shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
// Rising air made visible: long brush strokes of blown snow that wind upward. One strip per MultiMesh instance, no CPU work.
uniform float radius = 12.0;
uniform float height = 60.0;
uniform float speed = 6.0;      // metres a second, upward
uniform float spin = 0.35;      // radians a second
uniform float stroke = 1.1;     // how far round one stroke reaches, radians
uniform float climb = 9.0;      // how much it rises on the way, metres
uniform float width = 0.5;
uniform float strength = 1.0;
uniform float near_fade = 6.0;
uniform vec4 tint : source_color = vec4(1.0, 0.99, 1.0, 1.0);
uniform vec4 under : source_color = vec4(0.72, 0.78, 0.96, 1.0);
varying float fade;

vec3 path(vec4 r, float rise, float t) {
	float turn = r.y * TAU + TIME * spin * (0.8 + 0.5 * r.w) + t * stroke;
	float h = rise * height + t * climb;
	float out_ = radius * (0.35 + 0.65 * sqrt(r.z)) * (0.8 + 0.3 * h / height);
	return vec3(cos(turn) * out_, h + 0.6 * sin(t * 5.0 + r.x * 20.0), sin(turn) * out_);
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	float rise = fract(r.x + TIME * speed * (0.8 + 0.5 * r.w) / height);
	vec3 base = MODEL_MATRIX[3].xyz;
	vec3 at = base + path(r, rise, UV.y);
	vec3 along = normalize(path(r, rise, UV.y + 0.02) - path(r, rise, UV.y - 0.02));
	vec3 to_eye = INV_VIEW_MATRIX[3].xyz - at;
	float far_ = length(to_eye);
	vec3 side = normalize(cross(along, to_eye));
	float thick = width * (0.6 + 0.8 * r.w) * sin(UV.y * PI) + far_ * 0.0007;
	fade = sin(clamp(rise, 0.0, 1.0) * PI) * smoothstep(near_fade * 0.4, near_fade, far_) * mix(0.22, 1.0, smoothstep(120.0, 55.0, far_)) * smoothstep(260.0, 140.0, far_);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(at + side * (UV.x - 0.5) * thick, 1.0)).xyz;
}

void fragment() {
	float across = 1.0 - abs(UV.x - 0.5) * 2.0;
	ALBEDO = mix(under.rgb, tint.rgb, smoothstep(0.1, 0.7, across));
	ALPHA = fade * strength * 0.7 * smoothstep(0.0, 0.6, across) * smoothstep(0.0, 0.25, UV.y) * smoothstep(1.0, 0.6, UV.y);
}
