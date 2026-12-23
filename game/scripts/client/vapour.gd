class_name Vapour
extends Node3D
## Smoke over the roofs where somebody keeps a fire, and banks of cloud under the peaks. Drawn only; nothing collides with it.

const STACKS := {"lodge": Vector3(-3.4, 8.0, -0.9), "cabin": Vector3(2.1, 6.9, -1.3), "storage_office": Vector3(-2.4, 6.0, -0.8), "hamlet_house_a": Vector3(1.4, 6.4, -1.0), "hamlet_house_b": Vector3(1.9, 6.1, -0.7)}
## [foot, width, height, heap in the cloudscape]
const BANKS := [[Vector3(-360, 30, -620), 420.0, 92.0, 0], [Vector3(-90, 58, -560), 360.0, 74.0, 1], [Vector3(210, 52, -600), 440.0, 96.0, 2], [Vector3(470, 40, -330), 380.0, 84.0, 3],
	[Vector3(-520, 34, -250), 400.0, 86.0, 4], [Vector3(520, 36, 120), 420.0, 84.0, 0], [Vector3(-480, 36, 260), 420.0, 90.0, 2], [Vector3(60, 40, 560), 460.0, 90.0, 3]]
const HEAPS := [Vector4(0.120, 0.300, 0.140, 0.335), Vector4(0.335, 0.300, 0.120, 0.300), Vector4(0.535, 0.455, 0.165, 0.265), Vector4(0.735, 0.275, 0.160, 0.355), Vector4(0.475, 0.655, 0.100, 0.175)]

var _smoke := ShaderMaterial.new()
var _cloud := ShaderMaterial.new()


func setup(world: WorldBuilder.World) -> void:
	_smoke.shader = load("res://assets/materials/smoke.gdshader")
	_cloud.shader = load("res://assets/materials/cloudbank.gdshader")
	_cloud.set_shader_parameter("cloudscape", load("res://assets/textures/cloudscape.png"))
	var strip := PlaneMesh.new()
	strip.orientation = PlaneMesh.FACE_Z
	strip.size = Vector2.ONE
	strip.subdivide_depth = 14
	for model: String in STACKS:
		var house: Node3D = world.root.get_node_or_null(model)
		if house != null:
			_add(strip, _smoke, Transform3D(Basis(Vector3.RIGHT, Vector3.DOWN, Vector3.BACK), house.transform * STACKS[model]), AABB(Vector3(-14, -20, -14), Vector3(28, 40, 28)), 190.0)
	for b: Array in BANKS:
		var bank := _add(QuadMesh.new(), _cloud, Transform3D(Basis.from_scale(Vector3(b[1], b[2], 1)), b[0]), AABB(Vector3(-0.7, -0.1, -300), Vector3(1.4, 1.2, 600)), 0.0)
		bank.set_instance_shader_parameter("cut", HEAPS[b[3]])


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


func update(wind: Vector3, mood: Dictionary) -> void:
	_smoke.set_shader_parameter("lean", Vector2(wind.x, wind.z) * 0.16)
	_smoke.set_shader_parameter("lit", _rgb(mood.cloud_lit.lerp(Color.WHITE, 0.3 * (1.0 - mood.night))))
	_smoke.set_shader_parameter("shade", _rgb(mood.ambient))
	_cloud.set_shader_parameter("lit", _rgb(mood.cloud_lit.lerp(Color(1.0, 0.97, 0.93), 0.4 * (1.0 - mood.night))))
	_cloud.set_shader_parameter("shade", _rgb(mood.cloud_shade.lerp(mood.body, 0.55)))
	_cloud.set_shader_parameter("amount", mood.heaps)


static func _rgb(c: Color) -> Vector3:
	return Vector3(c.r, c.g, c.b)
