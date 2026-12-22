class_name WorldBuilder
## Builds the valley from the public layout file. Server and client run the same code; only `visual` differs.

const LAYOUT := "res://public_content/world_metadata/valley_layout.json"
const MODELS := "res://assets/models/%s.glb"
const CELL := 40.0  # scatter is batched per cell so what is behind the camera or far away costs nothing
const RANGES := {"grass": 42.0, "shrub": 70.0, "berry": 70.0, "rock": 190.0, "snowbank": 150.0}  # metres; trees switch to LODs instead
const TREE_NEAR := 62.0


class World:
	var root: Node3D
	var spawns: Array[Transform3D] = []
	var landmarks := {}
	var bounds := 200.0
	var spots := {}
	var enemies: Array = []
	var wildlife := {}
	var seals := {}  # key -> {pos, yaw, node}
	var perches: Array = []
	var memories := {}
	var secrets: Array = []
	var paths := {}  # manta, walker, serpent
	var moth_trails := {}
	var near_nodes: Array[MultiMeshInstance3D] = []
	var far_nodes: Array[MeshInstance3D] = []
	var grass_nodes: Array[MultiMeshInstance3D] = []


## Returns null when the layout is missing or from another version; nothing can run without a valley.
static func build(parent: Node, visual: bool) -> World:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT))
	if not parsed is Dictionary or not int(parsed.get("version", 0)) in [2, 3]:
		push_error("no usable world layout at %s" % LAYOUT)
		return null
	var layout: Dictionary = parsed
	var world := World.new()
	world.root = Node3D.new()
	world.root.name = "World"
	parent.add_child(world.root)
	world.bounds = layout.bounds
	for s: Array in layout.spawns:
		world.spawns.append(Transform3D(Basis(Vector3.UP, s[3]), Vector3(s[0], s[1], s[2])))
	for key: String in layout.landmarks:
		var p: Array = layout.landmarks[key]
		world.landmarks[key] = Vector3(p[0], p[1], p[2])

	world.spots = layout.spots
	world.enemies = layout.enemies
	world.wildlife = layout.wildlife
	world.perches = layout.get("perches", [])
	world.memories = layout.get("memories", {})
	world.secrets = layout.get("secrets", [])
	world.moth_trails = layout.get("moth_trails", {})
	for key: String in ["manta", "walker", "serpent"]:
		world.paths[key] = points(layout.get(key + "_path", []))
	var updrafts: Array[Array] = []
	for u: Array in layout.updrafts:
		updrafts.append([Vector3(u[0], u[1], u[2]), float(u[3]), float(u[4])])
	PlayerMotor.updrafts = updrafts

	_place(world.root, "terrain", Transform3D.IDENTITY, visual)
	_place(world.root, "ice", Transform3D.IDENTITY, visual)
	if visual:
		_place(world.root, "outer", Transform3D.IDENTITY, visual)
		_place(world.root, "backdrop", Transform3D.IDENTITY, visual)
	for item: Dictionary in layout.static:
		var basis := Basis(Vector3.UP, item.yaw).scaled(Vector3.ONE * float(item.scale))
		_place(world.root, item.model, Transform3D(basis, Vector3(item.pos[0], item.pos[1], item.pos[2])), visual)

	var colliders := StaticBody3D.new()
	colliders.name = "ScatterColliders"
	colliders.collision_layer = Config.LAYER_WORLD
	colliders.collision_mask = 0
	world.root.add_child(colliders)
	var far := {}
	for model: String in layout.scatter:
		var entry: Dictionary = layout.scatter[model]
		if entry.collider != null:
			_scatter_colliders(colliders, entry)
		if visual:
			_scatter_visuals(world, model, entry.items, far)
	for key: Vector2i in far:
		var node := MeshInstance3D.new()
		node.name = "far_%d_%d" % [key.x, key.y]
		node.mesh = far[key].commit()
		node.material_override = load("res://assets/materials/paint.tres")
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		world.root.add_child(node)
		world.far_nodes.append(node)
	for key: String in layout.get("seals", {}):
		var at: Array = layout.seals[key]
		var door := _place(world.root, "seal_door", Transform3D(Basis(Vector3.UP, at[3]), Vector3(at[0], at[1], at[2])), visual)
		door.name = "seal_" + key
		world.seals[key] = {"pos": Vector3(at[0], at[1], at[2]), "yaw": float(at[3]), "node": door, "open": 0.0}
	set_detail(world, 1.0)
	return world


static func points(list: Array) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for p: Array in list:
		out.append(Vector3(p[0], p[1], p[2]))
	return out


## Swings the two leaves of an ancient door; 1 is fully open. The colliders hang on the leaves, so they go along.
static func set_seal(world: World, key: String, amount: float) -> void:
	var seal: Dictionary = world.seals[key]
	seal.open = amount
	for side: Array in [["Left", 1.0], ["Right", -1.0]]:
		var leaf := (seal.node as Node3D).find_child(side[0], true, false) as Node3D
		if leaf != null:
			leaf.rotation.y = side[1] * 1.9 * smoothstep(0.0, 1.0, amount)


## The crystal wall of Ice Bloom: solid for people, Still Ones and lances alike, low enough at the sides to be climbed.
static func bloom_body(at: Vector3, yaw: float) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.collision_layer = Config.LAYER_WORLD
	body.collision_mask = 0
	for part: Array in [[0.0, 2.2, 1.5], [-1.5, 1.6, 1.6], [1.5, 1.7, 1.6], [-2.4, 0.8, 0.9], [2.4, 0.9, 0.9]]:
		var shape := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(part[2], part[1] + 0.6, 0.9)
		shape.shape = box
		shape.position = Vector3(part[0], part[1] * 0.5 - 0.3, 0.0)
		body.add_child(shape)
	body.position = at
	body.rotation.y = yaw
	return body


## Close enough to touch, and nothing solid in between: a clue on a desk can't be read through the wall.
## Both sides use this, so a prompt never appears for something the server would refuse.
static func can_reach(space: PhysicsDirectSpaceState3D, feet: Vector3, at: Vector3, distance: float) -> bool:
	if feet.distance_to(at) > distance:
		return false
	var goal := at + Vector3.UP * 0.35
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(feet + Vector3.UP * 1.4, goal, Config.LAYER_WORLD))
	return hit.is_empty() or hit.position.distance_to(goal) < 0.7


## Moves the near/far switch and the grass distance; called by the quality governor.
static func set_detail(world: World, amount: float) -> void:
	for node in world.near_nodes:
		node.visibility_range_end = TREE_NEAR * amount
	for node in world.far_nodes:
		node.visibility_range_begin = TREE_NEAR * amount
	for node in world.grass_nodes:
		node.visibility_range_end = RANGES.grass * amount


static func _place(root: Node3D, model: String, at: Transform3D, visual: bool) -> Node3D:
	var node: Node3D = (load(MODELS % model) as PackedScene).instantiate()
	node.transform = at
	node.name = model
	root.add_child(node)
	for body: StaticBody3D in node.find_children("*", "StaticBody3D", true, false):
		body.collision_layer = Config.LAYER_WORLD
		body.collision_mask = 0
		if String(body.name).begins_with("Ice") or String(body.get_parent().name).begins_with("Ice"):
			body.add_to_group(&"ice")
	if not visual:
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			mesh.mesh = null
	else:
		paint(node, model)
	if visual and model in ["backdrop", "outer", "ice"]:
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


## The GLBs carry vertex colour only; the game decides which painted material each one gets.
static func paint(node: Node, model: String) -> void:
	var which := "paint"
	for rule: Array in [["terrain", "snow_terrain"], ["ice", "ice"], ["spruce", "spruce"], ["birch", "birch"], ["grass", "grass"], ["shrub", "grass"],
			["berry", "grass"], ["outer", "snow_terrain"], ["backdrop", "backdrop"]]:
		if model.begins_with(rule[0]):
			which = rule[1]
			break
	var path := "res://assets/materials/%s.tres" % which
	if ResourceLoader.exists(path):
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			var name_ := String(mesh.name)
			mesh.material_override = load("res://assets/materials/ice.tres" if name_.begins_with("Ice") else ("res://assets/materials/paint.tres" if name_ == "Tracks" else path))


static func _item_transform(i: Array) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, i[3]).scaled(Vector3.ONE * float(i[4])), Vector3(i[0], i[1], i[2]))


static func _scatter_colliders(body: StaticBody3D, entry: Dictionary) -> void:
	var c: Dictionary = entry.collider
	for i: Array in entry.items:
		var scale: float = i[4]
		var node := CollisionShape3D.new()
		var height: float
		if c.shape == "box":
			var box := BoxShape3D.new()
			box.size = Vector3(c.size[0], c.size[1], c.size[2]) * scale
			height = box.size.y
			node.shape = box
		else:
			var cylinder := CylinderShape3D.new()
			cylinder.radius = c.r * scale
			cylinder.height = c.h * scale
			height = cylinder.height
			node.shape = cylinder
		node.position = Vector3(i[0], i[1] + height * 0.5, i[2])
		node.rotation.y = i[3]
		body.add_child(node)


static func _scatter_visuals(world: World, model: String, items: Array, far: Dictionary) -> void:
	if items.is_empty():
		return
	var source := _first_mesh(model)
	var tree := ResourceLoader.exists(MODELS % (model + "_lod"))
	var far_mesh: Mesh = null
	if tree:
		var lod := _first_mesh(model + "_lod")
		far_mesh = lod.mesh
		lod.free()
	var reach := 0.0
	for prefix: String in RANGES:
		if model.begins_with(prefix):
			reach = RANGES[prefix]
	var cells := {}
	for i: Array in items:
		var key := Vector2i(floori(i[0] / CELL), floori(i[2] / CELL))
		cells.get_or_add(key, []).append(_item_transform(i))
	for key: Vector2i in cells:
		# The node sits at the cell's centre so visibility ranges measure from there.
		var middle := Vector3.ZERO
		for t: Transform3D in cells[key]:
			middle += t.origin
		middle /= cells[key].size()
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.mesh = source.mesh
		multi.instance_count = cells[key].size()
		for n in multi.instance_count:
			var t: Transform3D = cells[key][n]
			multi.set_instance_transform(n, Transform3D(t.basis, t.origin - middle))
			if tree:
				if not far.has(key):
					far[key] = SurfaceTool.new()
				(far[key] as SurfaceTool).append_from(far_mesh, 0, t)
		var node := MultiMeshInstance3D.new()
		node.name = "%s_%d_%d" % [model, key.x, key.y]
		node.multimesh = multi
		node.position = middle
		node.material_override = source.material_override
		if tree:
			world.near_nodes.append(node)
		elif reach > 0.0:
			node.visibility_range_end = reach
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if model.begins_with("rock") else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if model.begins_with("grass"):
				world.grass_nodes.append(node)
		world.root.add_child(node)
	source.free()


static func _first_mesh(model: String) -> MeshInstance3D:
	var scene: Node = (load(MODELS % model) as PackedScene).instantiate()
	paint(scene, model)
	var found: MeshInstance3D = scene.find_children("*", "MeshInstance3D", true, false)[0]
	found.owner = null
	found.get_parent().remove_child(found)
	scene.free()
	return found
