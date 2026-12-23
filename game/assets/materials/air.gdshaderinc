// The air of the valley: one description that everything in it shares. Atmosphere (scripts/client/atmosphere.gd) sets the globals.
// Colours are display colours, like everything else in these shaders.
global uniform vec4 air_colour;   // rgb haze looking away from the sun, a = the most it may cover
global uniform vec4 air_sun;      // rgb haze looking into the sun, a = how much of it there is
global uniform vec4 air_range;    // x begins, y ends (metres), z mist: density per metre, w mist: height where it thins out
global uniform vec4 air_wind;     // xy how far the mist and the clouds have drifted, z strength of cloud shadows, w mist fall-off per metre
global uniform vec4 squall;       // xy the way it travels, z where its front is on that line, w density per metre
global uniform vec4 to_sun_dark;  // xyz towards the sun or moon, w = night, 0 to 1
global uniform sampler2D snow_detail : repeat_enable, filter_linear_mipmap;

const float SQUALL_DEEP = 420.0;

// How much of the way from the eye to a point lies inside the squall, in metres.
float squall_path(vec3 eye, vec3 at, float far) {
	float a = dot(eye.xz, squall.xy);
	float b = dot(at.xz, squall.xy);
	float lo = min(a, b);
	float hi = max(a, b);
	float inside = clamp(min(hi, squall.z) - max(lo, squall.z - SQUALL_DEEP), 0.0, hi - lo + 0.01);
	return far * inside / (hi - lo + 0.01);
}

vec3 air_tone(vec3 way) {
	float az = 0.5 + 0.5 * dot(way, to_sun_dark.xyz);
	return mix(air_colour.rgb, air_sun.rgb, az * az * az * air_sun.a);
}

// The whole of it: distance haze, mist that lies in the low ground, and the squall.
vec4 air(vec3 eye, vec3 at) {
	vec3 ray = at - eye;
	float far = length(ray);
	vec3 way = ray / max(far, 0.001);
	float haze = sqrt(smoothstep(air_range.x, air_range.y, far)) * air_colour.a;
	float fall = air_wind.w;
	float rise = ray.y * fall;
	float thick = exp(-clamp((eye.y - air_range.w) * fall, -2.5, 20.0));
	float along = abs(rise) < 0.01 ? 1.0 : (1.0 - exp(-clamp(rise, -6.0, 20.0))) / rise;
	float banks = texture(snow_detail, at.xz * 0.0042 + air_wind.xy * 0.0042).a;
	float mist = 1.0 - exp(-max(far - 5.0, 0.0) * air_range.z * thick * along * smoothstep(0.30, 0.66, banks) * 1.6);
	float wall = squall.w > 0.0 ? 1.0 - exp(-squall_path(eye, at, far) * squall.w) : 0.0;
	vec3 tone = air_tone(way);
	// Round the sun the air itself is bright: what stands before it is drowned in light, the more the further off it is.
	float halo = pow(0.5 + 0.5 * dot(way, to_sun_dark.xyz), 14.0) * smoothstep(2.0, 85.0, far) * min(air_sun.a * 1.15, 0.85) * (1.0 - to_sun_dark.w);
	tone = mix(tone, air_sun.rgb, halo);
	vec3 c = mix(tone, mix(tone, vec3(0.80, 0.84, 0.90), 0.45 * (1.0 - to_sun_dark.w)), wall);
	float cover = 1.0 - (1.0 - halo) * (1.0 - haze) * (1.0 - mist * 0.94) * (1.0 - wall);
	return vec4(pow(c, vec3(2.2)), cover);  // FOG is the one output the renderer encodes itself
}

// Sunlight left after the clouds above this point.
float cloud_light(vec3 at) {
	float n = textureLod(snow_detail, at.xz * 0.0019 + air_wind.xy * 0.0019, 1.0).a;
	return 1.0 - air_wind.z * smoothstep(0.50, 0.66, n);
}
