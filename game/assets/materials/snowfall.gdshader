shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
// Every flake is a MultiMesh instance placed by this shader inside a box that wraps around the camera: no CPU cost.
uniform vec3 box = vec3(34.0, 20.0, 34.0);
uniform vec3 drift = vec3(0.0);   // integrated wind offset in metres, driven from script so gusts never jump
uniform vec3 streak = vec3(0.0);  // extra length along the wind in a storm
uniform float size = 0.035;
uniform float amount = 1.0;
uniform vec4 tint : source_color = vec4(1.0, 0.98, 0.97, 0.9);
uniform mat4 room = mat4(1.0);         // from the world into the nearest room, and half its width, its height, half its depth
uniform vec3 room_size = vec3(0.0);
varying float fade;

void vertex() {
	vec3 seed = INSTANCE_CUSTOM.xyz;
	float t = TIME * (0.5 + seed.y);
	vec3 p = seed * box + drift * (0.75 + 0.5 * seed.x);
	p += vec3(sin(t + seed.x * 40.0), 0.0, cos(t * 0.8 + seed.z * 40.0)) * 0.35;
	vec3 cam = CAMERA_POSITION_WORLD;
	vec3 local = mod(p - cam + box * 0.5, box) - box * 0.5;
	float d = length(local);
	fade = step(INSTANCE_CUSTOM.w, amount) * smoothstep(0.6, 2.2, d) * (1.0 - smoothstep(box.x * 0.36, box.x * 0.5, d));
	vec3 in_room = (room * vec4(cam + local, 1.0)).xyz;
	fade *= 1.0 - step(abs(in_room.x), room_size.x) * step(abs(in_room.z), room_size.z) * step(in_room.y, room_size.y);
	vec3 right = INV_VIEW_MATRIX[0].xyz;
	vec3 up = INV_VIEW_MATRIX[1].xyz;
	float s = size * (0.6 + 0.9 * seed.z) * step(0.001, fade);
	vec3 world = cam + local + (right * VERTEX.x + up * VERTEX.y) * s + streak * VERTEX.y * step(0.001, fade);
	VERTEX = world;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world, 1.0);
}

void fragment() {
	float r = length(UV - 0.5) * 2.0;
	ALBEDO = tint.rgb;
	ALPHA = tint.a * fade * smoothstep(1.0, 0.45, r);
}
