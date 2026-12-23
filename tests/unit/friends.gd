extends SceneTree
## Creatures that become friends: how trust is won, one each, following, fighting, carrying, protecting, and letting go.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/friends.gd

var failures := 0
var checks := 0
var room: Room
var seat: Room.Seat
var other: Room.Seat
var heard := {}
var latest := {}
var _seq := {}
var _open := Vector3.ZERO
var _next := 700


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
	seat = room.join("One", "", 0).seat
	other = room.join("Two", "", 2).seat
	room.send.connect(_on_send)
	await _ticks(5)
	_open = _find_open()
	var bears := room.animals.filter(func(a: Animal) -> bool: return a.kind == "bear")
	check(bears.size() == 1 and room.senses.vacant(bears[0].pos, bears[0]) and bears[0].pos.distance_to(room._ground(bears[0].pos + Vector3.UP * 3.0, 6.0)) < 0.5, "a bear lives in the valley, on its own four feet")
	room.caller.state = Caller.AWAY
	room.pace._next = 1 << 40
	_clear()
	_table()
	await _trust()
	await _one_each()
	await _follows()
	await _fights()
	await _hurt()
	await _marks()
	await _rides()
	await _walls()
	await _protects()
	await _in_the_air()
	await _prediction()
	await _leaves()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


# --- the table ------------------------------------------------------------------------------------------------------

func _table() -> void:
	var mounts := {}
	for kind: String in Beasts.TABLE:
		var row: Dictionary = Beasts.TABLE[kind]
		if row.mount > 0:
			mounts[row.mount] = kind
			check(Beasts.carrier(row.mount) == kind and Beasts.from_flags(Beasts.flags(row.mount)) == row.mount and row.has("ride"), "%s has a mount of its own that survives the snapshot" % kind)
		check(row.likes.all(func(who: String) -> bool: return Kit.PEOPLE.any(func(p: Dictionary) -> bool: return p.name == who)), "%s likes people who exist" % kind)
	check(mounts.size() == 9 and Beasts.flags(PlayerMotor.OWL) == PlayerMotor.OWL << 13, "and the two old ones are written as they always were")


# --- winning them ---------------------------------------------------------------------------------------------------

func _trust() -> void:
	_put(other, _open + Vector3(0, 0, -60))
	var took := {}
	for who: String in ["Eli", "Silva"]:
		_clear()
		_become(seat, who)
		var bear := _add("bear", _open + _forward(0) * 4.0)
		_put(seat, _open)
		check(_act(seat, bear, "ride") == "wary" and bear.friend < 0, "%s can't befriend a bear that doesn't know them" % who)
		var from := room.tick
		while bear.friend < 0 and room.tick - from < 3600:
			bear.pos = _open + _forward(0) * 4.0  # it may think what it likes, but it stays
			bear.hunger = 0.0
			await _ticks(6)
			_act(seat, bear, "ride")
		took[who] = (room.tick - from) / 60.0
		check(bear.friend == seat.id, "%s stands near it and it comes round (%.0f s)" % [who, took[who]])
	check(took.Silva < took.Eli * 0.6 and took.Eli > 5.0, "Silva a good deal sooner")
	_clear()
	_become(seat, "Eli")
	var liked := Beasts.warmth("owl", seat.look)
	check(liked > 1.0 and Beasts.warmth("bear", seat.look) == 1.0, "the owl takes to Eli, the bear to nobody it doesn't know")
	var shy := _add("bear", _open + _forward(0) * 5.0)
	shy.trust[seat.id] = 0.4
	_put(seat, _open + _forward(0) * -6.0)
	await _ticks(90, _forward2(), Config.B_SPRINT)
	check(shy._trust(seat.id) < 0.4, "rushing at one costs trust (%.2f)" % shy._trust(seat.id))
	var court: Array = []
	shy.trust[seat.id] = 0.3
	_put(seat, shy.pos + Vector3(3, 0, 0))
	latest.clear()
	await _ticks(24)
	court = latest.get(seat.id, {}).get("court", [])
	check(court.size() == 2 and int(court[0]) == shy.id and court[1] > 0.4 and court[1] < 0.8, "and they are told how far they have got (%s)" % [court])
	for kind: String in ["spirit_wolf", "lynx"]:
		_clear()
		_put(seat, _open)
		var a := _add(kind, _open + _forward(0) * 12.0)
		a.state = Animal.State.LOOK if kind == "spirit_wolf" else Animal.State.CROUCH
		a.wait = 45.0
		a.visit = 0.0
		a.timer = 40.0
		room.case.data.stages[room.case.stage].weather = "night"
		var from := room.tick
		while a.friend < 0 and room.tick - from < 3000:
			await _ticks(6)
			if a.pos.distance_to(seat.motor.pos) < 4.2:
				_act(seat, a, "ride")
		check(a.friend == seat.id, "somebody who stays quiet has a %s come up to them (%.0f s)" % [kind, (room.tick - from) / 60.0])


func _one_each() -> void:
	_clear()
	_put(seat, _open)
	_put(other, _open + Vector3(3, 0, 0))
	var wolf := _friend("spirit_wolf", seat)
	check(_act(other, wolf, "ride") == "taken", "somebody else's friend stays theirs")
	heard.clear()
	var bear := _friend("bear", seat)
	check(bear.friend == seat.id and wolf.friend < 0 and room.friends.bonds.size() == 1, "one friend each: the first lets go")
	await _ticks(2)
	check(heard.has("unfriend") and heard.has("friend"), "and everybody hears of both")
	check(JSON.parse_string(room.welcome(other)).friends == [[float(bear.id), float(seat.id)]], "so does whoever joins now")


# --- following ------------------------------------------------------------------------------------------------------

func _follows() -> void:
	for kind: String in ["spirit_wolf", "lynx", "bear", "elk", "guardian"]:
		_clear()
		_put(other, _open + Vector3(0, 0, -60))
		_put(seat, _open)
		var a := _friend(kind, seat)
		if seat.motor.mount != 0:
			await _ticks(3, Vector2.ZERO, Config.B_SLIDE)
		var worst := 0.0
		await _ticks(200)
		for i in 60:
			await _ticks(2, _forward2())
			worst = maxf(worst, a.pos.distance_to(seat.motor.pos))
		check(worst < 9.0, "%s keeps up with a run (%.1f m at most)" % [kind, worst])
		await _ticks(200)
		var gap := a.pos.distance_to(seat.motor.pos)
		check(gap < 5.0 and gap > 0.8, "and stands beside them, not in them (%.1f m)" % gap)
	var bear := _friend("bear", seat)
	_put(seat, _open + Vector3(70, 0, 0))
	seat.motor.pos = room._ground(seat.motor.pos + Vector3.UP * 60.0, 120.0) + Vector3.UP * 0.05
	await _ticks(500)
	check(bear.pos.distance_to(seat.motor.pos) < 8.0, "after a flight it finds them again (%.1f m)" % bear.pos.distance_to(seat.motor.pos))


# --- fighting -------------------------------------------------------------------------------------------------------

func _fights() -> void:
	for kind: String in ["spirit_wolf", "lynx", "bear", "guardian", "wolf"]:
		_clear()
		_put(other, _open + Vector3(0, 0, -60))
		_put(seat, _open)
		var a := _friend(kind, seat)
		await _ticks(200)
		var asleep := _foe(9.0)
		asleep.awake = false
		asleep.target_id = -1
		asleep._enter(Hostile.State.STILL)
		asleep.home = asleep.global_position
		await _ticks(120)
		# The winter wolf howls at one that creeps up on its friend, and that is all it does to it.
		check(asleep.hp >= asleep.full - (Beasts.TABLE.spirit_wolf.protects.damage if kind == "spirit_wolf" else 0), "%s doesn't set upon one that hasn't woken" % kind)
		asleep.queue_free()
		room.hostiles.clear()
		var h := _foe(9.0)
		var drawn := 0
		seat.grace_until = 0
		for i in 300:
			seat.hp = seat.full()
			seat.downed_until = 0
			await _ticks(2)
			drawn += int(h.target_id >= Spells.DECOY)
		check(h.hp < h.full or h.state == Hostile.State.DOWN, "%s goes for one that is awake (%d of %d left)" % [kind, h.hp, h.full])
		check(h.hp > h.full * 0.1 , "but doesn't win the fight alone in ten seconds")
		if kind in ["spirit_wolf", "wolf"]:
			check(drawn > 20 and drawn < 260, "and draws it away, for a while at a time (%d of 300)" % drawn)


func _hurt() -> void:
	_clear()
	_put(seat, _open)
	var wolf := _friend("spirit_wolf", seat)
	var h := _foe(6.0)
	var bond: Friends.Bond = room.friends.bonds[seat.id]
	bond.drawn = h
	bond.drawn_from = seat.id
	bond.drawn_until = room.tick + 6000
	h.target_id = Spells.DECOY + wolf.id
	check(room.friends.seen_by(h, {}).has(h.target_id) and room.friends.seen_by(_foe(20.0), {}).is_empty(), "only the one that turned on it sees it as somebody to strike")
	heard.clear()
	check(room.friends.struck(h.target_id, 60) and bond.hurt == 0.0, "it can take a blow")
	room.friends.struck(h.target_id if h.target_id >= Spells.DECOY else Spells.DECOY + wolf.id, 60)
	check(bond.hurt > 0.0 and h.target_id == seat.id, "after two it has had enough, and the enemy goes back to whom it was after")
	await _ticks(60)
	check(wolf.state == Animal.State.LIMP and heard.has("yelp"), "it limps off")
	_foes_away()
	check(_act(seat, wolf, "ride") == "wary", "and carries nobody")
	bond.hurt = 0.3
	await _ticks(400)
	check(wolf in room.animals and bond.hurt == 0.0 and bond.hp == bond.how.health and heard.has("mended") and wolf.pos.distance_to(seat.motor.pos) < 8.0, "then it is whole and back: nothing dies")


func _marks() -> void:
	_clear()
	_put(seat, _open)
	_friend("spirit_wolf", seat)
	await _ticks(150)
	heard.clear()
	var h := _foe(20.0)
	h.awake = false
	h._enter(Hostile.State.STALK)
	await _ticks(40)
	check(heard.has("sight") and h.id in heard.sight[0][3].map(func(x: float) -> int: return int(x)) and heard.has("growl"), "the wolf growls at one that creeps up, and points it out")


# --- riding ---------------------------------------------------------------------------------------------------------

func _rides() -> void:
	for kind: String in Beasts.TABLE:
		var row: Dictionary = Beasts.TABLE[kind]
		if row.mount == 0:
			continue
		_clear()
		_put(other, _open + Vector3(0, 0, -60))
		_put(seat, _open)
		var a := _friend(kind, seat)
		if seat.motor.mount == 0:
			await _ticks(200)
			_put(seat, a.pos + Vector3(1.5, 0, 0))
			check(_act(other, a, "ride") != "", "nobody else gets on the %s" % kind)
			check(_act(seat, a, "ride") == "", "its friend does")
		check(seat.motor.mount == row.mount and a.rider == seat.id, "%s carries them" % kind)
		if row.ride.has("air"):
			await _ticks(1, Vector2.ZERO, Config.B_JUMP)
		await _ticks(200, _forward2(), Config.B_SPRINT)
		var pace := Vector2(seat.motor.vel.x, seat.motor.vel.z).length()
		check(a.pos.distance_to(seat.motor.pos) < 3.0, "the %s goes where they go" % kind)
		if row.ride.has("air"):
			check(seat.motor.flying and pace > row.ride.cruise * 0.8, "%s flies (%.1f m/s)" % [kind, pace])
			seat.motor.flying = false
			seat.motor.pos = _open + Vector3.UP * 0.1
			seat.motor.vel = Vector3.ZERO
		else:
			check(absf(pace - row.ride.gallop) < 0.6, "%s gallops at %.1f m/s" % [kind, pace])
		await _ticks(2, Vector2.ZERO, Config.B_SLIDE)
		await _ticks(2)
		check(seat.motor.mount == 0 and a.rider < 0 and seat.steed == null, "and lets them down")


## Beside a wall, both of them stay on the side they were on.
func _walls() -> void:
	var space := room.get_world_3d().direct_space_state
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var tried := 0
	var wrong := 0
	for centre: Vector3 in [Vector3(95.5, 2.15, -10), Vector3(-16.5, 14.4, 117.5), Vector3(134.5, 2.92, 86)]:
		for i in 60:
			var dir := Vector3.RIGHT.rotated(Vector3.UP, rng.randf() * TAU)
			var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(centre + Vector3.UP, centre + Vector3.UP + dir * 8, Config.LAYER_WORLD))
			if hit.is_empty() or absf(hit.normal.y) > 0.1:
				continue
			var at := room._ground(hit.position + hit.normal * 0.65, 2.0)
			if not at.is_finite() or seat.body.test_move(Transform3D(Basis.IDENTITY, at + Vector3.UP * 0.05), Vector3.ZERO, null, 0.001, true):
				continue
			for kind: String in ["spirit_wolf", "bear", "reindeer"]:
				_clear()
				_put(seat, at)
				var a := _friend(kind, seat, at)
				a.pos = at
				if _act(seat, a, "ride") != "":
					wrong += 1
					continue
				room._unseat(seat)
				tried += 1
				var clear := space.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP, a.pos + Vector3.UP, Config.LAYER_WORLD)).is_empty()
				wrong += int(not clear or absf(a.pos.y - at.y) > 0.9 or seat.motor.mount != 0 or a.rider >= 0)
		await _ticks(1)
	check(tried > 60 and wrong == 0, "on and off beside %d walls, nobody ends up behind one (%d wrong)" % [tried, wrong])


# --- protecting -----------------------------------------------------------------------------------------------------

func _protects() -> void:
	_put(other, _open + Vector3(0, 0, -60))
	for kind: String in ["elk", "bear", "guardian", "spirit_wolf"]:
		await _mounted(kind)
		var h := _foe(3.6)
		await _ticks(2)
		h._enter(Hostile.State.AWAKE)
		await _ticks(1, Vector2.ZERO, Config.B_DASH)
		await _ticks(1)
		check(h.state in [Hostile.State.STAGGER, Hostile.State.FLOORED] and h.hp < h.full, "%s: the dash button throws an enemy off balance" % kind)
		check(kind != "elk" or h.chill > 60, "the elk's with frost")
		var left := h.hp
		await _ticks(1)
		await _ticks(1, Vector2.ZERO, Config.B_DASH)
		check(h.hp == left, "and then it has to rest")
	await _mounted("bear")
	seat.hp = 100
	room._hurt(seat, 30)
	check(seat.hp == 82, "a bear takes part of the blow (%d left)" % seat.hp)
	await _ticks(1, Vector2.ZERO, Config.B_DASH)
	await _ticks(2)
	seat.hp = 100
	room._hurt(seat, 30)
	check(seat.hp >= 95, "and nearly all of it when they ask (%d left)" % seat.hp)
	for kind: String in ["bear", "musk_ox"]:
		await _mounted(kind)
		var h := _foe(14.0)
		h.global_position = seat.motor.pos + _forward(0) * 14.0
		var thrown := false
		for i in 150:
			h.target_id = -1 if not thrown else h.target_id
			await _ticks(1, _forward2(), Config.B_SPRINT)
			thrown = thrown or h.state in [Hostile.State.STAGGER, Hostile.State.FLOORED]
		check(thrown, "%s at a gallop runs an enemy down" % kind)
	await _mounted("lynx")
	await _ticks(1, Vector2.ZERO, Config.B_DASH)
	await _ticks(2)
	check(seat.hidden, "the lynx hides its rider")
	await _ticks(2, Vector2.ZERO, Config.B_FIRE)
	await _ticks(2)
	check(not seat.hidden, "until they strike")
	await _mounted("manta")
	await _ticks(1, Vector2.ZERO, Config.B_DASH)
	await _ticks(2)
	check(_lance_stops(seat.motor.pos), "a manta's wind turns a lance")
	_clear()
	_put(seat, _open)
	check(not _lance_stops(seat.motor.pos), "without it, nothing does")
	var guardian := _friend("guardian", seat)
	check(_lance_stops(guardian.pos), "a guardian is something to stand behind")
	check(not (guardian as Spirit).blocks_seal(), "and it doesn't bar its friend's way")
	await _mounted("owl")
	var far := _foe(20.0)
	far.awake = false
	far._enter(Hostile.State.STILL)
	heard.clear()
	await _ticks(1, Vector2.ZERO, Config.B_DASH)
	await _ticks(2)
	check(heard.has("sight") and far.id in heard.sight[0][3].map(func(x: float) -> int: return int(x)), "the owl sees what is far off")
	await _mounted("lynx")
	var steep := deg_to_rad(Beasts.ride(seat.motor.mount).climb)
	await _ticks(1)
	check(is_equal_approx(seat.body.floor_max_angle, steep), "a lynx stands on steeper ground")
	await _ticks(2, Vector2.ZERO, Config.B_SLIDE)
	await _ticks(1)
	check(is_equal_approx(seat.body.floor_max_angle, PlayerMotor.FLOOR_ANGLE), "and nobody else does")
	var rose := {}
	for kind: String in ["lynx", "spirit_wolf"]:
		rose[kind] = await _climbs(kind)
	check(rose.lynx > 5.0 and rose.spirit_wolf < 2.5, "up a slope of 56 degrees the lynx climbs %.1f m, the wolf %.1f" % [rose.lynx, rose.spirit_wolf])


## How far up a steep slab one gets in three seconds.
func _climbs(kind: String) -> float:
	await _mounted(kind)
	var slab := StaticBody3D.new()
	slab.collision_layer = Config.LAYER_WORLD
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	(shape.shape as BoxShape3D).size = Vector3(12, 1, 40)
	slab.add_child(shape)
	room.add_child(slab)
	slab.rotation.x = deg_to_rad(56.0)
	slab.global_position = _open + _forward(0) * 5.0
	await _ticks(2)
	await _ticks(180, _forward2(), Config.B_SPRINT)
	var up := seat.motor.pos.y - _open.y
	slab.queue_free()
	await _ticks(2)
	return up


func _in_the_air() -> void:
	for kind: String in ["owl", "manta"]:
		_clear()
		_put(other, _open + Vector3(0, 0, -60))
		_put(seat, _open)
		var a := _friend(kind, seat)
		if seat.motor.mount != 0:
			await _ticks(3, Vector2.ZERO, Config.B_SLIDE)
		await _ticks(400)
		check(a.pos.distance_to(seat.motor.pos) < 7.0, "a %s comes down beside whoever stands still (%.1f m)" % [kind, a.pos.distance_to(seat.motor.pos)])
		seat.motor.pos += Vector3.UP * 30.0
		seat.motor.flying = true
		seat.motor.vel = _forward(0) * 13.0
		await _ticks(240, _forward2())
		check(a.pos.distance_to(seat.motor.pos) < 34.0 and a.pos.y > _open.y + 4.0, "and flies with whoever flies (%.0f m)" % a.pos.distance_to(seat.motor.pos))
		if kind == "manta":
			check(not room.spells.columns.is_empty(), "raising the air for them")


# --- the same on both sides -----------------------------------------------------------------------------------------

## What a client works out from a snapshot and its own commands is exactly what the room gets.
func _prediction() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 9
	for kind: String in Beasts.TABLE:
		if Beasts.TABLE[kind].mount == 0:
			continue
		await _mounted(kind)
		var body := PlayerMotor.make_body()
		root.add_child(body)
		await _ticks(12)
		var mine := PlayerMotor.MotorState.unpack(Protocol.parse_server(Protocol.encode("s", {"me": seat.motor.pack()})).me)
		var apart := 0.0
		var move := Vector2.ZERO
		var buttons := 0
		var differs := 0
		for i in 420:
			if i % 40 == 0:
				move = Vector2(rng.randf_range(-1, 1), rng.randf_range(-1, 0.2)).limit_length()
				buttons = [0, Config.B_SPRINT, Config.B_SPRINT | Config.B_JUMP, Config.B_DASH, Config.B_AIM][rng.randi() % 5]
				seat.yaw = rng.randf_range(-PI, PI)
			_seq[seat.id] += 1
			room.commands(seat, [[_seq[seat.id], move, seat.yaw, 0.0, buttons]], room.tick)
			await physics_frame
			PlayerMotor.moving_air = room.moving_air()
			mine.aid = seat.motor.aid
			PlayerMotor.step(body, mine, move, seat.yaw, 0.0, buttons)
			apart = maxf(apart, mine.pos.distance_to(seat.motor.pos))
			differs += int(mine.differs(seat.motor))
		check(apart == 0.0 and differs == 0 and seat.motor.mount == Beasts.TABLE[kind].mount, "riding the %s, client and server agree to the last figure (%.5f m apart)" % [kind, apart])
		body.queue_free()


func _leaves() -> void:
	_clear()
	_put(other, _open)
	var bear := _friend("bear", other)
	check(bear.friend == other.id, "Two has a bear")
	var wolf := _friend("spirit_wolf", seat)
	_put(other, _open + Vector3(2, 0, 0))
	room.drop(other)
	await _ticks(20)
	check(bear.friend < 0 and bear in room.animals and wolf.friend == seat.id and room.friends.bonds.size() == 1, "whose player leaves, it goes its own way, and nobody else's does")
	room._restart()
	check(room.friends.bonds.is_empty() and room.animals.all(func(a: Animal) -> bool: return a.friend < 0), "a new game begins without friends")


# --- helpers --------------------------------------------------------------------------------------------------------

func _on_send(s: Room.Seat, text: String) -> void:
	var m := Protocol.parse_server(text)
	if m.t == "s" and m.has("f"):
		latest[s.id] = m
	if m.t == "res":
		latest["code"] = m.code
	if m.t == "ev" and s == seat:
		for e: Array in m.e:
			heard.get_or_add(e[0], []).append(e)


func _act(s: Room.Seat, a: Animal, action: String) -> String:
	room.act(s, 1, str(a.id), action, "")
	return latest.code


func _clear() -> void:
	for s in room.seats:
		if s != null:
			room.friends.let_go(s.id)
			room._unseat(s)
			s.motor.mount = 0
	room.animals.clear()
	room.spells.clear()
	room.lances.clear()
	room.friends.reset()
	room.caller._until = room.tick + 100000
	room.blind.leave("")
	room.blind._until = room.tick + 100000
	_foes_away()


func _foes_away() -> void:
	for h in room.hostiles:
		h.queue_free()
	room.hostiles.clear()


func _add(kind: String, at: Vector3) -> Animal:
	_next += 1
	var area := [at.x, at.y, at.z, 0.0, 0.0]
	var a: Animal = Spirit.new(_next, kind, area, room.rng) if Spirit.KINDS.has(kind) else Animal.new(_next, kind, area, room.rng)
	a.pos = at
	a.home = at
	a.hunger = 0.0
	if a is Spirit:
		(a as Spirit).awake = kind == "owl"
	room.animals.append(a)
	return a


## One that has made up its mind, two metres away.
func _friend(kind: String, s: Room.Seat, at := Vector3.INF) -> Animal:
	var a := _add(kind, at if at != Vector3.INF else s.motor.pos + Vector3(2.4, 0, 0))
	if a.state == Animal.State.HIDDEN:
		a.state = Animal.State.LOOK
	a.trust[s.id] = 1.0
	var code := _act(s, a, "ride")
	if code != "" or a.friend != s.id:
		check(false, "%s becomes a friend (%s)" % [kind, code])
	return a


func _mounted(kind: String) -> Animal:
	_clear()
	_put(seat, _open)
	var a := _friend(kind, seat)
	if seat.motor.mount == 0:
		room.friends.bonds[seat.id].busy = 0.0
		_act(seat, a, "ride")
	seat.motor.facing = seat.yaw + PI
	await _ticks(1)
	return a


func _lance_stops(at: Vector3) -> bool:
	var lance := Room.Lance.new()
	lance.pos = at + Vector3(0.5, 1.2, 0)
	return room.friends.stops(lance)


func _foe(ahead: float) -> Hostile:
	_next += 1
	var h := Hostile.create(_next, "sentinel", room._ground(seat.motor.pos + _forward(seat.yaw) * ahead + Vector3.UP * 5.0, 12.0), 0.0)
	room.add_child(h)
	h.awake = true
	h.active = true
	h.target_id = seat.id
	h._enter(Hostile.State.AWAKE)
	room.hostiles.append(h)
	return h


func _become(s: Room.Seat, who: String) -> void:
	for i in Kit.PEOPLE.size():
		if Kit.PEOPLE[i].name == who:
			s.look = i
	s.motor.who = s.look


func _put(s: Room.Seat, at: Vector3, yaw := 0.0) -> void:
	s.motor = PlayerMotor.MotorState.new()
	s.motor.who = s.look
	s.motor.pos = at + Vector3.UP * 0.05
	s.yaw = yaw
	s.motor.facing = yaw + PI
	s.hp = s.full()
	s.downed_until = 0


func _ticks(n: int, move := Vector2.ZERO, buttons := 0) -> void:
	for i in n:
		if seat != null:
			_seq[seat.id] = _seq.get(seat.id, 0) + 1
			room.commands(seat, [[_seq[seat.id], move, seat.yaw, seat.pitch, buttons]], room.tick)
		await physics_frame


func _forward(yaw: float) -> Vector3:
	return Vector3.FORWARD.rotated(Vector3.UP, yaw)


func _forward2() -> Vector2:
	return Vector2(0, -1)


func _find_open() -> Vector3:
	var space := room.get_world_3d().direct_space_state
	for ring in range(1, 14):
		for k in 16:
			var at: Vector3 = room.world.landmarks.lake + _forward(k * TAU / 16.0) * ring * 6.0
			var ground := room._ground(at + Vector3.UP * 20.0, 60.0)
			var ok := ground != Vector3.INF
			for j in 12 if ok else 0:
				for reach: float in [6.0, 14.0, 22.0]:
					var g := room._ground(ground + _forward(j * TAU / 12.0) * reach + Vector3.UP * 5.0, 12.0)
					ok = ok and g != Vector3.INF and absf(g.y - ground.y) < 0.8
				ok = ok and space.intersect_ray(PhysicsRayQueryParameters3D.create(ground + Vector3.UP, ground + Vector3.UP + _forward(j * TAU / 12.0) * 22.0, Config.LAYER_WORLD)).is_empty()
			if ok:
				return ground
	return Vector3.INF
