class_name Hostile
extends CharacterBody3D
## The Still Ones. Server-only behaviour; clients receive position, yaw, state and hp.
##
## A sentinel stands like a statue. Once it has noticed someone it moves only while no player can see it, silently and fast.
## Enough damage (or the relay tone in the finale) wakes it, and then being watched no longer holds it.
## A warden never hides: it walks slowly and throws ice lances with a long, readable wind-up.

enum State { STILL, STALK, AWAKE, WINDUP, STRIKE, RECOVER, THROW, DOWN, SEARCH }

const SPECS := {
	"sentinel": {"hp": 110, "wake_at": 70, "stalk": 6.4, "chase": 5.2, "reach": 2.1, "damage": 28, "sight": 26.0, "height": 1.9},
	"warden": {"hp": 220, "wake_at": 220, "stalk": 2.2, "chase": 2.6, "reach": 2.6, "damage": 36, "sight": 48.0, "height": 2.3},
}
const RADIUS := 0.45
const LEASH := 55.0
const WINDUP_TIME := 0.8
const STRIKE_TIME := 0.35
const RECOVER_TIME := 1.1
const THROW_TIME := 0.9
const THROW_RELEASE := 0.3  # seconds left on the timer when the lance leaves the hand
const THROW_MIN := 7.0
const DOWN_TIME := 75.0
const SEARCH_TIME := 9.0
const PACK := 2  # how many press one player at a time; the rest circle

static var pressing := {}  # player id -> how many are striking at them right now; the room clears it every tick

var id := 0
var kind := "sentinel"
var spec: Dictionary
var state := State.STILL
var hp := 0
var yaw := 0.0
var home := Vector3.ZERO
var home_yaw := 0.0
var timer := 0.0
var throw_cooldown := 2.0
var target_id := -1
var awake := false
var observed := false
var active := false
var history: Array[Vector3] = []  # newest last, one per tick, for lag compensation
var _stuck := 0.0
var _detour := 0.0
var last_known := Vector3.INF  # where it lost someone, or heard a shot
var views := {}  # player id -> yaw, so it can come from behind
var _seen_at := 0  # ticks since the target was last visible


static func create(new_id: int, new_kind: String, at: Vector3, facing: float) -> Hostile:
	var h := Hostile.new()
	h.id = new_id
	h.kind = new_kind
	h.spec = SPECS[new_kind]
	h.hp = h.spec.hp
	h.home = at
	h.home_yaw = facing
	h.yaw = facing
	h.position = at
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = RADIUS
	capsule.height = h.spec.height
	shape.shape = capsule
	shape.position.y = capsule.height * 0.5
	h.add_child(shape)
	h.collision_layer = Config.LAYER_NPCS
	h.collision_mask = Config.LAYER_WORLD
	h.floor_max_angle = PlayerMotor.FLOOR_ANGLE
	h.floor_snap_length = 0.5
	return h


## `targets`: player id -> feet position, living players only. `out` collects ["strike", player] and ["throw", from, velocity].
func tick(targets: Dictionary, now: int, out: Array[Array]) -> void:
	timer = maxf(timer - Config.DT, 0.0)
	throw_cooldown = maxf(throw_cooldown - Config.DT, 0.0)
	var target: Variant = targets.get(target_id)
	if (now + id) % 12 == 0 and state != State.DOWN:
		_look_for(targets)
		target = targets.get(target_id)

	var walk := Vector3.ZERO
	match state:
		State.STILL:
			var back := _flat(home - global_position)
			if target != null:
				_enter(State.AWAKE if awake or kind == "warden" else State.STALK)
			elif last_known != Vector3.INF:
				_enter(State.SEARCH, SEARCH_TIME)
			elif back.length() > 0.8 and not observed:
				walk = _steer(back) * spec.stalk
				_face(walk, 6.0)
			elif not observed:
				_face(Vector3(sin(home_yaw), 0, cos(home_yaw)), 2.0)
		State.SEARCH:
			# Goes to where it last knew someone to be, then stands and turns its head. Unwoken, it still can't be seen moving.
			var there := _flat(last_known - global_position) if last_known != Vector3.INF else Vector3.ZERO
			if target != null:
				_enter(State.AWAKE if awake or kind == "warden" else State.STALK)
			elif timer == 0.0 or last_known == Vector3.INF or home.distance_to(last_known) > LEASH:
				last_known = Vector3.INF
				_enter(State.STILL)
			elif observed and not awake and kind != "warden":
				velocity.x = 0.0
				velocity.z = 0.0
			elif there.length() > 2.0:
				walk = _steer(there) * (spec.chase if awake else spec.stalk) * 0.7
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
				velocity.x = 0.0
				velocity.z = 0.0
		State.AWAKE:
			if target == null:
				_enter(State.SEARCH, SEARCH_TIME)
			else:
				var gap := _flat(target - global_position).length()
				if kind == "warden" and throw_cooldown == 0.0 and gap > THROW_MIN and _sees(target):
					_enter(State.THROW, THROW_TIME)
				else:
					walk = _approach(target)
		State.WINDUP:
			if target != null and timer > WINDUP_TIME * 0.4:
				_face(target - global_position, 6.0)  # commits for the last part, so sidestepping works
			if timer == 0.0:
				_enter(State.STRIKE, STRIKE_TIME)
				for pid: int in targets:
					if _in_reach(targets[pid]):
						out.append(["strike", pid])
		State.STRIKE:
			if timer == 0.0:
				_enter(State.RECOVER, RECOVER_TIME)
		State.RECOVER:
			if timer == 0.0:
				_enter(State.AWAKE if awake or kind == "warden" else State.STALK)
		State.THROW:
			if target != null and timer > THROW_RELEASE:
				_face(target - global_position, 7.0)
			var before := timer + Config.DT
			if before > THROW_RELEASE and timer <= THROW_RELEASE and target != null:
				var from := global_position + Vector3(0, 1.9, 0) + Vector3(sin(yaw), 0, cos(yaw)) * 0.7
				out.append(["throw", from, (target + Vector3.UP * 1.0 - from).normalized() * 26.0])
			if timer == 0.0:
				throw_cooldown = 2.6
				_enter(State.AWAKE)
		State.DOWN:
			if timer == 0.0 and not observed:
				hp = spec.hp
				awake = false
				last_known = Vector3.INF
				global_position = home
				yaw = home_yaw
				target_id = -1
				_enter(State.STILL)

	velocity.x = move_toward(velocity.x, walk.x, 30.0 * Config.DT)
	velocity.z = move_toward(velocity.z, walk.z, 30.0 * Config.DT)
	velocity.y = maxf(velocity.y - PlayerMotor.GRAVITY * Config.DT, -30.0)
	if state != State.STILL or walk != Vector3.ZERO or not is_on_floor():
		move_and_slide()
	if walk != Vector3.ZERO:
		var moved := Vector2(get_real_velocity().x, get_real_velocity().z).length()
		_stuck = _stuck + Config.DT if moved < walk.length() * 0.25 else maxf(_stuck - Config.DT, 0.0)
		if _stuck > 0.5:
			_stuck = 0.0
			_detour = 1.1 if (now / 60 + id) % 2 == 0 else -1.1
	_detour = move_toward(_detour, 0.0, 0.7 * Config.DT)
	if global_position.y < -20.0:
		global_position = home
	history.append(global_position)
	if history.size() > Config.MAX_REWIND_TICKS + 1:
		history.pop_front()


## Returns true when this hit brings it down.
func damage(amount: int, by: int) -> bool:
	if state == State.DOWN:
		return false
	hp = maxi(hp - amount, 0)
	target_id = by
	if hp == 0:
		target_id = -1
		_enter(State.DOWN, DOWN_TIME)
		return true
	if hp <= spec.wake_at:
		wake()
	elif state in [State.STILL, State.SEARCH]:
		_enter(State.STALK if kind == "sentinel" else State.AWAKE)
	return false


func wake() -> void:
	awake = true
	if state in [State.STILL, State.STALK, State.SEARCH]:
		_enter(State.AWAKE)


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
	_face(to, 9.0)
	var pack: int = pressing.get(target_id, 0)
	if to.length() < spec.reach * 0.85 and absf(target.y - global_position.y) < 1.6:
		if pack >= PACK:
			return Vector3.ZERO
		pressing[target_id] = pack + 1
		_enter(State.WINDUP, WINDUP_TIME)
		return Vector3.ZERO
	if pack >= PACK and to.length() < 6.0:
		return to.normalized().rotated(Vector3.UP, 1.45 if id % 2 == 0 else -1.45) * spec.chase * 0.6
	if kind == "sentinel" and to.length() > 7.0 and views.has(target_id):
		# Spread out and come from where they aren't looking.
		var behind := Vector3(sin(views[target_id]), 0, cos(views[target_id])).rotated(Vector3.UP, (id % 5 - 2) * 0.45)
		to = to + behind * minf(to.length() * 0.45, 9.0)
	return _steer(to) * (spec.chase if state == State.AWAKE else spec.stalk)


## Straight at the goal, bent around whatever a short whisker touches.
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
		if _seen_at < 420 and global_position.distance_to(home) < LEASH and global_position.distance_to(current) < LEASH:
			return
		target_id = -1
	var best: float = spec.sight if not awake else LEASH
	for pid: int in targets:
		var distance: float = global_position.distance_to(targets[pid])
		if distance < best and home.distance_to(targets[pid]) < LEASH and _sees(targets[pid]):
			target_id = pid
			best = distance
			_seen_at = 0


func _in_reach(feet: Vector3) -> bool:
	var to := _flat(feet - global_position)
	return to.length() < spec.reach and absf(feet.y - global_position.y) < 1.6 and _sees(feet) \
		and (to.length() < 0.6 or to.normalized().dot(Vector3(sin(yaw), 0, cos(yaw))) > 0.35)


func _enter(next: State, seconds := 0.0) -> void:
	state = next
	timer = seconds


func _face(to: Vector3, rate: float) -> void:
	if _flat(to).length_squared() > 0.001:
		yaw = rotate_toward(yaw, atan2(to.x, to.z), rate * Config.DT)


func _sees(feet: Vector3) -> bool:
	var query := PhysicsRayQueryParameters3D.create(
		global_position + Vector3.UP * 1.6, feet + Vector3.UP * 1.1, Config.LAYER_WORLD)
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()


static func _flat(v: Vector3) -> Vector3:
	return Vector3(v.x, 0.0, v.z)
