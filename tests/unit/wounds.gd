extends SceneTree
## Wounds: when one opens, how far one mends with it, how it is bound, and who follows the drops.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/wounds.gd

var failures := 0
var checks := 0
var room: Room
var one: Room.Seat
var two: Room.Seat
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
	for h in room.hostiles:
		h.global_position = Vector3(-260, 60, -260)
		h.home = h.global_position
	var w := room.wounds
	var ice: Vector3 = room._ground(room.world.landmarks.lake + Vector3(8, 6, 34))
	_put(one, ice)
	_put(two, ice + Vector3(30, 0, 0))

	one.hp = one.full()
	room._hurt(one, 20)
	check(not w.bleeds(one), "a scratch doesn't bleed")
	room._hurt(one, one.hp - 20)
	check(w.bleeds(one), "a deep wound does")
	await _ticks(1)
	check(told.any(func(t: Array) -> bool: return t[0] == two.id and t[1].t == "ev" and t[1].e.any(func(e: Array) -> bool: return e[0] == "bleed" and int(e[1]) == one.id and int(e[2]) == 1)), "and the others are told")

	# Running with it.
	var way := 1.0
	for lap in 8:
		_go(one, Vector2(0, -way), 20)
		await _ticks(100)
		one.yaw += 0.9
	check(w.bleeds(one), "it doesn't close on the run")
	check(one.hp <= roundi(one.full() * Wounds.MENDS), "and one mends no more than halfway (%d of %d)" % [one.hp, one.full()])
	check(w.drops.has(one.id) and w.drops[one.id].size() > 3, "there are drops behind (%d)" % (w.drops.get(one.id, []) as Array).size())

	# Alone.
	_put(one, ice)
	var began := room.tick
	while w.bleeds(one) and room.tick - began < 900:
		await _ticks(1)
	var alone := room.tick - began
	check(alone > 240 and alone < 420, "standing still binds it in %.1f s" % (alone / 60.0))
	# With a friend.
	_wound()
	_put(two, one.motor.pos + Vector3(1.5, 0, 0))
	began = room.tick
	while w.bleeds(one) and room.tick - began < 900:
		await _ticks(1)
	var helped := room.tick - began
	check(helped < alone / 2 + 30, "a friend beside does it in %.1f s" % (helped / 60.0))
	check(told.any(func(t: Array) -> bool: return t[1].t == "ev" and t[1].e.any(func(e: Array) -> bool: return e[0] == "bleed" and int(e[2]) == 0 and int(e[3]) == two.id)), "and everybody hears who it was")
	# Where it is warm.
	_put(two, ice + Vector3(30, 0, 0))
	_wound()
	room.spells.hearths.append({"pos": one.motor.pos + Vector3(1, 0, 0), "until": room.tick + 600})
	await _ticks(Wounds.AFTER_BLOW + int(Wounds.BIND / 2.0) + 10)
	check(not w.bleeds(one), "a hearth closes it")
	room.spells.hearths.clear()
	# Blows undo the binding.
	_wound()
	await _ticks(200)
	var far: float = w.open.get(one.id, 0.0)
	room._hurt(one, 1)
	await _ticks(2)
	check(far > 60.0 and w.open[one.id] == 0.0, "a blow tears it open again")
	one.hp = 1
	room._hurt(one, 5)
	await _ticks(2)
	check(not one.alive() and not w.bleeds(one) and told.any(func(t: Array) -> bool: return t[1].t == "ev" and t[1].e.any(func(e: Array) -> bool: return e[0] == "bleed" and int(e[3]) == Wounds.FELL)), "whoever has fallen no longer bleeds")
	room._spawn(one)

	# Who follows. It stands with its back to a trail that leads away, and nobody is in sight.
	var h: Hostile = room.hostiles.filter(func(x: Hostile) -> bool: return x.kind == "sentinel")[0]
	w.reset()
	_put(one, Vector3(150, 40, 150))
	_put(two, Vector3(150, 40, 150))
	one.unseen_until = room.tick + 100000
	two.unseen_until = room.tick + 100000
	one.hidden = true
	two.hidden = true
	h.global_position = ice
	h.home = ice
	h.target_id = -1
	h.last_known = Vector3.INF
	h.state = Hostile.State.STILL
	h.active = true
	w.drops[one.id] = []
	for i in 10:
		w.drops[one.id].append([room._ground(ice + Vector3(-3.0 - i * 1.8, 3, 0)), room.tick])
	var end: Vector3 = w.drops[one.id][-1][0]
	var from := h.global_position.distance_to(end)
	for i in 8:
		w._follow(h)
		h.global_position = h.last_known
	check(h.global_position.distance_to(end) < 0.1 and from > 15.0, "one of them goes along the drops to the last")
	h.global_position = ice + Vector3(0, 0, 40)
	h.last_known = Vector3.INF
	w._follow(h)
	check(h.last_known == Vector3.INF, "one that is far off smells nothing")
	h.global_position = ice
	h.target_id = two.id
	w._follow(h)
	check(h.last_known == Vector3.INF, "nor one that has somebody already")
	for d: Array in w.drops[one.id]:
		d[1] = room.tick - Wounds.LASTS - 1
	await _ticks(2)
	check(not w.drops.has(one.id), "snow covers them in the end")
	# Whoever the cold has had is hurt less for a while, so that one of them doesn't put out every flame at the same place.
	_put(one, ice)
	_put(two, ice + Vector3(60, 0, 0))
	check(_cost() == 20, "a blow costs what it says")
	await _freeze()
	check(_cost() == 15, "a quarter less after waking at a shelter")
	check(_cost(two) == 20, "and nothing less for the others")
	await _freeze()
	check(_cost() == 10, "half after the second time")
	await _freeze()
	check(_cost() == 10, "and never less than half")
	one.hp = 1
	room._hurt(one, 20)
	one.woke_at = room.tick - Wounds.SPARED - 1
	one.downed_until = 0
	one.grace_until = 0
	check(_cost() == 20, "it is over after five minutes")
	await _freeze()
	check(_cost() == 15, "and begins from the start again")
	room._restart()
	await _ticks(1)
	check(_cost() == 20, "another night begins without it")
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures > 0 else 0)


## What a blow of twenty takes from somebody unhurt.
func _cost(seat := one) -> int:
	seat.grace_until = 0
	seat.weapon.guard = 0
	seat.hp = seat.full()
	room._hurt(seat, 20)
	return seat.full() - seat.hp


## They fall and nobody comes.
func _freeze() -> void:
	one.grace_until = 0
	one.hp = 1
	room._hurt(one, 20)
	one.downed_until = room.tick + 1
	await _ticks(3)
	check(one.alive(), "they wake")


func _wound() -> void:
	one.hp = one.full()
	room._hurt(one, one.hp - 20)


func _put(s: Room.Seat, at: Vector3) -> void:
	s.motor.pos = at + Vector3.UP * 0.03
	s.motor.vel = Vector3.ZERO
	s.motor.grounded = true
	s.queue.clear()


func _go(s: Room.Seat, way: Vector2, n: int) -> void:
	for i in n:
		s.last_queued += 1
		s.queue.append([s.last_queued, way, s.yaw, 0.0, 0])


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame
