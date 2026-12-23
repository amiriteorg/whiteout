extends SceneTree
## Somebody caught where no way leads out gets back to where they last walked. Somebody leaning on a wall stays.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/snag.gd

var room := Room.new()
var seat: Room.Seat
var seq := 0
var failed := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/borrowed_light.json")
	root.add_child(room)
	seat = room.join("Kira", "", 0).seat
	room.company.lobby = false
	for i in 5:
		await physics_frame
	for h in room.hostiles:
		h.damage(9999, -1)

	var walls := await _walk_out()
	_wall(walls, Vector3(0, 0, -0.65), Vector3(3, 5, 0.3))
	_wall(walls, Vector3(0, 0, 0.65), Vector3(3, 5, 0.3))
	_wall(walls, Vector3(-0.65, 0, 0), Vector3(0.3, 5, 3))
	_wall(walls, Vector3(0.65, 0, 0), Vector3(0.3, 5, 3))
	_check("four walls: out within eight seconds", await _struggle(480, true))
	walls.queue_free()

	walls = await _walk_out()
	for side: float in [-1.0, 1.0]:  # narrower than a person, as between two rocks somebody was pushed into
		_wall(walls, Vector3(side * 0.45, 1.5, 0), Vector3(0.3, 9, 3))
		_wall(walls, Vector3(0, 1.5, side * 0.45), Vector3(3, 9, 0.3))
	seat.motor.pos = walls.position + Vector3.UP * 3.0
	_check("crevice: out within three seconds, without touching anything", await _struggle(180, false, Vector2.ZERO))
	walls.queue_free()

	walls = await _walk_out()
	_wall(walls, Vector3(0, 0, -0.65), Vector3(8, 5, 0.3))
	_check("leaning on one wall for ten seconds: left alone", not await _struggle(600, false))
	walls.queue_free()

	print("PASS" if failed == 0 else "FAIL %d" % failed)
	quit(1 if failed else 0)


func _check(what: String, ok: bool) -> void:
	print("  ok   " if ok else "  FAIL ", what)
	failed += 0 if ok else 1


func _press(move: Vector2, yaw: float, buttons := 0) -> void:
	seq += 1
	room.commands(seat, [[seq, move, yaw, 0.0, buttons]], room.tick)
	await physics_frame


## A walk across the open lake, so that there is a trail, and an empty body to hang walls on where it ended.
func _walk_out() -> StaticBody3D:
	room._spawn(seat)
	seat.motor.pos = Vector3(40, 0.05, 20)
	for i in 150:
		await _press(Vector2(0, -1), 0.0)
	for i in 40:
		await _press(Vector2.ZERO, 0.0)
	var body := StaticBody3D.new()
	body.collision_layer = Config.LAYER_WORLD
	body.position = seat.motor.pos
	room.add_child(body)
	return body


func _wall(body: StaticBody3D, at: Vector3, size: Vector3, lean := 0.0) -> void:
	var box := BoxShape3D.new()
	box.size = size
	var shape := CollisionShape3D.new()
	shape.shape = box
	shape.position = at + Vector3.UP * 2.0
	shape.rotation.z = lean
	body.add_child(shape)


## True once they stand well away from where they began.
func _struggle(ticks: int, every_way: bool, move := Vector2(0, -1)) -> bool:
	var began := Vector2(seat.motor.pos.x, seat.motor.pos.z)
	for i in ticks:
		await _press(move, TAU * floorf(i / 25.0) / 8.0 if every_way else 0.0, Config.B_JUMP if every_way and i % 40 == 9 else 0)
		if Vector2(seat.motor.pos.x, seat.motor.pos.z).distance_to(began) > 2.0:
			return true
	return false
