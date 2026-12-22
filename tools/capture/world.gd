extends SceneTree
## Renders the valley from fixed viewpoints: tools/godot.sh --path game -s ../tools/capture/world.gd -- --out=DIR [--mood=NAME] [--only=a,b]

const VIEWS := {
	"opening": [Vector3(4, 19.5, 137), Vector3(20, 14, -60)],
	"lake": [Vector3(58, 3.2, 34), Vector3(92, 5, -12)],
	"cabin": [Vector3(74, 3.4, -2), Vector3(96, 4, -10)],
	"woods": [Vector3(-112, 10.5, 76), Vector3(-116, 9, 40)],
	"bridge": [Vector3(-141, 26, -22), Vector3(-108, 22, -72)],
	"relay": [Vector3(-34, 42, -118), Vector3(-54, 43, -142)],
	"archive": [Vector3(60, 47.5, -126), Vector3(73, 47, -146)],
	"pass": [Vector3(140, 34, -146), Vector3(165, 33, -164)],
	"hamlet": [Vector3(108, 7, 104), Vector3(134, 5, 80)],
	"air_south": [Vector3(-20, 70, 150), Vector3(10, 10, -40)],
	"air_west": [Vector3(-170, 80, -20), Vector3(0, 5, -20)],
	"air_out": [Vector3(0, 60, 0), Vector3(200, 40, 60)],
	"north": [Vector3(10, 60, -40), Vector3(10, 24, -150)],
	"south": [Vector3(10, 60, 10), Vector3(0, 12, 130)],
	"east": [Vector3(20, 60, -20), Vector3(150, 20, -40)],
	"west": [Vector3(-20, 60, -10), Vector3(-150, 16, -30)],
	"lodge_north": [Vector3(-2, 17, 108), Vector3(18, 26, -150)],
	"falls": [Vector3(20, 9, -70), Vector3(40, 24, -122)],
	"falls_east": [Vector3(84, 24, -84), Vector3(92, 28, -120)],
	"falls_west": [Vector3(-44, 18, -74), Vector3(-48, 26, -112)],
	"ice_arch": [Vector3(12, 12, -96), Vector3(14, 30, -150)],
	"sanctuary": [Vector3(-101, 31, -103), Vector3(-123, 32, -113)],
	"eyrie": [Vector3(74, 58, -138), Vector3(53, 53, -164)],
}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var o := Args.parse()
	DisplayServer.window_set_size(Vector2i(1600, 900))
	var root_node := Node3D.new()
	root.add_child(root_node)
	var world := WorldBuilder.build(root_node, true)
	var sky := Atmosphere.new()
	root_node.add_child(sky)
	sky.adopt(world)
	var fx := Fx.new()
	root_node.add_child(fx)
	sky.change(o.get("mood", "clear"), true)
	var camera := Camera3D.new()
	camera.fov = CameraRig.FOV
	camera.far = 2600.0
	root_node.add_child(camera)
	var only: PackedStringArray = String(o.get("only", "")).split(",", false)
	for name: String in VIEWS:
		if not only.is_empty() and not name in only:
			continue
		camera.look_at_from_position(VIEWS[name][0], VIEWS[name][1])
		for i in 12:
			sky.update(0.016)
			fx.weather(0.016, sky.wind, sky.snow)
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(String(o.out).path_join("%s_%s.png" % [name, sky.mood]))
		print(name, " draws=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			" tris=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	quit()
