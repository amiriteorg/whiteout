extends SceneTree
## Inspect the actual herds once the room has put them down, before they take their first step.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/footing.gd [-- --runs=32]

var failures := {}
var count := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var seeds := range(1, int(Args.parse().get("runs", 16)) + 1)
	for special in [47, 77, 2026]:
		if special not in seeds:
			seeds.append(special)
	for seed in seeds:
		var room := Room.new()
		room.valley_seed = seed
		room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
		root.add_child(room)
		var seat: Room.Seat = room.join("Kira", "", 0).seat
		while room._unsettled:
			await physics_frame
		room.set_physics_process(false)
		await physics_frame
		var wild := 0
		for h in room.hostiles:
			if not h is Drifter and not h.parked:  # those wait nowhere until they are sent
				_check(room, h.kind, h.global_position, Hostile.girth(h.kind), h.spec.height * 0.5)
		for a in room.animals:
			if a.kind == "eagle" or a is Spirit and a.kind not in ["elk", "owl"]:
				continue
			_check(room, a.kind, a.pos, a.girth(), 0.35 + 0.35 * a.spec.size)
			wild += 1
			for b in room.animals:
				if b.id > a.id and b.state not in [Animal.State.HIDDEN, Animal.State.RIDDEN] and a.pos.distance_to(b.pos) < a.girth() + b.girth():
					_fail(room, "overlap " + a.kind + " and " + b.kind, a.pos)
		if wild < 60:
			_fail(room, "missing herd", Vector3.ZERO)
		# Two friends face the same way, calling for help together.
		var friend: Room.Seat = room.join("Silva", "", 3).seat
		for s: Room.Seat in [seat, friend]:
			s.motor.pos = Vector3(95.5, 2.15, -10)
			s.yaw = 0.0
			room.spells.cast(s, "wolf")
		var wolves := room.spells.helpers
		if wolves.size() != 2 or wolves[0].pos.distance_to(wolves[1].pos) < 0.42:
			_fail(room, "two wolves in one spot", seat.motor.pos)
		room.queue_free()
		await physics_frame
	print("PASS" if failures.is_empty() else "FAIL", " ", count, " starts, failures ", failures)
	quit(0 if failures.is_empty() else 1)


func _check(room: Room, kind: String, at: Vector3, radius: float, height: float) -> void:
	count += 1
	var probe := Aim.probe(radius - 0.025)
	probe.transform.origin = at + Vector3.UP * height
	if at.distance_to(room._ground(at + Vector3.UP * 0.45, 12.0)) > 0.12:
		_fail(room, "off ground " + kind, at)
	if not room.senses.space.intersect_shape(probe, 1).is_empty():
		_fail(room, "inside scenery " + kind, at)


func _fail(room: Room, reason: String, at: Vector3) -> void:
	if not failures.has(reason):
		print(" FAIL ", reason, " seed ", room.tonight, " at ", at)
	failures[reason] = failures.get(reason, 0) + 1
