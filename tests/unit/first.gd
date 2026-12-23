extends SceneTree
## The First: it stands untouched until a name is said, hears instead of seeing, is bound by three stones, and ends the night in one of three ways.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/first.gd

var failures := 0
var checks := 0
var room: Room
var one: Room.Seat
var two: Room.Seat
var told: Array[Array] = []
var first: First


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
	first = room.first
	_alone_with_it()
	var it := first.body
	check(it.state == Hostile.State.STILL and it in room.hostiles, "it stands on the lake from the start")

	# Before the name.
	_put(one, first.stones[0].pos, 2.0)
	check(room._act(one, "stone_0", "strike", "") == "too_early", "a stone struck before the name is said wakes nothing")
	room.arms.strike(it, 0, 500, false, Vector3.ZERO, 500.0, it.global_position)
	check(it.hp == it.full and it.state == Hostile.State.STILL, "and nothing hurts it")
	var faced := it.yaw
	room.case.stage = _stage("relay")
	_look_away()
	await _ticks(40)
	check(absf(angle_difference(it.yaw, faced)) > 0.5, "when the night goes on it faces somewhere else")
	faced = it.yaw
	room.case.stage = _stage("accuse")
	one.motor.pos = it.global_position + Vector3(0, 0, 14)
	one.yaw = 0.0
	await _ticks(40)
	check(it.yaw == faced, "but never while somebody looks")

	# The name is said.
	room.case.outcome = "solved"
	room.case.stage = _stage("pass")
	await _ticks(2)
	check(room.guide._known({"requires": ["stage:pass"]}), "Orm can speak of it now")
	_put(one, first.stones[0].pos, 9.0)
	check(room._act(one, "stone_0", "strike", "") == "range", "a stone is struck from close by")
	_put(one, first.stones[0].pos, 2.0)
	_put(two, first.stones[2].pos, 2.0)
	told.clear()
	check(room._act(one, "stone_0", "strike", "") == "" and first.state == First.UP, "a stone struck now wakes it")
	await _ticks(3)
	check(it.state == Hostile.State.WAKE and _said("wake").size() == 2, "it stands up, and everybody is told")
	await _ticks(roundi(4.0 * 60))
	check(it.up() and it.global_position.distance_to(it.home) < 3.0, "standing up takes it four seconds")
	check(first.stones[0].taken > 0.8 or first.stones[0].bound, "meanwhile the stone takes hold")
	await _ticks(60)
	check(first.bound() == 1 and _said("bound").size() == 2, "one thread holds it")

	# It is blind.
	_alone_with_it()
	_put(one, it.global_position, 4.0)
	_put(two, it.global_position, 20.0)
	it.heard = Vector3.INF
	it.loud = 0.0
	one.hp = one.full()
	await _ticks(240)
	check(one.hp == one.full(), "somebody who stands still four steps away isn't struck")
	var before := it.global_position
	it.heard = Vector3.INF
	it.loud = 0.0
	first.sound(it.global_position + Vector3(18, 0, 0), 30.0)
	first.sound(it.global_position + Vector3(-18, 0, 0), 14.0)
	check(it.heard.x > before.x, "of two sounds it takes the louder")
	it.throw_cooldown = 9.0
	await _ticks(120)
	check(it.global_position.x > before.x + 1.0, "and goes there")
	var place := it.global_position + it._ahead() * 2.5
	one.motor.pos = place
	one.hp = one.full()
	it._enter(Hostile.State.WINDUP, Listener.SWEEP)
	it.heard = place
	it.loud = 30.0
	await _ticks(60)
	check(one.hp == one.full(), "a blow announces itself for a second")
	await _ticks(30)
	check(one.hp < one.full(), "and then it lands where the noise was")

	# Its patience with a thread.
	first.stones[0].bound = true
	_put(one, it.home, 60.0)
	_put(two, it.home, 60.0)
	it.heard = Vector3.INF
	it.loud = 0.0
	it._enter(Hostile.State.AWAKE)
	var t := 0
	while first.bound() == 1 and t < 40 * 60:
		await _ticks(10)
		t += 10
	check(first.bound() == 0 and it.global_position.distance_to(first.stones[0].pos) < 5.0, "with nothing to hear it goes and pulls the thread out (%d s)" % (t / 60))
	_put(one, first.stones[0].pos, 2.0)
	check(room._act(one, "stone_0", "strike", "") == "resting", "that stone has to rest")
	first.stones[0].bound = true
	first.stones[0].order = 1
	first._step_body()
	it.global_position = first.stones[0].pos + Vector3(2.5, 0, 0)
	it.loud = 0.0
	it.heard = Vector3.INF
	it._enter(Hostile.State.SEARCH, Listener.LEAN)
	await _ticks(60)
	first.sound(it.global_position + Vector3(12, 0, 0), 30.0)
	await _ticks(5)
	check(it.state != Hostile.State.SEARCH and first.bound() == 1, "a loud friend draws it off a thread in time")
	it.throw_cooldown = 0.0
	room.arms.strike(it, 0, 4000, false, Vector3.ZERO, 0.0, it.global_position)
	check(it.hp >= it.full * 0.39 and first.state == First.UP, "standing, it can't be brought down")
	room.arms.strike(it, 0, 1, false, Vector3.ZERO, 500.0, it.global_position)
	check(it.state == Hostile.State.STAGGER, "but it can be staggered")

	# On its knees.
	_bind_all()
	await _ticks(2)
	check(first.state == First.KNEELING and it.state == Hostile.State.KNEEL, "three threads and it kneels")
	_alone_with_it()
	await _ticks(First.KNEEL + 5)
	check(first.state == First.UP and first.bound() == 2, "after a minute it rises, and one thread is gone")
	_bind_all()
	await _ticks(2)
	_put(one, it.global_position, 5.0)
	_put(two, it.global_position, 30.0)
	await _ticks(7 * 60)
	check(first.state == First.KNEELING and first.hush == 0.0, "one of two standing still beside it isn't enough")
	_put(two, it.global_position, 6.0)
	await _ticks(180)
	check(first.hush > 0.4, "both are")
	room.arms._heard(one.motor.pos, 30.0)
	check(first.hush == 0.0, "a shot spoils it")
	told.clear()
	await _ticks(roundi(First.HUSH * 60) + 5)
	check(first.state == First.OVER and first.how == "sleep", "six quiet seconds and it sleeps")
	room._hurt(one, 9999)
	check(one.alive() and not room.ended, "nothing can hurt anybody after that")
	await _ticks(First.LAST + 5)
	var page := _page()
	check(room.ended and page.outcome == "sleep" and page.title != "" and page.after != "", "and the last page comes")

	# The other two endings, and the way over the pass.
	await _begin_again()
	_bind_all()
	await _ticks(2)
	_put(one, first.body.global_position, 2.2)
	_put(two, first.body.global_position, 30.0)
	check(room._act(one, "first", "listen", "") == "" and first.holder == one.id, "somebody can put a hand on its stone")
	await _ticks(120)
	check(room._act(two, "first", "listen", "") == "range", "from beside it, not from afar")
	room._act(one, "first", "listen", "")
	check(first.holder == -1 and first.hand == 0.0, "and think better of it")
	room._act(one, "first", "listen", "")
	await _ticks(60)
	_put(one, first.body.global_position, 12.0)
	await _ticks(2)
	check(first.holder == -1, "or be pulled away")
	_put(one, first.body.global_position, 2.2)
	room._act(one, "first", "listen", "")
	told.clear()
	await _ticks(roundi(First.HAND * 60) + First.LAST + 10)
	page = _page()
	check(room.ended and page.outcome == "listen" and page.who == "One", "whoever holds on takes its place, by name")
	await _begin_again()
	_bind_all()
	await _ticks(2)
	told.clear()
	for i in 40:
		room.arms.strike(first.body, 0, 60, false, Vector3.ZERO, 0.0, first.body.global_position)
	await _ticks(3)
	check(first.how == "broken" and _said("end")[0][2] == "broken", "on its knees it can be broken")
	check(room.hostiles.any(func(h: Hostile) -> bool: return h.awake and h != first.body), "and all of them wake")
	await _ticks(First.LAST + 5)
	check(room.ended and _page().outcome == "broken", "that is an ending too")
	await _begin_again()
	check(first.state == First.QUIET and first.body.state == Hostile.State.STILL and first.bound() == 0 and room.hostiles.count(first.body) == 1, "a new night begins with it standing as before")
	_put(one, first.stones[1].pos, 2.0)
	room._act(one, "stone_1", "strike", "")
	await _ticks(30)
	_put(one, Vector3(0, 0, 128), 0.0)
	_put(two, Vector3(0, 0, 128), 3.0)
	await _ticks(First.LONELY + 10)
	check(first.state == First.QUIET, "left alone it goes back to listening")
	told.clear()
	room.case.stage = _stage("leave")
	for s: Room.Seat in [one, two]:
		s.motor.pos = room._spot("extract")
	await _ticks(5)
	check(room.ended and _page().outcome == "solved", "and the pass is still a way out")

	print("PASS: %d checks, 0 failed" % checks if failures == 0 else "FAILED: %d of %d checks" % [failures, checks])
	quit(failures)


func _begin_again() -> void:
	room._act(one, "self", "again", "")
	await _ticks(5)
	first = room.first
	room.case.outcome = "solved"
	room.case.stage = _stage("pass")
	_alone_with_it()
	await _ticks(2)


func _stage(id: String) -> int:
	for i in room.case.data.stages.size():
		if room.case.data.stages[i].id == id:
			return i
	return -1


func _bind_all() -> void:
	if first.state == First.QUIET:
		first.state = First.UP
		first.body.stand_up()
	for i in 3:
		first.stones[i].struck = true
		first.stones[i].bound = true
		first.stones[i].order = i + 1


func _put(s: Room.Seat, at: Vector3, off: float) -> void:
	s.motor.pos = at + Vector3(off, 0.05, 0)
	s.motor.vel = Vector3.ZERO
	s.hp = s.full()


func _look_away() -> void:
	for s: Room.Seat in [one, two]:
		s.motor.pos = first.body.global_position + Vector3(0, 0, 30)
		s.yaw = PI


## Nobody but the First: the rest stand far away.
func _alone_with_it() -> void:
	for h in room.hostiles:
		if h != room.first.body:
			h.global_position = Vector3(-260, 60, -260)
			h.home = h.global_position
			h.active = false
	room.caller._until = room.tick + 1000000
	room.pace._next = room.tick + 1000000


func _said(what: String) -> Array:
	var out := []
	for t in told:
		if t[1].t == "ev":
			for e: Array in t[1].e:
				if e[0] == "first" and e[1] == what:
					out.append(e)
	return out


func _page() -> Dictionary:
	for t in told:
		if t[1].t == "end":
			return t[1]
	return {}


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame
