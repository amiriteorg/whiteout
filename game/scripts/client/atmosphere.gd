class_name Atmosphere
extends Node3D
## Sky, light, fog, wind and snowfall as one system. The story moves it between moods; every mood has to stay beautiful.

const MOODS := {
	"clear": {
		"zenith": Color(0.510, 0.610, 0.800), "body": Color(0.700, 0.725, 0.850), "band": Color(0.950, 0.800, 0.780), "band_sun": Color(1.0, 0.80, 0.62),
		"ground": Color(0.650, 0.690, 0.820), "cloud_lit": Color(1.0, 0.83, 0.76), "cloud_shade": Color(0.730, 0.690, 0.810), "sun_col": Color(1.0, 0.91, 0.76),
		"heaps": 1.0, "cloud_amount": 0.55, "glow": 1.0, "night": 0.0, "aurora": 0.0,
		"sun": Color(1.000, 0.630, 0.300), "sun_energy": 0.186, "ambient": Color(0.528, 0.640, 0.800), "ambient_energy": 1.0,
		"fog": Color(0.580, 0.660, 0.820), "fog_begin": 70.0, "fog_end": 2100.0, "fog_density": 0.60, "toward": 0.30, "mist": 0.0032, "mist_top": 4.0, "clouds": 0.55, "snow": 0.22, "wind": Vector3(1.6, 0, 0.6)},
	"haze": {
		"zenith": Color(0.600, 0.650, 0.810), "body": Color(0.800, 0.740, 0.830), "band": Color(0.980, 0.750, 0.690), "band_sun": Color(1.0, 0.77, 0.58),
		"ground": Color(0.730, 0.710, 0.800), "cloud_lit": Color(1.0, 0.76, 0.70), "cloud_shade": Color(0.750, 0.640, 0.760), "sun_col": Color(1.0, 0.91, 0.74),
		"heaps": 0.85, "cloud_amount": 1.0, "glow": 1.2, "night": 0.0, "aurora": 0.0,
		"sun": Color(1.000, 0.540, 0.360), "sun_energy": 0.128, "ambient": Color(0.620, 0.665, 0.790), "ambient_energy": 0.94,
		"fog": Color(0.870, 0.740, 0.780), "fog_begin": 25.0, "fog_end": 1000.0, "fog_density": 0.86, "toward": 0.6, "mist": 0.012, "mist_top": 9.0, "clouds": 0.4, "snow": 0.35, "wind": Vector3(2.2, 0, 0.9)},
	"dusk": {
		"zenith": Color(0.270, 0.330, 0.500), "body": Color(0.370, 0.420, 0.590), "band": Color(0.560, 0.510, 0.650), "band_sun": Color(0.82, 0.55, 0.60),
		"ground": Color(0.360, 0.400, 0.540), "cloud_lit": Color(0.86, 0.55, 0.60), "cloud_shade": Color(0.400, 0.410, 0.580), "sun_col": Color(1.0, 0.76, 0.60),
		"heaps": 0.8, "cloud_amount": 0.8, "glow": 0.7, "night": 0.35, "aurora": 0.10,
		"sun": Color(0.74, 0.55, 0.58), "sun_energy": 0.030, "ambient": Color(0.405, 0.495, 0.690), "ambient_energy": 0.88,
		"fog": Color(0.340, 0.410, 0.580), "fog_begin": 50.0, "fog_end": 1600.0, "fog_density": 0.66, "toward": 0.28, "mist": 0.009, "mist_top": 6.0, "clouds": 0.3, "snow": 0.4, "wind": Vector3(2.8, 0, 1.2)},
	"night": {
		"zenith": Color(0.060, 0.095, 0.185), "body": Color(0.120, 0.180, 0.295), "band": Color(0.220, 0.300, 0.420), "band_sun": Color(0.360, 0.430, 0.530),
		"ground": Color(0.170, 0.220, 0.320), "cloud_lit": Color(0.320, 0.400, 0.510), "cloud_shade": Color(0.130, 0.180, 0.275), "sun_col": Color(0.95, 0.97, 1.0),
		"heaps": 0.18, "cloud_amount": 0.45, "glow": 0.5, "night": 1.0, "aurora": 1.0,
		"sun": Color(0.56, 0.72, 0.95), "sun_energy": 0.092, "ambient": Color(0.325, 0.405, 0.560), "ambient_energy": 0.84,
		"fog": Color(0.190, 0.260, 0.375), "fog_begin": 40.0, "fog_end": 1600.0, "fog_density": 0.70, "toward": 0.30, "mist": 0.012, "mist_top": 6.0, "clouds": 0.5, "snow": 0.3, "wind": Vector3(1.8, 0, 0.5)},
	"storm": {
		"zenith": Color(0.055, 0.085, 0.165), "body": Color(0.110, 0.170, 0.280), "band": Color(0.205, 0.290, 0.400), "band_sun": Color(0.300, 0.390, 0.500),
		"ground": Color(0.160, 0.215, 0.310), "cloud_lit": Color(0.24, 0.34, 0.47), "cloud_shade": Color(0.075, 0.120, 0.210), "sun_col": Color(0.85, 0.92, 1.0),
		"heaps": 0.5, "cloud_amount": 1.0, "glow": 0.35, "night": 0.9, "aurora": 0.55,
		"sun": Color(0.56, 0.74, 0.98), "sun_energy": 0.080, "ambient": Color(0.310, 0.395, 0.565), "ambient_energy": 0.8,
		"fog": Color(0.175, 0.250, 0.370), "fog_begin": 16.0, "fog_end": 420.0, "fog_density": 0.88, "toward": 0.3, "mist": 0.012, "mist_top": 20.0, "clouds": 0.3, "snow": 0.85, "wind": Vector3(9.0, 0, 3.5)},
	"whiteout": {
		"zenith": Color(0.14, 0.22, 0.36), "body": Color(0.24, 0.34, 0.50), "band": Color(0.34, 0.45, 0.60), "band_sun": Color(0.46, 0.54, 0.66),
		"ground": Color(0.32, 0.42, 0.57), "cloud_lit": Color(0.38, 0.48, 0.63), "cloud_shade": Color(0.18, 0.26, 0.40), "sun_col": Color(0.92, 0.95, 1.0),
		"heaps": 0.0, "cloud_amount": 0.9, "glow": 0.3, "night": 0.75, "aurora": 0.2,
		"sun": Color(0.62, 0.76, 0.98), "sun_energy": 0.070, "ambient": Color(0.385, 0.470, 0.640), "ambient_energy": 0.84,
		"fog": Color(0.30, 0.40, 0.56), "fog_begin": 7.0, "fog_end": 130.0, "fog_density": 0.94, "toward": 0.3, "mist": 0.012, "mist_top": 30.0, "clouds": 0.0, "snow": 1.0, "wind": Vector3(14.0, 0, 5.0)},
	"lull": {
		"zenith": Color(0.420, 0.580, 0.800), "body": Color(0.600, 0.730, 0.880), "band": Color(0.86, 0.87, 0.93), "band_sun": Color(1.0, 0.92, 0.80),
		"ground": Color(0.700, 0.770, 0.880), "cloud_lit": Color(1.0, 0.96, 0.92), "cloud_shade": Color(0.740, 0.790, 0.890), "sun_col": Color(1.0, 0.97, 0.88),
		"heaps": 1.0, "cloud_amount": 0.4, "glow": 0.8, "night": 0.0, "aurora": 0.0,
		"sun": Color(1.000, 0.660, 0.360), "sun_energy": 0.168, "ambient": Color(0.545, 0.660, 0.835), "ambient_energy": 1.0,
		"fog": Color(0.670, 0.750, 0.870), "fog_begin": 45.0, "fog_end": 1800.0, "fog_density": 0.76, "toward": 0.35, "mist": 0.003, "mist_top": 5.0, "clouds": 0.45, "snow": 0.2, "wind": Vector3(1.2, 0, 0.4)},
}
## Some places have air of their own while the weather is fair: [where, how far it reaches, what is different there].
const PLACES := [
	[Vector2(-116, 58), 105.0, {
		"zenith": Color(0.600, 0.640, 0.790), "body": Color(0.830, 0.770, 0.820), "band": Color(1.0, 0.82, 0.70), "band_sun": Color(1.0, 0.86, 0.66),
		"cloud_lit": Color(1.0, 0.87, 0.74), "cloud_shade": Color(0.820, 0.720, 0.780), "sun_col": Color(1.0, 0.93, 0.76), "glow": 1.45,
		"sun": Color(1.000, 0.610, 0.240), "sun_energy": 0.190, "ambient": Color(0.580, 0.645, 0.775),
		"fog": Color(0.830, 0.770, 0.800), "fog_begin": 22.0, "fog_end": 1500.0, "fog_density": 0.66, "toward": 0.72, "mist": 0.0055, "mist_top": 9.0}],
]
const SKY_KEYS := ["zenith", "body", "band", "band_sun", "ground", "cloud_lit", "cloud_shade", "sun_col", "heaps", "cloud_amount", "glow", "night", "aurora"]
const CHANGE_TIME := 14.0
## Beams of sun over the valley: where each lands, how wide, how long.
const SHAFTS := [[Vector3(-28, -4, -46), 70.0, 300.0], [Vector3(14, -6, -10), 44.0, 280.0], [Vector3(-74, 0, -4), 90.0, 270.0], [Vector3(66, -6, -46), 56.0, 330.0], [Vector3(116, 0, 44), 80.0, 300.0]]
## The ranges behind the ring of mountains: [turned by, how much wider, how much taller, where they are drawn (story_backdrop.gdshader), how pale].
const RANGES := [[-1.60, 1.55, 1.12, Vector4(2440, 2505, 1700, 3900), 0.50], [2.05, 2.3, 1.75, Vector4(2515, 2585, 2500, 5700), 0.76]]
const TO_SUN := Vector3(-0.80661, 0.40674, -0.42888)
const ROOM_AIR := Color(0.42, 0.44, 0.68)
const ROOM_ENERGY := 0.62
## The same room at night: the lamps make pools and the corners fall to a cold dark. The fill leans to green and the lamplight to yellow,
## because orange over violet is pink wherever the two meet.
const ROOM_NIGHT := Color(0.17, 0.29, 0.42)
const ROOM_NIGHT_ENERGY := 0.56
const LAMP_NIGHT := Color(1.0, 0.71, 0.27)
const LAMP_FALL := Vector2(1.1, 1.9)  # how fast a room's lamp fades with distance, by day and at night
## What the air turns to while it comes for somebody: the far valley goes, the colour goes, and the lamps die where it walks.
const FEAR_FOG := Color(0.20, 0.25, 0.33)
const FEAR_REACH := Vector2(12.0, 210.0)
const FEAR_LAMPS := Vector2(9.0, 30.0)  # metres from it: out, and untouched
const SQUALL_SPEED := 17.0  # metres a second; Room uses the same number
const SQUALL_START := -700.0
const SQUALL_DEEP := 420.0
const SQUALL_THICK := 0.055  # density a metre

var wind := Vector3.ZERO
var snow := 0.0
var mood := "clear"
var now := {}
var sun := DirectionalLight3D.new()
var _from := {}
var _t := 1.0
var _drifted := Vector2.ZERO
var _squall_way := Vector2.RIGHT
var _squall_age := -1.0  # seconds since it came over the mountains, or -1
var inside := 0.0  # how deep in a squall the camera is, 0 to 1
var roof := 0.0  # how far into a room the camera is, 0 to 1: there the lamps burn by day and the sky's light stays outside
var _roofed := false
var fear := 0.0  # 0 to 1, how much of it is in the air
var fear_at := Vector3.INF  # where it stands
var _felt := 0.0
var under := false  # in a cave: its own air, and no weather
var _posing := false
var _near: Array[float] = []
var _clock := 0.0
var _env := Environment.new()
var _sky := ShaderMaterial.new()
var _ice: ShaderMaterial
var _far := ShaderMaterial.new()
var _ranges: Array[ShaderMaterial] = []
var _shafts := ShaderMaterial.new()
var _lamps: Array[OmniLight3D] = []
var _rooms: Array[Array] = []
var _burning: Array[OmniLight3D] = []
var _lamp_wait := 0.0
var lamps_lit := 7


func _ready() -> void:
	_sky.shader = load("res://assets/materials/story_sky.gdshader")
	_sky.set_shader_parameter("cloudscape", load("res://assets/textures/cloudscape.png"))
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
	sun.basis = Basis.looking_at(-TO_SUN)
	sun.shadow_enabled = true
	sun.shadow_bias = 0.09
	sun.shadow_normal_bias = 2.6
	sun.light_specular = 0.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 70.0
	sun.directional_shadow_fade_start = 0.8
	add_child(sun)
	_shafts.shader = load("res://assets/materials/shaft.gdshader")
	for at: Array in SHAFTS:
		var strip := MeshInstance3D.new()
		strip.mesh = QuadMesh.new()
		strip.mesh.size = Vector2.ONE
		strip.material_override = _shafts
		strip.transform = Transform3D(Basis.from_scale(Vector3(at[1], at[2], 1)), at[0])
		strip.custom_aabb = AABB(Vector3(-3, -1, -200), Vector3(6, 3, 400))
		strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(strip)
	if ResourceLoader.exists("res://assets/materials/ice.tres"):
		_ice = load("res://assets/materials/ice.tres")
	_far.shader = load("res://assets/materials/story_backdrop.gdshader")
	now = MOODS.clear.duplicate()
	_apply()


## Gives the distant mountains a material that follows the mood.
func adopt(world: WorldBuilder.World) -> void:
	_lamps = world.lamps
	_rooms = world.rooms
	for mesh: MeshInstance3D in world.root.get_node("backdrop").find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = _far
		for i in RANGES.size():
			var r: Array = RANGES[i]
			var paint: ShaderMaterial = _far.duplicate()
			paint.set_shader_parameter("fold", r[3])
			paint.set_shader_parameter("pale", r[4])
			_ranges.append(paint)
			var behind := MeshInstance3D.new()
			behind.mesh = mesh.mesh
			behind.material_override = paint
			behind.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			behind.transform = Transform3D(Basis(Vector3.UP, r[0]) * Basis.from_scale(Vector3(r[1], r[2], r[1])), Vector3.ZERO)
			mesh.get_parent().add_child(behind)
	_apply()


func change(to: String, at_once := false) -> void:
	if not MOODS.has(to) or (to == mood and not at_once):
		return
	mood = to
	if under:
		return  # they will see it when they come up
	_from = now.duplicate()
	_t = 1.0 if at_once else 0.0
	if at_once:
		now = MOODS[to].duplicate()
		_apply()


## Holds still in clear air while the map's picture is taken, then goes back to whatever it was.
func pose(on: bool) -> void:
	_posing = on
	var mine := now
	if on:
		now = MOODS.clear.duplicate()
		now.merge({"fog_density": 0.0, "mist": 0.0, "clouds": 0.0}, true)
		RenderingServer.global_shader_parameter_set("squall", Vector4(1, 0, -99999.0, 0))
		RenderingServer.global_shader_parameter_set("air_wind", Vector4(0, 0, 0, 0.16))
	_apply()
	if on:
		now = mine


## Down into a place with air of its own, or back up into the weather. `air` and `shaft` as in the layout beside the model.
func underground(air: Dictionary, shaft: Dictionary, floor_: float) -> void:
	under = not air.is_empty()
	_t = 1.0
	now = MOODS[mood].duplicate()
	for strip in get_children():
		if strip is MeshInstance3D:
			strip.visible = not under
	if under:
		now.merge({"ambient": Color(air.ambient), "ambient_energy": air.ambient_energy, "fog": Color(air.fog), "fog_begin": air.fog_begin, "fog_end": air.fog_end,
			"fog_density": air.fog_density, "toward": 0.0, "mist": air.mist, "mist_top": floor_ + air.mist_top, "clouds": 0.0, "sun": Color(shaft.colour), "sun_energy": shaft.energy,
			"night": 0.0, "snow": 0.0, "wind": Vector3.ZERO}, true)
		RenderingServer.global_shader_parameter_set("squall", Vector4(1, 0, -99999.0, 0))
	_apply()


func update(delta: float) -> void:
	if _posing:
		return
	_clock += delta
	if under:
		if _squall_age >= 0.0:
			_squall_age += delta
		wind = Vector3.ZERO
		snow = 0.0
		inside = 0.0
		RenderingServer.global_shader_parameter_set("air_wind", Vector4(0, 0, 0, 0.16))
		return
	if _t < 1.0:
		_t = minf(_t + delta / CHANGE_TIME, 1.0)
		var k := smoothstep(0.0, 1.0, _t)
		for key: String in now:
			now[key] = lerp(_from[key], MOODS[mood][key], k)
		_apply()
	var was := roof
	roof = move_toward(roof, 1.0 if _roofed else 0.0, delta * 1.6)
	var near := _nearness()
	var feel := snappedf(fear, 0.01)
	if near != _near or roof != was or feel != _felt:
		_near = near
		_felt = feel
		_apply()
	var gust := 0.75 + 0.35 * sin(_clock * 0.31) + 0.25 * sin(_clock * 0.83 + 1.0)
	wind = now.wind * gust * (1.0 - 0.9 * fear)  # it brings its own stillness
	snow = now.snow
	inside = 0.0
	if _squall_age >= 0.0:
		_squall_age += delta
		var front := SQUALL_START + _squall_age * SQUALL_SPEED
		var eye := get_viewport().get_camera_3d()
		if eye != null:
			var here := Vector2(eye.global_position.x, eye.global_position.z).dot(_squall_way)
			inside = smoothstep(-25.0, 30.0, front - here) * (1.0 - smoothstep(SQUALL_DEEP - 60.0, SQUALL_DEEP + 10.0, front - here))
		wind = wind.lerp(Vector3(_squall_way.x, 0, _squall_way.y) * 15.0, inside)
		snow = lerpf(snow, 1.0, inside)
		RenderingServer.global_shader_parameter_set("squall", Vector4(_squall_way.x, _squall_way.y, front, SQUALL_THICK * _torn()))
		if front > -SQUALL_START + SQUALL_DEEP:
			_squall_age = -1.0
			RenderingServer.global_shader_parameter_set("squall", Vector4(1, 0, -99999.0, 0))
	var dark := darkness()
	_choose_lamps(delta, dark)
	_drifted += Vector2(wind.x, wind.z) * delta * 0.7
	RenderingServer.global_shader_parameter_set("air_wind", Vector4(-_drifted.x, -_drifted.y, now.clouds, 0.16))


## The renderer can light one piece of ground with only so many lamps, so the nearest few burn and the rest fade out unseen.
func _choose_lamps(delta: float, dark: float) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or _lamps.is_empty():
		return
	_lamp_wait -= delta
	if _lamp_wait <= 0.0:
		_lamp_wait = 0.3
		var eye := camera.global_position
		_roofed = Lamps.indoors(_rooms, eye)
		var order := _lamps.duplicate()
		order.sort_custom(func(a: OmniLight3D, b: OmniLight3D) -> bool: return a.position.distance_squared_to(eye) < b.position.distance_squared_to(eye))
		_burning.clear()
		if _roofed:
			_burning.assign(order.filter(func(l: OmniLight3D) -> bool: return l.has_meta(&"room") and l.position.distance_to(eye) < 16.0))
		if dark > 0.05:
			for lamp: OmniLight3D in order:
				if _burning.size() >= lamps_lit:
					break
				if not lamp in _burning and not lamp.has_meta(&"room"):
					_burning.append(lamp)
	for i in _lamps.size():
		var lamp := _lamps[i]
		var goal := (roof * 2.6 if lamp.has_meta(&"room") else maxf(dark - roof * 0.5, 0.0) * 0.75) if lamp in _burning else 0.0
		if goal == 0.0 and not lamp.visible:
			continue
		var doused := 0.0 if fear <= 0.0 or fear_at == Vector3.INF else fear * (1.0 - smoothstep(FEAR_LAMPS.x, FEAR_LAMPS.y, lamp.global_position.distance_to(fear_at)))
		goal *= 1.0 - doused
		var steady: float = move_toward(lamp.get_meta(&"steady", 0.0), goal, delta * (0.9 + 2.5 * doused))
		lamp.set_meta(&"steady", steady)
		lamp.visible = steady > 0.001
		var lively := (0.16 if lamp.get_meta(&"flicker") else 0.02) + fear * 0.3
		lamp.light_energy = steady * (1.25 if lamp.has_meta(&"flame") else 1.0) * (1.0 + lively * (sin(_clock * 11.0 + i * 1.7) * 0.6 + sin(_clock * 27.0 + i) * 0.4))


## How much a lamp matters now, 0 to 1.
func darkness() -> float:
	if under:
		return 0.2
	return clampf(maxf(maxf(now.night, inside * 0.35), roof), 0.0, 1.0)


## A wall of snow comes over the mountains and crosses the valley. `age`: how long ago it set out.
func squall(way: Vector2, age := 0.0) -> void:
	_squall_way = way.normalized()
	_squall_age = age


## A squall comes in gusts: every six or seven seconds it tears open, and what is out there stands in it for a moment.
func _torn() -> float:
	var gust := 0.5 + 0.5 * sin(_clock * 0.94 + 1.3 * sin(_clock * 0.37))
	return 1.0 - 0.84 * smoothstep(0.35, 0.95, gust)


## How much of a place's own air there is where the camera stands, for each of PLACES.
func _nearness() -> Array[float]:
	var out: Array[float] = []
	var eye := get_viewport().get_camera_3d()
	for p: Array in PLACES:
		var d: float = INF if eye == null or under or _posing else Vector2(eye.global_position.x, eye.global_position.z).distance_to(p[0])
		out.append(snappedf(smoothstep(p[1], p[1] * 0.45, d), 0.01))
	return out


## The mood, coloured by the place. At night and in bad weather every place is the same.
func _here() -> Dictionary:
	var fair: float = clampf(1.0 - now.night * 2.5, 0.0, 1.0) * smoothstep(400.0, 1000.0, now.fog_end)
	var seen := now
	for i in PLACES.size():
		var k: float = _near[i] * fair if i < _near.size() else 0.0
		if k > 0.0:
			seen = seen.duplicate()
			for key: String in PLACES[i][2]:
				seen[key] = lerp(seen[key], PLACES[i][2][key], k)
	return _afraid(seen) if _felt > 0.0 and not under and not _posing else seen


func _afraid(air: Dictionary) -> Dictionary:
	var seen := air.duplicate()
	for key: String in seen:
		if seen[key] is Color and not key in ["fog", "ambient"]:
			var c: Color = seen[key]
			var grey := c.get_luminance()
			seen[key] = c.lerp(Color(grey * 0.42, grey * 0.50, grey * 0.62), _felt * 0.8)
	var fill: Color = seen.ambient
	seen.ambient = fill.lerp(Color(fill.get_luminance() * 0.80, fill.get_luminance() * 0.95, fill.get_luminance() * 1.2), _felt * 0.6)
	seen.ambient_energy = lerpf(seen.ambient_energy, minf(seen.ambient_energy, 0.62), _felt)
	seen.sun_energy = seen.sun_energy * (1.0 - 0.75 * _felt)
	seen.glow = seen.glow * (1.0 - _felt)
	seen.fog = (seen.fog as Color).lerp(FEAR_FOG, _felt)
	seen.fog_begin = lerpf(seen.fog_begin, minf(seen.fog_begin, FEAR_REACH.x), _felt)
	# By reciprocals, so the far valley goes first and steadily.
	seen.fog_end = 1.0 / lerpf(1.0 / seen.fog_end, 1.0 / minf(seen.fog_end, FEAR_REACH.y), _felt)
	seen.fog_density = lerpf(seen.fog_density, maxf(seen.fog_density, 0.93), _felt)
	return seen


func _apply() -> void:
	var seen := _here()
	for key: String in SKY_KEYS:
		_sky.set_shader_parameter(key, seen[key])
	var late: float = seen.night
	_env.ambient_light_color = (seen.ambient as Color).lerp(ROOM_AIR.lerp(ROOM_NIGHT, late), roof * lerpf(0.7, 1.0, late))
	_env.ambient_light_energy = lerpf(seen.ambient_energy, lerpf(ROOM_ENERGY, ROOM_NIGHT_ENERGY, late), roof * lerpf(0.7, 1.0, late))
	for lamp in _lamps:
		if lamp.has_meta(&"room"):
			lamp.light_color = Lamps.ROOM_COLOUR.lerp(LAMP_NIGHT, late)
			lamp.omni_attenuation = lerpf(LAMP_FALL.x, LAMP_FALL.y, late)
	_env.fog_light_color = seen.fog
	_env.fog_depth_begin = seen.fog_begin
	_env.fog_depth_end = seen.fog_end
	_env.fog_density = seen.fog_density
	var haze: Color = seen.fog
	var warm: Color = haze.lerp(seen.band_sun, 0.75)
	RenderingServer.global_shader_parameter_set("air_colour", Vector4(haze.r, haze.g, haze.b, seen.fog_density))
	RenderingServer.global_shader_parameter_set("air_sun", Vector4(warm.r, warm.g, warm.b, seen.toward))
	RenderingServer.global_shader_parameter_set("air_range", Vector4(seen.fog_begin, seen.fog_end, seen.mist, seen.mist_top))
	RenderingServer.global_shader_parameter_set("to_sun_dark", Vector4(TO_SUN.x, TO_SUN.y, TO_SUN.z, seen.night))
	var fill: Color = seen.ambient * seen.ambient_energy
	RenderingServer.global_shader_parameter_set("people_light", Vector4(fill.r, fill.g, fill.b, 1.0 - 0.45 * seen.night))
	sun.light_color = seen.sun
	sun.light_energy = seen.sun_energy
	var day: Color = MOODS.clear.ambient * MOODS.clear.ambient_energy
	var lit: Color = seen.ambient * seen.ambient_energy
	var veil: float = clampf(1.0 - seen.fog_end / 1500.0, 0.0, 1.0) * seen.fog_density
	var pale: Color = haze.lerp(Color(0.94, 0.95, 0.98), 0.58 * (1.0 - seen.night))
	for far: ShaderMaterial in [_far] + _ranges:
		far.set_shader_parameter("tint", Color(lit.r / day.r, lit.g / day.g, lit.b / day.b))
		far.set_shader_parameter("veil", veil if far == _far else sqrt(veil))
		far.set_shader_parameter("dusk", clampf(1.0 - absf(float(seen.night) - 0.35) / 0.35, 0.0, 1.0))
		far.set_shader_parameter("pale_tone", Vector3(pale.r, pale.g, pale.b))
	_sky.set_shader_parameter("veil", veil * veil)
	_shafts.set_shader_parameter("strength", 0.30 * seen.toward * seen.glow * (1.0 - seen.night) * clampf(seen.fog_end / 1000.0 - 0.2, 0.0, 1.0))
	_shafts.set_shader_parameter("tint", Vector3(warm.r, warm.g, warm.b))
	if _ice != null:
		_ice.set_shader_parameter("sky_tint", seen.body)
		_ice.set_shader_parameter("sky_low", seen.band.lerp(seen.fog, 0.3))
		_ice.set_shader_parameter("sun_tint", seen.sun)
		for key: String in ["sky_tint", "sky_low"]:
			WorldBuilder.water().set_shader_parameter(key, _ice.get_shader_parameter(key))
		_ice.set_shader_parameter("streak", 0.5 * seen.glow)
