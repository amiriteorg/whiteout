extends SceneTree
## Creatures in the game's own light and paint: any GLB, any clip, with somebody on its back if wanted.
##   tools/godot.sh --path game --rendering-method gl_compatibility --resolution 1600x900 -s ../tools/art/creatures/capture/strip.gd -- --shots=FILE.json
## The file: [{"out": png, "size": [w, h], "look": [x, y, z], "tall": metres, "from": [x, y, z], "night": 0, "items": [{"file": glb, "clip": "", "t": seconds, "yaw": degrees,
## "x": metres, "rider": "scout"}]}]

var stage: Node3D
var lens := Camera3D.new()
var cache := {}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var world := WorldEnvironment.new()
	world.environment = load("res://assets/materials/winter_environment.tres")
	root.add_child(world)
	root.add_child((load("res://assets/materials/winter_light.tscn") as PackedScene).instantiate())
	lens.projection = Camera3D.PROJECTION_ORTHOGONAL
	lens.far = 200.0
	root.add_child(lens)
	lens.make_current()
	var ground := MeshInstance3D.new()
	var slab := PlaneMesh.new()
	slab.size = Vector2(400, 400)
	ground.mesh = slab
	var snow := StandardMaterial3D.new()
	snow.albedo_color = Color("#dcd8e6")
	ground.material_override = snow
	root.add_child(ground)
	for s: Dictionary in JSON.parse_string(FileAccess.get_file_as_string(Args.parse().shots)):
		await _shot(s)
	quit()


func _model(path: String) -> Node3D:
	if path.begins_with("res://"):
		return (load(path) as PackedScene).instantiate()
	if not cache.has(path):
		var state := GLTFState.new()
		var from := GLTFDocument.new()
		from.append_from_file(path, state)
		cache[path] = from.generate_scene(state, 60)
	return cache[path].duplicate()


func _pose(body: Node3D, clip: String, t: float) -> void:
	var play: AnimationPlayer = body.find_children("*", "AnimationPlayer", true, false)[0]
	if clip != "":
		play.play(clip)
		play.seek(t, true)
	play.pause()


func _shot(s: Dictionary) -> void:
	if stage:
		stage.queue_free()
	stage = Node3D.new()
	root.add_child(stage)
	for it: Dictionary in s["items"]:
		var body := _model(it.file)
		stage.add_child(body)
		body.position.x = it.get("x", 0.0)
		body.position.z = it.get("z", 0.0)
		body.rotation_degrees.y = it.get("yaw", 0.0)
		body.scale *= float(it.get("scale", 1.0))
		for m: MeshInstance3D in body.find_children("*", "MeshInstance3D", true, false):
			m.material_override = Creatures.coat(m)
		_pose(body, it.get("clip", ""), it.get("t", 0.0))
		if it.has("rider"):
			var who := _model("res://assets/models/characters/%s.glb" % it.rider)
			stage.add_child(who)
			for m: MeshInstance3D in who.find_children("*", "MeshInstance3D", true, false):
				m.material_override = Avatar.paint(m)
			_pose(who, it.get("sits", "ride"), 0.0)
			var a: Skeleton3D = body.find_children("*", "Skeleton3D", true, false)[0]
			var b: Skeleton3D = who.find_children("*", "Skeleton3D", true, false)[0]
			a.force_update_all_bone_transforms()
			b.force_update_all_bone_transforms()
			var at: Vector3 = (a.global_transform * a.get_bone_global_pose(a.find_bone("seat"))).origin
			who.global_basis = Basis(Vector3.UP, body.rotation.y)
			who.global_position += at - (b.global_transform * b.get_bone_global_pose(b.find_bone("hips"))).origin
	root.size = Vector2i(s.size[0], s.size[1])
	var look := Vector3(s.look[0], s.look[1], s.look[2])
	var from := Vector3(s.from[0], s.from[1], s.from[2])
	lens.size = s.tall
	lens.position = look + from.normalized() * 60.0
	lens.look_at(look, Vector3.UP if absf(from.normalized().y) < 0.99 else Vector3.FORWARD)
	for i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(s.out)
