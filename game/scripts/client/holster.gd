class_name Holster
extends RefCounted
## The steel catch on somebody's back, or the one at the hip, and what hangs on it. A weapon that is let go near it is pulled in: slowly at first, then all at
## once, and it knocks against the pack when it arrives. From then on it rides there: it leans after every start, stop and turn, and settles.

signal snapped(at: Vector3, on_back: bool)

const TO_BACK := 0.20
const GRIP := 0.07  # the handle behind a shield goes between the straps, not on top of them
const FOLDS := 0.5  # and folds down against it there: half as deep
const TO_HAND := 0.13
const TUCK := 0.024  # deeper at the hip: a coat hangs closer to the leg when it is worn than as it was cut
## How a weapon lies on the back: what turns its flat side to the pack, and how far it leans. The second one leans the other way.
static var LIES := {"hit": [Basis(Vector3.UP, PI / 2) * Basis(Vector3.RIGHT, -PI / 2), 0.62], "bolt": [Basis(Vector3.RIGHT, -PI / 2), 0.5],
	"draw": [Basis(Vector3.UP, PI / 2), 0.55], "melee": [Basis.IDENTITY, 0.7], "off": [Basis(Vector3.UP, PI / 2), 0.0]}
const CELL := 0.04  # how finely the shape of the pack is known
const SAG := [-0.32, -0.24, -0.16, -0.08, 0.0, 0.08, 0.16, 0.24, 0.32]  # how far a weapon may tip to lie along the pack

## The same at the hip: barrel down, grip to the rear, flat against the thigh.
## A blade hangs lower and points down behind the leg, where the knee doesn't go: the hilt is what the hand finds at the belt.
static var AT_HIP := {"hit": [Basis(Vector3.BACK, Vector3.LEFT, Vector3.DOWN), -0.12], "bolt": [Basis(Vector3.LEFT, Vector3.FORWARD, Vector3.DOWN), -0.25],
	"melee": [Basis(Vector3.BACK, Vector3.DOWN, Vector3.RIGHT), 0.62, Vector3(0.10, -0.10, 0)]}

var back: Node3D  # the catch itself; its -Z points away from the body
var lies := LIES
var tuck := 0.0
var over := Vector3(0, 0.22, -0.16)  # the way round the body on the way there
var shape := {}  # cell -> how far the pack reaches behind the catch there
var _fitted := {}  # what lies on the back, in order -> where each of them lies
var _pieces := {}  # node -> {hand, how, rest, way: 0 in the hand, 1 on the back, goal, wait, from, roll, spin}
var _order: Array[Node3D] = []  # on the back, innermost first
var winged := 0.0  # 0 to 1, how far the wings are out: what leans across the back stands up between them, and a shield lies on top
var _last := Vector3.INF
var _vel := Vector3.ZERO
var _pull := Vector3.ZERO


func add(node: Node3D, hand: Node3D, how: String) -> void:
	_pieces[node] = {"hand": hand, "how": how, "rest": Transform3D.IDENTITY, "way": 0.0, "goal": 0.0, "wait": 0.0, "from": Transform3D.IDENTITY, "roll": 0.0, "spin": 0.0, "lean": 0.0}


func on_back(node: Node3D) -> bool:
	return _pieces.has(node) and _pieces[node].goal > 0.5


## Towards the back after `wait` seconds, the time the arm needs to reach over the shoulder.
func stow(node: Node3D, wait := 0.0, at_once := false) -> void:
	var p: Dictionary = _pieces[node]
	if p.goal > 0.5:
		return
	p.goal = 1.0
	p.wait = wait
	# A shield covers whatever else is there.
	if p.how == "off" or _order.is_empty() or _pieces[_order[-1]].how != "off":
		_order.append(node)
	else:
		_order.insert(_order.size() - 1, node)
	_arrange()
	if at_once:
		p.wait = 0.0
		p.way = 1.0
		_home(node, back, p.rest)
	elif wait == 0.0:
		_let_go(node, back)


func draw(node: Node3D, at_once := false) -> void:
	var p: Dictionary = _pieces[node]
	if p.goal > 0.5:
		_order.erase(node)
		_arrange()
		p.goal = 0.0
		if p.wait > 0.0:  # it never left the hand
			p.wait = 0.0
			p.way = 0.0
		else:
			_let_go(node, p.hand)
	if at_once and p.way > 0.0:
		p.way = 0.0
		_home(node, p.hand, Transform3D.IDENTITY)
		snapped.emit(node.global_position, false)


func step(delta: float) -> void:
	_feel(delta)
	for node: Node3D in _pieces:
		var p: Dictionary = _pieces[node]
		if p.wait > 0.0:
			p.wait -= delta
			if p.wait > 0.0:
				continue
			p.wait = 0.0
			_let_go(node, back)
		if p.way != p.goal:
			p.way = move_toward(p.way, p.goal, delta / (TO_BACK if p.goal > 0.5 else TO_HAND))
			var there: bool = p.way == p.goal
			_fly(node, p)
			if there:
				p.spin = 7.0 * signf(p.rest.basis.y.x + 0.001) if p.goal > 0.5 else 0.0
				snapped.emit(node.global_position, p.goal > 0.5)
		elif p.goal > 0.5:
			# Hung from one point, held by a strong pull: it swings about the catch, never through the pack.
			var lean: float = asin(clampf(p.rest.basis.y.x, -1.0, 1.0))
			p.spin += (-p.roll * 170.0 - p.spin * 11.0 - _pull.x * 0.55 - _pull.y * 0.35 * lean) * delta
			p.roll = clampf(p.roll + p.spin * delta, -0.20, 0.20)
			var lift := absf(p.roll) * 0.05 + winged * (0.18 if p.how == "off" else 0.05)
			node.transform = Transform3D(Basis(Vector3.BACK, p.roll - p.lean * winged * 0.8), Vector3(0, 0, -lift)) * p.rest * _scaled(node)


## How the back is being thrown about, in its own frame.
func _feel(delta: float) -> void:
	var here := back.global_position
	if _last == Vector3.INF or _last.distance_to(here) > 3.0 or delta <= 0.0:
		_vel = Vector3.ZERO
		_pull = Vector3.ZERO
	else:
		var now := (here - _last) / delta
		var push := (back.global_basis.orthonormalized().inverse() * ((now - _vel) / delta)).limit_length(60.0)
		_pull = _pull.lerp(push, 1.0 - exp(-30.0 * delta))
		_vel = now
	_last = here


func _let_go(node: Node3D, to: Node3D) -> void:
	node.reparent(to, true)
	_pieces[node].from = node.transform


func _home(node: Node3D, to: Node3D, at: Transform3D) -> void:
	if node.get_parent() != to:
		node.reparent(to, false)
	node.transform = at * _scaled(node, to != back)


func _size(node: Node3D, in_hand := false) -> Vector3:
	var size: Vector3 = Vector3.ONE * node.get_meta("held" if in_hand else "size", 1.0)
	return size * Vector3(FOLDS, 1, 1) if not in_hand and _pieces[node].how == "off" else size


func _scaled(node: Node3D, in_hand := false) -> Transform3D:
	return Transform3D(Basis.from_scale(_size(node, in_hand)), Vector3.ZERO)


## Over the shoulder, not through it. A magnet pulls harder the nearer it is, so most of the way is covered in the last moment.
func _fly(node: Node3D, p: Dictionary) -> void:
	var to_back: bool = p.goal > 0.5
	var t: float = p.way if to_back else 1.0 - p.way
	var u := pow(t, 2.2)
	var from: Transform3D = p.from
	var to: Transform3D = p.rest if to_back else Transform3D.IDENTITY
	var half := (from.origin + to.origin) * 0.5
	if to_back:
		half += over
	else:
		half += node.get_parent().global_basis.orthonormalized().inverse() * (back.global_basis.orthonormalized() * Vector3(0, over.y, 0))
	var at := from.origin.lerp(half, u).lerp(half.lerp(to.origin, u), u)
	var turn := from.basis.get_rotation_quaternion().slerp(to.basis.get_rotation_quaternion(), smoothstep(0.0, 1.0, minf(u * 1.25, 1.0)))
	var size := _size(node, to_back).lerp(_size(node, not to_back), u)
	node.transform = Transform3D(Basis(turn).scaled_local(size), at) if t < 1.0 else to * _scaled(node, not to_back)


## Each lies against what is already there and touches it; two long ones cross.
func _arrange() -> void:
	var key := ""
	for node in _order:
		key += str(node.get_instance_id()) + " "
	if not _fitted.has(key):
		var under := shape.duplicate()
		var side := 1.0
		var rests: Array[Transform3D] = []
		for node in _order:
			var lie: Array = lies[_pieces[node].how]
			var best := Transform3D.IDENTITY
			var closest := INF
			for sag: float in SAG if not shape.is_empty() else [0.0]:
				var turn: Basis = Basis(Vector3.RIGHT, sag) * Basis(Vector3.BACK, lie[1] * side) * (lie[0] as Basis)
				var at := Transform3D(turn, Vector3(0, -0.04, 0) + (lie[2] if lie.size() > 2 else Vector3.ZERO) - turn * _room(node).get_center())
				var gap := INF
				var mean := 0.0
				var over := 0
				for v in _points(node):
					var w := at * v
					var cell := Vector2i(roundi(w.x / CELL), roundi(w.y / CELL))
					if under.has(cell):
						gap = minf(gap, under[cell] - w.z)
						mean += under[cell] - w.z
						over += 1
				if over == 0:
					gap = 0.0
					mean = 0.0
				# What counts is how much air is left between the two, and a weapon that stands off the back looks worse than one that lies.
				var air := (mean / maxi(over, 1) - gap) + absf(sag) * 0.04
				if air < closest:
					closest = air
					best = Transform3D(turn, at.origin + Vector3(0, 0, gap - 0.004 + tuck + (GRIP if _pieces[node].how == "off" else 0.0)))
			rests.append(best)
			for v in _points(node):
				var w := best * v
				var cell := Vector2i(roundi(w.x / CELL), roundi(w.y / CELL))
				under[cell] = minf(under.get(cell, 0.0), w.z)
			if _pieces[node].how != "off":
				side = -side
		_fitted[key] = rests
	var way := 1.0
	for i in _order.size():
		var p: Dictionary = _pieces[_order[i]]
		p.rest = _fitted[key][i]
		p.lean = lies[p.how][1] * way
		if p.how != "off":
			way = -way


## The surface of a weapon as points close enough together that nothing slips between them.
func _points(node: Node3D) -> PackedVector3Array:
	if node.has_meta("points"):
		return node.get_meta("points")
	var seen := {}
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if mesh.has_meta(&"loose"):
			continue
		var at := mesh.transform
		var up := mesh.get_parent() as Node3D
		while up != null and up != node:
			at = up.transform * at
			up = up.get_parent() as Node3D
		var faces := mesh.mesh.get_faces()
		for i in range(0, faces.size(), 3):
			for k in 3:
				var a := at * faces[i + k]
				var b := at * faces[i + (k + 1) % 3]
				var n := maxi(ceili(a.distance_to(b) / CELL), 1)
				for j in n:
					var v := a.lerp(b, float(j) / n)
					v *= _size(node)
					seen[Vector3i((v / 0.02).round())] = v
	var out := PackedVector3Array(seen.values())
	node.set_meta("points", out)
	return out


func _room(node: Node3D) -> AABB:
	if node.has_meta("room"):
		return node.get_meta("room")
	var room := AABB()
	var first := true
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if mesh.has_meta(&"loose"):
			continue
		var at := mesh.transform
		var up := mesh.get_parent() as Node3D
		while up != null and up != node:
			at = up.transform * at
			up = up.get_parent() as Node3D
		room = at * mesh.get_aabb() if first else room.merge(at * mesh.get_aabb())
		first = false
	room = AABB(room.position * _size(node), room.size * _size(node))
	node.set_meta("room", room)
	return room
