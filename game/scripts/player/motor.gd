class_name PlayerMotor
## One movement step for one command. The server and the predicting client run this same code, so all state that
## influences the next step lives in MotorState (never in CharacterBody3D internals) and can be restored for replay.

const WALK := 2.8
const RUN := 4.7
const SPRINT := 6.0
const AIM_SPEED := 2.6
const GRAVITY := 20.0
const JUMP_SPEED := 5.83  # sqrt(2 * 20 * 0.85): 0.85 m
const FALL_LIMIT := -30.0

const SNOW_ACCEL := 38.0
const SNOW_BRAKE := 30.0
const ICE_ACCEL := 9.0
const ICE_BRAKE := 2.6
const AIR_ACCEL := 12.0

const SLIDE_MIN_SPEED := 3.6
const SLIDE_START := 7.4
const SLIDE_END := 2.4
const SLIDE_MAX := 12.0
const SLIDE_FRICTION_SNOW := 5.0
const SLIDE_FRICTION_ICE := 0.7
const SLIDE_STEER := 1.7  # rad/s

const GRACE_TICKS := 7  # 0.12 s jump buffer and coyote time
const FLOOR_ANGLE := deg_to_rad(46.0)
const SNAP := 0.28
const STEP_HEIGHT := 0.34
const TURN_RATE := 14.0


class MotorState:
	var pos := Vector3.ZERO
	var vel := Vector3.ZERO
	var facing := 0.0
	var grounded := false
	var on_ice := false
	var sliding := false
	var coyote := 0
	var jump_buffer := 0
	var held := 0  # buttons of the previous command, for edges

	func pack() -> Array:
		return [
			snappedf(pos.x, 0.0001), snappedf(pos.y, 0.0001), snappedf(pos.z, 0.0001),
			snappedf(vel.x, 0.0001), snappedf(vel.y, 0.0001), snappedf(vel.z, 0.0001),
			snappedf(facing, 0.001),
			int(grounded) | int(on_ice) << 1 | int(sliding) << 2,
			coyote, jump_buffer, held,
		]

	static func unpack(a: Array) -> MotorState:
		var s := MotorState.new()
		s.pos = Vector3(a[0], a[1], a[2])
		s.vel = Vector3(a[3], a[4], a[5])
		s.facing = a[6]
		var f := int(a[7])
		s.grounded = f & 1 != 0
		s.on_ice = f & 2 != 0
		s.sliding = f & 4 != 0
		s.coyote = int(a[8])
		s.jump_buffer = int(a[9])
		s.held = int(a[10])
		return s

	func copy() -> MotorState:
		var s := MotorState.new()
		s.pos = pos
		s.vel = vel
		s.facing = facing
		s.grounded = grounded
		s.on_ice = on_ice
		s.sliding = sliding
		s.coyote = coyote
		s.jump_buffer = jump_buffer
		s.held = held
		return s

	func differs(o: MotorState) -> bool:
		return pos.distance_squared_to(o.pos) > 0.0004 or vel.distance_squared_to(o.vel) > 0.01 \
			or sliding != o.sliding or grounded != o.grounded


static func make_body() -> CharacterBody3D:
	var body := CharacterBody3D.new()
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = Config.CAPSULE_RADIUS
	capsule.height = Config.CAPSULE_HEIGHT
	shape.shape = capsule
	shape.position.y = Config.CAPSULE_HEIGHT * 0.5
	body.add_child(shape)
	body.collision_layer = Config.LAYER_PLAYERS
	# Players do not block each other: body-blocking in a doorway is not fun, and it would break prediction.
	body.collision_mask = Config.LAYER_WORLD
	body.floor_max_angle = FLOOR_ANGLE
	body.floor_snap_length = 0.0
	body.floor_stop_on_slope = true
	body.max_slides = 4
	return body


## Must run inside a physics frame: move_and_slide takes its delta from there.
static func step(body: CharacterBody3D, s: MotorState, move: Vector2, yaw: float, buttons: int) -> void:
	var pressed := buttons & ~s.held
	s.held = buttons
	if move.length_squared() > 1.0:
		move = move.normalized()
	var wish := Vector3(move.x, 0.0, move.y).rotated(Vector3.UP, yaw)
	var aiming := buttons & (Config.B_AIM | Config.B_FIRE) != 0

	s.jump_buffer = GRACE_TICKS if pressed & Config.B_JUMP else maxi(s.jump_buffer - 1, 0)
	s.coyote = GRACE_TICKS if s.grounded else maxi(s.coyote - 1, 0)

	var flat := Vector3(s.vel.x, 0.0, s.vel.z)
	var speed := flat.length()

	if pressed & Config.B_SLIDE:
		if s.sliding:
			s.sliding = false
		elif s.grounded and speed > SLIDE_MIN_SPEED:
			s.sliding = true
			flat = flat / speed * maxf(speed, SLIDE_START)

	if s.sliding:
		flat = _slide(body, s, flat, wish)
	else:
		flat = _run(s, flat, wish, _target_speed(buttons, move.length()))

	s.vel.x = flat.x
	s.vel.z = flat.z

	var jumped := false
	if s.jump_buffer > 0 and s.coyote > 0:
		s.vel.y = JUMP_SPEED
		s.jump_buffer = 0
		s.coyote = 0
		s.sliding = false
		jumped = true
	elif s.grounded:
		s.vel.y = minf(s.vel.y, 0.0)
	s.vel.y = maxf(s.vel.y - GRAVITY * Config.DT, FALL_LIMIT)

	_move(body, s, jumped)

	var target_facing := s.facing
	if aiming and not s.sliding:
		target_facing = yaw + PI
	elif flat.length_squared() > 0.09:
		target_facing = atan2(flat.x, flat.z)
	s.facing = rotate_toward(s.facing, target_facing, TURN_RATE * Config.DT)


static func _target_speed(buttons: int, stick: float) -> float:
	if buttons & (Config.B_AIM | Config.B_FIRE):
		return AIM_SPEED
	if buttons & Config.B_WALK:
		return WALK
	if buttons & Config.B_SPRINT:
		return SPRINT
	# An analogue stick walks at half deflection and runs near the rim.
	return RUN if stick > 0.6 else WALK


static func _run(s: MotorState, flat: Vector3, wish: Vector3, top: float) -> Vector3:
	var goal := wish * top
	var rate := AIR_ACCEL
	if s.grounded:
		var braking := goal.length_squared() < 0.01 or goal.dot(flat) < 0.0
		if s.on_ice:
			rate = ICE_BRAKE if braking else ICE_ACCEL
		else:
			rate = SNOW_BRAKE if braking else SNOW_ACCEL
	elif goal.length_squared() < 0.01:
		rate = 1.0  # keep momentum in the air
	return flat.move_toward(goal, rate * Config.DT)


static func _slide(body: CharacterBody3D, s: MotorState, flat: Vector3, wish: Vector3) -> Vector3:
	var speed := flat.length()
	if speed < 0.01:
		s.sliding = false
		return flat
	var heading := flat / speed
	if s.grounded:
		var normal := _floor_probe(body, s)
		var downhill := Vector3(normal.x, 0.0, normal.z) * GRAVITY * normal.y
		speed += downhill.dot(heading) * Config.DT
		speed -= (SLIDE_FRICTION_ICE if s.on_ice else SLIDE_FRICTION_SNOW) * Config.DT
	if wish.length_squared() > 0.04:
		var angle := heading.signed_angle_to(wish.normalized(), Vector3.UP)
		var limit := SLIDE_STEER * Config.DT
		heading = heading.rotated(Vector3.UP, clampf(angle, -limit, limit))
	speed = minf(speed, SLIDE_MAX)
	if speed < SLIDE_END:
		s.sliding = false
	return heading * maxf(speed, 0.0)


static func _move(body: CharacterBody3D, s: MotorState, jumped: bool) -> void:
	var start := s.pos
	var was_grounded := s.grounded and not jumped
	body.global_position = start
	body.velocity = s.vel
	body.floor_snap_length = 0.0
	body.move_and_slide()

	if was_grounded and body.is_on_wall():
		_try_step(body, start, s.vel)

	if was_grounded and not body.is_on_floor() and s.vel.y <= 0.0:
		body.floor_snap_length = SNAP
		body.apply_floor_snap()

	s.grounded = body.is_on_floor() and not jumped
	s.vel = body.velocity
	s.pos = body.global_position
	if s.grounded:
		s.vel.y = 0.0
	_floor_probe(body, s)


## Steps, sills and planks: retry the blocked move from STEP_HEIGHT higher, then settle down.
static func _try_step(body: CharacterBody3D, start: Vector3, wanted: Vector3) -> void:
	var travel := Vector3(wanted.x, 0.0, wanted.z) * Config.DT
	if travel.length_squared() < 0.0001:
		return
	var normal := body.get_wall_normal()
	if normal.dot(travel) > -0.0001:
		return
	var reach := travel.normalized() * maxf(travel.length(), 0.06)
	var from := Transform3D(Basis.IDENTITY, start)
	if body.test_move(from, Vector3.UP * STEP_HEIGHT):
		return
	from.origin.y += STEP_HEIGHT
	if body.test_move(from, reach):
		return
	from.origin += reach
	var hit := KinematicCollision3D.new()
	if not body.test_move(from, Vector3.DOWN * STEP_HEIGHT, hit) or hit.get_normal().angle_to(Vector3.UP) > FLOOR_ANGLE:
		return
	body.global_position = from.origin + hit.get_travel()
	body.velocity = Vector3(wanted.x, 0.0, wanted.z)
	body.floor_snap_length = SNAP
	body.apply_floor_snap()


static func _floor_probe(body: CharacterBody3D, s: MotorState) -> Vector3:
	var from := s.pos + Vector3.UP * 0.4
	var query := PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * 0.9, Config.LAYER_WORLD)
	var hit := body.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		s.on_ice = false
		return Vector3.UP
	s.on_ice = (hit.collider as Node).is_in_group(&"ice")
	return hit.normal
