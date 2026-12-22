class_name Animal
extends RefCounted
## Wildlife. Cheap kinematic agents on the server: no bodies, one ground ray per decision tick, ten decisions a second.
## They graze, wander, startle at noise and fast movement, and settle again. They are never a combat target.

enum State { IDLE, GRAZE, WALK, RUN, LOOK, FLY, SOAR, PERCH, HOWL }

const SPECS := {
	"reindeer": {"walk": 1.3, "run": 8.5, "fear": 11.0, "calm": 7.0, "herd": true},
	"fox": {"walk": 1.5, "run": 7.5, "fear": 6.0, "calm": 4.0, "herd": false},
	"hare": {"walk": 1.0, "run": 9.0, "fear": 9.0, "calm": 3.0, "herd": false},
	"wolf": {"walk": 1.6, "run": 8.0, "fear": 5.0, "calm": 5.0, "herd": true},
	"raven": {"walk": 0.4, "run": 9.0, "fear": 8.0, "calm": 14.0, "herd": false},
	"eagle": {"walk": 9.0, "run": 12.0, "fear": 0.0, "calm": 0.0, "herd": false},
}
const STEP := 0.1  # seconds per decision tick

var id := 0
var kind := ""
var spec: Dictionary
var home := Vector3.ZERO
var radius := 20.0
var pos := Vector3.ZERO
var yaw := 0.0
var state := State.IDLE
var timer := 0.0
var goal := Vector3.ZERO
var guide := false  # a fox leading players to something
var _rng: RandomNumberGenerator
var _angle := 0.0


func _init(new_id: int, new_kind: String, area: Array, rng: RandomNumberGenerator) -> void:
	id = new_id
	kind = new_kind
	spec = SPECS[new_kind]
	_rng = rng
	home = Vector3(area[0], area[1], area[2])
	radius = area[3]
	var a := rng.randf() * TAU
	pos = home + Vector3(cos(a), 0, sin(a)) * radius * sqrt(rng.randf())
	yaw = rng.randf() * TAU
	timer = rng.randf() * 4.0
	_angle = a
	if kind == "eagle":
		state = State.SOAR


## `threats`: [position, speed] per player. `noise`: positions of recent gunshots.
func decide(threats: Array, noise: Array, space: PhysicsDirectSpaceState3D) -> void:
	timer -= STEP
	if kind == "eagle":
		_soar()
		return
	if state != State.FLY and not guide:
		for n: Vector3 in noise:
			if pos.distance_to(n) < 60.0:
				_flee(n)
		for t: Array in threats:
			# Walking up slowly is fine at half the distance: patience is rewarded.
			var fear: float = spec.fear * (1.0 if t[1] > 3.2 else 0.4)
			if pos.distance_to(t[0]) < fear and state != State.RUN:
				_flee(t[0])
	match state:
		State.WALK, State.RUN, State.FLY:
			var to := goal - pos
			to.y = 0.0
			var speed: float = spec.walk if state == State.WALK else spec.run
			if to.length() < 1.0 or timer <= 0.0:
				_settle(space)
				return
			yaw = rotate_toward(yaw, atan2(to.x, to.z), (2.0 if state == State.WALK else 5.0) * STEP)
			var next := pos + Vector3(sin(yaw), 0, cos(yaw)) * speed * STEP
			if state == State.FLY:
				var height := 9.0 if to.length() > 14.0 else 0.0
				next.y = move_toward(pos.y, _ground(space, next, 60.0).y + height, 6.0 * STEP)
				pos = next
			else:
				_walk_to(space, next)
		_:
			if timer <= 0.0:
				_wander()


## A fox that knows the way: trots ahead, waits for the players to catch up.
func lead(target: Vector3, nearest: Vector3, space: PhysicsDirectSpaceState3D) -> void:
	var to := target - pos
	to.y = 0.0
	if to.length() < 3.0:
		guide = false
		_settle(space)
		return
	if pos.distance_to(nearest) > 13.0:
		state = State.LOOK
		yaw = rotate_toward(yaw, atan2(nearest.x - pos.x, nearest.z - pos.z), 4.0 * STEP)
		return
	state = State.RUN
	yaw = rotate_toward(yaw, atan2(to.x, to.z), 4.0 * STEP)
	_walk_to(space, pos + Vector3(sin(yaw), 0, cos(yaw)) * 5.5 * STEP)


func _walk_to(space: PhysicsDirectSpaceState3D, next: Vector3) -> void:
	var ground := _ground(space, next, 6.0)
	if ground == Vector3.INF or absf(ground.y - pos.y) > 0.9:
		yaw += 0.7 if id % 2 == 0 else -0.7  # wall or drop: turn along it
		return
	pos = ground


func _ground(space: PhysicsDirectSpaceState3D, at: Vector3, up: float) -> Vector3:
	var from := Vector3(at.x, pos.y + up * 0.5, at.z)
	var query := PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * (up + 30.0), Config.LAYER_WORLD)
	var hit := space.intersect_ray(query)
	return hit.position if not hit.is_empty() else Vector3.INF


func _flee(from: Vector3) -> void:
	var away := pos - from
	away.y = 0.0
	away = away.normalized().rotated(Vector3.UP, _rng.randf_range(-0.6, 0.6))
	goal = pos + away * _rng.randf_range(22.0, 34.0)
	if goal.distance_to(home) > radius * 2.5:
		goal = home
	state = State.FLY if kind == "raven" else State.RUN
	timer = 6.0


func _settle(space: PhysicsDirectSpaceState3D) -> void:
	if state == State.FLY:
		var ground := _ground(space, pos, 60.0)
		if ground != Vector3.INF:
			pos = ground
	state = State.LOOK if state == State.RUN else State.IDLE
	timer = spec.calm * _rng.randf_range(0.6, 1.4)


func _wander() -> void:
	var roll := _rng.randf()
	timer = _rng.randf_range(3.0, 9.0)
	if roll < 0.45:
		state = State.GRAZE
	elif roll < 0.55:
		state = State.HOWL if kind == "wolf" else State.LOOK
		timer = 3.0
	elif roll < 0.65:
		state = State.IDLE
	else:
		state = State.WALK
		var a := _rng.randf() * TAU
		goal = home + Vector3(cos(a), 0, sin(a)) * radius * sqrt(_rng.randf())
		timer = 20.0


func _soar() -> void:
	_angle += 0.09 * STEP * 2.0
	pos = home + Vector3(cos(_angle) * radius, 34.0 + sin(_angle * 1.7) * 7.0, sin(_angle) * radius)
	yaw = -_angle
