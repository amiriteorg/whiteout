class_name Vapour
extends Node3D
## Smoke over the roofs where somebody keeps a fire, and banks of cloud under the peaks. Drawn only; nothing collides with it.

const STACKS := {"lodge": Vector3(-3.4, 9.1, -0.9), "cabin": Vector3(2.1, 6.9, -1.3), "storage_office": Vector3(-2.4, 6.0, -0.8), "hamlet_house_a": Vector3(1.4, 6.4, -1.0), "hamlet_house_b": Vector3(1.9, 6.1, -0.7)}
## [foot, width, height, heap in the cloudscape], the furthest first, because they are laid over each other in this order.
const BANKS := [
	# Between the ring of mountains and the ranges behind it.
	[Vector3(-1010, 150, -1990), 1250.0, 330.0, 2], [Vector3(820, 130, -2060), 1300.0, 300.0, 3], [Vector3(2080, 130, -700), 1250.0, 300.0, 0], [Vector3(-2130, 130, 520), 1300.0, 310.0, 1], [Vector3(300, 130, 2200), 1400.0, 300.0, 4],
	# A sea of cloud round the feet of the first.
	[Vector3(-600, 70, -1520), 1050.0, 230.0, 0], [Vector3(560, 60, -1500), 1000.0, 210.0, 1], [Vector3(1440, 70, -560), 1000.0, 220.0, 2], [Vector3(-1460, 70, -420), 980.0, 220.0, 3], [Vector3(1200, 60, 900), 1050.0, 210.0, 4],
	[Vector3(-1080, 70, 1010), 1050.0, 220.0, 0], [Vector3(-40, 40, -1180), 700.0, 130.0, 2], [Vector3(-900, 50, -860), 720.0, 140.0, 4], [Vector3(980, 50, -880), 760.0, 140.0, 3],
	# Under the near hills.
	[Vector3(-360, 30, -620), 420.0, 92.0, 0], [Vector3(-90, 58, -560), 360.0, 74.0, 1], [Vector3(210, 52, -600), 440.0, 96.0, 2], [Vector3(470, 40, -330), 380.0, 84.0, 3],
	[Vector3(-520, 34, -250), 400.0, 86.0, 4], [Vector3(520, 36, 120), 420.0, 84.0, 0], [Vector3(-480, 36, 260), 420.0, 90.0, 2], [Vector3(60, 40, 560), 460.0, 90.0, 3]]
## What hangs about a whale: [along it from nose to tail (-1 to 1), how far down, width, height, heap], in lengths of the whale.
const WISPS := [[-0.72, -0.10, 0.52, 0.13, 1], [0.05, -0.19, 0.74, 0.14, 4]]
const HEAPS := [Vector4(0.120, 0.300, 0.140, 0.335), Vector4(0.335, 0.300, 0.120, 0.300), Vector4(0.535, 0.455, 0.165, 0.265), Vector4(0.735, 0.275, 0.160, 0.355), Vector4(0.475, 0.655, 0.100, 0.175)]

const FLARE := 75.0  # m, how high the smoke of a flare stands

var _smoke := ShaderMaterial.new()
var _cloud := ShaderMaterial.new()
var _banks := MultiMesh.new()
var _wisps := 0
var _flare: MeshInstance3D
var _ember: MeshInstance3D
var _burning := 0.0
var _burns := false


func setup(world: WorldBuilder.World) -> void:
	_smoke.shader = load("res://assets/materials/smoke.gdshader")
	_cloud.shader = load("res://assets/materials/cloudbank.gdshader")
	_cloud.set_shader_parameter("cloudscape", load("res://assets/textures/cloudscape.png"))
	var strip := PlaneMesh.new()
	strip.orientation = PlaneMesh.FACE_Z
	strip.size = Vector2.ONE
	strip.subdivide_depth = 14
	var red := ShaderMaterial.new()
	red.shader = _smoke.shader
	for value: Array in [["tall", FLARE], ["wide", 1.7], ["own", 0.75], ["lit", Vector3(0.93, 0.45, 0.38)], ["shade", Vector3(0.55, 0.15, 0.20)]]:
		red.set_shader_parameter(value[0], value[1])
	_flare = _add(strip, red, Transform3D(Basis(Vector3.RIGHT, Vector3.DOWN, Vector3.BACK), Vector3.ZERO), AABB(Vector3(-50, -FLARE, -50), Vector3(100, FLARE, 100)), 0.0)
	_flare.visible = false
	var glow := ShaderMaterial.new()
	glow.shader = load("res://assets/materials/glow.gdshader")
	glow.set_shader_parameter("colour", Color(1.0, 0.30, 0.22))
	_ember = _add(QuadMesh.new(), glow, Transform3D.IDENTITY, AABB(Vector3(-20, -20, -20), Vector3(40, 40, 40)), 0.0)
	_ember.visible = false
	for model: String in STACKS:
		var house: Node3D = world.root.get_node_or_null(model)
		if house != null:
			_add(strip, _smoke, Transform3D(Basis(Vector3.RIGHT, Vector3.DOWN, Vector3.BACK), house.transform * STACKS[model]), AABB(Vector3(-14, -20, -14), Vector3(28, 40, 28)), 190.0)
	_banks.transform_format = MultiMesh.TRANSFORM_3D
	_banks.use_custom_data = true
	_banks.use_colors = true
	_banks.mesh = QuadMesh.new()
	_wisps = SkyWhale.POD.size() * WISPS.size()
	_banks.instance_count = _wisps + BANKS.size()
	for i in _wisps:
		_lay(i, Vector3.ZERO, Vector2.ONE, 0.0, 0.0)
		_banks.set_instance_custom_data(i, _cut(WISPS[i % WISPS.size()][4]))
	for i in BANKS.size():
		var b: Array = BANKS[i]
		_lay(_wisps + i, b[0], Vector2(b[1], b[2]), 1.0, 1.0)
		_banks.set_instance_custom_data(_wisps + i, _cut(b[3]))
	var all := MultiMeshInstance3D.new()
	all.multimesh = _banks
	all.material_override = _cloud
	all.custom_aabb = AABB(Vector3(-3000, -100, -3000), Vector3(6000, 1500, 6000))
	all.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(all)


## Somebody's flare still burns there: a red thread of smoke that the whole valley can see.
func signal_at(at: Vector3, burns: bool) -> void:
	_burns = burns
	if burns and _flare != null:
		_flare.position = at
		_ember.position = at + Vector3.UP * 0.15


func _cut(heap: int) -> Color:
	var h: Vector4 = HEAPS[heap]
	return Color(h.x, h.y, h.z, h.w)


func _lay(i: int, foot: Vector3, size: Vector2, drift: float, solid: float) -> void:
	_banks.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(size.x, size.y, 1)), foot))
	_banks.set_instance_color(i, Color(drift, solid, 0))


## The wisps go where the whales go, a little to this side of them.
func attend(whales: SkyWhale) -> void:
	var eye := get_viewport().get_camera_3d()
	if _wisps == 0 or eye == null:
		return
	for i in whales.bodies.size():
		var body := whales.bodies[i]
		var long: float = SkyWhale.LONG * body.scale.x
		var near := (eye.global_position - body.position).normalized() * long * 0.16
		for k in WISPS.size():
			var w: Array = WISPS[k]
			var at: Vector3 = body.position + body.basis.z.normalized() * long * 0.5 * w[0] + Vector3.UP * long * w[1] + near
			_lay(i * WISPS.size() + k, at, Vector2(w[2], w[3]) * long, 0.0, 0.85 * whales.fades[i])


func _add(mesh: Mesh, material: Material, at: Transform3D, room: AABB, end: float) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.transform = at
	node.custom_aabb = room
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = end
	add_child(node)
	return node


func update(wind: Vector3, mood: Dictionary, delta: float) -> void:
	if _flare == null:
		return  # nothing is drawn on this machine
	_burning = move_toward(_burning, 1.0 if _burns else 0.0, delta / 6.0)
	_flare.visible = _burning > 0.0
	_ember.visible = _burning > 0.0
	var eye := get_viewport().get_camera_3d()
	if _burning > 0.0 and eye != null:
		var red: ShaderMaterial = _flare.material_override
		red.set_shader_parameter("lean", Vector2(wind.x, wind.z) * 0.10)
		red.set_shader_parameter("tall", FLARE * maxf(_burning, 0.02))
		var flicker := 1.0 if Prefs.on("steady") else 0.85 + 0.15 * sin(Time.get_ticks_msec() * 0.013) * sin(Time.get_ticks_msec() * 0.0071)
		_ember.global_basis = eye.global_basis.scaled(Vector3.ONE * (1.6 + _ember.position.distance_to(eye.global_position) * 0.03))
		(_ember.material_override as ShaderMaterial).set_shader_parameter("strength", 0.9 * _burning * flicker)
	_smoke.set_shader_parameter("lean", Vector2(wind.x, wind.z) * 0.16)
	_smoke.set_shader_parameter("lit", _rgb(mood.cloud_lit.lerp(Color.WHITE, 0.3 * (1.0 - mood.night))))
	_smoke.set_shader_parameter("shade", _rgb(mood.ambient))
	_cloud.set_shader_parameter("lit", _rgb(mood.cloud_lit.lerp(Color(1.0, 0.97, 0.93), 0.4 * (1.0 - mood.night))))
	_cloud.set_shader_parameter("shade", _rgb(mood.cloud_shade.lerp(mood.body, 0.55)))
	_cloud.set_shader_parameter("amount", mood.heaps)
	_cloud.set_shader_parameter("veil", SkyWhale.hidden(mood))


static func _rgb(c: Color) -> Vector3:
	return Vector3(c.r, c.g, c.b)
