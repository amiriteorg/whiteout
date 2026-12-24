extends SceneTree
## What stands in the valley and what you bump into are the same thing. A person's capsule is put down on a grid round everything built or
## scattered, wherever it fits and can be reached from outside, and what it touches is compared with what is drawn there.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/solid.gd [-- --at=x,z,radius --only=model --list --step=0.3]
## Everything comes from the layout, so new land is covered as soon as it is in there; --at looks at a part of it.
## Four kinds:
##   through    something solid is drawn inside the middle of the body, between knee and head
##   invisible  the body is stopped with nothing drawn within REACH of where it is stopped
##   feet       the ground stood on is more than FEET above or below any ground drawn there, or something solid is drawn over the feet
##   trap       a place that can be got into and not out of, walking and jumping with the game's own motor, or falling with it (--drops=3000)
## A "place" is a cube of 1.5 m with at least one such position in it. Not looked at: what is beyond the rim, the ground itself away from
## things, and moving things (doors stand open, barrels and crates are left out).

const SEEN := 1 << 20  # all that is drawn
const DRIFT := 1 << 22  # heaps of snow
const HARD := 1 << 21  # of that, what a body should not pass through
const CORE := 0.17  # half the width of the middle of the body: a capsule that sinks in further than half its radius counts
const HEIGHTS: Array[float] = [0.5, 0.9, 1.3]
const REACH := 0.25
const FEET := 0.12
const DEEP := 0.4  # snow may lie this high round the legs before it has to carry
const SOFT := ["spruce", "pine", "birch", "sapling", "shrub", "berry", "grass", "rushes", "heather", "moss", "reeds", "willow", "terrain_drift", "snowbank"]
const SNOW := ["terrain_drift", "snowbank"]  # soft, but what stands out of the ground holds whoever steps on it
const SLIVER := 0.06  # twigs, wires, ropes and the tips of icicles: thinner than this and a body brushes past
const GROUND := ["terrain", "ice", "wide", "ice_wide"]
const SKIN := ["cliffs", "terrain", "wide", "crags", "fringe"]  # ground and rock that are one skin, with nothing behind it
const UP := 2.0  # with a jump and one in the air
const PLACE := 1.5

## Places left as they are: [kind, model, how many, why].
const LEFT := [
	["through", "cliffs", 15, "overhangs at head height: the rock is one skin, and a head goes a little way under its edge"],
	["through", "places/bell_stone", 1, "the foot of a leaning stone, which has no collider of its own"],
	["through", "falls", 13, "tips of ice along the lip and the foot"],
	["through", "wayside", 6, "cloth: banners and a scarf"],
	["through", "verge_b", 5, "the thin edge of a boulder outside its solid"],
	["through", "ice_arch", 2, "the thinnest ropes of ice"],
	["through", "sanctuary", 3, "points of ice on the dais"],
	["through", "eyrie", 15, "low spikes of ice before the bays the seal closes"],
	["through", "boat", 1, "the broken collar of ice round the hull"],
	["through", "relay_station", 1, "the edge of a door leaf"],
	["invisible", "birch_c", 11, "a leaning stem in an upright collider: it stands beside the stem at head height"],
	["invisible", "falls", 21, "the ropes of ice are straight between their joints, the solids too, but thicker"],
	["invisible", "pine_a", 5, "a leaning stem in an upright collider"],
	["invisible", "wayside", 9, "the solid of a fence goes on where a rail is broken off"],
	["invisible", "trestle", 3, "the end of the railing is solid a little further than it is drawn"],
	["invisible", "ice_arch", 10, "the hollows between two stations of the arch"],
	["invisible", "arch", 2, "the hollows of a rough pillar"],
	["feet", "verge_a", 62, "low snow round the stones, less than 0.3 m out of the ground: the foot goes in"],
	["feet", "verge_b", 61, "low snow round the stones: the foot goes in"],
	["feet", "verge_d", 25, "low snow round the stones: the foot goes in"],
	["feet", "falls", 116, "the raised rims of the windows in the snow, up to 0.2 m, and tips of ice"],
	["feet", "terrain_drift", 4, "drifts kept passable in front of something people use, and their ends"],
	["feet", "wayside", 13, "standing on the solid of a fence where the top rail is gone"],
	["feet", "storage_office", 5, "mats, a crate and the edge of the step"],
	["feet", "sanctuary", 5, "broken edges of the steps"],
	["feet", "viaduct", 5, "the skirts of snow heaps on the piers"],
	["feet", "trestle", 4, "standing on the solid of the railing where the rail is broken off"],
	["feet", "observatory", 8, "cushions, rugs and the snow against the wall"],
	["feet", "shore", 8, "snow blown over the landing: the foot goes in"],
	["feet", "pass_gate", 1, "snow on a rock"],
	["feet", "eyrie", 10, "the raised middle of the floor, under 0.3 m"],
	["feet", "boat", 1, "snow in the hull"],
	["feet", "pier", 1, "a coil on the planks"],
	["feet", "floes", 34, "the snow round a floe where it meets the ice, up to 0.2 m"],
	["feet", "relay_station", 1, "the edge of the table"],
	["feet", "pine_a", 7, "standing on the root of a leaning pine"],
	["trap", "cliffs", 2, "the back of the rim in the south-east, 17 m under the edge: only by flying; the server puts people back"],
]

## Not right yet, as counted on 2026-12-23. The check holds these where they are; it does not say they are good.
const OPEN := [
	["through", "effigy_a", 1, "the arm of a straw figure"],
	["invisible", "wayside", 11, "the solid of a fence goes on where a rail is broken off, and a banner"],
	["feet", "verge_a", 81, "low snow round the stones: the foot goes in up to 0.25 m"],
	["feet", "verge_b", 65, "low snow round the stones: the foot goes in"],
	["feet", "verge_d", 36, "low snow round the stones: the foot goes in"],
	["feet", "falls", 117, "the raised rims of the windows in the snow, up to 0.2 m, and tips of ice"],
	["feet", "observatory", 9, "cushions, rugs and the snow against the wall"],
	["feet", "boat", 2, "snow in the hull, up to 0.37 m"],
	["trap", "terrain", 1, "the back of the rim in the west, only by flying; the server puts people back"],
]

## The ground beyond the old valley and what stands there, as first counted on 2026-12-24. Nobody has put these right yet.
const WIDE := [
	["through", "bones", 79, "x 309..326, z 7..41: ribs and vertebrae, bent, with straight boxes in them"],
	["through", "wreck", 37, "x 14..31, z -314..-288: slanting deck and loose planks"],
	["through", "fringe", 23, "along the old rim, x or z near 199: overhangs, one skin like the cliffs"],
	["through", "old_tree", 12, "x -25..-19, z 313..319: trunk and roots, whose boxes are a fifth thinner"],
	["through", "far_fall", 12, "x 299..339, z -316..-303: ice at the foot of the fall"],
	["through", "steeple", 7, "x -323..-315, z -58..-52: at the foot of the tower"],
	["through", "crags", 5, "single places at the outer rim, one skin like the cliffs"],
	["invisible", "steeple", 22, "x -324..-313, z -57..-46: at the foot of the tower; not looked into"],
	["invisible", "old_tree", 21, "x -26..-19, z 314..321: corners of boxes"],
	["invisible", "WideLand", 17, "(339, -319.5), (-31, 324.7), (301.5, 252), (292.8, 272): not looked into"],
	["invisible", "far_fall", 16, "x 297..339, z -315..-303: not looked into"],
	["invisible", "wreck", 7, "x 15..20, z -294..-285: not looked into"],
	["invisible", "giants", 4, "(-286, 228): not looked into"],
	["invisible", "bones", 1, "(317.6, -0.2)"],
	["feet", "bones", 92, "bones lying in the snow"],
	["feet", "wreck", 47, "the slanting deck: feet above it or in it"],
	["feet", "far_fall", 31, "in the ice, up to 0.35 m"],
	["feet", "old_tree", 20, "roots"],
	["feet", "fringe", 19, "edges of rock"],
	["feet", "steeple", 17, "at the foot of the tower and 3 m up"],
	["feet", "giants", 12, "1.5 m up on the figures"],
	["feet", "WideLand", 8, "ground up to 1 m above the drawn snow at (340, -319), (302, 253), (292.8, 271.5): not looked into"],
	["feet", "trunk_a", 1, "(5.7, 198.9)"],
	["trap", "crags", 8, "x 358..362, z 338..341, 68 m up on the outer rim: neither the grid nor the motor finds a way out"],
]

var limit := 196.0
var step := 0.3
var space: PhysicsDirectSpaceState3D
var cells := {}  # Vector2i -> highest thing there
var nodes: Array[Vector3] = []
var at := {}  # Vector2i -> indices of nodes
var found := {}  # kind -> {model -> {place -> [position, note]}}
var _ray := PhysicsRayQueryParameters3D.new()
var _shape := PhysicsShapeQueryParameters3D.new()
var _ball := PhysicsShapeQueryParameters3D.new()
var _area := Vector3(0, 0, 1000)
var _only := ""


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var o := Args.parse()
	step = float(o.get("step", step))
	_only = o.get("only", "")
	if o.has("at"):
		var p: PackedStringArray = String(o.at).split(",")
		_area = Vector3(float(p[0]), float(p[1]), float(p[2]))
	var world := WorldBuilder.build(root, false)
	var layout: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(WorldBuilder.LAYOUT))
	limit = float(layout.bounds) - 4.0
	for key: String in world.seals:
		world.seals[key].node.free()
	_name_colliders(world, layout)
	_draw(layout)
	for i in Rite.STONES:
		var spot := Rite.stone_at(world, i)
		var turn := atan2(Rite.middle(world).x - spot.x, Rite.middle(world).z - spot.z)
		_solid(Rite.MODEL, Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * Rite.SIZE), spot + Vector3.DOWN * 0.08), SEEN | HARD, true)
	var capsule := CapsuleShape3D.new()
	capsule.radius = Config.CAPSULE_RADIUS - 0.01
	capsule.height = Config.CAPSULE_HEIGHT - 0.02
	_shape.shape = capsule
	_shape.collision_mask = Config.LAYER_WORLD
	var ball := SphereShape3D.new()
	ball.radius = REACH
	_ball.shape = ball
	_ball.collision_mask = SEEN
	await physics_frame
	await physics_frame
	space = root.get_world_3d().direct_space_state
	var started := Time.get_ticks_msec()
	_stand()
	var reached := _flood()
	print("%d cells, %d places to stand, %d reachable, %.0f s" % [cells.size(), nodes.size(), reached.size(), (Time.get_ticks_msec() - started) * 0.001])
	for kind: String in ["through", "invisible", "feet", "trap"]:
		found[kind] = {}
	for n: int in reached:
		_look(nodes[n])
	var body := PlayerMotor.make_body()
	root.add_child(body)
	await physics_frame
	_traps(reached, body)
	_drops(body, int(o.get("drops", 3000)))
	_report(o.has("list"), Time.get_ticks_msec() - started)


## Whose collider each one is, so a finding names what has to be changed.
func _name_colliders(world: WorldBuilder.World, layout: Dictionary) -> void:
	var stands := {}  # where each scattered thing stands -> its model
	for model: String in layout.scatter:
		for i: Array in layout.scatter[model].items:
			stands[Vector2(i[0], i[2])] = model
	for e: Dictionary in layout.effigies:
		stands[Vector2(e.pos[0], e.pos[2])] = String(e.model)
	for body: StaticBody3D in world.root.find_children("*", "StaticBody3D", true, false):
		if String(body.name).begins_with("ScatterColliders"):
			for shape: CollisionShape3D in body.find_children("*", "CollisionShape3D", false, false):
				shape.set_meta(&"model", "pinch" if shape.shape is CapsuleShape3D else String(stands[Vector2(shape.position.x, shape.position.z)]))
				_mark_shape(shape)
			continue
		var top: Node = body
		while top.get_parent() != world.root:
			top = top.get_parent()
		body.set_meta(&"model", String(top.name).rstrip("0123456789"))
		if body.get_meta(&"model") not in GROUND:
			for shape in body.find_children("*", "CollisionShape3D", true, false):
				_mark_shape(shape)


func _mark_shape(node: CollisionShape3D) -> void:
	if node.shape is ConcavePolygonShape3D:
		_mark(node.global_transform * (node.shape as ConcavePolygonShape3D).get_faces())
	else:
		_mark(node.global_transform * node.shape.get_debug_mesh().get_faces())


## Every drawn thing as a body of its own on two layers nobody plays on.
func _draw(layout: Dictionary) -> void:
	for model: String in GROUND:
		_solid(model, Transform3D.IDENTITY, SEEN | HARD, false)
	for item: Dictionary in layout.static:
		var basis := Basis(Vector3.UP, item.yaw).scaled(Vector3.ONE * float(item.scale))
		_solid(item.model, Transform3D(basis, Vector3(item.pos[0], item.pos[1], item.pos[2])), SEEN | HARD, true)
	for i: Array in WorldBuilder.wedged():
		_solid("rock_b", WorldBuilder._item_transform(i), SEEN | HARD, true)
	for e: Dictionary in layout.effigies:
		_solid(e.model, Transform3D(Basis(Vector3.UP, e.yaw), Vector3(e.pos[0], e.pos[1], e.pos[2])), SEEN | HARD, true)
	for model: String in layout.scatter:
		if model in WorldBuilder.LOOSE or model.begins_with("grass"):
			continue
		var soft := SOFT.any(func(s: String) -> bool: return model.begins_with(s))
		for i: Array in layout.scatter[model].items:
			var snow := SNOW.any(func(s: String) -> bool: return model.begins_with(s))
			_solid(model, WorldBuilder._item_transform(i), SEEN | DRIFT if snow else SEEN if soft else SEEN | HARD, snow or not soft)


var _faces := {}


func _solid(model: String, where: Transform3D, layer: int, mark: bool) -> void:
	if not _faces.has(model):
		var all := []
		var scene: Node3D = (load(WorldBuilder.MODELS % model) as PackedScene).instantiate()
		root.add_child(scene)
		for mesh: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
			# Prints in the snow and the strips of open water are painted on.
			var flat := "Prints" in mesh.name or "Track" in mesh.name and model != "ice_arch"
			var faces := mesh.global_transform * mesh.mesh.get_faces()
			all.append([faces, flat, mesh.name, PackedVector3Array() if flat else _thick(faces)])
		scene.free()
		_faces[model] = all
	for part: Array in _faces[model]:
		var points: PackedVector3Array = where * (part[0] as PackedVector3Array)
		if points.is_empty():
			continue
		var body := StaticBody3D.new()
		body.collision_layer = layer & ~HARD if not part[1] else SEEN
		body.collision_mask = 0
		body.set_meta(&"model", model)
		body.set_meta(&"part", part[2])
		var shape := ConcavePolygonShape3D.new()
		shape.backface_collision = true
		shape.set_faces(points)
		var node := CollisionShape3D.new()
		node.shape = shape
		body.add_child(node)
		root.add_child(body)
		points = where * (part[3] as PackedVector3Array)
		if points.is_empty():
			continue
		if mark:
			_mark(points)
		if layer & HARD == 0:
			continue
		var hard: StaticBody3D = body.duplicate()
		hard.collision_layer = HARD
		var skin := ConcavePolygonShape3D.new()
		skin.backface_collision = true
		skin.set_faces(points)
		(hard.get_child(0) as CollisionShape3D).shape = skin
		root.add_child(hard)


func _thick(points: PackedVector3Array) -> PackedVector3Array:
	var out := PackedVector3Array()
	for t in range(0, points.size(), 3):
		var a := points[t]
		var b := points[t + 1]
		var c := points[t + 2]
		var longest := maxf(a.distance_to(b), maxf(b.distance_to(c), c.distance_to(a)))
		if (b - a).cross(c - a).length() / maxf(longest, 0.001) >= SLIVER:
			out.append_array([a, b, c])
	return out


func _mark(points: PackedVector3Array) -> void:
	for t in range(0, points.size(), 3):
		var a := points[t]
		var u := points[t + 1] - a
		var v := points[t + 2] - a
		var n := clampi(ceili(maxf(u.length(), v.length()) / step), 1, 200)
		for i in n + 1:
			for j in n + 1 - i:
				var p := a + u * (float(i) / n) + v * (float(j) / n)
				if absf(p.x) > limit or absf(p.z) > limit or Vector2(p.x - _area.x, p.z - _area.y).length() > _area.z:
					continue
				var key := Vector2i(roundi(p.x / step), roundi(p.z / step))
				if p.y > cells.get(key, -INF):
					cells[key] = p.y


## Every height at which somebody can stand in each cell.
func _stand() -> void:
	var wide := {}
	for key: Vector2i in cells:
		for x in range(-2, 3):
			for z in range(-2, 3):
				var k := key + Vector2i(x, z)
				wide[k] = maxf(wide.get(k, -INF), cells[key])
	cells = wide
	for key: Vector2i in cells:
		var from := Vector3(key.x * step, maxf(cells[key], 0.0) + 2.5, key.y * step)
		var here: Array[int] = []
		for level in 12:
			var hit := _hit(from, from + Vector3.DOWN * 80.0, Config.LAYER_WORLD)
			if hit.is_empty():
				break
			from.y = hit.position.y - 0.02
			if hit.normal.y < cos(PlayerMotor.FLOOR_ANGLE):
				continue
			var up: float = Config.CAPSULE_RADIUS * (1.0 / hit.normal.y - 1.0) + 0.02
			for more: float in [0.0, 0.08, 0.2]:
				var feet: Vector3 = hit.position + Vector3.UP * (up + more)
				if _fits(feet) and not _within(feet) and not _buried(feet):
					here.append(nodes.size())
					nodes.append(feet)
					break
		if not here.is_empty():
			at[key] = here


func _hit(from: Vector3, to: Vector3, mask: int) -> Dictionary:
	_ray.from = from
	_ray.to = to
	_ray.collision_mask = mask
	return space.intersect_ray(_ray)


func _fits(feet: Vector3) -> bool:
	_shape.transform.origin = feet + Vector3.UP * Config.CAPSULE_HEIGHT * 0.5
	_shape.motion = Vector3.ZERO
	return space.intersect_shape(_shape, 1).is_empty()


## The shape query lets a body stand astride a thin skin at some depths, the motor doesn't: what crosses its axis is in it.
func _within(feet: Vector3) -> bool:
	return not _hit(feet + Vector3.UP * (Config.CAPSULE_HEIGHT - 0.05), feet + Vector3.UP * 0.1, Config.LAYER_WORLD).is_empty()


func _passes(from: Vector3, to: Vector3) -> bool:
	_shape.transform.origin = from + Vector3.UP * Config.CAPSULE_HEIGHT * 0.5
	_shape.motion = to - from
	return space.cast_motion(_shape)[1] >= 1.0


func _key(p: Vector3) -> Vector2i:
	return Vector2i(roundi(p.x / step), roundi(p.z / step))


func _links(n: int) -> Array[int]:
	var out: Array[int] = []
	var from := nodes[n]
	var key := _key(from)
	for side: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN, Vector2i(1, 1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(-1, -1)]:
		for m: int in at.get(key + side, []):
			var to := nodes[m]
			if to.y - from.y > UP:
				continue
			var high := maxf(from.y, to.y) + 0.05
			var a := Vector3(from.x, high, from.z)
			var b := Vector3(to.x, high, to.z)
			if (a.y - from.y < 0.4 or _passes(from, a)) and _passes(a, b) and (b.y - to.y < 0.4 or _passes(b, to)):
				out.append(m)
	return out


var _forward := {}
var _open := {}


## From the edge of the grid inward: what nobody can get to is nobody's trouble.
func _flood() -> Array:
	var queue: Array[int] = []
	for key: Vector2i in at:
		for side: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			if not cells.has(key + side):
				for n: int in at[key]:
					_open[n] = true
				break
	var seen := {}
	for n: int in _open:
		seen[n] = true
		queue.append(n)
	while not queue.is_empty():
		var n: int = queue.pop_back()
		_forward[n] = _links(n)
		for m: int in _forward[n]:
			if not seen.has(m):
				seen[m] = true
				queue.append(m)
	return seen.keys()


func _model_of(hit: Dictionary) -> String:
	var body: CollisionObject3D = hit.collider
	if body.has_meta(&"model"):
		return body.get_meta(&"model")
	var owner_: Node = body.shape_owner_get_owner(body.shape_find_owner(hit.shape))
	return owner_.get_meta(&"model", "?")


func _note(kind: String, model: String, where: Vector3, note: String) -> void:
	if _only and model != _only:
		return
	var places: Dictionary = found[kind].get_or_add(model, {})
	var place := Vector3i((where / PLACE).floor())
	if places.has(place):
		places[place][2] += 1
	else:
		places[place] = [where, note, 1]


## Under the skin of the rock: a cliff stops you from outside only, so the grid also finds room within it.
func _buried(feet: Vector3) -> bool:
	for h: float in [0.3, 0.9, 1.4]:
		var from := feet + Vector3.UP * h
		var hit := _hit(from, from + Vector3.UP * 60.0, SEEN)
		for i in 8:  # past what is sunk into the ground from above
			if hit.is_empty() or _model_of(hit) in SKIN:
				break
			from = hit.position + Vector3.UP * 0.01
			hit = _hit(from, from + Vector3.UP * 60.0, SEEN)
		if hit.is_empty() or _model_of(hit) not in SKIN:
			continue
		_ray.hit_back_faces = false
		var front := _hit(from, from + Vector3.UP * 60.0, SEEN)
		_ray.hit_back_faces = true
		if front.is_empty() or front.position.y > hit.position.y + 0.01:
			return true
	return false


func _look(feet: Vector3) -> void:
	var inside := {}
	for h in HEIGHTS:
		for dir: Vector3 in [Vector3(CORE, 0, 0), Vector3(0, 0, CORE)]:
			var middle := feet + Vector3.UP * h
			var hit := _hit(middle - dir, middle + dir, HARD)
			if not hit.is_empty():
				var model := _model_of(hit)
				if model not in GROUND:
					inside[model] = inside.get(model, hit.collider.get_meta(&"part") + " at") + (" %.1f" % h)
				break
	for model: String in inside:
		_note("through", model, feet, inside[model])

	for i in 8:
		var dir := Vector3.FORWARD.rotated(Vector3.UP, TAU * i / 8.0)
		var bare := {}
		for h in HEIGHTS:
			var from := feet + Vector3.UP * h
			var hit := _hit(from, from + dir * (Config.CAPSULE_RADIUS + 0.3), Config.LAYER_WORLD)
			if hit.is_empty() or hit.normal.y > cos(PlayerMotor.FLOOR_ANGLE):
				continue
			_ball.transform.origin = hit.position
			if space.intersect_shape(_ball, 1).is_empty():
				bare[_model_of(hit)] = bare.get(_model_of(hit), "") + (" %.1f" % h)
		for model: String in bare:
			_note("invisible", model, feet + dir * Config.CAPSULE_RADIUS, "at%s" % bare[model])

	var under := _hit(feet + Vector3.UP * 0.3, feet + Vector3.DOWN * 0.5, Config.LAYER_WORLD)
	if under.is_empty():
		return
	var over := _hit(feet + Vector3.UP * 0.42, under.position + Vector3.UP * FEET, HARD)
	if not over.is_empty():
		_note("feet", _model_of(over), feet, "%s sunk %.2f" % [over.collider.get_meta(&"part"), (over.position.y - under.position.y)])
		return
	# Boards with gaps between them hold a foot that finds one within half a stride.
	over = _hit(feet + Vector3.UP * 1.2, under.position + Vector3.UP * DEEP, DRIFT)
	if not over.is_empty():
		_note("feet", _model_of(over), feet, "waist-deep %.2f" % (over.position.y - under.position.y))
		return
	for off: Vector3 in [Vector3.ZERO, Vector3(0.12, 0, 0), Vector3(-0.12, 0, 0), Vector3(0, 0, 0.12), Vector3(0, 0, -0.12),
			Vector3(0.18, 0, 0.18), Vector3(-0.18, 0, 0.18), Vector3(0.18, 0, -0.18), Vector3(-0.18, 0, -0.18)]:
		if not _hit(under.position + off + Vector3.UP * FEET, under.position + off + Vector3.DOWN * FEET, SEEN).is_empty():
			return
	var below := _hit(under.position, under.position + Vector3.DOWN * 9.0, SEEN)
	_note("feet", _model_of(under), feet, "hangs %.2f" % (under.position.y - below.position.y if not below.is_empty() else 9.0))


## Whatever the grid says has no way out is tried with the motor before it counts.
func _traps(reached: Array, body: CharacterBody3D) -> void:
	var back := {}
	for n: int in _forward:
		for m: int in _forward[n]:
			back.get_or_add(m, []).append(n)
	var out := {}
	var queue: Array[int] = []
	for n: int in _open:
		out[n] = true
		queue.append(n)
	_spread(back, out, queue)
	var shut: Array[int] = []
	for n: int in reached:
		if not out.has(n):
			shut.append(n)
	print("%d places without a way out on the grid" % shut.size())
	for n in shut:
		if out.has(n):
			continue
		if _leaves(body, n, out):
			out[n] = true
			_spread(back, out, [n])
		else:
			var hit := _hit(nodes[n] + Vector3.UP * 0.2, nodes[n] + Vector3.DOWN, Config.LAYER_WORLD)
			_note("trap", _model_of(hit) if not hit.is_empty() else "?", nodes[n], "")


## The grid only knows ground to stand on. Whoever jumps or falls among ropes of ice can also be held between two of them with nothing
## under the feet, so people are dropped over everything built, pushed one way for a while, and then have to be able to leave.
func _drops(body: CharacterBody3D, count: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 20
	var keys := cells.keys()
	var tried := 0
	for i in count if not keys.is_empty() else 0:
		var key: Vector2i = keys[rng.randi() % keys.size()]
		var from := Vector3(key.x * step, maxf(cells[key], 0.0) + rng.randf_range(0.1, 1.5), key.y * step)
		if not _fits(from) or _buried(from):
			continue
		tried += 1
		var s := PlayerMotor.MotorState.new()
		s.pos = from
		var yaw := rng.randf() * TAU
		for t in 160:
			PlayerMotor.step(body, s, Vector2(0, -1), yaw, 0.0, 0)
		if not _gets_off(body, s):
			_shape.transform.origin = s.pos + Vector3.UP * Config.CAPSULE_HEIGHT * 0.5
			_shape.margin = 0.1
			var held := space.intersect_shape(_shape, 1)
			_shape.margin = 0.0
			_note("trap", _model_of(held[0]) if held else "?", s.pos, "dropped from (%.2f, %.2f, %.2f), %s" % [from.x, from.y, from.z, "stands" if s.grounded else "hangs"])
	print("%d people dropped" % tried)


func _gets_off(body: CharacterBody3D, held: PlayerMotor.MotorState) -> bool:
	for jump: int in [0, Config.B_JUMP]:
		for d in 12:
			var s := PlayerMotor.MotorState.new()
			s.pos = held.pos
			s.vel = held.vel
			for i in 60:
				PlayerMotor.step(body, s, Vector2(0, -1), TAU * d / 12.0, 0.0, jump if i % 20 < 10 else 0)
				if s.pos.distance_to(held.pos) > 1.2 and (s.grounded or s.pos.distance_to(held.pos) > 4.0):
					return true
	return false


func _spread(back: Dictionary, out: Dictionary, queue: Array[int]) -> void:
	while not queue.is_empty():
		for m: int in back.get(queue.pop_back(), []):
			if not out.has(m):
				out[m] = true
				queue.append(m)


func _leaves(body: CharacterBody3D, n: int, out: Dictionary) -> bool:
	for jump: int in [0, Config.B_JUMP]:
		for d in 12:
			var s := PlayerMotor.MotorState.new()
			s.pos = nodes[n]
			for i in 90:
				PlayerMotor.step(body, s, Vector2(0, -1), TAU * d / 12.0, 0.0, jump if i % 20 < 10 else 0)
				if i % 10 == 9:
					var key := _key(s.pos)
					if not cells.has(key):
						return true
					for m: int in at.get(key, []):
						if out.has(m) and absf(nodes[m].y - s.pos.y) < 0.3:
							return true
	return false


func _report(list: bool, took: int) -> void:
	var failures := 0
	for kind: String in found:
		var total := 0
		var lines: Array[String] = []
		for model: String in found[kind]:
			var places: Dictionary = found[kind][model]
			var allowed := 0
			for rule: Array in LEFT + OPEN + WIDE:  # the later one counts
				if rule[0] == kind and rule[1] == model:
					allowed = rule[2]
			total += places.size()
			if places.size() > allowed:
				failures += places.size() - allowed
			lines.append("  %s %-10s %-16s %4d places%s" % ["FAIL" if places.size() > allowed else "left", kind, model, places.size(), " (%d allowed)" % allowed if allowed else ""])
			if list or places.size() > allowed:
				var all := places.values()
				all.sort_custom(func(a: Array, b: Array) -> bool: return a[2] > b[2])
				for p: Array in all.slice(0, all.size() if list else 4):
					lines.append("         (%.2f, %.2f, %.2f) x%d %s" % [p[0].x, p[0].y, p[0].z, p[2], p[1]])
		print("%s: %d places" % [kind, total])
		for line in lines:
			print(line)
	print("%s: %d places more than allowed, %.0f s" % ["PASS" if failures == 0 else "FAIL", failures, took * 0.001])
	quit(1 if failures else 0)
