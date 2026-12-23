extends SceneTree
## The seven flames: what puts one out, what lights one, what doesn't count, and how the night is lost and begun again.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/seven.gd

var failures := 0
var checks := 0
var room: Room
var one: Room.Seat
var two: Room.Seat
var told: Array[Array] = []  # [seat id, message]
var spot := Vector3.ZERO


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	one = room.join("One", "", 0).seat
	two = room.join("Two", "", 2).seat
	room.send.connect(func(s: Room.Seat, text: String) -> void: told.append([s.id, JSON.parse_string(text)]))
	await _ticks(60)
	_quiet()
	spot = room._ground(room.world.landmarks.lake + Vector3(0, 6, 0))
	var c := room.seven
	check(c.lit == 7 and int(JSON.parse_string(room.welcome(one)).flames) == 7, "seven burn when the night begins, and whoever arrives is told")

	# The snow.
	_fall(one)
	await _ticks(30)
	check(c.lit == 7, "falling costs nothing yet")
	room._act(two, str(one.id), "revive", "")
	await _ticks(200)
	check(one.alive() and c.lit == 7, "somebody helped up in time costs nothing")
	told.clear()
	_fall(one)
	one.downed_until = room.tick + 5
	await _ticks(12)
	check(one.alive() and c.lit == 6, "somebody left lying costs a flame")
	check(_events("flame").size() == 2 and _events("flame")[0] == ["flame", 6.0, "snow", float(one.id)], "and everybody is told which and why")
	two.held_until = room.tick + 10000
	two.connected = false
	_fall(two)
	two.downed_until = room.tick + 5
	await _ticks(12)
	check(c.lit == 6, "somebody who has lost their connection costs nothing")
	two.connected = true

	# The ice.
	_together()
	one.motor.pos = spot + Vector3(70, 0, 0)
	check(room.caller._shut_in(one), "a ring closes")
	_together_except(one)
	await _ticks(Seven.LEFT - 60)
	check(c.lit == 6 and room.caller.holds(one), "there is time to come for them")
	await _ticks(90)
	check(c.lit == 5 and c.out[-1][0] == "ice", "left too long, a flame goes out")
	await _ticks(Seven.LEFT + 60)
	check(c.lit == 5, "once, however long it lasts")
	_read_signs()
	check(room.caller.ring.is_empty() and c.lit == 6, "reading the signs frees them and lights one")
	await _ticks(5)  # the old ice has to be out of the world
	one.motor.pos = spot + Vector3(70, 0, 0)
	room.caller._shut_in(one)
	await _ticks(60)
	room.caller.ring.hits = Caller.ICE
	room.caller.struck(room.caller.ring.body, Caller.ICE)
	check(room.caller.ring.is_empty() and c.lit == 6, "breaking the ice frees them and lights nothing")

	# The chests.
	room.hoard._open(room.hoard.chests[0], two, true)
	check(c.lit == 7, "a chest lights one")
	await _ticks(2)
	told.clear()
	room.hoard._open(room.hoard.chests[1], two, true)
	await _ticks(2)
	check(c.lit == 7 and _events("flame").is_empty(), "never more than seven")

	# Once somebody is through the gate.
	two.escaped = true
	c.lose("snow", one)
	check(c.lit == 7, "nothing is lost any more when somebody is through the gate")
	two.escaped = false

	# All of it.
	told.clear()
	for i in 7:
		_fall(one)
		one.downed_until = room.tick + 2
		await _ticks(5)
	var ends := told.filter(func(t: Array) -> bool: return t[1].t == "end")
	check(room.ended and ends.size() == 2, "the seventh ends it for both at once")
	var last: Dictionary = ends[0][1]
	check(last.outcome == "lost" and last.out.size() == 9 and last.party.size() == 2, "the last page says what put them out")
	var said := JSON.stringify(last)
	check(last.chain.is_empty() and not last.has("culprit"), "and gives nothing of the case away")
	for line: String in room.case.data.chain:
		if said.contains(line):
			check(false, "the truth is on the last page")
	_fall(one)
	one.downed_until = room.tick + 2
	await _ticks(8)
	check(told.filter(func(t: Array) -> bool: return t[1].t == "end").size() == 2 and one.alive(), "it ends once, and people still get up")
	check(room._act(two, "self", "again", "") == "" and not room.ended and c.lit == 7 and c.out.is_empty(), "and it can be begun again at once")
	await _ticks(30)
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures > 0 else 0)


func _quiet() -> void:
	for h in room.hostiles:
		h.queue_free()
	room.hostiles.clear()
	room.caller._until = 1 << 40
	room.pace._next = 1 << 40


func _fall(seat: Room.Seat) -> void:
	seat.motor.pos = spot if seat == one else spot + Vector3(1.4, 0, 0)
	(two if seat == one else one).motor.pos = spot + (Vector3(1.4, 0, 0) if seat == one else Vector3.ZERO)
	room._hurt(seat, 999)


func _together() -> void:
	one.motor.pos = spot
	two.motor.pos = spot + Vector3(1.4, 0, 0)


func _together_except(_held: Room.Seat) -> void:
	two.motor.pos = spot


func _read_signs() -> void:
	var c := room.caller
	for want: int in c.ring.order.duplicate():
		var i: int = c.ring.stones.find(want)
		two.motor.pos = room._ground(Snare.stone_at(c.ring.pos, i) + Vector3.UP * 4.0)
		room._act(two, "sign_%d" % i, "touch", "")


func _events(kind: String) -> Array:
	var out := []
	for t in told:
		if t[1].t == "ev":
			out.append_array(t[1].e.filter(func(e: Array) -> bool: return e[0] == kind))
	return out


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame
