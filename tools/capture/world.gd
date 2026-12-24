extends SceneTree
## Renders the valley from fixed viewpoints: tools/godot.sh --path game -s ../tools/capture/world.gd -- --out=DIR [--mood=NAME] [--only=a,b] [--open]
## The sealed doors are the game's to place; here they stand shut, or swung in with --open.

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
	"golden_woods": [Vector3(-112, 10.5, 76), Vector3(-116, 9, 40)],
	"lead": [Vector3(82, 2.6, 6), Vector3(73, 0, -4)],
	"shore": [Vector3(15.5, 2.9, 66), Vector3(14, .3, 52)],
	"shore_sledge": [Vector3(16.2, 2.0, 59.6), Vector3(20.2, .3, 55.4)],
	"lodge_yard": [Vector3(-4, 17, 128), Vector3(-9, 14.6, 119)],
	"floes": [Vector3(16, 3.4, 57), Vector3(4, 0, 36)],
	"viaduct": [Vector3(-90, 14, 48), Vector3(-112, 14, 38)],
	"ice_arch": [Vector3(12, 12, -96), Vector3(14, 30, -150)],
	"sanctuary": [Vector3(-98.5, 30.6, -102.5), Vector3(-123, 32.4, -112.5)],
	"sanctuary_door": [Vector3(-110.5, 30.0, -107.6), Vector3(-119.6, 31.4, -111.7)],
	"sanctuary_in": [Vector3(-120.4, 30.6, -112.0), Vector3(-126.4, 30.4, -114.3)],
	"sanctuary_air": [Vector3(-88, 46, -92), Vector3(-119, 30, -111)],
	"eyrie": [Vector3(61.5, 51.2, -148.5), Vector3(54, 53, -162)],
	"eyrie_in": [Vector3(56.6, 51.7, -160.4), Vector3(51, 52.4, -166)],
	"eyrie_air": [Vector3(26, 66, -140), Vector3(54, 52, -162)],
	"arch": [Vector3(-108, 25, -77), Vector3(-97, 24, -88)],
	"hollow": [Vector3(93.87, 19.75, -118.0), Vector3(86, 20.3, -117.4)],
	"hollow_out": [Vector3(93.87, 19.75, -118.0), Vector3(99, 20.6, -112)],
	"perch": [Vector3(14, 16.2, 131), Vector3(8, 16.4, 140)],
	"walker": [Vector3(-36, 7, 74), Vector3(-58, 6.5, 46)],
	"ledge": [Vector3(-191, 60.4, -65), Vector3(-60, 20, -40)],
	"crown": [Vector3(4, 49, -136), Vector3(18, 44, -156)],
	"ravine": [Vector3(-106, 6, -47), Vector3(-119, 8, -60)],
	"dome": [Vector3(80, 47, -121), Vector3(72, 50, -147)],
	"wide_south": [Vector3(0, 95, 60), Vector3(-10, 10, 330)],
	"wide_west": [Vector3(-60, 95, 20), Vector3(-330, 10, 40)],
	"wide_north": [Vector3(10, 85, -100), Vector3(6, 0, -300)],
	"wide_east": [Vector3(120, 95, 0), Vector3(330, 30, 20)],
	"wide_corner": [Vector3(-120, 110, 180), Vector3(-320, 40, 280)],
	"wide_over": [Vector3(-340, 130, 340), Vector3(60, 0, -60)],
	"wide_canyon": [Vector3(280, 75, -190), Vector3(319, 40, -300)],
	"wreck": [Vector3(-34, 7, -238), Vector3(6, 6, -286)],
	"wreck_air": [Vector3(50, 40, -215), Vector3(6, 4, -290)],
	"canyon": [Vector3(296, 31, -238), Vector3(319, 42, -300)],
	"plateau": [Vector3(268, 58, 72), Vector3(322, 47, 20)],
	"farm": [Vector3(262, 25, 226), Vector3(302, 26, 264)],
	"oldwood": [Vector3(20, 24, 262), Vector3(-22, 32, 300)],
	"stones": [Vector3(-262, 60, 212), Vector3(-292, 62, 238)],
	"tor": [Vector3(-272.5, 40.6, 170.5), Vector3(-256, 37.6, 146)],
	"tor_air": [Vector3(-282, 50, 182), Vector3(-258, 36, 148)],
	"fjord_end": [Vector3(-20, 6, -345), Vector3(-30, 5, -400)],
	"steeple": [Vector3(-258, 14, 2), Vector3(-302, 20, -26)],
}

# What a player sees: feet at the first point, walking toward the second. The camera hangs where the game's own does.
const WALKS := {
	"uplift_lake": [Vector2(0.5, 126.5), Vector2(6, 60)],
	"uplift_trestle": [Vector2(-134.3, -31.5), Vector2(-100, -84)],
	"uplift_forest": [Vector2(-116.2, 59.5), Vector2(-124, 50)],
	"viaduct_path": [Vector2(-117, 58), Vector2(-125, 38)],
	"viaduct_north": [Vector2(-128, 8), Vector2(-121, 40)],
	"uplift_cliff": [Vector2(-37, -86), Vector2(-49, -112)],
	"uplift_relay": [Vector2(-74, -124), Vector2(-56, -141)],
	"valley_relay": [Vector2(-43.1, -157.6), Vector2(-51.7, -176.0)],
	"soft_lodge": [Vector2(-3.5, 121.5), Vector2(-16.5, 117.5)],
	"soft_hamlet": [Vector2(112, 66), Vector2(150, 78)],
	"soft_cliff": [Vector2(150, 40), Vector2(190, 28)],
	"soft_falls": [Vector2(74, -92), Vector2(88, -122)],
	"valley_lake": [Vector2(58, 30), Vector2(48, -40)],
	"spruces": [Vector2(150, -99), Vector2(158, -106)],
	"spruces_path": [Vector2(24, 116), Vector2(14, 112)],
	"shore_down": [Vector2(12, 84), Vector2(15, 58)],
	"shore_edge": [Vector2(14, 68), Vector2(16, 40)],
	"shore_back": [Vector2(16, 44), Vector2(12, 78)],
	"shore_side": [Vector2(18, 62), Vector2(-20, 66)],
	"uplift_sanctuary": [Vector2(-104.5, -103.3), Vector2(-121, -112)],
}

# Inside the four rooms where the case is solved: [building, eye, what it looks at], in the building's own space. The eye hangs where the player's camera would.
const ROOMS := {
	"room_cabin_a": ["cabin", Vector3(-1.4, 2.2, 2.6), Vector3(0.0, 1.0, -2.2)],
	"room_cabin_b": ["cabin", Vector3(2.9, 2.2, 2.4), Vector3(-1.8, 0.9, -1.4)],
	"room_cabin_c": ["cabin", Vector3(-2.7, 2.2, -2.4), Vector3(2.0, 0.9, 1.2)],
	"room_storage_a": ["storage_office", Vector3(0.6, 2.1, 2.4), Vector3(-0.4, 1.0, -2.3)],
	"room_storage_b": ["storage_office", Vector3(3.4, 2.1, 2.3), Vector3(-2.6, 0.9, -1.2)],
	"room_storage_c": ["storage_office", Vector3(-3.0, 2.1, 0.9), Vector3(2.6, 1.0, -1.4)],
	"room_relay_a": ["relay_station", Vector3(0.0, 2.1, 3.3), Vector3(-1.0, 1.0, -3.0)],
	"room_relay_b": ["relay_station", Vector3(6.1, 2.2, 3.2), Vector3(-3.6, 0.9, -1.8)],
	"room_relay_c": ["relay_station", Vector3(-6.1, 2.2, 3.2), Vector3(3.6, 0.9, -1.8)],
	"room_archive_a": ["observatory", Vector3(0.3, 2.1, 3.9), Vector3(-0.6, 1.2, -3.4)],
	"room_archive_b": ["observatory", Vector3(-3.4, 2.2, 2.4), Vector3(2.2, 1.0, -2.0)],
	"room_archive_c": ["observatory", Vector3(3.4, 2.2, 2.4), Vector3(-2.2, 1.0, -2.0)],
}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var o := Args.parse()
	DisplayServer.window_set_size(Vector2i(1600, 900))
	var root_node := Node3D.new()
	root.add_child(root_node)
	var world := WorldBuilder.build(root_node, true)
	var layout: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(WorldBuilder.LAYOUT))
	for key: String in layout.get("seals", {}):
		var at: Array = layout.seals[key]
		var door: Node3D = (load("res://assets/models/seal_door.glb") as PackedScene).instantiate()
		WorldBuilder.paint(door, "seal_door")
		door.transform = Transform3D(Basis(Vector3.UP, at[3]), Vector3(at[0], at[1], at[2]))
		if o.has("open"):
			(door.get_node("Left") as Node3D).rotation.y = deg_to_rad(100)
			(door.get_node("Right") as Node3D).rotation.y = deg_to_rad(-100)
		root_node.add_child(door)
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
	var walks := WALKS.duplicate()
	for i in layout.get("starts", []).size():
		var at: Array = layout.starts[i]
		walks["start_%d" % i] = [Vector2(at[0], at[2]), Vector2(at[0] - sin(at[3]) * 50.0, at[2] - cos(at[3]) * 50.0)]
	for name: String in VIEWS.keys() + walks.keys() + ROOMS.keys():
		if not only.is_empty() and not name in only and not (name.begins_with("uplift") and "uplift" in only) and not (name.begins_with("room_") and "rooms" in only):
			continue
		if name in walks:
			await physics_frame
			var a: Vector2 = walks[name][0]
			var way := (walks[name][1] - a as Vector2).normalized()
			var ray := PhysicsRayQueryParameters3D.create(Vector3(a.x, 60, a.y), Vector3(a.x, -10, a.y), Config.LAYER_WORLD)
			var feet: Vector3 = root_node.get_world_3d().direct_space_state.intersect_ray(ray).position
			var eye := feet + Vector3(-way.x * 3.0 - way.y * 0.5, 1.7, -way.y * 3.0 + way.x * 0.5)
			camera.look_at_from_position(eye, eye + Vector3(way.x, -0.06, way.y))
		elif name in ROOMS:
			var room: Transform3D = (root_node.get_node(ROOMS[name][0]) as Node3D).transform
			camera.look_at_from_position(room * (ROOMS[name][1] as Vector3), room * (ROOMS[name][2] as Vector3))
		else:
			camera.look_at_from_position(VIEWS[name][0], VIEWS[name][1])
		if world.close_trees != null:
			world.close_trees.set_process(false)
			if not o.has("plain"):
				world.close_trees.tend(camera.position, 99)
		for i in 50 if name in ROOMS else 0:  # the lamps in a room take a few seconds to come up
			sky.update(0.1)
		for i in 12:
			sky.update(0.016)
			fx.weather(0.016, sky.wind, sky.snow)
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(String(o.out).path_join("%s_%s%s.png" % [name, sky.mood, "_open" if o.has("open") else ""]))
		print(name, " draws=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
			" tris=", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	quit()
