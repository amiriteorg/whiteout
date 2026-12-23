shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled;
#include "air.gdshaderinc"
#include "brush.gdshaderinc"
#include "fold.gdshaderinc"
// A whale that is half cloud: its own paint close by, the hour's cloud colours further off, and at the belly and the tail it goes over into the sky behind it.
// Nothing here is transparent; what melts away is painted in the colour the sky has there.
uniform vec3 lit = vec3(1.0, 0.90, 0.86);
uniform vec3 shade = vec3(0.66, 0.72, 0.86);
uniform vec3 band = vec3(0.95, 0.80, 0.78);
uniform vec3 band_sun = vec3(1.0, 0.80, 0.62);
uniform vec3 body = vec3(0.70, 0.725, 0.85);
uniform vec3 zenith = vec3(0.51, 0.61, 0.80);
instance uniform float cloud : hint_range(0.0, 1.0) = 0.4;  // how much of it is cloud
instance uniform float haze : hint_range(0.0, 1.0) = 0.1;   // how much air stands before it
instance uniform float gone : hint_range(0.0, 1.0) = 0.0;   // 1 = there is only sky

varying vec3 wpos;
varying vec3 bind;

vec3 to_screen(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, c * 12.92, vec3(lessThanEqual(c, vec3(0.0031308))));
}

// The sky of story_sky.gdshader without its clouds.
vec3 sky_at(vec3 d) {
	float az = 0.5 + 0.5 * dot(normalize(d.xz + vec2(1e-5)), normalize(to_sun_dark.xz));
	vec3 c = mix(mix(band, band_sun, az * az), body, smoothstep(0.04, 0.30, d.y));
	return mix(c, zenith, smoothstep(0.22, 0.75, d.y));
}

void vertex() {
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = to_screen(COLOR.rgb);
	}
	bind = VERTEX;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	POSITION = PROJECTION_MATRIX[3][3] == 1.0 ? vec4(0.0) : PROJECTION_MATRIX * VIEW_MATRIX * vec4(folded(wpos, INV_VIEW_MATRIX[3].xyz), 1.0);  // no whale on the map's picture
}

void fragment() {
	vec3 way = normalize(wpos - CAMERA_POSITION_WORLD);
	vec3 plane = normalize((INV_VIEW_MATRIX * vec4(cross(dFdx(VERTEX), dFdy(VERTEX)), 0.0)).xyz);
	plane *= -sign(dot(plane, way));
	vec3 soft = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 n = normalize(mix(soft, plane, 0.55));
	vec4 dabs = textureLod(brush, bind.zy * 0.021 + bind.x * 0.013, 1.0);
	float open = dot(n, to_sun_dark.xyz) * 0.55 + n.y * 0.34 + 0.44 + (dabs.r - 0.5) * 0.16;
	float day = smoothstep(0.24, 0.40, open) * 0.55 + smoothstep(0.62, 0.74, open) * 0.45;  // shade, half light, light
	vec3 vapour = mix(shade, lit, day);
	vec3 own = mix(COLOR.rgb, vec3(dot(COLOR.rgb, vec3(0.3, 0.59, 0.11))), 0.35);
	vec3 light = mix(shade, lit, 0.35 + 0.65 * day);
	vec3 paint = own * mix(light, vec3(dot(light, vec3(0.3, 0.59, 0.11))), 0.4) * 1.12;
	vec3 c = pigment(mix(paint, vapour, cloud), dabs, 0.16);
	// Tail and belly come apart in dabs.
	vec4 rags = textureLod(brush, bind.zy * 0.0085 + 0.37, 2.0);
	float melt = smoothstep(4.0, -44.0, bind.z) * 0.70 + smoothstep(0.0, -16.0, bind.y) * 0.45 + (rags.a - 0.5) * 0.8 + (dabs.g - 0.5) * 0.3;
	vec3 behind = sky_at(way);
	c = mix(c, behind, smoothstep(0.35, 1.10, melt) * (0.12 + 0.62 * cloud));
	c = mix(c, mix(behind, air_tone(way), 0.35), haze);
	c = mix(c, behind, gone);
	float far = length(wpos - CAMERA_POSITION_WORLD);
	float wall = squall.w > 0.0 ? 1.0 - exp(-squall_path(CAMERA_POSITION_WORLD, wpos, far) * squall.w) : 0.0;
	ALBEDO = mix(c, mix(air_tone(way), vec3(0.80, 0.84, 0.90), 0.45 * (1.0 - to_sun_dark.w)) * 0.96, wall);  // as dark as the sky draws it
}
