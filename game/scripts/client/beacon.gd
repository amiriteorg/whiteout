class_name Beacon
extends Node3D
## Orm's lamp. The staff is in his hand; the light it throws and the glow around it hang here, so they are seen long before he is.

const NEAR := 34.0  # the light itself only matters this close

var staff: Node3D
var _flame: Node3D
var _light := OmniLight3D.new()
var _glow := MeshInstance3D.new()
var _paint := ShaderMaterial.new()
var _lit := 0.0
var _clock := 0.0


func _init(bearer: Avatar) -> void:
	var hand := BoneAttachment3D.new()
	bearer.skeleton.add_child(hand)
	hand.bone_name = "hand_socket_r"
	staff = (load(Avatar.RIG % "lamp_staff") as PackedScene).instantiate()
	hand.add_child(staff)
	for mesh: MeshInstance3D in staff.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = Avatar._material
	_flame = staff.find_child("Flame", true, false) as Node3D
	_light.light_color = Color(1.0, 0.66, 0.28)
	_light.omni_range = 8.0
	_light.omni_attenuation = 0.7
	_light.light_specular = 0.0
	add_child(_light)
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	_glow.mesh = quad
	_paint.shader = load("res://assets/materials/glow.gdshader")
	_paint.set_shader_parameter("colour", Color(1.0, 0.62, 0.22))
	_glow.material_override = _paint
	_glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_glow)


func update(delta: float, bearer: Avatar, here: bool, camera: Camera3D) -> void:
	_clock += delta
	_lit = move_toward(_lit, 1.0 if here else 0.0, delta * 1.4)
	visible = _lit > 0.0
	if not visible:
		return
	var far := bearer.position.distance_to(camera.global_position)
	position = _flame.global_position if _flame != null and bearer.visible else bearer.position + Vector3.UP * 2.0
	var breath := 1.0 if Prefs.on("steady") else 1.0 + 0.07 * sin(_clock * 5.3) + 0.05 * sin(_clock * 8.9)
	_light.visible = far < NEAR
	_light.light_energy = 0.5 * _lit * breath * clampf((NEAR - far) / 8.0, 0.0, 1.0)
	# Grows with the distance, so it stays a point of light and doesn't shrink to nothing.
	_glow.global_basis = camera.global_basis.scaled(Vector3.ONE * (1.3 + far * 0.028) * breath)
	_paint.set_shader_parameter("strength", _lit * lerpf(0.42, 0.95, clampf(far / 60.0, 0.0, 1.0)))
