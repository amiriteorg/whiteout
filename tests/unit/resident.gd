extends SceneTree
## A resident on a stroll stops for whoever walks up to them, so that nobody has to chase an answer.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/resident.gd


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var room := Room.new()
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/borrowed_light.json")
	root.add_child(room)
	var seat: Room.Seat = room.join("Kira", "", 0).seat
	room.company.lobby = false
	for i in 5:
		await physics_frame
	for h in room.hostiles:
		h.damage(9999, -1)
	var failed := 0
	for r in room.residents:
		var away := Vector3.INF
		for i in 12:  # somewhere on their round, a few steps from the post
			var at := room._ground(r.post + Vector3(3.2, 1.0, 0).rotated(Vector3.UP, i * TAU / 12), 3.0)
			if at != Vector3.INF and WorldBuilder.can_reach(room.get_world_3d().direct_space_state, r.post, at, 5.0):
				away = at
				break
		if away == Vector3.INF:
			print("  FAIL ", r.key, " has nowhere to stroll")
			failed += 1
			continue
		r.pos = away
		r.goal = r.post
		r.act = Resident.Act.STROLL
		seat.motor = PlayerMotor.MotorState.new()
		seat.motor.pos = away + (away - r.post).normalized() * 1.5 + Vector3.UP * 0.1
		for i in 180:
			await physics_frame
		var ok := r.pos.distance_to(away) < 0.3 and r.act in [Resident.Act.WATCH, Resident.Act.STARE, Resident.Act.FLINCH]
		print("  ok   " if ok else "  FAIL ", r.key, " waits (moved %.1f m)" % r.pos.distance_to(away))
		failed += 0 if ok else 1
		seat.motor.pos = r.post + Vector3(0, 60, 0)  # gone again
		seat.motor.pos = room.world.spawns[0].origin if r.post.distance_to(room.world.spawns[0].origin) > 40.0 else Vector3(40, 0.1, 20)
		for i in 600:
			await physics_frame
		ok = r.pos.distance_to(r.post) < Resident.TETHER + 1.0
		print("  ok   " if ok else "  FAIL ", r.key, " goes back to their round")
		failed += 0 if ok else 1
	print("PASS" if failed == 0 else "FAIL %d" % failed)
	quit(1 if failed else 0)
