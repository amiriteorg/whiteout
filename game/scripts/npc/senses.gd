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
var night := false
var storm := false
var now := 0.0  # seconds
var space: PhysicsDirectSpaceState3D
var world: WorldBuilder.World
var events: Array[Array] = []  # what minds want the room to do: ["knock", hostile id], ["breach", id], ...
var _cells := {}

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
