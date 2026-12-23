class_name Effigies
extends Node3D
## Straw figures in old coats beside the paths, set out by somebody in the hamlet. They look away from the lodge.
## Whenever nobody is watching one it turns to whoever is nearest; it never leaves its pole and it never does anything. Purely a sight,
## seen by each player on their own, and no clue: Orm and the host know nothing of it.

const NEAR := 46.0
const VIEW := 170.0
const PATIENCE := 1.2  # seconds unseen before one dares

var turned := 0  # for tests
var _figures: Array[Dictionary] = []  # {node, unseen}


## `places`: [x, z, yaw, model] each, from the layout.
func rebuild(places: Array) -> void:
	for f in _figures:
		f.node.queue_free()
	_figures.clear()
	turned = 0
	for p: Array in places:
		var at := _ground(Vector3(p[0], 0.0, p[1]))
		var model := "res://assets/models/%s.glb" % p[3]
		if at == Vector3.INF or not ResourceLoader.exists(model):
			continue
		var node: Node3D = (load(model) as PackedScene).instantiate()
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			mesh.visibility_range_end = VIEW
		add_child(node)
		node.position = at
		node.rotation.y = p[2]
		_figures.append({"node": node, "unseen": 0.0})


func update(delta: float, camera: Camera3D, watcher: Vector3) -> void:
	for f in _figures:
		var node: Node3D = f.node
		var to := watcher - node.position
		to.y = 0.0
		if to.length() > NEAR:
			continue
		var watched := false
		for high: float in [0.1, 0.9, 1.8]:
			watched = watched or camera.is_position_in_frustum(node.position + Vector3.UP * high)
		f.unseen = 0.0 if watched else f.unseen + delta
		if f.unseen > PATIENCE and to.length() > 0.5:
			var yaw := atan2(to.x, to.z)
			if absf(angle_difference(node.rotation.y, yaw)) > 0.05:
				node.rotation.y = yaw
				turned += 1


func _ground(at: Vector3) -> Vector3:
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * 90.0, at + Vector3.DOWN * 20.0, Config.LAYER_WORLD))
	return hit.position if not hit.is_empty() else Vector3.INF
