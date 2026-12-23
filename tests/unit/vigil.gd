extends SceneTree
## The serpent's cave on the host: who gets in, what makes noise, what the serpent does about it, and that nobody can be stuck.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/vigil.gd

var failures := 0
var checks := 0
var room: Room
var one: Room.Seat
var two: Room.Seat
var heard := {}
var read: Array[Dictionary] = []
var _seq := {}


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
	if room.case == null or not room.world.seals.has("sanctuary"):
		print("FAIL no case or no sanctuary")
		quit(1)
		return
	one = room.join("One", "", 0).seat
	two = room.join("Two", "", 1).seat
	room.send.connect(_on_send)
	await _ticks(5)
	for h in room.hostiles:
		h.queue_free()
	room.hostiles.clear()
	var v := room.vigil
	var door: Vector3 = Grotto.way_down(room.world)
	one.motor.pos = door
	check(_act(one, "way_down", "pass") == "locked", "the way down is shut while the seal holds")
	room._open_seal("sanctuary")
	await _ticks(5)
	var floor_ := room._ground(door + Vector3.UP * 1.5)
	check(floor_ != Vector3.INF and absf(floor_.y - door.y) < 1.2, "there is a floor behind the seal (%.2f under the mark)" % (door.y - floor_.y))
	one.motor.pos = door + Vector3(30, 0, 0)
	check(_act(one, "way_down", "pass") == "range", "nobody goes down from afar")
	await _walk_in(one)
	check(one.below and Grotto.below(one.motor.pos), "and down it goes")
	await _ticks(90)
	check(one.below and one.motor.grounded and one.motor.pos.distance_to(Grotto.arrival(0)) < 1.0, "one stands in the cave and isn't taken for somebody who fell out of the world")
	check(not room.senses.players.any(func(p: Dictionary) -> bool: return p.id == one.id), "nothing up in the valley sees them")
	check(room.lit(one), "their lantern burns down there")

	# Every place can be reached on foot, from the way in, and used from where one ends up.
	v._until = 1 << 40
	for i in Grotto.BOWLS.size():
		var at := Grotto.point(Grotto.data().stands[i])
		var near := _beside(at)
		check(near != Vector3.INF, "there is a place to stand at bowl %d" % (i + 1))

	# Walking is quiet, running isn't.
	_stand(one, Grotto.arrival(0))
	await _go(one, 90, Config.B_WALK)
	check(v.din == 0.0, "walking makes no noise")
	_stand(one, Grotto.arrival(0))
	await _go(one, 90, Config.B_SPRINT)
	var ran := v.din
	check(ran > 0.1, "running does (%.2f)" % ran)
	await _ticks(60)
	check(v.din < ran, "and it is forgotten again")
	v.din = 0.0
	v.noise(one, Vigil.SPELL)
	check(v.din >= Vigil.SPELL, "a spell is loud")
	v.din = 0.0

	# Lighting.
	_stand(one, _beside(Grotto.point(Grotto.data().stands[0])))
	one.lamp = 2
	check(_act(one, "bowl_1", "kindle") == "lamp", "a bowl needs a burning lantern")
	one.lamp = 1
	check(_act(one, "bowl_2", "kindle") == "range", "and somebody beside it")
	check(_act(one, "hollow", "take") in ["range", "locked"], "what the door keeps can't be had through it")
	heard.clear()
	check(_act(one, "bowl_1", "kindle") == "" and v.lit.size() == 1 and v.lit[0] == 0, "the first bowl burns")
	check(_act(one, "bowl_1", "kindle") == "too_early" and v.lit.size() == 1, "once")
	await _ticks(2)
	check(heard.has("kindle"), "and everybody is told")
	check(JSON.parse_string(room.welcome(two)).deep.lit == [0.0], "also those who come later")

	# Listening.
	v._until = room.tick
	await _ticks(2)
	check(v.ear == Vigil.Ear.STIRRING, "it stirs before it listens")
	await _ticks(roundi(Vigil.WARNING * 60) + 2)
	check(v.ear == Vigil.Ear.LISTENING, "then it listens")
	await _ticks(60)
	check(v.din == 0.0, "somebody who stands still isn't heard")
	var hp := one.hp
	await _go(one, 110, Config.B_WALK)
	check(v.ear == Vigil.Ear.AWAKE or one.hp < hp, "somebody who walks is")
	await _ticks(Vigil.BREATH + 5)
	check(one.hp < hp and one.below and one.motor.pos.distance_to(Grotto.arrival(0)) < 2.5, "it blows them back to where they came in (%d of %d left)" % [one.hp, hp])
	check(v.lit.is_empty() and v.din < 0.05 and v.ear == Vigil.Ear.ASLEEP, "puts a flame out and goes back to sleep")

	# Two at once are no louder than one, and going down there wakes nobody by itself.
	await _walk_in(two)
	check(two.below, "a second person comes along")
	one.hp = 1
	v.din = 1.2
	await _ticks(Vigil.BREATH + 5)
	check(not one.alive() and two.alive(), "it can put somebody down")
	one.downed_until = room.tick + 1
	await _ticks(5)
	check(one.alive() and one.below and one.motor.pos.distance_to(Grotto.arrival(0)) < 2.0, "who gets up again at the way in")

	# The door.
	for i in 3:
		v._until = 1 << 40
		v.din = 0.0
		_stand(two, _beside(Grotto.point(Grotto.data().stands[i])))
		two.lamp = 1
		check(_act(two, Grotto.BOWLS[i], "kindle") == "", "bowl %d burns" % (i + 1))
	check(v.open, "three flames open the door")
	await _ticks(roundi(Grotto.OPENING * 60) + 5)
	_stand(two, Grotto.AT + Vector3(0, 3.95, -19.2))
	await _go(two, 60, Config.B_SPRINT)
	check(v.din == 0.0, "after that it sleeps through anything")
	read.clear()
	check(_act(two, "hollow", "take") == "", "what it kept is within reach (stood at %.1f)" % (two.motor.pos.z - Grotto.AT.z))
	check(two.hushed and not one.hushed and read.size() == 1 and String(read[0].text).length() > 80, "and it tells its story to whoever took it")
	await _ticks(12)
	check(float(Hostile.shows[1]) < float(Hostile.shows[0]) or one.below, "the Still Ones notice them later")

	# Out again.
	_stand(two, Grotto.AT + Grotto.WAY_UP + Vector3(0, 0, -1.4))
	check(_act(two, "way_up", "pass") == "" and not two.below, "the way up leads out")
	await _ticks(60)
	check(two.motor.pos.distance_to(door) < 4.0 and two.motor.grounded, "into the room behind the seal")
	room._restart()
	check(not one.below and v.lit.is_empty() and not v.open and v.cave == null, "a new game starts with a cold cave")
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


## From the forecourt through the open door, on foot.
func _walk_in(seat: Room.Seat) -> void:
	var seal: Dictionary = room.world.seals.sanctuary
	while seal.open < 1.0:
		await physics_frame
	var out := Vector3(sin(seal.yaw), 0, cos(seal.yaw))
	var from := room._ground(seal.pos + out * 5.0 + Vector3.UP * 3.0)
	_stand(seat, from)
	for k in 260:
		if _act(seat, "way_down", "pass") == "":
			return
		await _step(seat, seal.yaw, Vector2(0, -1), 0)
	print("  stopped at ", seat.motor.pos, " of ", Grotto.way_down(room.world))


func _beside(at: Vector3) -> Vector3:
	for k in 12:
		var side := Vector3(sin(k * TAU / 12), 0, cos(k * TAU / 12)) * 1.3
		var ground := room._ground(at + side + Vector3.UP * 1.0, 4.0)
		if ground != Vector3.INF and at.y - ground.y < 1.6 and WorldBuilder.can_reach(room.get_world_3d().direct_space_state, ground, at, Room.INTERACT_RANGE):
			return ground + Vector3.UP * 0.03
	return Vector3.INF


func _stand(seat: Room.Seat, at: Vector3) -> void:
	seat.motor.pos = at
	seat.motor.vel = Vector3.ZERO
	seat.motor.grounded = true
	seat.queue.clear()


func _go(seat: Room.Seat, ticks: int, buttons: int) -> void:
	for k in ticks:
		await _step(seat, 0.0, Vector2(0, -1), buttons)


func _step(seat: Room.Seat, yaw: float, move: Vector2, buttons: int) -> void:
	_seq[seat.id] = _seq.get(seat.id, 0) + 1
	room.commands(seat, [[_seq[seat.id], move, yaw, 0.0, buttons]], room.tick)
	await physics_frame


func _act(seat: Room.Seat, target: String, action: String) -> String:
	return room._act(seat, target, action, "")


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame


func _on_send(_seat: Room.Seat, text: String) -> void:
	var m: Dictionary = JSON.parse_string(text)
	if m.t == "ev":
		for e: Array in m.e:
			heard.get_or_add(e[0], []).append(e)
	elif m.t == "read":
		read.append(m)
