class_name Tending
extends RefCounted
## Whoever helps a friend up goes round to their shoulder and kneels there, because that is where the hands of the clip are (`patient` in
## MANIFEST-characters.json). Only what is seen moves: where somebody stands is the host's business.

const BESIDE := Vector3(-0.20, 0, 0.74)  # where the friend lies, seen from the one who kneels
const ACROSS := PI / 2  # and how they are turned
const PACE := 2.6  # metres a second on the way there and back
const THERE := 0.12

const TURNS := 9.0  # radians a second

var _who := {}  # id -> how far from their real place they are shown, metres
var _yaw := {}  # and which way they face there


## [position, facing, velocity, kneeling] of helper `id`, whose real ones are given.
func place(id: int, at: Vector3, facing: float, vel: Vector3, friend: Avatar, delta: float) -> Array:
	var out := _place(id, at, facing, vel, friend, delta)
	if friend == null and not _yaw.has(id):
		return out
	var yaw := rotate_toward(_yaw.get(id, facing), out[1], TURNS * delta)
	_yaw[id] = yaw
	if friend == null and not _who.has(id) and absf(angle_difference(yaw, facing)) < 0.02:
		_yaw.erase(id)
	out[1] = yaw
	return out


func _place(id: int, at: Vector3, facing: float, vel: Vector3, friend: Avatar, delta: float) -> Array:
	var off: Vector3 = _who.get(id, Vector3.ZERO)
	if friend == null:
		if off == Vector3.ZERO:
			return [at, facing, vel, false]
		off = off.move_toward(Vector3.ZERO, PACE * delta)
		_who[id] = off
		if off == Vector3.ZERO:
			_who.erase(id)
		return [at + off, facing, vel, false]
	var turn := friend.rotation.y - ACROSS
	var goal := friend.position - Basis(Vector3.UP, turn) * BESIDE
	if _blocked(friend, goal):
		var to := friend.position - at
		return [at + off, atan2(to.x, to.z), vel, true]
	var now := at + off
	var next := _round(now, goal, friend.position, PACE * delta)
	_who[id] = next - at
	if next.distance_to(goal) < THERE:
		return [next, turn, Vector3.ZERO, true]
	var step := (next - now) / maxf(delta, 0.001)
	return [next, atan2(step.x, step.z), step, false]


func forget() -> void:
	_who.clear()
	_yaw.clear()


## A step towards `goal` that goes round whoever lies at `middle`, not over them.
func _round(now: Vector3, goal: Vector3, middle: Vector3, far: float) -> Vector3:
	var from := Vector2(now.x - middle.x, now.z - middle.z)
	var to := Vector2(goal.x - middle.x, goal.z - middle.z)
	var bend := from.angle_to(to)
	var next := Vector2(now.x, now.z).move_toward(Vector2(goal.x, goal.z), far)
	if absf(bend) > 0.5:
		var out := maxf(from.length(), 0.3)
		var wide := move_toward(out, 1.0, far)
		next = Vector2(middle.x, middle.z) + from.normalized().rotated(signf(bend) * minf(far / out, absf(bend))) * wide
	return Vector3(next.x, move_toward(now.y, goal.y, far), next.y)


func _blocked(friend: Avatar, goal: Vector3) -> bool:
	if not friend.is_inside_tree():
		return false
	var up := Vector3.UP * 0.6
	return not friend.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(friend.position + up, goal + up, Config.LAYER_WORLD)).is_empty()
