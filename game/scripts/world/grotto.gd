class_name Grotto
## The Serpent's Sanctuary: a cave far below the valley, reached through the sanctuary's sealed door. Host and guests build the same one.

const LAYOUT := "res://assets/models/places/serpents_sanctuary.layout.json"
const AT := Vector3(-119.0, -400.0, -112.0)
const BOWLS := ["bowl_1", "bowl_2", "bowl_3"]
const HOLLOW := Vector3(0.0, 3.9, -21.35)  # what the door has been keeping
const WAY_UP := Vector3(-4.6, 3.95, 25.6)
const OPENING := 5.0  # seconds the door takes

static var _data := {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT))
	return _data


static func below(at: Vector3) -> bool:
	return at.y < AT.y + 150.0


static func point(a: Array) -> Vector3:
	return AT + Vector3(a[0], a[1], a[2])


## Where somebody arrives; each seat a step beside the last.
static func arrival(seat: int) -> Vector3:
	return point(data().start) + Vector3(seat * 1.1 - 1.6, 0.1, -2.6 - absf(seat - 1.5) * 0.4)


## In the room behind the seal, two steps past the door.
static func way_down(world: WorldBuilder.World) -> Vector3:
	var seal: Dictionary = world.seals.sanctuary
	return seal.pos - Vector3(sin(seal.yaw), 0, cos(seal.yaw)) * 2.4


static func spots(world: WorldBuilder.World) -> Dictionary:
	var out := {"way_up": AT + WAY_UP, "hollow": AT + HOLLOW}
	if world.seals.has("sanctuary"):
		out["way_down"] = way_down(world)
	for i in BOWLS.size():
		out[BOWLS[i]] = point(data().stands[i])
	return out


static func build(parent: Node, visual: bool) -> Node3D:
	var root := Node3D.new()
	root.name = "Grotto"
	root.position = AT
	parent.add_child(root)
	WorldBuilder._place(root, "places/serpents_sanctuary", Transform3D.IDENTITY, visual).name = "Cave"
	WorldBuilder._place(root, "places/serpent_asleep", Transform3D.IDENTITY, visual).name = "Serpent"
	root.add_child(_frozen_pool())
	return root


## The pool is ice underfoot. Its outline is the one it was modelled with.
static func _frozen_pool() -> StaticBody3D:
	var body := StaticBody3D.new()
	body.collision_layer = Config.LAYER_WORLD
	body.collision_mask = 0
	body.add_to_group(&"ice")
	var points := PackedVector3Array()
	for i in 24:
		var t := TAU * i / 24.0
		for y: float in [0.01, -0.3]:
			points.append(Vector3(3.0 + cos(t) * 12.5 * 0.97, y, sin(t) * 10.0 * 0.97))
	var hull := ConvexPolygonShape3D.new()
	hull.points = points
	var shape := CollisionShape3D.new()
	shape.shape = hull
	body.add_child(shape)
	return body


static func set_door(root: Node3D, amount: float) -> void:
	for side: Array in [["DoorLeft", 1.0], ["DoorRight", -1.0]]:
		var leaf := root.find_child(side[0], true, false) as Node3D
		if leaf != null:
			leaf.rotation.y = side[1] * 1.18 * smoothstep(0.0, 1.0, amount)
