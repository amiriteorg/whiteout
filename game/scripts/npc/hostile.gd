class_name Hostile
extends CharacterBody3D
## The Still Ones. Server-only behaviour; clients receive position, yaw, state and hp.
##
## A sentinel stands like a statue. Once it has noticed someone it moves only while no player can see it, silently and fast.
## Enough damage (or the relay tone in the finale) wakes it, and then being watched no longer holds it.
## A frostling is small and weak. It hides from nobody, comes straight on in a group, and one good hit throws it off its feet.
## A warden never hides: it walks slowly, throws ice lances, strikes rings of frost out of the ground and wakes the others.
##
## Fairness: nothing hits without a wind-up of at least 0.6 s, a wind-up commits near its end so stepping aside works, and at most
## PACK of them press one person at a time.

enum State { STILL, STALK, AWAKE, WINDUP, STRIKE, RECOVER, THROW, DOWN, SEARCH, STAGGER, FLOORED, CROUCH, LEAP, SECOND, DODGE, FAN, SLAM, HORN, WAKE, KNEEL, HUSHED }

const SPECS := {
	"sentinel": {"hp": 110, "wake_at": 70, "stalk": 6.4, "chase": 5.2, "reach": 2.1, "damage": 28, "sight": 26.0, "height": 1.9, "poise": 60.0},
	"frostling": {"hp": 45, "wake_at": 45, "stalk": 6.0, "chase": 6.0, "reach": 1.7, "damage": 11, "sight": 40.0, "height": 1.55, "poise": 18.0},  # see Pace
	"warden": {"hp": 220, "wake_at": 220, "stalk": 2.2, "chase": 2.6, "reach": 2.6, "damage": 36, "sight": 48.0, "height": 2.3, "poise": 130.0},
	"first": {"hp": 1500, "wake_at": 0, "stalk": 2.1, "chase": 2.1, "reach": 4.6, "damage": 38, "sight": 0.0, "height": 5.0, "girth": 1.0, "poise": 420.0},  # see Listener
	"drifter": {"hp": 70, "wake_at": 0, "stalk": 7.0, "chase": 7.0, "reach": 1.5, "damage": 14, "sight": 0.0, "height": 2.4, "girth": 0.55, "poise": 30.0},  # see Drifter
}
const RADIUS := 0.45
const LEASH := 55.0
const GRUDGE := 600  # ticks for which whoever hurt it is hunted past the leash
const WINDUP_TIME := 0.8
const STRIKE_TIME := 0.35
const RECOVER_TIME := 1.1
const SECOND_TIME := 0.4  # the second cut of a pair the first one announced
const THROW_TIME := 0.9
const THROW_RELEASE := 0.3  # seconds left on the timer when the lance leaves the hand
const THROW_MIN := 7.0
const LANCE_SPEED := 26.0
const FAN_TIME := 1.3
const FAN_RELEASE := 0.4
const SLAM_TIME := 1.4
const SLAM_RELEASE := 0.45
const SLAM_NEAR := 6.5
const HORN_TIME := 1.6
const HORN_RELEASE := 0.6
const CROUCH_TIME := 0.6
const LEAP_TIME := 0.42
const LEAP_SPEED := 12.5
const LUNGE_FROM := 3.6
const LUNGE_TO := 6.8
const DODGE_TIME := 0.45
const STAGGER_TIME := 0.6
const FLOORED_TIME := 1.9  # 0.8 down, 1.1 getting up
const DOWN_TIME := 75.0
const WAKE_TIME := 0.9  # frost cracking off as it straightens; you have that long
const SEARCH_TIME := 9.0
const APART := 4.2  # metres from the player at which those circle
const APART_TICKS := 24  # between two blows at one player, so that each can be seen coming
const PACK := 2  # how many press one player at a time; the rest circle
const CALL := 28.0  # how far one of them passes on what it has seen

## Out on the ice when the party first comes down from the lodge, one of them stands and looks up at the path. Once it has been seen and
## then not been watched for a moment it is gone, back to its own place in the birch wood. Once a game; it never does anything there.
const FIGURE := {"id": 113, "at": Vector3(50, 0, 14), "yaw": -0.15, "seen": 60, "gone": 15, "near": 20.0}

static var pressing := {}  # player id -> how many are striking at them right now; the room clears it every tick
static var hunting := {}  # player id -> ids of everything that is after them, so each can take a side
static var due := {}  # player id -> ticks at which blows meant for them land
static var known := {}  # player id -> [where, tick, seen from]
static var way: Way

var id := 0
var kind := "sentinel"
var spec: Dictionary
var state := State.STILL
var hp := 0
var full := 0
var might := 1.0  # damage scale for the size of the party
var yaw := 0.0
var home := Vector3.ZERO
var home_yaw := 0.0
var timer := 0.0
var throw_cooldown := 2.0
var target_id := -1
var awake := false
static var shows := {}  # player id -> how well they can be seen: a lantern in the dark carries far, a squall hides everybody
var observed := false
var aimed_at := false  # someone's weapon is pointed at it
var active := false
var chill := 0  # ticks of frost left
var hushed_until := 0  # until this tick it stands and does nothing: the First is on its knees
var held_by_stone := 0  # until this tick somebody's Stone Eye still holds it
var history: Array[Vector3] = []  # newest last, one per tick, for lag compensation
var last_known := Vector3.INF  # where it lost someone, or heard a shot
var views := {}  # player id -> yaw, so it can come from behind
var _stuck := 0.0
var _detour := 0.0
var _seen_at := 0  # ticks since the target was last visible
var _poise := 0.0
var _grudge := 0  # until this tick
var _steady := 0.0  # seconds before it can be thrown off balance again
var _shove := Vector3.ZERO
var _lunge_cooldown := 1.0
var _dodge_cooldown := 1.0
var _dodge := Vector3.ZERO
var _called := false
var _hit_in_leap := false
var _drift := Vector3.ZERO  # how fast the target is moving, for leading a throw
var _was := Vector3.INF
var _path := PackedVector3Array()
var _path_at := -1000
var _path_to := Vector3.INF
var _now := 0
var _rng := RandomNumberGenerator.new()


static func create(new_id: int, new_kind: String, at: Vector3, facing: float) -> Hostile:
	var h := Hostile.new()
	h.id = new_id
	h.kind = new_kind
	h.spec = SPECS[new_kind]
	h.full = h.spec.hp
	h.hp = h.full
	h.home = at
	h.home_yaw = facing
	h.yaw = facing
	h.position = at
	if new_id == FIGURE.id:
		h.figure = true
		h.position = FIGURE.at
		h.yaw = FIGURE.yaw
	h._rng.seed = new_id * 7919
	h._side = 1.0 if new_id % 2 == 0 else -1.0
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = RADIUS
	capsule.height = h.spec.height
	shape.shape = capsule
	shape.position.y = capsule.height * 0.5
	h.add_child(shape)
	h.collision_layer = Config.LAYER_NPCS
	h.collision_mask = Config.LAYER_WORLD | Config.LAYER_NPCS
	h.floor_max_angle = PlayerMotor.FLOOR_ANGLE
	h.floor_snap_length = 0.5
	return h


## Fewer people, weaker ones: tuned for three.
func suit(party: int) -> void:
	var share := float(hp) / full
	full = roundi(spec.hp * [0.75, 0.75, 0.9, 1.0, 1.1, 1.2, 1.3][clampi(party, 0, 6)])
	hp = ceili(full * share)
	might = [0.8, 0.8, 0.9, 1.0, 1.0, 1.05, 1.1][clampi(party, 0, 6)]


func attacking() -> bool:
	return state in [State.WINDUP, State.STRIKE, State.CROUCH, State.LEAP, State.SECOND]


## `targets`: id -> feet position, living players and decoys only. `out` collects what the room has to carry out:
## ["strike", id, damage, push], ["throw", from, velocity, damage], ["ring", at], ["horn", at].
func tick(targets: Dictionary, now: int, out: Array[Array]) -> void:
	_now = now
	if figure:
		_stand_there(targets)
		return
	timer = maxf(timer - Config.DT, 0.0)
	var pace := 0.45 if chill > 0 else 1.0
	chill = maxi(chill - 1, 0)
	throw_cooldown = maxf(throw_cooldown - Config.DT * pace, 0.0)
	_lunge_cooldown = maxf(_lunge_cooldown - Config.DT * pace, 0.0)
	_dodge_cooldown = maxf(_dodge_cooldown - Config.DT, 0.0)
	_steady = maxf(_steady - Config.DT, 0.0)
	_poise = maxf(_poise - 18.0 * Config.DT, 0.0)
	var target: Variant = targets.get(target_id)
	if (now + id) % 12 == 0 and state != State.DOWN:
		_look_for(targets)
		target = targets.get(target_id)
	if target != null:
		if _was != Vector3.INF:
			_drift = _drift.lerp(((target - _was) / Config.DT).limit_length(32.0), 0.12)
		_was = target
	else:
		_was = Vector3.INF
		_drift = Vector3.ZERO

	var walk := Vector3.ZERO
	match state:
		State.STILL:
			var back := _flat(home - global_position)
			if target != null:
				_rouse()
			elif last_known != Vector3.INF:
				_enter(State.SEARCH, SEARCH_TIME)
			elif back.length() > 0.8 and not observed:
				walk = _go(home, spec.stalk)
				_face(walk, 6.0)
			elif not observed:
				_face(Vector3(sin(home_yaw), 0, cos(home_yaw)), 2.0)
		State.SEARCH:
			# Goes to where it last knew someone to be, then stands and turns its head. Unwoken, it still can't be seen moving.
			var there := _flat(last_known - global_position) if last_known != Vector3.INF else Vector3.ZERO
			if target != null:
				_rouse()
			elif timer == 0.0 or last_known == Vector3.INF or home.distance_to(last_known) > LEASH:
				last_known = Vector3.INF
				_enter(State.STILL)
			elif observed and _shy():
				_halt()
			elif there.length() > 2.0:
				walk = _go(last_known, (spec.chase if awake else spec.stalk) * 0.7)
				_face(walk, 6.0)
				timer = maxf(timer, 4.0)
			else:
				yaw += sin(now * 0.03 + id) * 1.4 * Config.DT
		State.STALK:
			if target == null:
				_enter(State.SEARCH, SEARCH_TIME)
			elif not observed:
				walk = _approach(target)
			if observed:
				_halt()
		State.AWAKE:
			if target == null:
				_enter(State.SEARCH, SEARCH_TIME)
			else:
				var gap := _flat(target - global_position).length()
				if kind == "warden":
					walk = _command(target, gap)
				elif aimed_at and _dodge_cooldown == 0.0 and gap > 6.0:
					var aside := _flat(target - global_position).normalized().cross(Vector3.UP) * (1.0 if _rng.randf() < 0.5 else -1.0)
					_dodge = aside * 7.0
					_dodge_cooldown = _rng.randf_range(2.2, 4.0)
					_enter(State.DODGE, DODGE_TIME)
				else:
					walk = _approach(target)
		State.DODGE:
			walk = _dodge
			if target != null:
				_face(target - global_position, 9.0)
			if timer == 0.0:
				_enter(State.AWAKE)
		State.WINDUP, State.SECOND:
			var whole := WINDUP_TIME if state == State.WINDUP else SECOND_TIME
			if target != null and timer > whole * 0.4:
				_face(target - global_position, 6.0)  # commits for the last part, so sidestepping works
			if observed and _shy() and _faced(targets):
				_enter(State.STALK)  # held by a look, its arm raised
			elif timer == 0.0:
				var first := state == State.WINDUP
				for pid: int in targets:
					if _in_reach(targets[pid]):
						out.append(["strike", pid, roundi(spec.damage * might * (1.0 if first else 0.7)), _ahead() * (4.0 if first else 6.0)])
				_twice = first and awake and kind == "sentinel" and target != null and _flat(target - global_position).length() < spec.reach * 1.6
				_enter(State.STRIKE, STRIKE_TIME)
		State.STRIKE:
			if timer == 0.0:
				if _twice:
					_twice = false
					_enter(State.SECOND, SECOND_TIME)
				else:
					_enter(State.RECOVER, RECOVER_TIME)
		State.CROUCH:
			if observed and _shy():
				_enter(State.STALK)  # you turned round in time
			elif target == null:
				_enter(State.SEARCH, SEARCH_TIME)
			else:
				if timer > CROUCH_TIME * 0.35:
					_face(target - global_position, 8.0)
				if timer == 0.0:
					_hit_in_leap = false
					velocity = _ahead() * LEAP_SPEED  # at once: from the far end of its range it would otherwise fall short
					_enter(State.LEAP, LEAP_TIME)
		State.LEAP:
			walk = _ahead() * LEAP_SPEED
			if not _hit_in_leap:
				for pid: int in targets:
					if _flat(targets[pid] - global_position).length() < 1.5 and absf(targets[pid].y - global_position.y) < 1.6 and _sees(targets[pid]):
						_hit_in_leap = true
						out.append(["strike", pid, roundi(spec.damage * might * 0.85), _ahead() * 7.0 + Vector3.UP * 2.0])
			if timer == 0.0:
				_lunge_cooldown = _rng.randf_range(4.0, 7.0)
				_enter(State.RECOVER, RECOVER_TIME * 1.2)
		State.RECOVER:
			if timer == 0.0:
				_rouse()
		State.THROW:
			if target != null and timer > THROW_RELEASE:
				_face(target + _drift * 0.4 - global_position, 7.0)
			if _passed(THROW_RELEASE) and target != null:
				_cast_lance(target, 0.0, 1.0, out)
			if timer == 0.0:
				throw_cooldown = 2.6
				_enter(State.AWAKE)
		State.FAN:
			if target != null and timer > FAN_RELEASE:
				_face(target - global_position, 6.0)
			if _passed(FAN_RELEASE) and target != null:
				for k: float in [-0.21, 0.0, 0.21]:
					_cast_lance(target, k, 0.65, out)
			if timer == 0.0:
				throw_cooldown = 3.4
				_enter(State.AWAKE)
		State.SLAM:
			if _passed(SLAM_RELEASE):
				out.append(["ring", global_position])
			if timer == 0.0:
				throw_cooldown = 2.2
				_enter(State.AWAKE)
		State.HORN:
			if _passed(HORN_RELEASE):
				out.append(["horn", global_position])
			if timer == 0.0:
				_enter(State.AWAKE)
		State.WAKE:
			if target != null:
				_face(target - global_position, 2.5)
			if timer == 0.0:
				_enter(State.AWAKE)
		State.STAGGER, State.FLOORED:
			if timer == 0.0:
				_steady = 1.6
				_rouse()
		State.DOWN:
			if timer == 0.0 and not observed:
				hp = full
				awake = false
				_called = false
				last_known = Vector3.INF
				global_position = home
				yaw = home_yaw
				target_id = -1
				_grudge = 0
				_enter(State.STILL)

	walk *= pace
	_shove = _shove.move_toward(Vector3.ZERO, 26.0 * Config.DT)
	var grip := 70.0 if state in [State.LEAP, State.DODGE] else 30.0
	velocity.x = move_toward(velocity.x, walk.x + _shove.x, grip * Config.DT)
	velocity.z = move_toward(velocity.z, walk.z + _shove.z, grip * Config.DT)
	velocity.y = maxf(velocity.y - PlayerMotor.GRAVITY * Config.DT, -30.0)
	if state != State.STILL or walk != Vector3.ZERO or not is_on_floor():
		move_and_slide()
	if walk != Vector3.ZERO and not state in [State.LEAP, State.DODGE]:
		var moved := Vector2(get_real_velocity().x, get_real_velocity().z).length()
		_stuck = _stuck + Config.DT if moved < walk.length() * 0.25 else maxf(_stuck - Config.DT, 0.0)
		if _stuck > 0.5:
			_stuck = 0.0
			_path_at = -1000
			_detour = 1.1 if (now / 60 + id) % 2 == 0 else -1.1
	_detour = move_toward(_detour, 0.0, (0.7 if absf(_detour) < 1.0 else 0.35) * Config.DT)
	if global_position.y < -20.0:
		global_position = home
	history.append(global_position)
	if history.size() > Config.MAX_REWIND_TICKS + 1:
		history.pop_front()


func _stand_there(targets: Dictionary) -> void:
	_watched += int(observed)
	_unwatched = 0 if observed else _unwatched + 1
	var near := false
	for feet: Vector3 in targets.values():
		near = near or feet.distance_to(global_position) < FIGURE.near
	if near or _watched >= FIGURE.seen and _unwatched >= FIGURE.gone:
		_leave_there()


func _leave_there() -> void:
	figure = false
	global_position = home
	yaw = home_yaw
	history.clear()


var figure := false  # it stands where FIGURE says
var _watched := 0  # ticks for which somebody has had it in view there
var _unwatched := 0  # and since anybody had
var _twice := false
static var _room := _ball(2.0)
var _side := 1.0  # which way round it circles
var _turned := 0
var _elbow := Vector3.ZERO
var _waited := -10  # the last tick on which it did
var _round := Vector3.ZERO  # how it walks there


## True in the one tick in which the timer goes past `left`.
func _passed(left: float) -> bool:
	return timer + Config.DT > left and timer <= left


func _shy() -> bool:
	return not awake and kind != "warden"


## Whether somebody is turned towards it. What stands at a player's very back is in their picture too, but they aren't looking at it.
func _faced(targets: Dictionary) -> bool:
	for pid: int in views:
		if targets.has(pid) and Vector3(-sin(views[pid]), 0, -cos(views[pid])).dot(_flat(global_position - targets[pid])) > 0.0:
			return true
	return false


func _rouse() -> void:
	_enter(State.AWAKE if awake or kind == "warden" else State.STALK)


static func _ball(radius: float) -> SphereShape3D:
	var ball := SphereShape3D.new()
	ball.radius = radius
	return ball


func _halt() -> void:
	velocity.x = 0.0
	velocity.z = 0.0


func _ahead() -> Vector3:
	return Vector3(sin(yaw), 0, cos(yaw))


## What a warden does next: call the others, break the ground under whoever comes close, or throw.
func _command(target: Vector3, gap: float) -> Vector3:
	if not _called:
		_called = true
		_enter(State.HORN, HORN_TIME)
		return Vector3.ZERO
	if throw_cooldown == 0.0:
		if gap < SLAM_NEAR and absf(target.y - global_position.y) < 2.0:
			_enter(State.SLAM, SLAM_TIME)
			return Vector3.ZERO
		if gap > THROW_MIN and _sees(target):
			if gap < 24.0 and _rng.randf() < 0.4:
				_enter(State.FAN, FAN_TIME)
			else:
				_enter(State.THROW, THROW_TIME)
			return Vector3.ZERO
	return _approach(target)


## Aims at where someone will be, not at where they are.
func _cast_lance(target: Vector3, aside: float, share: float, out: Array[Array]) -> void:
	var hand := global_position + Vector3.UP * 1.9 + _ahead() * 0.7
	var from := Aim.sweep(get_world_3d().direct_space_state, Aim.probe(0.1), global_position + Vector3.UP, hand)
	var goal := target + Vector3.UP
	var flight := from.distance_to(goal) / LANCE_SPEED
	goal += _drift * flight * 0.75
	out.append(["throw", from, (goal - from).normalized().rotated(Vector3.UP, aside) * LANCE_SPEED, roundi(spec.damage * might * share)])


## Returns true when this hit brings it down.
func damage(amount: int, by: int, push := Vector3.ZERO, poise := 0.0) -> bool:
	if state == State.DOWN:
		return false
	if figure:
		_leave_there()
		return false
	hp = maxi(hp - amount, 0)
	if by >= 0:
		target_id = by
		_seen_at = 0
		_grudge = _now + GRUDGE
	if hp == 0:
		target_id = -1
		_enter(State.DOWN, DOWN_TIME)
		return true
	_shove += _flat(push) * (0.5 if kind == "warden" else 1.0)
	if hp <= spec.wake_at * full / spec.hp:
		wake()
	elif state in [State.STILL, State.SEARCH]:
		_enter(State.STALK if kind == "sentinel" else State.AWAKE)
	if _steady == 0.0 and state != State.FLOORED:
		_poise += poise
		if _poise >= spec.poise * 1.6:
			_poise = 0.0
			_enter(State.FLOORED, FLOORED_TIME)
		elif _poise >= spec.poise and state != State.STAGGER:
			_enter(State.STAGGER, STAGGER_TIME)
	return false


func wake() -> void:
	figure = false
	if not awake and state in [State.STILL, State.STALK, State.SEARCH, State.CROUCH]:
		_enter(State.WAKE, WAKE_TIME)
	elif state in [State.STILL, State.STALK, State.SEARCH]:
		_enter(State.AWAKE)
	awake = true


## Out there and nowhere: a small one waiting to be sent.
var parked := false


func park(at: Vector3) -> void:
	parked = true
	active = false
	awake = false
	target_id = -1
	last_known = Vector3.INF
	hp = full
	history.clear()
	_enter(State.STILL)
	collision_layer = 0
	global_position = at


## Rises from the snow at this place, on its way to somebody.
func set_out(at: Vector3, whom: int, seen: Vector3) -> void:
	parked = false
	figure = false
	global_position = at
	velocity = Vector3.ZERO
	home = at
	hp = full
	yaw = atan2(seen.x - at.x, seen.z - at.z)
	home_yaw = yaw
	history.clear()
	_called = false
	_poise = 0.0
	_path_at = -1000
	target_id = whom
	last_known = seen
	_seen_at = 0
	_grudge = _now + GRUDGE
	awake = true
	collision_layer = Config.LAYER_NPCS
	_enter(State.WAKE, WAKE_TIME)


## Has had enough, and walks back to where it belongs when nobody is looking.
func give_up() -> void:
	awake = false
	_called = false
	target_id = -1
	last_known = Vector3.INF
	_grudge = 0
	_enter(State.STILL)


## Something living stands in the way: round it, not against it.
func go_round() -> void:
	if absf(_detour) < 0.9:
		_detour = signf(_detour if _detour != 0.0 else _side) * 1.4


## A shot somewhere near. The ones standing about go to see.
func hear(at: Vector3) -> void:
	if state == State.STILL and target_id < 0 and global_position.distance_to(at) < 38.0:
		last_known = at


func position_at(ticks_ago: float) -> Vector3:
	if history.is_empty():
		return global_position
	var at := clampf(history.size() - 1 - ticks_ago, 0.0, history.size() - 1.0)
	return history[floori(at)].lerp(history[ceili(at)], at - floorf(at))


func _approach(target: Vector3) -> Vector3:
	var to := _flat(target - global_position)
	var before := yaw
	_face(to, 9.0)
	var pack: int = pressing.get(target_id, 0)
	var level := absf(target.y - global_position.y) < 1.6
	if to.length() < spec.reach * 0.85 and level and _sees(target):
		if pack >= PACK:
			return _wait(to, before)
		if not _book([WINDUP_TIME, WINDUP_TIME + STRIKE_TIME + SECOND_TIME] if awake and kind == "sentinel" else [WINDUP_TIME]):
			return Vector3.ZERO
		pressing[target_id] = pack + 1
		_enter(State.WINDUP, WINDUP_TIME)
		return Vector3.ZERO
	if kind == "sentinel" and _lunge_cooldown == 0.0 and pack < PACK and level and to.length() > LUNGE_FROM and to.length() < LUNGE_TO and _sees(target):
		var turned: bool = not views.has(target_id) or Vector3(-sin(views[target_id]), 0, -cos(views[target_id])).dot(to.normalized()) > 0.1
		if (awake or turned) and _book([CROUCH_TIME + LEAP_TIME * 0.6]):  # an unwoken one only leaps at a turned back
			pressing[target_id] = pack + 1
			_enter(State.CROUCH, CROUCH_TIME)
			return Vector3.ZERO
	if pack >= PACK and to.length() < (7.5 if _now - _waited < 3 else 6.0):
		return _wait(to, before)
	var goal := target
	if kind == "sentinel" and to.length() > 7.0 and views.has(target_id):
		# Each takes its own side: the first keeps the eyes busy, the others go round behind, wider the more of them there are.
		var place: int = maxi((hunting.get(target_id, []) as Array).find(id), 0)
		var side := (1.0 if place % 2 == 0 else -1.0) * (0.35 + 0.45 * floorf((place + 1) * 0.5))
		var behind := Vector3(sin(views[target_id]), 0, cos(views[target_id])).rotated(Vector3.UP, side)
		goal += behind * minf(to.length() * (0.25 if place == 0 else 0.6), 11.0)
	var speed: float = spec.chase if state == State.AWAKE else spec.stalk
	var walk := _go(goal, speed)
	if to.length() < 8.0:
		_elbow = _elbow.lerp(_elbow_room(), 0.12)
		walk = (walk + _elbow * speed).limit_length(speed)
		yaw = before
		_face(walk, 9.0)
	return walk


## Whether blows that land this many seconds from now leave the player time between them and those already on the way. If so they're on the way too.
func _book(landing: Array) -> bool:
	var coming: Array = (due.get(target_id, []) as Array).filter(func(at: int) -> bool: return at > _now - APART_TICKS and at < _now + 200)
	for after: float in landing:
		for at: int in coming:
			if absi(_now + roundi(after * Config.TICK_RATE) - at) < APART_TICKS:
				return false
	for after: float in landing:
		coming.append(_now + roundi(after * Config.TICK_RATE))
	due[target_id] = coming
	return true


## Away from its own kind where they stand closer than two metres.
func _elbow_room() -> Vector3:
	var away := Vector3.ZERO
	if (hunting.get(target_id, []) as Array).size() < 2:
		return away
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = _room
	query.transform.origin = global_position + Vector3.UP
	query.collision_mask = Config.LAYER_NPCS
	query.exclude = [get_rid()]
	for hit in get_world_3d().direct_space_state.intersect_shape(query, 4):
		var from := _flat(global_position - (hit.collider as Node3D).global_position)
		away += from.normalized() * clampf(2.2 - from.length(), 0.0, 1.2)
	return away


## Two are at them already. The others walk round at a few steps' distance, one way or the other, and turn back when they meet.
func _wait(to: Vector3, before: float) -> Vector3:
	var round_ := to.normalized().rotated(Vector3.UP, PI * 0.5 * _side)
	var query := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP, global_position + Vector3.UP + round_ * 2.2, Config.LAYER_NPCS | Config.LAYER_WORLD, [get_rid()])
	if _now >= _turned + 40 and not get_world_3d().direct_space_state.intersect_ray(query).is_empty():
		_side = -_side
		_turned = _now
	var walk: Vector3 = _steer(round_ + to.normalized() * clampf(to.length() - APART, -1.5, 1.0) + _elbow_room()) * spec.chase * 0.6
	_waited = _now
	_round = _round.lerp(walk, 0.1)
	yaw = before
	_face(_round, 5.0)
	return _round


## Straight there when nothing is in the way, otherwise along the map of the valley.
func _go(to: Vector3, speed: float) -> Vector3:
	var flat := _flat(to - global_position)
	if flat.length() < 0.3:
		return Vector3.ZERO
	if way == null or not way.ready or _open(to):
		return _steer(flat) * speed
	if _now - _path_at > 45 or _path_to.distance_to(to) > 4.0:
		_path_at = _now + (id % 7)
		_path_to = to
		_path = way.between(global_position, to)
	while _path.size() > 1 and _flat(_path[0] - global_position).length() < 1.3:
		_path.remove_at(0)
	if _path.is_empty():
		return _steer(flat) * speed
	# Cut corners as far as the eye can follow the ground.
	var next := _path[0]
	for i in range(mini(_path.size() - 1, 5), 0, -1):
		if _open(_path[i]):
			next = _path[i]
			break
	return _steer(_flat(next - global_position)) * speed


func _open(to: Vector3) -> bool:
	var from := global_position + Vector3.UP * 0.7
	var goal := to + Vector3.UP * 0.7
	if from.distance_to(goal) > 16.0:
		goal = from + (goal - from).normalized() * 16.0
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, goal, Config.LAYER_WORLD)).is_empty()


## Bends the way around whatever a short whisker touches.
func _steer(to: Vector3) -> Vector3:
	var dir := to.normalized().rotated(Vector3.UP, _detour)
	var from := global_position + Vector3.UP * 0.7
	var space := get_world_3d().direct_space_state
	for turn: float in [0.0, 0.6, -0.6, 1.2, -1.2]:
		var tried := dir.rotated(Vector3.UP, turn)
		var query := PhysicsRayQueryParameters3D.create(from, from + tried * 1.8 + Vector3.UP * 0.5, Config.LAYER_WORLD)
		if space.intersect_ray(query).is_empty():
			return tried
	return dir


func _look_for(targets: Dictionary) -> void:
	var current: Variant = targets.get(target_id)
	if current != null:
		_seen_at += 12
		if _sees(current):
			_seen_at = 0
			last_known = current
			known[target_id] = [current, _now, global_position]
		if _now < _grudge:
			return
		if _seen_at < 420 and global_position.distance_to(home) < LEASH and global_position.distance_to(current) < LEASH:
			return
		target_id = -1
	var best: float = spec.sight if not awake else LEASH
	for pid: int in targets:
		var distance: float = global_position.distance_to(targets[pid]) / float(shows.get(pid, 1.0))
		if distance < best and home.distance_to(targets[pid]) < LEASH and _sees(targets[pid]):
			target_id = pid
			best = distance
			_seen_at = 0
	if target_id >= 0 or not state in [State.STILL, State.SEARCH]:
		return
	# What one of them sees, those near it know.
	for pid: int in known:
		var word: Array = known[pid]
		if _now - word[1] < 40 and _now >= word[1] and global_position.distance_to(word[2]) < CALL and home.distance_to(word[0]) < LEASH:
			last_known = word[0]


func _in_reach(feet: Vector3) -> bool:
	var to := _flat(feet - global_position)
	return to.length() < spec.reach and absf(feet.y - global_position.y) < 1.6 and _sees(feet) \
		and (to.length() < 0.6 or to.normalized().dot(_ahead()) > 0.35)


func _enter(next: State, seconds := 0.0) -> void:
	if kind != "drifter" and (next == State.DOWN or state == State.DOWN):
		collision_layer = 0 if next == State.DOWN else Config.LAYER_NPCS
	state = next
	timer = seconds


func _face(to: Vector3, rate: float) -> void:
	if _flat(to).length_squared() > 0.001:
		yaw = rotate_toward(yaw, atan2(to.x, to.z), rate * (0.5 if chill > 0 else 1.0) * Config.DT)


func _sees(feet: Vector3) -> bool:
	var query := PhysicsRayQueryParameters3D.create(
		global_position + Vector3.UP * 1.6, feet + Vector3.UP * 1.1, Config.LAYER_WORLD)
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()


## How far out from its middle one of this kind can be hit.
static func girth(of: String) -> float:
	return SPECS[of].get("girth", RADIUS)


static func _flat(v: Vector3) -> Vector3:
	return Vector3(v.x, 0.0, v.z)
