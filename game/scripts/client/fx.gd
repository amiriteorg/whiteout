class_name Fx
extends Node3D
## Pooled effects: snow puffs, tracers, lances, footprints, clue glints and Snowsight. Everything is reused, nothing is
## allocated during play.

const PRINTS := 420
const FLAKES := 1500

var flakes: MultiMeshInstance3D
var snow_material: ShaderMaterial
var detail := 1.0
var _puffs: Array[CPUParticles3D] = []
var _next_puff := 0
var _tracers: Array[Array] = []  # [node, life]
var _next_tracer := 0
var _prints: MultiMesh
var _next_print := 0
var _print_side := 1.0
var _lances := {}
var _beacons: Array[Array] = []  # [node, life, target node or null]
var _rings: Array[Array] = []
var _quad := QuadMesh.new()
var _drift := Vector3.ZERO


func _ready() -> void:
	_build_snow()
	_build_puffs()
	_build_tracers()
	_build_prints()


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
	for i in 18:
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
	p.emission_sphere_radius = spread
	p.restart()


func _build_tracers() -> void:
	for i in 14:
		var node := MeshInstance3D.new()
		node.mesh = _quad
		node.material_override = _glow(Color(1.0, 0.78, 0.55), 1, 2.0)
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.visible = false
		add_child(node)
		_tracers.append([node, 0.0, 1.0])


func tracer(from: Vector3, to: Vector3, heavy: bool) -> void:
	var entry := _tracers[_next_tracer]
	_next_tracer = (_next_tracer + 1) % _tracers.size()
	var node: MeshInstance3D = entry[0]
	entry[1] = 0.16 if heavy else 0.08
	entry[2] = entry[1]
	node.visible = true
	_ribbon(node, from, to, 0.16 if heavy else 0.07)


## Lays a quad between two points, turned to face the camera.
func _ribbon(node: Node3D, from: Vector3, to: Vector3, width: float) -> void:
	var axis := to - from
	if axis.length() < 0.05:
		node.visible = false
		return
	var camera := get_viewport().get_camera_3d()
	var side := axis.cross((from + to) * 0.5 - camera.global_position).normalized()
	node.global_transform = Transform3D(Basis(side * width, axis, side.cross(axis).normalized()), (from + to) * 0.5)


## The path of a blade: a crescent that opens and is gone in a sixth of a second.
func slash(at: Vector3, yaw: float, which: int) -> void:
	var node := MeshInstance3D.new()
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 14:
		var a0 := lerpf(-1.15, 1.15, i / 14.0)
		var a1 := lerpf(-1.15, 1.15, (i + 1) / 14.0)
		var w0 := 0.34 * sin(i / 14.0 * PI)
		var w1 := 0.34 * sin((i + 1) / 14.0 * PI)
		for v: Array in [[a0, 1.7], [a1, 1.7], [a0, 1.7 - w0], [a1, 1.7], [a1, 1.7 - w1], [a0, 1.7 - w0]]:
			tool.set_uv(Vector2(0.5, 0.5))
			tool.add_vertex(Vector3(sin(v[0]) * v[1], 0, -cos(v[0]) * v[1]))
	node.mesh = tool.commit()
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_color = Color(0.93, 0.97, 1.0, 0.75)
	node.material_override = m
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	node.global_position = at
	node.rotation = Vector3(-0.1, yaw, [0.45, -0.5, 1.25][which])
	var tween := node.create_tween()
	tween.tween_property(m, "albedo_color:a", 0.0, 0.17)
	tween.parallel().tween_property(node, "scale", Vector3.ONE * 1.18, 0.17)
	tween.tween_callback(node.queue_free)


func _build_prints() -> void:
	_prints = MultiMesh.new()
	_prints.transform_format = MultiMesh.TRANSFORM_3D
	_prints.use_colors = true
	var mesh := PlaneMesh.new()
	mesh.size = Vector2(0.15, 0.3)
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.vertex_color_use_as_albedo = true
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var image := Image.create_empty(16, 32, false, Image.FORMAT_RGBA8)
	for y in 32:
		for x in 16:
			var heel := Vector2((x - 7.5) / 5.5, (y - 25.0) / 6.0).length()
			var sole := Vector2((x - 7.5) / 7.0, (y - 11.0) / 11.0).length()
			image.set_pixel(x, y, Color(1, 1, 1, clampf((1.0 - minf(heel, sole)) * 4.0, 0.0, 1.0)))
	material.albedo_texture = ImageTexture.create_from_image(image)
	mesh.material = material
	_prints.mesh = mesh
	_prints.instance_count = PRINTS
	for i in PRINTS:
		_prints.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.001), Vector3(0, -500, 0)))
		_prints.set_instance_color(i, Color(0.40, 0.44, 0.66, 0.0))
	var node := MultiMeshInstance3D.new()
	node.multimesh = _prints
	node.custom_aabb = AABB(Vector3.ONE * -5000, Vector3.ONE * 10000)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)


func print_at(ground: Vector3, normal: Vector3, facing: float, on_ice: bool) -> void:
	_print_side = -_print_side
	var forward := Vector3(sin(facing), 0, cos(facing))
	var right := normal.cross(forward).normalized()
	forward = right.cross(normal).normalized()
	var at := ground + right * 0.11 * _print_side + normal * 0.025
	_prints.set_instance_transform(_next_print, Transform3D(Basis(right, normal, -forward), at))
	_prints.set_instance_color(_next_print, Color(0.9, 0.95, 1.0, 0.18) if on_ice else Color(0.42, 0.45, 0.68, 0.5))
	_next_print = (_next_print + 1) % PRINTS


func lance(id: int, from: Vector3, velocity: Vector3) -> void:
	var node := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = 0.0
	mesh.bottom_radius = 0.07
	mesh.height = 1.7
	mesh.radial_segments = 5
	mesh.rings = 0
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.75, 0.9, 1.0)
	material.emission_enabled = true
	material.emission = Color(0.45, 0.7, 0.95)
	material.roughness = 1.0
	mesh.material = material
	node.mesh = mesh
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
		if t[1] > 0.0:
			t[1] -= delta
			t[0].visible = t[1] > 0.0
			(t[0].material_override as ShaderMaterial).set_shader_parameter("strength", 2.4 * maxf(t[1] / t[2], 0.0))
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
