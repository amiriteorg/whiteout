class_name Fx
extends Node3D
## Pooled effects: snow puffs, tracers, lances, footprints, clue glints and Snowsight. Everything is reused, nothing is
## allocated during play.

const PRINTS := 420
const PRINT := Vector2(0.38, 0.58)  # metres a boot needs
const MARKS := 300
const FLAKES := 1500
const TRACERS := 14
const TRAILS := 16
const FLASHES := 6
const LIT_FROM := 0.55  # below this much detail a shot lights nothing up
const NIGHT := Color(0.36, 0.46, 0.70)  # what is white by day

var flakes: MultiMeshInstance3D
var snow_material: ShaderMaterial
var detail := 1.0
var night := 0.0  # how dark it is where the camera stands, 0 to 1
var _puffs: Array[CPUParticles3D] = []
var _next_puff := 0
var _clods: Array[CPUParticles3D] = []
var _next_clod := 0
var _tracers: Array[Tracer] = []
var _next_tracer := 0
var _trails: Array[Streak] = []
var _next_trail := 0
var _flashes: Array[Flash] = []
var _next_flash := 0
var _sparks: Array[CPUParticles3D] = []
var _next_spark := 0
var _lamp := OmniLight3D.new()  # the one light of every shot and every spark
var _lamp_left := 0.0
var _lamp_life := 1.0
var _lamp_power := 0.0
var _lamp_held := 0.0  # what a charging staff asks of it, until something goes off
var _prints: MultiMesh
var _next_print := 0
var _marks: MultiMesh  # what is longer or wider than a boot: furrows, hollows, snow angels
var _next_mark := 0
var _drawn := {}  # what is drawing a furrow just now -> where it last was
var _angel := -1  # the mark that is being lain into just now, and where
var _angel_at := Vector3.INF
var _red: PackedByteArray  # which prints have blood in them
static var foot := 1.0  # whose turn it is, 1 the right or -1 the left: a walker says so just before a step, so people side by side don't swap feet
var _lances := {}
var _beacons: Array[Array] = []  # [node, life, target node or null]
var _rings: Array[Array] = []
var _quad := QuadMesh.new()
var _icicle := CylinderMesh.new()
var _drift := Vector3.ZERO
var _shelter: Array = []


## Something quick on its way. The streak runs from `gone` metres back by `length`, and what is left of it fades for `linger` seconds.
class Tracer:
	var node: MeshInstance3D
	var paint: ShaderMaterial
	var from := Vector3.ZERO
	var way := Vector3.FORWARD
	var far := 0.0
	var gone := 0.0
	var speed := 0.0
	var length := 0.0
	var width := 0.0
	var linger := 0.0
	var left := -1.0


## A ribbon behind something that flies, lent to whoever flies it. It fades once it is given back.
class Streak:
	var node: MeshInstance3D
	var paint: ShaderMaterial
	var lent := false
	var strength := 1.0
	var left := 0.0


class Flash:
	var node: MeshInstance3D
	var paint: ShaderMaterial
	var left := -1.0
	var life := 1.0
	var size := 1.0


func _ready() -> void:
	_build_snow()
	_build_puffs()
	_build_clods()
	_build_tracers()
	_build_sparks()
	_build_prints()
	_build_icicle()


func _glow(colour: Color, shape: int, strength := 1.0) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://assets/materials/glow.gdshader")
	m.set_shader_parameter("colour", colour)
	m.set_shader_parameter("shape", shape)
	m.set_shader_parameter("strength", strength)
	return m


func _build_snow() -> void:
	snow_material = ShaderMaterial.new()
	snow_material.shader = load("res://assets/materials/snowfall.gdshader")
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_custom_data = true
	multi.mesh = _quad
	multi.instance_count = FLAKES
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in FLAKES:
		multi.set_instance_transform(i, Transform3D.IDENTITY)
		multi.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), float(i) / FLAKES))
	flakes = MultiMeshInstance3D.new()
	flakes.multimesh = multi
	flakes.material_override = snow_material
	flakes.custom_aabb = AABB(Vector3.ONE * -5000, Vector3.ONE * 10000)
	flakes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(flakes)


func weather(delta: float, wind: Vector3, amount: float) -> void:
	_drift += (wind + Vector3.DOWN * (0.9 + wind.length() * 0.12)) * delta
	snow_material.set_shader_parameter("drift", _drift)
	snow_material.set_shader_parameter("streak", wind * 0.012 if wind.length() > 6.0 else Vector3.ZERO)
	snow_material.set_shader_parameter("amount", amount * detail)
	flakes.visible = amount > 0.01


## No snow falls through a ceiling: the room nearest the camera is kept clear of flakes.
func shelter(rooms: Array[Array], eye: Vector3) -> void:
	var near: Array = []
	for r: Array in rooms:
		if near.is_empty() or (r[0] as Transform3D).origin.distance_squared_to(eye) < (near[0] as Transform3D).origin.distance_squared_to(eye):
			near = r
	if near.is_empty() or near == _shelter:
		return
	_shelter = near
	snow_material.set_shader_parameter("room", Projection((near[0] as Transform3D).affine_inverse()))
	snow_material.set_shader_parameter("room_size", Vector3(near[1][0], near[1][2], near[1][1]))


func _build_puffs() -> void:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.vertex_color_use_as_albedo = true
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	material.billboard_keep_scale = true
	var image := Image.create_empty(32, 32, false, Image.FORMAT_RGBA8)
	for y in 32:
		for x in 32:
			var d := Vector2(x - 15.5, y - 15.5).length() / 15.5
			image.set_pixel(x, y, Color(1, 1, 1, clampf(1.0 - d, 0.0, 1.0)))
	material.albedo_texture = ImageTexture.create_from_image(image)
	var mesh := QuadMesh.new()
	mesh.material = material
	var ramp := Gradient.new()
	ramp.set_color(0, Color(1, 1, 1, 0.85))
	ramp.set_color(1, Color(1, 1, 1, 0))
	var grow := Curve.new()
	grow.max_value = 2.0
	grow.add_point(Vector2(0, 0.5))
	grow.add_point(Vector2(1, 1.6))
	for i in 28:
		var p := CPUParticles3D.new()
		p.mesh = mesh
		p.one_shot = true
		p.emitting = false
		p.explosiveness = 0.95
		p.color_ramp = ramp
		p.scale_amount_curve = grow
		p.gravity = Vector3(0, -3.0, 0)
		p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
		p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(p)
		_puffs.append(p)


func puff(at: Vector3, count: int, speed: float, size: float, colour := Color(0.95, 0.94, 0.99), up := 0.8, spread := 0.15, life := 0.7) -> void:
	var p := _puffs[_next_puff]
	_next_puff = (_next_puff + 1) % _puffs.size()
	p.position = at + Vector3.UP * size * 0.8  # clear of the ground, which would cut the sprites off in a straight line
	p.amount = maxi(int(count * detail), 3)
	p.lifetime = life
	p.initial_velocity_min = speed * 0.4
	p.initial_velocity_max = speed
	p.direction = Vector3.UP
	p.spread = lerpf(180.0, 30.0, up)
	p.scale_amount_min = size * 0.6
	p.scale_amount_max = size * 1.3
	p.color = colour
	p.gravity = Vector3(0, -3.0, 0)
	p.emission_sphere_radius = spread
	p.restart()


## Dust, smoke or powder thrown one way. `wide`: degrees to either side; `fall`: how it sinks, or rises below 0. The night colours it.
func burst(at: Vector3, way: Vector3, count: int, speed: float, size: float, colour: Color, wide := 28.0, fall := 2.0, life := 0.6) -> void:
	var p := _puffs[_next_puff]
	_next_puff = (_next_puff + 1) % _puffs.size()
	p.position = at
	p.amount = maxi(int(count * detail), 3)
	p.lifetime = life
	p.initial_velocity_min = speed * 0.15
	p.initial_velocity_max = speed
	p.direction = way
	p.spread = wide
	p.scale_amount_min = size * 0.5
	p.scale_amount_max = size * 1.3
	p.color = Color(colour * Color.WHITE.lerp(NIGHT, night * 0.8), colour.a)
	p.gravity = Vector3(0, -fall, 0)
	p.emission_sphere_radius = size * 0.4
	p.restart()


## Lumps of snow with cut faces, lit from above for good: what a running foot throws up behind it.
func _build_clods() -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var top := Vector3(0.1, 0.55, 0.0)
	var foot := Vector3(-0.1, -0.45, 0.1)
	var ring := [Vector3(0.55, 0.05, 0.1), Vector3(0.05, -0.05, 0.6), Vector3(-0.55, 0.1, 0.1), Vector3(-0.1, 0.0, -0.5)]
	for i in 4:
		for part: Array in [[ring[i], ring[(i + 1) % 4], top, Color(0.95, 0.95, 1.0).lerp(Color(0.60, 0.67, 0.93), 0.28 * i)], [ring[(i + 1) % 4], ring[i], foot, Color(0.50, 0.57, 0.86).darkened(0.05 * i)]]:
			for k in 3:
				tool.set_color(part[3])
				tool.add_vertex(part[k])
	var mesh := tool.commit()
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.vertex_color_use_as_albedo = true
	material.vertex_color_is_srgb = true
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	mesh.surface_set_material(0, material)
	var shrink := Curve.new()
	shrink.add_point(Vector2(0, 0.9))
	shrink.add_point(Vector2(0.7, 0.8))
	shrink.add_point(Vector2(1, 0.0))
	for i in 12:
		var p := CPUParticles3D.new()
		p.mesh = mesh
		p.one_shot = true
		p.emitting = false
		p.explosiveness = 0.55
		p.scale_amount_curve = shrink
		p.gravity = Vector3(0, -9.0, 0)
		p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
		p.particle_flag_rotate_y = true
		p.angle_min = -180.0
		p.angle_max = 180.0
		p.angular_velocity_min = -400.0
		p.angular_velocity_max = 400.0
		p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(p)
		_clods.append(p)


## Snow thrown up at `at`, flying the way of `way`. `heavy` 1 is a person running, 2 and more an animal at the gallop.
func spray(at: Vector3, way: Vector3, heavy: float, night: float) -> void:
	var p := _clods[_next_clod]
	_next_clod = (_next_clod + 1) % _clods.size()
	p.position = at + Vector3.UP * 0.04
	p.amount = maxi(int(20.0 * heavy * detail), 3)
	p.lifetime = 0.55 + 0.12 * heavy
	p.direction = (way + Vector3.UP * 1.25).normalized()
	p.spread = 34.0
	p.initial_velocity_min = 0.6 + 0.3 * heavy
	p.initial_velocity_max = 3.6 + 1.0 * heavy
	p.scale_amount_min = 0.018 * (0.6 + 0.4 * heavy)
	p.scale_amount_max = 0.11 * (0.6 + 0.4 * heavy)
	p.emission_sphere_radius = 0.13 * heavy
	p.color = Color(1, 1, 1).lerp(Color(0.36, 0.46, 0.70), night)
	p.restart()
	puff(at - way * 0.05, int(6 * heavy), 0.9 + 0.5 * heavy, 0.22 + 0.16 * heavy, Color(0.86, 0.89, 1.0, 0.6).lerp(Color(0.36, 0.46, 0.70, 0.5), night), 0.5, 0.12 * heavy, 0.6)


func _streak(shape: int) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://assets/materials/streak.gdshader")
	m.set_shader_parameter("shape", shape)
	return m


func _unlit(paint: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = _quad
	node.material_override = paint
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visible = false
	add_child(node)
	return node


func _build_tracers() -> void:
	for i in TRACERS:
		var t := Tracer.new()
		t.paint = _streak(0)
		t.node = _unlit(t.paint)
		_tracers.append(t)
	for i in TRAILS:
		var t := Streak.new()
		t.paint = _streak(0)
		t.node = _unlit(t.paint)
		_trails.append(t)
	for i in FLASHES:
		var f := Flash.new()
		f.paint = _streak(1)
		f.node = _unlit(f.paint)
		_flashes.append(f)
	_lamp.omni_range = 7.0
	_lamp.omni_attenuation = 1.2
	_lamp.light_specular = 0.0
	_lamp.visible = false
	add_child(_lamp)


## What a shot leaves in the air: a pellet is a short dash that crosses the distance, a rifle ball draws the whole line and lets it fade.
func tracer(from: Vector3, to: Vector3, heavy: bool) -> void:
	if heavy:
		_send(from, to, 520.0, 400.0, 0.085, 0.30, Color(1.0, 0.80, 0.52))
	else:
		_send(from, to, 210.0, 4.2, 0.055, 0.05, Color(1.0, 0.86, 0.62))


func _send(from: Vector3, to: Vector3, speed: float, length: float, width: float, linger: float, colour: Color) -> void:
	var t := _tracers[_next_tracer]
	_next_tracer = (_next_tracer + 1) % TRACERS
	t.from = from
	t.far = from.distance_to(to)
	t.way = from.direction_to(to)
	t.gone = minf(1.2, t.far)
	t.speed = minf(speed, maxf(t.far, 1.0) / 0.034)  # two frames at the least, or nobody sees it go
	t.length = length
	t.width = width
	t.linger = linger
	t.left = linger
	t.paint.set_shader_parameter("colour", colour)
	t.paint.set_shader_parameter("tail", 0.7 if length > 100.0 else 0.0)
	_draw_tracer(t)


func _draw_tracer(t: Tracer) -> void:
	var age := clampf(t.left / t.linger, 0.0, 1.0)
	t.node.visible = true
	t.paint.set_shader_parameter("strength", 1.5 * age * age)
	_ribbon(t.node, t.from + t.way * maxf(t.gone - t.length, 0.0), t.from + t.way * minf(t.gone, t.far), t.width * lerpf(1.6, 1.0, age) * (maxf(1.0, t.gone * 0.11) if t.length < 5.0 else 1.0))  # a dash far off would be thinner than a pixel


func _step_tracer(t: Tracer, delta: float) -> void:
	if t.left < 0.0:
		return
	if t.left == 0.0:
		t.left = -1.0
		t.node.visible = false
		return
	t.gone += t.speed * delta
	if t.gone >= t.far:
		t.left = maxf(t.left - delta, 0.0)
	_draw_tracer(t)


## A ribbon for something that flies: whoever takes it lays it with `_ribbon` and hands it back with `let_go`.
func lend(colour: Color, strength := 1.0) -> Streak:
	for i in TRAILS:
		_next_trail = (_next_trail + 1) % TRAILS
		if not _trails[_next_trail].lent:
			break
	var t := _trails[_next_trail]
	t.lent = true
	t.strength = strength
	t.left = 0.0
	t.paint.set_shader_parameter("colour", colour)
	t.paint.set_shader_parameter("strength", strength)
	return t


func let_go(t: Streak) -> void:
	if t.lent:
		t.lent = false
		t.left = 0.28


## A star of light for a few frames, and with `power` the one lamp there is for such things: it falls on the snow and on whoever stands there.
func flash(at: Vector3, colour: Color, size: float, seconds: float, power := 0.0) -> void:
	var f := _flashes[_next_flash]
	_next_flash = (_next_flash + 1) % FLASHES
	f.life = seconds
	f.left = seconds
	f.size = size
	f.node.position = at
	f.node.scale = Vector3.ONE * size
	f.node.visible = true
	f.paint.set_shader_parameter("colour", colour)
	f.paint.set_shader_parameter("turn", randf())
	f.paint.set_shader_parameter("strength", 1.6)
	if power > 0.0 and detail > LIT_FROM:
		_lamp.light_color = colour
		_lamp.position = at + Vector3.UP * 0.15
		_lamp_power = power * lerpf(0.55, 1.0, night)
		_lamp_life = seconds
		_lamp_left = seconds
		_lamp.light_energy = _lamp_power
		_lamp.visible = true


## The same lamp, held low for this frame by whatever is gathering light.
func smoulder(at: Vector3, colour: Color, power: float) -> void:
	if detail > LIT_FROM and _lamp_left <= 0.0:
		_lamp.light_color = colour
		_lamp.position = at
		_lamp.light_energy = power * lerpf(0.4, 1.0, night)
		_lamp.visible = true
		_lamp_held = 0.05


func _step_flashes(delta: float) -> void:
	for f in _flashes:
		if f.left < 0.0:
			continue
		if f.left == 0.0:  # drawn at least once, however long the frame was
			f.left = -1.0
			f.node.visible = false
			continue
		f.left = maxf(f.left - delta, 0.0)
		var age := 1.0 - f.left / f.life
		f.node.scale = Vector3.ONE * f.size * lerpf(1.0, 0.65, age)
		f.paint.set_shader_parameter("strength", 1.6 * (1.0 - age * age))
	if _lamp_left > 0.0:
		_lamp_left = maxf(_lamp_left - delta, 0.0)
		_lamp.light_energy = _lamp_power * _lamp_left / _lamp_life
	elif _lamp_held > 0.0:
		_lamp_held -= delta
	elif _lamp.visible:
		_lamp.visible = false


## What each weapon does at its mouth. `power`: how far it was drawn or charged.
func muzzle(id: int, at: Vector3, way: Vector3, power: float) -> void:
	match id:
		0:  # it shoots wind: a cold cough
			flash(at + way * 0.35, Color(0.72, 0.90, 1.0), 0.5, 0.05, 0.9)
			burst(at, way, 7, 5.0, 0.13, Color(0.93, 0.96, 1.0, 0.8), 16.0, 0.0, 0.32)
		1:
			flash(at + way * 0.2, Color(1.0, 0.72, 0.36), 0.62, 0.07, 2.6)
			_send(at - way * 0.05, at + way * 1.3, 60.0, 9.0, 0.30, 0.05, Color(1.0, 0.70, 0.34))
			burst(at + way * 0.15, way + Vector3.UP * 0.15, 9, 2.6, 0.24, Color(0.72, 0.70, 0.76, 0.5), 20.0, -0.5, 1.3)
		2:  # frost shaken off the string
			burst(at, way, int(4 + 5 * power), 2.4, 0.055, Color(0.96, 0.98, 1.0, 0.9), 40.0, 1.5, 0.45)
		3:
			flash(at + way * 0.05, Color(1.0, 0.93, 0.82), 0.3, 0.04)
			burst(at, way, 8, 3.4, 0.11, Color(0.90, 0.87, 0.86, 0.7), 26.0, 0.3, 0.5)
		4:
			flash(at, Color(0.50, 0.90, 1.0), 0.24 + 0.30 * power, 0.08, 0.6 + 1.6 * power)
			burst(at, way, int(6 + 10 * power), 3.0 + 3.0 * power, 0.10, Color(0.75, 0.94, 1.0, 0.9), 30.0, 1.0, 0.6)


## Hot needles that point the way they fly.
func _build_sparks() -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side: Vector3 in [Vector3.RIGHT, Vector3.BACK]:
		for v: Vector3 in [Vector3.UP, side * 0.09, side * -0.09, Vector3.DOWN * 0.7, side * -0.09, side * 0.09]:
			tool.set_color(Color.WHITE)
			tool.add_vertex(v)
	var mesh := tool.commit()
	mesh.surface_set_material(0, _clods[0].mesh.surface_get_material(0))
	var cool := Gradient.new()
	cool.set_color(0, Color(1.0, 1.0, 0.92))
	cool.set_color(1, Color(0.95, 0.42, 0.14))
	var shrink := Curve.new()
	shrink.add_point(Vector2(0, 1.0))
	shrink.add_point(Vector2(1, 0.0))
	for i in 5:
		var p := CPUParticles3D.new()
		p.mesh = mesh
		p.one_shot = true
		p.emitting = false
		p.explosiveness = 1.0
		p.particle_flag_align_y = true
		p.color_ramp = cool
		p.scale_amount_curve = shrink
		p.gravity = Vector3(0, -11.0, 0)
		p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(p)
		_sparks.append(p)


func sparks(at: Vector3, way: Vector3, count: int, speed: float, size := 0.11, colour := Color.WHITE) -> void:
	var p := _sparks[_next_spark]
	_next_spark = (_next_spark + 1) % _sparks.size()
	p.position = at
	p.amount = maxi(int(count * detail), 3)
	p.lifetime = 0.42
	p.direction = way
	p.spread = 48.0
	p.initial_velocity_min = speed * 0.3
	p.initial_velocity_max = speed
	p.scale_amount_min = size * 0.4
	p.scale_amount_max = size
	p.color = colour
	p.restart()


## Lays a quad between two points, turned to face the camera.
func _ribbon(node: Node3D, from: Vector3, to: Vector3, width: float) -> void:
	var axis := to - from
	if axis.length() < 0.05:
		node.visible = false
		return
	var camera := get_viewport().get_camera_3d()
	var side := axis.cross((from + to) * 0.5 - camera.global_position).normalized()
	node.global_transform = Transform3D(Basis(side * width, axis, side.cross(axis).normalized()), (from + to) * 0.5)


func _build_icicle() -> void:
	_icicle.top_radius = 0.0
	_icicle.bottom_radius = 0.07
	_icicle.height = 1.7
	_icicle.radial_segments = 5
	_icicle.rings = 0
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.75, 0.9, 1.0)
	material.emission_enabled = true
	material.emission = Color(0.45, 0.7, 0.95)
	material.roughness = 1.0
	_icicle.material = material


## One of each thing here at `at`, so that none of them is drawn for the first time in a fight (Warmup).
func sample(at: Vector3) -> void:
	puff(at, 3, 0.1, 0.02)
	spray(at, Vector3.ZERO, 0.1, 0.0)
	tracer(at, at + Vector3.UP * 0.1, false)
	burst(at, Vector3.UP, 3, 0.1, 0.02, Color.WHITE)
	sparks(at, Vector3.UP, 3, 0.1, 0.01)
	flash(at, Color(1.0, 0.8, 0.5), 0.05, 0.05, 0.05)
	lance(-1, at, Vector3.RIGHT * 0.01)
	_lances[-1][2] = 0.1


func _build_prints() -> void:
	_prints = MultiMesh.new()
	_prints.transform_format = MultiMesh.TRANSFORM_3D
	_prints.use_colors = true
	var mesh := PlaneMesh.new()
	mesh.size = PRINT
	var material := ShaderMaterial.new()
	material.shader = load("res://assets/materials/print.gdshader")
	material.render_priority = -1
	mesh.material = material
	_prints.mesh = mesh
	_prints.instance_count = PRINTS
	_red.resize(PRINTS)
	for i in PRINTS:
		_smooth(i)
	_marks = MultiMesh.new()
	_marks.transform_format = MultiMesh.TRANSFORM_3D
	_marks.use_colors = true
	_marks.use_custom_data = true
	_marks.mesh = mesh
	_marks.instance_count = MARKS
	for i in MARKS:
		_unmark(i)
	for all: MultiMesh in [_marks, _prints]:
		var node := MultiMeshInstance3D.new()
		node.multimesh = all
		node.custom_aabb = AABB(Vector3.ONE * -5000, Vector3.ONE * 10000)
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)


func _unmark(i: int) -> void:
	_marks.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.001), Vector3(0, -500, 0)))
	_marks.set_instance_color(i, Color(1, 1, 1, 0))


## One mark in the snow. `along`: the way it runs; `wide`, `long`: metres it needs; `what`: see INSTANCE_CUSTOM in print.gdshader.
func _mark(ground: Vector3, normal: Vector3, along: Vector3, wide: float, long: float, what: Color, plain := 1.0) -> int:
	var x := normal.cross(along).normalized()
	if x == Vector3.ZERO:
		x = Vector3.RIGHT
	var z := x.cross(normal).normalized()
	var i := _next_mark
	_next_mark = (_next_mark + 1) % MARKS
	if i == _angel:
		_angel = -1
	_marks.set_instance_transform(i, Transform3D(Basis(x * wide / PRINT.x, normal, z * long / PRINT.y), ground + normal * 0.022))
	_marks.set_instance_color(i, Color(1, 1, 1, plain))
	_marks.set_instance_custom_data(i, what)
	return i


## Something is being drawn through the snow and is at `ground` now. `who` tells one line from another; `half`: half its width, `deep`: metres.
func furrow(who: Variant, ground: Vector3, normal: Vector3, half: float, deep: float, plain := 1.0) -> void:
	var was: Vector3 = _drawn.get(who, Vector3.INF)
	var way := ground - was
	if was == Vector3.INF or way.length() > 3.0:
		_drawn[who] = ground
		return
	if way.length() < 0.5:
		return
	_drawn[who] = ground
	_mark((was + ground) * 0.5, normal, way, half * 2.0 + 0.24, way.length() + 0.20, Color(1, half, deep), plain)


## The line ends here; the next one starts afresh.
func lift(who: Variant) -> void:
	_drawn.erase(who)


## Somebody came down here.
func hollow(ground: Vector3, normal: Vector3, half: float, deep: float) -> void:
	_mark(ground, normal, Vector3(randf() - 0.5, 0, 0.3), half * 2.0 + 0.4, half * 2.0 + 0.4, Color(2, half, deep))


## Somebody lies on their back and moves their arms and legs. `facing`: from the hips to the head; `how`: 0 to 1, how far it is done.
func angel(ground: Vector3, normal: Vector3, facing: float, how: float) -> void:
	if _angel < 0 or _angel_at.distance_to(ground) > 0.4:
		_angel = _mark(ground, normal, -Vector3(sin(facing), 0, cos(facing)), 2.1, 2.1, Color(3, 1, 0.11, how))
		_angel_at = ground
	_marks.set_instance_custom_data(_angel, Color(3, 1, 0.11, how))


func _smooth(i: int) -> void:
	_red[i] = 0
	_prints.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.001), Vector3(0, -500, 0)))
	_prints.set_instance_color(i, Color(1, 1, 1, 0))


## Takes the red footprints away, for whoever switches blood off with a trail of them behind.
func wash() -> void:
	for i in PRINTS:
		if _red[i]:
			_smooth(i)


## A new game starts on untouched snow, with nothing left hanging in the air from the last one.
func clear() -> void:
	for i in PRINTS:
		_smooth(i)
	for i in MARKS:
		_unmark(i)
	_drawn.clear()
	_angel = -1
	for t in _tracers:
		t.left = -1.0
		t.node.visible = false
	for t in _trails:
		t.lent = false
		t.left = 0.0
		t.node.visible = false
	for l: Array in _lances.values():
		l[0].queue_free()
	_lances.clear()
	for list: Array[Array] in [_rings, _beacons]:
		for entry in list:
			entry[0].queue_free()
		list.clear()


## `red`: how much blood goes with the step, 0 to 1.
func print_at(ground: Vector3, normal: Vector3, facing: float, on_ice: bool, red := 0.0) -> void:
	var forward := Vector3(sin(facing), 0, cos(facing))
	var right := normal.cross(forward).normalized()
	forward = right.cross(normal).normalized()
	var at := ground + right * 0.09 * foot + normal * 0.03
	var turn := Basis(normal, randf_range(-0.12, 0.12) - 0.10 * foot)
	_prints.set_instance_transform(_next_print, Transform3D((turn * Basis(-right, normal, -forward)).scaled_local(Vector3.ONE * randf_range(0.92, 1.08)), at))
	var lies := Color(1, 1, 1).lerp(Color(0.52, 0.05, 0.08), clampf(red * 2.0, 0.0, 1.0)) if red > 0.0 else Color(1, 1, 1)
	_red[_next_print] = int(red > 0.0)
	_prints.set_instance_color(_next_print, Color(lies, 0.55 if on_ice else 1.0))
	_next_print = (_next_print + 1) % PRINTS


func lance(id: int, from: Vector3, velocity: Vector3) -> void:
	var node := MeshInstance3D.new()
	node.mesh = _icicle
	add_child(node)
	node.global_position = from
	var y := velocity.normalized()
	var x := y.cross(Vector3.UP).normalized()
	node.global_basis = Basis(x, y, x.cross(y))
	_lances[id] = [node, velocity, 3.0]


func lance_end(id: int, at: Vector3) -> void:
	if _lances.has(id):
		_lances[id][0].queue_free()
		_lances.erase(id)
	puff(at, 16, 5.0, 0.22, Color(0.8, 0.93, 1.0), 0.3)


func ring(at: Vector3, radius: float, colour: Color, life := 0.6) -> void:
	var node := MeshInstance3D.new()
	var mesh := PlaneMesh.new()
	mesh.size = Vector2(2, 2)
	node.mesh = mesh
	node.material_override = _glow(colour, 2, 1.2)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	node.global_position = at + Vector3.UP * 0.15
	_rings.append([node, life, life, radius])


func beacon(at: Vector3, colour: Color, follow: Node3D = null, life := 8.0) -> void:
	var node := MeshInstance3D.new()
	node.mesh = _quad
	var material := ShaderMaterial.new()
	material.shader = load("res://assets/materials/beacon.gdshader")
	material.set_shader_parameter("colour", colour)
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	_beacons.append([node, life, life, at, follow])


func update(delta: float) -> void:
	for t in _tracers:
		_step_tracer(t, delta)
	for t in _trails:
		if t.left > 0.0:
			t.left -= delta
			t.node.visible = t.left > 0.0
			t.paint.set_shader_parameter("strength", t.strength * maxf(t.left / 0.28, 0.0))
	_step_flashes(delta)
	for id: int in _lances.keys():
		var l: Array = _lances[id]
		l[0].global_position += l[1] * delta
		l[2] -= delta
		if l[2] <= 0.0:
			l[0].queue_free()
			_lances.erase(id)
	for r in _rings.duplicate():
		r[1] -= delta
		var t: float = 1.0 - r[1] / r[2]
		r[0].scale = Vector3.ONE * lerpf(0.2, r[3], 1.0 - pow(1.0 - t, 3.0))
		(r[0].material_override as ShaderMaterial).set_shader_parameter("strength", 1.3 * (1.0 - t))
		if r[1] <= 0.0:
			r[0].queue_free()
			_rings.erase(r)
	for b in _beacons.duplicate():
		b[1] -= delta
		var base: Vector3 = b[4].global_position if is_instance_valid(b[4]) else b[3]
		_ribbon(b[0], base + Vector3.UP * (5.0 if b[4] == null else 2.6), base, 0.9)
		var strength := clampf(b[1], 0.0, 1.0) * clampf((b[2] - b[1]) * 3.0, 0.0, 1.0)
		(b[0].material_override as ShaderMaterial).set_shader_parameter("strength", strength * 0.9)
		if b[1] <= 0.0:
			b[0].queue_free()
			_beacons.erase(b)
