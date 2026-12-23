extends SceneTree
# Photographs models inside the real game project: its materials, its Atmosphere (clear, dusk, night), its lamps in front of whatever glows warm.
# tools/godot.sh --path game --rendering-method gl_compatibility --script <this file> -- shots.json
# {"shots": [{"out", "size": [w, h], "mood", "ground": "snow|ice|none", "items": [{"model": path, "pos", "yaw", "scale", "hide": [names], "turn": {node: [x, y, z] degrees}}],
#             "cave": layout.json of an indoor place: its air, lamps, pool and shaft of daylight replace the valley's,
#             "cam": {"pos", "target", "fov"} | {"icon": {"yaw", "pitch", "roll"}, "margin"}, "sun": degrees, "clear": true}]}
var stage: Node3D
var cam := Camera3D.new()
var air: Atmosphere
var cache := {}
var paint_: Material = load("res://assets/materials/paint.tres")
var soft: ShaderMaterial
var snow_: ArrayMesh


func _initialize() -> void:
	run()


func v3(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func model(path: String) -> Node3D:
	if path.begins_with("res://"):
		return (load(path) as PackedScene).instantiate()
	if not cache.has(path):
		var doc := GLTFDocument.new()
		var st := GLTFState.new()
		if doc.append_from_file(path, st) != OK:
			push_error("cannot read " + path)
			return Node3D.new()
		cache[path] = doc.generate_scene(st)
	return cache[path].duplicate()


func dress(n: Node, mat: Material) -> void:
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		if String(m.name).contains("colonly"):
			m.visible = false
			m.mesh = null
		else:
			m.material_override = mat


func plane(ice: bool, y: float) -> void:
	var g := MeshInstance3D.new()
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	var e := 260.0
	var n := 40
	var p := PackedVector3Array()
	var c := PackedColorArray()
	var nn := PackedVector3Array()
	var idx := PackedInt32Array()
	var col := (Color("#78B9C4") if ice else Color("#ECE8E0")).srgb_to_linear()
	for i in n + 1:
		for j in n + 1:
			p.append(Vector3(lerpf(-e, e, float(i) / n), 0, lerpf(-e, e, float(j) / n)))
			nn.append(Vector3.UP)
			c.append(col)
	for i in n:
		for j in n:
			var k := i * (n + 1) + j
			idx.append_array([k, k + n + 1, k + 1, k + 1, k + n + 1, k + n + 2])
	a[Mesh.ARRAY_VERTEX] = p
	a[Mesh.ARRAY_NORMAL] = nn
	a[Mesh.ARRAY_COLOR] = c
	a[Mesh.ARRAY_INDEX] = idx
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	g.mesh = am
	g.material_override = load("res://assets/materials/ice.tres" if ice else "res://assets/materials/snow_terrain.tres")
	g.position.y = y
	stage.add_child(g)


func bounds(n: Node3D) -> Array:
	var pts := []
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		if m.mesh == null or not m.visible:
			continue
		var t := m.global_transform
		for v: Vector3 in m.mesh.get_faces():
			pts.append(t * v)
	return pts


func run() -> void:
	await process_frame
	var cfg: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	air = Atmosphere.new()
	root.add_child(air)
	root.add_child(cam)
	cam.near = 0.02
	cam.far = 4000.0
	cam.make_current()
	soft = paint_.duplicate()
	for s: Dictionary in cfg.shots:
		await shot(s)
	quit()


func shot(s: Dictionary) -> void:
	if stage:
		stage.free()
	stage = Node3D.new()
	root.add_child(stage)
	var icon: bool = s.cam.has("icon")
	var mood: String = s.get("mood", "clear")
	air.visible = true
	air.change(mood, true)
	air.mood = mood
	var size := Vector2i(s.size[0], s.size[1])
	root.size = size
	root.transparent_bg = icon
	var env: Environment = air._env
	env.background_mode = Environment.BG_CLEAR_COLOR if icon else Environment.BG_SKY
	RenderingServer.set_default_clear_color(Color(0, 0, 0, 0))
	air.sun.basis = Basis.looking_at(-Atmosphere.TO_SUN.rotated(Vector3.UP, deg_to_rad(float(s.get("sun", 0)))))
	air.sun.directional_shadow_max_distance = float(s.get("shadow", 70))
	var mat: Material = paint_
	if icon:
		# soft key from the upper left of the picture, a cool fill from everywhere
		mat = soft
		soft.set_shader_parameter("ramp_lo", -0.55)
		soft.set_shader_parameter("ramp_hi", 0.95)
		soft.set_shader_parameter("terminator", Color(0.95, 0.85, 0.85))
		soft.set_shader_parameter("rim", 0.5)
		soft.set_shader_parameter("bounce", 0.15)
		air.sun.light_color = Color(1.0, 0.86, 0.64)
		air.sun.light_energy = 0.215
		air.sun.shadow_enabled = false
		env.ambient_light_color = Color(0.80, 0.80, 0.88)
		env.ambient_light_energy = 0.98
	else:
		air.sun.shadow_enabled = true
	var cave := {}
	if s.has("cave"):
		cave = JSON.parse_string(FileAccess.get_file_as_string(s.cave))
		air.now.merge({"ambient": Color(cave.air.ambient), "ambient_energy": cave.air.ambient_energy, "fog": Color(cave.air.fog), "fog_begin": cave.air.fog_begin, "fog_end": cave.air.fog_end,
			"fog_density": cave.air.fog_density, "toward": 0.0, "mist": cave.air.mist, "mist_top": cave.air.mist_top, "clouds": 0.0, "sun": Color(cave.shaft.colour), "sun_energy": cave.shaft.energy}, true)
		air._apply()
		RenderingServer.global_shader_parameter_set("air_wind", Vector4(0, 0, 0, 0.16))
		var beam := ShaderMaterial.new()
		beam.shader = load("res://assets/materials/shaft.gdshader")
		beam.set_shader_parameter("tint", Vector3(1.0, 0.80, 0.58))
		beam.set_shader_parameter("strength", cave.shaft.strength)
		for k: float in [-0.30, 0.04, 0.34]:
			var strip := MeshInstance3D.new()
			strip.mesh = QuadMesh.new()
			strip.mesh.size = Vector2.ONE
			strip.material_override = beam
			var w: float = cave.shaft.width * (0.55 - absf(k) * 0.5)
			strip.transform = Transform3D(Basis.from_scale(Vector3(w, v3(cave.shaft.top).distance_to(v3(cave.shaft.foot)), 1)), v3(cave.shaft.foot) + Vector3(0, k * cave.shaft.width, k * cave.shaft.width * 0.4))
			strip.custom_aabb = AABB(Vector3(-9, -2, -90), Vector3(18, 5, 180))
			strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			stage.add_child(strip)
		for q: Dictionary in cave.lights:
			var l := OmniLight3D.new()
			l.position = v3(q.at)
			l.light_color = Color(q.colour)
			l.omni_range = float(q.reach)
			l.omni_attenuation = 1.2
			l.light_specular = 0.0
			l.light_energy = float(q.energy)
			stage.add_child(l)
	for strip: Node in air.get_children():         # the valley's own shafts of light belong neither indoors nor on an icon
		if strip is MeshInstance3D:
			strip.visible = cave.is_empty() and not icon
	match String(s.get("ground", "snow")):
		"snow": plane(false, 0.0)
		"ice": plane(true, float(s.get("level", 0.0)))
	if not icon and s.get("far", true):
		var b := model("res://assets/models/backdrop.glb")
		for m: MeshInstance3D in b.find_children("*", "MeshInstance3D", true, false):
			m.material_override = air._far
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		stage.add_child(b)
	var lamps: Array[OmniLight3D] = []
	var first: Node3D
	for it: Dictionary in s.items:
		var n := model(it.model)
		stage.add_child(n)
		dress(n, mat)
		n.position = v3(it.get("pos", [0, 0, 0]))
		n.rotation_degrees.y = float(it.get("yaw", 0))
		n.scale = Vector3.ONE * float(it.get("scale", 1))
		for h: String in it.get("hide", []):
			for q in n.find_children(h, "", true, false):
				q.visible = false
		var turn: Dictionary = it.get("turn", {})
		for h: String in turn:
			for q: Node3D in n.find_children(h, "", true, false):
				q.basis = q.basis * Basis.from_euler(v3(turn[h]) * PI / 180.0)
		if it.has("clip"):
			for ap: AnimationPlayer in n.find_children("*", "AnimationPlayer", true, false):
				ap.play(it.clip)
				ap.seek(float(it.get("time", 0.3)), true)
				ap.pause()
			dress(n, load("res://assets/materials/character.tres"))
		if first == null:
			first = n
		if not cave.is_empty():
			for q: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
				q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
				if q.name == cave.pool.node:
					var ice: ShaderMaterial = load(cave.pool.material).duplicate()
					for k: String in cave.pool.parameters:
						var v: Variant = cave.pool.parameters[k]
						ice.set_shader_parameter(k, Color(v) if v is String else v)
					q.material_override = ice
					q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if not icon and it.get("lamps", true):
			Lamps._known.clear()
			Lamps.add(stage, it.model, n, n.transform, lamps)
	var dark := air.darkness()
	for l in lamps:
		l.visible = dark > 0.05
		l.light_energy = dark * 0.75
		l.distance_fade_enabled = false
	for q: Array in s.get("lights", []):
		var l := OmniLight3D.new()
		l.position = v3(q)
		l.light_color = Lamps.COLOUR if q.size() < 6 else Color(q[5])
		l.omni_range = float(q[3])
		l.omni_attenuation = 1.3
		l.light_specular = 0.0
		l.light_energy = 0.75 if q.size() < 5 else float(q[4])
		stage.add_child(l)
	var c: Dictionary = s.cam
	if icon:
		var a := deg_to_rad(float(c.icon.get("yaw", 30)))
		var e := deg_to_rad(float(c.icon.get("pitch", 20)))
		var back := Vector3(sin(a) * cos(e), sin(e), cos(a) * cos(e))
		var up := Vector3(-sin(a) * sin(e), cos(e), -cos(a) * sin(e))
		var right := up.cross(back)
		var roll := deg_to_rad(float(c.icon.get("roll", 0)))
		var r2 := right * cos(roll) + up * sin(roll)
		var u2 := up * cos(roll) - right * sin(roll)
		await process_frame
		var lo := Vector3.INF
		var hi := -Vector3.INF
		for p: Vector3 in bounds(first):
			var q := Vector3(p.dot(r2), p.dot(u2), p.dot(back))
			lo = lo.min(q)
			hi = hi.max(q)
		var mid := (lo + hi) * 0.5
		var span := maxf(hi.x - lo.x, hi.y - lo.y) * (1.0 + float(c.get("margin", 0.12)))
		cam.projection = Camera3D.PROJECTION_PERSPECTIVE
		cam.fov = 22.0
		var dist := span * 0.5 / tan(deg_to_rad(11.0)) + (hi.z - lo.z) * 0.35
		cam.global_transform = Transform3D(Basis(r2, u2, back), r2 * mid.x + u2 * mid.y + back * (mid.z + dist))
		air.sun.basis = Basis.looking_at(-(back * 0.72 - r2 * 0.62 + u2 * 0.85))
	else:
		cam.projection = Camera3D.PROJECTION_PERSPECTIVE
		cam.fov = float(c.get("fov", 50))
		cam.position = v3(c.pos)
		cam.look_at(v3(c.target))
	for i in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	var im := root.get_texture().get_image()
	if s.has("shrink"):
		im.convert(Image.FORMAT_RGBA8)
		im.fix_alpha_edges()
		im.resize(int(s.shrink), int(s.shrink), Image.INTERPOLATE_LANCZOS)
	im.save_png(s.out)
	print("SHOT %s tris=%d draws=%d" % [String(s.out).get_file(), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
