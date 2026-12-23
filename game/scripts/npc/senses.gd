class_name Senses
extends RefCounted
## What the valley's creatures can perceive during one decision tick (ten a second). Built once by the room, read by every mind.

const STEP := 0.1  # seconds per decision tick
const DREADED := 55.0  # metres at which an animal knows it is there

var players: Array[Dictionary] = []  # {id, pos, vel, speed, yaw, hidden, mount, sneaking}
var noise: Array[Vector3] = []  # recent gunshots
var hunters: Array[Dictionary] = []  # Still Ones that have woken: {id, pos, target}
var dread := Vector3.INF  # where what hunts the party stands
var dread_moves := false
var animals: Array[Animal] = []
var helpers: Array[Dictionary] = []
var night := false
var storm := false
var now := 0.0  # seconds
var space: PhysicsDirectSpaceState3D
var world: WorldBuilder.World
var events: Array[Array] = []  # what minds want the room to do: ["knock", hostile id], ["breach", id], ...
var _cells := {}
var _body := Aim.probe()

const CELL := 32.0


func index() -> void:
	_cells.clear()
	for a in animals:
		_cells.get_or_add(Vector2i(floori(a.pos.x / CELL), floori(a.pos.z / CELL)), []).append(a)


func around(at: Vector3, reach: float) -> Array[Animal]:
	var out: Array[Animal] = []
	var n := ceili(reach / CELL)
	var c := Vector2i(floori(at.x / CELL), floori(at.z / CELL))
	for x in range(c.x - n, c.x + n + 1):
		for y in range(c.y - n, c.y + n + 1):
			for a: Animal in _cells.get(Vector2i(x, y), []):
				if a.pos.distance_squared_to(at) < reach * reach:
					out.append(a)
	return out


func nearest_player(at: Vector3, see_hidden := false) -> Dictionary:
	var best := {}
	var reach := INF
	for p in players:
		if p.hidden and not see_hidden:
			continue
		var d: float = at.distance_to(p.pos)
		if d < reach:
			reach = d
			best = p
	return best


func ground(at: Vector3, up: float, down := 30.0) -> Vector3:
	var from := at + Vector3.UP * up
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * (up + down), Config.LAYER_WORLD))
	return hit.position if not hit.is_empty() else Vector3.INF


func blocked(from: Vector3, to: Vector3) -> bool:
	return not space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, Config.LAYER_WORLD)).is_empty()


## Whiskers choose a direction. The whole step, including the last hop onto a perch,
## must fit after the turn and the change in ground height.
func can_move(a: Animal, to: Vector3) -> bool:
	var height: float = 0.35 + 0.35 * a.spec.size
	return clear_step(a.pos, to, a.girth(), height) and room_for(a.pos, to, a.girth(), a)


func clear_step(from: Vector3, to: Vector3, radius: float, height: float) -> bool:
	var up := Vector3.UP * height
	(_body.shape as SphereShape3D).radius = radius
	_body.collision_mask = Config.LAYER_WORLD | Config.LAYER_NPCS
	if Aim.sweep(space, _body, from + up, to + up) != to + up:
		return false
	_body.transform.origin = to + up
	_body.motion = Vector3.ZERO
	return space.intersect_shape(_body, 1).is_empty() and not blocked(from + up, to + up)


## Test the segment, not just the destination. An elk can travel farther than a wolf is wide.
func room_for(from: Vector3, to: Vector3, radius: float, self_animal: Animal = null) -> bool:
	for other in around(from, from.distance_to(to) + radius + 0.6):
		if other == self_animal or other.state in [Animal.State.HIDDEN, Animal.State.RIDDEN]:
			continue
		if _crosses(from, to, other.pos, radius + other.girth()):
			return false
	for h in helpers:
		if h.kind == "wolf" and _crosses(from, to, h.pos, radius + 0.21):
			return false
	return true


static func _crosses(from: Vector3, to: Vector3, other: Vector3, gap: float) -> bool:
	# Two that started in contact can always separate.
	var nearest := Geometry3D.get_closest_point_to_segment(other, from, to)
	return nearest.distance_squared_to(other) < minf(gap * gap, from.distance_squared_to(other))
