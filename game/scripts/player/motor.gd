class_name PlayerMotor
## One movement step for one command. The server and the predicting client run this same code, so all state that
## influences the next step lives in MotorState (never in CharacterBody3D internals) and can be restored for replay.

const WALK := 2.8
const RUN := 4.7
const SPRINT := 6.5
const WINDRUN := 10.5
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

# Breath: one shared pool for every ability, so choosing one is a choice against the others.
const BREATH_MAX := 100.0
const BREATH_GROUND := 26.0 * Config.DT
const BREATH_AIR := 5.0 * Config.DT
const COST_AIR_JUMP := 16.0
const COST_DASH := 20.0
const COST_FLAP := 13.0
const COST_WINDRUN := 11.0 * Config.DT
const COST_BLOOM := 30.0
const COST_VEIL := 38.0
const CAST_TICKS := 45  # nothing else can be cast for this long

const ICE_DASH := 1.3  # Frost Dash: ice makes the burst faster and cheaper
const ICE_DASH_COST := 0.6

# Snowstep: the jump in the air bends toward a ledge just out of reach.
const LEDGE_REACH := 3.4
const LEDGE_UP := 3.1

# Mounts
const NO_MOUNT := 0
const ELK := 1
const OWL := 2
const ELK_WALK := 4.0
const ELK_RUN := 11.0
const ELK_GALLOP := 15.5
const ELK_ACCEL := 11.0
const ELK_BRAKE := 16.0
const ELK_TURN := 2.6  # rad/s at a gallop; tighter when slow
const ELK_JUMP := 9.6
const OWL_CRUISE := 17.0
const OWL_MAX := 38.0
const OWL_BEAT_LIFT := 8.0
const OWL_BEAT_EVERY := 26  # ticks between wing beats while climbing

const AIR_JUMP_SPEED := 7.4
const DASH_SPEED := 19.0
const DASH_TICKS := 11
const DASH_COOLDOWN := 34

# Flight: a glider that trades height for speed. Velocity = heading * airspeed + vertical lift.
const FLY_CRUISE := 13.0
const FLY_MIN := 5.0
const FLY_MAX := 30.0
const FLY_GRAVITY := 11.0
const FLY_SINK := 1.5
const FLY_TURN := 2.5  # rad/s
const FLAP_LIFT := 6.5
const FLAP_THRUST := 3.5
const LIFT_MAX := 11.0
const UPDRAFT_LIFT := 9.0
const CEILING := 135.0

# What happened during a step, for animation, sound and particles.
const FX_JUMP := 1
const FX_AIR_JUMP := 2
const FX_DASH := 4
const FX_WINGS := 8
const FX_FLAP := 16
const FX_LAND := 32
const FX_LAND_HARD := 64
const FX_SLIDE := 128
const FX_BLOOM := 256
const FX_VEIL := 512
const FX_LEDGE := 1024
const FX_DISMOUNT := 2048

## Columns of rising air: [centre at the base, radius, height]. Set once by the world builder on both sides.
static var updrafts: Array[Array] = []
## Half the width of the world a player may roam, or 0 for no edge. Past it the wind blows back toward the lake.
static var reach := 0.0
## The same, for air that moves: it rises under the Sky Mantas. Both sides refresh it before stepping.
static var moving_air: Array[Array] = []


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
	var breath := BREATH_MAX
	var air_jumps := 1
	var dash := 0  # > 0 while dashing, < 0 while cooling down
	var flying := false
	var windrun := false
	var lift := 0.0
	var mount := NO_MOUNT
	var cast := 0  # ticks until the next spell

	func pack() -> Array:
		return [
			snappedf(pos.x, 0.0001), snappedf(pos.y, 0.0001), snappedf(pos.z, 0.0001),
			snappedf(vel.x, 0.0001), snappedf(vel.y, 0.0001), snappedf(vel.z, 0.0001),
			snappedf(facing, 0.001),
			int(grounded) | int(on_ice) << 1 | int(sliding) << 2 | int(flying) << 3 | int(windrun) << 4,
			coyote, jump_buffer, held, snappedf(breath, 0.001), air_jumps, dash, snappedf(lift, 0.0001), mount, cast,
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
		s.flying = f & 8 != 0
		s.windrun = f & 16 != 0
		s.held = int(a[10])
		s.breath = a[11]
		s.air_jumps = int(a[12])
		s.dash = int(a[13])
		s.lift = a[14]
		s.mount = int(a[15])
		s.cast = int(a[16])
		return s

	func copy() -> MotorState:
		return unpack(pack())

	func differs(o: MotorState) -> bool:
		return pos.distance_squared_to(o.pos) > 0.0004 or vel.distance_squared_to(o.vel) > 0.01 \
			or sliding != o.sliding or grounded != o.grounded or flying != o.flying or dash != o.dash or mount != o.mount \
			or absf(breath - o.breath) > 0.5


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


## Must run inside a physics frame: move_and_slide takes its delta from there. Returns FX_* bits.
static func step(body: CharacterBody3D, s: MotorState, move: Vector2, yaw: float, pitch: float, buttons: int) -> int:
	var fx := 0
	var pressed := buttons & ~s.held
	s.held = buttons
	if move.length_squared() > 1.0:
		move = move.normalized()
	var wish := Vector3(move.x, 0.0, move.y).rotated(Vector3.UP, yaw)
	var aiming := buttons & (Config.B_AIM | Config.B_FIRE) != 0
	var was_grounded := s.grounded
	var fall_speed := -s.vel.y

	s.jump_buffer = GRACE_TICKS if pressed & Config.B_JUMP else maxi(s.jump_buffer - 1, 0)
	s.coyote = GRACE_TICKS if s.grounded else maxi(s.coyote - 1, 0)
	if s.dash < 0:
		s.dash += 1
	s.cast = maxi(s.cast - 1, 0)
	if s.grounded:
		s.air_jumps = 1
	if not s.windrun:
		s.breath = minf(s.breath + (BREATH_GROUND if s.grounded else BREATH_AIR), BREATH_MAX)

	if s.cast == 0:
		if pressed & Config.B_BLOOM and s.breath >= COST_BLOOM:
			s.breath -= COST_BLOOM
			s.cast = CAST_TICKS
			fx |= FX_BLOOM
		elif pressed & Config.B_VEIL and s.breath >= COST_VEIL:
			s.breath -= COST_VEIL
			s.cast = CAST_TICKS
			fx |= FX_VEIL
	if s.mount != NO_MOUNT:
		return fx | _ride(body, s, move, wish, yaw, pitch, pressed, buttons, was_grounded, fall_speed)

	if pressed & Config.B_WINGS:
		if s.flying:
			s.flying = false
		elif s.breath >= COST_FLAP:
			if s.grounded:
				s.vel.y = JUMP_SPEED
				s.lift = FLAP_LIFT * 1.2
				s.breath -= COST_FLAP
			fx |= _open_wings(s)

	var jumped := false
	if s.jump_buffer > 0:
		if s.coyote > 0 and not s.flying:
			s.vel.y = JUMP_SPEED
			s.jump_buffer = 0
			s.coyote = 0
			s.sliding = false
			jumped = true
			fx |= FX_JUMP
		elif pressed & Config.B_JUMP and s.flying:
			s.jump_buffer = 0
			if s.breath >= COST_FLAP:
				s.breath -= COST_FLAP
				s.lift = minf(maxf(s.lift, 0.0) + FLAP_LIFT, LIFT_MAX)
				s.vel += _heading(s, yaw, pitch) * FLAP_THRUST
				fx |= FX_FLAP
		elif pressed & Config.B_JUMP and s.air_jumps > 0 and s.breath >= COST_AIR_JUMP:
			s.jump_buffer = 0
			s.air_jumps -= 1
			s.breath -= COST_AIR_JUMP
			s.vel.y = AIR_JUMP_SPEED
			if wish.length_squared() > 0.04:
				var carried := Vector2(s.vel.x, s.vel.z).length()
				var redirected := wish.normalized() * maxf(carried, RUN)
				s.vel.x = redirected.x
				s.vel.z = redirected.z
				if _snowstep(body, s, wish.normalized()):
					fx |= FX_LEDGE
			fx |= FX_AIR_JUMP
		elif pressed & Config.B_JUMP and s.air_jumps == 0:
			s.jump_buffer = 0
			fx |= _open_wings(s)

	var frost := s.on_ice and s.grounded
	var dash_cost := COST_DASH * (ICE_DASH_COST if frost else 1.0)
	if pressed & Config.B_DASH and s.dash == 0 and s.breath >= dash_cost:
		s.breath -= dash_cost
		s.sliding = false
		fx |= FX_DASH
		if s.flying:
			s.dash = -DASH_COOLDOWN
			s.vel += _heading(s, yaw, pitch) * 9.0
		else:
			s.dash = DASH_TICKS
			var dir := wish.normalized() if wish.length_squared() > 0.04 else Vector3.FORWARD.rotated(Vector3.UP, yaw)
			s.vel = dir * DASH_SPEED * (ICE_DASH if frost else 1.0)

	if s.flying:
		_fly(s, move, yaw, pitch)
	elif s.dash > 0:
		s.dash -= 1
		s.vel.y = 0.0 if not s.grounded else -2.0
		if s.dash == 0:
			s.dash = -DASH_COOLDOWN
			s.windrun = move.length() > 0.6
			var flat := Vector3(s.vel.x, 0.0, s.vel.z).limit_length(WINDRUN * (ICE_DASH if s.on_ice else 1.0))
			s.vel = Vector3(flat.x, s.vel.y, flat.z)
	else:
		fx |= _walk(body, s, wish, move.length(), pressed, buttons)
		if not jumped and s.grounded:
			s.vel.y = minf(s.vel.y, 0.0)
		s.vel.y = maxf(s.vel.y - GRAVITY * Config.DT, FALL_LIMIT)

	_move(body, s, jumped or s.vel.y > 0.5)

	if s.grounded and not was_grounded:
		fx |= FX_LAND_HARD if fall_speed > 13.0 else FX_LAND
		if s.flying:
			s.flying = false
			s.lift = 0.0
			# Touching down fast runs out as a slide instead of stopping dead.
			s.sliding = Vector2(s.vel.x, s.vel.z).length() > SLIDE_START

	var flat_vel := Vector3(s.vel.x, 0.0, s.vel.z)
	var target_facing := s.facing
	if aiming and not s.sliding:
		target_facing = yaw + PI
	elif flat_vel.length_squared() > 0.09:
		target_facing = atan2(flat_vel.x, flat_vel.z)
	s.facing = rotate_toward(s.facing, target_facing, TURN_RATE * Config.DT)
	return fx


## Looks for a ledge in the way that the jump alone would miss, and gives exactly the push that lands on it.
static func _snowstep(body: CharacterBody3D, s: MotorState, dir: Vector3) -> bool:
	var space := body.get_world_3d().direct_space_state
	for reach: float in [0.8, 1.6, 2.5, LEDGE_REACH]:
		var above := s.pos + dir * reach + Vector3.UP * (LEDGE_UP + 0.5)
		if not space.intersect_ray(PhysicsRayQueryParameters3D.create(s.pos + Vector3.UP * 1.0, s.pos + Vector3.UP * (LEDGE_UP + 0.5), Config.LAYER_WORLD)).is_empty():
			return false  # something overhead
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(above, above + Vector3.DOWN * LEDGE_UP, Config.LAYER_WORLD))
		if hit.is_empty() or hit.normal.y < cos(FLOOR_ANGLE):
			continue
		var rise: float = hit.position.y - s.pos.y
		if rise < 1.1:
			continue  # an ordinary jump reaches this
		s.vel.y = sqrt(2.0 * GRAVITY * (rise + 0.35))
		var along := maxf(reach / (s.vel.y / GRAVITY) * 1.15, 2.2)
		s.vel.x = dir.x * along
		s.vel.z = dir.z * along
		return true
	return false


static func dismount(s: MotorState) -> void:
	s.mount = NO_MOUNT
	s.air_jumps = 1
	s.windrun = false
	if s.flying:
		s.flying = false
		s.vel.y = maxf(s.vel.y, 0.0) + 5.0  # push off, then the glider is one press away
		s.lift = 0.0


static func _ride(body: CharacterBody3D, s: MotorState, move: Vector2, wish: Vector3, yaw: float, pitch: float, pressed: int, buttons: int,
		was_grounded: bool, fall_speed: float) -> int:
	var fx := 0
	if pressed & Config.B_SLIDE:
		dismount(s)
		return FX_DISMOUNT
	var leaving := false
	if s.mount == OWL and s.flying:
		_fly_owl(s, move, yaw, pitch, buttons)
		if s.dash == 0 and buttons & (Config.B_JUMP | Config.B_SPRINT):
			s.dash = -OWL_BEAT_EVERY
			s.lift = minf(maxf(s.lift, 0.0) + (OWL_BEAT_LIFT if buttons & Config.B_JUMP else 2.0), LIFT_MAX)
			fx |= FX_FLAP
	elif s.mount == OWL:
		s.vel.x = move_toward(s.vel.x, wish.x * WALK, SNOW_ACCEL * Config.DT)
		s.vel.z = move_toward(s.vel.z, wish.z * WALK, SNOW_ACCEL * Config.DT)
		s.vel.y = maxf(s.vel.y - GRAVITY * Config.DT, FALL_LIMIT)
		if s.jump_buffer > 0 or not s.grounded and s.vel.y < -4.0:
			s.jump_buffer = 0
			s.flying = true
			s.lift = LIFT_MAX
			s.vel = Vector3.FORWARD.rotated(Vector3.UP, yaw) * maxf(Vector2(s.vel.x, s.vel.z).length(), 8.0)
			s.dash = -OWL_BEAT_EVERY
			leaving = true
			fx |= FX_WINGS | FX_FLAP
	else:
		var flat := Vector3(s.vel.x, 0.0, s.vel.z)
		var speed := flat.length()
		var heading := Vector3(sin(s.facing), 0.0, cos(s.facing))
		var top := (ELK_GALLOP if buttons & Config.B_SPRINT else ELK_RUN if move.length() > 0.6 else ELK_WALK) * minf(move.length() * 1.2, 1.0)
		if buttons & Config.B_AIM:
			top = minf(top, ELK_RUN)
		if s.grounded:
			if wish.length_squared() > 0.04:
				var angle := heading.signed_angle_to(wish.normalized(), Vector3.UP)
				var limit := lerpf(6.0, ELK_TURN, clampf(speed / ELK_GALLOP, 0.0, 1.0)) * Config.DT
				s.facing = wrapf(s.facing + clampf(angle, -limit, limit), -PI, PI)
				heading = Vector3(sin(s.facing), 0.0, cos(s.facing))
				if absf(angle) > 2.0:
					top = 0.0  # turns on the spot instead of sliding backwards
			speed = move_toward(speed, top, (ELK_ACCEL if top > speed else ELK_BRAKE) * Config.DT)
			flat = heading * speed
		s.vel.x = flat.x
		s.vel.z = flat.z
		if s.jump_buffer > 0 and s.coyote > 0:
			s.jump_buffer = 0
			s.coyote = 0
			s.vel.y = ELK_JUMP
			leaving = true
			fx |= FX_JUMP
		else:
			s.vel.y = maxf((minf(s.vel.y, 0.0) if s.grounded else s.vel.y) - GRAVITY * Config.DT, FALL_LIMIT)
	_move(body, s, leaving or s.vel.y > 0.5)
	if s.grounded and not was_grounded:
		fx |= FX_LAND_HARD if fall_speed > 13.0 else FX_LAND
		s.flying = false
		s.lift = 0.0
	if s.mount == OWL:
		var flat_vel := Vector3(s.vel.x, 0.0, s.vel.z)
		if flat_vel.length_squared() > 0.09:
			s.facing = rotate_toward(s.facing, atan2(flat_vel.x, flat_vel.z), TURN_RATE * Config.DT)
	return fx


## The owl holds height by itself, climbs when asked and stoops like a stone when you look down.
static func _fly_owl(s: MotorState, move: Vector2, yaw: float, pitch: float, buttons: int) -> void:
	var air := s.vel - Vector3.UP * s.lift
	var heading := air.normalized() if air.length() > 1.0 else Aim.direction(yaw, pitch)
	var speed := clampf(air.length(), FLY_MIN, OWL_MAX)
	var goal := Aim.direction(yaw - move.x * 0.85, clampf(pitch + 0.12, -1.15, 0.6))
	heading = _steer(heading, goal, FLY_TURN * 1.1 * Config.DT)
	speed -= heading.y * FLY_GRAVITY * (1.5 if heading.y < 0.0 else 0.35) * Config.DT
	var want := OWL_CRUISE * (1.35 if buttons & Config.B_SPRINT else 1.0)
	if move.y > 0.3:
		want = FLY_MIN
	speed = move_toward(speed, want, (9.0 if move.y > 0.3 else 3.0) * Config.DT)
	s.lift = move_toward(s.lift, _rising_air(s, 0.0), 6.0 * Config.DT)
	if s.pos.y > CEILING * 1.5:
		s.lift = minf(s.lift, -2.0)
	s.vel = heading * clampf(speed, FLY_MIN, OWL_MAX) + Vector3.UP * s.lift


## Turns round the vertical and tips up or down, never over the top: turning about must not lead through the ground.
static func _steer(heading: Vector3, goal: Vector3, limit: float) -> Vector3:
	var flat := Vector2(heading.x, heading.z)
	var from := atan2(-heading.x, -heading.z) if flat.length_squared() > 0.0001 else atan2(-goal.x, -goal.z)
	var turn := angle_difference(from, atan2(-goal.x, -goal.z))
	var up := asin(clampf(heading.y, -1.0, 1.0))
	var tip := asin(clampf(goal.y, -1.0, 1.0)) - up
	var part := minf(limit / maxf(Vector2(turn * cos(up), tip).length(), 0.0001), 1.0)
	return Aim.direction(from + turn * part, up + tip * part)


static func _rising_air(s: MotorState, otherwise: float) -> float:
	for columns: Array[Array] in [updrafts, moving_air]:
		for u in columns:
			var base: Vector3 = u[0]
			if s.pos.y < base.y + u[2] and s.pos.y > base.y - 3.0 \
					and Vector2(s.pos.x - base.x, s.pos.z - base.z).length() < u[1]:
				return UPDRAFT_LIFT
	return otherwise


static func _open_wings(s: MotorState) -> int:
	s.flying = true
	s.sliding = false
	s.windrun = false
	s.dash = mini(s.dash, 0)
	s.lift = maxf(s.lift, clampf(s.vel.y, -4.0, LIFT_MAX))
	s.vel.y = 0.0
	return FX_WINGS


static func _heading(s: MotorState, yaw: float, pitch: float) -> Vector3:
	var air := s.vel - Vector3.UP * (s.lift - FLY_SINK)
	return air.normalized() if air.length() > 1.0 else Aim.direction(yaw, pitch)


static func _fly(s: MotorState, move: Vector2, yaw: float, pitch: float) -> void:
	var air := s.vel - Vector3.UP * (s.lift - FLY_SINK)
	var speed := clampf(air.length(), FLY_MIN, FLY_MAX)
	var heading := _heading(s, yaw, pitch)
	# The camera looks slightly down at rest, so level flight sits a little below the view centre.
	var goal := Aim.direction(yaw - move.x * 0.75, clampf(pitch + 0.12, -1.1, 0.75))
	heading = _steer(heading, goal, FLY_TURN * Config.DT)
	speed -= heading.y * FLY_GRAVITY * Config.DT
	speed = move_toward(speed, FLY_CRUISE, (2.2 if speed > FLY_CRUISE else 0.6) * Config.DT)
	if move.y > 0.3:  # pull back to flare
		speed = move_toward(speed, FLY_MIN, 9.0 * move.y * Config.DT)
		s.lift = minf(s.lift + 1.5 * Config.DT, 1.0) if s.lift < 1.0 else s.lift
	var target_lift := 0.0
	if speed < FLY_MIN + 1.5 and heading.y > -0.1:
		target_lift = -5.0  # too slow to hold: mush downward until the nose drops
	target_lift = _rising_air(s, target_lift)
	s.lift = move_toward(s.lift, target_lift, (13.0 if target_lift > s.lift else 5.0) * Config.DT)
	if s.pos.y > CEILING:
		s.lift = minf(s.lift, -2.0)
	speed = clampf(speed, FLY_MIN, FLY_MAX)
	s.vel = heading * speed + Vector3.UP * (s.lift - FLY_SINK)


static func _walk(body: CharacterBody3D, s: MotorState, wish: Vector3, stick: float, pressed: int, buttons: int) -> int:
	var fx := 0
	var flat := Vector3(s.vel.x, 0.0, s.vel.z)
	var speed := flat.length()
	if pressed & Config.B_SLIDE:
		if s.sliding:
			s.sliding = false
		elif s.grounded and speed > SLIDE_MIN_SPEED:
			s.sliding = true
			flat = flat / speed * maxf(speed, SLIDE_START)
			fx = FX_SLIDE
	if s.windrun:
		s.breath -= COST_WINDRUN
		if stick < 0.5 or s.breath <= 0.0 or s.sliding or buttons & (Config.B_AIM | Config.B_FIRE):
			s.windrun = false
			s.breath = maxf(s.breath, 0.0)
	if s.sliding:
		flat = _slide(body, s, flat, wish)
	else:
		flat = _run(s, flat, wish, WINDRUN * (ICE_DASH if s.on_ice else 1.0) if s.windrun else _target_speed(buttons, stick))
	s.vel.x = flat.x
	s.vel.z = flat.z
	return fx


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


static func _move(body: CharacterBody3D, s: MotorState, leaving: bool) -> void:
	var start := s.pos
	var was_grounded := s.grounded and not leaving
	if reach > 0.0:
		for axis: int in [0, 2]:
			var past := absf(s.pos[axis]) - reach
			if past > 0.0:
				s.vel[axis] -= signf(s.pos[axis]) * minf(past * 0.05, 1.6)
	body.global_position = start
	body.velocity = s.vel
	body.floor_snap_length = 0.0
	body.move_and_slide()

	var held_up := false
	if was_grounded:
		if body.is_on_wall():
			held_up = _try_step(body, start, s.vel)
		if not held_up and not body.is_on_floor():
			body.floor_snap_length = SNAP
			body.apply_floor_snap()
			if not body.is_on_floor():
				held_up = _rest_on_edge(body, s.vel)

	s.grounded = (body.is_on_floor() or held_up) and not leaving
	s.vel = body.velocity
	s.pos = body.global_position
	if s.grounded:
		s.vel.y = 0.0
	_floor_probe(body, s)


## Steps, sills and planks. The round capsule meets a low edge as a wall, so look for a floor just past it and rise to that.
static func _try_step(body: CharacterBody3D, start: Vector3, wanted: Vector3) -> bool:
	var travel := Vector3(wanted.x, 0.0, wanted.z) * Config.DT
	if travel.length() < 0.01 or body.get_wall_normal().dot(travel) > -0.0001:
		return false
	var top := _floor_ahead(body, start, travel, STEP_HEIGHT + 0.02)
	if top == Vector3.INF or top.y <= start.y + 0.01:
		return false
	var rise := Vector3.UP * (top.y - start.y + 0.01)
	var from := Transform3D(Basis.IDENTITY, start)
	if body.test_move(from, rise) or body.test_move(from.translated(rise), travel):
		return false
	body.global_position = start + rise + travel
	body.velocity = Vector3(wanted.x, 0.0, wanted.z)
	return true


## While the capsule's centre is still short of a step's edge, only its leading side is over the higher floor.
static func _rest_on_edge(body: CharacterBody3D, wanted: Vector3) -> bool:
	var travel := Vector3(wanted.x, 0.0, wanted.z) * Config.DT
	if travel.length() < 0.01:
		return false
	var top := _floor_ahead(body, body.global_position, travel, 0.1)
	if top == Vector3.INF or absf(top.y - body.global_position.y) > 0.1:
		return false
	body.global_position.y = top.y + 0.01
	return true


static func _floor_ahead(body: CharacterBody3D, from: Vector3, travel: Vector3, above: float) -> Vector3:
	var ahead := from + travel.normalized() * (Config.CAPSULE_RADIUS + 0.06) + Vector3.UP * above
	var query := PhysicsRayQueryParameters3D.create(ahead, ahead + Vector3.DOWN * (above + 0.12), Config.LAYER_WORLD)
	query.hit_from_inside = false
	var hit := body.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty() or (hit.normal as Vector3).angle_to(Vector3.UP) > FLOOR_ANGLE:
		return Vector3.INF
	return hit.position


static func _floor_probe(body: CharacterBody3D, s: MotorState) -> Vector3:
	var from := s.pos + Vector3.UP * 0.4
	var query := PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * 0.9, Config.LAYER_WORLD)
	var hit := body.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		s.on_ice = false
		return Vector3.UP
	s.on_ice = (hit.collider as Node).is_in_group(&"ice")
	return hit.normal
