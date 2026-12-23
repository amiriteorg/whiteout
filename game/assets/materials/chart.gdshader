shader_type canvas_item;
// The map: the valley as seen from high above, with cloud over what nobody has seen yet.
uniform sampler2D seen : filter_linear, repeat_disable;
uniform sampler2D cloud : repeat_enable, filter_linear_mipmap;
uniform vec4 slate : source_color = vec4(0.137, 0.184, 0.227, 1.0);
uniform float steady = 0.0;
uniform float circle = 0.0;  // 1: the round map in the corner
uniform vec2 centre = vec2(0.5);
uniform float reach = 0.5;  // half of what is shown, in the picture's own units

void fragment() {
	vec2 at = UV;
	float edge = 1.0;
	if (circle > 0.5) {
		float r = length(UV - 0.5) * 2.0;
		edge = 1.0 - smoothstep(0.97, 1.0, r);
		at = centre + (UV - 0.5) * 2.0 * reach;
	}
	vec3 c = texture(TEXTURE, at).rgb;
	float grey = dot(c, vec3(0.3, 0.55, 0.15));
	c = mix(vec3(grey), c, 1.12);
	c = mix(c, c * vec3(1.03, 0.99, 0.93), 0.7);
	float inside = step(0.0, at.x) * step(at.x, 1.0) * step(0.0, at.y) * step(at.y, 1.0);
	vec2 drift = vec2(TIME * 0.0016, TIME * 0.0009) * (1.0 - steady);
	float puffs = texture(cloud, at * 1.7 + drift).a * 0.6 + texture(cloud, at * 4.3 - drift * 1.6).a * 0.4;
	float known = texture(seen, at).r * inside;
	float cover = 1.0 - smoothstep(0.22, 0.62, known + (puffs - 0.5) * 0.55);
	float hatch = smoothstep(0.42, 0.5, abs(fract((at.x + at.y) * 90.0) - 0.5)) * 0.10;
	vec3 fog = mix(slate.rgb, vec3(0.46, 0.53, 0.60), smoothstep(0.35, 0.75, puffs) * 0.75) + hatch;
	fog = mix(fog, vec3(0.80, 0.83, 0.87), smoothstep(0.02, 0.35, cover) * (1.0 - smoothstep(0.35, 0.95, cover)) * 0.55);
	COLOR = vec4(mix(c, fog, cover * 0.97), edge * COLOR.a);
}
