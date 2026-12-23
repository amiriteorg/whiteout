class_name Loose
extends RefCounted
## Barrels, crates and whatever else stands about unfastened. Real bodies in the server's physics; people push them, gusts throw them,
## and thrown hard enough they hurt what they hit.

const HURTS := 5.0  # m/s
const MASS := {"barrel": 26.0, "crate": 34.0}

var room: Room
var bodies: Array[RigidBody3D] = []
var _homes: Array[Transform3D] = []
var _moved := {}  # index -> true, for whoever joins later
var _hit_at := {}


func _init(in_room: Room, list: Array[Dictionary]) -> void:
	room = in_room
	for item in list:
		var body := RigidBody3D.new()
		body.mass = MASS.get(item.model, 30.0) * pow(item.scale, 3.0)
		body.collision_layer = Config.LAYER_LOOSE
		body.collision_mask = Config.LAYER_WORLD | Config.LAYER_LOOSE
		body.continuous_cd = true
		body.linear_damp = 0.25
		body.angular_damp = 0.6
		body.physics_material_override = PhysicsMaterial.new()
		body.physics_material_override.friction = 0.6
		body.physics_material_override.bounce = 0.12
		var node := CollisionShape3D.new()
		node.shape = item.shape
		body.add_child(node)
		body.transform = item.at
		body.sleeping = true
		body.can_sleep = true
		room.add_child(body)
		bodies.append(body)
		_homes.append(item.at)


func reset() -> void:
	_moved.clear()
	for i in bodies.size():
		bodies[i].linear_velocity = Vector3.ZERO
		bodies[i].angular_velocity = Vector3.ZERO
		bodies[i].global_transform = _homes[i]
		bodies[i].sleeping = true


func step() -> void:
	for i in bodies.size():
		var body := bodies[i]
		var at := body.global_position
		for s in room.seats:
			if s == null or not s.connected or not s.alive():
				continue
			var away := at - (s.motor.pos + Vector3.UP * 0.5)
			var flat := Vector3(away.x, 0, away.z)
			if absf(away.y) < 1.2 and flat.length() < 0.85:
				var toward := flat.normalized() if flat.length() > 0.05 else Vector3.RIGHT
				var want := maxf(s.motor.vel.dot(toward), 0.0) * 1.05 + (0.85 - flat.length()) * 5.0
				var now := body.linear_velocity.dot(toward)
				if want > now:
					body.sleeping = false
					body.apply_impulse(toward * (want - now) * body.mass * 0.35, Vector3.UP * 0.2)
		if body.sleeping:
			continue
		_moved[i] = true
		var speed := body.linear_velocity.length()
		if speed > HURTS and room.tick - _hit_at.get(i, -100) > 30:
			for h in room.hostiles:
				if h.active and h.state != Hostile.State.DOWN and (h.global_position + Vector3.UP * 0.8).distance_to(at) < 1.25:
					_hit_at[i] = room.tick
					room.arms.strike(h, -1, roundi(minf(speed * 5.0, 60.0)), false, body.linear_velocity * 0.4, speed * 10.0, at)
					body.linear_velocity *= 0.4
					break
		if at.y < -30.0:
			body.global_transform = _homes[i]
			body.linear_velocity = Vector3.ZERO


func blow(at: Vector3, radius: float, strength: float) -> void:
	for body in bodies:
		var away := body.global_position - at
		if away.length() < radius:
			body.sleeping = false
			body.apply_impulse((away.normalized() + Vector3.UP * 0.35) * strength * (1.0 - 0.6 * away.length() / radius), Vector3(0, 0.15, 0))


func _row(i: int) -> Array:
	var t := bodies[i].global_transform
	var q := t.basis.get_rotation_quaternion()
	return [i, snappedf(t.origin.x, 0.01), snappedf(t.origin.y, 0.01), snappedf(t.origin.z, 0.01), snappedf(q.x, 0.001), snappedf(q.y, 0.001), snappedf(q.z, 0.001), snappedf(q.w, 0.001)]


func moving(near: Vector3) -> Array:
	var out := []
	for i in bodies.size():
		if not bodies[i].sleeping and bodies[i].global_position.distance_to(near) < Room.NPC_RANGE:
			out.append(_row(i))
	return out


func moved() -> Array:
	return _moved.keys().map(_row)
