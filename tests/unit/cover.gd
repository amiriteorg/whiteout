extends SceneTree
## Close enough to the other side of a wall that the lance and its victim are within a single step.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/cover.gd

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		print(" FAIL ", message)


func _run() -> void:
	var room := Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	await physics_frame
	var seat: Room.Seat = room.join("Kira", "", 0).seat
	await physics_frame
	room.set_physics_process(false)
	var space := room.get_world_3d().direct_space_state
	# Any stretch of the cabin's west wall with room for a person on the far side: snow and frames take up some of it.
	var face := Vector3.ZERO
	for i in 60:
		var from := Vector3(95.5, 3.15, -10.27 + (i + 1) / 2 * 0.1 * (1 if i % 2 else -1))
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + Vector3.LEFT * 6.0, Config.LAYER_WORLD))
		if hit.is_empty() or hit.normal.x < 0.99:
			continue
		face = hit.position
		if [0.51, 0.68].all(func(off: float) -> bool: return not seat.body.test_move(
				Transform3D(Basis.IDENTITY, face - Vector3.RIGHT * off - Vector3.UP * 0.96), Vector3.ZERO, null, 0.001, true)):
			break
	var warden := Hostile.create(900, "warden", face + Vector3.RIGHT * 0.5 - Vector3.UP, -PI * 0.5)
	room.add_child(warden)
	await physics_frame
	print("wall at ", face)
	seat.motor.pos = face - Vector3.RIGHT * 0.68 - Vector3.UP
	for body in [warden, seat.body]:
		var feet := warden.position if body == warden else seat.motor.pos
		_check(not body.test_move(Transform3D(Basis.IDENTITY, feet + Vector3.UP * 0.04), Vector3.ZERO, null, 0.001, true), "test body doesn't fit beside wall")
	var out: Array[Array] = []
	warden._cast_lance(seat.motor.pos, 0.0, 1.0, out)
	var release: Vector3 = out[0][1]
	_check(not room.senses.blocked(warden.position + Vector3.UP, release), "lance released through wall")
	var probe := Aim.probe(0.06)
	probe.transform.origin = release
	_check(space.intersect_shape(probe, 1).is_empty(), "lance released inside wall")
	var hp := seat.hp
	var lance := Room.Lance.new()
	lance.pos = face + Vector3.RIGHT * 0.16
	lance.vel = Vector3.LEFT * Hostile.LANCE_SPEED
	lance.damage = 10
	room.lances.append(lance)
	room._step_lances()
	_check(room.lances.is_empty() and seat.hp == hp, "lance hit someone beyond the wall in the last step")
	# Backed right against cover, the enlarged lance target projects through it even
	# before the tip reaches the wall. The player's actual capsule is entirely clear.
	seat.motor.pos = face - Vector3.RIGHT * 0.51 - Vector3.UP
	_check(not seat.body.test_move(Transform3D(Basis.IDENTITY, seat.motor.pos + Vector3.UP * 0.04), Vector3.ZERO, null, 0.001, true), "player doesn't fit against cover")
	lance.pos = face + Vector3.RIGHT * 0.46
	room.lances.append(lance)
	room._step_lances()
	room._step_lances()
	_check(room.lances.is_empty() and seat.hp == hp, "lance caught the enlarged target through cover")
	# The First sweeps past a bell stone. Only the player on the exposed side is struck.
	var first := room.first.body
	var stone := Rite.stone_at(room.world, 0)
	first.position = stone + Vector3.LEFT * 1.9
	first.yaw = PI * 0.5
	var hidden := stone + Vector3.RIGHT * 1.35
	var exposed := stone + Vector3.FORWARD * 2.0
	_check(not first._sees(hidden) and first._sees(exposed), "stone must shield only one of the two targets")
	first._enter(Hostile.State.WINDUP, Listener.SWEEP_LEFT + Config.DT * 0.5)
	out.clear()
	first.tick({0: hidden, 1: exposed}, 1, out)
	_check(out.size() == 1 and out[0][0] == "strike" and out[0][1] == 1, "First struck through a bell stone")
	print("PASS" if failures == 0 else "FAIL", " cover, ", failures, " failures")
	quit(0 if failures == 0 else 1)
