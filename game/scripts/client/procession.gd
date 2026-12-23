class_name Procession
extends Node3D
## Lines of figures far out in the wilds, all facing the lake. They are only ever seen standing still. Look away, and when
## you look back they are facing you, and a little nearer. They never arrive and they never do anything. Purely a sight.

const NEAR := 150.0
const STOP := 9.0  # they come no closer than this
const STRIDE := 1.3
const COUNT := 9

var _lines: Array[Dictionary] = []  # {pos, yaw, figures}


func rebuild(sites: Array[Dictionary]) -> void:
	for line in _lines:
		_clear(line)
	_lines.clear()
	for site in sites:
		if site.kind == "procession":
			_lines.append({"pos": site.pos, "yaw": site.yaw, "figures": []})


func _clear(line: Dictionary) -> void:
	for f: Dictionary in line.figures:
		f.node.queue_free()
	line.figures.clear()


func update(camera: Camera3D, watcher: Vector3) -> void:
	for line in _lines:
		var far: float = watcher.distance_to(line.pos)
		if far > NEAR + 30.0:
			_clear(line)
			continue
		if far < NEAR and line.figures.is_empty():
			_stand(line)
		for f: Dictionary in line.figures:
			var node: Avatar = f.node
			var seen := camera.is_position_in_frustum(node.position + Vector3.UP * 1.2) or camera.is_position_in_frustum(node.position)
			if seen:
				f.seen = true
			elif f.seen:
				f.seen = false
				var to := watcher - node.position
				to.y = 0.0
				if to.length() < 85.0:
					node.rotation.y = atan2(to.x, to.z)
					if to.length() > STOP + STRIDE:
						var at := _ground(node.position + to.normalized() * STRIDE)
						if at != Vector3.INF:
							node.position = at


func _stand(line: Dictionary) -> void:
	var back := Vector3(sin(line.yaw), 0, cos(line.yaw)) * -2.4
	for i in COUNT:
		var at := _ground(line.pos + back * i + Vector3(cos(line.yaw), 0, -sin(line.yaw)) * sin(i * 1.7) * 0.4)
		if at == Vector3.INF:
			continue
		var a := Avatar.create("sentinel" if i % 4 else "warden", false)
		a.wear(Creatures.hide_of())
		add_child(a)
		a.position = at
		a.rotation.y = line.yaw
		a.freeze.call_deferred(true)
		line.figures.append({"node": a, "seen": false})


func _ground(at: Vector3) -> Vector3:
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * 5.0, at + Vector3.DOWN * 8.0, Config.LAYER_WORLD))
	return hit.position if not hit.is_empty() else Vector3.INF
