shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
// Rising air made visible: streaks of snow winding upward. One MultiMesh instance per streak, no CPU work.
uniform float radius = 12.0;
uniform float height = 60.0;
uniform float strength = 1.0;
uniform vec4 tint : source_color = vec4(0.96, 0.97, 1.0, 1.0);
varying float fade;

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	float rise = fract(r.x + TIME * (5.0 + 4.0 * r.w) / height);
	float turn = r.y * TAU + rise * 5.0 + TIME * 0.35;
	float out_ = radius * (0.25 + 0.75 * sqrt(r.z)) * (0.75 + 0.35 * rise);
	vec3 centre = MODEL_MATRIX[3].xyz + vec3(cos(turn) * out_, rise * height, sin(turn) * out_);
	vec3 along = normalize(vec3(-sin(turn) * 0.5, 1.0, cos(turn) * 0.5));
	vec3 to_eye = INV_VIEW_MATRIX[3].xyz - centre;
	vec3 side = normalize(cross(along, to_eye));
	float far_ = length(to_eye);
	vec3 world = centre + side * VERTEX.x * (0.07 + far_ * 0.0011) + along * VERTEX.y * (1.4 + 1.6 * r.w);
	fade = sin(rise * PI) * smoothstep(3.0, 9.0, far_) * smoothstep(320.0, 160.0, far_);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(world, 1.0)).xyz;
}

void fragment() {
	ALBEDO = tint.rgb;
	ALPHA = fade * strength * 0.62 * (1.0 - abs(UV.x - 0.5) * 2.0) * sin(UV.y * PI);
}
