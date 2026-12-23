extends SceneTree
## Same five paths, commands, seed and tick count for before/after profiles. No network or latency in this benchmark.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/integration/five_profile.gd

var signature := 0
var count := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var room := Room.new()
	var meter := preload("five_room.gd").new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	for i in 5:
		room.join("Bot%d" % i, "", i % Kit.PEOPLE.size())
	for i in 120:
		await physics_frame
	room.send.connect(func(_seat: Room.Seat, frame: String) -> void:
		if '"t":"s"' in frame:
			signature = hash([signature, frame.hash()])
			count += 1)
	room.step_probe = meter.record
	for k in 1800:
		for s in room.seats:
			var yaw := snappedf(s.id * 0.9 + sin(k * 0.01), 0.0001)
			var buttons := Config.B_JUMP if k % 160 in [0, 25] else Config.B_SPRINT
			room.commands(s, [[k + 1, Vector2.UP, yaw, -0.08, buttons]], room.tick)
		await physics_frame
	room.step_probe = Callable()
	meter.steps.sort()
	print("PROFILE ", JSON.stringify({"snapshots": count, "signature": signature, "sections_us": meter.totals,
		"ticks": meter.steps.size(), "total_us": meter.active_us, "p95_us": meter.steps[1710], "p99_us": meter.steps[1782]}))
	quit(0 if count == 2250 else 1)
