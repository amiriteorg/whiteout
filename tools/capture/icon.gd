extends SceneTree
## Renders the app icon from the game itself: tools/godot.sh --path game -s ../tools/capture/icon.gd -- --out=FILE.png [--who=scout] [--mood=dusk] [--behind=first]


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
	var others := {}  # --party=tracker:aside:ahead:turn,... : who stands beside them, in metres to the right and further from the eye, and how they turn
	for one: String in String(o.get("party", "")).split(",", false):
		var p := one.split(":")
		var a := Avatar.create(p[0], true)
		stage.add_child(a)
		others[a] = Vector3(float(p[1]), float(p[2]), float(p[3]) if p.size() > 3 else 0.0)
	var at := Vector3(float(o.get("x", "0")), 0, float(o.get("z", "0")))
	at.y = float(o.get("y", "90"))
	who.global_position = at
	var to_sun := Vector3(-0.80661, 0.0, -0.42888).normalized().rotated(Vector3.UP, float(o.get("turn", "0.35")))
	var facing := atan2(-to_sun.x, -to_sun.z) + float(o.get("yaw", "0.3"))
	var camera := Camera3D.new()
	camera.fov = 24.0
	camera.h_offset = float(o.get("shift", "0"))
	camera.far = 2600.0
	frame.add_child(camera)
	camera.add_child(Contour.new())
	var chest := at + Vector3.UP * float(o.get("chest", "1.28"))
	if o.has("from"):  # before a view: --from=x,y,z --toward=x,y,z, and whoever it is stands in the way
		var spot := func(k: String) -> Vector3:
			var n := String(o[k]).split_floats(",")
			return Vector3(n[0], n[1], n[2])
		var eye: Vector3 = spot.call("from")
		to_sun = Vector3(spot.call("toward").x - eye.x, 0, spot.call("toward").z - eye.z).normalized()
		facing = atan2(-to_sun.x, -to_sun.z) + float(o.get("yaw", "0.3"))
		camera.fov = float(o.get("fov", "40"))
		camera.look_at_from_position(eye, spot.call("toward"))
		at = eye + to_sun * float(o.get("far", "2.4")) + to_sun.cross(Vector3.UP) * float(o.get("aside", "0")) - Vector3.UP * float(o.get("low", "1.9"))
		who.global_position = at
		chest = at + Vector3.UP * 1.5
		for a: Avatar in others:
			a.global_position = at + to_sun.cross(Vector3.UP) * others[a].x + to_sun * others[a].y
	else:
		camera.look_at_from_position(chest - to_sun * float(o.get("far", "5.2")) - Vector3.UP * 0.55, chest)
	var fill := OmniLight3D.new()
	fill.light_color = Color(1.0, 0.86, 0.78)
	fill.light_energy = float(o.get("fill", "0.5"))
	fill.omni_range = 9.0
	stage.add_child(fill)
	fill.global_position = chest - to_sun * 3.0 + Vector3(0.8, 1.6, 0)
	var giant: Avatar
	if o.has("behind"):  # whoever stands over them, with its back to the light
		giant = Titan.rise(o.behind)
		stage.add_child(giant)
		giant.wear(Creatures.hide_of())
		giant.global_position = at + to_sun * float(o.get("back", "9")) + to_sun.cross(Vector3.UP) * float(o.get("side", "0")) - Vector3.UP * float(o.get("sunk", "4"))
		giant.scale = Vector3.ONE * float(o.get("size", "1"))
	for i in 40:
		who.drive(0.016, {"vel": Vector3.ZERO, "facing": facing, "grounded": true, "sliding": false, "flying": false, "windrun": false, "dash": false,
			"aiming": false, "downed": false, "pitch": 0.0, "weapon": -1, "drawn": 0.0, "guard": false, "turn": 0.0, "reload": false, "mount": 0, "thread": false, "spare": -1, "helps": 0.0})
		for a: Avatar in others:
			a.drive(0.016, {"vel": Vector3.ZERO, "facing": facing + others[a].z, "grounded": true, "sliding": false, "flying": false, "windrun": false, "dash": false,
				"aiming": false, "downed": false, "pitch": 0.0, "weapon": -1, "drawn": 0.0, "guard": false, "turn": 0.0, "reload": false, "mount": 0, "thread": false, "spare": -1, "helps": 0.0})
			a.wings.visible = false
		if giant:
			giant.act(atan2(-to_sun.x, -to_sun.z) + float(o.get("look", "0")), Hostile.State.SEARCH, 0.0)
		who.wings.visible = float(o.get("wings", "0.8")) > 0.0
		who.wings.scale = Vector3.ONE * float(o.get("wings", "0.8"))
		who._wing_anim.play("glide")
		sky.update(0.016)
		await process_frame
	await RenderingServer.frame_post_draw
	var image := frame.get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	image.save_png(o.out)
	quit()
