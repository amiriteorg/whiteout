extends SceneTree
## The first mission: everybody starts somewhere else, nothing hunts them until they have found each other, and nobody can get stuck in it.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/lost.gd

var checks := 0
var failures := 0
var told: Array[Array] = []


func check(ok: bool, what: String) -> void:
	checks += 1
	failures += int(not ok)
	print(" ok   " if ok else " FAIL ", what)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	for party: int in [1, 2, 3, 5]:
		await _with(party)
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(0 if failures == 0 else 1)


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame


func _with(party: int) -> void:
	print("a party of ", party)
	var room := Room.new()
	room.valley_seed = 70 + party
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	told.clear()
	var people: Array[Room.Seat] = []
	room.send.connect(func(to: Room.Seat, text: String) -> void:
		var said := Protocol.parse_server(text)
		if said.t == "ev" and not people.is_empty() and to == people[0]:
			for e: Array in said.e:
				if e[0] in ["lost", "met"]:
					told.append(e))
	for i in party:
		people.append(room.join("P%d" % i, "", i % 5).seat)
	await _ticks(5)
	room.begin()
	if party == 1:
		check(not room.lost.on, "somebody alone has nobody to find")
		room.queue_free()
		await _ticks(2)
		return
	check(room.lost.on, "they are scattered")
	var least := INF
	var guard := INF
	for a in people:
		for b in people:
			if a != b:
				least = minf(least, a.motor.pos.distance_to(b.motor.pos))
		for h in room.hostiles:
			if not h.parked and not h is Drifter and not h is Listener:
				guard = minf(guard, h.home.distance_to(a.motor.pos))
	check(least > 40.0, "well apart (%.0f m)" % least)
	check(guard > 45.0, "and none of them by a guard (%.0f m)" % guard)
	await _ticks(90)
	check(people.all(func(s: Room.Seat) -> bool: return s.motor.grounded and s.motor.pos.y > -1.0 and s.hp == s.full()), "on firm ground, unhurt")
	var moved := 0
	for s in people:
		var from := s.motor.pos
		for turn in 4:
			s.motor.pos = from
			for i in 40:
				PlayerMotor.step(s.body, s.motor, Vector2(0, -1), turn * PI * 0.5, 0.0, 0)
			if Hostile._flat(s.motor.pos - from).length() > 2.0:
				moved += 1
				break
		s.motor.pos = from
	check(moved == party, "with room to walk")
	check(not room.caller._may() and not room.blind._may() and not room.pace._may(), "nothing hunts them yet")
	check(JSON.parse_string(room.welcome(people[0])).lost == 1, "somebody who comes back is told")
	if party > 2:
		people[1].motor.pos = people[0].motor.pos + Vector3(3, 0.3, 0)
		await _ticks(40)
		check(room.lost.on and told.any(func(e: Array) -> bool: return e[0] == "met"), "two of them meet, the rest are still missing")
	if party == 5:
		room.lost._since = room.tick - Lost.SHOWN - 1
		await _ticks(40)
		check(room.lost.on and room.lost.shown, "after a while the compass helps")
		people[2].motor.pos = people[0].motor.pos + Vector3(-3, 0.3, 0)
		await _ticks(40)
		check(not room.lost.on and told[-1] == ["lost", 0.0, 1.0, 1.0], "three together are enough, and they hear that others are missing %s" % [told[-1]])
		room.lost.scatter()
		room.lost._since = room.tick
		room.lost._since = room.tick - Lost.LONGEST - 1
		await _ticks(40)
		check(not room.lost.on, "and it never lasts for ever")
	else:
		for i in party:
			people[i].motor.pos = people[0].motor.pos + Vector3(3.0 * i, 0.4, 0)
		await _ticks(40)
		check(not room.lost.on and told.any(func(e: Array) -> bool: return e[0] == "lost" and int(e[1]) == 0 and int(e[2]) == 1), "together, it's over and they hear it")
		check(room.pace._next - room.tick > 150 * 60, "and the night's clocks start only now")
	room.queue_free()
	await _ticks(2)
