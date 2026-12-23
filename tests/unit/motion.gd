extends SceneTree
## Measured in a physics frame on fixed geometry, with the same commands each run.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/motion.gd

var failures := 0
var checks := 0
var body: CharacterBody3D
var s: PlayerMotor.MotorState


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print(" FAIL ", what)


func _box(at: Vector3, size: Vector3, tilt := 0.0) -> void:
	var floor_ := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	floor_.add_child(shape)
	floor_.position = at
	floor_.rotation.x = tilt
	root.add_child(floor_)


func _run() -> void:
	_box(Vector3(0, -0.5, 0), Vector3(200, 1, 200))
	_box(Vector3(30, 0.16, -3), Vector3(8, 0.32, 4))
	_box(Vector3(-30, 8, 0), Vector3(8, 1, 32), deg_to_rad(-12.0))
	body = PlayerMotor.make_body()
	root.add_child(body)
	await physics_frame
	await physics_frame
	_ground()
	_flight()
	_camera()
	await _poses()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _start(at := Vector3.ZERO) -> void:
	s = PlayerMotor.MotorState.new()
	s.pos = at
	_steps(3)


func _steps(n: int, move := Vector2.ZERO, buttons := 0, pitch := -0.12, yaw := 0.0) -> int:
	var fx := 0
	for i in n:
		fx |= PlayerMotor.step(body, s, move, yaw, pitch, buttons)
	return fx


func _ground() -> void:
	_start()
	_steps(30, Vector2.UP, Config.B_SPRINT)
	var sprint := -s.vel.z
	var stop := 0
	while s.vel.length() > 0.01 and stop < 60:
		_steps(1)
		stop += 1
	print("Sprint %.2f m/s, stop %.3f s" % [sprint, stop * Config.DT])
	check(stop >= 8 and stop <= 11, "a sprint brakes in 8–11 ticks")
	_steps(1, Vector2.UP, Config.B_DASH)
	var dash := -s.vel.z
	_steps(3, Vector2.UP)
	_steps(1, Vector2.UP, Config.B_SLIDE)
	s = s.copy()
	var fx := _steps(8, Vector2.UP)
	print("Dash %.2f m/s, exit %.2f m/s" % [dash, -s.vel.z])
	check(s.sliding and fx & PlayerMotor.FX_SLIDE and not s.windrun, "a slide tapped during dash carries through")
	check(_steps(1, Vector2.UP, Config.B_JUMP) & PlayerMotor.FX_JUMP and not s.sliding, "leap out of a slide")
	_start(Vector3(0, 0.6, 0))
	s.vel = Vector3(0, -15, -7)
	check(_steps(3, Vector2.UP) & PlayerMotor.FX_LAND_HARD, "a running fall cues the landing roll")
	check(_steps(1, Vector2.UP, Config.B_DASH) & PlayerMotor.FX_DASH, "dash straight out of a landing roll")
	_start(Vector3(0, 0.6, 0))
	s.vel = Vector3(0, -15, -7)
	_steps(1, Vector2.UP, Config.B_SLIDE)
	check(_steps(4, Vector2.UP) & PlayerMotor.FX_SLIDE and s.sliding, "queue a slide into the landing roll")
	_start()
	_steps(1, Vector2.UP, Config.B_DASH)
	_steps(4, Vector2.UP)
	_steps(1, Vector2.UP, Config.B_JUMP)
	check(not s.grounded and s.vel.y > 0.0, "jump out of dash")
	_start()
	_steps(1, Vector2.ZERO, Config.B_JUMP)
	s = s.copy()
	var peak := 0.0
	for i in 30:
		_steps(1)
		peak = maxf(peak, s.pos.y)
	print("Tap jump %.2f m" % peak)
	check(peak > 0.30 and peak < 0.60, "release early for a short hop")
	_start(Vector3(0, 0.5, 0))
	s.vel.y = -5
	fx = _steps(1, Vector2.ZERO, Config.B_JUMP)
	fx |= _steps(7)
	check(fx & PlayerMotor.FX_JUMP and not fx & PlayerMotor.FX_AIR_JUMP and s.breath == 100, "buffer a jump just before landing")
	_start(Vector3(0, 2, 0))
	s.coyote = 5
	check(_steps(1, Vector2.ZERO, Config.B_JUMP) & PlayerMotor.FX_JUMP, "jump just after leaving an edge")
	_start(Vector3(30, 0, 0))
	_steps(32, Vector2.UP, Config.B_SPRINT)
	check(s.pos.z < -2.6 and s.grounded, "sprint over a 32 cm sill without sticking")
	_start(Vector3(-30, 10, 5))
	_steps(30)
	_steps(15, Vector2.UP, Config.B_SPRINT)
	_steps(1, Vector2.UP, Config.B_SLIDE)
	var initial := -s.vel.z
	_steps(60, Vector2.UP)
	print("12 degree slide %.2f to %.2f m/s" % [initial, -s.vel.z])
	check(s.sliding and -s.vel.z > initial + 0.5, "a gentle descent builds speed")
	var saved := s.pack()
	var legacy := PlayerMotor.MotorState.unpack(saved.slice(0, 23))
	check(legacy.pack().slice(0, 23) == saved.slice(0, 23), "read the previous snapshot layout")


func _glide(height: float, speed: float) -> void:
	s = PlayerMotor.MotorState.new()
	s.pos.y = height
	s.flying = true
	s.vel = Vector3(0, -PlayerMotor.FLY_SINK, -speed)


func _flight() -> void:
	_glide(80, 13)
	_steps(120, Vector2.ZERO, 0, -0.95)
	var dive := s.vel.length()
	var low := s.pos.y
	_steps(90, Vector2.ZERO, 0, 0.6)
	print("2 s dive %.2f m/s, pull-up %.2f m/s, recovered %.2f m" % [dive, s.vel.length(), s.pos.y - low])
	check(dive > 27 and s.pos.y > low + 6 and s.vel.length() < dive - 4, "trade height for speed and back again")
	_glide(40, 13)
	_steps(36, Vector2.ZERO, 0, -0.12, 2.8)
	var radius := Vector2(s.vel.x, s.vel.z).length() / absf(s.turn)
	print("Level turn radius at 0.6 s %.2f m" % radius)
	check(radius > 4 and radius < 5.2, "tight bank at cruise")
	_glide(20, 13)
	PlayerMotor.updrafts = [[Vector3.ZERO, 6.0, 40.0]]
	_steps(15)
	PlayerMotor.updrafts = []
	print("Vertical speed after 0.25 s in lift %.2f m/s" % s.vel.y)
	check(s.vel.y > 5.0, "feel a narrow column before leaving it")
	_glide(4, 17)
	var sink := 0.0
	var fx := 0
	for i in 120:
		sink = -s.vel.y
		fx |= _steps(1, Vector2.DOWN, 0, -0.6)
		if s.grounded:
			break
	print("Flare touchdown %.2f m/s down, %.2f m/s along" % [sink, -s.vel.z])
	check(fx & PlayerMotor.FX_LAND and sink < 2.5 and sink > 0, "pull back to set down gently without hovering")


func _camera() -> void:
	var rig := CameraRig.new()
	var input := InputHub.new()
	root.add_child(rig)
	root.add_child(input)
	_glide(25, 28)
	s.turn = 2
	for i in 90:
		rig.follow(Config.DT, s.pos, input, s)
	var before := rig.camera.position
	print("Fast bank FOV %.2f, roll %.2f degrees" % [rig.camera.fov, rad_to_deg(rig._roll)])
	check(rig.camera.fov > CameraRig.FOV and rig.camera.fov <= CameraRig.FOV + 10 and absf(rig._roll) < 0.14, "modest widening and lean")
	s.flying = false
	rig.follow(Config.DT, s.pos, input, s)
	var jump := before.distance_to(rig.camera.position)
	print("First frame after folding %.2f m" % jump)
	check(jump < 0.65, "folding wings eases the camera in")
	s.flying = true
	rig.steady = true
	input.enabled = true
	input._button(Config.B_AIM, true)
	for i in 90:
		rig.follow(Config.DT, s.pos, input, s)
	check(is_zero_approx(rig._roll) and is_equal_approx(rig.camera.fov, CameraRig.FOV), "steady flight has no roll or widening even when aiming")
	var fast := rig._distance
	s.vel.z = -9.0
	for i in 90:
		rig.follow(Config.DT, s.pos, input, s)
	check(absf(fast - rig._distance) < 0.01, "steady keeps the same camera distance through speed changes")


func _poses() -> void:
	var avatar := Avatar.create("scout", true)
	root.add_child(avatar)
	avatar.position = Vector3.UP * 30
	var socket := avatar.skeleton.find_bone("back_socket")
	var turns := []
	var pitches := []
	for sample: Vector3 in [Vector3(2.7, -1.5, -13), Vector3(-2.7, -1.5, -13), Vector3(0, -22, -17), Vector3(0, -1.5, -7)]:
		var m := Avatar.motion(Vector3(0, sample.y, sample.z), PI)
		m.flying = true
		m.grounded = false
		m.turn = sample.x
		for i in 60:
			avatar.drive(Config.DT, m)
			await process_frame
		var basis := avatar.skeleton.get_bone_global_pose(socket).basis.orthonormalized()
		turns.append(rad_to_deg(asin(basis.x.y)))
		pitches.append(rad_to_deg(asin(-basis.z.y)))
	print("Wing socket banks %.1f / %.1f degrees, dive %.1f, flare %.1f" % [turns[0], turns[1], pitches[2], pitches[3]])
	check(turns[0] < -15 and turns[1] > 15, "the body leans into both turns")
	check(pitches[2] > 40 and pitches[3] < -7, "the rider tucks in a dive and sets feet forward to flare")
	avatar.free()
