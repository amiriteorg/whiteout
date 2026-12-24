extends SceneTree
## What hunts the party: whom it chooses, what sends it off, the ring it shuts people in, every way out, and who is told what.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/caller.gd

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
	var c := room.caller
	check(c.state == Caller.AWAY and c._until > 200 * Config.TICK_RATE, "nobody is troubled in the first minutes")

	await _whom(c)
	await _the_light(c)
	await _the_animals(c)
	await _sent_off(c)
	await _taken(c)
	await _ways_out(c)
	await _alone(c)
	await _seen_by(c)
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures > 0 else 0)


func _whom(c: Caller) -> void:
	_put(one, spot)
	_put(two, spot + Vector3(6, 0, 0))
	c._until = room.tick
	await _ticks(40)
	check(c.state == Caller.AWAY, "it leaves people alone who stay together")
	_apart()
	c._until = room.tick
	await _ticks(40)
	check(c.state == Caller.WATCHING and c.prey >= 0, "it notices when they have parted")
	var prey: Room.Seat = room.seats[c.prey]
	check(absf(Hostile._flat(c.pos - prey.motor.pos).length() - Caller.STEPS[0]) < 3.0, "and stands far off")
	told.clear()
	await _ticks(9)
	check(_rows(prey.id) > 0 and _rows(1 - prey.id) == 0, "only the one it is after sees it")
	_look(prey, c.pos)
	await _ticks(Caller.LOOKED + 4)
	check(absf(Hostile._flat(c.pos - prey.motor.pos).length() - Caller.STEPS[1]) < 3.0, "looked at, it is gone, and nearer")
	c.leave("")
	check(c.state == Caller.AWAY and c._until - room.tick >= Caller.REST, "after that there is a rest")


func _the_light(c: Caller) -> void:
	_hunt(c, one)
	told.clear()
	c._until = room.tick
	await _ticks(2)
	check(c.state == Caller.CALLING, "then it lights a lantern")
	var lure := _for(one.id, "lure")
	check(lure.size() == 1 and lure[0].has("x") and _for(two.id, "lure").is_empty(), "which only the one it wants is shown")
	check(not JSON.stringify(told.filter(func(t: Array) -> bool: return t[0] == two.id)).contains("lure"), "and nobody else hears of")
	var from_friend := Hostile._flat(c.light - two.motor.pos).length()
	check(from_friend > Hostile._flat(one.motor.pos - two.motor.pos).length(), "it leads away from the friend")
	_put(two, one.motor.pos + Vector3(4, 0, 0))
	await _ticks(2)
	check(c.state == Caller.AWAY and c.light == Vector3.INF, "a friend at their side puts it out")
	_apart()


## Everybody can see the animals, so a friend who isn't shown it can still tell where it is.
func _the_animals(c: Caller) -> void:
	_hunt(c, one)
	c._until = room.tick + 100000
	one.yaw = atan2(c.pos.x - one.motor.pos.x, c.pos.z - one.motor.pos.z)  # their back to it: looked at, it would come closer
	var deer: Animal = room.animals.filter(func(a: Animal) -> bool: return a.kind == "reindeer")[0]
	var far: Animal = room.animals.filter(func(a: Animal) -> bool: return a.kind == "reindeer")[-1]
	deer.pos = room._ground(c.pos + Vector3(14, 6, 10), 40.0)
	deer.scares.clear()
	deer.fear = 0.0
	await _ticks(180)
	var at := deer.pos
	var to := Hostile._flat(c.pos - deer.pos).normalized()
	check(deer.doing == &"still" and Vector3(sin(deer.yaw), 0, cos(deer.yaw)).dot(to) > 0.95, "an animal near it stops and looks at it")
	await _ticks(60)
	check(deer.pos.distance_to(at) < 0.05, "and stands quite still")
	check(far == deer or far.pos.distance_to(c.pos) < Senses.DREADED or far.doing != &"still", "one far away doesn't notice")
	c.state = Caller.COMING
	c._until = room.tick + Caller.WARNS + Caller.COMES
	await _ticks(Caller.WARNS - 10)
	check(deer.doing == &"flee" and deer.pos.distance_to(c.pos) > at.distance_to(c.pos) + 3.0, "when it moves they all run")
	c.leave("")
	await _ticks(20)
	check(room.animals.all(func(a: Animal) -> bool: return a.doing != &"still"), "once it is gone nobody stands like that")


func _sent_off(c: Caller) -> void:
	_hunt(c, one)
	c.light = one.motor.pos + Vector3(2, 0, 0)
	c.state = Caller.CALLING
	c._until = room.tick + 900
	await _ticks(2)
	check(c.state == Caller.COMING, "whoever goes to the light alone, it comes for")
	var from := c.pos
	await _ticks(Caller.WARNS - 8)
	check(c.pos == from, "it shows itself first and gives them a moment")
	await _ticks(30)
	check(c.pos.distance_to(one.motor.pos) < from.distance_to(one.motor.pos) - 2.0, "then it moves")
	room.spells.cast(two, "bell")
	check(c.state == Caller.COMING, "a bell far away does nothing")
	room.spells.cast(one, "bell")
	check(c.state == Caller.AWAY, "one close by sends it off")
	_coming(c)
	room.spells.hearths.append({"pos": one.motor.pos, "until": room.tick + 60})
	await _ticks(2)
	check(c.state == Caller.AWAY, "so does a hearth")
	room.spells.hearths.clear()
	_coming(c)
	one.hidden = true
	c.step()
	check(c.state == Caller.AWAY, "so does a White Veil")
	one.hidden = false
	_coming(c)
	_put(two, one.motor.pos + Vector3(5, 0, 0))
	await _ticks(2)
	check(c.state == Caller.AWAY, "and so does a friend who comes running")
	_apart()
	_coming(c)
	c._until = room.tick
	await _ticks(2)
	check(c.state == Caller.AWAY and c.ring.is_empty() and one.hp == one.full(), "whoever outruns it long enough is left alone")


func _taken(c: Caller) -> void:
	_coming(c)
	told.clear()
	c.pos = one.motor.pos + Vector3(1, 0, 0)
	await _ticks(2)
	check(not c.ring.is_empty() and c.holds(one), "whom it reaches is shut into a ring of ice")
	check(one.alive() and one.motor.pos.distance_to(c.ring.pos) < 1.0, "alive, and inside")
	check(c.ring.pos.distance_to(two.motor.pos) > 20.0, "some way off")
	var inside := _for(one.id, "signs")
	check(inside.size() == 1 and inside[0].order.size() == Caller.SIGNS, "the signs glow for the one inside")
	check(_for(two.id, "signs").is_empty(), "the others are not told them")
	var seen: Array = told.filter(func(t: Array) -> bool: return t[0] == two.id).map(func(t: Array) -> Dictionary: return t[1])
	check(not JSON.stringify(seen).contains("order"), "nor by any other message")
	check(not room.caller.welcome(two).has("order") and room.caller.welcome(one).has("order"), "nor when they come back after a lost connection")
	await _ticks(20)
	for way: Vector2 in [Vector2(0, 1), Vector2(1, 0), Vector2(-0.7, -0.7)]:
		_walk(one, way, 90)
		await _ticks(95)
	check(c.holds(one) and Hostile._flat(one.motor.pos - c.ring.pos).length() < Snare.INNER + 0.3, "nobody walks out of it")
	for k in 6:
		_walk(one, Vector2(0, 1), 20, Config.B_JUMP if k % 2 == 0 else 0)
		await _ticks(21)
	check(c.holds(one), "or jumps")


func _ways_out(c: Caller) -> void:
	# The signs, in the order the one inside reads out.
	var order: Array = c.ring.order
	var where: Array = order.map(func(s: int) -> int: return c.ring.stones.find(s))
	check(room._act(one, "sign_%d" % where[0], "touch", "") == "range", "the one inside can't reach the stones")
	_put(two, c.ring.pos + Vector3(30, 0, 0))
	check(room._act(two, "sign_%d" % where[0], "touch", "") == "range", "nor can anybody from afar")
	_at_stone(c, where[1])
	var hp := one.hp
	check(room._act(two, "sign_%d" % where[1], "touch", "") == "" and c.ring.got == 0 and one.hp == hp - Caller.CHILL, "a wrong stone chills whoever is inside")
	one.hp = 5
	room._act(two, "sign_%d" % where[1], "touch", "")
	check(one.hp == 5 and one.alive(), "but never kills them")
	for i in Caller.SIGNS:
		_at_stone(c, where[i])
		var ring: Dictionary = c.ring
		check(room._act(two, "sign_%d" % where[i], "touch", "") == "" and ring.got == i + 1, "right stone %d" % (i + 1))
	check(c.ring.is_empty() and not c.holds(one), "the third opens the ring")
	await _ticks(2)
	_walk(one, Vector2(0, 1), 80)
	var from := one.motor.pos
	await _ticks(85)
	check(one.motor.pos.distance_to(from) > Snare.INNER + 1.0, "and one walks out")

	# Blows.
	await _shut(c)
	var body: Object = c.ring.body
	room.noise.clear()
	c.struck(body, 5000)
	check(not c.ring.is_empty() and not room.noise.is_empty(), "blows can be heard, and no single one breaks it")
	c.ring.hits = Caller.ICE - 1
	c.ring.soak = Caller.GIVES_MOST
	c.struck(room.world.root, 500)
	check(not c.ring.is_empty(), "hitting something else is no use")
	c.struck(body, 1)
	check(c.ring.is_empty(), "but in the end it breaks")
	# With whatever they carry, used as hard as it can be.
	var own: Array = one.weapon.ids.duplicate()
	for id in Weapon.KINDS.size():
		await _shut(c)
		one.weapon.carry([id, id])
		var began := room.tick
		while not c.ring.is_empty() and room.tick - began < 60 * Config.TICK_RATE:
			var hold := one.weapon.drawn() < 1.0 if one.weapon.kind().how == "draw" else room.tick % 3 > 0
			_walk(one, Vector2(0, -1), 1, Config.B_FIRE if hold else 0)
			await physics_frame
		var took := (room.tick - began) / float(Config.TICK_RATE)
		check(c.ring.is_empty() and took > 25.0 and took < 45.0, "%s breaks it from inside (%.0f s)" % [Weapon.KINDS[id].name, took])
		c._drop_ring()
	one.weapon.carry(own)
	# A hearth.
	await _shut(c)
	room.spells.hearths.append({"pos": c.ring.pos + Vector3(2, 0, 0), "until": room.tick + Caller.THAW + 60})
	await _ticks(Caller.THAW - 20)
	check(not c.ring.is_empty(), "a hearth takes its time")
	await _ticks(25)
	check(c.ring.is_empty(), "and thaws it")
	room.spells.hearths.clear()
	# Nobody is ever left in there.
	await _shut(c)
	room._hurt(one, 999)
	await _ticks(Room.DOWNED_TICKS + 5)
	check(one.alive() and c.ring.is_empty(), "whoever falls inside wakes at a shelter, and the ring is gone")
	await _shut(c)
	room.drop(one)
	await _ticks(3)
	check(c.ring.is_empty(), "a lost connection leaves no ring behind")
	room.join("One", one.token)


func _alone(c: Caller) -> void:
	room.drop(two)
	await _ticks(2)
	await _ticks(maxi(one.grace_until - room.tick, 0))  # they woke at the shelter only just now
	one.woke = 0  # and whoever has just woken is hurt less: see wounds.gd
	_put(one, spot)
	one.hp = one.full()
	c.leave("")
	c._until = room.tick
	await _ticks(40)
	check(c.state == Caller.WATCHING, "it finds somebody who plays alone, too")
	c.state = Caller.COMING
	c._until = room.tick + 100
	c.pos = one.motor.pos + Vector3(1, 0, 0)
	await _ticks(2)
	check(c.ring.is_empty() and one.hp == one.full() - Caller.BLOW and c.state == Caller.AWAY, "but only strikes and is gone: nobody could let them out")


# --- helpers -------------------------------------------------------------------------------------------------------

func _apart() -> void:
	_put(one, spot)
	_put(two, room._ground(spot + Vector3(-44, 8, 6)))


func _hunt(c: Caller, whom: Room.Seat) -> void:
	_apart()
	c.prey = whom.id
	c.state = Caller.WATCHING
	c._seen = 0
	c._step = 0
	c.light = Vector3.INF
	c._stand(whom, Caller.STEPS[0])
	c._until = room.tick + 500


func _coming(c: Caller) -> void:
	_hunt(c, one)
	c._stand(one, 11.0)
	c.state = Caller.COMING
	c._until = room.tick + Caller.COMES


func _shut(c: Caller) -> void:
	if not one.alive():
		room._spawn(one)
	one.hp = one.full()
	_coming(c)
	c.pos = one.motor.pos + Vector3(1, 0, 0)
	await _ticks(2)
	check(c.holds(one), "(shut in again)")


func _at_stone(c: Caller, i: int) -> void:
	_put(two, room._ground(Snare.stone_at(c.ring.pos, i) + Vector3(0, 3, 0)))


## What a player's own game makes of the messages, in the order the host sends them.
func _seen_by(c: Caller) -> void:
	c._free("test")  # nothing is shut: nothing happens
	for a: Array in Caller.SITES:
		check(c._place_at(a, true) != Vector3.INF, "a ring has room at %s, in the open" % str(a))
	for mark: String in room.world.landmarks:  # whichever places the chests have taken tonight
		var from: Vector3 = room.world.landmarks[mark]
		if maxf(absf(from.x), absf(from.z)) > 200.0:  # the Caller takes nobody out of the wide land: no ring is near enough
			continue
		check(Caller.SITES.any(func(a: Array) -> bool:
			var far := Vector2(a[0], a[1]).distance_to(Vector2(from.x, from.z))
			return far >= Caller.NEAREST and far <= Caller.FARTHEST), "somewhere to shut somebody in from " + mark)
	told.clear()
	_apart()
	var shut := c._shut_in(one)
	check(shut, "there is somewhere to shut them in")
	if not shut:
		return
	check(room.hoard.chests.all(func(x: Dictionary) -> bool: return x.pos.distance_to(c.ring.pos) >= Caller.CLEAR), "the ring keeps clear of the chests")
	var view := Stalker.new()
	root.add_child(view)
	view.me = one.id
	await _ticks(4)
	for t: Array in told:
		if t[0] != one.id:
			continue
		if t[1].t == "signs":
			view.order = t[1].order
		for e: Array in t[1].get("e", []):
			if e[0] == "held":
				view.close(int(e[1]), e.slice(2), true)
	check(view.held == one.id, "their own game shows the ring")
	check(view.order.size() == Caller.SIGNS and Array(view.order).map(func(x: Variant) -> int: return int(x)) == c.ring.order, "and still knows the signs once it has closed")
	view._end_ring()
	check(view.order.is_empty(), "and forgets them when it opens")
	view.queue_free()


func _rows(id: int) -> int:
	return told.filter(func(t: Array) -> bool: return t[0] == id and t[1].t == "s" and t[1].has("c")).size()


func _for(id: int, type: String) -> Array:
	return told.filter(func(t: Array) -> bool: return t[0] == id and t[1].t == type).map(func(t: Array) -> Dictionary: return t[1])


func _look(s: Room.Seat, at: Vector3) -> void:
	var to := at - s.motor.pos
	s.yaw = atan2(-to.x, -to.z)
	s.pitch = 0.0


func _put(s: Room.Seat, at: Vector3) -> void:
	s.motor.pos = at + Vector3.UP * 0.03
	s.motor.vel = Vector3.ZERO
	s.motor.grounded = true
	s.queue.clear()


func _walk(s: Room.Seat, way: Vector2, n: int, buttons := 0) -> void:
	for i in mini(n, 28):
		s.last_queued += 1
		s.queue.append([s.last_queued, way, s.yaw, 0.0, buttons])
	if n > 28:
		_rest_of_walk(s, way, n - 28, buttons)


func _rest_of_walk(s: Room.Seat, way: Vector2, n: int, buttons: int) -> void:
	for i in n:
		await physics_frame
		s.last_queued += 1
		s.queue.append([s.last_queued, way, s.yaw, 0.0, buttons])


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame
