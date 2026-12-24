extends SceneTree
## No task needs more than three people, however many have come, and nobody who wanders off can hold up the rest.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/team.gd

var failures := 0
var room: Room
var party: Array[Room.Seat] = []


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	failures += int(not ok)
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	for i in 5:
		party.append(room.join("P%d" % i, "", i).seat)
	for i in 5:
		await physics_frame
	for h in room.hostiles:
		h.queue_free()
	room.hostiles.clear()
	room.set_physics_process(false)
	_winch()
	_show()
	_sleep()
	print("%s %d failures" % ["PASS" if failures == 0 else "FAIL", failures])
	quit(mini(failures, 1))


func _apart() -> void:
	for i in party.size():
		party[i].motor.pos = Vector3(-40 + i * 20, 0.05, 20)
		party[i].beside = 0


func _winch() -> void:
	var lift := room._spot("lift")
	check(room._pull() == 1.0, "nothing to pull yet")
	room.case.hold_left = 70.0
	var before := 0.0
	for n in 6:
		_apart()
		for i in n:
			party[i].motor.pos = lift + Vector3(i, 0, 0)
		var pull := room._pull()
		check(pull > before if n <= Config.TEAM else pull == before, "%d at the winch: %.2f" % [n, pull])
		before = pull
	_apart()
	check(room._pull() > 0.3, "it turns on when everybody has run away")
	for i in 4:
		party[i].connected = false
	check(room._pull() == 1.0, "somebody alone pulls as fast as ever")
	for s in party:
		s.connected = true
	room.case.hold_left = 0.0


func _show() -> void:
	_apart()
	room.case.party_changed(5)
	room.case.examine(0, "clue_cabin")
	check(room.case.held_by(0) == "e01" and room.case.held_by(1) == "", "a paper in one pocket")
	for i in 40:
		room.tick = (i + 1) * 15
		room._show_and_tell()
	check(not room.case.facts.e01.shared, "alone it stays there")
	party[3].motor.pos = party[0].motor.pos + Vector3(3, 0, 0)
	for i in Room.SHOWING / 15 - 1:
		room._show_and_tell()
	check(not room.case.facts.e01.shared, "running past isn't showing it")
	room._show_and_tell()
	check(room.case.facts.e01.shared, "a moment together and everybody knows")


func _sleep() -> void:
	var first := room.first
	var at := first.body.global_position
	for n: int in [2, 3]:
		_apart()
		first.state = First.KNEELING
		first.hush = 0.0
		first._knelt = -1000
		first._until = 1000000
		room.tick = 100000
		for i in n:
			party[i].motor.pos = at + Vector3(1.5, 0, i - 1.0)
			party[i].motor.vel = Vector3.ZERO
			party[i].hurt_at = -1000
		party[4].motor.vel = Vector3(5, 0, 0)
		for i in 60:
			first._step_choice()
		check((first.hush > 0.05) == (n == 3), "%d of five still beside the First: %.2f" % [n, first.hush])
	party[1].motor.vel = Vector3(5, 0, 0)
	var was := first.hush
	first._step_choice()
	check(first.hush < was, "one of them fidgets")
