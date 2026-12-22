extends SceneTree
# Builds the valley from valley_layout.json the way a game would (chunked multimeshes, near/lod) and writes PNGs.
# args after --: out=<dir> shots=<name,name|all> [cam=x,y,z,tx,ty,tz,name] [figure=0|1]
const M := "res://assets/models/"
const MAT := "res://assets/materials/"
var layout: Dictionary
var world: Node3D
var cam: Camera3D
var cache := {}
var opts := {}
var chunks: Array = []
var fig: Node3D

func mat_for(k: String) -> Material:
	var n := "paint"
	if k.begins_with("spruce"): n = "spruce"
	elif k.begins_with("birch"): n = "birch"
	elif k == "grass_tuft" or k == "shrub_a" or k == "berry_a": n = "grass"
	elif k == "terrain" or k == "outer": n = "snow_terrain"
	elif k == "backdrop": n = "backdrop"
	var m: ShaderMaterial = load(MAT + n + ".tres")
	if k == "grass_tuft":
		var mm := m.duplicate()
		return mm
	return m

func apply(n: Node, k: String, shadow := true) -> void:
	if n is MeshInstance3D:
		n.material_override = load(MAT + "ice.tres") if String(n.name).begins_with("Ice") else mat_for("paint" if n.name == "Tracks" else k)
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for c in n.get_children(): apply(c, k, shadow)

func first_mesh(n: Node) -> Mesh:
	if n is MeshInstance3D: return n.mesh
	for c in n.get_children():
		var r := first_mesh(c)
		if r: return r
	return null

func put(k: String, pos := Vector3.ZERO, yaw := 0.0, shadow := true) -> Node3D:
	var s: Node3D = load(M + k + ".glb").instantiate()
	apply(s, k, shadow)
	s.position = pos
	s.rotation.y = yaw
	world.add_child(s)
	return s

func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=", true, 1)
		if kv.size() == 2: opts[kv[0]] = opts.get(kv[0], "") + ("" if not opts.has(kv[0]) else ";") + kv[1]
	run()

func scatter(k: String, items: Array, near: float) -> void:
	var by := {}
	for it in items:
		var c := Vector2i(floori(it[0] / 36.0), floori(it[2] / 36.0))
		if not by.has(c): by[c] = []
		by[c].append(it)
	var has_lod := ResourceLoader.exists(M + k + "_lod.glb")
	for c in by:
		for lod in ([0, 1] if has_lod else [0]):
			var kk: String = k + ("_lod" if lod else "")
			if not cache.has(kk): cache[kk] = first_mesh(load(M + kk + ".glb").instantiate())
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = cache[kk]
			mm.instance_count = by[c].size()
			for i in by[c].size():
				var it: Array = by[c][i]
				mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, it[3]).scaled(Vector3.ONE * it[4]), Vector3(it[0], it[1], it[2])))
			var mi := MultiMeshInstance3D.new()
			mi.multimesh = mm
			mi.material_override = mat_for(k)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if lod == 0 and k != "grass_tuft" else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			world.add_child(mi)
			chunks.append([mi, Vector3(c.x * 36.0 + 18, 0, c.y * 36.0 + 18), lod, near, has_lod, k])

func set_lod(p: Vector3) -> void:
	for c in chunks:
		var d := Vector2(p.x - c[1].x, p.z - c[1].z).length()
		if c[4]: c[0].visible = (d < c[3]) == (c[2] == 0)
		elif c[5] in ["grass_tuft", "shrub_a", "berry_a"]: c[0].visible = d < 110.0

func run() -> void:
	await process_frame
	world = Node3D.new()
	root.add_child(world)
	world.add_child(load(MAT + "winter_light.tscn").instantiate())
	layout = JSON.parse_string(FileAccess.get_file_as_string("res://valley_layout.json"))
	put("terrain", Vector3.ZERO, 0.0, false)
	put("ice", Vector3.ZERO, 0.0, false)
	put("outer", Vector3.ZERO, 0.0, false)
	put("backdrop", Vector3.ZERO, 0.0, false)
	for s in layout["static"]:
		put(s["model"], Vector3(s["pos"][0], s["pos"][1], s["pos"][2]), s["yaw"])
	for k in layout["scatter"]:
		scatter(k, layout["scatter"][k]["items"], 72.0)
	var sp: Dictionary = layout["spots"]
	for q in [["clue_cabin", "journal"], ["clue_relay_a", "tape"], ["clue_relay_b", "radio"], ["clue_archive_a", "crystal_prism"], ["clue_archive_b", "map_note"], ["clue_storage", "ledger"], ["clue_refuge", "map_note"], ["clue_woods", "satchel"]]:
		if sp.has(q[0]): put(q[1], Vector3(sp[q[0]][0], sp[q[0]][1], sp[q[0]][2]), sp[q[0]][3])
	cam = Camera3D.new()
	cam.near = 0.1
	cam.far = 4000.0
	cam.fov = 44.5
	root.add_child(cam)
	cam.make_current()
	# scale figure: 1.7 m capsule-ish stand-in, only for composition checks
	if opts.get("figure", "0") == "1":
		fig = MeshInstance3D.new()
		var cm := CapsuleMesh.new()
		cm.radius = 0.26
		cm.height = 1.62
		fig.mesh = cm
		var sm := StandardMaterial3D.new()
		sm.albedo_color = Color("b6503a")
		fig.material_override = sm
		world.add_child(fig)
	if opts.get("mood", "") == "dusk":
		var env: Environment = world.get_child(0).get_node("WorldEnvironment").environment
		var sun: DirectionalLight3D = world.get_child(0).get_node("Sun")
		env.ambient_light_color = Color(0.50, 0.52, 0.83)
		env.ambient_light_energy = 0.62
		env.fog_light_color = Color(0.52, 0.46, 0.70)
		sun.light_color = Color(1.0, 0.55, 0.36)
		sun.light_energy = 0.10
		var sky: ShaderMaterial = env.sky.sky_material
		for q in [["zenith", Color(0.26, 0.30, 0.55)], ["body", Color(0.47, 0.41, 0.66)], ["band", Color(0.93, 0.52, 0.53)], ["band_sun", Color(1.0, 0.60, 0.42)], ["ground", Color(0.42, 0.40, 0.62)], ["cloud_lit", Color(0.96, 0.55, 0.54)], ["cloud_shade", Color(0.45, 0.35, 0.58)]]:
			sky.set_shader_parameter(q[0], q[1])
		var bd: ShaderMaterial = load(MAT + "backdrop.tres")
		bd.set_shader_parameter("tint", Color(0.62, 0.54, 0.74))
	var shots := {}
	var f := FileAccess.open("res://shots.json", FileAccess.READ)
	if f: shots = JSON.parse_string(f.get_as_text())
	var want: String = opts.get("shots", "all")
	var list := []
	if want != "none":
		for n in shots:
			if want == "all" or n in want.split(","): list.append([n, shots[n]])
	for c in opts.get("cam", "").split(";", false):
		var p: PackedStringArray = c.split(",")
		list.append([p[6], [float(p[0]), float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5])]])
	for s in list:
		var v: Array = s[1]
		cam.position = Vector3(v[0], v[1], v[2])
		cam.look_at(Vector3(v[3], v[4], v[5]))
		set_lod(cam.position)
		if fig:
			var d := -cam.global_basis.z
			d.y = 0
			fig.position = cam.position + d.normalized() * 3.8 - Vector3(0, 1.25, 0)
		for i in 4: await process_frame
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		img.save_png(opts.get("out", "user://") + "/" + s[0] + ".png")
		print("SHOT %s tris=%d draws=%d" % [s[0], RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	quit()
