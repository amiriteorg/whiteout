extends Node3D
# Renders the shots listed in the JSON file given after `--` with the game's own material and the "clear" light of atmosphere.gd.
var mat: ShaderMaterial
var cache := {}
var stage: Node3D
var cam := Camera3D.new()
var env := Environment.new()
var sun := DirectionalLight3D.new()
var snow := ArrayMesh.new()
const LIGHT := {
	"clear": [Color(1.00, 0.73, 0.32), 0.130, Color(0.650, 0.675, 0.875), 1.0, "#cfc3dd"],
	"dusk": [Color(1.00, 0.44, 0.25), 0.153, Color(0.489, 0.489, 0.795), 0.78, "#8b76a8"],
	"night": [Color(0.55, 0.71, 1.00), 0.077, Color(0.333, 0.440, 0.755), 0.62, "#2b3d6b"],
}


func _ready() -> void:
	var cfg: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	mat = load("res://assets/materials/character.tres")
	mat.set_shader_parameter("brush", ImageTexture.create_from_image(Image.load_from_file(cfg.brush)))
	sun.shadow_enabled = true
	sun.light_specular = 0.0
	sun.shadow_bias = 0.09
	sun.shadow_normal_bias = 1.4
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	add_child(sun)
	var we := WorldEnvironment.new()
	env.background_mode = Environment.BG_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	we.environment = env
	add_child(we)
	add_child(cam)
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	var e := 400.0
	a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-e, 0, -e), Vector3(e, 0, -e), Vector3(e, 0, e), Vector3(-e, 0, e)])
	a[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.UP, Vector3.UP, Vector3.UP, Vector3.UP])
	var c := Color("#dcd8e6").srgb_to_linear()
	a[Mesh.ARRAY_COLOR] = PackedColorArray([c, c, c, c])
	a[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	snow.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	for s in cfg.shots:
		await shot(s)
	for k in cache:
		cache[k].free()
	get_tree().quit()


func model(path: String) -> Node3D:
	if not cache.has(path):
		var doc := GLTFDocument.new()
		var st := GLTFState.new()
		var e := doc.append_from_file(path, st)
		assert(e == OK)
		cache[path] = doc.generate_scene(st, 60)
	return cache[path].duplicate()


func worn(own: BaseMaterial3D) -> ShaderMaterial:      # an animal with a picture of its own wears it, as Creatures.coat() does
	if own == null or own.albedo_texture == null:
		return mat
	var m: ShaderMaterial = mat.duplicate()
	m.set_shader_parameter("painted", own.albedo_texture)
	m.set_shader_parameter("grain", 0.0)
	return m


func paint(n: Node) -> void:
	if n is MeshInstance3D:
		n.material_override = worn(n.mesh.surface_get_material(0) as BaseMaterial3D)
	for c in n.get_children():
		paint(c)


func find(n: Node, cls: String) -> Node:
	if n.is_class(cls):
		return n
	for c in n.get_children():
		var r := find(c, cls)
		if r:
			return r
	return null


func pose(n: Node3D, clip: String, t: float) -> void:
	var ap: AnimationPlayer = find(n, "AnimationPlayer")
	if ap and clip != "":
		ap.play(clip)
		ap.seek(t, true)
		ap.pause()


func v3(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


# A stand-in rider: the scout with hips on the seat, bent into the saddle by hand (the real `ride` clip is made elsewhere).
func rider(n: Node3D, r: Dictionary) -> void:
	var sk: Skeleton3D = find(n, "Skeleton3D")
	sk.force_update_all_bone_transforms()
	var at := sk.global_transform * sk.get_bone_global_pose(sk.find_bone("seat"))
	var m := model(r.model)
	paint(m)
	stage.add_child(m)
	pose(m, "idle", 0.0)
	var h: Skeleton3D = find(m, "Skeleton3D")
	find(m, "AnimationPlayer").active = false
	var lean := float(r.get("lean", 8))
	var set_rot := func(b: String, e: Vector3) -> void:
		h.set_bone_pose_rotation(h.find_bone(b), Quaternion.from_euler(e * PI / 180.0))
	set_rot.call("hips", Vector3(lean * 0.5, 0, 0))
	set_rot.call("spine", Vector3(lean * 0.5, 0, 0))
	set_rot.call("chest", Vector3(lean * 0.5, 0, 0))
	set_rot.call("neck", Vector3(-lean * 0.4, 0, 0))
	set_rot.call("head", Vector3(-lean * 0.5, 0, 0))
	var sp := float(r.get("spread", 38))
	for s in [1.0, -1.0]:
		var k := "l" if s > 0 else "r"
		set_rot.call("upper_leg_" + k, Vector3(-48, 0, s * sp))
		set_rot.call("lower_leg_" + k, Vector3(58, 0, -s * sp * 0.55))
		set_rot.call("foot_" + k, Vector3(-8, 0, 0))
		set_rot.call("upper_arm_" + k, Vector3(-46, 0, 0))
		set_rot.call("lower_arm_" + k, Vector3(-38, 0, 0))
	h.force_update_all_bone_transforms()
	m.global_transform = at * Transform3D(Basis.IDENTITY, -h.get_bone_global_pose(h.find_bone("hips")).origin)


func shot(s: Dictionary) -> void:
	if stage:
		stage.queue_free()
		await get_tree().process_frame
	stage = Node3D.new()
	add_child(stage)
	var L: Array = LIGHT[s.get("light", "clear")]
	sun.light_color = L[0]
	sun.light_energy = L[1]
	env.ambient_light_color = L[2]
	env.ambient_light_energy = L[3]
	env.background_color = Color(s.get("bg", L[4]))
	sun.directional_shadow_max_distance = float(s.get("shadow", 60))
	sun.basis = Basis.looking_at(-v3(s.get("sun", [-0.80661, 0.40674, 0.42888])))
	var sz: Array = s.size
	get_window().size = Vector2i(sz[0], sz[1])
	if s.get("ground", true):
		var g := MeshInstance3D.new()
		g.mesh = snow
		g.material_override = load("res://assets/materials/ground.tres")
		stage.add_child(g)
	for it in s.items:
		var n := model(it.model)
		stage.add_child(n)
		paint(n)
		n.position = v3(it.get("pos", [0, 0, 0]))
		n.rotation_degrees = Vector3(float(it.get("pitch", 0)), float(it.get("yaw", 0)), float(it.get("roll", 0)))
		n.scale = Vector3.ONE * float(it.get("scale", 1))
		pose(n, it.get("clip", ""), float(it.get("time", 0)))
		if it.has("rider"):
			rider(n, it.rider)
	var c: Dictionary = s.cam
	cam.far = 900.0
	if c.has("ortho"):
		cam.projection = Camera3D.PROJECTION_ORTHOGONAL
		cam.size = float(c.ortho)
	else:
		cam.projection = Camera3D.PROJECTION_PERSPECTIVE
		cam.fov = float(c.get("fov", 40))
	cam.position = v3(c.pos)
	cam.look_at(v3(c.target), Vector3.UP)
	for i in 4:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var im := get_viewport().get_texture().get_image()
	if String(s.out).ends_with(".jpg"):
		im.save_jpg(s.out, float(s.get("quality", 0.86)))
	else:
		im.save_png(s.out)
	print("shot ", s.out)
