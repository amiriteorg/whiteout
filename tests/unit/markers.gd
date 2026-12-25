extends SceneTree
## tools/godot.sh --headless --path game -s ../tests/unit/markers.gd
## A friend crossing the plane of the camera can project to coordinates at which a seven-pixel diamond collapses.

class Markers extends Hud:
	var labels: Array[String] = []

	func _draw() -> void:
		labels.clear()
		_pen.begin(self)
		_places(size * 0.5)
		if mates.is_empty():
			_party()
		_pen.flush()

	func _text(_at: Vector2, words: String, _font: Font, _points: int, _colour: Color, _width := 0.0, _shade := true) -> void:
		labels.append(words)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	root.add_child(Camera3D.new())
	var hud := Markers.new()
	root.add_child(hud)
	hud.size = root.get_visible_rect().size
	hud.mates.append({"at": Vector3(0, 0, -20), "down": false, "name": "Near"})
	hud.mates.append({"at": Vector3(300, 90, -0.1), "down": false, "name": "Far"})
	for i in 4:
		await process_frame
	var ok := hud.labels == ["Near"]
	print("PASS" if ok else "FAIL", " teammate labels submitted for drawing: ", hud.labels)

	# Two people walked up to the cabin and away again: the mark was on the cabin, went out 18 m from it, and Aksel lies 14 m further on.
	var layout: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://public_content/world_metadata/valley_layout.json"))
	var marks := {}
	for key: String in layout.landmarks:
		marks[key] = Vector3(layout.landmarks[key][0], layout.landmarks[key][1], layout.landmarks[key][2])
	var body := Vector3(layout.spots.body[0], layout.spots.body[1], layout.spots.body[2])
	var client: GDScript = load("res://scripts/core/client_main.gd")
	var looking: Array = client.goal_at("cabin", "body", marks, layout.spots)
	ok = _tell(looking[0].distance_to(body) < 0.1, "while he isn't found the mark is on Aksel, not on the cabin") and ok
	ok = _tell(client.goal_at("cabin", "", marks, layout.spots)[0] == marks.cabin, "with nothing to find there the mark is on the cabin") and ok
	ok = _tell(client.goal_at("relay", "body", marks, layout.spots)[0] == marks.relay, "something far from the goal doesn't pull the mark away") and ok
	ok = _tell(client.goal_at("", "body", marks, layout.spots)[0] == Vector3.INF, "no goal, no mark") and ok
	var second: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ProjectSettings.globalize_path("res://").path_join("../server_content/cases/borrowed_light.json")))
	var hung: Array = second.traces.clue_flags  # the host puts it on the ground when the night begins
	var flags: Array = client.goal_at("bridge", "clue_flags", marks, {"clue_flags": [hung[0], marks.bridge.y, hung[1], hung[2]]})
	ok = _tell(flags[0].distance_to(marks.bridge) > 24.0 and flags[1] <= 14.0, "the flags are marked until their own glimmer is bright, not the bridge 29 m away") and ok
	hud.mates.clear()
	ok = await _doors(layout) and ok
	hud.marker_door = true
	hud.marker = Vector3(0, 0, -5)
	hud.marker_close = 0.5
	hud.queue_redraw()
	await process_frame
	await process_frame
	ok = _tell("Door" in hud.labels, "a mark on a door says so %s" % [hud.labels]) and ok
	hud.marker_door = false
	hud.marker = Vector3(0, 0, -10)
	hud.marker_close = looking[1]
	hud.queue_redraw()
	await process_frame
	await process_frame
	ok = _tell("10 m" in hud.labels, "ten metres from him the mark is still there %s" % [hud.labels]) and ok
	hud.set_objective("Follow the smoke")
	for wait: float in [0.0, 9.5, 10.3, 60.0]:  # also while the big words give way to the small ones
		hud._objective_age = wait
		hud.queue_redraw()
		await process_frame
		await process_frame
		ok = _tell(hud.labels.count("Follow the smoke") == 1 and hud._told.has_area(), "%.1f seconds on, the goal is there to be read, once" % wait) and ok
	hud.set_objective("")
	hud.marker_close = client.goal_at("relay", "", marks, layout.spots)[1]
	hud.queue_redraw()
	await process_frame
	await process_frame
	ok = _tell(hud.labels.is_empty(), "ten metres from a building it isn't %s" % [hud.labels]) and ok
	quit(0 if ok else 1)


## With a wall between somebody and their goal the mark is on the door, and the door is where it says, wide enough to walk through.
func _doors(layout: Dictionary) -> bool:
	var world := WorldBuilder.build(root, true)
	await physics_frame
	await physics_frame
	var space := root.get_world_3d().direct_space_state
	var ok := _tell(world.rooms.size() == Lamps.ROOMS.size(), "all %d rooms stand in the valley" % world.rooms.size())
	for r: Array in world.rooms:
		var at: Transform3D = r[0]
		var middle := at * Vector3(0, 1, 0)
		var far := at * Vector3(-40, 1, -60)
		var out := Lamps.door(world.rooms, middle, far)
		var into := Lamps.door(world.rooms, far, middle)
		var body := Aim.probe(Config.CAPSULE_RADIUS)
		var chest := Vector3.UP * 0.9
		ok = _tell(out != Vector3.INF and into != Vector3.INF and Aim.sweep(space, body, into + chest, out + chest) == out + chest \
			and Aim.sweep(space, body, out + chest, into + chest) == into + chest, "the door of the room at %s is where the mark is" % at.origin) and ok
		ok = _tell(Lamps.door(world.rooms, middle, at * Vector3(1, 1, 1)) == Vector3.INF and Lamps.door(world.rooms, out + chest, far) == Vector3.INF
			and Lamps.door(world.rooms, into + chest, middle) == Vector3.INF, "and once through it the mark goes on") and ok
	var one: Array = world.rooms[0]
	var other: Array = world.rooms[1]
	ok = _tell(Lamps.door(world.rooms, one[0] * Vector3.UP, other[0] * Vector3.UP) == Lamps.door(world.rooms, one[0] * Vector3.UP, one[0] * Vector3(0, 1, 90)), "from room to room it is their own door first") and ok
	var inside := 0
	for key: String in layout.spots:
		inside += int(Lamps.indoors(world.rooms, Vector3(layout.spots[key][0], layout.spots[key][1] + 0.4, layout.spots[key][2])))
	ok = _tell(inside >= 6, "%d of the things to find are in a room" % inside) and ok
	world.root.queue_free()
	return ok


func _tell(good: bool, what: String) -> bool:
	print("PASS " if good else "FAIL ", what)
	return good
