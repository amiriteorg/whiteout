extends SceneTree
## What several people owe each other: a hand that gets somebody up, a stand at the lift that stays one, and a gate that waits.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/party.gd

var failures := 0
var checks := 0
var room: Room
var party: Array[Room.Seat] = []
var told := {}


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
	for i in 4:
		party.append(room.join("P%d" % i, "", i).seat)
	room.send.connect(func(s: Room.Seat, text: String) -> void:
		var m: Dictionary = JSON.parse_string(text)
		if m.has("p") and m.has("k"):
			told[s.id] = m)
	await _ticks(60)
	room.caller._until = 1 << 40
	room.pace._next = 1 << 40
	await _hand()
	await _waves()
	await _stones()
	await _gate()
	await _wolf()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _hand() -> void:
	_quiet()
	var down := party[0]
	var friend := party[2]
	friend.look = 0
	down.motor.pos = room._ground(Vector3(8, 20, -240), 60.0)
	friend.motor.pos = down.motor.pos + Vector3(1.2, 0, 0)
	room._hurt(down, 9999)
	check(not down.alive(), "somebody is down")
	var t := 0
	while not down.alive() and t < 400:
		if t % 30 == 0:
			room._act(friend, str(down.id), "revive", "")
		await _ticks(1)
		t += 1
	check(down.alive() and t < Config.REVIVE_TICKS + 10, "asking for it again and again helps them up in the same time (%d ticks)" % t)
	room._hurt(down, 9999)
	down.grace_until = 0
	room._hurt(down, 9999)
	var where := down.motor.pos
	down.downed_until = room.tick + 60
	room._act(friend, str(down.id), "revive", "")
	await _ticks(100)
	check(not down.alive() and down.motor.pos.distance_to(where) < 1.0, "the cold takes nobody out of a friend's hands")
	check(int(told[down.id].get("by", -1)) == friend.id, "and whoever lies there is told who has them")
	await _ticks(80)
	check(down.alive() and down.motor.pos.distance_to(where) < 1.0, "until they stand")


## A party that fights at the lift always has some of them round it, all of them alive, and never a crowd.
func _waves() -> void:
	_quiet()
	var lift := room._spot("lift")
	for i in 4:
		party[i].motor.pos = room._ground(lift + Vector3(i - 1.5, 4, 2), 12.0)
		party[i].hp = party[i].full()
		party[i].downed_until = 0
	await _ticks(30)
	var came := 0
	var most := 0
	var empty := 0
	var dead := 0
	for wave in 8:
		var before := _round(lift).size()
		room._send_wave(lift, 4, 5)
		await _ticks(2)
		var there := _round(lift)
		came += there.size() - before
		dead += there.filter(func(h: Hostile) -> bool: return h.hp <= 0).size()
		for k in 60 * 9:
			if k % 60 == 0:
				for s in party:
					s.grace_until = room.tick + 200
				most = maxi(most, _round(lift).size())
				empty += int(_round(lift).is_empty())
				var some := _round(lift)
				if k % 180 == 0 and not some.is_empty():
					room.arms.strike(some[0], 0, 9999, false, Vector3.ZERO, 0.0, some[0].global_position)
			await _ticks(1)
	check(came >= 14 and dead == 0, "eight waves bring living ones each time (%d)" % came)
	check(most <= 6 and empty < 10, "never a crowd, seldom nobody (%d at most, %d s of 72 alone)" % [most, empty])


func _round(at: Vector3) -> Array[Hostile]:
	return room.hostiles.filter(func(h: Hostile) -> bool:
		return not h is Listener and not h is Drifter and h.state != Hostile.State.DOWN and h.awake and h.global_position.distance_to(at) < 40.0)


## Four at three stones at once still have to take them one after the other.
func _stones() -> void:
	_quiet()
	room.case.outcome = "solved"
	room.case.stage = _stage("pass")
	var first := room.first
	for i in 3:
		party[i].motor.pos = first.stones[i].pos + Vector3(2, 0.1, 0)
	party[3].motor.pos = first.stones[0].pos + Vector3(-2, 0.1, 0)
	await _ticks(5)
	for i in 3:
		check(room._act(party[i], "stone_%d" % i, "strike", "") == "", "stone %d is struck" % i)
	var t := 0
	var at_once := 0
	var last := [0.0, 0.0, 0.0]
	while first.bound() < 3 and t < 60 * 60:
		for s in party:
			s.grace_until = room.tick + 200
		await _ticks(1)
		t += 1
		var rising := 0
		for i in 3:
			rising += int(first.stones[i].taken > last[i])
			last[i] = first.stones[i].taken
		at_once = maxi(at_once, rising)
	check(at_once == 1 and t > 13 * 60 and t < 40 * 60, "one stone after another (%.1f s)" % (t / 60.0))
	await _ticks(2)
	check(first.state == First.KNEELING, "then it kneels")
	for s in party:
		s.motor.pos = first.body.global_position + Vector3(4, 0.1, 0)
	await _ticks(5 * 60)
	check(first.hush == 0.0, "wondering what to do decides nothing yet")


func _gate() -> void:
	room.case.stage = _stage("leave")
	party[0].motor.pos = room._spot("extract")
	await _ticks(10)
	check(party[0].escaped and told[1].has("gate"), "everybody is told how long the gate stays open")
	var was := int(told[1].gate)
	await _ticks(180)
	check(int(told[1].gate) == was and not room.ended, "it waits while somebody is still with the First")
	room.first._go_quiet()
	await _ticks(180)
	check(int(told[1].gate) <= was - 2, "and then it counts")


## A wolf that stands in the way is walked round.
func _wolf() -> void:
	_quiet()
	var h := Hostile.create(990, "sentinel", Vector3(8, 0, -240), PI)
	h.go_round()
	check(absf(h._detour) > 1.0, "one that is stopped turns aside")
	h.free()


func _quiet() -> void:
	room.animals.clear()
	for s in party:
		s.motor.vel = Vector3.ZERO
		s.hp = s.full()
		s.downed_until = 0
		s.grace_until = 0


func _stage(id: String) -> int:
	for i in room.case.data.stages.size():
		if room.case.data.stages[i].id == id:
			return i
	return -1


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame
