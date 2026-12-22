class_name Sentinel
extends CharacterBody3D
## Gate A's single hostile. Stands still, turns to whoever it can actually see, approaches, telegraphs, strikes.
## Server-only behaviour; clients receive position, yaw, state and hp.

enum State { STILL, WATCH, CHASE, WINDUP, STRIKE, RECOVER, DOWN }

const HP := 100
const SIGHT := 14.0
const REACH := 1.9
const LEASH := 20.0
const SPEED := 3.1
const DAMAGE := 25
const RADIUS := 0.42
const HEIGHT := 1.9
# Seconds each timed state lasts.
const WATCH_TIME := 1.2
const WINDUP_TIME := 0.8
const STRIKE_TIME := 0.35
const RECOVER_TIME := 1.3
const DOWN_TIME := 8.0

var id := 100
var state := State.STILL
var hp := HP
var yaw := 0.0
var home := Vector3.ZERO
var timer := 0.0
var target_id := -1
var history: Array[Vector3] = []  # newest last, one per tick, for lag compensation


static func create(at: Vector3) -> Sentinel:
	var s := Sentinel.new()
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = RADIUS
	capsule.height = HEIGHT
	shape.shape = capsule
	shape.position.y = HEIGHT * 0.5
	s.add_child(shape)
	s.collision_layer = Config.LAYER_NPCS
	s.collision_mask = Config.LAYER_WORLD
	s.floor_max_angle = PlayerMotor.FLOOR_ANGLE
	s.floor_snap_length = 0.4
	s.home = at
	s.position = at
	return s


## `targets` maps player id to feet position, living players only. Returns the ids struck this tick.
func tick(targets: Dictionary) -> Array[int]:
	var struck: Array[int] = []
	timer = maxf(timer - Config.DT, 0.0)
	var target: Variant = targets.get(target_id)
	if state != State.DOWN and target == null:
		target_id = _nearest_visible(targets)
		target = targets.get(target_id)
		if target != null and state == State.STILL:
			_enter(State.WATCH, WATCH_TIME)

	var walk := Vector3.ZERO
	match state:
		State.STILL:
			if _flat(home - global_position).length() > 0.6:
				walk = _flat(home - global_position).normalized() * SPEED * 0.6
				_face(walk)
		State.WATCH:
			if target == null:
				_enter(State.STILL)
			else:
				_face(target - global_position)
				if timer == 0.0:
					_enter(State.CHASE)
		State.CHASE:
			if target == null or _flat(global_position - home).length() > LEASH:
				target_id = -1
				_enter(State.STILL)
			else:
				var to := _flat(target - global_position)
				_face(to)
				if to.length() < REACH * 0.85 and _sees(target):
					_enter(State.WINDUP, WINDUP_TIME)
				else:
					walk = to.normalized() * SPEED
		State.WINDUP:
			if target != null and timer > WINDUP_TIME * 0.4:
				_face(target - global_position)  # commits for the last part, so sidestepping works
			if timer == 0.0:
				_enter(State.STRIKE, STRIKE_TIME)
				for pid: int in targets:
					var to := _flat(targets[pid] - global_position)
					var height_gap := absf(targets[pid].y - global_position.y)
					if to.length() < REACH and height_gap < 1.4 and _sees(targets[pid]) \
							and to.normalized().dot(Vector3(sin(yaw), 0, cos(yaw))) > 0.35:
						struck.append(pid)
		State.STRIKE:
			if timer == 0.0:
				_enter(State.RECOVER, RECOVER_TIME)
		State.RECOVER:
			if timer == 0.0:
				_enter(State.CHASE if target != null else State.STILL)
		State.DOWN:
			if timer == 0.0:
				hp = HP
				global_position = home
				target_id = -1
				_enter(State.STILL)

	velocity.x = move_toward(velocity.x, walk.x, 14.0 * Config.DT)
	velocity.z = move_toward(velocity.z, walk.z, 14.0 * Config.DT)
	velocity.y = maxf(velocity.y - PlayerMotor.GRAVITY * Config.DT, -30.0)
	move_and_slide()
	if global_position.y < -20.0:
		global_position = home
	history.append(global_position)
	if history.size() > Config.MAX_REWIND_TICKS + 1:
		history.pop_front()
	return struck


## Returns true when this hit brings it down.
func damage(amount: int, by: int) -> bool:
	if state == State.DOWN:
		return false
	hp = maxi(hp - amount, 0)
	if hp == 0:
		target_id = -1
		_enter(State.DOWN, DOWN_TIME)
		return true
	if target_id == -1:
		target_id = by
		_enter(State.CHASE)
	return false


func position_at(ticks_ago: float) -> Vector3:
	if history.is_empty():
		return global_position
	var at := clampf(history.size() - 1 - ticks_ago, 0.0, history.size() - 1.0)
	return history[floori(at)].lerp(history[ceili(at)], at - floorf(at))


func _enter(next: State, seconds := 0.0) -> void:
	state = next
	timer = seconds


func _face(to: Vector3) -> void:
	if _flat(to).length_squared() > 0.001:
		yaw = rotate_toward(yaw, atan2(to.x, to.z), 5.0 * Config.DT)


func _nearest_visible(targets: Dictionary) -> int:
	var best := -1
	var best_distance := SIGHT
	for pid: int in targets:
		var distance: float = global_position.distance_to(targets[pid])
		if distance < best_distance and _sees(targets[pid]):
			best = pid
			best_distance = distance
	return best


func _sees(feet: Vector3) -> bool:
	var query := PhysicsRayQueryParameters3D.create(
		global_position + Vector3.UP * 1.5, feet + Vector3.UP * 1.1, Config.LAYER_WORLD)
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()


static func _flat(v: Vector3) -> Vector3:
	return Vector3(v.x, 0.0, v.z)
