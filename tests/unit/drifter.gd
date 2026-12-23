extends SceneTree
## The Drifters: they come with the dark, to a light under the open sky, cry before they fall, and take the light and throw whoever carried it.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/drifter.gd

var failures := 0
var checks := 0
var room: Room
var one: Room.Seat
var two: Room.Seat
var it: Drifter
var told: Array[Array] = []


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
	room.caller._until = room.tick + 1000000
	room.pace._next = room.tick + 1000000
	var all := room.hostiles.filter(func(h: Hostile) -> bool: return h is Drifter)
	it = all[0]
	check(all.size() == 3 and it.allowed and not all[1].allowed, "two people are visited by one of them")
	for h in room.hostiles:
		if h != it:
			h.global_position = Vector3(-260, 60, -260)
			h.home = h.global_position
	var open_ice: Vector3 = room._ground(room.world.landmarks.lake + Vector3(8, 6, 34))
	_put(one, open_ice)
	_put(two, open_ice + Vector3(5, 0, 0))
	it.timer = 0.0
	await _ticks(180)
	check(it.state == Hostile.State.STILL, "by day it doesn't come")
	_night()
	one.lamp = 2
	two.lamp = 2
	await _ticks(240)
	check(it.state == Hostile.State.STILL, "nor to people without a light")
	_put(one, room.world.landmarks.refuge + Vector3(0, 0.2, 0))
	one.lamp = 1
	await _ticks(180)
	check(Drifter.roofed.get(one.id, false) and it.state == Hostile.State.STILL, "nor to the lodge")
	_put(one, room._ground(Vector3(95.5, 4.0, -10.0)))
	await _ticks(180)
	check(Drifter.roofed.get(one.id, false) and it.state == Hostile.State.STILL, "nor under a roof")
	_put(one, open_ice)
	told.clear()
	await _until(func() -> bool: return it.state == Hostile.State.WAKE, 400)
	check(it.target_id == one.id and it.global_position.y > open_ice.y + 6.0, "to a lantern under the open sky it does, from above")
	await _ticks(Config.SNAPSHOT_EVERY + 1)
	check(_rows().size() > 0, "and it can be seen then")

	await _until(func() -> bool: return it.state == Hostile.State.CROUCH, 1500)
	check(it.state == Hostile.State.CROUCH and one.hp == one.full(), "it circles first, and cries")
	one.lamp = 2
	await _ticks(20)
	check(it.state == Hostile.State.SEARCH and one.hp == one.full(), "put the light out in time and it loses you")
	one.lamp = 1
	await _until(func() -> bool: return it.state == Hostile.State.CROUCH, 1800)
	var cried := room.tick
	await _until(func() -> bool: return it.state == Hostile.State.LEAP, 120)
	check(room.tick - cried > 50, "it cries for a second before it falls")
	await _until(func() -> bool: return it.state == Hostile.State.STRIKE, 200)
	check(one.hp < one.full() and one.hp > 60, "whoever stays is hurt a little")
	check(one.motor.vel.y > 5.0 and one.motor.vel.x < -3.0, "and thrown up, away from their friend")
	check(not room.lit(one) and one.lamp == 1, "their light is gone")
	await _ticks(3)
	check(_events("snuffed").size() == 2, "and everybody is told")
	await _ticks(Room.DARKENED)
	check(room.lit(one), "it burns again after a while")

	_put(one, open_ice)
	await _until(func() -> bool: return it.state == Hostile.State.CROUCH, 2400)
	await _until(func() -> bool: return it.state == Hostile.State.LEAP, 120)
	one.hp = one.full()
	one.motor.pos += Vector3(0, 0, 6)
	await _ticks(100)
	check(one.hp == one.full(), "step aside while it falls and it misses")
	_put(one, open_ice)
	await _until(func() -> bool: return it.state == Hostile.State.STALK, 400)
	room.arms.strike(it, 0, 20, false, Vector3.ZERO, 60.0, it.global_position)
	check(it.state == Hostile.State.STAGGER, "a good hit throws it off")
	told.clear()
	room.arms.strike(it, 0, 99, false, Vector3.ZERO, 0.0, it.global_position)
	await _ticks(3)
	check(it.state == Hostile.State.DOWN and _events("npc_down").size() == 2, "and it can be brought down")
	await _ticks(90)
	told.clear()
	await _ticks(6)
	check(_rows().is_empty(), "then there is nothing there")
	room.first.state = First.UP
	it._enter(Hostile.State.STILL, 0.5)
	await _ticks(240)
	check(it.state == Hostile.State.STILL, "it keeps away from the First")

	print("PASS: %d checks, 0 failed" % checks if failures == 0 else "FAILED: %d of %d checks" % [failures, checks])
	quit(failures)


func _night() -> void:
	for i in room.case.data.stages.size():
		if room.case.data.stages[i].id == "observatory":
			room.case.stage = i


func _put(s: Room.Seat, at: Vector3) -> void:
	s.motor.pos = at + Vector3(0, 0.05, 0)
	s.motor.vel = Vector3.ZERO
	s.motor.stun = 0
	s.hp = s.full()


func _until(done: Callable, most: int) -> void:
	for i in most:
		if done.call():
			return
		await physics_frame


func _events(what: String) -> Array:
	var out := []
	for t in told:
		if t[1].t == "ev":
			for e: Array in t[1].e:
				if e[0] == what:
					out.append(e)
	return out


func _rows() -> Array:
	var out := []
	for t in told:
		if t[1].t == "s":
			for n: Array in t[1].n:
				if int(n[0]) == it.id:
					out.append(n)
	return out


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame
