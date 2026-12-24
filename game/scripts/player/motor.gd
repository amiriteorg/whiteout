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

const SNOW_ACCEL := 43.0
const SNOW_BRAKE := 38.0
const ICE_ACCEL := 9.0
const ICE_BRAKE := 2.6
const ICE_PACE := 1.25  # running and sprinting carry further on ice, once there is any speed to carry
const AIR_ACCEL := 12.0

const SLIDE_MIN_SPEED := 3.6
const SLIDE_START := 7.4
const SLIDE_END := 2.4
const SLIDE_MAX := 15.0
const SLIDE_FRICTION_SNOW := 5.0
const SLIDE_FRICTION_ICE := 0.7
const SLIDE_STEER := 1.7  # rad/s

const GRACE_TICKS := 7  # 0.12 s jump buffer and coyote time
const HOP_SPEED := 3.6
const BOOST_SPEED := 13.5
enum Aid { NONE, BOOST, WAKE }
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
const CAST_TICKS := 45  # nothing else can be cast for this long; Kit.SPELLS has the exceptions
const FROSTLINE_SPEED := 27.0
const FROSTLINE_TICKS := 13

const ICE_DASH := 1.3  # Frost Dash: ice makes the burst faster and cheaper
const ICE_DASH_COST := 0.6

# Snowstep: the jump in the air bends toward a ledge just out of reach.
const LEDGE_REACH := 3.4
const LEDGE_UP := 3.1
const MANTLE_UP := 1.95  # hands find an edge this high above the feet
const FALL_WEIGHT := 1.22  # coming down is a little faster than going up
const SLOPE_PACE := 0.42  # downhill quickens and uphill slows

# Mounts
const NO_MOUNT := 0
const ELK := 1
const OWL := 2  # the others, and how each of them carries somebody, are in Beasts.TABLE
const ELK_GALLOP := 15.5
const OWL_MAX := 38.0

const AIR_JUMP_SPEED := 7.4
const DASH_SPEED := 19.0
const DASH_TICKS := 11
const DASH_COOLDOWN := 34
const LUNGE_SPEED := 7.0  # a step into a blow, for whoever leans on the stick
const LUNGE_TICKS := 13
const PLUNGE_SPEED := 27.0  # out of the air with a blade first
const PLUNGE_HEIGHT := 2.3  # from at least this far up
const PLUNGE_LONGEST := 240  # ticks
const ANGEL_TICKS := 250  # a snow angel takes this long, unless something comes up
const TAILWIND_TICKS := 18
const TAILWIND_SPEED := 6.0

# Flight: a glider that trades height for speed. Velocity = heading * airspeed + vertical lift.
const FLY_CRUISE := 13.0
const FLY_MIN := 5.0
const FLY_MAX := 30.0
const FLY_GRAVITY := 14.0
const FLY_SINK := 1.5
const FLY_TURN := 2.7  # rad/s at cruise
const FLY_EAGER := 3.4  # how hard the nose goes for where you look, per second
const FLY_SETTLE := 11.0  # how soon a turn builds up and dies away, per second; with FLY_EAGER just short of overshooting
const TIP_EAGER := 5.6
const TIP_SETTLE := 21.0
const FLY_DRAG := 0.13  # share of the speed above cruising that the air takes back per second
const FLAP_LIFT := 7.5
const FLAP_THRUST := 4.5
const FLAP_TICKS := 16  # a beat pushes for this long instead of kicking once
const CUSHION := 5.0  # metres over the ground in which a wing floats
const SKIM_STEP := 0.2  # resolution of the clearance sent to friends, in metres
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
const FX_SPELL_A := 256
const FX_SPELL_B := 512
const FX_LEDGE := 1024
const FX_DISMOUNT := 2048
const FX_AIR_DASH := 4096  # only a paid dash with wings open can pass speed to friends
const FX_PLUNGE := 8192  # came down blade first

## Columns of rising air: [centre at the base, radius, height]. Set once by the world builder on both sides.
static var updrafts: Array[Array] = []
## Half the width of the world a player may roam, or 0 for no edge. Past it the wind blows back toward the lake.
static var reach := 0.0
static var _steepest := FLOOR_ANGLE  # what the one being moved right now can stand on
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
	var slide_buffer := 0
	var can_shorten := false  # only on the way up from a ground jump
	var aid := Aid.NONE  # eligibility comes from the room, never from a command
	var tailwind := 0  # remaining ticks of a friend's burst in the slipstream
	var held := 0  # buttons of the previous command, for edges
	var breath := BREATH_MAX
	var air_jumps := 1
	var dash := 0  # > 0 while dashing, < 0 while cooling down
	var flying := false
	var skim := 0  # zero for no spray, otherwise 1 + clearance in SKIM_STEP units
	var flaring := false
	var windrun := false
	var lift := 0.0
	var mount := NO_MOUNT
	var cast := 0  # ticks until the next spell
	var who := -1  # index in Kit.PEOPLE, or nobody in particular
	var turn := 0.0  # flight: how fast the heading swings and tips right now, rad/s
	var tip := 0.0
	var flap := 0  # ticks left of a wing beat
	var charms := 0  # relics carried, as Kit.RELICS counts them
	var stun := 0  # ticks of being thrown about: hardly any grip or steering
	var lunge := 0  # ticks left of a step into a blow
	var plunge := 0  # ticks since diving at the ground, blade first
	var angel := 0  # ticks left of lying in the snow

	func wing_flags() -> int:
		return skim | int(flaring) << 4

	func pack() -> Array:
		return [
			snappedf(pos.x, 0.0001), snappedf(pos.y, 0.0001), snappedf(pos.z, 0.0001),
			snappedf(vel.x, 0.0001), snappedf(vel.y, 0.0001), snappedf(vel.z, 0.0001),
			snappedf(facing, 0.0001),
			int(grounded) | int(on_ice) << 1 | int(sliding) << 2 | int(flying) << 3 | int(windrun) << 4 | int(can_shorten) << 5 | wing_flags() << 6,
			coyote, jump_buffer, held, snappedf(breath, 0.001), air_jumps, dash, snappedf(lift, 0.0001), mount, cast,
			who, snappedf(turn, 0.0001), snappedf(tip, 0.0001), flap, stun, charms, slide_buffer, aid, tailwind, lunge, plunge, angel,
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
		s.can_shorten = f & 32 != 0
		s.skim = f >> 6 & 15
		s.flaring = f >> 10 & 1 != 0
		s.held = int(a[10])
		s.breath = a[11]
		s.air_jumps = int(a[12])
		s.dash = int(a[13])
		s.lift = a[14]
		s.mount = int(a[15])
		s.cast = int(a[16])
		s.who = int(a[17])
		s.turn = a[18]
		s.tip = a[19]
		s.flap = int(a[20])
		s.stun = int(a[21])
		s.charms = int(a[22]) if a.size() > 22 else 0
		s.slide_buffer = int(a[23]) if a.size() > 23 else 0
		s.aid = int(a[24]) as Aid if a.size() > 24 else Aid.NONE
		s.tailwind = int(a[25]) if a.size() > 25 else 0
		s.lunge = int(a[26]) if a.size() > 26 else 0
		s.plunge = int(a[27]) if a.size() > 27 else 0
		s.angel = int(a[28]) if a.size() > 28 else 0
		# The wire carries decimals. Restore the exact same Vector3 rounding as the
		# live tick, or a single float bit can change the next contact on a seam.
		s.settle()
		return s

	## What a tick leaves behind is exactly what a snapshot can carry. Otherwise whoever is corrected starts again from rounded numbers,
	## and on uneven ground a hair's difference grows into the next correction.
	func settle() -> void:
		pos = pos.snappedf(0.0001)
		vel = vel.snappedf(0.0001)
		facing = snappedf(facing, 0.0001)
		breath = snappedf(breath, 0.001)
		lift = snappedf(lift, 0.0001)
		turn = snappedf(turn, 0.0001)
		tip = snappedf(tip, 0.0001)

	func copy() -> MotorState:
		return unpack(pack())

	func differs(o: MotorState) -> bool:
		return pos.distance_squared_to(o.pos) > 0.0004 or vel.distance_squared_to(o.vel) > 0.01 \
			or sliding != o.sliding or grounded != o.grounded or flying != o.flying or dash != o.dash or mount != o.mount \
			or aid != o.aid or tailwind != o.tailwind or lunge != o.lunge or plunge != o.plunge or absi(angel - o.angel) > 2 or absf(breath - o.breath) > 0.5


# A second, slightly smaller capsule ignores ordinary surface contact. Its geometry never changes.
static var _inner := _capsule(0.012)


static func _capsule(inset: float) -> CapsuleShape3D:
	var capsule := CapsuleShape3D.new()
	capsule.radius = Config.CAPSULE_RADIUS - inset
	capsule.height = Config.CAPSULE_HEIGHT - 2.0 * inset
	return capsule


static func make_body() -> CharacterBody3D:
	var body := CharacterBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = _capsule(0.0)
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
	var fx := _advance(body, s, move, yaw, pitch, buttons)
	if not s.flying or s.mount:
		s.skim = 0
		s.flaring = false
		s.tailwind = 0
	s.settle()
	return fx


static func _advance(body: CharacterBody3D, s: MotorState, move: Vector2, yaw: float, pitch: float, buttons: int) -> int:
	var fx := 0
	_steepest = deg_to_rad(Beasts.ride(s.mount).climb) if s.mount and Beasts.ride(s.mount).has("climb") else FLOOR_ANGLE
	body.floor_max_angle = _steepest
	var pressed := buttons & ~s.held
	s.held = buttons
	if move.length_squared() > 1.0:
		move = move.normalized()
	var wish := Vector3(move.x, 0.0, move.y).rotated(Vector3.UP, yaw)
	var aiming := buttons & (Config.B_AIM | Config.B_FIRE) != 0
	var was_grounded := s.grounded
	var fall_speed := -s.vel.y

	s.jump_buffer = GRACE_TICKS if pressed & Config.B_JUMP else maxi(s.jump_buffer - 1, 0)
	s.slide_buffer = maxi(s.slide_buffer - 1, 0)
	s.coyote = GRACE_TICKS if s.grounded else maxi(s.coyote - 1, 0)
	if s.dash < 0:
		s.dash += 1
	s.cast = maxi(s.cast - 1, 0)
	s.stun = maxi(s.stun - 1, 0)
	s.lunge = maxi(s.lunge - 1, 0)
	var stirs := move.length_squared() > 0.02 or not s.grounded or s.mount != NO_MOUNT or s.flying or s.stun > 0 or buttons & (Config.B_AIM | Config.B_FIRE) != 0
	if s.angel > 0:
		s.angel = 0 if stirs or pressed != 0 else s.angel - 1
	elif pressed == Config.B_ANGEL and not stirs and not s.on_ice and s.vel.length_squared() < 0.4:
		s.angel = ANGEL_TICKS
	if s.grounded:
		s.air_jumps = Kit.of(s.who, "air_jumps")
	if not s.windrun:
		s.breath = minf(s.breath + (BREATH_GROUND if s.grounded else BREATH_AIR) * float(Kit.of(s.who, "breath")), BREATH_MAX)

	if s.cast == 0 and pressed & (Config.B_SPELL_A | Config.B_SPELL_B):
		var second := pressed & Config.B_SPELL_A == 0
		var spell := Kit.spell(s.who, second)
		var moves: bool = Kit.spell_id(s.who, second) == "frostline"
		if s.breath >= spell.cost and not (moves and s.mount != NO_MOUNT):
			s.breath -= spell.cost
			s.cast = spell.rest
			fx |= FX_SPELL_B if second else FX_SPELL_A
			if moves:
				fx |= FX_DASH
				s.sliding = false
				s.flying = false
				s.dash = FROSTLINE_TICKS
				s.vel = (wish.normalized() if wish.length_squared() > 0.04 else Vector3.FORWARD.rotated(Vector3.UP, yaw)) * FROSTLINE_SPEED
	if s.plunge > 0:
		return fx | _plunge(body, s)
	if s.mount != NO_MOUNT:
		s.can_shorten = false
		s.slide_buffer = 0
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
	if s.can_shorten and (s.vel.y <= HOP_SPEED or not buttons & Config.B_JUMP):
		s.vel.y = minf(s.vel.y, HOP_SPEED)
		s.can_shorten = false
	if s.jump_buffer > 0:
		if s.coyote > 0 and not s.flying:
			if s.dash > 0:
				s.dash = -DASH_COOLDOWN
			var boost := s.grounded and s.aid == Aid.BOOST
			s.vel.y = BOOST_SPEED if boost else JUMP_SPEED
			s.can_shorten = not boost
			s.aid = Aid.NONE
			s.jump_buffer = 0
			s.coyote = 0
			s.sliding = false
			jumped = true
			fx |= FX_JUMP
		elif pressed & Config.B_JUMP and s.flying:
			s.jump_buffer = 0
			if s.breath >= COST_FLAP:
				s.breath -= COST_FLAP
				s.flap = FLAP_TICKS
				fx |= FX_FLAP
		elif pressed & Config.B_JUMP and _landing_soon(body, s):
			pass  # keep the press for the ground instead of spending a Snowstep
		elif pressed & Config.B_JUMP and s.air_jumps > 0 and s.breath >= COST_AIR_JUMP:
			s.can_shorten = false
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
	var dash_cost := COST_DASH * (ICE_DASH_COST if frost else 1.0) * float(Kit.of(s.who, "dash"))
	if pressed & Config.B_DASH and s.dash == 0 and s.breath >= dash_cost:
		s.breath -= dash_cost
		s.sliding = false
		fx |= FX_DASH
		if s.flying:
			fx |= FX_AIR_DASH
			s.dash = -DASH_COOLDOWN
			s.vel += _heading(s, yaw, pitch) * 9.0
			s.tip = 0.0
		else:
			s.dash = DASH_TICKS
			var dir := wish.normalized() if wish.length_squared() > 0.04 else Vector3.FORWARD.rotated(Vector3.UP, yaw)
			s.vel = dir * DASH_SPEED * (ICE_DASH if frost else 1.0)

	if pressed & Config.B_SLIDE and not s.flying:
		s.slide_buffer = maxi(s.dash + 2, GRACE_TICKS)
	if s.flying:
		_fly(body, s, move, yaw, pitch)
	elif s.dash > 0:
		s.dash -= 1
		s.vel.y = 0.0 if not s.grounded else -2.0
		if s.dash == 0:
			s.dash = -DASH_COOLDOWN
			s.windrun = move.length() > 0.6
			var flat := Vector3(s.vel.x, 0.0, s.vel.z).limit_length(WINDRUN * (ICE_DASH if s.on_ice else 1.0))
			s.vel = Vector3(flat.x, s.vel.y, flat.z)
	else:
		fx |= _walk(body, s, wish, move.length(), buttons)
		if not jumped and s.grounded:
			s.vel.y = minf(s.vel.y, 0.0)
		s.vel.y = maxf(s.vel.y - GRAVITY * (FALL_WEIGHT if s.vel.y < 0.0 and not s.grounded else 1.0) * Config.DT, FALL_LIMIT)
		if not s.grounded and s.vel.y < 3.0 and s.stun == 0 and wish.length_squared() > 0.25 and _mantle(body, s, wish.normalized()):
			fx |= FX_LEDGE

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


## High enough over the ground, on nobody's back, to dive at it.
static func aloft(body: CharacterBody3D, s: MotorState) -> bool:
	return not s.grounded and s.mount == NO_MOUNT and s.plunge == 0 and body.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(
		s.pos + Vector3.UP * 0.5, s.pos + Vector3.DOWN * PLUNGE_HEIGHT, Config.LAYER_WORLD)).is_empty()


## What a blow does to the feet: a step into it, or everything into coming down.
static func throw_into(s: MotorState, move: int, yaw: float, pitch: float) -> void:
	if move == Weapon.PLUNGE:
		s.flying = false
		s.lift = 0.0
		s.windrun = false
		s.can_shorten = false
		s.plunge = 1
		s.dash = mini(s.dash, 0)
		s.vel = Aim.direction(yaw, clampf(pitch, -1.35, -0.5)) * PLUNGE_SPEED
	elif s.grounded and s.mount == NO_MOUNT:
		s.lunge = LUNGE_TICKS + (4 if move in [Weapon.OVERHEAD, Weapon.THRUST] else 0)


static func _plunge(body: CharacterBody3D, s: MotorState) -> int:
	var before := s.pos
	s.plunge += 1
	s.jump_buffer = 0
	_move(body, s, false)
	if s.grounded:
		s.plunge = 0
		s.vel = Vector3(s.vel.x, 0.0, s.vel.z).limit_length(WALK)
		return FX_PLUNGE | FX_LAND_HARD
	if s.plunge > PLUNGE_LONGEST or s.stun > 0 or s.pos.distance_to(before) < 0.05:
		s.plunge = 0  # caught on something: an ordinary fall from here
	return 0


static func _landing_soon(body: CharacterBody3D, s: MotorState) -> bool:
	if s.vel.y >= 0.0:
		return false
	var time := (GRACE_TICKS - 1) * Config.DT
	var travel := s.vel * time + Vector3.DOWN * (0.5 * GRAVITY * FALL_WEIGHT * time * time)
	var hit := KinematicCollision3D.new()
	return body.test_move(Transform3D(Basis.IDENTITY, s.pos), travel, hit) and hit.get_normal().y >= cos(FLOOR_ANGLE)


## A wall in the face, an edge within reach of the hands and room to stand on it: up and over.
static func _mantle(body: CharacterBody3D, s: MotorState, dir: Vector3) -> bool:
	var space := body.get_world_3d().direct_space_state
	var chest := s.pos + Vector3.UP * 0.55
	var wall := space.intersect_ray(PhysicsRayQueryParameters3D.create(chest, chest + dir * 0.75, Config.LAYER_WORLD))
	if wall.is_empty() or absf(wall.normal.y) > 0.4 or dir.dot(wall.normal) > -0.5:
		return false
	var over := s.pos + dir * 0.85 + Vector3.UP * (MANTLE_UP + 0.1)
	var top := space.intersect_ray(PhysicsRayQueryParameters3D.create(over, over + Vector3.DOWN * (MANTLE_UP - 0.35), Config.LAYER_WORLD))
	if top.is_empty() or top.normal.y < cos(FLOOR_ANGLE):
		return false
	if not space.intersect_ray(PhysicsRayQueryParameters3D.create(top.position + Vector3.UP * 0.1, top.position + Vector3.UP * (Config.CAPSULE_HEIGHT + 0.1), Config.LAYER_WORLD)).is_empty():
		return false
	s.vel.y = sqrt(2.0 * GRAVITY * (top.position.y - s.pos.y + 0.22))
	s.vel.x = dir.x * 2.4
	s.vel.z = dir.z * 2.4
	return true


## Something hit this person hard. Boden stands where others fly.
static func push(s: MotorState, by: Vector3, ticks := 22) -> void:
	var share: float = Kit.of(s.who, "push")
	if share <= 0.0:
		return
	s.vel += by * share
	s.stun = ticks
	s.can_shorten = false
	s.slide_buffer = 0
	s.windrun = false
	s.sliding = false
	if by.y > 1.0:
		s.grounded = false
	if s.dash > 0:
		s.dash = -DASH_COOLDOWN


## Looks for a ledge in the way that the jump alone would miss, and gives exactly the push that lands on it.
static func _snowstep(body: CharacterBody3D, s: MotorState, dir: Vector3) -> bool:
	var space := body.get_world_3d().direct_space_state
	var up: float = LEDGE_UP + float(Kit.of(s.who, "ledge"))
	for reach: float in [0.8, 1.6, 2.5, LEDGE_REACH]:
		var above := s.pos + dir * reach + Vector3.UP * (up + 0.5)
		if not space.intersect_ray(PhysicsRayQueryParameters3D.create(s.pos + Vector3.UP * 1.0, s.pos + Vector3.UP * (up + 0.5), Config.LAYER_WORLD)).is_empty():
			return false  # something overhead
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(above, above + Vector3.DOWN * up, Config.LAYER_WORLD))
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
	s.air_jumps = Kit.of(s.who, "air_jumps")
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
	var way := Beasts.ride(s.mount)
	var winged := way.has("air")
	if winged and s.flying:
		_fly_owl(s, move, yaw, pitch, buttons)
		if s.dash == 0 and buttons & (Config.B_JUMP | Config.B_SPRINT):
			s.dash = -int(way.beat)
			s.lift = minf(maxf(s.lift, 0.0) + (float(way.lift) if buttons & Config.B_JUMP else 2.0), LIFT_MAX)
			fx |= FX_FLAP
	elif winged:
		s.vel.x = move_toward(s.vel.x, wish.x * WALK, SNOW_ACCEL * Config.DT)
		s.vel.z = move_toward(s.vel.z, wish.z * WALK, SNOW_ACCEL * Config.DT)
		s.vel.y = maxf(s.vel.y - GRAVITY * Config.DT, FALL_LIMIT)
		if s.jump_buffer > 0 or not s.grounded and s.vel.y < -4.0:
			s.jump_buffer = 0
			s.flying = true
			s.lift = LIFT_MAX
			s.vel = Vector3.FORWARD.rotated(Vector3.UP, yaw) * maxf(Vector2(s.vel.x, s.vel.z).length(), 8.0) + Vector3.UP * s.lift
			s.turn = 0.0
			s.tip = 0.0
			s.dash = -int(way.beat)
			leaving = true
			fx |= FX_WINGS | FX_FLAP
	else:
		var flat := Vector3(s.vel.x, 0.0, s.vel.z)
		var speed := flat.length()
		var heading := Vector3(sin(s.facing), 0.0, cos(s.facing))
		var top := (float(way.gallop) if buttons & Config.B_SPRINT else float(way.run) if move.length() > 0.6 else float(way.walk)) * minf(move.length() * 1.2, 1.0)
		if buttons & Config.B_AIM:
			top = minf(top, way.run)
		if s.grounded:
			if wish.length_squared() > 0.04:
				var angle := heading.signed_angle_to(wish.normalized(), Vector3.UP)
				var limit := lerpf(6.0, way.turn, clampf(speed / float(way.gallop), 0.0, 1.0)) * Config.DT
				s.facing = wrapf(s.facing + clampf(angle, -limit, limit), -PI, PI)
				heading = Vector3(sin(s.facing), 0.0, cos(s.facing))
				if absf(angle) > 2.0:
					top = 0.0  # turns on the spot instead of sliding backwards
			speed = move_toward(speed, top, (float(way.gather) if top > speed else float(way.stop)) * Config.DT)
			flat = heading * speed
		s.vel.x = flat.x
		s.vel.z = flat.z
		if s.jump_buffer > 0 and s.coyote > 0 and way.jump > 0.0:
			s.jump_buffer = 0
			s.coyote = 0
			s.vel.y = way.jump
			leaving = true
			fx |= FX_JUMP
		else:
			s.vel.y = maxf((minf(s.vel.y, 0.0) if s.grounded else s.vel.y) - GRAVITY * Config.DT, FALL_LIMIT)
	_move(body, s, leaving or s.vel.y > 0.5)
	if s.grounded and not was_grounded:
		fx |= FX_LAND_HARD if fall_speed > 13.0 else FX_LAND
		s.flying = false
		s.lift = 0.0
	if winged:
		var flat_vel := Vector3(s.vel.x, 0.0, s.vel.z)
		if flat_vel.length_squared() > 0.09:
			s.facing = rotate_toward(s.facing, atan2(flat_vel.x, flat_vel.z), TURN_RATE * Config.DT)
	return fx


## Whatever has wings holds height by itself, climbs when asked and stoops like a stone when you look down.
static func _fly_owl(s: MotorState, move: Vector2, yaw: float, pitch: float, buttons: int) -> void:
	var air := s.vel - Vector3.UP * s.lift
	var heading := air.normalized() if air.length() > 1.0 else Aim.direction(yaw, pitch)
	var way := Beasts.ride(s.mount)
	var speed := clampf(air.length(), FLY_MIN, way.most)
	var goal := Aim.direction(yaw - move.x * 0.85, clampf(pitch + 0.12, -1.15, 0.6))
	heading = _swing(s, heading, goal, 2.53)
	speed -= heading.y * (18.0 if heading.y < 0.0 else 4.2) * Config.DT
	var want: float = way.cruise * (1.35 if buttons & Config.B_SPRINT else 1.0)
	if move.y > 0.3:
		want = FLY_MIN
	speed = move_toward(speed, want, (9.0 if move.y > 0.3 else 3.0) * Config.DT)
	s.lift = _ease(s.lift, _rising_air(s, 0.0), 2.2)
	if s.pos.y > CEILING * 1.5:
		s.lift = minf(s.lift, -2.0)
	s.vel = heading * clampf(speed, FLY_MIN, way.most) + Vector3.UP * s.lift


## Swings the nose toward `goal` the way a wing does: a turn builds up, holds and dies away. It turns round the vertical and tips up or
## down, never over the top, so turning about can't lead through the ground.
static func _swing(s: MotorState, heading: Vector3, goal: Vector3, limit: float) -> Vector3:
	var flat := Vector2(heading.x, heading.z)
	var from := atan2(-heading.x, -heading.z) if flat.length_squared() > 0.0001 else atan2(-goal.x, -goal.z)
	var up := asin(clampf(heading.y, -1.0, 1.0))
	var turn := clampf(angle_difference(from, atan2(-goal.x, -goal.z)) * FLY_EAGER, -limit, limit)
	var tip := clampf((asin(clampf(goal.y, -1.0, 1.0)) - up) * TIP_EAGER, -limit, limit)
	s.turn = _ease(s.turn, turn, FLY_SETTLE)
	s.tip = _ease(s.tip, tip, TIP_SETTLE)
	return Aim.direction(from + s.turn * Config.DT, clampf(up + s.tip * Config.DT, -1.3, 1.1))


static func _ease(from: float, to: float, rate: float) -> float:
	return lerpf(to, from, exp(-rate * Config.DT))


## Strongest in the middle, fading to nothing at the rim and the top, so flying in and out is a swell and not a step.
static func _rising_air(s: MotorState, otherwise: float) -> float:
	var best := 0.0
	for columns: Array[Array] in [updrafts, moving_air]:
		for u in columns:
			var base: Vector3 = u[0]
			var high: float = (s.pos.y - base.y) / u[2]
			if high < 1.0 and s.pos.y > base.y - 3.0:
				var off: float = Vector2(s.pos.x - base.x, s.pos.z - base.z).length() / (u[1] * float(Kit.of(s.who, "glide")))
				if off < 1.15:
					best = maxf(best, (1.0 - smoothstep(0.6, 1.15, off)) * (1.0 - smoothstep(0.82, 1.0, high)))
	return lerpf(otherwise, UPDRAFT_LIFT, best) if best > 0.0 else otherwise


static func _open_wings(s: MotorState) -> int:
	s.flying = true
	s.can_shorten = false
	s.coyote = 0
	s.slide_buffer = 0
	s.sliding = false
	s.windrun = false
	if s.dash > 0:
		s.dash = -DASH_COOLDOWN
	s.lift = maxf(s.lift, clampf(s.vel.y, -4.0, LIFT_MAX))
	s.vel.y = s.lift - _sink(s)  # the wing starts level, whatever the body was doing
	s.turn = 0.0
	s.tip = 0.0
	s.flap = 0
	return FX_WINGS


static func _heading(s: MotorState, yaw: float, pitch: float) -> Vector3:
	var air := s.vel - Vector3.UP * (s.lift - _sink(s))
	return air.normalized() if air.length() > 1.0 else Aim.direction(yaw, pitch)


static func _sink(s: MotorState) -> float:
	return FLY_SINK * float(Kit.of(s.who, "sink")) * (0.72 if s.charms & Kit.RELICS.owl_feather.charm else 1.0)


static func _fly(body: CharacterBody3D, s: MotorState, move: Vector2, yaw: float, pitch: float) -> void:
	var sink := _sink(s)
	var air := s.vel - Vector3.UP * (s.lift - sink)
	var speed := clampf(air.length(), FLY_MIN, FLY_MAX)
	var heading := _heading(s, yaw, pitch)
	var was_down := heading.y
	var under := body.get_world_3d().direct_space_state.intersect_ray(
		PhysicsRayQueryParameters3D.create(s.pos + Vector3.UP * 0.5, s.pos + Vector3.DOWN * CUSHION, Config.LAYER_WORLD))
	var height := CUSHION if under.is_empty() else clampf(s.pos.y - under.position.y, 0.0, CUSHION)
	var flare := smoothstep(0.3, 1.0, move.y) * (1.0 - smoothstep(3.0, CUSHION, height))
	s.flaring = flare > 0.3
	# The camera looks slightly down at rest, so level flight sits a little below the view centre.
	var angle := clampf(pitch + 0.12, -1.1, 0.75)
	# The fast wing bites and rounds out a dive. As braking takes the speed away the nose settles again.
	var round_out := lerpf(-0.07, 0.07, smoothstep(FLY_CRUISE, 24.0, speed))
	var goal := Aim.direction(yaw - move.x * 0.75, lerpf(angle, maxf(angle, round_out), flare))
	var limit := lerpf(FLY_TURN, 2.15, smoothstep(FLY_CRUISE, FLY_MAX, speed))
	heading = _swing(s, heading, goal, limit * (0.35 if s.stun > 0 else 1.0))
	# A shallow, fast pass traps air under both wings. Reuse the landing probe, even for the spray.
	var skim := 0.0
	if height < 2.4 and speed > 16.0 and under.normal.y > 0.85:
		skim = smoothstep(16.0, 24.0, speed) * (1.0 - smoothstep(0.6, 2.4, height)) * (1.0 - smoothstep(0.12, 0.4, absf(heading.y)))
	s.skim = 1 + roundi(height / SKIM_STEP) if skim > 0.08 else 0
	speed -= (heading.y + was_down) * 0.5 * FLY_GRAVITY * Config.DT
	var cruise: float = FLY_CRUISE * float(Kit.of(s.who, "glide"))
	# A friend's wake pays for drag and banking. Climbing and flaring still spend speed.
	if s.aid != Aid.WAKE or speed < cruise:
		speed = move_toward(speed, cruise, (0.6 + maxf(speed - cruise, 0.0) * FLY_DRAG) * Config.DT)
	if s.aid != Aid.WAKE:
		speed -= absf(s.turn) * 0.45 * Config.DT
	if s.tailwind > 0:
		if s.aid != Aid.WAKE or move.y > 0.3 or s.stun:
			s.tailwind = 0
		else:
			# Ease in and out along the follower's own heading. No steering, dash attack or relay.
			var left := smoothstep(0, TAILWIND_TICKS, s.tailwind)
			s.tailwind -= 1
			speed += TAILWIND_SPEED * (left - smoothstep(0, TAILWIND_TICKS, s.tailwind))
	if move.y > 0.3:  # pull back to flare
		speed = _ease(speed, FLY_MIN, 1.3 * move.y)
	if s.flap > 0:
		s.flap -= 1
		s.lift = minf(s.lift + FLAP_LIFT / FLAP_TICKS, LIFT_MAX)
		speed += FLAP_THRUST / FLAP_TICKS
	else:
		var slow := 1.0 - smoothstep(FLY_MIN + 0.5, FLY_MIN + 3.0, speed)
		var target := _rising_air(s, -5.0 * slow * smoothstep(-0.5, 0.0, heading.y))  # too slow to hold: mushes down until the nose drops
		if s.aid == Aid.WAKE and slow < 1.0:
			target = maxf(target, sink * (1.0 - slow) - 5.0 * slow)
		if height < CUSHION and heading.y > -0.45:
			# Leave a little sink even at ground level so the wing settles instead of hovering.
			var cushion := (0.75 - 0.55 * flare) * (1.0 - height / CUSHION)
			# A stalled wing gets no climb out of a raised nose either, or it would hang over the snow for good.
			var stall := slow * (1.0 - flare) * (1.2 + maxf(heading.y, 0.0) * speed)
			target = maxf(target, sink * lerpf(cushion, 0.95, skim * (1.0 - flare)) - stall)
		s.lift = _ease(s.lift, target, 5.5 if target > s.lift else 1.9)
	if s.pos.y > CEILING:
		s.lift = minf(s.lift, _ease(s.lift, -2.0, 2.0))
	speed = clampf(speed, FLY_MIN, FLY_MAX)
	s.vel = heading * speed + Vector3.UP * (s.lift - sink)


static func _walk(body: CharacterBody3D, s: MotorState, wish: Vector3, stick: float, buttons: int) -> int:
	var fx := 0
	var flat := Vector3(s.vel.x, 0.0, s.vel.z)
	var speed := flat.length()
	if s.slide_buffer > 0 and (s.grounded or s.sliding):
		s.slide_buffer = 0
		if s.sliding:
			s.sliding = false
		elif speed > SLIDE_MIN_SPEED:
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
		var top := WINDRUN * (ICE_DASH if s.on_ice else 1.0) if s.windrun else _target_speed(buttons, stick, float(Kit.of(s.who, "sprint")))
		if s.on_ice and not s.windrun and top > AIM_SPEED and top > WALK:
			top *= ICE_PACE
		if s.grounded and stick > 0.1:
			var normal := _floor_probe(body, s)
			top *= clampf(1.0 + (normal.x * wish.x + normal.z * wish.z) * SLOPE_PACE / maxf(stick, 0.1), 0.72, 1.25)
		if s.lunge > 0 and s.grounded and stick > 0.3:
			top = maxf(top, LUNGE_SPEED)
		flat = _run(s, flat, wish, top)
	s.vel.x = flat.x
	s.vel.z = flat.z
	return fx


static func _target_speed(buttons: int, stick: float, quick: float) -> float:
	if buttons & (Config.B_AIM | Config.B_FIRE):
		return AIM_SPEED
	if buttons & Config.B_WALK:
		return WALK
	if buttons & Config.B_SPRINT:
		return SPRINT * quick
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
	if s.stun > 0:
		rate = minf(rate, 7.0)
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
		var slope := downhill.dot(heading)
		var friction := SLIDE_FRICTION_ICE if s.on_ice else SLIDE_FRICTION_SNOW
		# The runners skim over the snow once gravity takes hold.
		friction *= 1.0 - 0.5 * smoothstep(0.0, 4.0, slope)
		speed += (slope - friction * float(Kit.of(s.who, "slide"))) * Config.DT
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
	# A capsule can come to rest a hair inside a facet, and then every direction is refused, jumping included.
	# It may still be pushed up by less than a tenth of a millimetre, so ask whether it got anywhere, not whether it moved at all.
	var from := start
	if s.vel.length_squared() > 0.01 and body.global_position.distance_to(start) < s.vel.length() * Config.DT * 0.05:
		var retry := Vector3.UP * 0.002
		# A wall meeting a slope can squeeze the capsule much deeper. Only lift out
		# of a measured overlap, and only if the whole capsule fits above it.
		if body.get_slide_collision_count() > 0:
			var hit := body.get_last_slide_collision()
			if hit.get_depth() > retry.y and hit.get_normal().y > 0.0:
				# Depth is measured along the contact normal, not straight up.
				var rise := minf(hit.get_depth() / hit.get_normal().y, Config.CAPSULE_RADIUS * 0.5)
				var above := Transform3D(Basis.IDENTITY, start + Vector3.UP * rise)
				if not body.test_move(above, Vector3.ZERO, null, body.safe_margin, true):
					retry.y = rise
			if body.get_slide_collision_count() == body.max_slides and body.is_on_wall():
				# Lifting alone leaves the capsule caught on a steep facet, e.g. of a floe: out of it the way it faces.
				var normal := hit.get_normal()
				retry += Vector3(normal.x, 0, normal.z) * (clampf(hit.get_depth(), 0.0, 0.03) + 0.002)
		from = start + retry
		body.global_position = from
		body.velocity = s.vel
		body.move_and_slide()

	# On ground that rises even a little, the body refuses to slide along a wall it leans on. Give it the way along.
	if was_grounded and body.is_on_wall() and absf(body.get_wall_normal().y) < 0.2:
		var wall := Vector3(body.get_wall_normal().x, 0.0, body.get_wall_normal().z).normalized()
		var along := Vector3(s.vel.x, 0.0, s.vel.z).slide(wall)
		var enough := along.length() * Config.DT * 0.5
		if along.length() > 0.5 and _strode(body, start) < enough:
			body.global_position = start + wall * 0.002
			body.velocity = along + Vector3.UP * s.vel.y
			body.move_and_slide()
			if _strode(body, start) < enough:  # a corner: what the first wall allows, a step up perhaps, counts again
				body.global_position = from
				body.velocity = s.vel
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

	var normal := _guard(body, start)
	# A stone leaning over rising snow pins the capsule down instead of up.
	# When all slides failed, ease sideways out of that contact only into a clear spot.
	if body.get_slide_collision_count() == body.max_slides and body.global_position.distance_to(start) < 0.001:
		var hit := body.get_last_slide_collision()
		if hit.get_depth() > 0.002 and hit.get_normal().y < 0.0:
			var away := hit.get_normal().slide(Vector3.UP).normalized()
			var clear := start + away * minf(hit.get_depth(), 0.03) + Vector3.UP * 0.02
			if not body.test_move(Transform3D(Basis.IDENTITY, clear), Vector3.ZERO, null, body.safe_margin, true):
				body.global_position = clear
	if normal != Vector3.ZERO:
		held_up = normal.y >= cos(_steepest)
		if not held_up and body.velocity.dot(normal) < 0.0:
			body.velocity = body.velocity.slide(normal)
	s.grounded = (body.is_on_floor() or held_up) and not leaving
	s.vel = body.velocity
	s.pos = body.global_position
	if s.grounded:
		s.vel.y = 0.0
	_floor_probe(body, s)


static func _strode(body: CharacterBody3D, start: Vector3) -> float:
	return Vector2(body.global_position.x - start.x, body.global_position.z - start.z).length()


## A fast glide can finish a slide inside a thin roof or the back of a cliff triangle.
## Keep the clear part of the step and take only the velocity into the obstruction away.
static func _guard(body: CharacterBody3D, start: Vector3) -> Vector3:
	var travel := body.global_position - start
	if travel.is_zero_approx():
		return Vector3.ZERO
	var space := body.get_world_3d().direct_space_state
	var query := PhysicsShapeQueryParameters3D.new()
	query.collision_mask = Config.LAYER_WORLD
	query.shape = _inner
	var up := Vector3.UP * (Config.CAPSULE_HEIGHT * 0.5)
	var centre := start + up
	var face := Vector3.ZERO
	query.transform.origin = body.global_position.snappedf(0.0001) + up
	if space.intersect_shape(query, 1).is_empty():
		# Even a short step can cross a triangle under a cliff overhang.
		# Here the ray may be the only query that returns a contact normal.
		var wall := space.intersect_ray(PhysicsRayQueryParameters3D.create(centre, query.transform.origin, Config.LAYER_WORLD))
		if wall.is_empty():
			return Vector3.ZERO
		face = wall.normal
		travel = wall.position - centre
		query.transform.origin = wall.position
	var contact := space.get_rest_info(query)
	# At the foot of a slope keep the horizontal stride. Sliding back down
	# the contact normal here would cancel the next tick's acceleration.
	if not contact.is_empty() and contact.normal.y >= cos(_steepest):
		var above := body.global_position + Vector3.UP * 0.16
		query.transform.origin = above + up
		if space.intersect_shape(query, 1).is_empty():
			query.motion = Vector3.DOWN * 0.16
			var fraction := space.cast_motion(query)[0]
			var floor_ := above + query.motion * fraction + Vector3.UP * 0.013
			query.motion = Vector3.ZERO
			query.transform.origin = floor_.snappedf(0.0001) + up
			if _clear_path(space, centre, query):
				body.global_position = floor_
				return contact.normal
	query.transform.origin = centre
	if not space.intersect_shape(query, 1).is_empty():
		# A wing already brushing a wall can slip deeper in a single tick.
		# Let it keep descending along the face if the entire slide is clear.
		if not contact.is_empty() and travel.dot(contact.normal) < 0.0:
			var along: Vector3 = start + travel.slide(contact.normal) + contact.normal * 0.025
			query.transform.origin = along.snappedf(0.0001) + up
			if _clear_path(space, centre, query):
				body.global_position = along
				return contact.normal
		return Vector3.ZERO  # leave recovery from an existing overlap to move_and_slide
	var clear := start
	var blocked := start + travel
	for i in 8:
		var mid := clear.lerp(blocked, 0.5).snappedf(0.0001)
		query.transform.origin = mid + up
		if _clear_path(space, centre, query):
			clear = mid
		else:
			blocked = mid
	query.transform.origin = blocked + up
	var fallback: Vector3 = contact.get("normal", face if face != Vector3.ZERO else -travel.normalized())
	var normal: Vector3 = space.get_rest_info(query).get("normal", fallback)
	if travel.dot(normal) > 0.0:
		normal = -normal
	# Keep the rest of the slide, e.g. a Frost Dash along the ice.
	var slide := clear + (start + travel - clear).slide(normal) + normal * 0.013
	query.transform.origin = slide.snappedf(0.0001) + up
	var clean := _clear_path(space, centre, query)
	if travel.y > 0.0 and (not clean or normal.dot(travel.normalized()) < -0.99):
		# No face to slide along. Whoever jumps with the stick held against a ledge keeps the jump and loses only the way forward.
		var back := -Vector3(travel.x, 0, travel.z).normalized()
		var rise := start + Vector3.UP * travel.y + back * 0.013
		query.transform.origin = rise.snappedf(0.0001) + up
		if back != Vector3.ZERO and _clear_path(space, centre, query):
			body.global_position = rise
			return back
	if not clean:
		# A second face meets the first. Leave a little room to steer away from the seam.
		normal = Vector3.UP if body.is_on_floor() and body.is_on_wall() else -travel.normalized()
		slide = clear + normal * 0.013
		query.transform.origin = slide.snappedf(0.0001) + up
		if not _clear_path(space, centre, query):
			slide = clear
	body.global_position = slide
	return normal


## Check each proposed slide against the other face of a seam too.
static func _clear_path(space: PhysicsDirectSpaceState3D, centre: Vector3, query: PhysicsShapeQueryParameters3D) -> bool:
	return space.intersect_shape(query, 1).is_empty() and space.intersect_ray(
		PhysicsRayQueryParameters3D.create(centre, query.transform.origin, Config.LAYER_WORLD)).is_empty()


## Steps, sills and planks. The round capsule meets a low edge as a wall, so look for a floor just past it and rise to that.
static func _try_step(body: CharacterBody3D, start: Vector3, wanted: Vector3) -> bool:
	var travel := Vector3(wanted.x, 0.0, wanted.z) * Config.DT
	if travel.length() < 0.01 or body.get_wall_normal().dot(travel) > -0.0001:
		return false
	var rise := _rise(body, start, travel)
	if rise == 0.0:
		return false
	body.global_position = start + Vector3.UP * rise + travel
	# Down again onto the edge itself: at first only the toes are over it, and all of the step at once is a hop and a drop.
	# Not where it is too steep to stand and there is no way on: the body would slide back again, over and over.
	var down := KinematicCollision3D.new()
	if body.test_move(body.global_transform, Vector3.DOWN * rise, down):
		var edge := body.global_position + down.get_travel()
		if down.get_normal().y >= cos(FLOOR_ANGLE) or _leads_on(body, edge, travel.normalized() * 0.1):
			body.global_position = edge
	body.velocity = Vector3(wanted.x, 0.0, wanted.z)
	return true


## How far up it is onto the floor just past an edge, with room to get there. 0 where there is no such step.
static func _rise(body: CharacterBody3D, start: Vector3, travel: Vector3) -> float:
	var top := _floor_ahead(body, start + travel, travel, STEP_HEIGHT + 0.02)
	if top == Vector3.INF or top.y <= start.y + 0.01:
		return 0.0
	var rise := top.y - start.y + 0.01
	var from := Transform3D(Basis.IDENTITY, start)
	return 0.0 if body.test_move(from, Vector3.UP * rise) or body.test_move(from.translated(Vector3.UP * rise), travel) else rise


## Whether going on from an edge that is too steep to stand on ends on a floor.
static func _leads_on(body: CharacterBody3D, at: Vector3, stride: Vector3) -> bool:
	var down := KinematicCollision3D.new()
	for i in 4:
		var rise := _rise(body, at, stride)
		if rise == 0.0:
			return false
		at += Vector3.UP * rise + stride
		if not body.test_move(Transform3D(Basis.IDENTITY, at), Vector3.DOWN * rise, down) or down.get_normal().y >= cos(FLOOR_ANGLE):
			return true
		at += down.get_travel()
	return false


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
	if hit.is_empty() or (hit.normal as Vector3).angle_to(Vector3.UP) > _steepest:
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
