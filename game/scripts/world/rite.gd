class_name Rite
## The place on the lake where the First stands, and the five bell stones round it. Both sides build it from this.

const STONES := 5
const OUT := 26.0
const TALL := 3.0
const MODEL := "places/bell_stone"
const SIZE := 0.9


static func middle(world: WorldBuilder.World) -> Vector3:
	return world.landmarks.get("lake", Vector3.ZERO)


static func stone_at(world: WorldBuilder.World, i: int) -> Vector3:
	var a := i * TAU / STONES + 0.45
	return middle(world) + Vector3(sin(a), 0, cos(a)) * OUT


static func target(i: int) -> String:
	return "stone_%d" % i


## The stones, for good. Returns what is seen of them, one node for each, or nothing on the server.
static func build(world: WorldBuilder.World, visual: bool) -> Array[Node3D]:
	var out: Array[Node3D] = []
	var body := StaticBody3D.new()
	body.name = "BellStones"
	body.collision_layer = Config.LAYER_WORLD
	body.collision_mask = 0
	world.root.add_child(body)
	for i in STONES:
		var at := stone_at(world, i)
		var turn := atan2(middle(world).x - at.x, middle(world).z - at.z)  # each faces the one in the middle
		var shape := CollisionShape3D.new()
		var post := CylinderShape3D.new()
		post.radius = 0.8 * SIZE
		post.height = TALL + 0.6
		shape.shape = post
		shape.position = at + Vector3.UP * (TALL * 0.5 - 0.3)
		body.add_child(shape)
		if visual:
			var node: Node3D = (load(WorldBuilder.MODELS % MODEL) as PackedScene).instantiate()
			WorldBuilder.paint(node, "bell_stone")
			for solid in node.find_children("*", "StaticBody3D", true, false):
				solid.free()
			node.transform = Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * SIZE), at + Vector3.DOWN * 0.08)
			world.root.add_child(node)
			out.append(node)
	return out
