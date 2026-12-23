extends SceneTree
## A figure by itself on grey: turnaround, face, and moments out of its clips.
##   tools/godot.sh --path game --resolution 1800x1200 -s ../tools/capture/still.gd -- --out=DIR [--who=sentinel] [--file=/any.glb]

const DIRS := ["characters", "enemies", "creatures"]
const FIRST := [["listen", 0.5], ["stand_up", 0.45], ["loom", 0.5], ["walk", 0.3], ["sweep", 0.5], ["ring", 0.5], ["call", 0.5], ["kneel", 1.0]]
const MOMENTS := [["idle", 0.5], ["stalk", 0.3], ["chase", 0.25], ["windup", 0.9], ["cut_a", 0.45], ["lunge", 0.5], ["listen", 0.5], ["stagger", 0.4]]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := Args.parse()
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.62, 0.67, 0.78)
	root.add_child(world)
	RenderingServer.global_shader_parameter_set("people_light", Color(0.55, 0.60, 0.78, 0.6))
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.75, 0.6, 0)
	sun.light_energy = 1.5
	root.add_child(sun)
	var lens := Camera3D.new()
	root.add_child(lens)
	lens.projection = Camera3D.PROJECTION_ORTHOGONAL
	lens.make_current()
	var who: String = args.get("who", "sentinel")
	var made := []
	for i in 12:
		var body: Node3D
		if args.has("file"):
			var state := GLTFState.new()
			var from := GLTFDocument.new()
			from.append_from_file(args.file, state)
			body = from.generate_scene(state)
		else:
			for d: String in DIRS:
				if ResourceLoader.exists("res://assets/models/%s/%s.glb" % [d, who]):
					body = load("res://assets/models/%s/%s.glb" % [d, who]).instantiate()
		root.add_child(body)
		for m: MeshInstance3D in body.find_children("*", "MeshInstance3D", true, false):
			m.material_override = Avatar.paint(m)
		var play: AnimationPlayer = body.find_children("*", "AnimationPlayer", true, false)[0]
		var clip: Array = [play.get_animation_list()[0] if not play.has_animation("idle") else "idle", 0.2] if i < 4 else (FIRST if who == "first" else MOMENTS)[i - 4]
		if not play.has_animation(clip[0]):  # somebody with clips of their own: a look at each
			clip = [play.get_animation_list()[(i - 4) % play.get_animation_list().size()], 0.55]
		play.play(clip[0])
		play.seek(play.get_animation(clip[0]).length * clip[1], true)
		play.pause()
		var row := i / 4
		body.position = Vector3((i % 4 - 1.5) * 1.75, (1 - row) * 2.3 - 1.0, 0)
		body.rotation.y = [0.0, -PI / 2, PI, PI / 2][i] if i < 4 else 0.75
		body.scale *= float(args.get("scale", "1"))
		made.append(body)
	lens.size = 7.0
	lens.position = Vector3(0, 0.05, 20)
	await _shot(args.out + "/sheet.png")
	lens.size = 1.15
	lens.position = Vector3(-1.5 * 1.75, 2.72, 20)
	made[0].rotation.y = 0.35
	await _shot(args.out + "/face.png")
	quit()


func _shot(path: String) -> void:
	for i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
