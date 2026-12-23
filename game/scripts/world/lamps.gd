class_name Lamps
## Every window, lantern and fire that glows in the valley also lights what is around it. The places come from the models themselves:
## wherever painted geometry is marked as glowing (COLOR.a), a light goes in front of it.

const MERGE := 3.4  # glowing faces closer than this share a light
const COLOUR := Color(1.0, 0.62, 0.28)


## Adds the lights for one placed model. `at`: where it stands.
static func add(root: Node3D, model: String, node: Node3D, at: Transform3D, into: Array[OmniLight3D]) -> void:
	for spot: Array in _spots(model, node):
		var lamp := OmniLight3D.new()
		var way: Vector3 = (at.basis * spot[1]).normalized()
		lamp.position = at * spot[0] + way * 0.55
		lamp.light_color = COLOUR
		lamp.omni_range = clampf(4.5 + spot[2] * 5.0, 5.0, 10.0)
		lamp.omni_attenuation = 1.3
		lamp.light_specular = 0.0
		lamp.shadow_enabled = false
		lamp.distance_fade_enabled = true
		lamp.distance_fade_begin = 70.0
		lamp.distance_fade_length = 25.0
		lamp.set_meta(&"flicker", model in ["firepit", "lantern"])
		lamp.visible = false
		root.add_child(lamp)
		into.append(lamp)


static var _known := {}


## [middle, which way it faces, how much of it there is] of each glowing patch, in the model's own space.
static func _spots(model: String, node: Node3D) -> Array:
	if _known.has(model):
		return _known[model]
	var out := []
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if mesh.mesh == null:
			continue
		var local := mesh.transform
		var up := mesh.get_parent()
		while up != node and up is Node3D:
			local = (up as Node3D).transform * local
			up = up.get_parent()
		for surface in mesh.mesh.get_surface_count():
			var arrays := mesh.mesh.surface_get_arrays(surface)
			if arrays[Mesh.ARRAY_COLOR] == null or arrays[Mesh.ARRAY_NORMAL] == null:
				continue
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
			var colours: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
			for i in points.size():
				if colours[i].a > 0.5 or colours[i].r < colours[i].b:  # only what is warm
					continue
				var at := local * points[i]
				var home: Array = []
				for spot: Array in out:
					if (spot[0] / spot[3] as Vector3).distance_to(at) < MERGE:
						home = spot
						break
				if home.is_empty():
					home = [Vector3.ZERO, Vector3.ZERO, 0.0, 0.0]
					out.append(home)
				home[0] += at
				home[1] += local.basis * normals[i]
				home[3] += 1.0
	for spot: Array in out:
		spot[0] /= spot[3]
		spot[1] = (spot[1] as Vector3).normalized() if (spot[1] as Vector3).length() > spot[3] * 0.15 else Vector3.UP * 0.3
		spot[2] = clampf(spot[3] / 60.0, 0.0, 1.0)
	_known[model] = out
	return out
