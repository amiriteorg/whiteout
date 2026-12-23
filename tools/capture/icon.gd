extends SceneTree
## Renders the app icon from the game itself: tools/godot.sh --path game -s ../tools/capture/icon.gd -- --out=FILE.png [--who=scout] [--mood=dusk]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var o := Args.parse()
	var stage := Node3D.new()
	root.add_child(stage)
	var world := WorldBuilder.build(stage, true)
	var sky := Atmosphere.new()
	stage.add_child(sky)
	sky.adopt(world)
	sky.change(o.get("mood", "dusk"), true)
	var frame := SubViewport.new()
	frame.size = Vector2i(1024, 1024)
	frame.msaa_3d = Viewport.MSAA_8X
	frame.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(frame)
	frame.world_3d = root.world_3d
	var who := Avatar.create(o.get("who", "scout"), true)
	stage.add_child(who)
	var at := Vector3(float(o.get("x", "0")), 0, float(o.get("z", "0")))
	at.y = float(o.get("y", "90"))
	who.global_position = at
	var to_sun := Vector3(-0.80661, 0.0, -0.42888).normalized().rotated(Vector3.UP, float(o.get("turn", "0.35")))
	var facing := atan2(-to_sun.x, -to_sun.z) + float(o.get("yaw", "0.3"))
	var camera := Camera3D.new()
	camera.fov = 24.0
	camera.far = 2600.0
	frame.add_child(camera)
	var chest := at + Vector3.UP * float(o.get("chest", "1.28"))
	camera.look_at_from_position(chest - to_sun * float(o.get("far", "5.2")) - Vector3.UP * 0.55, chest)
	var fill := OmniLight3D.new()
	fill.light_color = Color(1.0, 0.86, 0.78)
	fill.light_energy = float(o.get("fill", "0.5"))
	fill.omni_range = 9.0
	stage.add_child(fill)
	fill.global_position = chest - to_sun * 3.0 + Vector3(0.8, 1.6, 0)
	for i in 40:
		who.drive(0.016, {"vel": Vector3.ZERO, "facing": facing, "grounded": true, "sliding": false, "flying": false, "windrun": false, "dash": false,
			"aiming": false, "downed": false, "pitch": 0.0, "weapon": -1, "drawn": false, "guard": false, "turn": 0.0, "reload": false})
		who.wings.visible = true
		who.wings.scale = Vector3.ONE * float(o.get("wings", "0.8"))
		who._wing_anim.play("glide")
		sky.update(0.016)
		await process_frame
	await RenderingServer.frame_post_draw
	var image := frame.get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	image.save_png(o.out)
	quit()
