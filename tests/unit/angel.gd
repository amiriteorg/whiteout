extends SceneTree
## A snow angel: who may lie down, when they get up again, and that a corrected client lies as long as the host says.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/angel.gd

var failures := 0
var checks := 0
var body: CharacterBody3D
var place := Node3D.new()


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _go(s: PlayerMotor.MotorState, ticks: int, move := Vector2.ZERO, buttons := 0) -> void:
	for i in ticks:
		PlayerMotor.step(body, s, move, 0, 0, buttons)


func _standing(at: Vector3) -> PlayerMotor.MotorState:
	var s := PlayerMotor.MotorState.new()
	s.pos = at
	_go(s, 90)
	return s


func _run() -> void:
	root.add_child(place)
	var world := WorldBuilder.build(place, false)
	body = PlayerMotor.make_body()
	place.add_child(body)
	await physics_frame
	await physics_frame
	var space := place.get_world_3d().direct_space_state
	var down := func(x: float, z: float) -> Vector3:
		return space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x, 80, z), Vector3(x, -20, z), Config.LAYER_WORLD)).position + Vector3.UP * 0.1
	var snow: Vector3 = down.call(world.landmarks.cabin.x + 14.0, world.landmarks.cabin.z + 22.0)
	var ice: Vector3 = down.call(20.0, 10.0)

	var s := _standing(snow)
	_check(s.grounded and not s.on_ice, "they stand on snow")
	_go(s, 4, Vector2.ZERO, Config.B_ANGEL)
	_check(s.angel > 0, "they lie down")
	var at := s.pos
	_go(s, 120)
	_check(s.angel > 0 and s.pos.distance_to(at) < 0.05, "and stay where they are")
	_go(s, PlayerMotor.ANGEL_TICKS)
	_check(s.angel == 0, "and get up by themselves")

	for what: Array in [["walking", Vector2(0, -1), 0], ["jumping", Vector2.ZERO, Config.B_JUMP], ["aiming", Vector2.ZERO, Config.B_AIM], ["a dash", Vector2.ZERO, Config.B_DASH]]:
		s = _standing(snow)
		_go(s, 4, Vector2.ZERO, Config.B_ANGEL)
		var lay := s.angel > 0
		_go(s, 20)
		_go(s, 1, what[1], what[2])
		_check(lay and s.angel == 0, "%s gets them up at once" % what[0])
	s = _standing(snow)
	_go(s, 4, Vector2.ZERO, Config.B_ANGEL)
	s.stun = 20
	_go(s, 1)
	_check(s.angel == 0, "so does being thrown about")

	s = _standing(ice)
	_go(s, 4, Vector2.ZERO, Config.B_ANGEL)
	_check(s.on_ice and s.angel == 0, "nobody lies down on the ice")
	s = _standing(snow)
	_go(s, 40, Vector2(0, -1))
	_go(s, 1, Vector2(0, -1), Config.B_ANGEL)
	_check(s.angel == 0, "nor while running")
	s = _standing(snow)
	s.pos.y += 5.0
	_go(s, 3)
	_go(s, 1, Vector2.ZERO, Config.B_ANGEL)
	_check(s.angel == 0, "nor in the air")
	s = _standing(snow)
	s.mount = PlayerMotor.ELK
	_go(s, 2)
	_go(s, 1, Vector2.ZERO, Config.B_ANGEL)
	_check(s.angel == 0, "nor on an elk")

	s = _standing(snow)
	_go(s, 30, Vector2.ZERO, Config.B_ANGEL)
	_check(PlayerMotor.MotorState.unpack(s.pack()).angel == s.angel and s.angel > 0, "a correction carries how long they still lie")
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)
