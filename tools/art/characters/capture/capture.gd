extends Node3D
# Renders the shots listed in the JSON file given after `--`. GLBs are loaded at run time, so no import step is needed.
var mat := ShaderMaterial.new()
var cache := {}
var pictures := {}
var stage: Node3D
var cam := Camera3D.new()
var env := Environment.new()

func _ready() -> void:
	var cfg: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	mat.shader = load("res://figure.gdshader")      # the game's own, copied by shots.py with the weather taken out
	if cfg.has("brush"):
		var im := Image.load_from_file(cfg.brush)
		im.generate_mipmaps()
		mat.set_shader_parameter("brush", ImageTexture.create_from_image(im))
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.87, 0.72)
	sun.light_energy = float(cfg.get("sun_energy", 0.50))
	sun.rotation_degrees = Vector3(-38, float(cfg.get("sun", 38)), 0)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 30
	add_child(sun)
	var we := WorldEnvironment.new()
	env.background_mode = Environment.BG_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.72, 0.735, 0.86)
	env.ambient_light_energy = float(cfg.get("ambient", 0.50))
	if cfg.has("sun_pitch"):
		sun.rotation_degrees.x = -float(cfg.sun_pitch)
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	we.environment = env
	add_child(we)
	add_child(cam)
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
		cache[path] = doc.generate_scene(st)      # once: a second call on the same state renames the bones
	return cache[path].duplicate()

func worn(own: BaseMaterial3D) -> ShaderMaterial:      # a hero with a picture of their own wears it, as Avatar.paint() does
	if own == null or own.albedo_texture == null:
		return mat
	if not pictures.has(own.albedo_texture):
		var m: ShaderMaterial = mat.duplicate()
		m.set_shader_parameter("painted", own.albedo_texture)
		m.set_shader_parameter("grain", 0.0)
		pictures[own.albedo_texture] = m
	return pictures[own.albedo_texture]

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

func attach(n: Node3D, a: Dictionary) -> void:
	var sk: Skeleton3D = find(n, "Skeleton3D")      # placed by hand: the pose is frozen, so no BoneAttachment3D is needed
	sk.force_update_all_bone_transforms()
	var m := model(a.model)
	paint(m)
	stage.add_child(m)
	m.global_transform = sk.global_transform * sk.get_bone_global_pose(sk.find_bone(a.bone))
	m.scale *= float(a.get("scale", 1))      # a sidearm is held smaller than it was made
	pose(m, a.get("clip", ""), float(a.get("time", 0)))
	for b in a.get("attach", []):          # an arrow on the string of the bow
		attach(m, b)

func v3(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])

func shot(s: Dictionary) -> void:
	if stage:
		stage.queue_free()
		await get_tree().process_frame
	stage = Node3D.new()
	add_child(stage)
	env.background_color = Color(s.get("bg", "#a3aeca"))
	var sz: Array = s.size
	get_window().size = Vector2i(sz[0], sz[1])
	if s.get("ground", true):
		var g := MeshInstance3D.new()
		var pm := PlaneMesh.new()
		pm.size = Vector2(80, 80)
		g.mesh = pm
		var gm := ShaderMaterial.new()
		gm.shader = Shader.new()
		gm.shader.code = "shader_type spatial; render_mode specular_disabled, ambient_light_disabled; uniform vec3 c : source_color; void fragment(){ ALBEDO = c; } void light(){ DIFFUSE_LIGHT += mix(vec3(0.55, 0.60, 0.78), vec3(1.0), ATTENUATION); }"
		gm.set_shader_parameter("c", Color(s.get("ground_color", "#a3aeca")))
		g.material_override = gm
		stage.add_child(g)
	for it in s.items:
		var n := model(it.model)
		stage.add_child(n)
		paint(n)
		for k in it.get("shapes", {}):          # blink and talk, for those with a face that moves
			var body: MeshInstance3D = find(n, "MeshInstance3D")
			body.set_blend_shape_value(body.find_blend_shape_by_name(k), float(it.shapes[k]))
		n.position = v3(it.get("pos", [0, 0, 0]))
		n.rotation_degrees.y = float(it.get("yaw", 0))
		if it.get("quat") != null:
			n.quaternion = Quaternion(it.quat[0], it.quat[1], it.quat[2], it.quat[3])
		if it.has("show"):                  # how a chest is shut: one of these at a time
			for own: String in ["Ice", "Lock", "Runes", "Hum"]:
				(n.find_child(own, true, false) as Node3D).visible = own == it.show
		if it.has("turn"):
			(n.find_child(it.turn.node, true, false) as Node3D).rotation_degrees.x = float(it.turn.x)
		n.scale = Vector3.ONE * float(it.get("scale", 1))
		pose(n, it.get("clip", ""), float(it.get("time", 0)))
		for a in it.get("attach", []):
			attach(n, a)
	for q in s.get("prims", []):          # stand-ins for a mount's back and for a seat
		var mi := MeshInstance3D.new()
		if q.kind == "barrel":
			var cy := CapsuleMesh.new()
			cy.radius = 0.5
			cy.height = 2.0
			mi.mesh = cy
			mi.rotation_degrees.x = 90
		else:
			mi.mesh = BoxMesh.new()
		var piv := Node3D.new()
		piv.position = v3(q.pos)
		piv.rotation_degrees.y = float(q.get("yaw", 0))
		piv.scale = v3(q.size)
		piv.add_child(mi)
		stage.add_child(piv)
		var pmat := StandardMaterial3D.new()
		pmat.albedo_color = Color(q.get("color", "#c9cdd8"))
		mi.material_override = pmat
	var c: Dictionary = s.cam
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
	get_viewport().get_texture().get_image().save_png(s.out)
	print("shot ", s.out)
