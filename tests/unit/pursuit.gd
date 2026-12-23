extends SceneTree
## Run at real trunks, walls and one another, including the last step of a landing or leap.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/pursuit.gd [-- --seed=77]

var rng := RandomNumberGenerator.new()
var room := Room.new()
var senses := Senses.new()
var seat: Room.Seat
var query := PhysicsShapeQueryParameters3D.new()
var ball := SphereShape3D.new()
var failures := {}
var runs := {}
var travelled := {}
var steps := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	rng.seed = int(Args.parse().get("seed", 77))
	room.valley_seed = rng.seed
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	await physics_frame
	seat = room.join("Silva", "", 3).seat
	await physics_frame
	senses.space = room.get_world_3d().direct_space_state
	senses.world = room.world
	query.collision_mask = Config.LAYER_WORLD
	query.shape = ball
	var trunks := room.world.root.get_node("ScatterColliders").find_children("*", "CollisionShape3D", true, false)
	for i in 320:
		var shape: CollisionShape3D = trunks[rng.randi() % trunks.size()]
		if not shape.shape is CylinderShape3D:
			continue
		var trunk: Vector3 = shape.global_position - Vector3.UP * shape.shape.height * 0.5
		var dir := Vector3.RIGHT.rotated(Vector3.UP, rng.randf() * TAU)
		var at := senses.ground(trunk - dir * 4.0, 1.5, 1.5)
		if at != Vector3.INF:
			_charge(at, trunk + dir * 4.0 + dir.cross(Vector3.UP) * rng.randf_range(-1, 1))
	for i in 80:
		var at := Vector3(95.5, 2.15, -10) + Vector3(rng.randf_range(-1.6, 1.6), 0, rng.randf_range(-1.6, 1.6))
		_charge(at, at + Vector3.RIGHT.rotated(Vector3.UP, i * TAU / 80.0) * 7.0)
	_meet()
	room.set_physics_process(false)
	await _fight()
	for kind: String in ["wolf", "elk", "owl"]:
		if runs.get(kind, 0) < 100 or travelled.get(kind, 0.0) < 200.0:
			_fail("insufficient progress " + kind, Vector3.ZERO, Vector3.ZERO)
	print("PASS" if failures.is_empty() else "FAIL", " runs ", runs, ", steps ", steps, ", metres ", travelled, ", failures ", failures)
	quit(0 if failures.is_empty() else 1)


func _fail(reason: String, from: Vector3, to: Vector3) -> void:
	if not failures.has(reason):
		print(" FAIL ", reason, " from ", from, " to ", to)
	failures[reason] = failures.get(reason, 0) + 1


func _animal(kind: String, from: Vector3, to: Vector3) -> Animal:
	var area := [from.x, from.y, from.z, 0.0]
	var a := Animal.new(901, kind, area, rng) if kind == "wolf" else Spirit.new(902, kind, area, rng)
	a.pos = from
	a.goal = to
	a.yaw = atan2(to.x - from.x, to.z - from.z)
	if kind == "owl":
		a.state = Animal.State.FLY
	return a


func _clear(pos: Vector3) -> bool:
	query.transform.origin = pos
	return senses.space.intersect_shape(query, 1).is_empty()


func _charge(at: Vector3, goal: Vector3) -> void:
	# The summoned helper moves in smaller steps than the wild wolves.
	var wolf := at
	ball.radius = 0.18
	var middle := Vector3.UP * 0.6
	if _clear(wolf + middle):
		var by := Hostile._flat(goal - at).normalized() * Spells.WOLF_SPEED * Config.DT
		for i in 45:
			var next := room.spells._walk(wolf, by, 1.1)
			if next == Vector3.INF:
				break
			if not _clear(next + middle) or senses.blocked(wolf + middle, next + middle):
				_fail("summoned wolf through scenery", wolf, next)
				break
			wolf = next
	for kind: String in ["wolf", "elk", "owl"]:
		var a := _animal(kind, at, goal)
		var chest: Vector3 = Vector3.UP * (0.35 + 0.35 * a.spec.size)
		ball.radius = {"wolf": 0.18, "elk": 0.37, "owl": 0.32}[kind]
		if not _clear(at + chest):
			continue
		runs[kind] = runs.get(kind, 0) + 1
		for i in 15:
			var before := a.pos
			if kind == "owl":
				if a.state != Animal.State.FLY:
					break
				(a as Spirit)._owl(senses)
			else:
				a._travel(senses, a.spec.run, false)
			steps += 1
			travelled[kind] = travelled.get(kind, 0.0) + a.pos.distance_to(before)
			if senses.blocked(before + chest, a.pos + chest) or not _clear(a.pos + chest):
				_fail(kind + " through scenery", before, a.pos)
				break
			if kind != "owl" and a.pos.distance_to(senses.ground(a.pos, 0.3, 0.5)) > 0.05:
				_fail(kind + " off ground", before, a.pos)
				break


func _meet() -> void:
	var centre := Vector3(95.5, 2.15, -10)
	for kind: String in ["wolf", "elk", "owl"]:
		var a := _animal(kind, centre - Vector3.RIGHT * 1.7, centre + Vector3.RIGHT * 2)
		var b := _animal(kind, centre + Vector3.RIGHT * 1.7, centre - Vector3.RIGHT * 2)
		b.id = 903
		senses.animals = [a, b]
		for i in 5:
			senses.index()
			for animal: Animal in senses.animals:
				var other := b if animal == a else a
				var before := animal.pos
				if kind == "owl":
					(animal as Spirit)._owl(senses)
				else:
					animal._travel(senses, animal.spec.run, false)
				# Check the whole segment in 3D. An owl can fly over a companion.
				var closest := Geometry3D.get_closest_point_to_segment(other.pos, before, animal.pos)
				if closest.distance_to(other.pos) < {"wolf": 0.4, "elk": 0.9, "owl": 0.8}[kind]:
					_fail(kind + " through another", a.pos, b.pos)
	senses.animals.clear()
	senses.index()


func _fight() -> void:
	var centre := Vector3(95.5, 2.16, -10)
	var a := Hostile.create(995, "sentinel", centre - Vector3.RIGHT * 1.5, PI * 0.5)
	var b := Hostile.create(996, "sentinel", centre + Vector3.RIGHT * 1.5, -PI * 0.5)
	room.add_child(a)
	room.add_child(b)
	await physics_frame
	var out: Array[Array] = []
	for h in [a, b]:
		h._enter(Hostile.State.LEAP, Hostile.LEAP_TIME)
		h.velocity = h._ahead() * Hostile.LEAP_SPEED
	for i in 24:
		await physics_frame
		a.tick({}, i, out)
		b.tick({}, i, out)
		if a.position.x > b.position.x or a.position.distance_to(b.position) < 0.85:
			_fail("sentinels through each other", a.position, b.position)
			break
	# A live animal at rest is solid to an attacker as well.
	var elk := _animal("elk", centre, centre)
	room.senses.space = senses.space
	room.senses.animals = [elk]
	room.senses.index()
	b.position = centre - Vector3.RIGHT * 1.8
	b.yaw = PI * 0.5
	b.velocity = b._ahead() * Hostile.LEAP_SPEED
	b._enter(Hostile.State.LEAP, Hostile.LEAP_TIME)
	room.hostiles.clear()
	room.hostiles.append(b)
	seat.motor.pos = centre + Vector3.RIGHT * 1.7
	a.position = centre + Vector3.RIGHT * 1.8
	for i in 15:
		await physics_frame
		room._step_hostiles()
		if b.position.x > centre.x - 0.75:
			_fail("sentinel through elk", b.position, centre)
			break
	room.senses.animals.clear()
	room.senses.index()
	# A second wolf also gets a body even though the helper is not part of the wildlife list.
	room.spells.helpers.append({"pos": centre, "kind": "wolf", "owner": seat.id})
	if room.spells._walk(centre + Vector3.RIGHT * 0.5, Vector3.LEFT * 0.15, 1.1) != Vector3.INF:
		_fail("wolf through helper", centre, centre)
	room.spells.clear()
	# Opposite sides of the thin cabin wall. Neither a pounce nor a wolf bite can land there.
	var near := Vector3(93.43, 2.16, -10.27)
	var far := Vector3(92.15, 2.16, -10.27)
	if not senses.blocked(near + Vector3.UP, far + Vector3.UP):
		_fail("missing cabin wall", near, far)
	a.position = near
	a.yaw = -PI * 0.5
	a.velocity = a._ahead() * Hostile.LEAP_SPEED
	a._enter(Hostile.State.LEAP, Hostile.LEAP_TIME)
	a._hit_in_leap = false
	out.clear()
	a.tick({seat.id: far}, 1, out)
	if not out.is_empty():
		_fail("leap through wall", near, far)
	a.active = true
	room.hostiles.clear()
	room.hostiles.append(a)
	seat.motor.pos = far
	var wolf := {"owner": seat.id, "pos": far, "busy": 0, "yaw": 0.0}
	var hp := a.hp
	room.spells._run_wolf(wolf)
	if a.hp != hp:
		_fail("bite through wall", near, far)
	# A friend's thunder pushes the enemy into cover. It leaves the player alone.
	b.position = centre + Vector3.RIGHT * 1.8
	a.position = near + Vector3.RIGHT * 0.3
	a.velocity = Vector3.ZERO
	var before := a.position
	seat.motor.pos = centre
	var friend: Room.Seat = room.join("Kira", "", 0).seat
	friend.motor.pos = near
	var hp_before := friend.hp
	room.spells.cast(seat, "thunder")
	for i in 30:
		await physics_frame
		a.tick({}, i, out)
		if a.position.x < 93.15 or a.position.y < 2.1:
			_fail("thunder through wall or floor", before, a.position)
			break
	if a.hp >= hp or a.position.x > before.x - 0.1:
		_fail("no thunder knockback", before, a.position)
	if friend.motor.vel != Vector3.ZERO or friend.hp != hp_before or friend.motor.pos != near:
		_fail("thunder hit a friend", near, friend.motor.pos)
	# The First hears past a sleeping Still One on the lake.
	var first := room.first.body
	var origin := first.position
	b.position = origin + Vector3.RIGHT * 3.0
	first._enter(Hostile.State.AWAKE)
	first.throw_cooldown = 10.0
	first.mind(origin + Vector3.RIGHT * 8.0, 100.0)
	for i in 120:
		await physics_frame
		first.tick({}, i, out)
		if first.position.distance_to(b.position) < Listener.GIRTH + Hostile.RADIUS - 0.025:
			_fail("First through sentinel", first.position, b.position)
			break
	if first.position.distance_to(origin) < 1.0:
		_fail("First did not approach", origin, first.position)
