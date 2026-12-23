extends SceneTree
## Mount, dismount and summon beside a wall. Both bodies must stay on the same side.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/mounts.gd [-- --seed=77]

var room := Room.new()
var seat: Room.Seat
var space: PhysicsDirectSpaceState3D
var failures := {}
var walls := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(Args.parse().get("seed", 77))
	room.valley_seed = rng.seed
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	await physics_frame
	seat = room.join("Kira", "", 0).seat
	await physics_frame
	space = room.get_world_3d().direct_space_state
	for centre: Vector3 in [Vector3(95.5, 2.15, -10), Vector3(-16.5, 14.4, 117.5), Vector3(134.5, 2.92, 86)]:
		for i in 80:
			var dir := Vector3.RIGHT.rotated(Vector3.UP, rng.randf() * TAU)
			var start := centre + Vector3.UP
			var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(start, start + dir * 8, Config.LAYER_WORLD))
			if hit.is_empty() or absf(hit.normal.y) > 0.1:
				continue
			var toward: Vector3 = -hit.normal
			var near := room._ground(hit.position - toward * 0.65, 2.0)
			var far := room._ground(hit.position + toward * 0.95, 2.0)
			if not _fits(near) or not _fits(far) or _clear(near, far):
				continue
			walls += 1
			for kind: String in ["elk", "owl"]:
				_check(kind, near, far, toward)
			seat.yaw = atan2(-toward.x, -toward.z)
			room.spells.clear()
			room.spells.cast(seat, "wolf")
			var wolf: Vector3 = room.spells.helpers.back().pos
			if not _clear(near, wolf) or not _fits(wolf):
				_fail("wolf beyond cover", near, wolf)
	if walls < 30:
		_fail("insufficient wall pairs", Vector3.ZERO, Vector3.ZERO)
	_hillsides(rng)
	print("PASS" if failures.is_empty() else "FAIL", " ", walls, " walls, failures ", failures)
	quit(0 if failures.is_empty() else 1)


## A steep slope in the open is no wall: nearly everybody standing on one can still climb into the saddle.
func _hillsides(rng: RandomNumberGenerator) -> void:
	var tried := 0
	var refused := 0
	for i in 4000:
		var top := Vector3(rng.randf_range(-190, 200), 90, rng.randf_range(-190, 190))
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(top, top + Vector3.DOWN * 95, Config.LAYER_WORLD))
		if hit.is_empty() or not "terrain" in str(hit.collider.get_path()):
			continue
		if hit.normal.y > cos(deg_to_rad(30)) or hit.normal.y < cos(deg_to_rad(45)):
			continue
		tried += 1
		seat.motor.pos = hit.position
		if not room._fits_beside(seat, hit.position):
			refused += 1
	if tried < 50 or refused > tried * 0.1:
		_fail("refused %d of %d open hillsides" % [refused, tried], Vector3.ZERO, Vector3.ZERO)


func _fits(at: Vector3) -> bool:
	return at.is_finite() and not seat.body.test_move(Transform3D(Basis.IDENTITY, at + Vector3.UP * 0.05), Vector3.ZERO, null, 0.001, true)


func _clear(a: Vector3, b: Vector3) -> bool:
	return space.intersect_ray(PhysicsRayQueryParameters3D.create(a + Vector3.UP, b + Vector3.UP, Config.LAYER_WORLD)).is_empty()


func _fail(reason: String, from: Vector3, to: Vector3) -> void:
	if not failures.has(reason):
		print(" FAIL ", reason, " from ", from, " to ", to)
	failures[reason] = failures.get(reason, 0) + 1


func _check(kind: String, near: Vector3, far: Vector3, toward: Vector3) -> void:
	var spirit := Spirit.new(900, kind, [far.x, far.y, far.z, 0.0], room.rng)
	room.animals.clear()
	room.animals.append(spirit)
	spirit.awake = true
	spirit.trust[seat.id] = 1.0
	seat.motor = PlayerMotor.MotorState.new()
	seat.motor.pos = near
	if room._mount(seat, "900") == "" or seat.motor.pos != near or spirit.rider >= 0:
		_fail(kind + " mounted through wall", near, seat.motor.pos)
		seat.steed = null
		seat.motor.mount = 0
		seat.motor.pos = near
	spirit.set_down(near, atan2(-toward.z, toward.x))
	if room._mount(seat, "900") != "":
		_fail(kind + " refused a clear mount", near, spirit.pos)
		return
	var before := seat.motor.pos
	room._unseat(seat)
	if seat.motor.pos != before or not _fits(spirit.pos) or not _clear(near, spirit.pos) or absf(spirit.pos.y - near.y) > 0.8:
		_fail(kind + " dismounted through wall", near, spirit.pos)
	if seat.steed != null or spirit.rider >= 0 or seat.motor.mount != 0:
		_fail(kind + " stuck riding", near, spirit.pos)
