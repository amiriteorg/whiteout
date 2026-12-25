class_name Lamps
## Every window, lantern and fire that glows in the valley also lights what is around it. The places come from the models themselves:
## wherever painted geometry is marked as glowing (COLOR.a), a light goes in front of it.

const MERGE := 3.4  # glowing faces closer than this share a light
const COLOUR := Color(1.0, 0.75, 0.12)
const ROOM_COLOUR := Color(1.0, 0.62, 0.3)
## Rooms with a ceiling (tools/art/structures.py): [half its width, half its depth, height of the ceiling, the lamps hung from it, how far to the
## side the middle of its door is]. Every door is in the +z wall.
## In them it is lamplight at any time of day.
const ROOMS := {
	"cabin": [3.3, 2.9, 3.4, [Vector3(-0.6, 2.3, 0)], -1.45], "storage_office": [4.0, 2.8, 3.4, [Vector3(0.6, 2.3, -0.2)], 0.5],
	"relay_station": [6.6, 3.7, 3.8, [Vector3(-2.0, 2.6, -0.8), Vector3(2.4, 2.6, -0.8)], 0.0],
	"observatory": [4.4, 4.3, 4.4, [Vector3(-1.6, 2.7, 0.8), Vector3(1.8, 2.7, 0.4)], 0.0],
}

## Where something burns that is more than a lit pane (Hearths draws it): [its foot, what it is, its size]. A fourth: how far round it and how high
## the stiff flame goes that the model was built with.
const FLAMES := {
	"firepit": [Vector3(0, 0.12, 0), "fire", 0.85], "lodge": [Vector3(-5.0, 0.12, 7.9), "fire", 1.0, Vector2(0.6, 1.3)],
	"pass_gate": [Vector3(4.6, 11.25, 0), "fire", 1.5, Vector2(0.6, 1.7)], "lantern": [Vector3(0.38, 1.40, 0), "lantern", 1.0],
}


## Whether `eye` is in one of the rooms, given as [where the model stands, the room].
static func indoors(rooms: Array[Array], eye: Vector3) -> bool:
	for r: Array in rooms:
		if _in(r, eye):
			return true
	return false


static func _in(r: Array, eye: Vector3) -> bool:
	var here: Vector3 = (r[0] as Transform3D).affine_inverse() * eye
	return absf(here.x) < r[1][0] and absf(here.z) < r[1][1] and here.y > -0.5 and here.y < r[1][2]


## The door that has to be gone through first to get from `eye` to `goal`, or INF: just beyond its threshold, on the side they are going to.
static func door(rooms: Array[Array], eye: Vector3, goal: Vector3) -> Vector3:
	var next := Vector3.INF
	for r: Array in rooms:
		var here := _in(r, eye)
		if here != _in(r, goal):
			next = (r[0] as Transform3D) * Vector3(r[1][4], 0.0, r[1][1] + (1.2 if here else -0.4))
			if here:
				return next  # out of this one before into the other
	return next


## Adds the lights for one placed model. `at`: where it stands.
static func add(root: Node3D, model: String, node: Node3D, at: Transform3D, into: Array[OmniLight3D]) -> void:
	for hung: Vector3 in ROOMS[model][3] if ROOMS.has(model) else []:
		var lamp := OmniLight3D.new()
		lamp.position = at * hung
		lamp.light_color = ROOM_COLOUR
		lamp.omni_range = 9.0
		lamp.omni_attenuation = 1.1
		lamp.light_specular = 0.0
		lamp.set_meta(&"flicker", false)
		lamp.set_meta(&"room", true)
		lamp.visible = false
		root.add_child(lamp)
		into.append(lamp)
	var hearth: OmniLight3D = null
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
		if FLAMES.has(model):
			var foot: Vector3 = at * FLAMES[model][0]
			if hearth == null or lamp.position.distance_to(foot) < hearth.position.distance_to(foot):
				hearth = lamp
	if hearth != null:
		var flame: Array = FLAMES[model]
		hearth.set_meta(&"flame", [Transform3D(at.basis.scaled_local(Vector3.ONE * flame[2]), at * flame[0]), flame[1]])
		hearth.set_meta(&"flicker", true)


static var _known := {}


## [middle, which way it faces, how much of it there is] of each glowing patch, in the model's own space.
static func _spots(model: String, node: Node3D) -> Array:
	if _known.has(model):
		return _known[model]
	var out := []
	if model == "firepit":  # it was modelled cold
		out.append([Vector3.UP * 0.35, Vector3.UP, 0.8, 1.0])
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
