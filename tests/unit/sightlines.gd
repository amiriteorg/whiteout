extends SceneTree
## Shoulder views and shots in and around real buildings.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/sightlines.gd [-- --seed=77]

var room := Room.new()
var battle := Battle.new()
var rig := CameraRig.new()
var input := InputHub.new()
var space: PhysicsDirectSpaceState3D
var probe := PhysicsShapeQueryParameters3D.new()
var failures := {}
var frames := 0
var shots := [0, 0, 0, 0, 0]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(Args.parse().get("seed", 77))
	room.valley_seed = rng.seed
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	root.add_child(rig)
	root.add_child(input)
	root.add_child(battle)
	battle.fx = Fx.new()
	battle.creatures = Creatures.new()
	root.add_child(battle.fx)
	root.add_child(battle.creatures)
	await physics_frame
	var seat: Room.Seat = room.join("Eli", "", 1).seat
	await physics_frame
	space = room.get_world_3d().direct_space_state
	probe.collision_mask = Config.LAYER_WORLD
	var ball := SphereShape3D.new()
	ball.radius = 0.12
	probe.shape = ball
	var m := seat.motor
	for centre: Vector3 in [Vector3(95.5, 1.8, -10), Vector3(-16.5, 14, 117.5), room.world.landmarks.hamlet, room.world.landmarks.archive]:
		for i in 200:
			var floor_ := room._ground(centre + Vector3(rng.randf_range(-6, 6), 2.2, rng.randf_range(-5, 5)), 5.0)
			if floor_ == Vector3.INF:
				continue
			m.pos = floor_ + Vector3.UP * 0.03
			if seat.body.test_move(Transform3D(Basis.IDENTITY, m.pos), Vector3.ZERO, null, 0.001, true):
				continue
			m.vel = Vector3.ZERO
			m.mount = 0
			PlayerMotor.step(seat.body, m, Vector2.ZERO, 0, 0, 0)
			input.yaw = rng.randf_range(-PI, PI)
			input.pitch = rng.randf_range(-0.9, 0.75)
			input.left_shoulder = i % 2 == 0
			rig.snap()
			for mount in 3:
				m.mount = mount
				_fire(seat, i % 4 + 1)
				for j in 8:
					rig.follow(Config.DT, m.pos, input, m)
					_lens("follow", m.pos)
			m.mount = 0
			var other := m.pos + Vector3.FORWARD.rotated(Vector3.UP, rng.randf() * TAU) * 2.0
			for j in 20:
				rig.converse(Config.DT, m.pos, other)
				_lens("talk", m.pos)
			rig.follow(Config.DT, m.pos, input, m)
			_lens("return", m.pos)
	_back_up(seat.body)
	_transitions()
	_cliff()
	if frames < 10000 or shots.slice(1).min() < 15:
		_fail("insufficient coverage", m.pos)
	print("PASS " if failures.is_empty() else "FAIL ", "Lens checks ", frames, ", wall strikes by weapon ", shots.slice(1), ", failures ", failures)
	quit(0 if failures.is_empty() else 1)


func _fail(reason: String, at: Vector3) -> void:
	if not failures.has(reason):
		print(" FAIL ", reason, " at ", at, " camera ", rig.camera.position)
	failures[reason] = failures.get(reason, 0) + 1


func _lens(label: String, feet: Vector3) -> void:
	frames += 1
	probe.transform.origin = rig.camera.position
	if not space.intersect_ray(PhysicsRayQueryParameters3D.create(feet + Vector3.UP, rig.camera.position, Config.LAYER_WORLD)).is_empty():
		_fail(label + " behind scenery", feet)
	if not space.intersect_shape(probe, 1).is_empty():
		_fail(label + " intersects scenery", feet)


func _fire(seat: Room.Seat, id: int) -> void:
	var m := seat.motor
	var from := Aim.shoulder_point(space, m.pos, input.yaw, input.left_shoulder, m.mount)
	probe.transform.origin = from
	if not space.intersect_shape(probe, 1).is_empty():
		_fail("shot starts in scenery", m.pos)
	var ray := PhysicsRayQueryParameters3D.create(m.pos + Vector3.UP, from, Config.LAYER_WORLD)
	if not space.intersect_ray(ray).is_empty():
		_fail("shot starts through scenery", m.pos)
	var dir := Aim.direction(input.yaw, 0)
	var hit := _near_hit(from, dir, id)
	if hit.is_empty():
		return
	seat.yaw = input.yaw
	seat.pitch = 0
	seat.buttons = Config.B_LEFT_SHOULDER if input.left_shoulder else 0
	seat.weapon.take(id)
	seat.weapon.power = 1.0
	room.events.clear()
	room.arms.fire(seat)
	for step in 7:
		if room.arms.bolts.is_empty():
			break
		room.arms.step()
	room.arms.clear()
	var stopped := false
	for e: Array in room.events:
		if e[0] == "shot":
			stopped = e[5] == 1 and Vector3(e[2], e[3], e[4]).distance_to(hit.position) < 0.05
		elif e[0] == "bolt_end":
			stopped = e[2] == 1 and Vector3(e[3], e[4], e[5]).distance_to(hit.position) < 0.05
	if not stopped:
		_fail("missed wall with " + str(id), m.pos)
	shots[id] += 1
	if id != 1 and shots[id] <= 20:
		# The weapon animation has carried the tip into a nearby wall. The projectile cannot start there.
		battle.shoot(from, hit.position + dir * 0.1, dir, id, 1.0)
		var local: Dictionary = battle._mine.pop_back()
		if local.offset.length() >= from.distance_to(hit.position):
			_fail("muzzle beyond wall", m.pos)
		var remote := battle._bolt(Weapon.KINDS[id], from, local.vel, 1.0, false)
		for bolt: Dictionary in [local, remote]:
			for step in 7:
				if bolt.wait >= 0.0:
					break
				battle._fly(bolt, Config.DT)
			if bolt.node.position.distance_to(hit.position) > 0.06:
				_fail("projectile through wall" if bolt.mine else "remote through wall", m.pos)
			battle._drop(bolt)


## The underside of the cabin roof is shallow. Even 7 mm of arrow drop shifts impact almost 6 cm.
func _near_hit(from: Vector3, dir: Vector3, id: int) -> Dictionary:
	if id == 1:
		return space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + dir * 2.0, Config.LAYER_WORLD))
	var kind: Dictionary = Weapon.KINDS[id]
	var at := from
	for n in range(1, 8):
		var next: Vector3 = from + dir * kind.speed * n * Config.DT + Vector3.DOWN * kind.drop * Config.DT * Config.DT * (n * (n + 1) / 2.0)
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(at, next, Config.LAYER_WORLD))
		if not hit.is_empty():
			return hit if from.distance_to(hit.position) <= 2.0 else {}
		if next.distance_to(from) > 2.0:
			break
		at = next
	return {}


func _back_up(body: CharacterBody3D) -> void:
	var m := PlayerMotor.MotorState.new()
	m.pos = room._ground(Vector3(95.5, 3.9, -10)) + Vector3.UP * 0.02
	input.yaw = PI
	input.pitch = 0
	input.left_shoulder = false
	rig.snap()
	for i in 45:
		rig.follow(Config.DT, m.pos, input, m)
	var peak := 0.0
	for i in 90:
		var before := rig.camera.position
		PlayerMotor.step(body, m, Vector2.DOWN, input.yaw, 0, 0)
		rig.follow(Config.DT, m.pos, input, m)
		_lens("backing up", m.pos)
		peak = maxf(peak, before.distance_to(rig.camera.position))
	print("Backing up against the cabin wall %.3f m/frame" % peak)
	if peak > 0.3:
		_fail("backing up jumped", m.pos)


func _transitions() -> void:
	var m := PlayerMotor.MotorState.new()
	m.pos = Vector3(0, 110, 0)
	input.yaw = PI
	input.pitch = 0
	rig.snap()
	for i in 90:
		rig.follow(Config.DT, m.pos, input, m)
	var peak := 0.0
	for i in 240:
		var before := rig.camera.position
		if i < 60:
			rig.converse(Config.DT, m.pos, m.pos + Vector3.FORWARD * 2)
		else:
			m.mount = PlayerMotor.ELK if i >= 120 and i < 180 else 0
			rig.follow(Config.DT, m.pos, input, m)
		peak = maxf(peak, before.distance_to(rig.camera.position))
	print("Largest frame entering/leaving conversation or riding at 60 Hz %.3f m" % peak)
	if peak > 0.65:
		_fail("camera jump", m.pos)


func _cliff() -> void:
	var m := PlayerMotor.MotorState.new()
	for feet: Vector3 in [Vector3(-179.6523, 66.565796, -175.94409), Vector3(-154.03209, 54.6352, -189.6986)]:
		m.pos = feet
		rig.snap()
		input.pitch = -0.2
		for i in 48:
			input.yaw = TAU * i / 48.0
			rig.follow(Config.DT, m.pos, input, m)
			_lens("launch by cliff", m.pos)
