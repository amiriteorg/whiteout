extends SceneTree
## Start on the clear side of a real valley surface, drive into it, and check every physics step.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/impact.gd [-- --seed=77 --runs=100]

const TARGETS := ["ScatterColliders", "cabin", "lodge", "cliffs", "trestle", "falls", "floes", "ice_arch", "relay_mast", "observatory"]
const MODES := ["dive", "air dash", "owl", "dash", "slide", "windrun", "elk", "Caller", "First", "launch"]
var room := Room.new()
var seat: Room.Seat
var rng := RandomNumberGenerator.new()
var space: PhysicsDirectSpaceState3D
var core := PhysicsShapeQueryParameters3D.new()
var clearance := PhysicsShapeQueryParameters3D.new()
var failures := {}
var ticks := 0
var landed := 0
var counts := {}
var contacts := {}
var peaks := {}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := Args.parse()
	rng.seed = int(args.get("seed", 77))
	room.valley_seed = rng.seed
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	await physics_frame
	seat = room.join("Eli", "", 1).seat
	await physics_frame
	space = room.get_world_3d().direct_space_state
	var capsule := CapsuleShape3D.new()
	capsule.radius = Config.CAPSULE_RADIUS - 0.025
	capsule.height = Config.CAPSULE_HEIGHT - 0.05
	core.shape = capsule
	core.collision_mask = Config.LAYER_WORLD
	var near := CapsuleShape3D.new()
	near.radius = Config.CAPSULE_RADIUS + 0.04
	near.height = Config.CAPSULE_HEIGHT + 0.08
	clearance.shape = near
	clearance.collision_mask = Config.LAYER_WORLD
	# Thin faces that the owl crossed in a single tick at full speed.
	_drive(Vector3(44.49168, 30.73252, -156.7811), Vector3(-0.552472, -0.606142, 0.572159), "owl", "ice_arch")
	_drive(Vector3(-72.28828, 40.91579, -154.8378), Vector3(0.661209, -0.260182, 0.703639), "owl", "relay_mast")
	# After slowing under an overhang, the owl passed through a cliff face in just seven centimetres.
	var edge := Vector3(193.8904, 24.997, 45.2636)
	var glide := PlayerMotor.MotorState.new()
	glide.pos = edge
	glide.vel = Vector3(0.018, -0.0658, -0.017) / Config.DT
	PlayerMotor._move(seat.body, glide, false)
	_safe(edge, glide.pos, "short step against cliff")
	# The new observatory wall brushes the outside of an owl's capsule before the dive starts.
	edge = Vector3(75.05892, 55.273273, -143.23743)
	glide = PlayerMotor.MotorState.new()
	glide.pos = edge
	glide.vel = Vector3(23.68057, -29.61456, -2.512207)
	PlayerMotor._move(seat.body, glide, false)
	_safe(edge, glide.pos, "grazing the observatory")
	if glide.pos.y > edge.y - 0.3:
		_fail("lost the dive along a wall", edge, glide.pos)
	var runs := int(args.get("runs", 100))
	for label: String in TARGETS:
		var shapes := room.world.root.get_node(label).find_children("*", "CollisionShape3D", true, false)
		var done := 0
		for attempt in runs * 30:
			if done == runs:
				break
			var shape: CollisionShape3D = shapes[rng.randi() % shapes.size()]
			if label == "ScatterColliders" and not shape.shape is CylinderShape3D:
				continue
			var target := _target(shape)
			var mode: String = MODES[attempt % MODES.size()]
			var dir := Vector3.FORWARD.rotated(Vector3.UP, rng.randf() * TAU)
			var start := target - dir * rng.randf_range(1.0, 4.5)
			# Some cliff triangles are buried up to seven metres below the terrain.
			# Approach those from the actual surface, never from inside the mountain.
			if label == "cliffs":
				start = room._ground(start + Vector3.UP * 100.0, 180.0)
				if start == Vector3.INF:
					continue
			if mode in ["dive", "air dash", "owl"]:
				start.y += rng.randf_range(0.5, 5.0)
				dir = (target - start).normalized()
				start.y -= 0.8
			else:
				start = room._ground(start + Vector3.UP * 1.8, 8.0) + Vector3.UP * 0.02
			if not start.is_finite():
				continue
			var ground := _terrain(start)
			if ground > start.y:
				start.y = ground + 0.05
				if mode in ["dive", "air dash", "owl"]:
					dir = (target - start - Vector3.UP * 0.8).normalized()
			if not _fits(start):
				continue
			_drive(start, dir, mode, label)
			done += 1
			if done % 10 == 0:
				_land(shape, label)
		counts[label] = done
		if done < runs or contacts.get(label, 0) == 0:
			_fail("coverage " + label, Vector3.ZERO, Vector3.ZERO)
	for mode: String in MODES:
		if not peaks.has(mode):
			_fail("missing " + mode, Vector3.ZERO, Vector3.ZERO)
	if landed < 5:
		_fail("too few landings", Vector3.ZERO, Vector3.ZERO)
	print("Runs ", counts, " contacts ", contacts, " peak m/s ", peaks)
	print("PASS" if failures.is_empty() else "FAIL", " ", ticks, " ticks, ", landed, " landings, failures ", failures)
	quit(0 if failures.is_empty() else 1)


func _target(shape: CollisionShape3D) -> Vector3:
	if shape.shape is ConcavePolygonShape3D:
		var vertices := (shape.shape as ConcavePolygonShape3D).get_faces()
		var i := 3 * rng.randi_range(0, vertices.size() / 3 - 1)
		return shape.global_transform * ((vertices[i] + vertices[i + 1] + vertices[i + 2]) / 3.0)
	return shape.global_transform * shape.shape.get_debug_mesh().get_aabb().get_center()


## Some models extend underground. A ray from below the terrain won't find it.
func _terrain(at: Vector3) -> float:
	var query := PhysicsRayQueryParameters3D.create(Vector3(at.x, 150, at.z), at, Config.LAYER_WORLD)
	var skip: Array[RID] = []
	while true:
		var hit := space.intersect_ray(query)
		if hit.is_empty():
			return -INF
		if room.world.root.get_node("terrain").is_ancestor_of(hit.collider):
			return hit.position.y
		skip.append(hit.rid)
		query.exclude = skip
	return -INF


func _fits(at: Vector3) -> bool:
	core.transform.origin = at + Vector3.UP * 0.8
	return space.intersect_shape(core, 1).is_empty() and not seat.body.test_move(Transform3D(Basis.IDENTITY, at), Vector3.ZERO, null, 0.001, true)


func _fail(reason: String, from: Vector3, to: Vector3) -> void:
	if not failures.has(reason):
		print(" FAIL ", reason, " from ", var_to_str(from), " to ", var_to_str(to))
	failures[reason] = failures.get(reason, 0) + 1


func _drive(start: Vector3, dir: Vector3, mode: String, label: String) -> void:
	var m := PlayerMotor.MotorState.new()
	seat.motor = m
	m.pos = start
	m.who = 1
	var yaw := atan2(-dir.x, -dir.z)
	var pitch := asin(dir.y) - 0.12
	m.facing = yaw + PI
	m.grounded = true
	var buttons := Config.B_SPRINT
	match mode:
		"dive", "air dash", "owl":
			m.flying = true
			m.grounded = false
			if mode == "owl":
				m.mount = PlayerMotor.OWL
				m.vel = dir * PlayerMotor.OWL_MAX
			else:
				m.vel = dir * PlayerMotor.FLY_MAX - Vector3.UP * PlayerMotor._sink(m)
				if mode == "air dash":
					buttons |= Config.B_DASH
		"dash":
			buttons |= Config.B_DASH
		"slide":
			m.vel = dir * PlayerMotor.SLIDE_MAX
			m.sliding = true
		"windrun":
			m.vel = dir * PlayerMotor.WINDRUN
			m.windrun = true
		"elk":
			m.mount = PlayerMotor.ELK
			m.vel = dir * PlayerMotor.ELK_GALLOP
		"Caller", "First":
			seat.hp = 85
			room._hurt(seat, 1, start - dir, dir * 7.0 + Vector3.UP * 3.0 if mode == "Caller" else dir * 11.0 + Vector3.UP * 4.0)
			if not m.stun:
				_fail("hit ignored", start, m.pos)
		"launch":
			m.aid = PlayerMotor.Aid.BOOST
			buttons |= Config.B_JUMP
	var touched := false
	for i in 45:
		var before := m.pos
		var fast := m.vel.length() > 7.0
		PlayerMotor.step(seat.body, m, Vector2.UP, yaw, pitch, buttons)
		peaks[mode] = maxf(peaks.get(mode, 0.0), m.vel.length())
		ticks += 1
		touched = touched or seat.body.is_on_wall() or seat.body.is_on_ceiling() or (i > 0 and seat.body.is_on_floor() and dir.y < 0)
		if not _safe(before, m.pos, label + " " + mode):
			break
		if fast and not m.grounded and before.distance_to(m.pos) < 0.001 and seat.body.get_slide_collision_count() == 0:
			# A wall can also be found by the motor's extra sweep. Check independently.
			clearance.transform.origin = before + Vector3.UP * 0.8
			if space.intersect_shape(clearance, 1).is_empty():
				_fail("stopped in air " + label + " " + mode, before, m.pos)
				break
	if touched:
		contacts[label] = contacts.get(label, 0) + 1


func _safe(before: Vector3, at: Vector3, label: String) -> bool:
	var middle := Vector3.UP * 0.8
	if not at.is_finite() or at.y < -0.03:
		_fail("below valley " + label, before, at)
		return false
	var ray := PhysicsRayQueryParameters3D.create(before + middle, at + middle, Config.LAYER_WORLD)
	if not space.intersect_ray(ray).is_empty():
		_fail("crossed " + label, before, at)
		return false
	core.transform.origin = at + middle
	var hits := space.intersect_shape(core, 1)
	if not hits.is_empty():
		_fail("inside " + label + " " + str(hits[0].collider.name), before, at)
		return false
	return true


func _land(shape: CollisionShape3D, label: String) -> void:
	var top := room._ground(_target(shape) + Vector3.UP * 18.0, 32.0)
	if top == Vector3.INF or not _fits(top + Vector3.UP * 3.0):
		return
	var m := PlayerMotor.MotorState.new()
	m.pos = top + Vector3.UP * 3.0
	m.vel.y = PlayerMotor.FALL_LIMIT
	for i in 30:
		var before := m.pos
		PlayerMotor.step(seat.body, m, Vector2.ZERO, 0, 0, 0)
		if not _safe(before, m.pos, label + " landing"):
			return
		if m.grounded:
			landed += 1
			var start := m.pos
			for turn in 8:
				m = PlayerMotor.MotorState.new()
				m.pos = start
				m.grounded = true
				for j in 45:
					PlayerMotor.step(seat.body, m, Vector2.UP, turn * PI / 4.0, 0, Config.B_JUMP | Config.B_SPRINT)
				if Vector2(m.pos.x - start.x, m.pos.z - start.z).length() > 1.0:
					return
			_fail("trapped on " + label, start, m.pos)
			return
