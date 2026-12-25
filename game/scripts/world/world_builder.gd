class_name WorldBuilder
## Builds the valley from the public layout file. Server and client run the same code; only `visual` differs.

## Clefts between rock, wall and ground that held whoever ran into them. Each is filled with a post, see _plug(), and a boulder is drawn round it.
const PINCHES: Array[Vector3] = [
	Vector3(118.02, 3.23, 101.18), Vector3(-86.26, 4.6, 34.08), Vector3(174.4, 9.8, 161.7), Vector3(-164.6, 50.2, -191.8),
	Vector3(-65.59, 29.3, -115.11), Vector3(74.78, 31.08, -110.66), Vector3(-83.6, 40.2, -143.85), Vector3(103.94, 2.08, -15.47),
	Vector3(104.6, 2.21, -16.11), Vector3(-73.76, 40.23, -147.6), Vector3(131.28, 3.66, 100.92),
	Vector3(87.54, 40.07, -145.6), Vector3(19.86, 0.5, 57.7),
	Vector3(-76.68, 4.56, 39.41), Vector3(64.75, 10.46, 113.66), Vector3(11.11, 14.09, 121.24), Vector3(135.8, 19.41, -101.65),
	Vector3(-146.16, 21.4, -53.94), Vector3(1.94, 12.06, -160.08), Vector3(2.88, 11.73, -160.4), Vector3(171.1, 29.2, -141.2),
	Vector3(-85.8, 3.4, -18.4), Vector3(-92.33, 6.05, 37.54), Vector3(-97.15, 7.71, 35.82), Vector3(30.17, 12.44, 120.61),
	Vector3(-127.75, 3.9, -82.22), Vector3(-65.59, 21.8, -110.08), Vector3(114.65, 5.21, -51.76), Vector3(-95.04, 10.03, -19.33),
	Vector3(-95.85, 10.27, -18.39), Vector3(-148.85, 51.5, 190.1), Vector3(-84.04, 11.99, 109.04),
	Vector3(-86.09, 3.5, -17.59), Vector3(-92.79, 6.38, 36.81), Vector3(-98.02, 7.78, 35.91), Vector3(16.4, 15.56, 140.9),
	Vector3(140.33, 15.73, -94.37), Vector3(98.7, 37.49, -124.32), Vector3(142.36, 7.03, -50.76), Vector3(-309.62, 11.01, -47.17),
	Vector3(78.35, 47.3, -181.75), Vector3(-376.9, 58.4, 87.7), Vector3(-353.25, 68.59, 357.26), Vector3(181.9, 28.5, -111.4),
	Vector3(78.25, 50.3, -181.4), Vector3(-377.2, 61.3, 88.05), Vector3(-353.23, 71.6, 357.45),  # the same three clefts, further up
]
## Bent, leaning and broken things, that no box fits: what is drawn is what one bumps into. Each is a single mesh of at most 3300 triangles.
## The far fall keeps its boxes as well: they fill the pockets between its icicles, where somebody would be caught.
const AS_DRAWN := ["bones", "wreck", "old_tree", "steeple", "giants", "glacier_front"]
## Decks and porches of bare planks (tools/art/structures.py), as boxes round what stands on them. Rooms are in Lamps.ROOMS.
const BOARDS := {
	"lodge": [AABB(Vector3(-4.8, 0.1, 3.3), Vector3(9.6, 0.9, 2.7)), AABB(Vector3(-1.45, -0.4, 6.0), Vector3(2.9, 0.9, 1.15))],
	"cabin": [AABB(Vector3(-3.55, 0.1, 2.9), Vector3(7.1, 0.9, 2.9)), AABB(Vector3(-3.3, -0.8, 5.8), Vector3(3.2, 1.3, 1.9))],
	"pier": [AABB(Vector3(-1.15, -0.1, -2.8), Vector3(2.3, 1.7, 17.8))],
	"trestle": [AABB(Vector3(-1.8, -0.4, -28.5), Vector3(3.6, 1.0, 57.0))],
	"pass_gate": [AABB(Vector3(-10.4, 0.1, -2.6), Vector3(4.4, 0.9, 5.2)), AABB(Vector3(-10.35, -0.2, 2.6), Vector3(4.3, 0.9, 1.1))],
}
const LAYOUT := "res://public_content/world_metadata/valley_layout.json"
const MODELS := "res://assets/models/%s.glb"
const CELL := 40.0  # scatter is batched per cell so what is behind the camera or far away costs nothing
const RANGES := {"grass": 42.0, "shrub": 70.0, "berry": 70.0, "rock": 190.0, "snowbank": 150.0,
	"tent": 190.0, "firepit": 120.0, "crate": 130.0, "barrel": 130.0, "woodpile": 150.0, "fence": 170.0, "lantern": 170.0, "banner": 190.0, "scarf_branch": 190.0}  # metres; trees switch to LODs instead
const TREE_NEAR := 62.0
const FAINT := 330.0  # metres from which these are a few dots: only somebody in the wide land is ever that far from them
const SLIGHT := ["cabin", "storage_office", "hamlet_house_a", "hamlet_house_b", "pier", "boat", "floes", "shore", "wayside", "stones", "arch", "sanctuary", "eyrie", "pass_gate", "perch", "bones"]


const LOOSE := ["barrel", "crate"]


class World:
	var root: Node3D
	var spawns: Array[Transform3D] = []
	var landmarks := {}
	var bounds := 400.0  # how far the authored land goes
	var core := 200.0  # how far the old valley goes, where both stories are played
	var starts: Array[Transform3D] = []  # where people who are lost can wake: far apart, on level ground, each with something in sight
	var spots := {}
	var enemies: Array = []
	var wildlife := {}
	var far_wildlife := {}  # and in the wide land
	var seals := {}  # key -> {pos, yaw, node}
	var perches: Array = []
	var memories := {}
	var secrets: Array = []
	var far_secrets: Array = []  # one at each place in the wide land, in the order of the stories in the case
	var paths := {}  # manta, manta_far, walker, serpent
	var chests: Array = []  # [x, z] of where one may stand in the wide land
	var moth_trails := {}
	var ground: Wilds.Ground  # the landscape beyond the rim
	var loose: Array[Dictionary] = []  # what stands about unfastened: {model, at, scale, shape}
	var trunks := {}  # model -> how thick and tall it is, for the same trees beyond the rim
	var fold: Array[RID] = []  # the bodies of trees that fold away in front of the camera (foliage.gdshader), see CameraRig.past
	var rooted := 0  # as many of them as stand there every night
	var wilds: Wilds
	var wilds_root: Node3D
	var valley_lifts: Array[Array] = []
	var detail := 1.0
	var near_nodes: Array[MultiMeshInstance3D] = []
	var close_trees: CloseTrees  # the nearest few in full; null on a server
	var far_nodes: Array[MeshInstance3D] = []
	var grass_nodes: Array[MultiMeshInstance3D] = []
	var lead := PackedVector2Array()  # the edge of the open water on the lake
	var rooms: Array[Array] = []  # see Lamps.indoors
	var boards: Array[Array] = []  # [where the model stands, a box in its own space] of each timber floor, see on_boards()
	var lamps: Array[OmniLight3D] = []  # what glows, once it is dark enough to matter
	var effigies: Array = []  # {model, pos, yaw}, see Effigies
	var bell_stones: Array[Node3D] = []  # round the First, on the lake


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
	world.core = layout.get("core", 200.0)
	for s: Array in layout.get("starts", []):
		world.starts.append(Transform3D(Basis(Vector3.UP, s[3]), Vector3(s[0], s[1], s[2])))
	for s: Array in layout.spawns:
		world.spawns.append(Transform3D(Basis(Vector3.UP, s[3]), Vector3(s[0], s[1], s[2])))
	for key: String in layout.landmarks:
		var p: Array = layout.landmarks[key]
		world.landmarks[key] = Vector3(p[0], p[1], p[2])

	world.spots = layout.spots
	world.enemies = layout.enemies
	world.wildlife = layout.wildlife
	world.far_wildlife = layout.get("far_wildlife", {})
	world.perches = layout.get("perches", [])
	world.memories = layout.get("memories", {})
	world.secrets = layout.get("secrets", [])
	world.far_secrets = layout.get("far_secrets", [])
	world.effigies = layout.get("effigies", [])
	for p: Array in layout.get("lead", {}).get("outline", []):
		world.lead.append(Vector2(p[0], p[1]))
	world.chests = layout.get("chests", [])
	world.moth_trails = layout.get("moth_trails", {})
	for key: String in ["manta", "manta_far", "walker", "serpent"]:
		world.paths[key] = points(layout.get(key + "_path", []))
	var updrafts: Array[Array] = []
	for u: Array in layout.updrafts:
		updrafts.append([Vector3(u[0], u[1], u[2]), float(u[3]), float(u[4])])
	world.valley_lifts = updrafts
	PlayerMotor.updrafts = updrafts
	PlayerMotor.reach = Wilds.REACH

	_place(world.root, "terrain", Transform3D.IDENTITY, visual)
	_place(world.root, "ice", Transform3D.IDENTITY, visual)
	_place(world.root, "wide", Transform3D.IDENTITY, visual)
	_place(world.root, "ice_wide", Transform3D.IDENTITY, visual)
	_place_outer(world, visual)
	if visual:
		_place(world.root, "backdrop", Transform3D.IDENTITY, visual)
	for item: Dictionary in layout.static:
		var basis := Basis(Vector3.UP, item.yaw).scaled(Vector3.ONE * float(item.scale))
		var at := Transform3D(basis, Vector3(item.pos[0], item.pos[1], item.pos[2]))
		var node := _place(world.root, item.model, at, visual)
		if visual and item.model in SLIGHT:
			for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
				if mesh.visibility_range_end == 0.0:
					mesh.visibility_range_end = FAINT
		if Lamps.ROOMS.has(item.model):
			world.rooms.append([at, Lamps.ROOMS[item.model]])
		if visual:
			Lamps.add(world.root, item.model, node, at, world.lamps)
			if Lamps.ROOMS.has(item.model):
				var room: Array = Lamps.ROOMS[item.model]
				world.boards.append([at, AABB(Vector3(-room[0], -0.2, -room[1]), Vector3(room[0] * 2.0, 1.4, room[1] * 2.0))])
			for box: AABB in BOARDS.get(item.model, []):
				world.boards.append([at, box])

	world.bell_stones = Rite.build(world, visual)

	var trunks := StaticBody3D.new()
	trunks.name = "ScatterColliders"
	trunks.collision_layer = Config.LAYER_WORLD
	trunks.collision_mask = 0
	var colliders: StaticBody3D = trunks.duplicate()
	colliders.name = "ScatterCollidersFirm"
	world.root.add_child(trunks)
	trunks.add_child(colliders)  # whoever goes through all that is scattered finds these too
	world.fold.append(trunks.get_rid())
	for at in PINCHES:
		_plug(colliders, at)
	for e: Dictionary in world.effigies:
		_pole(colliders, e)
	var far := {}
	for model: String in layout.scatter:
		var entry: Dictionary = layout.scatter[model]
		if model in LOOSE:
			for i: Array in entry.items:
				world.loose.append(_loose(model, i, entry.collider))
			continue
		if entry.collider != null:
			_scatter_colliders(trunks if model.begins_with("spruce") or model.begins_with("birch") else colliders, entry)
			if entry.collider.shape == "cylinder":
				world.trunks[model] = entry.collider
		if visual:
			_scatter_visuals(world, world.root, model, entry.items, far, CELL, TREE_NEAR)
			if model in ["lantern", "firepit", "tent"]:
				var one: Node3D = (load(MODELS % model) as PackedScene).instantiate()
				for i: Array in entry.items:
					Lamps.add(world.root, model, one, _item_transform(i), world.lamps)
				one.free()
	_far_nodes(world, world.root, far, TREE_NEAR)
	_furnish_wide(world, layout.get("wide", {}), visual)
	if visual:
		_scatter_visuals(world, world.root, "rock_b", wedged(), {}, CELL, TREE_NEAR)
		for model: String in layout.get("lamps", {}):  # built into the scenery, but they still burn
			var one: Node3D = (load(MODELS % model) as PackedScene).instantiate()
			for i: Array in layout.lamps[model]:
				Lamps.add(world.root, model, one, _item_transform(i), world.lamps)
			one.free()
	for key: String in layout.get("seals", {}):
		var at: Array = layout.seals[key]
		var door := _place(world.root, "seal_door", Transform3D(Basis(Vector3.UP, at[3]), Vector3(at[0], at[1], at[2])), visual)
		door.name = "seal_" + key
		world.seals[key] = {"pos": Vector3(at[0], at[1], at[2]), "yaw": float(at[3]), "node": door, "open": 0.0}
	if visual:
		_close_trees(world)
	set_detail(world, 1.0)
	return world


## What stands about in the wide land: in cells as large as those beyond the rim, one body a cell for all that is solid.
static func _furnish_wide(world: World, all: Dictionary, visual: bool) -> void:
	var root := Node3D.new()
	root.name = "WideLand"
	world.root.add_child(root)
	var bodies := {}
	var trunks := {}  # the bodies of those that fold away
	var shapes := {}  # [model, size to the nearest fifth] -> Shape3D
	var far := {}
	var near := TREE_NEAR + Wilds.CELL * 0.35
	for model: String in all:
		var c: Variant = all[model].collider
		if c != null:
			for i: Array in all[model].items:
				var size := snappedf(i[4], 0.2)
				var shape: Shape3D = shapes.get([model, size])
				if shape == null:
					if c.shape == "box":
						shape = BoxShape3D.new()
						shape.size = Vector3(c.size[0], c.size[1], c.size[2]) * size
					else:
						shape = CylinderShape3D.new()
						shape.radius = c.r * size
						shape.height = c.h * size
					shapes[[model, size]] = shape
				_solid(root, trunks if model.begins_with("spruce") or model.begins_with("birch") else bodies, [i], shape, (shape.size.y if shape is BoxShape3D else shape.height) * 0.5)
		if visual:
			_scatter_visuals(world, root, model, all[model].items, far, Wilds.CELL, near)
			if model in ["lantern", "firepit"]:
				var one: Node3D = (load(MODELS % model) as PackedScene).instantiate()
				for i: Array in all[model].items:
					Lamps.add(world.root, model, one, _item_transform(i), world.lamps)
				one.free()
	for body: StaticBody3D in trunks.values():
		world.fold.append(body.get_rid())
	world.rooted = world.fold.size()
	_far_nodes(world, root, far, near)


## The origin of a loose thing is its middle, so it tumbles round it.
static func _loose(model: String, i: Array, c: Dictionary) -> Dictionary:
	var size: float = i[4]
	var shape: Shape3D
	var height: float = (c.size[1] if c.shape == "box" else c.h) * size
	if c.shape == "box":
		shape = BoxShape3D.new()
		shape.size = Vector3(c.size[0], c.size[1], c.size[2]) * size
	else:
		shape = CylinderShape3D.new()
		shape.radius = c.r * size
		shape.height = height
	return {"model": model, "scale": size, "shape": shape, "lift": height * 0.5, "at": Transform3D(Basis(Vector3.UP, i[3]), Vector3(i[0], i[1] + height * 0.5 + 0.02, i[2]))}


static func points(list: Array) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for p: Array in list:
		out.append(Vector3(p[0], p[1], p[2]))
	return out


## Far trees are one mesh a cell; further off still, nine cells are one mesh, because it is the number of things drawn that a phone feels.
static func _far_nodes(world: World, root: Node3D, far: Dictionary, near: float) -> void:
	var blocks := {}
	for key: Vector2i in far:
		var node := _far_node(world, root, "far_%d_%d" % [key.x, key.y], far[key].commit(), near)
		blocks.get_or_add(Vector2i(floori(key.x / 3.0), floori(key.y / 3.0)), []).append(node)
	for key: Vector2i in blocks:
		if blocks[key].size() < 2:
			continue
		var all := SurfaceTool.new()
		for node: MeshInstance3D in blocks[key]:
			all.append_from(node.mesh, 0, Transform3D.IDENTITY)
		var block := _far_node(world, root, "block_%d_%d" % [key.x, key.y], all.commit(), near)
		var middle := block.mesh.get_aabb().get_center()
		var spread := 0.0
		for node: MeshInstance3D in blocks[key]:
			spread = maxf(spread, node.mesh.get_aabb().get_center().distance_to(middle))
			node.visibility_parent = node.get_path_to(block)
		block.set_meta(&"spread", spread)


static func _far_node(world: World, root: Node3D, called: String, mesh: Mesh, near: float) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.name = called
	node.mesh = mesh
	node.material_override = load("res://assets/materials/far.tres")
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.set_meta(&"near", near)
	root.add_child(node)
	world.far_nodes.append(node)
	return node


## The landscape round the wide land: scenery on the horizon, and solid ground for whoever gets there.
static func _place_outer(world: World, visual: bool) -> void:
	var scene: Node3D = (load(MODELS % "outer") as PackedScene).instantiate()
	var mesh: Mesh = (scene.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
	scene.free()
	world.ground = Wilds.Ground.new(mesh)
	var node := _place(world.root, "outer", Transform3D.IDENTITY, visual)
	var body := StaticBody3D.new()
	body.name = "OuterGround"
	body.collision_layer = Config.LAYER_WORLD
	body.collision_mask = 0
	var shape := CollisionShape3D.new()
	var faces := ConcavePolygonShape3D.new()
	faces.set_faces(mesh.get_faces())
	shape.shape = faces
	body.add_child(shape)
	node.add_child(body)


## Grows the country beyond the rim from this game's seed. Called again when a new game starts.
static func grow(world: World, with_seed: int, visual: bool) -> void:
	if world.wilds != null and world.wilds.seed_ == with_seed:
		return
	if world.wilds_root != null:
		if world.close_trees != null:
			world.close_trees.put_back()
		world.near_nodes = world.near_nodes.filter(func(n: Node) -> bool: return not world.wilds_root.is_ancestor_of(n))
		world.far_nodes = world.far_nodes.filter(func(n: Node) -> bool: return not world.wilds_root.is_ancestor_of(n))
		world.wilds_root.free()
	world.fold.resize(world.rooted)  # the valley's own trees stay
	world.wilds = Wilds.grow(with_seed, world.ground)
	world.wilds_root = Node3D.new()
	world.wilds_root.name = "Wilds"
	world.root.add_child(world.wilds_root)
	PlayerMotor.updrafts = world.valley_lifts + world.wilds.lifts
	var bodies := {}
	for model: String in world.wilds.trees:
		var size: Dictionary = world.trunks.get(model, {"r": 0.3, "h": 4.0})
		var trunk := CylinderShape3D.new()
		trunk.radius = float(size.r) * 1.1
		trunk.height = float(size.h) * 1.1
		_solid(world.wilds_root, bodies, world.wilds.trees[model], trunk, trunk.height * 0.5)
	for body: StaticBody3D in bodies.values():
		world.fold.append(body.get_rid())
	bodies = {}
	for model: String in ["rock_a", "rock_b"]:
		var block := BoxShape3D.new()
		block.size = Vector3(2.3, 1.5, 1.8) if model == "rock_a" else Vector3(1.4, 2.4, 1.3)
		_solid(world.wilds_root, bodies, world.wilds.rocks[model], block, block.size.y * 0.5)
	if visual:
		var far := {}
		var near := TREE_NEAR + Wilds.CELL * 0.35
		for model: String in world.wilds.trees:
			_scatter_visuals(world, world.wilds_root, model, world.wilds.trees[model], far, Wilds.CELL, near)
		for model: String in world.wilds.rocks:
			_scatter_visuals(world, world.wilds_root, model, world.wilds.rocks[model], far, Wilds.CELL, near)
		_far_nodes(world, world.wilds_root, far, near)
	for site in world.wilds.sites:
		_build_site(world, site, visual)
	if visual:
		_close_trees(world)
	set_detail(world, world.detail)


## Made anew when the country beyond the rim is, because its cells are.
static func _close_trees(world: World) -> void:
	if world.close_trees != null:
		world.close_trees.put_back()
		world.close_trees.free()
	world.close_trees = CloseTrees.add(world)


## Thousands of trunks: one body per cell and one shared shape per kind, straight into the physics server.
static func _solid(root: Node3D, bodies: Dictionary, items: Array, shape: Shape3D, lift: float) -> void:
	for i: Array in items:
		var key := Vector2i(floori(i[0] / Wilds.CELL), floori(i[2] / Wilds.CELL))
		if not bodies.has(key):
			var body := StaticBody3D.new()
			body.collision_layer = Config.LAYER_WORLD
			body.collision_mask = 0
			body.set_meta(&"shapes", [])
			root.add_child(body)
			bodies[key] = body
		bodies[key].get_meta(&"shapes").append(shape)  # keeps the shared shape alive as long as the body
		PhysicsServer3D.body_add_shape((bodies[key] as StaticBody3D).get_rid(), shape.get_rid(), Transform3D(Basis(Vector3.UP, i[3]), Vector3(i[0], i[1] + lift, i[2])))


static func _build_site(world: World, site: Dictionary, visual: bool) -> void:
	var turn := Basis(Vector3.UP, site.yaw)
	var pieces: Array = []  # [model, offset, turn, scale, collider size or null]
	match site.kind:
		"arch":
			pieces = [["arch", Vector3.ZERO, 0.0, 1.35, null]]
		"house":
			pieces = [["hamlet_house_a", Vector3(0, 0, -5), 0.0, 1.0, null], ["fence", Vector3(-3, 0, 1.6), 0.0, 1.0, null], ["fence", Vector3(-5.2, 0, 1.6), 0.0, 1.0, null],
				["woodpile", Vector3(5.4, 0, -4), 1.6, 1.0, Vector3(1.8, 1.15, 0.95)], ["lantern", Vector3(1.9, 0, 0.6), 0.4, 1.0, null]]
		"camp":
			pieces = [["tent", Vector3(-0.6, 0, -3.0), 0.25, 1.0, Vector3(2.0, 1.3, 3.2)], ["firepit", Vector3(0.9, 0, 0.6), 0.0, 1.0, null],
				["banner", Vector3(-3.6, 0, -2.6), 0.3, 1.0, null], ["crate", Vector3(2.6, 0, -1.8), 0.5, 1.0, Vector3(0.95, 0.95, 0.95)],
				["crate", Vector3(2.9, 0, -0.6), 1.2, 0.8, Vector3(0.95, 0.95, 0.95)], ["barrel", Vector3(1.9, 0, -2.9), 0.0, 1.0, null],
				["woodpile", Vector3(-3.4, 0, 0.4), 1.2, 0.7, Vector3(1.8, 1.15, 0.95)], ["snowbank_a", Vector3(0, -0.1, -6.0), 0.1, 1.3, null],
				["lantern", Vector3(1.9, 0, 2.2), 2.0, 1.0, null], ["scarf_branch", Vector3(5.2, 0, -4.2), 1.1, 1.0, Vector3(0.5, 5.0, 0.5)]]
		"stones":
			for k in 7:
				var a := k * TAU / 7.0
				pieces.append(["rock_b", Vector3(sin(a), 0, cos(a)) * 6.5 + Vector3.DOWN * 0.4, a * 2.7, 1.5 + 0.35 * sin(k * 2.3), Vector3(1.4, 2.4, 1.3)])
	for p: Array in pieces:
		var at: Vector3 = site.pos + turn * p[1]
		var here := world.ground.at(at.x, at.z)
		if not here.is_empty():
			at.y = here[0] + p[1].y
		var where := Transform3D((turn * Basis(Vector3.UP, p[2])).scaled(Vector3.ONE * float(p[3])), at)
		if visual or p[4] == null and p[0] in ["arch", "hamlet_house_a"]:
			_place(world.wilds_root, p[0], where, visual)
		if p[4] != null:
			var body := StaticBody3D.new()
			body.collision_layer = Config.LAYER_WORLD
			body.collision_mask = 0
			var shape := CollisionShape3D.new()
			var box := BoxShape3D.new()
			box.size = p[4] * float(p[3])
			shape.shape = box
			shape.position.y = box.size.y * 0.5
			body.add_child(shape)
			body.transform = Transform3D(turn * Basis(Vector3.UP, p[2]), at)
			world.wilds_root.add_child(body)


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
static func can_reach(space: PhysicsDirectSpaceState3D, feet: Vector3, at: Vector3, distance: float, person := false) -> bool:
	if feet.distance_to(at) > distance:
		return false
	var goal := at + Vector3.UP * (1.2 if person else 0.35)  # people are spoken to over a counter
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(feet + Vector3.UP * 1.4, goal, Config.LAYER_WORLD))
	return hit.is_empty() or hit.position.distance_to(goal) < 0.7


## Moves the near/far switch and the grass distance; called by the quality governor.
static func set_detail(world: World, amount: float) -> void:
	world.detail = amount
	for node in world.near_nodes:
		node.visibility_range_end = float(node.get_meta(&"near")) * amount
	for node in world.far_nodes:
		node.visibility_range_begin = float(node.get_meta(&"near")) * amount + float(node.get_meta(&"spread", 0.0))
	for node in world.grass_nodes:
		node.visibility_range_end = RANGES.grass * amount
	if world.close_trees != null:
		world.close_trees.set_detail(amount)


## Standing in the open water, on none of the floes in it.
static func wet(world: World, feet: Vector3) -> bool:
	return feet.y < 0.16 and feet.y > -1.0 and absf(feet.x - 73.0) < 9.0 and Geometry2D.is_point_in_polygon(Vector2(feet.x, feet.z), world.lead)


## Whether the ground at `feet` is a floor of planks, where no snow lies.
static func on_boards(world: World, feet: Vector3) -> bool:
	for b: Array in world.boards:
		if (b[1] as AABB).has_point((b[0] as Transform3D).affine_inverse() * feet):
			return true
	return false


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
		if String(body.get_parent().name).begins_with("Cliffs") or String(body.get_parent().name).begins_with("Crags"):
			_both_sides(body)
	if model == "boat":
		_collar(node)
	if model in AS_DRAWN:
		_as_drawn(node)
	if model == "far_fall":
		_as_drawn(node, true)
	if not visual:
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			mesh.mesh = null
	else:
		paint(node, model)
	if visual and model in ["backdrop", "outer", "ice", "ice_wide"]:
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


## The GLBs carry vertex colour only; the game decides which painted material each one gets.
static func paint(node: Node, model: String) -> void:
	var which := "paint"
	for rule: Array in [["terrain", "snow_terrain"], ["wide", "snow_terrain"], ["ice_arch", "paint"], ["ice", "ice"], ["spruce", "spruce"], ["pine", "spruce"], ["sapling", "spruce"], ["birch", "birch"],
			["grass", "grass"], ["shrub", "grass"], ["berry", "grass"], ["reeds", "grass"], ["rushes", "grass"], ["willow", "grass"], ["outer", "snow_terrain"], ["backdrop", "backdrop"]]:
		if model.begins_with(rule[0]):
			which = rule[1]
			break
	var path := "res://assets/materials/%s.tres" % which
	if ResourceLoader.exists(path):
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			var name_ := String(mesh.name)
			if name_ == "Lead":
				mesh.material_override = water()
				continue
			mesh.material_override = load("res://assets/materials/ice.tres" if name_.begins_with("Ice") else ("res://assets/materials/paint.tres" if name_ == "Tracks" else path))


static var _water: ShaderMaterial


## Open water. Atmosphere gives it the sky it mirrors.
static func water() -> ShaderMaterial:
	if _water == null:
		_water = ShaderMaterial.new()
		_water.shader = load("res://assets/materials/water.gdshader")
	return _water


static func _item_transform(i: Array) -> Transform3D:
	var size := Vector3.ONE * float(i[4])
	if i.size() > 5:
		size.y = i[5]
	return Transform3D(Basis(Vector3.UP, i[3]).scaled(size), Vector3(i[0], i[1], i[2]))


## A round post, tall enough that nobody ends up on top of it, where two walls meet too tightly to walk out of again.
static func _plug(body: StaticBody3D, at: Vector3) -> void:
	var post := CapsuleShape3D.new()
	post.radius = 0.55
	post.height = 4.0
	var node := CollisionShape3D.new()
	node.name = "pinch"
	node.shape = post
	node.position = at + Vector3.UP * 0.9
	body.add_child(node)


## The boulders that stand where the posts are, as scatter items. Nobody should be stopped by something they can't see.
static func wedged() -> Array:
	var out := []
	for i in PINCHES.size():
		out.append([PINCHES[i].x, PINCHES[i].y - 0.3, PINCHES[i].z, i * 0.7, 0.8, 1.2])  # as wide as its post, and as tall
	return out


## The straw figures turn on their poles, so what is solid about one is round. The model has no collider of its own.
static func _pole(body: StaticBody3D, e: Dictionary) -> void:
	var pole := CylinderShape3D.new()
	pole.radius = 0.2
	pole.height = 1.7 if e.model == "effigy_a" else 1.0
	var node := CollisionShape3D.new()
	node.name = "effigy"
	node.shape = pole
	node.position = Vector3(e.pos[0], e.pos[1] + pole.height * 0.5, e.pos[2])
	body.add_child(node)


## A cliff is an open sheet of rock with bare ends. Whoever came at one from behind walked into it, and then could go nowhere.
static func _both_sides(body: StaticBody3D) -> void:
	for node: CollisionShape3D in body.find_children("*", "CollisionShape3D", true, false):
		if node.shape is ConcavePolygonShape3D:
			(node.shape as ConcavePolygonShape3D).backface_collision = true


static func _as_drawn(node: Node3D, boxes := false) -> void:
	var bodies := node.find_children("*", "StaticBody3D", true, false)
	if not boxes:
		for body: StaticBody3D in bodies.slice(1):
			body.free()
		for old: CollisionShape3D in bodies[0].find_children("*", "CollisionShape3D", true, false):
			old.free()
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		var skin := ConcavePolygonShape3D.new()
		skin.set_faces(mesh.mesh.get_faces())
		skin.backface_collision = true
		var shape := CollisionShape3D.new()
		shape.name = "drawn"
		shape.shape = skin
		bodies[0].add_child(shape)
		shape.global_transform = mesh.global_transform


## The snow and broken ice blown up round the frozen hull carry whoever walks there, as they are drawn. The model has solids for the hull alone.
static func _collar(boat: Node3D) -> void:
	var drawn := (boat.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh.get_faces()
	var low := PackedVector3Array()
	for t in range(0, drawn.size(), 3):
		if minf(drawn[t].y, minf(drawn[t + 1].y, drawn[t + 2].y)) < 0.4:
			low.append_array(drawn.slice(t, t + 3))
	var heap := ConcavePolygonShape3D.new()
	heap.set_faces(low)
	var node := CollisionShape3D.new()
	node.name = "collar"
	node.shape = heap
	boat.find_children("*", "StaticBody3D", true, false)[0].add_child(node)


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


static func _scatter_visuals(world: World, root: Node3D, model: String, items: Array, far: Dictionary, size: float, near: float) -> void:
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
		var key := Vector2i(floori(i[0] / size), floori(i[2] / size))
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
			node.set_meta(&"near", near)
			node.set_meta(&"model", model)
			world.near_nodes.append(node)
		elif reach > 0.0:
			node.visibility_range_end = reach + (size - CELL) * 0.7
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if model.begins_with("rock") else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if model.begins_with("grass"):
				world.grass_nodes.append(node)
		root.add_child(node)
	source.free()


static func _first_mesh(model: String) -> MeshInstance3D:
	var scene: Node = (load(MODELS % model) as PackedScene).instantiate()
	paint(scene, model)
	var found: MeshInstance3D = scene.find_children("*", "MeshInstance3D", true, false)[0]
	found.owner = null
	found.get_parent().remove_child(found)
	scene.free()
	return found
