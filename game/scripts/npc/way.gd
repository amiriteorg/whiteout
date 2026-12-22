class_name Way
extends RefCounted
## Where the Still Ones can walk: a coarse map of the valley floor, felt out with rays a little at a time after the world stands.
## They walk straight at what they want when nothing is between, and ask this for a way round when something is.

const CELL := 1.6
const PER_TICK := 1500
const STEEP := 1.5  # a neighbour this much higher or lower is a wall, a bank or an edge

var ready := false
var _grid := AStarGrid2D.new()
var _heights := PackedFloat32Array()
var _side := 0
var _next := 0
var _reach := 0.0


func _init(reach: float) -> void:
	_reach = reach
	_side = int(reach * 2.0 / CELL)
	_heights.resize(_side * _side)
	_grid.region = Rect2i(0, 0, _side, _side)
	_grid.cell_size = Vector2.ONE * CELL
	_grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_grid.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	_grid.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	_grid.update()


## Call once per tick until it is ready.
func grow(space: PhysicsDirectSpaceState3D, budget := PER_TICK) -> void:
	if ready:
		return
	var query := PhysicsRayQueryParameters3D.new()
	query.collision_mask = Config.LAYER_WORLD
	var last := mini(_next + budget, _heights.size())
	while _next < last:
		var at := _centre(Vector2i(_next % _side, _next / _side))
		query.from = Vector3(at.x, 160.0, at.y)
		query.to = Vector3(at.x, -40.0, at.y)
		var hit := space.intersect_ray(query)
		_heights[_next] = hit.position.y if not hit.is_empty() else -1000.0
		_next += 1
	if _next < _heights.size():
		return
	for y in _side:
		for x in _side:
			var h := _heights[y * _side + x]
			var wall := h < -100.0 or x == 0 or y == 0 or x == _side - 1 or y == _side - 1
			if not wall:
				for d: int in [-1, 1, -_side, _side]:
					wall = wall or absf(_heights[y * _side + x + d] - h) > STEEP
			if wall:
				_grid.set_point_solid(Vector2i(x, y))
	ready = true


## The way from one place to another, or empty when there is none worth walking.
func between(from: Vector3, to: Vector3) -> PackedVector3Array:
	var out := PackedVector3Array()
	if not ready:
		return out
	var a := _open_near(_cell(from))
	var b := _open_near(_cell(to))
	if a.x < 0 or b.x < 0:
		return out
	for p in _grid.get_id_path(a, b, true):
		var at := _centre(p)
		out.append(Vector3(at.x, _heights[p.y * _side + p.x], at.y))
	return out


func _cell(at: Vector3) -> Vector2i:
	return Vector2i(int((at.x + _reach) / CELL), int((at.z + _reach) / CELL)).clamp(Vector2i.ZERO, Vector2i.ONE * (_side - 1))


func _centre(c: Vector2i) -> Vector2:
	return (Vector2(c) + Vector2(0.5, 0.5)) * CELL - Vector2.ONE * _reach


func _open_near(c: Vector2i) -> Vector2i:
	for r in 4:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				var n := c + Vector2i(dx, dy)
				if maxi(absi(dx), absi(dy)) == r and _grid.is_in_boundsv(n) and not _grid.is_point_solid(n):
					return n
	return Vector2i(-1, -1)
