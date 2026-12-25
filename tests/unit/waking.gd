extends SceneTree
## Whoever goes down comes back near by, but never in the middle of what took them. Somebody alone at the relay lost all seven flames in
## ninety seconds, each time on the same spot.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/waking.gd

var checks := 0
var failures := 0
var room := Room.new()


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	failures += int(not ok)
	print("  ok   " if ok else " FAIL  ", what)


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame


func _run() -> void:
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	var seat: Room.Seat = room.join("Kira", "", 0).seat
	await _ticks(5)
	for h in room.hostiles:
		h.park(Vector3.UP * 500.0)
	var foes := room.hostiles.filter(func(h: Hostile) -> bool: return h.kind == "sentinel").slice(0, 3)
	for key: String in ["relay", "cabin", "woods", "archive", "pass", "hamlet", "bridge"]:
		var middle: Vector3 = room.world.landmarks[key]
		for walked: bool in [false, true]:
			seat.checkpoint = key
			seat.calm.clear()
			for f: Hostile in foes:
				f.park(Vector3.UP * 500.0)
			var quiet := Vector3.INF
			for turn in 16:
				quiet = room._ground(middle + Vector3(0, 6, 31).rotated(Vector3.UP, turn * TAU / 16.0), 20.0)
				if quiet != Vector3.INF and room._fits(seat, quiet):
					break
			room._spawn(seat)
			check(seat.motor.pos.distance_to(middle) < 6.0, key + ": with nobody there they wake in the middle of it")
			if walked:
				seat.calm.append(quiet)
			for f: Hostile in foes:
				f.set_out(middle + Vector3(1.5 * foes.find(f), 0.2, 1), seat.id, middle)
			room._spawn(seat)
			var at := seat.motor.pos
			var nearest: float = foes.map(func(f: Hostile) -> float: return f.global_position.distance_to(at)).min()
			check(nearest >= Room.PEACE and at.distance_to(middle) < 60.0, "%s%s: awake enemies there, so %.0f m off" % [key, " on foot" if walked else "", nearest])
			check(not WorldBuilder.wet(room.world, at) and room._fits(seat, at) and room._ground(at + Vector3.UP, 3.0) != Vector3.INF, "on dry ground, and free")
			if walked:
				check(at.distance_to(quiet) < 1.0, "where they last had peace")
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)
