class_name CloseTrees
extends Node3D
## The nearest trees in full. The valley's trees stand in cells of one mesh each, too coarse a grid to give only the closest few their finer model
## (<model>_near.glb). So the nearest are taken out of their cells one by one and drawn here, and put back exactly as they were when the player walks on.
## For the eye only: the server never makes one, and trunks and positions are the layout's.

const IN := 25.0  # metres: from here a tree is drawn in full
const OUT := 29.0  # and it goes back into its cell from here
const MOST := 16  # in full at once, whatever stands about
const LEAST := 6  # on the light settings
const LIGHT := 0.7  # the detail (WorldBuilder.set_detail) below which those begin: "Light" in the settings is 0.62, "Medium" 0.85
const SWAPS := 3  # a tick
const TICK := 0.1
const GRID := 32.0
const GONE := Transform3D(Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO), Vector3.ZERO)


class Stand:
	var cell: MultiMesh
	var index: int
	var home: Transform3D  # in its cell
	var at: Transform3D  # in the world
	var kind: String


var most := MOST
var trees := {}  # Vector2i -> Array[Stand]
var full: Array[Stand] = []  # those out of their cells now
var kinds := {}  # model -> MultiMeshInstance3D
var wait := 0.0
var last := Vector3.INF


## Null where nobody looks (a server, a test without a screen) or no kind of tree has a fine model.
static func add(world: WorldBuilder.World) -> CloseTrees:
	if DisplayServer.get_name() == "headless":
		return null
	var me := CloseTrees.new()
	me.name = "CloseTrees"
	for cell in world.near_nodes:
		me._take(cell)
	if me.kinds.is_empty():
		me.free()
		return null
	world.root.add_child(me)
	return me


func _take(cell: MultiMeshInstance3D) -> void:
	var model := String(cell.get_meta(&"model", ""))
	if not ResourceLoader.exists(WorldBuilder.MODELS % (model + "_near")):
		return
	if not kinds.has(model):
		var source := WorldBuilder._first_mesh(model + "_near")
		var node := MultiMeshInstance3D.new()
		node.name = model
		node.multimesh = MultiMesh.new()
		node.multimesh.transform_format = MultiMesh.TRANSFORM_3D
		node.multimesh.mesh = source.mesh
		node.multimesh.instance_count = MOST
		node.multimesh.visible_instance_count = 0
		node.material_override = source.material_override
		source.free()
		add_child(node)
		kinds[model] = node
	for i in cell.multimesh.instance_count:
		var t := Stand.new()
		t.cell = cell.multimesh
		t.index = i
		t.home = t.cell.get_instance_transform(i)
		t.at = Transform3D(t.home.basis, t.home.origin + cell.position)
		t.kind = model
		trees.get_or_add(_key(t.at.origin), []).append(t)


static func _key(p: Vector3) -> Vector2i:
	return Vector2i(floori(p.x / GRID), floori(p.z / GRID))


func set_detail(amount: float) -> void:
	most = LEAST if amount < LIGHT else MOST


func _process(delta: float) -> void:
	wait -= delta
	var cam := get_viewport().get_camera_3d()
	if wait > 0.0 or cam == null:
		return
	wait = TICK
	var eye := cam.global_position
	tend(eye, SWAPS if last.distance_to(eye) < 12.0 else MOST * 2)  # a cut or the first look: nobody sees them change
	last = eye


## Every tree back in its cell.
func put_back() -> void:
	for t in full:
		t.cell.set_instance_transform(t.index, t.home)
	full.clear()
	for kind: String in kinds:
		_draw_kind(kind)


## Brings the full trees in line with who stands nearest to `eye`, `swaps` at most.
func tend(eye: Vector3, swaps: int) -> void:
	var reach: Array = []  # [distance, tree], nearest first; those already in full keep their place until they are clearly farther
	var key := _key(eye)
	for x in [-1, 0, 1]:
		for z in [-1, 0, 1]:
			for t: Stand in trees.get(key + Vector2i(x, z), []):
				var d := t.at.origin.distance_to(eye)
				if d < IN:
					reach.append([d - (OUT - IN if t in full else 0.0), t])
				elif d < OUT and t in full:
					reach.append([d - (OUT - IN), t])
	reach.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var wanted: Array = reach.slice(0, most).map(func(r: Array) -> Stand: return r[1])
	var changed := {}
	for t: Stand in full.duplicate():
		if swaps > 0 and t not in wanted:
			full.erase(t)
			t.cell.set_instance_transform(t.index, t.home)
			changed[t.kind] = true
			swaps -= 1
	for t: Stand in wanted:
		if swaps > 0 and full.size() < most and t not in full:
			full.append(t)
			t.cell.set_instance_transform(t.index, Transform3D(GONE.basis, t.home.origin))
			changed[t.kind] = true
			swaps -= 1
	for kind: String in changed:
		_draw_kind(kind)


func _draw_kind(kind: String) -> void:
	var node: MultiMeshInstance3D = kinds[kind]
	var n := 0
	var box := AABB()
	for t in full:
		if t.kind == kind:
			node.multimesh.set_instance_transform(n, t.at)
			var one := t.at * node.multimesh.mesh.get_aabb()
			box = one if n == 0 else box.merge(one)
			n += 1
	node.multimesh.visible_instance_count = n
	node.custom_aabb = box.grow(0.5)  # the wind moves them a little
