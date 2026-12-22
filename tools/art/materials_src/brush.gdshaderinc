// The hand in the picture: every surface is laid in with the same flat brush. Texture painted by tools/art/make_brush.py:
// r dabs, g ragged edge, b bristle grain, a washes of pigment.
global uniform sampler2D brush : repeat_enable, filter_linear_mipmap;

// Which wall of the world a facet belongs to, so strokes lie on it instead of being dragged down it.
vec2 brush_plane(vec3 at, vec3 facet) {
	vec3 n = abs(facet);
	return n.y > 0.55 ? mat2(vec2(0.8, -0.6), vec2(0.6, 0.8)) * at.xz : (n.x > n.z ? at.zy : at.xy);
}

// Small dabs underfoot, broad ones on a far hillside: a painter does not count twigs on the horizon.
vec4 brush_at(vec2 at, float far) {
	vec4 close = texture(brush, at * 0.27);
	vec4 broad = texture(brush, at * 0.052 + 0.31);
	vec4 b = mix(close, broad, smoothstep(9.0, 70.0, far));
	b.a = broad.a;
	return b;
}

// Pigment never lands evenly: the light dabs run warm, the dark ones cool, and whole passages lean one way or the other.
vec3 pigment(vec3 c, vec4 b, float amount) {
	float v = (b.r - 0.5) * amount;
	c *= 1.0 + v * vec3(0.92, 0.84, 0.66);
	return c * (1.0 + (b.a - 0.5) * amount * vec3(0.44, 0.04, -0.34));
}
