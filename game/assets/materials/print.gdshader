shader_type spatial;
render_mode specular_disabled, depth_draw_never;
#include "air.gdshaderinc"
#include "brush.gdshaderinc"
// What has been pressed into the snow, with a depth of its own: the eye goes down to the floor of it, the near wall hides the floor and the sun leaves one side dark.
// COLOR.rgb is what lies in it (white for snow), COLOR.a how plain it is.
// INSTANCE_CUSTOM: x which shape (0 boot, 1 furrow, 2 hollow, 3 snow angel), y its size in metres (half width, radius), z how deep in metres (0: a boot's), w how far an angel is done.
uniform vec3 snow : source_color = vec3(0.925, 0.918, 0.945);

varying vec2 at;
varying vec2 half_;
varying vec3 wpos;
varying vec3 side;
varying vec3 up;
varying vec3 back;
varying vec3 sun_way;  // towards the sun, in the axes of the print
varying flat vec4 kind;
varying float sunlit;

void vertex() {
	vec2 wide = vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[2].xyz));
	at = VERTEX.xz * wide;
	half_ = vec2(0.19, 0.29) * wide;
	kind = INSTANCE_CUSTOM;
	kind.z = kind.z > 0.0 ? kind.z : 0.085;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 x = normalize(MODEL_MATRIX[0].xyz);
	vec3 y = normalize(MODEL_MATRIX[1].xyz);
	vec3 z = normalize(MODEL_MATRIX[2].xyz);
	sun_way = vec3(dot(x, to_sun_dark.xyz), dot(y, to_sun_dark.xyz), dot(z, to_sun_dark.xyz));
	side = (VIEW_MATRIX * vec4(x, 0.0)).xyz;
	up = (VIEW_MATRIX * vec4(y, 0.0)).xyz;
	back = (VIEW_MATRIX * vec4(z, 0.0)).xyz;
}

float limb(vec2 p, vec2 a, vec2 way, float far, float thick) {
	vec2 q = p - a;
	return length(q - way * clamp(dot(q, way), 0.0, far)) - thick;
}

// A limb that has been everywhere between two angles: the nearest of all its places. Angles from straight down (+y), outwards.
float swept(vec2 p, vec2 a, float from, float to, float far, float thick) {
	vec2 q = p - a;
	float t = clamp(atan(q.x, q.y), from, to);
	return limb(p, a, vec2(sin(t), cos(t)), far, thick);
}

// Metres to the edge of the shape; less than nothing inside it.
float edge(vec2 p) {
	if (kind.x < 0.5) {  // sole and heel, run together
		float sole = length((p - vec2(0.0, -0.075)) / vec2(0.100, 0.150)) - 1.0;
		float heel = length((p - vec2(0.0, 0.130)) / vec2(0.080, 0.095)) - 1.0;
		float k = clamp(0.5 + 0.5 * (heel - sole) / 0.5, 0.0, 1.0);
		return (mix(heel, sole, k) - 0.5 * k * (1.0 - k)) * 0.095;
	}
	if (kind.x < 1.5) {
		return abs(p.x) - kind.y;
	}
	if (kind.x < 2.5) {
		return length(p) - kind.y;
	}
	// The head lies towards -y.
	vec2 m = vec2(abs(p.x), p.y);
	float d = length(p - vec2(0.0, -0.74)) - 0.15;
	d = min(d, limb(p, vec2(0.0, -0.46), vec2(0.0, 1.0), 0.50, 0.19));
	d = min(d, swept(m, vec2(0.16, -0.46), 0.42, 0.42 + 1.75 * kind.w, 0.60, 0.075));
	return min(d, swept(m, vec2(0.09, 0.06), 0.06, 0.06 + 0.52 * kind.w, 0.74, 0.090));
}

// How far below the snow it is here.
float depth(vec2 p, float torn, float slope) {
	return kind.z * smoothstep(0.004, -slope, edge(p) + torn);
}

void fragment() {
	vec4 b = texture(brush, wpos.xz * 0.9);
	float torn = (b.g - 0.5) * 0.045 + (b.r - 0.5) * 0.035;
	float slope = min(0.040 + kind.z * 0.25, kind.x > 0.5 ? kind.y * 0.85 + 0.01 : 0.05);
	if (kind.x > 2.5) {
		slope = 0.07;
	}
	float far = length(VERTEX);
	vec3 look = vec3(dot(side, VIEW), max(dot(up, VIEW), 0.12), dot(back, VIEW));
	vec2 slip = -look.xz / look.y;  // how far the eye goes along for every metre down
	vec2 p = at;
	float h = depth(p, torn, slope);
	if (far < 22.0) {
		float was = 0.0;
		for (int i = 1; i <= 5; i++) {
			float down = kind.z * float(i) / 5.0;
			float there = depth(at + slip * down, torn, slope);
			if (there <= down) {
				float before = depth(at + slip * was, torn, slope) - was;
				float after = down - there;
				down = mix(was, down, clamp(before / max(before + after, 0.0001), 0.0, 1.0));
				p = at + slip * down;
				h = down;
				break;
			}
			was = down;
			p = at + slip * down;
			h = down;
		}
	}
	vec2 e = vec2(0.010, 0.0);
	vec2 fall = vec2(depth(p + e.xy, torn, slope) - depth(p - e.xy, torn, slope), depth(p + e.yx, torn, slope) - depth(p - e.yx, torn, slope)) / (2.0 * e.x);
	float d = edge(at) + torn;
	vec2 out_ = normalize(vec2(edge(at + e.xy) - edge(at - e.xy), edge(at + e.yx) - edge(at - e.yx)) + 1e-5);
	float heap = 0.016 + kind.z * 0.10;
	float lip = smoothstep(0.0, heap, d) * smoothstep(heap * 4.5, heap * 1.2, d);  // what was pushed out lies round the edge
	vec3 n = normalize(vec3(fall.x * 0.9 + out_.x * lip * 0.75, 1.0, fall.y * 0.9 + out_.y * lip * 0.75));
	NORMAL = normalize(side * n.x + up * n.y + back * n.z);
	float under = clamp(h / kind.z, 0.0, 1.0);
	// The sun over the rim: where the way out to it is not open, it is shade.
	vec2 out_there = p + sun_way.xz / max(sun_way.y, 0.15) * h;
	sunlit = 1.0 - smoothstep(-0.010, 0.012, edge(out_there) + torn) * smoothstep(0.10, 0.35, under);
	vec3 c = snow * mix(vec3(1.0), vec3(0.68, 0.75, 0.89), under * 0.85);
	c *= 1.0 + (b.r - 0.5) * 0.14 + lip * 0.05;
	c = mix(c, COLOR.rgb * mix(0.72, 1.0, b.r), under * step(COLOR.g, 0.8) * smoothstep(0.20, 0.45, b.a * 0.4 + b.g * 0.6));
	ALBEDO = c;
	float there_ = max(smoothstep(0.006, -0.004, d), lip * smoothstep(0.35, 0.55, b.g + lip * 0.25));
	vec2 rest = half_ - abs(at);
	there_ *= kind.x > 0.5 ? smoothstep(0.0, 0.10, rest.y) * smoothstep(0.0, 0.03, rest.x) : 1.0;  // furrows run on into each other
	ALPHA = clamp(there_, 0.0, 1.0) * COLOR.a * smoothstep(42.0, 28.0, far);
	ROUGHNESS = 1.0;
	FOG = air(CAMERA_POSITION_WORLD, wpos);
}

void light() {
	float way = LIGHT_IS_DIRECTIONAL ? sunlit * cloud_light(wpos) : 1.0;
	DIFFUSE_LIGHT += LIGHT_COLOR * (smoothstep(0.12, 0.42, dot(NORMAL, LIGHT)) * ATTENUATION * way / PI);
}
