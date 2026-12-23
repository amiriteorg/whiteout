extends SceneTree
## What is drawn behind the dark before the valley opens (Warmup): one of each make of mesh, so that nothing is lit for the first time in a fight.
## tools/godot.sh --headless --path game -s ../tests/unit/warmed.gd

var checks := 0
var failures := 0


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print(" ok   " if ok else " FAIL ", what)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var top := Node3D.new()
	root.add_child(top)
	var paint: Material = load("res://assets/materials/paint.tres")
	var bare := _rock(false)
	var tinted := _rock(true)
	for mesh: Mesh in [bare, bare, tinted, tinted, bare]:
		var one := MeshInstance3D.new()
		one.mesh = mesh
		one.material_override = paint
		top.add_child(one)
	check(Warmup._makes(top).size() == 2, "the same paint on two makes of mesh is two things, however many of each there are")
	(top.get_child(4) as MeshInstance3D).material_override = load("res://assets/materials/ice.tres")
	check(Warmup._makes(top).size() == 3, "another paint on the same mesh is another")
	var many := MultiMeshInstance3D.new()
	many.multimesh = MultiMesh.new()
	many.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	many.multimesh.mesh = bare
	many.multimesh.instance_count = 300
	many.material_override = paint
	top.add_child(many)
	check(Warmup._makes(top).size() == 4, "and so is the same mesh by the hundred")
	var figure := Avatar.rig("sentinel").instantiate()
	top.add_child(figure)
	var skinned := Warmup._makes(top).filter(func(g: GeometryInstance3D) -> bool: return g is MeshInstance3D and (g as MeshInstance3D).skin != null)
	check(not skinned.is_empty(), "a figure with bones is one of them")
	var me := Warmup.new()
	root.add_child(me)
	var at := Vector3(2, 0, 0)
	var ok := true
	for one: GeometryInstance3D in Warmup._makes(top):
		var like := me._likeness(one, at)
		var box := like.transform * ((like as MeshInstance3D).mesh if like is MeshInstance3D else (like as MultiMeshInstance3D).multimesh.mesh).get_aabb()
		ok = ok and box.get_longest_axis_size() < 0.11 and box.get_center().distance_to(at) < 0.01 and not like.visible
		ok = ok and like.material_override == one.material_override
		if one in skinned:
			ok = ok and like.get_node_or_null((like as MeshInstance3D).skeleton) is Skeleton3D
		if like is MultiMeshInstance3D:
			ok = ok and (like as MultiMeshInstance3D).multimesh.instance_count == 1
	check(ok, "each is shown once, no larger than a thumb, where the lamp is, on its own bones")
	print("%s %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _rock(tint: bool) -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for p: Vector3 in [Vector3.ZERO, Vector3(3, 0, 0), Vector3(0, 40, 1)]:
		tool.set_normal(Vector3.UP)
		if tint:
			tool.set_color(Color.RED)
		tool.add_vertex(p)
	return tool.commit()
