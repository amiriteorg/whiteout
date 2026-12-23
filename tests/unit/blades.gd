extends SceneTree
## How it feels to strike and to shoot, as rules: what a hand may press early, how far a burst strays, what a blade meets and when, what a guard
## and a dive do. Both sides must agree on all of it.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/blades.gd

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
	seat = room.join("One", "", 0).seat
	other = room.join("Two", "", 1).seat
	room.send.connect(_on_send)
	await _ticks(5)
	_open = _find_open()
	_clear()
	room.animals.clear()
	room.caller._until = 1 << 40
	room.pace._next = 1 << 40
	_early()
	_burst()
	_sinks_back()
	await _sweeps()
	await _step_in()
	await _bash()
	await _sword()
	await _dive()
	await _far()
	await _agree()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


## A press just before the weapon is ready counts; one long before it doesn't.
func _early() -> void:
	var fired := func(id: int, second: int) -> int:
		var w := Weapon.WeaponState.new()
		w.carry([id, 0])
		var n := 0
		for i in 120:
			n += int(Weapon.step(w, Config.B_FIRE if i == 0 or i == second else 0, true))
		return n
	check(fired.call(1, 46) == 2, "a rifle shot asked for a moment too soon goes off when it can")
	check(fired.call(1, 20) == 1, "one asked for far too soon doesn't")
	check(fired.call(5, 20) == 2, "and so for a second swing")
	var w := Weapon.WeaponState.new()
	w.carry([0, 1])
	w.ammo[0] = 6
	Weapon.step(w, Config.B_RELOAD, true)
	for i in 10:
		Weapon.step(w, 0, true)
	check(w.reload > 0 and Weapon.step(w, Config.B_FIRE, true) and w.reload == 0 and w.ammo[0] == 5, "what is still loaded can be fired out of a reload")


## The first shot goes where it is pointed, a burst opens up and closes again, and both sides know where each shot goes.
func _burst() -> void:
	var a := Weapon.WeaponState.new()
	var b := Weapon.WeaponState.new()
	a.carry([0, 1])
	b.carry([0, 1])
	var strays: Array[float] = []
	var same := true
	for i in 140:
		var went := Weapon.step(a, Config.B_FIRE, true)
		var other_went := Weapon.step(b, Config.B_FIRE, true)
		same = same and went == other_went and a.stray == b.stray
		b.restore(JSON.parse_string(JSON.stringify(a.pack())))
		if went:
			strays.append(a.stray.length())
	var early := maxf(strays[0], strays[1])
	var late: float = strays.slice(8).max()
	check(same, "both sides send every shot of a burst the same way")
	check(strays[0] < 0.004 and late > 0.012 and late < 0.03, "the first goes straight, the tenth may not (%.4f, %.4f, %.4f)" % [strays[0], early, late])
	for i in 60:
		Weapon.step(a, 0, true)
	check(a.heat == 0, "and a second's rest steadies it")


func _sinks_back() -> void:
	var r := Recoil.new()
	var pitch := 0.0
	r.kick(0.04, 0.0)
	var top := 0.0
	var first := 0.0
	for i in 90:
		pitch += r.step(1.0 / 60.0, 0.0, pitch).y
		first = pitch if i == 0 else first
		top = maxf(top, pitch)
	check(first < top * 0.6 and top > 0.035, "a kick climbs over a few frames (%.3f, then %.3f)" % [first, top])
	check(pitch > 0.004 and pitch < 0.012, "and most of it sinks back (%.3f)" % pitch)
	pitch = 0.0
	r = Recoil.new()
	r.kick(0.04, 0.0)
	for i in 90:
		if i in [5, 6, 7, 8]:
			pitch -= 0.01  # somebody pulls it down themselves
		pitch += r.step(1.0 / 60.0, 0.0, pitch).y
	check(absf(pitch) < 0.012, "whoever pulled down against it isn't pushed below their mark (%.3f)" % pitch)


## A cut goes from one side to the other, the one after it comes back, and neither meets anybody twice.
func _sweeps() -> void:
	_become(seat, "Boden")
	_clear()
	var right := _foe("warden", 1.2, 1.3)
	var left := _foe("warden", 1.2, -1.3)
	var met := {}
	for i in 26:
		await _ticks(1, Vector2.ZERO, Config.B_FIRE if i == 0 else 0)
		for h: Hostile in [right, left]:
			if h.hp < h.full and not met.has(h):
				met[h] = i
	check(met.size() == 2 and met[right] < met[left], "the first cut comes from the right %s" % str(met.values()))
	check(met.size() == 2 and met[right] >= 8 and met[left] <= 13, "as the arm does")
	var once := right.full - right.hp
	check(once == Weapon.KINDS[5].damage, "and meets nobody twice")
	met.clear()
	var before := {right: right.hp, left: left.hp}
	for i in 26:
		await _ticks(1, Vector2.ZERO, Config.B_FIRE if i == 0 else 0)
		for h: Hostile in [right, left]:
			if h.hp < before[h] and not met.has(h):
				met[h] = i
	check(met.size() == 2 and met[left] < met[right], "the second goes back the other way %s" % str(met.values()))
	var over := -1
	var hp := right.hp + left.hp
	var ahead := _foe("warden", 1.9)
	for i in 44:
		await _ticks(1, Vector2.ZERO, Config.B_FIRE if i == 0 else 0)
		if ahead.hp < ahead.full and over < 0:
			over = i
	check(over >= 16 and over <= 20, "the third lands when the axe does, not before (%d)" % over)
	check(right.hp + left.hp == hp, "straight ahead only")


func _step_in() -> void:
	_become(seat, "Boden")
	_clear()
	_put(seat, room._ground(Vector3(8, 20, -240), 60.0))
	await _ticks(10)
	check(not seat.motor.on_ice, "on snow")
	var from := seat.motor.pos
	await _ticks(1, Vector2.ZERO, Config.B_FIRE)
	await _ticks(30)
	var stood := from.distance_to(seat.motor.pos)
	from = seat.motor.pos
	await _ticks(40)
	await _ticks(1, Vector2(0, -1), Config.B_FIRE)
	await _ticks(12, Vector2(0, -1), Config.B_FIRE)
	await _ticks(20)
	var stepped := from.distance_to(seat.motor.pos)
	check(stood < 0.1, "a blow from a stand stays where it is")
	check(stepped > 0.75 and stepped < 2.0, "one with the stick forward steps into it (%.2f m)" % stepped)


func _bash() -> void:
	_become(seat, "Boden")
	_clear()
	var h := _foe("sentinel", 1.6)
	h.awake = true
	h.hushed_until = 1 << 40
	await _ticks(20, Vector2.ZERO, Config.B_AIM)
	check(seat.weapon.blocking(), "the shield is up")
	await _ticks(1, Vector2.ZERO, Config.B_AIM | Config.B_FIRE)
	await _ticks(9, Vector2.ZERO, Config.B_AIM)
	check(h.hp < h.full and h.full - h.hp < 20 and h.state in [Hostile.State.STAGGER, Hostile.State.FLOORED], "a blow with it does little harm and takes their feet away (%d, %s)" % [h.full - h.hp, Hostile.State.keys()[h.state]])
	await _ticks(6, Vector2.ZERO, Config.B_AIM)
	check(seat.weapon.blocking(), "and it is up again before the arm is back")
	check(heard.has("swing") and heard.swing[-1][2] == Weapon.BASH, "everybody sees which blow it was")


func _sword() -> void:
	_become(seat, "Kira", 1)
	_clear()
	check(seat.weapon.kind().name == "Short sword", "Kira has a sword at the hip")
	var h := _foe("warden", 1.8)
	var swings := 0
	for i in 60:
		await _ticks(1, Vector2.ZERO, Config.B_FIRE)
		swings = heard.get("swing", []).size()
	check(h.hp < h.full, "it cuts")
	_clear()
	_put(seat, _open)
	await _ticks(60)
	var far := _foe("warden", 3.4)
	await _ticks(1, Vector2.ZERO, Config.B_FIRE)
	await _ticks(30)
	check(far.hp == far.full, "a cut doesn't reach three and a half metres")
	await _ticks(20, Vector2.ZERO, Config.B_AIM)
	await _ticks(1, Vector2.ZERO, Config.B_AIM | Config.B_FIRE)
	await _ticks(20)
	check(far.hp < far.full, "a thrust out of the guard does")
	# A bare blade turns what it meets in time and nothing else, and the next blow after that lands harder.
	_clear()
	_put(seat, _open)
	await _ticks(60)
	await _ticks(3, Vector2.ZERO, Config.B_AIM)
	seat.hp = 90
	check(room._hurt(seat, 40, _open + _forward(0) * 2.0) and seat.hp == 90, "raised just in time it turns a blow")
	check(seat.weapon.riposte > 0, "and opens them up")
	var near := _foe("warden", 1.8)
	await _ticks(1, Vector2.ZERO, Config.B_FIRE)
	await _ticks(14)
	check(near.full - near.hp == roundi(Weapon.KINDS[7].damage * Arms.RIPOSTE), "the answer lands harder (%d)" % (near.full - near.hp))
	_clear()
	await _ticks(60)
	await _ticks(40, Vector2.ZERO, Config.B_AIM)
	seat.hp = 90
	room._hurt(seat, 40, _open + _forward(0) * 2.0)
	check(seat.hp < 65, "held up it is no shield (%d left of 90)" % seat.hp)


func _dive() -> void:
	_become(seat, "Boden")
	_clear()
	var ring: Array[Hostile] = []
	for k in 3:
		ring.append(_foe("warden", 1.4 * cos(k * TAU / 3.0), 1.4 * sin(k * TAU / 3.0)))
	_put(seat, _open + Vector3.UP * 14.0)
	seat.pitch = -1.4
	heard.clear()
	await _ticks(3)
	await _ticks(1, Vector2.ZERO, Config.B_FIRE)
	check(seat.motor.plunge > 0 and seat.motor.vel.y < -20.0, "from high up a blow is a dive")
	var least := 999
	for i in 60:
		await _ticks(1)
		if seat.motor.grounded:
			break
	for h in ring:
		least = mini(least, h.full - h.hp)
	check(seat.motor.grounded and seat.motor.plunge == 0 and least > 0, "it meets everybody round where it lands (%d at least)" % least)
	check(heard.has("plunged") and seat.hp == seat.full(), "everybody sees it, and it costs the diver nothing")
	# Out of a glide as well, and a hop is no dive.
	_clear()
	_become(seat, "Boden")
	_put(seat, _open + Vector3.UP * 14.0)
	seat.motor.flying = true
	seat.motor.vel = _forward(0) * 13.0
	await _ticks(4)
	await _ticks(1, Vector2.ZERO, Config.B_FIRE)
	check(not seat.motor.flying and seat.motor.plunge > 0, "a glider can come down on them")
	await _ticks(60)
	_put(seat, _open)
	await _ticks(30)
	await _ticks(1, Vector2.ZERO, Config.B_JUMP)
	await _ticks(8, Vector2.ZERO, Config.B_JUMP)
	await _ticks(1, Vector2.ZERO, Config.B_FIRE)
	check(not seat.motor.grounded and seat.motor.plunge == 0, "a blow in a hop is just a blow")


## Whoever is drawn can be shot: a rifle reaches further than their sleep is watched over.
func _far() -> void:
	_become(seat, "Silva")
	_clear()
	_put(seat, _open + Vector3.UP * 60.0)
	var h := _foe("warden", 8.0)
	h.global_position = seat.motor.pos + _forward(0) * 101.0
	h.active = false
	h.history.clear()
	_aim(h)
	room.arms.fire(seat)
	check(h.hp < h.full, "a shot at one a hundred metres off counts, asleep or not")


## The same commands from the same snapshot lead to the same place, blade, dive and all.
func _agree() -> void:
	var body := PlayerMotor.make_body()
	room.add_child(body)
	var rng := RandomNumberGenerator.new()
	rng.seed = 4
	var apart := 0
	var dives := 0
	for who: int in [0, 2, 4]:
		var m := PlayerMotor.MotorState.new()
		m.who = who
		m.pos = _open + Vector3.UP * 12.0
		var w := Weapon.WeaponState.of(who)
		w.slot = 1 if who == 0 else 0
		var buttons := 0
		var yaw := 0.0
		for i in 900:
			await physics_frame
			if i % 7 == 0:
				buttons = [0, Config.B_FIRE, Config.B_AIM, Config.B_AIM | Config.B_FIRE, Config.B_JUMP, Config.B_JUMP | Config.B_FIRE, Config.B_WINGS, Config.B_FIRE][rng.randi() % 8]
				yaw = wrapf(yaw + rng.randf_range(-0.5, 0.5), -PI, PI)
			var move := Vector2(0, -1) if i % 50 < 30 else Vector2.ZERO
			var m2 := PlayerMotor.MotorState.unpack(JSON.parse_string(JSON.stringify(m.pack())))
			var w2 := Weapon.WeaponState.new()
			w2.restore(JSON.parse_string(JSON.stringify(w.pack())))
			PlayerMotor.step(body, m, move, yaw, -0.3, buttons)
			Weapon.use(w, body, m, yaw, -0.3, buttons, true)
			PlayerMotor.step(body, m2, move, yaw, -0.3, buttons)
			Weapon.use(w2, body, m2, yaw, -0.3, buttons, true)
			dives += int(m.plunge == 1)
			if m.pack() != m2.pack() or w.pack() != w2.pack():
				apart += 1
	check(apart == 0 and dives > 0, "what a snapshot carries is enough to go on from (%d dives, %d differences)" % [dives, apart])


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
