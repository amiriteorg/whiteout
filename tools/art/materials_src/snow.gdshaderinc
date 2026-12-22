// Open snow near the eye, for whatever it lies on. Needs air.gdshaderinc first.
const mat2 WIND_LAID = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8));

struct Snow {
	vec3 tone;   // multiply the colour with this
	vec3 lean;   // take this from the normal (world space)
	float glint; // a crystal that catches the sun just now
};

Snow snow_at(vec3 at, float far, vec3 view, float open) {
	Snow s;
	vec2 q = WIND_LAID * at.xz;
	vec4 fine = texture(snow_detail, q * 0.115);
	vec4 wide = texture(snow_detail, q * vec2(0.021, 0.034) + 0.37);
	float ridge = wide.b * 0.55 + fine.b * 0.45;
	s.tone = mix(vec3(1.0), vec3(0.80, 0.845, 0.97), smoothstep(0.34, 0.74, ridge) * open * smoothstep(110.0, 14.0, far) * 0.62);
	vec2 slope = ((fine.xy - 0.5) * 1.15 * smoothstep(38.0, 5.0, far) + (wide.xy - 0.5) * 1.1 * smoothstep(120.0, 30.0, far)) * open;
	s.lean = vec3(slope.x * 0.8 - slope.y * 0.6, 0.0, slope.x * 0.6 + slope.y * 0.8);
	vec2 grid = at.xz * 26.0;
	vec2 cell = floor(grid);
	float pick = fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.5453);
	float turn = fract(pick * 57.0 + dot(view, vec3(3.1, 2.3, 1.7)) * 2.2);
	s.glint = step(0.97, pick) * smoothstep(0.12, 0.0, abs(turn - 0.5)) * smoothstep(0.36, 0.1, length(fract(grid) - 0.5)) * smoothstep(16.0, 4.0, far) * open;
	return s;
}
