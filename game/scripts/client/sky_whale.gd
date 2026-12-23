class_name SkyWhale
extends Node3D
## The cloud whale: scenery with a heartbeat. It swims a slow round above the valley, at the same place for everybody because it follows the host's clock.

const MODEL := "res://assets/models/creatures/cloud_whale.glb"
const SIZE := 2.6
const ROUND := 560.0  # seconds for one lap
const CENTRE := Vector3(0, 285, -230)
const REACH := Vector2(620, 420)

var _anim: AnimationPlayer


func _ready() -> void:
	if not ResourceLoader.exists(MODEL):
		return
	var node: Node3D = (load(MODEL) as PackedScene).instantiate()
	node.scale = Vector3.ONE * SIZE
	add_child(node)
	var skin: ShaderMaterial = load("res://assets/materials/character.tres").duplicate()
	skin.next_pass = null  # always too far off for a line
	skin.set_shader_parameter("facets", 0.6)
	skin.set_shader_parameter("rim", 0.9)
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = skin
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_anim = node.find_children("*", "AnimationPlayer", true, false)[0]
	_anim.get_animation("swim").loop_mode = Animation.LOOP_LINEAR
	_anim.play("swim", -1, 0.55)


func update(seconds: float) -> void:
	if _anim == null:
		return
	position = _at(seconds)
	var ahead := _at(seconds + 4.0) - position
	rotation = Vector3(-asin(ahead.normalized().y), atan2(ahead.x, ahead.z), 0.16)  # it leans into its round


func _at(seconds: float) -> Vector3:
	var a := seconds / ROUND * TAU - 1.75  # a session opens with it passing in front of the great peak
	return CENTRE + Vector3(cos(a) * REACH.x, 34.0 * sin(a * 3.0), sin(a) * REACH.y)
