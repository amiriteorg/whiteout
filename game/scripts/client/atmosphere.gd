class_name Atmosphere
extends Node3D
## Sky, light, fog, wind and snowfall as one system. The story moves it between moods; every mood has to stay beautiful.

const MOODS := {
	"clear": {
		"zenith": Color(0.55, 0.64, 0.85), "body": Color(0.72, 0.69, 0.87), "band": Color(0.98, 0.74, 0.72), "band_sun": Color(1.0, 0.83, 0.70),
		"ground": Color(0.71, 0.71, 0.86), "cloud_lit": Color(1.0, 0.82, 0.78), "cloud_shade": Color(0.80, 0.68, 0.82), "sun_col": Color(1.0, 0.95, 0.82),
		"cloud_amount": 1.0, "glow": 1.0, "night": 0.0, "aurora": 0.0,
		"sun": Color(1.00, 0.73, 0.32), "sun_energy": 0.130, "ambient": Color(0.650, 0.675, 0.875), "ambient_energy": 1.0,
		"fog": Color(0.80, 0.73, 0.87), "fog_begin": 35.0, "fog_end": 1500.0, "fog_density": 0.8, "snow": 0.22, "wind": Vector3(1.6, 0, 0.6)},
	"haze": {
		"zenith": Color(0.60, 0.62, 0.84), "body": Color(0.80, 0.70, 0.84), "band": Color(1.0, 0.70, 0.64), "band_sun": Color(1.0, 0.77, 0.58),
		"ground": Color(0.74, 0.69, 0.83), "cloud_lit": Color(1.0, 0.76, 0.70), "cloud_shade": Color(0.76, 0.60, 0.77), "sun_col": Color(1.0, 0.91, 0.74),
		"cloud_amount": 1.0, "glow": 1.2, "night": 0.0, "aurora": 0.0,
		"sun": Color(1.00, 0.63, 0.29), "sun_energy": 0.145, "ambient": Color(0.675, 0.636, 0.855), "ambient_energy": 0.94,
		"fog": Color(0.90, 0.71, 0.78), "fog_begin": 25.0, "fog_end": 1000.0, "fog_density": 0.86, "snow": 0.35, "wind": Vector3(2.2, 0, 0.9)},
	"dusk": {
		"zenith": Color(0.26, 0.30, 0.55), "body": Color(0.47, 0.41, 0.66), "band": Color(0.93, 0.52, 0.53), "band_sun": Color(1.0, 0.60, 0.42),
		"ground": Color(0.42, 0.40, 0.62), "cloud_lit": Color(0.96, 0.55, 0.54), "cloud_shade": Color(0.45, 0.35, 0.58), "sun_col": Color(1.0, 0.76, 0.55),
		"cloud_amount": 0.9, "glow": 1.1, "night": 0.35, "aurora": 0.15,
		"sun": Color(1.00, 0.44, 0.25), "sun_energy": 0.153, "ambient": Color(0.489, 0.489, 0.795), "ambient_energy": 0.78,
		"fog": Color(0.60, 0.47, 0.68), "fog_begin": 25.0, "fog_end": 1100.0, "fog_density": 0.84, "snow": 0.4, "wind": Vector3(2.8, 0, 1.2)},
	"night": {
		"zenith": Color(0.055, 0.09, 0.22), "body": Color(0.10, 0.16, 0.34), "band": Color(0.24, 0.30, 0.50), "band_sun": Color(0.34, 0.40, 0.60),
		"ground": Color(0.13, 0.18, 0.34), "cloud_lit": Color(0.30, 0.38, 0.56), "cloud_shade": Color(0.13, 0.17, 0.33), "sun_col": Color(0.90, 0.95, 1.0),
		"cloud_amount": 0.45, "glow": 0.45, "night": 1.0, "aurora": 1.0,
		"sun": Color(0.55, 0.71, 1.00), "sun_energy": 0.077, "ambient": Color(0.333, 0.440, 0.755), "ambient_energy": 0.62,
		"fog": Color(0.17, 0.25, 0.45), "fog_begin": 25.0, "fog_end": 1200.0, "fog_density": 0.84, "snow": 0.3, "wind": Vector3(1.8, 0, 0.5)},
	"storm": {
		"zenith": Color(0.17, 0.23, 0.37), "body": Color(0.27, 0.34, 0.49), "band": Color(0.44, 0.50, 0.63), "band_sun": Color(0.60, 0.60, 0.68),
		"ground": Color(0.38, 0.45, 0.59), "cloud_lit": Color(0.44, 0.50, 0.63), "cloud_shade": Color(0.22, 0.28, 0.42), "sun_col": Color(0.85, 0.90, 1.0),
		"cloud_amount": 1.0, "glow": 0.25, "night": 0.5, "aurora": 0.25,
		"sun": Color(0.65, 0.73, 0.98), "sun_energy": 0.046, "ambient": Color(0.489, 0.567, 0.795), "ambient_energy": 0.75,
		"fog": Color(0.40, 0.48, 0.63), "fog_begin": 14.0, "fog_end": 230.0, "fog_density": 0.93, "snow": 0.8, "wind": Vector3(9.0, 0, 3.5)},
	"whiteout": {
		"zenith": Color(0.47, 0.54, 0.67), "body": Color(0.60, 0.66, 0.77), "band": Color(0.72, 0.76, 0.84), "band_sun": Color(0.84, 0.82, 0.85),
		"ground": Color(0.70, 0.75, 0.84), "cloud_lit": Color(0.74, 0.78, 0.86), "cloud_shade": Color(0.55, 0.61, 0.73), "sun_col": Color(1.0, 0.97, 0.93),
		"cloud_amount": 0.7, "glow": 0.3, "night": 0.0, "aurora": 0.0,
		"sun": Color(0.90, 0.86, 0.98), "sun_energy": 0.054, "ambient": Color(0.685, 0.734, 0.895), "ambient_energy": 0.92,
		"fog": Color(0.70, 0.75, 0.84), "fog_begin": 7.0, "fog_end": 95.0, "fog_density": 0.96, "snow": 1.0, "wind": Vector3(14.0, 0, 5.0)},
	"lull": {
		"zenith": Color(0.42, 0.58, 0.84), "body": Color(0.74, 0.78, 0.92), "band": Color(1.0, 0.85, 0.76), "band_sun": Color(1.0, 0.92, 0.76),
		"ground": Color(0.80, 0.80, 0.90), "cloud_lit": Color(1.0, 0.92, 0.86), "cloud_shade": Color(0.84, 0.77, 0.87), "sun_col": Color(1.0, 0.98, 0.90),
		"cloud_amount": 0.6, "glow": 1.3, "night": 0.0, "aurora": 0.0,
		"sun": Color(1.00, 0.81, 0.41), "sun_energy": 0.168, "ambient": Color(0.685, 0.724, 0.914), "ambient_energy": 1.02,
		"fog": Color(0.90, 0.84, 0.90), "fog_begin": 45.0, "fog_end": 1800.0, "fog_density": 0.76, "snow": 0.2, "wind": Vector3(1.2, 0, 0.4)},
}
const SKY_KEYS := ["zenith", "body", "band", "band_sun", "ground", "cloud_lit", "cloud_shade", "sun_col", "cloud_amount", "glow", "night", "aurora"]
const CHANGE_TIME := 14.0

var wind := Vector3.ZERO
var snow := 0.0
var mood := "clear"
var now := {}
var sun := DirectionalLight3D.new()
var _from := {}
var _t := 1.0
var _clock := 0.0
var _env := Environment.new()
var _sky := ShaderMaterial.new()
var _ice: ShaderMaterial
var _far := ShaderMaterial.new()


func _ready() -> void:
	_sky.shader = load("res://assets/materials/story_sky.gdshader")
	var sky := Sky.new()
	sky.sky_material = _sky
	sky.radiance_size = Sky.RADIANCE_SIZE_32
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	_env.background_mode = Environment.BG_SKY
	_env.sky = sky
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	_env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	_env.fog_enabled = true
	_env.fog_mode = Environment.FOG_MODE_DEPTH
	_env.fog_sky_affect = 0.0
	_env.fog_depth_curve = 0.5
	var world := WorldEnvironment.new()
	world.environment = _env
	add_child(world)
	var to_sun := Vector3(-0.80661, 0.40674, -0.42888)
	sun.basis = Basis.looking_at(-to_sun)
	sun.shadow_enabled = true
	sun.shadow_bias = 0.06
	sun.shadow_normal_bias = 1.2
	sun.light_specular = 0.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 70.0
	sun.directional_shadow_fade_start = 0.8
	add_child(sun)
	if ResourceLoader.exists("res://assets/materials/ice.tres"):
		_ice = load("res://assets/materials/ice.tres")
	_far.shader = load("res://assets/materials/story_backdrop.gdshader")
	now = MOODS.clear.duplicate()
	_apply()


## Gives the distant mountains a material that follows the mood.
func adopt(world: WorldBuilder.World) -> void:
	for mesh: MeshInstance3D in world.root.get_node("backdrop").find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = _far


func change(to: String, at_once := false) -> void:
	if not MOODS.has(to) or (to == mood and not at_once):
		return
	mood = to
	_from = now.duplicate()
	_t = 1.0 if at_once else 0.0
	if at_once:
		now = MOODS[to].duplicate()
		_apply()


func update(delta: float) -> void:
	_clock += delta
	if _t < 1.0:
		_t = minf(_t + delta / CHANGE_TIME, 1.0)
		var k := smoothstep(0.0, 1.0, _t)
		for key: String in now:
			now[key] = lerp(_from[key], MOODS[mood][key], k)
		_apply()
	var gust := 0.75 + 0.35 * sin(_clock * 0.31) + 0.25 * sin(_clock * 0.83 + 1.0)
	wind = now.wind * gust
	snow = now.snow


func _apply() -> void:
	for key: String in SKY_KEYS:
		_sky.set_shader_parameter(key, now[key])
	_env.ambient_light_color = now.ambient
	_env.ambient_light_energy = now.ambient_energy
	_env.fog_light_color = now.fog
	_env.fog_depth_begin = now.fog_begin
	_env.fog_depth_end = now.fog_end
	_env.fog_density = now.fog_density
	sun.light_color = now.sun
	sun.light_energy = now.sun_energy
	var day: Color = MOODS.clear.ambient * MOODS.clear.ambient_energy
	var lit: Color = now.ambient * now.ambient_energy
	_far.set_shader_parameter("tint", Color(lit.r / day.r, lit.g / day.g, lit.b / day.b))
	_far.set_shader_parameter("haze", now.fog)
	_far.set_shader_parameter("veil", clampf(1.0 - now.fog_end / 1500.0, 0.0, 1.0) * now.fog_density)
	if _ice != null:
		_ice.set_shader_parameter("sky_tint", now.body)
		_ice.set_shader_parameter("sun_tint", now.sun)
		_ice.set_shader_parameter("streak", 0.5 * now.glow)
