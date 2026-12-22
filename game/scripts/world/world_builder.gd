class_name WorldBuilder
## Builds the valley from the public layout file. Server and client run the same code; only `visual` differs.

const LAYOUT := "res://public_content/world_metadata/valley_layout.json"
const MODELS := "res://assets/models/%s.glb"
const CELL := 50.0  # scatter is batched per cell so whole quadrants can be frustum-culled


class World:
	var root: Node3D
	var spawns: Array[Transform3D] = []
	var landmarks := {}
	var bounds := 200.0
	var spots := {}
	var enemies: Array = []
	var wildlife := {}
	var trees: Array[MultiMeshInstance3D] = []


static func build(parent: Node, visual: bool) -> World:
	var layout: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT))
	assert(int(layout.version) == 2)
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
	for model: String in layout.scatter:
		var entry: Dictionary = layout.scatter[model]
		if entry.collider != null:
			_scatter_colliders(colliders, entry)
		if visual:
			_scatter_visuals(world.root, model, entry.items)
	return world


static func _place(root: Node3D, model: String, at: Transform3D, visual: bool) -> void:
	var node: Node3D = (load(MODELS % model) as PackedScene).instantiate()
	node.transform = at
	root.add_child(node)
	for body: StaticBody3D in node.find_children("*", "StaticBody3D", true, false):
		body.collision_layer = Config.LAYER_WORLD
		body.collision_mask = 0
		if String(body.name).begins_with("Ice") or String(body.get_parent().name).begins_with("Ice"):
			body.add_to_group(&"ice")
	if not visual:
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			mesh.mesh = null
	elif model in ["backdrop", "outer", "ice"]:
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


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


static func _scatter_visuals(root: Node3D, model: String, items: Array) -> void:
	if items.is_empty():
		return
	var scene: Node = (load(MODELS % model) as PackedScene).instantiate()
	var source: MeshInstance3D = scene.find_children("*", "MeshInstance3D", true, false)[0]
	var small := model.begins_with("grass")
	var cells := {}
	for i: Array in items:
		var key := Vector2i(floori(i[0] / CELL), floori(i[2] / CELL))
		cells.get_or_add(key, []).append(_item_transform(i))
	for key: Vector2i in cells:
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.mesh = source.mesh
		multi.instance_count = cells[key].size()
		for n in multi.instance_count:
			multi.set_instance_transform(n, cells[key][n])
		var node := MultiMeshInstance3D.new()
		node.name = "%s_%d_%d" % [model, key.x, key.y]
		node.multimesh = multi
		node.material_override = source.material_override
		if small:
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(node)
	scene.free()
