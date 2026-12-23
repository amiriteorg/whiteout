extends SceneTree
## The blind one: when it comes, what it hears and what it doesn't, what a blow costs, what sends it off, and that it and the caller take turns.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/blind.gd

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
	room.pace._next = 1 << 40
	room.send.connect(func(s: Room.Seat, text: String) -> void: told.append([s.id, JSON.parse_string(text)]))
	await _ticks(60)
	for h in room.hostiles:
		h.queue_free()
	room.hostiles.clear()
	spot = room._ground(room.world.landmarks.lake + Vector3(0, 6, 0))
	var b := room.blind

	for walk: Array in [[2.8, 5.0, "a walk is quiet"], [3.5, 5.0, "so is one down a hill, which is quicker"], [4.7, 23.0, "a run isn't"], [6.5, 34.0, "nor a sprint, further still"]]:
		one.motor.vel = Vector3(walk[0], 0, 0)
		check(is_equal_approx(Blind.loud(one), walk[1]), walk[2])
	one.motor.vel = Vector3.ZERO
	await _first(b)
	await _seen_by_all(b)
	await _still(b)
	await _runs(b)
	await _blows(b)
	await _shot(b)
	await _sent_off(b)
	await _walks(b)
	await _glimpse(b)
	await _turns(b)
	await _refuge(b)
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures > 0 else 0)


func _first(b: Blind) -> void:
	_together()
	var came := false
	while room.tick < 90 * Config.TICK_RATE:
		await physics_frame
		came = came or b.state != Blind.AWAY
	check(not came, "nobody is troubled in the first 90 seconds")
	b._until = room.tick
	check(await _begins(b), "after that it comes to people who stand together, too")
	b.leave("")
	check(b._until - room.tick >= Blind.REST, "and then there is a rest")


func _seen_by_all(b: Blind) -> void:
	_together()
	told.clear()
	check(b.come(one, false) and b.state >= Blind.CREEPS, "it can be sent")
	var far := Hostile._flat(b.pos - one.motor.pos).length()
	check(far > 19.0 and far < 33.0, "and starts some way off (%.0f m)" % far)
	await _ticks(9)
	check(_rows(one.id) > 0 and _rows(two.id) > 0, "both of them see it")
	b.leave("")
	await _ticks(6)
	told.clear()
	await _ticks(9)
	check(_rows(one.id) == 0 and _rows(two.id) == 0, "and neither does once it is gone")


func _still(b: Blind) -> void:
	_together()
	_whole()
	check(b.come(one, false), "(sent again)")
	var began := room.tick
	var least := mini(one.hp, two.hp)
	var near := INF
	told.clear()
	while b.state != Blind.AWAY and room.tick - began < Blind.STAYS + Blind.STAYS_MORE + 600:
		await physics_frame
		least = mini(least, mini(one.hp, two.hp))
		near = minf(near, minf(b._gap(one), b._gap(two)))
	check(least == one.full() and _events("hears").is_empty(), "whoever stands still is never heard or hurt while it is about (it came within %.1f m)" % near)
	check(b.state == Blind.AWAY and room.tick - began >= Blind.STAYS, "and it loses patience (%.0f s)" % ((room.tick - began) / float(Config.TICK_RATE)))

	# The same with its face in theirs, whatever it is doing.
	_together()
	_whole()
	_here(b, 1.7)
	b._until = room.tick + Blind.STAYS
	began = room.tick
	least = one.hp
	var put := 0
	while b.state != Blind.AWAY and room.tick - began < Blind.STAYS + 600:
		if (room.tick - began) % 200 == 0:
			b.pos = _off(1.7)
			b.mark = one.motor.pos
			b._stuck = 0
			b._tell = 0
			b.state = [Blind.LISTENS, Blind.CREEPS, Blind.RUSHES][put % 3]
			b._turn = room.tick + 120
			put += 1
		await physics_frame
		least = mini(least, mini(one.hp, two.hp))
	check(put > 10 and least == one.full() and b.blows == 0, "not even with it 1.7 m from them for a whole visit (%d times)" % put)
	b.leave("")


func _runs(b: Blind) -> void:
	_together()
	_whole()
	_here(b, 15.0)
	b.yaw = 0.0
	told.clear()
	var from := b.pos
	var began := room.tick
	while b._tell == 0 and room.tick - began < 180:
		_key(one, Vector2(0, 1), Config.B_SPRINT)
		await physics_frame
	check(b._tell > 0, "somebody who runs is heard (%d ticks)" % (room.tick - began))
	var heard := room.tick
	var at := one.motor.pos
	check(b.mark.distance_to(at) < 1.0, "where they are")
	_put(one, at)
	await _ticks(2)
	var to := Hostile._flat(b.mark - b.pos).normalized()
	check(Vector3(sin(b.yaw), 0, cos(b.yaw)).dot(to) > 0.99, "it turns its head to them")
	while b.pos == from and room.tick - heard < 200:
		await physics_frame
	check(absi(room.tick - heard - Blind.TELL) <= 1, "gives them its moment (%d ticks)" % (room.tick - heard))
	check(_events("hears").size() == 2, "of which both are told, once")
	check(b.state == Blind.RUSHES, "and then it rushes")
	var goal := b.mark
	var began_at := b.pos
	await _ticks(30)
	check(b.pos.distance_to(goal) < began_at.distance_to(goal) - 3.0, "to where they were")
	while b.state == Blind.RUSHES and room.tick - heard < 900:
		await physics_frame
	check(b._gap(one) < Blind.REACH and one.hp == one.full(), "but whoever has stopped by then isn't touched (%.1f m)" % b._gap(one))
	b.leave("")


func _blows(b: Blind) -> void:
	_together()
	_whole()
	_here(b, 12.0)
	told.clear()
	var hit := await _until_hit(b)
	check(hit == Blind.BLOW and b.blows == 1, "it strikes whoever goes on running (%d)" % hit)
	check(b.state != Blind.AWAY, "and stays")
	check(two.hp == two.full(), "whoever stands still beside them isn't touched")
	var from := b.pos
	var struck := room.tick
	told.clear()
	var deaf := true
	while room.tick - struck < Blind.DEAF - 2:
		_run_in_place(one)
		await physics_frame
		deaf = deaf and b.pos == from and b._tell == 0 and b.state == Blind.LISTENS
	check(deaf and _events("hears").is_empty() and b.blows == 1, "then it hears nothing for a while, however they run")
	one.hp = one.full()
	hit = await _until_hit(b)
	check(room.tick - struck > Blind.DEAF + Blind.TELL - 2, "the next one is told as well (%d ticks)" % (room.tick - struck))
	check(hit == Blind.BLOW and b.state == Blind.AWAY and b.blows == Blind.BLOWS, "after %d blows it has had enough" % Blind.BLOWS)
	await _ticks(4)
	check(_events("goes").any(func(e: Array) -> bool: return e[4] == "struck"), "and everybody is told that it goes")


func _shot(b: Blind) -> void:
	_together()
	_whole()
	_here(b, 24.0)
	var at := room._ground(spot + Vector3(12, 8, 18))
	var before := b.pos.distance_to(at)
	told.clear()
	room.arms._heard(at, 38.0)
	await _ticks(3)
	check(b._tell > 0 and b.mark == at and not _events("hears").is_empty(), "a shot turns its head")
	var near := INF
	var began := room.tick
	while b.state in [Blind.LISTENS, Blind.RUSHES] and near > Blind.SHORT + 0.2 and room.tick - began < 600:
		await physics_frame
		near = minf(near, Hostile._flat(b.pos - at).length())
	check(before > 15.0 and near < Blind.SHORT + 0.2, "and it goes to where it was (from %.0f to %.1f m)" % [before, near])
	_here(b, 24.0)
	room.arms._heard(b.pos + Vector3(Blind.SHOT + 5.0, 0, 0), 38.0)
	await _ticks(5)
	check(b._tell == 0, "one too far off it doesn't hear")
	b.leave("")
	room.noise.clear()


func _sent_off(b: Blind) -> void:
	_together()
	_here(b, 40.0)
	room.spells.cast(one, "bell")
	check(b.state != Blind.AWAY, "a bell far away does nothing")
	_here(b, 10.0)
	told.clear()
	room.spells.cast(one, "bell")
	check(b.state == Blind.AWAY, "one close by sends it off")
	await _ticks(4)
	check(_events("goes").any(func(e: Array) -> bool: return e[4] == "driven"), "(driven)")
	_here(b, 10.0)
	room.spells.hearths.append({"pos": b.pos, "until": room.tick + 60})
	await _ticks(2)
	check(b.state == Blind.AWAY, "so does a hearth")
	room.spells.hearths.clear()


func _walks(b: Blind) -> void:
	for how: Array in [[Config.B_WALK, false, "walking slowly 8 m off isn't heard"], [Config.B_SPRINT, true, "running there is"]]:
		_together()
		_whole()
		_here(b, 8.0)
		told.clear()
		var from := one.motor.pos
		var sure := 0.0
		var pace := 0.0
		for i in 150:
			_key(one, Vector2(0, 1), how[0])
			await physics_frame
			b.pos = one.motor.pos + Vector3(8, 0, 0)  # keeps beside them
			pace = maxf(pace, one.motor.vel.length())
			sure = maxf(sure, b._ear.get(one.id, 0.0))
			if b._tell > 0:
				break
		check((b._tell > 0) == how[1] and (sure > 0.0) == how[1] and pace > Blind.STILL and one.motor.pos.distance_to(from) > 1.0, "%s (%.1f m/s)" % [how[2], pace])
	b.leave("")


func _glimpse(b: Blind) -> void:
	_together()
	_whole()
	var sent := b.come(one, true)
	check(sent and b.state == Blind.STANDS, "now and then it only stands there")
	_look(one, b.pos)
	one.yaw += PI
	two.yaw = one.yaw
	b._seen = 0
	var at := b.pos
	await _ticks(Blind.LOOKED + 20)
	check(b.state == Blind.STANDS and b.pos == at, "as long as nobody looks")
	_look(one, b.pos)
	await _ticks(Blind.LOOKED - 5)
	check(b.state == Blind.STANDS, "it lets itself be looked at for a moment")
	await _ticks(10)
	check(b.state == Blind.AWAY, "and is gone")
	# Not even somebody who runs about right in front of it.
	var least := one.hp
	b.come(one, true)
	b.pos = _off(1.7)
	_look(one, b.pos)
	one.yaw += PI
	two.yaw = one.yaw
	b._seen = 0
	var began := room.tick
	while b.state != Blind.AWAY and room.tick - began < Blind.GLIMPSE + 60:
		_run_in_place(one)
		await physics_frame
		least = mini(least, one.hp)
	check(least == one.full() and room.tick - began >= Blind.GLIMPSE - 2, "it never hurts anybody that way, and goes by itself")
	_put(one, spot)


func _turns(b: Blind) -> void:
	var c := room.caller
	# The caller is after somebody.
	_apart()
	c.prey = one.id
	c.state = Caller.WATCHING
	c._seen = 0
	c._step = 0
	c.light = Vector3.INF
	c._stand(one, Caller.STEPS[0])
	c._until = room.tick + 100000
	_look(one, c.pos)
	one.yaw += PI
	b._until = room.tick
	var both := false
	for i in 400:
		await physics_frame
		both = both or b.state != Blind.AWAY
	check(c.state == Caller.WATCHING and not both, "it doesn't come while the caller is after somebody")
	c.leave("")
	# Somebody is shut in.
	check(c._shut_in(one), "(shut in)")
	b._until = room.tick
	both = false
	for i in 400:
		await physics_frame
		both = both or b.state != Blind.AWAY
	check(not c.ring.is_empty() and not both, "or while a ring is shut")
	_here(b, 20.0)
	await _ticks(2)
	check(b.state == Blind.AWAY, "and goes if one is shut while it is about")
	c._free("test")
	c._until = room.tick + 100000
	_together()
	b._until = room.tick
	check(await _begins(b), "with the caller gone it comes again")
	# And the other way round.
	_apart()
	_here(b, 30.0)
	b._until = room.tick + 100000
	c._until = room.tick
	both = false
	for i in 200:
		await physics_frame
		both = both or c.state != Caller.AWAY
	check(b.state != Blind.AWAY and not both, "the caller doesn't begin while it is about")
	b.leave("")
	c._until = room.tick
	await _ticks(40)
	check(c.state != Caller.AWAY, "but does once it has gone")
	c.leave("")


func _refuge(b: Blind) -> void:
	var lodge: Vector3 = room.world.landmarks.refuge
	room.caller._until = room.tick + 100000
	# Where it is put.
	var least := INF
	var came := 0
	for i in 40:
		var side := Vector3(38, 0, 0).rotated(Vector3.UP, TAU * i / 40.0)
		var at := room._ground(lodge + side + Vector3.UP * 30.0, 80.0)
		if at == Vector3.INF:
			continue
		_put(one, at)
		if b.come(one, i % 2 == 0):
			came += 1
			least = minf(least, b.pos.distance_to(lodge))
		b.leave("")
	check(came > 5 and least >= Blind.REFUGE, "it is never put near the lodge (%d times, %.0f m)" % [came, least])
	# Whole visits with everybody at the lodge, one of them running, and a noise on its far side.
	least = INF
	var visits := 0
	var moved := 0.0
	_whole()
	for i in 6:
		var side := Vector3(1, 0, 0).rotated(Vector3.UP, TAU * i / 6.0)
		var at := room._ground(lodge + side * 36.0 + Vector3.UP * 30.0, 80.0)
		var in_ := room._ground(lodge + side * 16.0 + Vector3.UP * 30.0, 80.0)
		var beyond := room._ground(lodge - side * 34.0 + Vector3.UP * 30.0, 80.0)
		if at == Vector3.INF or in_ == Vector3.INF or beyond == Vector3.INF or at.distance_to(lodge) < Blind.REFUGE + 1.0:
			continue
		visits += 1
		_put(one, in_)
		_put(two, in_ + Vector3(1, 0, 0))
		_here(b, 0.0)
		b.pos = at
		b._turn = room.tick
		for k in 1500:
			_put(one, in_)
			one.motor.vel = Vector3(PlayerMotor.SPRINT, 0, 0)
			if k == 700:
				room.arms._heard(beyond, 38.0)
			var was := b.pos
			await physics_frame
			if b.state == Blind.AWAY:
				break
			moved += b.pos.distance_to(was)
			least = minf(least, b.pos.distance_to(lodge))
		b.leave("")
	check(visits > 2 and moved > 20.0 and least >= Blind.REFUGE, "nor does it ever go there (%d visits, %.0f m gone, nearest %.1f m)" % [visits, moved, least])
	check(one.hp == one.full() and two.hp == two.full(), "whoever is at the lodge is safe, however loud")


# --- helpers -------------------------------------------------------------------------------------------------------

func _together() -> void:
	_put(one, spot)
	_put(two, spot + Vector3(-2, 0, 0))


func _apart() -> void:
	_put(one, spot)
	_put(two, room._ground(spot + Vector3(-44, 8, 6)))


func _whole() -> void:
	room.wounds.reset()
	for s: Room.Seat in [one, two]:
		s.hp = s.full()


func _off(far: float) -> Vector3:
	return room._ground(one.motor.pos + Vector3(far, 6, 0))


## In the middle of a visit, listening, this far from the first of them.
func _here(b: Blind, far: float) -> void:
	b.pos = _off(far)
	b.prey = one.id
	b.mark = Vector3.INF
	b.state = Blind.LISTENS
	b.blows = 0
	b._until = room.tick + Blind.STAYS
	b._turn = room.tick + 100000
	b._tell = 0
	b._deaf = 0
	b._stuck = 0
	b._ear.clear()
	b._heard_to = room.tick


## It decides for itself, every half second; not every place it tries will do.
func _begins(b: Blind) -> bool:
	for i in 900:
		await physics_frame
		if b.state != Blind.AWAY:
			return true
	return false


## The first of them runs on the spot until it strikes. Returns what that cost, or 0.
func _until_hit(b: Blind) -> int:
	var blows := b.blows
	for i in 900:
		_run_in_place(one)
		var hp := one.hp
		await physics_frame
		if b.blows > blows:
			var cost := hp - one.hp
			_put(one, spot)
			return cost
	return 0


func _run_in_place(s: Room.Seat) -> void:
	_put(s, spot)
	s.motor.vel = Vector3(0, 0, PlayerMotor.SPRINT)


func _rows(id: int) -> int:
	return told.filter(func(t: Array) -> bool: return t[0] == id and t[1].t == "s" and t[1].has("c") and t[1].c[4] >= Blind.CREEPS).size()


## Every such event anybody was told, once for each of them.
func _events(what: String) -> Array:
	var out := []
	for t in told:
		out.append_array(t[1].get("e", []).filter(func(e: Array) -> bool: return e[0] == what))
	return out


func _look(s: Room.Seat, at: Vector3) -> void:
	var to := at - s.motor.pos
	s.yaw = atan2(-to.x, -to.z)
	s.pitch = 0.0


func _put(s: Room.Seat, at: Vector3) -> void:
	s.motor.pos = at + Vector3.UP * 0.03
	s.motor.vel = Vector3.ZERO
	s.motor.grounded = true
	s.queue.clear()


func _key(s: Room.Seat, way: Vector2, buttons: int) -> void:
	s.last_queued += 1
	s.queue.append([s.last_queued, way, s.yaw, 0.0, buttons])


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame
