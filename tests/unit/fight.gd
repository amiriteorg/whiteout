extends SceneTree
## Weapons, shields, spells, what the Still Ones do with their bodies, loose things, the lantern and the squall. One rule, one check.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/fight.gd

var failures := 0
var checks := 0
var room: Room
var seat: Room.Seat
var other: Room.Seat
var heard := {}
var _seq := {}
var _open := Vector3.ZERO
var _next := 900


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
	if room.case == null:
		print("FAIL no world or no case")
		quit(1)
		return
	seat = room.join("One", "", 0).seat
	other = room.join("Two", "", 1).seat
	room.send.connect(_on_send)
	await _ticks(5)
	_open = _find_open()
	_clear()
	room.animals.clear()
	_people()
	await _bow()
	await _crossbow()
	await _staff()
	await _axe()
	await _shield()
	await _spells()
	await _their_attacks()
	await _balance()
	await _loose()
	await _lantern()
	await _squall()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _people() -> void:
	var seen := {}
	for i in Kit.PEOPLE.size():
		var p: Dictionary = Kit.PEOPLE[i]
		seen[str(p.weapons) + str(p.spells)] = true
		check(ResourceLoader.exists("res://assets/models/characters/%s.glb" % p.model), "%s has a body" % p.name)
		for s: String in p.spells:
			check(Kit.SPELLS.has(s), "%s can cast %s" % [p.name, s])
	check(seen.size() == Kit.PEOPLE.size(), "no two people carry and cast the same")
	for w in Weapon.KINDS.size():
		check(Kit.PEOPLE.any(func(p: Dictionary) -> bool: return w in p.weapons), "somebody starts with the %s" % Weapon.KINDS[w].name.to_lower())


func _bow() -> void:
	_become(seat, "Kira")
	var h := _foe("sentinel", 12.0)
	_aim(h)
	await _ticks(1, Vector2.ZERO, Config.B_FIRE)
	await _ticks(1)
	await _ticks(40)
	var tap := h.full - h.hp
	h.hp = h.full
	_aim(h)
	await _ticks(41, Vector2.ZERO, Config.B_FIRE)
	check(h.hp == h.full, "an arrow stays on the string until you let go")
	await _ticks(1)
	check(room.arms.bolts.size() == 1 and h.hp == h.full, "and then takes time to get there")
	await _ticks(40)
	var drawn := h.full - h.hp
	check(tap > 0 and drawn > tap * 2, "a full draw hurts far more than a tap (%d, %d)" % [drawn, tap])
	check(heard.has("loose") and heard.has("bolt_end"), "everybody sees it fly and stop")
	# It falls: aimed level at something far off it lands low.
	_clear()
	_put(seat, _open)
	seat.pitch = 0.0
	seat.weapon.power = 1.0
	heard.clear()
	await _ticks(41, Vector2.ZERO, Config.B_FIRE)
	await _ticks(1)
	var bolt: Arms.Bolt = room.arms.bolts[0]
	var start := bolt.vel.y
	await _ticks(12)
	check(bolt.vel.y < start - 1.5, "and it drops on the way")


func _crossbow() -> void:
	_become(seat, "Boden", 1)
	_clear()
	var near := _foe("sentinel", 8.0)
	var far := _foe("sentinel", 11.0)
	far.state = Hostile.State.DOWN  # stays put; brought back below
	far.state = Hostile.State.STILL
	_aim(near)
	await _ticks(1, Vector2.ZERO, Config.B_FIRE)
	await _ticks(14)
	check(near.hp < near.full and far.hp < far.full, "a bolt goes through one and into the next")
	check(seat.stats.shots == 1 and seat.stats.hits == 1, "one shot counts as one hit (%d of %d)" % [seat.stats.hits, seat.stats.shots])
	await _ticks(10)
	check(seat.weapon.reload > 0, "and then has to be spanned")


func _staff() -> void:
	_become(seat, "Eli")
	_clear()
	var a := _foe("sentinel", 10.0)
	var b := _foe("sentinel", 10.0, 1.8)
	_aim(a)
	await _ticks(53, Vector2.ZERO, Config.B_FIRE)
	await _ticks(1)
	await _ticks(45)
	check(a.hp < a.full and b.hp < b.full, "a charged orb bursts over everything near")
	check(a.chill > 0 and b.chill > 0, "and slows it")
	check(a.hp + 5 < b.hp, "most at its middle")
	check(seat.stats.shots == 1 and seat.stats.hits == 1, "and is one hit (%d of %d)" % [seat.stats.hits, seat.stats.shots])


func _axe() -> void:
	_become(seat, "Boden")
	_clear()
	var h := _foe("warden", 1.9)
	var losses: Array[int] = []
	for k in 3:
		var before := h.hp
		await _ticks(3, Vector2.ZERO, Config.B_FIRE)
		await _ticks(34)
		losses.append(before - h.hp)
	check(losses[0] > 0 and losses[1] == losses[0] and losses[2] > losses[1], "three swings, the last the heaviest %s" % str(losses))
	h.hp = h.full
	h.chill = 300
	await _ticks(70)
	h.chill = 300
	await _ticks(3, Vector2.ZERO, Config.B_FIRE)
	await _ticks(20)
	check(h.full - h.hp > losses[0], "frost makes them brittle")
	_clear()
	var behind := _foe("sentinel", -1.9)
	await _ticks(60)
	behind.state = Hostile.State.STILL
	behind.hp = behind.full
	await _ticks(3, Vector2.ZERO, Config.B_FIRE)
	await _ticks(20)
	check(behind.hp == behind.full, "it cuts what is in front of you only")
	_become(seat, "Freya")
	_clear()
	var rung := _foe("warden", 1.9)
	await _ticks(3, Vector2.ZERO, Config.B_FIRE)
	await _ticks(34)
	var mace: int = rung.full - rung.hp
	check(mace > 0 and mace < losses[0], "a bell mace hits with its own weight, not the axe's (%d against %d)" % [mace, losses[0]])


func _shield() -> void:
	_become(seat, "Boden")
	_clear()
	_put(seat, _open)
	var ahead := _open + _forward(0) * 3.0
	await _ticks(40)
	await _ticks(30, Vector2.ZERO, Config.B_AIM)
	seat.hp = 130
	room._hurt(seat, 40, ahead)
	var blocked := 130 - seat.hp
	check(blocked > 0 and blocked < 10, "a raised shield takes most of a blow (%d of 40)" % blocked)
	check(seat.motor.breath < PlayerMotor.BREATH_MAX, "and holding it costs breath")
	seat.hp = 130
	room._hurt(seat, 40, _open - _forward(0) * 3.0)
	check(seat.hp == 90, "it does nothing for your back")
	await _ticks(40)
	await _ticks(3, Vector2.ZERO, Config.B_AIM)
	seat.hp = 130
	heard.clear()
	check(room._hurt(seat, 40, ahead) and seat.hp == 130, "raised just in time it turns the blow aside")
	# And a lance goes back where it came from.
	var warden := _foe("warden", 16.0)
	await _ticks(40)
	var lance := Room.Lance.new()
	room._next_id += 1
	lance.id = room._next_id
	lance.pos = seat.motor.pos + _forward(0) * 5.0 + Vector3.UP
	lance.vel = -_forward(0) * Hostile.LANCE_SPEED
	lance.damage = 30
	room.lances.append(lance)
	seat.hp = 130
	warden.hp = warden.full
	await _ticks(60, Vector2.ZERO, Config.B_AIM)
	check(seat.hp == 130 and warden.hp < warden.full, "a lance caught in time flies back")


func _spells() -> void:
	# Frostline
	_become(seat, "Kira")
	_clear()
	var h := _foe("sentinel", 3.0)
	await _ticks(1, Vector2(0, -1), Config.B_SPELL_A)
	await _ticks(20, Vector2(0, -1))
	check(h.hp < h.full and h.chill > 0, "Frostline cuts and freezes what you dash through")
	# The Long Look: watched without being watched
	_become(seat, "Eli")
	_clear()
	h = _foe("sentinel", 9.0)
	h.awake = false
	h.state = Hostile.State.STALK
	h.target_id = seat.id
	await _ticks(1, Vector2.ZERO, Config.B_SPELL_A)
	seat.yaw = PI
	await _ticks(30)
	var there := h.global_position
	await _ticks(60)
	check(room.spells.lenses.size() == 1 and h.global_position.distance_to(there) < 0.05, "a lens watches while you look away")
	await _ticks(Spells.LENS_TIME)
	check(room.spells.lenses.is_empty(), "for a while")
	# Echo Double
	seat.yaw = 0.0
	_clear()
	_become(seat, "Eli")
	h = _foe("sentinel", 9.0)
	h.wake()
	h.target_id = seat.id
	await _ticks(1, Vector2.ZERO, Config.B_SPELL_B)
	await _ticks(20)
	check(h.target_id >= Spells.DECOY, "they go after your double")
	# Thunderhead
	_become(seat, "Boden")
	_clear()
	h = _foe("sentinel", 3.0)
	await _ticks(1, Vector2.ZERO, Config.B_SPELL_B)
	await _ticks(3)
	check(h.hp < h.full and h.state == Hostile.State.FLOORED, "Thunderhead throws them down")
	check(seat.stats.shots == 0 and seat.stats.hits == 0, "a spell is neither a shot nor a hit")
	# Wolf Call
	_become(seat, "Silva")
	_clear()
	h = _foe("sentinel", 9.0)
	h.wake()
	h.target_id = seat.id
	await _ticks(1, Vector2.ZERO, Config.B_SPELL_A)
	for i in 240:
		await _ticks(1)
		seat.hp = 100
	check(h.hp < h.full, "the wolf goes for what comes for you")
	await _ticks(Spells.WOLF_TIME)
	check(room.spells.helpers.is_empty(), "and goes home")
	# Updraft
	_clear()
	_become(seat, "Silva")
	await _ticks(1, Vector2.ZERO, Config.B_SPELL_B)
	await _ticks(2)
	check(room.spells.columns.size() == 1, "air rises where you ask it to")
	# Hearth: it mends whoever stands by it, soon after a blow, and nobody further off
	_clear()
	_become(seat, "Freya")
	seat.hp = 40
	seat.hurt_at = room.tick + 10000
	await _ticks(1, Vector2.ZERO, Config.B_SPELL_A)
	await _ticks(Spells.HEARTH_EVERY * 20)
	check(room.spells.hearths.size() == 1 and seat.hp >= 59 and seat.hp <= 61, "Hearth mends whoever stands by it (%d)" % seat.hp)
	seat.motor.pos += Vector3(0, 0, Spells.HEARTH_RADIUS + 3.0)
	var cold_hp := seat.hp
	await _ticks(Spells.HEARTH_EVERY * 4)
	check(seat.hp == cold_hp, "and nobody who walks away")
	await _ticks(Spells.HEARTH_TIME)
	check(room.spells.hearths.is_empty(), "it burns down")
	# Clear Bell
	_become(seat, "Freya")
	_clear()
	h = _foe("sentinel", 6.0)
	h.wake()
	h.target_id = seat.id
	h._enter(Hostile.State.AWAKE)
	var far_off := _foe("sentinel", 22.0)
	far_off.wake()
	far_off._enter(Hostile.State.AWAKE)
	await _ticks(1, Vector2.ZERO, Config.B_SPELL_B)
	await _ticks(2)
	check(h.state == Hostile.State.STAGGER and far_off.state != Hostile.State.STAGGER, "Clear Bell stops what is near and nothing else")
	_become(seat, "Silva")
	_clear()
	await _ticks(1, Vector2.ZERO, Config.B_SPELL_B)
	await _ticks(2)
	# Breath pays for it all
	seat.motor.breath = 3.0
	seat.motor.cast = 0
	await _ticks(1, Vector2.ZERO, Config.B_SPELL_B)
	await _ticks(2)
	check(room.spells.columns.size() == 1, "but not without breath")


func _their_attacks() -> void:
	_become(seat, "Kira")
	# A leap: announced, straight, and gone past if you step aside.
	for aside: bool in [false, true]:
		_clear()
		_put(seat, _open)
		var h := _foe("sentinel", 5.5)
		h.wake()
		h.target_id = seat.id
		h._lunge_cooldown = 0.0
		h._enter(Hostile.State.CROUCH, Hostile.CROUCH_TIME)
		seat.hp = 90
		await _ticks(int(Hostile.CROUCH_TIME * 60) - 10)
		var untouched := seat.hp == 90
		await _ticks(32, Vector2(1, 0) if aside else Vector2.ZERO, Config.B_DASH if aside else 0)
		if aside:
			check(seat.hp == 90, "step aside and a leap goes past")
		else:
			check(untouched and seat.hp < 90, "a leap is announced, and then it hurts")
	# A fan of lances
	_clear()
	_put(seat, _open)
	var w := _foe("warden", 14.0)
	w.target_id = seat.id
	w._enter(Hostile.State.FAN, Hostile.FAN_TIME)
	await _ticks(int((Hostile.FAN_TIME - Hostile.FAN_RELEASE) * 60) + 2)
	check(room.lances.size() == 3, "a warden throws three at once")
	# A ring along the ground: jump it.
	for jump: bool in [false, true]:
		_clear()
		_put(seat, _open)
		seat.hp = 90
		w = _foe("warden", 5.0)
		w._called = true
		w._enter(Hostile.State.SLAM, Hostile.SLAM_RELEASE + 0.05)
		for i in 60:
			var close := false
			for ring: Dictionary in room.rings:
				close = close or absf(ring.r - 5.0) < 1.6
			await _ticks(1, Vector2.ZERO, Config.B_JUMP if jump and close else 0)
		check((seat.hp == 90) == jump, "a ring of frost %s" % ("passes under a jump" if jump else "throws whoever stands on the ground"))
	_clear()
	_put(seat, _open)
	seat.hp = 90
	w = _foe("warden", 5.0)
	w._called = true
	var wall := StaticBody3D.new()
	wall.collision_layer = Config.LAYER_WORLD
	var slab := CollisionShape3D.new()
	slab.shape = BoxShape3D.new()
	slab.shape.size = Vector3(8, 6, 1)
	wall.add_child(slab)
	room.add_child(wall)
	room.rings.append({"pos": seat.motor.pos + Vector3(0, 0, -9), "r": 0.6, "hit": {}, "damage": 26})
	wall.global_position = seat.motor.pos + Vector3(0, 0, -5.2)
	w.damage(9999, -1)
	await _ticks(80)
	check(seat.hp == 90, "and breaks on a wall")
	wall.free()
	# The horn
	_clear()
	w = _foe("warden", 12.0)
	var sleeper := _foe("sentinel", 20.0, 6.0)
	w.target_id = seat.id
	w._enter(Hostile.State.HORN, Hostile.HORN_TIME)
	await _ticks(int(Hostile.HORN_TIME * 60))
	check(sleeper.awake, "a horn wakes the ones that stand about")
	# Leading a throw
	_clear()
	w = _foe("warden", 20.0)
	w.target_id = seat.id
	w._drift = Vector3(6, 0, 0)
	var out: Array[Array] = []
	w._cast_lance(seat.motor.pos, 0.0, 1.0, out)
	check(out[0][2].x > 2.0, "they throw at where you are going to be")


func _balance() -> void:
	_clear()
	_put(seat, _open)
	var h := _foe("sentinel", 8.0)
	h.wake()
	h._enter(Hostile.State.WINDUP, Hostile.WINDUP_TIME)
	room.arms.strike(h, seat.id, 5, false, Vector3.ZERO, 70.0, h.global_position)
	check(h.state == Hostile.State.STAGGER, "a heavy hit breaks an attack")
	h.hp = h.full
	h._enter(Hostile.State.AWAKE)
	h._steady = 0.0
	h._poise = 0.0
	room.arms.strike(h, seat.id, 5, false, Vector3.ZERO, 200.0, h.global_position)
	check(h.state == Hostile.State.FLOORED, "a heavier one floors it")
	var alone := Hostile.create(1, "warden", Vector3.ZERO, 0)
	alone.suit(1)
	var four := Hostile.create(1, "warden", Vector3.ZERO, 0)
	four.suit(4)
	check(alone.full < four.full and alone.might < four.might, "alone they are easier than for four")
	alone.free()
	four.free()


func _loose() -> void:
	_clear()
	check(room.loose.bodies.size() > 0, "there are barrels and crates about")
	var body: RigidBody3D = room.loose.bodies[0]
	body.global_transform = Transform3D(Basis.IDENTITY, _open + _forward(0) * 2.0 + Vector3.UP * 0.7)
	body.linear_velocity = Vector3.ZERO
	body.sleeping = false
	_put(seat, _open)
	await _ticks(60)
	var before := body.global_position
	await _ticks(50, Vector2(0, -1))
	check(body.global_position.distance_to(before) > 0.8, "you can push one along (%.1f m)" % body.global_position.distance_to(before))
	var h := _foe("sentinel", 9.0)
	h.hp = h.full
	body.global_position = h.global_position - _forward(0) * 2.5 + Vector3.UP * 0.9
	body.linear_velocity = _forward(0) * 11.0
	await _ticks(30)
	check(h.hp < h.full, "one thrown hard hurts whoever it hits")
	check(JSON.parse_string(room.welcome(other)).loose.size() > 0, "someone who joins now finds it where it lies")
	room.loose.reset()


func _lantern() -> void:
	_become(seat, "Kira")
	_clear()
	_put(seat, _open)
	await _ticks(3)
	check(not room.lit(seat), "nobody carries a light by day")
	await _ticks(1, Vector2.ZERO, Config.B_LANTERN)
	await _ticks(2)
	check(room.lit(seat), "unless they want to")
	await _ticks(Config.SNAPSHOT_EVERY)  # until the next picture of the world has gone out
	check(int(_mine()[9]) >> 18 & 1 == 1, "and everybody sees it")
	await _ticks(1, Vector2.ZERO, Config.B_LANTERN)
	await _ticks(2)
	check(not room.lit(seat), "the same button puts it out")
	Hostile.shows[seat.id] = 1.5
	var h := _foe("sentinel", 34.0)
	h._look_for({seat.id: seat.motor.pos})
	check(h.target_id == seat.id, "a lantern in the dark is seen from far off")
	h.target_id = -1
	Hostile.shows[seat.id] = 0.6
	h._look_for({seat.id: seat.motor.pos})
	check(h.target_id == -1, "without one they come much closer before they know")


func _squall() -> void:
	_clear()
	_put(seat, _open)
	var h := _foe("sentinel", 40.0)
	h.active = true
	h.state = Hostile.State.STALK
	var eyes: Array[Room.Seat] = [seat]
	check(room._is_observed(h, eyes), "on a clear day you hold one still from forty metres")
	var way := Vector2(1, 0)
	var here := Vector2(_open.x, _open.z).dot(way)
	room.squall = [1.0, 0.0, room.tick - int((here - Room.SQUALL_START + 200.0) / Room.SQUALL_SPEED * 60.0)]
	check(room.in_squall(_open), "a squall reaches you")
	check(not room._is_observed(h, eyes), "and in it nothing far off is held by your eyes")
	h.global_position = seat.motor.pos + _forward(0) * 10.0
	check(room._is_observed(h, eyes), "though what is near still is")
	check(JSON.parse_string(room.welcome(other)).squall.size() == 3, "someone who joins now is in it too")
	room.squall = [1.0, 0.0, room.tick - 200 * 60]
	await _ticks(8)
	check(room.squall.is_empty(), "it passes")


# Helpers

func _mine() -> Array:
	for row: Array in _last.get("p", []):
		if int(row[0]) == seat.id:
			return row
	return []


var _last := {}


func _on_send(s: Room.Seat, text: String) -> void:
	var m := Protocol.parse_server(text)
	if s != seat:
		return
	if m.t == "ev":
		for e: Array in m.e:
			heard.get_or_add(e[0], []).append(e)
	elif m.has("p") and m.has("k"):
		_last = m


func _ticks(n: int, move := Vector2.ZERO, buttons := 0) -> void:
	for i in n:
		for who: Room.Seat in [seat, other]:
			if who == null:
				continue
			_seq[who.id] = _seq.get(who.id, 0) + 1
			room.commands(who, [[_seq[who.id], move if who == seat else Vector2.ZERO, who.yaw, who.pitch, buttons if who == seat else 0]], room.tick)
		await physics_frame


func _become(s: Room.Seat, who: String, slot := 0) -> void:
	for i in Kit.PEOPLE.size():
		if Kit.PEOPLE[i].name == who:
			s.look = i
	s.weapon = Weapon.WeaponState.of(s.look)
	s.weapon.slot = slot
	s.stats.shots = 0
	s.stats.hits = 0
	_put(s, _open)


func _put(s: Room.Seat, at: Vector3) -> void:
	s.motor = PlayerMotor.MotorState.new()
	s.motor.who = s.look
	s.motor.pos = at
	s.motor.breath = PlayerMotor.BREATH_MAX
	s.hp = s.full()
	s.downed_until = 0
	s.yaw = 0.0
	s.pitch = 0.0
	if s == seat and other != null:
		other.motor.pos = at + Vector3(0, 0, 45)


func _forward(yaw: float) -> Vector3:
	return Vector3.FORWARD.rotated(Vector3.UP, yaw)


func _foe(kind: String, ahead: float, aside := 0.0) -> Hostile:
	_next += 1
	var at := room._ground(_open + _forward(0) * ahead + Vector3(aside, 6, 0))
	var h := Hostile.create(_next, kind, at, PI)
	h.home = at
	h.active = true
	h._called = true
	room.add_child(h)
	room.hostiles.append(h)
	return h


func _clear() -> void:
	for h in room.hostiles:
		h.queue_free()
	room.hostiles.clear()
	room.lances.clear()
	room.rings.clear()
	room.arms.clear()
	room.spells.clear()


func _aim(h: Hostile) -> void:
	var space := room.get_world_3d().direct_space_state
	var from := Aim.shoulder_point(space, seat.motor.pos, 0.0, false)
	var to: Vector3 = h.global_position + Vector3.UP * h.spec.height * 0.55 - from
	seat.yaw = atan2(-to.x, -to.z)
	from = Aim.shoulder_point(space, seat.motor.pos, seat.yaw, false)
	to = h.global_position + Vector3.UP * h.spec.height * 0.55 - from
	seat.yaw = atan2(-to.x, -to.z)
	seat.pitch = asin(to.normalized().y)


## Somewhere level, with nothing on it.
func _find_open() -> Vector3:
	var space := room.get_world_3d().direct_space_state
	for ring in 24:
		for k in 16:
			var at: Vector3 = room.world.landmarks.lake + Vector3(ring * 6.0, 0, 0).rotated(Vector3.UP, k * TAU / 16.0)
			var base := room._ground(at + Vector3.UP * 30.0)
			if base == Vector3.INF:
				continue
			var fine := true
			for j in 12:
				for far: float in [4.0, 12.0, 22.0]:
					var out := base + Vector3(far, 0, 0).rotated(Vector3.UP, j * TAU / 12.0)
					var g := room._ground(out + Vector3.UP * 12.0)
					if g == Vector3.INF or absf(g.y - base.y) > 0.35:
						fine = false
						break
				if not fine:
					break
				if not space.intersect_ray(PhysicsRayQueryParameters3D.create(base + Vector3.UP, base + Vector3.UP + Vector3(22, 0, 0).rotated(Vector3.UP, j * TAU / 12.0), Config.LAYER_WORLD)).is_empty():
					fine = false
					break
			if fine:
				return base
	return room.world.landmarks.lake
