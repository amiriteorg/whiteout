class_name Hearths
extends Node3D
## The fire in every fire pit and standing lantern of the valley: tongues, a halo, embers and smoke. Lamps says where they burn; the light they
## throw on the snow is Atmosphere's. Each neighbourhood is a few MultiMeshes and the shaders do all that moves, so this costs a handful of draws
## and no script. By day the fires burn low and the lanterns are out.

const CELL := 150.0  # metres a neighbourhood is across
const SEEN := {"flame": 130.0, "air": 340.0}  # from its middle; a halo is what one steers by

var _world: WorldBuilder.World
var _sky: Atmosphere
var _flame := ShaderMaterial.new()
var _air := ShaderMaterial.new()
var _meshes := {}  # kind -> [tongues, air]
var _camps: Array[OmniLight3D] = []  # the lamps of the country beyond the rim, which is made anew with every game
var _dark := -1.0
var _pursuer := Vector4(0, 0, 0, -1)


func setup(world: WorldBuilder.World, sky: Atmosphere) -> void:
	_world = world
	_sky = sky
	_flame.shader = load("res://assets/materials/flame.gdshader")
	_air.shader = load("res://assets/materials/hearth_air.gdshader")
	for paint: ShaderMaterial in [_flame, _air]:
		paint.set_shader_parameter("reach", Atmosphere.FEAR_LAMPS)
	_meshes = {"fire": [_fire(), _around(8, 4)], "lantern": [_wick(), _around(0, 0)]}
	for model: String in Lamps.FLAMES:
		if Lamps.FLAMES[model].size() > 3 and world.root.has_node(model):
			_clear(world.root.get_node(model), Lamps.FLAMES[model][0], Lamps.FLAMES[model][3])
	rebuild()


## Anew, because the camps beyond the rim are somewhere else.
func rebuild() -> void:
	if _world == null:
		return
	for lamp in _camps:
		_world.lamps.erase(lamp)
		lamp.queue_free()
	_camps.clear()
	for node in get_children():
		if node is MultiMeshInstance3D:
			node.free()
	if _world.wilds_root != null and _world.root.has_node("backdrop"):
		for node: Node in _world.wilds_root.get_children():
			var model := node.scene_file_path.get_file().get_basename()
			if model in ["firepit", "lantern"] and node is Node3D:
				Lamps.add(self, model, node, (node as Node3D).transform, _camps)
	_world.lamps.append_array(_camps)
	var cells := {}
	for lamp in _world.lamps:
		if lamp.has_meta(&"flame"):
			var flame: Array = lamp.get_meta(&"flame")
			var at: Transform3D = flame[0]
			cells.get_or_add([flame[1], floori(at.origin.x / CELL), floori(at.origin.z / CELL)], []).append(at)
	for key: Array in cells:
		var middle := Vector3.ZERO
		for at: Transform3D in cells[key]:
			middle += at.origin / cells[key].size()
		_put(_meshes[key[0]][0], _flame, cells[key], middle, key[0], SEEN.flame)
		_put(_meshes[key[0]][1], _air, cells[key], middle, key[0], SEEN.air)


func _put(mesh: Mesh, paint: Material, places: Array, middle: Vector3, kind: String, seen: float) -> void:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true  # without them this renderer multiplies what the mesh says by nothing
	many.use_custom_data = true
	many.mesh = mesh
	many.instance_count = places.size()
	var room := AABB()
	for i in places.size():
		var at: Transform3D = places[i]
		at.origin -= middle
		many.set_instance_transform(i, at)
		many.set_instance_color(i, Color.WHITE)
		many.set_instance_custom_data(i, Color(float(kind == "lantern"), fposmod(places[i].origin.x * 0.37 + places[i].origin.z * 0.61, 1.0), 0, 0))
		room = AABB(at.origin, Vector3.ZERO) if i == 0 else room.expand(at.origin)
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	node.material_override = paint
	node.position = middle
	node.custom_aabb = room.grow(5.0)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_end = seen + room.get_longest_axis_size() * 0.5
	add_child(node)


func _process(_delta: float) -> void:
	if _sky == null:
		return
	var dark := snappedf(clampf(maxf(_sky.now.night, _sky.inside * 0.35), 0.0, 1.0), 0.01)
	if dark != _dark:
		_dark = dark
		_flame.set_shader_parameter("dark", dark)
		_air.set_shader_parameter("dark", dark)
	var near := _sky.fear_at != Vector3.INF and _sky.fear > 0.0
	var pursuer := Vector4(_sky.fear_at.x, _sky.fear_at.y, _sky.fear_at.z, _sky.fear) if near else Vector4.ZERO
	if pursuer != _pursuer:
		_pursuer = pursuer
		_flame.set_shader_parameter("pursuer", pursuer)
		_air.set_shader_parameter("pursuer", pursuer)


## A big tongue among smaller ones, no two of a size.
static func _fire() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_tongue(st, Vector3(0.02, 0, 0), 1.12, 0.29, 0.0)
	for i in 5:
		var a := i * TAU / 5.0 + 0.4
		_tongue(st, Vector3(cos(a) * 0.24, -0.02, sin(a) * 0.24), [0.62, 0.46, 0.70, 0.40, 0.55][i], [0.17, 0.14, 0.16, 0.15, 0.17][i], 0.13 + i * 0.17)
	return st.commit()


## One flame, and the glass that is dark without it (tools/art/kit.py, lantern).
static func _wick() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_tongue(st, Vector3.UP * 0.01, 0.17, 0.038, 0.3)
	st.set_color(Color(0, 0, 1))
	for i in 6:
		var a := Vector3(cos(i * TAU / 6.0), 0, sin(i * TAU / 6.0))
		var b := Vector3(cos((i + 1) * TAU / 6.0), 0, sin((i + 1) * TAU / 6.0))
		var p := [a * 0.099 + Vector3.DOWN * 0.04, b * 0.099 + Vector3.DOWN * 0.04, b * 0.091 + Vector3.UP * 0.19, a * 0.091 + Vector3.UP * 0.19]
		st.set_normal((a + b).normalized())
		for k: int in [0, 2, 1, 0, 3, 2]:
			st.add_vertex(p[k])
	return st.commit()


## Six-sided, widest a third of the way up. Its normals are round; the shader cuts them into tones.
static func _tongue(st: SurfaceTool, foot: Vector3, height: float, wide: float, own: float) -> void:
	var rows := [[0.0, 0.60], [0.22, 1.0], [0.52, 0.72], [0.78, 0.30], [1.0, 0.0]]
	var lean := Vector3(sin(own * 40.0 + 1.0), 0, cos(own * 40.0 + 1.0)) * wide * 0.9  # and none of them is straight
	for r in rows.size() - 1:
		for i in 6:
			var corners := [[i, rows[r], r], [i + 1, rows[r], r], [i + 1, rows[r + 1], r + 1], [i, rows[r + 1], r + 1]]
			for k: int in [0, 2, 1, 0, 3, 2]:
				var a: float = corners[k][0] * TAU / 6.0 + corners[k][2] * 0.35
				var out := Vector3(cos(a), 0, sin(a))
				st.set_color(Color(corners[k][1][0], own, 0))
				st.set_normal((out + Vector3.UP * 0.25).normalized())
				var y: float = corners[k][1][0]
				st.add_vertex(foot + out * wide * corners[k][1][1] + Vector3.UP * height * y + lean * sin(y * 5.0) * y)


## The quads of hearth_air.gdshader: a halo, then so many embers and so many puffs.
static func _around(embers: int, puffs: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in puffs + embers + 1:
		var kind := 2.0 if i < puffs else (1.0 if i < puffs + embers else 0.0)
		var own := (i + 0.5) / maxf(puffs, 1.0) if i < puffs else fposmod((i - puffs) * 0.618, 1.0)
		for corner: Vector2 in [Vector2(0, 0), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0), Vector2(0, 1), Vector2(1, 1)]:
			st.set_uv(corner)
			st.set_uv2(Vector2(kind, own))
			st.add_vertex(Vector3.UP * (0.0 if kind > 0.5 else (0.45 if embers > 0 else 0.08)))
	return st.commit()


## Some models were built with a stiff flame in them. Its points are drawn together in the embers, so that the one that moves can also go out.
static func _clear(model: Node, at: Vector3, reach: Vector2) -> void:
	for node: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := node.mesh as ArrayMesh
		if mesh == null:
			continue
		for surface in mesh.get_surface_count():
			var arrays := mesh.surface_get_arrays(surface)
			if arrays[Mesh.ARRAY_COLOR] == null:
				continue
			var packed := mesh.surface_get_format(surface) & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES != 0
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var colours: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
			for i in points.size():
				var off := node.transform * points[i] - at
				if colours[i].a > 0.5 or Vector2(off.x, off.z).length() > reach.x or off.y < -0.1 or off.y > reach.y:
					continue
				var to := node.transform.affine_inverse() * (at + Vector3.UP * 0.05)
				var bytes := PackedByteArray()
				if packed:
					var box := mesh.get_aabb()
					to = (to - box.position) / box.size
					bytes.resize(6)
					for axis in 3:
						bytes.encode_u16(axis * 2, clampi(roundi(to[axis] * 65535.0), 0, 65535))
				else:
					bytes = PackedVector3Array([to]).to_byte_array()
				mesh.surface_update_vertex_region(surface, i * (8 if packed else 12), bytes)
