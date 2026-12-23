extends SceneTree
## Chests on the host: where they stand, every quiet and loud way into each of the four kinds, and what each relic changes.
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
	check([0, 1, 2, 3].all(func(k: int) -> bool: return h.chests.any(func(x: Dictionary) -> bool: return x.how == k)), "each of the four kinds stands somewhere")
	# None of them comes to disturb this but one, and that one waits a long way off until its turn.
	for x: Hostile in room.hostiles.slice(1):
		x.queue_free()
	room.hostiles.resize(1)
	room.hostiles[0].global_position = Vector3(0, 0, 900)

	# Hands that know how: quick, quiet, and two things to choose from. One = Kira, who knows locks.
	one.lamp = 2
	two.lamp = 2
	c = _shut(0, Hoard.LOCKED)
	room.noise.clear()
	check(_act(one, c.id, "open", "20") == "", "asking is allowed")
	check(_act(one, c.id, "open") == "cooldown", "and once is enough")
	check(_act(one, c.id, "take", "stone_eye") == "unknown", "the lid is still shut while it is worked on")
	await _ticks(Hoard.QUIET + 3)
	check(c.state == Hoard.OPEN and c.offer.size() == 2 and room.noise.is_empty(), "Kira opens a lock in two seconds, unheard, and finds two things")
	check(finds[-1].offer == c.offer, "and is shown them")
	c.offer = ["stone_eye", "compass"]
	check(_act(one, c.id, "take", "wolf_tooth") == "unknown", "one can't take what isn't there")
	check(_act(one, c.id, "take", "stone_eye") == "" and one.relics.has("stone_eye"), "but can take what is")
	check(_act(one, c.id, "take", "compass") == "unknown" and _act(one, c.id, "open") == "unknown", "one thing only; the rest is gone")
	one.relics.clear()

	# By force: slow and loud, one thing; and one has to stay with it.
	c = _shut(1, Hoard.RUNES)
	room.noise.clear()
	_act(one, c.id, "open")
	check(not room.noise.is_empty(), "forcing one can be heard")
	await _ticks(Hoard.PRISE - 30)
	check(c.state == Hoard.WORKING, "it takes seven seconds")
	await _ticks(33)
	check(c.state == Hoard.OPEN and c.offer.size() == 1, "but it opens, and one thing survived")
	c = _shut(1, Hoard.RUNES)
	_act(one, c.id, "open")
	await _ticks(30)
	_stand(one, c.pos + Vector3(30, 0, 0))
	await _ticks(2)
	check(c.state == Hoard.SHUT, "whoever walks off has not opened it")
	await _ticks(Hoard.PRISE)
	check(c.state == Hoard.SHUT, "nor later")
	c = _shut(1, Hoard.RUNES)
	_stand(two, _beside(c.pos))
	_act(two, c.id, "open")
	await _ticks(roundi(Hoard.PRISE * 0.43) + 4)
	check(c.state == Hoard.OPEN and c.offer.size() == 1, "Boden forces one in three seconds")
	c = _shut(1, Hoard.RUNES)
	_stand(two, _beside(c.pos))
	_act(one, c.id, "open")
	check(_act(two, c.id, "open") == "", "somebody else can lend a hand")
	await _ticks(Hoard.PRISE / 2 + 4)
	check(c.state == Hoard.OPEN, "and it takes half as long")
	_stand(two, c.pos + Vector3(60, 0, 0))

	# Ice: a lantern beside it, or a hearth. Going away lets it freeze again.
	c = _shut(2, Hoard.FROZEN)
	await _ticks(Hoard.THAW)
	check(c.state == Hoard.SHUT, "a cold lantern does nothing")
	one.lamp = 1
	await _ticks(Hoard.THAW / 2)
	check(c.thaw > 0 and c.state == Hoard.SHUT, "a burning one begins to thaw it")
	one.lamp = 2
	await _ticks(Hoard.THAW / 2 + 5)
	check(c.thaw == 0, "and it freezes again when the light is gone")
	one.lamp = 1
	room.noise.clear()
	await _ticks(Hoard.THAW + 3)
	check(c.state == Hoard.OPEN and c.offer.size() == 2 and room.noise.is_empty(), "five seconds of warmth open it, unheard")
	one.lamp = 2
	c = _shut(2, Hoard.FROZEN)
	_stand(one, c.pos + Vector3(30, 0, 0))
	room.spells.hearths.append({"pos": c.pos + Vector3(1, 0, 0), "until": room.tick + Hoard.THAW + 60})
	await _ticks(Hoard.THAW + 3)
	check(c.state == Hoard.OPEN and c.offer.size() == 2, "so does a hearth, with nobody near")
	room.spells.hearths.clear()

	# Blows: ice and iron give way, runes and what hums don't.
	for kind: int in 4:
		c = _shut(3, kind)
		room.noise.clear()
		h.struck(c, Hoard.TOUGH - 1, one.id)
		check(c.state == Hoard.SHUT, "one blow short, kind %d is still shut" % kind)
		h.struck(c, 1, one.id)
		if kind in [Hoard.FROZEN, Hoard.LOCKED]:
			check(c.state == Hoard.OPEN and c.offer.size() == 1 and not room.noise.is_empty(), "then it breaks, loudly, and one thing survived")
		else:
			check(c.state == Hoard.SHUT, "and blows never open it")
	c = _shut(3, Hoard.LOCKED)
	_stand(two, _beside(c.pos))
	var to: Vector3 = c.pos - two.motor.pos
	two.yaw = atan2(-to.x, -to.z)
	_swing(two, 5)
	check(c.cracks == Weapon.KINDS[5].damage, "an axe swung at it counts")
	two.yaw += PI
	_swing(two, 5)
	check(c.cracks == Weapon.KINDS[5].damage, "one swung the other way doesn't")
	room.arms.burst(c.pos + Vector3.UP, 5.0, 60, 0.0, 0.0, two.id)
	check(c.state == Hoard.OPEN, "and thunder does the rest")
	_stand(two, c.pos + Vector3(60, 0, 0))

	# Runes: Echo Sight close by, or a clear bell.
	c = _shut(1, Hoard.RUNES)
	_stand(one, c.pos + Vector3(Hoard.SIGHT_NEAR + 3, 0, 0))
	one.sight_ready = 0
	_act(one, "self", "sight")
	check(c.state == Hoard.SHUT, "Echo Sight from too far reads nothing")
	_stand(one, _beside(c.pos))
	one.sight_ready = 0
	_act(one, "self", "sight")
	check(c.state == Hoard.OPEN and c.offer.size() == 2, "close by it reads the runes, and the lid lifts")
	c = _shut(1, Hoard.RUNES)
	room.spells.cast(one, "bell")
	check(c.state == Hoard.OPEN and c.offer.size() == 2, "a clear bell answers them as well")

	# What hums: two together, or cold. Forced, it calls.
	c = _shut(3, Hoard.HUMS)
	room.noise.clear()
	_stand(two, _beside(c.pos))
	_act(one, c.id, "open")
	check(c.way == Hoard.TOUCH and room.noise.is_empty(), "it waits for a second hand")
	check(_act(one, c.id, "open") == "cooldown", "which can't be one's own")
	_act(two, c.id, "open")
	check(c.state == Hoard.OPEN and c.offer.size() == 2 and room.noise.is_empty(), "two hands still it")
	_stand(two, c.pos + Vector3(60, 0, 0))
	c = _shut(3, Hoard.HUMS)
	room.arms.burst(c.pos + Vector3.UP * 0.5, 3.0, 10, 0.0, 0.0, one.id)
	check(c.state == Hoard.SHUT, "a blow without cold doesn't")
	room.arms.burst(c.pos + Vector3.UP * 0.5, 3.0, 10, 0.0, 0.0, one.id, 150)
	check(c.state == Hoard.OPEN and c.offer.size() == 2, "frost does")
	c = _shut(3, Hoard.HUMS)
	var near: Hostile = room.hostiles[0]
	near.global_position = room._ground(c.pos + Vector3(24, 6, 0))
	near._enter(Hostile.State.STILL)
	near.awake = false
	_act(one, c.id, "open")
	await _ticks(Hoard.TOUCH_WAIT - 10)
	check(not near.awake, "one of them stands not far off, still")
	await _ticks(13)
	check(near.awake and c.way == Hoard.FORCE, "with nobody to help it is forced, and that wakes it")
	for x in room.hostiles:
		x.queue_free()
	room.hostiles.clear()
	await _until_open(c, Hoard.PRISE + 10)
	check(c.state == Hoard.OPEN, "and still it opens")
	c.offer = ["rime_ring"]

	# Three are carried; the fourth costs one, and that one is left for somebody else.
	one.relics.assign(["owl_feather", "compass", "ember_heart"])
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
	var bare := Weapon.KINDS.map(func(k: Dictionary) -> String: return k.model).filter(func(m: String) -> bool: return Look.gear(m) == null)
	bare.append_array(Kit.RELICS.keys().filter(func(r: String) -> bool: return Look.relic(r) == null))
	check(bare.is_empty(), "everything one can carry has its picture in the rucksack %s" % [bare])
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures > 0 else 0)


## The same chest, shut again in the way asked for, with One beside it.
func _shut(i: int, how: int) -> Dictionary:
	var c: Dictionary = room.hoard.chests[i]
	c.merge({"how": how, "state": Hoard.SHUT, "way": Hoard.NOTHING, "by": -1, "hands": [], "thaw": 0, "cracks": 0, "offer": []}, true)
	_stand(one, _beside(c.pos))
	return c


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


## One whole cut, from the first tick of it to the last.
func _swing(by: Room.Seat, id: int) -> void:
	var swing := Arms.Swing.new()
	swing.seat = by
	swing.kind = Weapon.KINDS[id]
	swing.from = room.tick
	room.arms._sweep(swing, true)
