extends SceneTree
## Chests on the host: where they stand, that only the host rolls, what a good and a bad roll do, and what each relic changes.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/hoard.gd

var failures := 0
var checks := 0
var room: Room
var one: Room.Seat
var two: Room.Seat
var finds: Array[Dictionary] = []
var heard: Array[Array] = []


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
	room.send.connect(_on_send)
	await _ticks(60)
	var h := room.hoard
	check(h.chests.size() >= 8, "%d chests stand in the snow tonight" % h.chests.size())
	for c in h.chests:
		var by := _beside(c.pos)
		check(by != Vector3.INF, "%s can be reached (%s)" % [c.id, c.pos])
	check(h.state().all(func(r: Array) -> bool: return r.size() == 7 and int(r[6]) == 0), "what is told about them says nothing of what they hold")

	var c: Dictionary = h.chests[0]
	check(_act(one, c.id, "open") == "range", "nobody opens one from afar")
	_stand(one, _beside(c.pos))
	_stand(two, c.pos + Vector3(60, 0, 0))
	check(_act(one, c.id, "take", "stone_eye") == "unknown", "nothing can be taken out of a shut one")
	# The die is the host's. Whatever a client adds to its question changes nothing.
	check(_act(one, c.id, "open", "20") == "", "asking is allowed")
	var roll: Array = _last("roll")
	check(int(roll[3]) >= 1 and int(roll[3]) <= 20 and int(roll[4]) == Kit.of(0, "rolls")[c.how], "the host rolls a d20 and adds Kira's own trait (%d %+d against %d)" % [roll[3], roll[4], roll[5]])
	check(_act(one, c.id, "open") == "cooldown", "and it is rolled once")
	check(_act(one, c.id, "take", c.offer[0]) == "unknown", "the lid is still shut while it turns")

	# A good roll, a bad one, a one and a twenty.
	await _until_open(c, Hoard.TURN + Hoard.PRISE + 10)
	check(c.state == Hoard.OPEN and not finds.is_empty(), "it opens in the end, whatever was rolled")
	_force(1, {"good": true, "worst": false, "offer": ["stone_eye", "compass"]})
	c = h.chests[1]
	_stand(one, _beside(c.pos))
	await _ticks(Hoard.TURN + 3)
	check(c.state == Hoard.OPEN, "a good roll opens it as soon as the die lies still")
	check(finds[-1].offer == ["stone_eye", "compass"], "and shows what is in it")
	check(_act(one, c.id, "take", "wolf_tooth") == "unknown", "one can't take what isn't there")
	check(_act(one, c.id, "take", "stone_eye") == "" and one.relics.has("stone_eye"), "but can take what is")
	check(_act(one, c.id, "take", "compass") == "unknown" and _act(one, c.id, "open") == "unknown", "one thing only; the rest is gone")
	c = h.chests[2]
	_force(2, {"good": false, "worst": false, "offer": ["owl_feather"]})
	room.noise.clear()
	_stand(one, _beside(c.pos))
	await _ticks(Hoard.TURN + 3)
	check(c.state == Hoard.PRISING and not room.noise.is_empty(), "a bad roll is slow, and can be heard")
	await _ticks(Hoard.PRISE)
	check(c.state == Hoard.OPEN, "but it opens")
	c = h.chests[3]
	var near: Hostile = room.hostiles[0]
	near.global_position = room._ground(c.pos + Vector3(24, 6, 0))
	check(near.state != Hostile.State.AWAKE, "one of them stands not far off, still")
	_force(3, {"good": false, "worst": true, "offer": ["rime_ring"]})
	await _ticks(Hoard.TURN + 3)
	check(near.awake, "a one wakes it")
	for x in room.hostiles:
		x.queue_free()
	room.hostiles.clear()

	# Three are carried; the fourth costs one, and that one is left for somebody else.
	one.relics.assign(["owl_feather", "compass", "ember_heart"])
	await _until_open(c, Hoard.PRISE + 10)
	_stand(one, _beside(c.pos))
	check(_act(one, c.id, "take", "rime_ring") == "full", "a fourth doesn't fit")
	check(_act(one, c.id, "take", "rime_ring|wolf_tooth") == "full", "nor in exchange for what one hasn't got")
	check(_act(one, c.id, "take", "rime_ring|compass") == "" and one.relics == ["owl_feather", "ember_heart", "rime_ring"], "it does in exchange for one that is carried")
	_stand(two, _beside(c.pos))
	check(_act(two, c.id, "open") == "" and finds[-1].offer == ["compass"], "the other finds what was put down")
	check(_act(two, c.id, "take", "compass") == "" and two.relics == ["compass"], "and can have it")

	# What they do.
	check(one.motor.charms == Kit.charms(one.relics) and two.motor.charms == 128, "the body knows what it carries")
	var plain := PlayerMotor.MotorState.new()
	var light := PlayerMotor.MotorState.new()
	light.charms = 1
	check(PlayerMotor._sink(light) < PlayerMotor._sink(plain) * 0.8, "Owl Feather: one sinks less")
	check(PlayerMotor.MotorState.unpack(light.pack()).charms == 1, "and the client is told so")
	check(room.arms.cold(one.id, 100) == 150 and room.arms.cold(two.id, 100) == 100, "Rime Ring: cold lasts longer")
	one.relics.assign(["railway_spike", "wolf_tooth"])
	var d := _dummy()
	one.dashed = room.tick
	check(_cost(d, 20) == 32 and _cost(d, 20) == 20, "Railway Spike: the first blow after a dash, and only that one")
	d.state = Hostile.State.STAGGER
	check(_cost(d, 20) == 27, "Wolf Tooth: more against whoever staggers")
	d.state = Hostile.State.STILL
	one.relics.assign(["stone_eye"])
	_stand(one, room._ground(d.global_position + Vector3(0, 2, 8)))
	one.yaw = 0.0
	one.pitch = 0.0
	room._is_observed(d, [one] as Array[Room.Seat])
	check(d.held_by_stone > room.tick + 40, "Stone Eye: it stays held a moment")
	one.relics.assign(["ember_heart"])
	one.lamp = 1
	one.hp = 40
	one.hurt_at = room.tick - 200
	await _ticks(60)
	check(one.hp >= 58, "Ember Heart: wounds close by the lantern (%d)" % one.hp)
	one.relics.assign(["moth_lantern"])
	one.sight_ready = 0
	_stand(one, h.chests[4].pos + Vector3(40, 0, 0))
	_act(one, "self", "sight")
	check((_last("sight")[4] as Array).has(h.chests[4].id), "Moth Lantern: Echo Sight shows the chest")

	room._spawn(one)
	check(one.motor.charms == 16, "falling doesn't cost what one carries")
	room._restart()
	check(one.relics.is_empty() and room.hoard.chests.is_empty(), "a new night starts empty-handed")
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures > 0 else 0)


func _force(i: int, with: Dictionary) -> void:
	var c: Dictionary = room.hoard.chests[i]
	c.merge(with, true)
	c.state = Hoard.TURNING
	c.until = room.tick + Hoard.TURN
	c.by = one.id
	_stand(one, _beside(c.pos))


func _until_open(c: Dictionary, most: int) -> void:
	for k in most:
		if c.state == Hoard.OPEN:
			return
		await physics_frame


func _dummy() -> Hostile:
	var h := Hostile.create(900, "warden", room._ground(room.world.landmarks.lake + Vector3(0, 5, 0)), 0.0)
	room.add_child(h)
	h.active = true
	return h


func _cost(h: Hostile, amount: int) -> int:
	h.hp = h.full
	var was := h.state
	room.arms.strike(h, one.id, amount, false, Vector3.ZERO, 0.0, h.global_position)
	h.state = was
	return h.full - h.hp


func _beside(at: Vector3) -> Vector3:
	for k in 12:
		var ground := room._ground(at + Vector3(sin(k * TAU / 12), 0, cos(k * TAU / 12)) * 1.4 + Vector3.UP * 1.5, 4.0)
		if ground != Vector3.INF and WorldBuilder.can_reach(room.get_world_3d().direct_space_state, ground, at + Vector3.UP * 0.5, Hoard.RANGE):
			return ground + Vector3.UP * 0.03
	return Vector3.INF


func _act(seat: Room.Seat, target: String, action: String, arg := "") -> String:
	heard.append_array(room.events)
	var code := room._act(seat, target, action, arg)
	heard.append_array(room.events)
	return code


func _last(kind: String) -> Array:
	for i in range(heard.size() - 1, -1, -1):
		if heard[i][0] == kind:
			return heard[i]
	return []


func _stand(seat: Room.Seat, at: Vector3) -> void:
	seat.motor.pos = at
	seat.motor.vel = Vector3.ZERO
	seat.motor.grounded = true
	seat.queue.clear()


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame


func _on_send(_seat: Room.Seat, text: String) -> void:
	var m: Dictionary = JSON.parse_string(text)
	if m.t == "find":
		finds.append(m)
