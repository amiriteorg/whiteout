class_name Gaunt
extends Node3D
## The thing that hunts the party, and how it moves. There are no clips: a pose is a handful of numbers, and the body gets from one to
## the next a part at a time, each part on its own clock, snapping past where it should stop. Hands and feet hold on to the real ground.
## Joints may fold either way. Whatever the rest of it does, the head stays on whoever it is after.

signal cracked(at: Vector3, loud: float)

enum Mood { STANDS, DROPS, RUNS, HANGS, CREEPS, LISTENS }

# A pose, in degrees and metres, in the direction it faces (+z ahead, +x its left).
enum {
	HIP_Y, HIP_X, HIP_Z, PITCH, ROLL, YAW,  # where the pelvis is and how it lies; YAW 180 is belly up
	CURL, LEAN, TWIST,  # the spine, over its whole length; CURL > 0 folds it over the belly
	NECK, NECK_LEAN, NECK_TWIST,
	NOD, TILT, LOOK,  # the head: LOOK 1 keeps its blank face on the prey, 0 lets it hang
	AL_GRIP, AL_X, AL_Y, AL_Z, AL_ELBOW, AL_CLAW,  # left hand: on the ground there (GRIP 1), or that far from the shoulder
	AR_GRIP, AR_X, AR_Y, AR_Z, AR_ELBOW, AR_CLAW,
	LL_X, LL_Z, LL_KNEE, LL_HOCK,  # left foot, which way the knee goes (0 ahead, 180 back), how far the hock is behind the ankle
	LR_X, LR_Z, LR_KNEE, LR_HOCK,
	SIZE,
}
const PARTS := [[HIP_Y, YAW + 1], [CURL, TWIST + 1], [NECK, NECK_TWIST + 1], [NOD, LOOK + 1], [AL_GRIP, AL_CLAW + 1], [AR_GRIP, AR_CLAW + 1], [LL_X, LL_HOCK + 1], [LR_X, LR_HOCK + 1]]
const POSES := {
	"stoop": [1.74, 0, 0, 4, 0, 0, 42, 0, 0, 16, 0, 0, 80, 0, 0.8, 0, 0.44, -1.22, 0.36, 0, 6, 0, -0.44, -1.22, 0.36, 0, 6, 0.30, 0.30, 0, 24, -0.30, 0.30, 0, 24],
	"slump": [1.90, 0, 0, -2, 0, 0, 34, 0, 0, 84, 0, 0, 62, 8, 0.0, 0, 0.32, -1.34, 0.12, 0, 8, 0, -0.32, -1.34, 0.12, 0, 8, 0.30, 0.10, 0, 14, -0.30, 0.10, 0, 14],
	"lean": [1.72, 0.10, 0, 0, 8, 0, 26, -34, 14, 12, -52, 0, 40, -30, 0.35, 0, 0.62, -1.06, 0.30, 0, 6, 0, -0.26, -1.30, 0.22, 0, 10, 0.40, 0.10, 0, 20, -0.30, 0.24, 0, 20],
	"tilt": [1.70, 0, 0, 0, 0, 0, 22, 0, 0, 10, 42, 0, 30, 48, 0.75, 0, 0.62, -1.14, 0.10, 0, 20, 0, -0.62, -1.14, 0.10, 0, 20, 0.46, 0.12, 0, 22, -0.46, 0.12, 0, 22],
	"recoil": [1.72, 0, 0.05, -10, 0, 0, -28, 0, 0, 6, 0, 0, 62, 0, 0.0, 0, 0.20, -0.72, 1.06, 0, 0, 0, -0.20, -0.92, 0.92, 0, 0, 0.22, 0.45, 0, 34, -0.22, 0.28, 0, 34],
	"arch": [1.86, 0, -0.10, 12, 0, 180, -128, 0, 0, -46, 0, 0, 40, 180, 1.0, 0, 0.42, -1.16, 0.10, 150, 4, 0, -0.42, -1.16, 0.10, 150, 4, 0.30, -0.16, 180, -16, -0.30, -0.16, 180, -16],
	"crouch": [1.36, 0, -0.62, 46, 0, 0, 66, 0, 0, 34, 0, 0, 30, 0, 0.0, 1, 0.38, 0, 1.12, 0, -4, 1, -0.38, 0, 0.92, 0, -4, 0.30, -0.36, 0, 32, -0.30, -0.56, 0, 32],
	"spider": [1.12, 0, -0.45, 98, 0, 0, -22, 0, 0, -48, 0, 0, 60, 0, 1.0, 1, 0.86, 0, 1.02, 95, -8, 1, -0.86, 0, 0.72, 95, -8, 0.62, -0.95, 180, -24, -0.58, -0.10, 0, 26],
	"lunge": [1.10, 0, -0.55, 84, 0, 0, 10, 0, 0, -62, 0, 0, 70, 0, 1.0, 0, 0.30, -0.52, 1.28, 0, -14, 0, -0.36, -0.88, -0.20, 0, 10, 0.34, -1.35, 0, -26, -0.30, 0.22, 0, 40],
	"bridge": [1.36, 0, -0.42, 62, 0, 180, -72, 0, 0, -58, 0, 0, 40, 0, 0.55, 1, 0.46, 0, 0.98, 150, -8, 1, -0.46, 0, 0.72, 150, -8, 0.40, -0.92, 180, -8, -0.40, -0.70, 180, -8],
}
const STANDING := ["stoop", "tilt", "slump", "lean", "arch", "recoil"]
const STEP := 0.15  # seconds a hand or foot is in the air at a run
const STRIDE := 3.1  # metres it covers before the same hand comes down again
const BEAT := [0.0, 0.5, 0.56, 0.06]  # when each hold leaves the ground: crosswise, the hind feet a little late
const ORDER := [3, 2, 1, 0, 4, 5, 6, 7]  # the parts of it, in the order a slow change runs through them
const UP := Vector3.UP

var prey := Vector3.ZERO  # what the head is on
var ground: Callable  # (Vector3) -> height of the ground there, NAN if there is none
var calm := false  # nothing jerks: for whoever asked for less motion

var _bones: Skeleton3D
var _rest: Array[Transform3D] = []
var _up_of: PackedInt32Array = []
var _turn: Array[Basis] = []  # how far each bone is turned from its rest, in the space of the skeleton
var _i := {}
var _now := PackedFloat32Array()
var _want := PackedFloat32Array()
var _pace := PackedFloat32Array()
var _from_pose := PackedFloat32Array()
var _next := PackedFloat32Array()
# One a part: seconds until its next click, seconds between them, how many there are, how many are done, and how hard it is pulled.
var _delay := PackedFloat32Array()
var _every := PackedFloat32Array()
var _clicks := PackedInt32Array()
var _done := PackedInt32Array()
var _pull := PackedFloat32Array()
var _pose := ""
var _mood := Mood.STANDS
var _since := 0.0  # seconds in this mood
var _left := 0.0  # until the next pose
var _wrong := 0.0  # until something in it goes wrong
var _out := -1  # what has gone wrong, or -1
var _out_left := 0.0
var _gone := 0.0  # metres run, for the beat of its strides
var _clock := 0.0
var _rng := RandomNumberGenerator.new()
var _at := Vector3.INF
var _yaw := 0.0
var _vel := Vector3.ZERO
var _held: Array[Vector3] = []  # the four holds: left hand, right hand, left foot, right foot
var _from: Array[Vector3] = []
var _to: Array[Vector3] = []
var _step := PackedFloat32Array([1, 1, 1, 1])
var _beat := PackedFloat32Array([0, 0, 0, 0])


static func create() -> Gaunt:
	var g := Gaunt.new()
	g._build()
	return g


func _build() -> void:
	var model: Node3D = (load("res://assets/models/characters/gaunt.glb") as PackedScene).instantiate()
	add_child(model)
	_bones = model.find_children("*", "Skeleton3D", true, false)[0]
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = load("res://assets/materials/gaunt.tres")
		mesh.custom_aabb = AABB(Vector3(-3, -1, -3), Vector3(6, 5.5, 6))
	for b in _bones.get_bone_count():
		_i[_bones.get_bone_name(b)] = b
		_rest.append(_bones.get_bone_global_rest(b))
		_up_of.append(_bones.get_bone_parent(b))
		_turn.append(Basis.IDENTITY)
	_now.resize(SIZE)
	_want.resize(SIZE)
	_pace.resize(SIZE)
	_next.resize(SIZE)
	_delay.resize(PARTS.size())
	_every.resize(PARTS.size())
	_pull.resize(PARTS.size())
	_clicks.resize(PARTS.size())
	_done.resize(PARTS.size())
	_rng.seed = 7
	take("stoop", true)


func skin() -> ShaderMaterial:
	return load("res://assets/materials/gaunt.tres")


## Puts it into a pose: at once, slowly (head first, clicking), or all of it at the given pull.
func take(pose: String, at_once := false, pull := 0.0) -> void:
	_pose = pose
	_out = -1
	for k in SIZE:
		_next[k] = POSES[pose][k]
	_from_pose = _want.duplicate()
	for n in PARTS.size():
		var p: int = ORDER[n]
		_done[p] = 0
		var fine := pull == 0.0 and (p == 2 or p == 3) and not calm
		_clicks[p] = 6 if fine else 1
		_every[p] = 0.24 if fine else 0.0
		_pull[p] = 24.0 if fine else (pull if pull > 0.0 else 2.6)
		_delay[p] = 0.0 if at_once else (n * 0.22 if pull == 0.0 else n * 0.035)
	if at_once:
		_want = _next.duplicate()
		_now = _next.duplicate()
		_pace.fill(0.0)
		_done = _clicks.duplicate()


## Set down somewhere else, with nothing in between.
func put(at: Vector3, yaw: float) -> void:
	_at = at
	_yaw = yaw
	_vel = Vector3.ZERO
	_held.clear()
	for k in 4:
		_held.append(_floor(_home(k)))
	_from = _held.duplicate()
	_to = _held.duplicate()
	_step.fill(1.0)


func set_mood(mood: Mood) -> void:
	if mood == _mood:
		return
	_mood = mood
	_since = 0.0
	_left = 0.0


func drive(delta: float, at: Vector3, yaw: float) -> void:
	if _at == Vector3.INF or _at.distance_to(at) > 6.0:
		put(at, yaw)
	_clock += delta
	_since += delta
	var before := _at
	# It pulls itself along: a little faster as each pair of holds takes the weight.
	var haul := 9.0 if calm else 10.0 + 5.0 * sin(_gone / STRIDE * TAU * 2.0)
	_at = _at.lerp(at, 1.0 - exp(-haul * delta))
	_gone += Vector2(_at.x - before.x, _at.z - before.z).length()
	_yaw = lerp_angle(_yaw, yaw, 1.0 - exp(-8.0 * delta))
	_vel = _vel.lerp((_at - before) / maxf(delta, 0.001), 1.0 - exp(-10.0 * delta))
	_decide(delta)
	var steps := ceili(delta * 90.0)
	for s in steps:
		_spring(delta / steps)
	_holds(delta)
	_solve()


# --- what it does next ------------------------------------------------------------------------------------------------

func _decide(delta: float) -> void:
	if _out >= 0:
		_out_left -= delta
		if _out_left <= 0.0:
			_mend()
	_left -= delta
	if _left <= 0.0:
		match _mood:
			Mood.STANDS:
				# It winds itself into another shape, and then nothing at all for a while.
				var others := STANDING.filter(func(p: String) -> bool: return p != _pose)
				_change(others[_rng.randi() % others.size()], 0.0)
				_left = _rng.randf_range(5.5, 8.5)
				_wrong = _rng.randf_range(3.2, 4.2)
			Mood.DROPS:
				# Slowly over backwards, and only then down on its hands.
				_change("arch" if _since < 0.05 else ("crouch" if _pose == "arch" else "spider"), 4.2 if _since < 0.05 else 9.0)
				_left = 1.15 if _pose == "arch" else 0.5
			Mood.RUNS:
				_change("spider" if _pose != "spider" else ("bridge" if _rng.randf() < 0.6 else "lunge"), 6.5)
				_left = _rng.randf_range(2.2, 3.4) if _pose != "lunge" else 0.7
				_wrong = 1.1
			Mood.HANGS:
				_left = 1.0
			Mood.CREEPS:
				# On its hands, belly up as often as not, each hand put down as if the snow could hear it.
				_change("bridge" if _pose == "spider" else "spider", 2.4)
				_left = _rng.randf_range(4.0, 6.0)
				_wrong = 2.2
			Mood.LISTENS:
				# Everything stops but the head, which goes round in small clicks until it has you.
				if not _pose in ["spider", "crouch", "bridge"]:
					_change("crouch", 0.0)
				_left = 20.0
				_wrong = 0.5
	_wrong -= delta
	if _wrong > 0.0 or calm or _out >= 0 or _mood == Mood.HANGS or _mood == Mood.DROPS:
		return
	_wrong = 100.0  # once a pose
	var way := 1.0 if _rng.randf() < 0.5 else -1.0
	if _mood == Mood.LISTENS:
		_wrong = 2.4
		_break(TILT, way * [70.0, 115.0, 160.0][_rng.randi() % 3])
		return
	match _rng.randi() % (4 if _mood == Mood.STANDS else 2):
		0:
			_break(TILT, way * [180.0, 110.0, 145.0][_rng.randi() % 3])
		1:
			_break(NECK_LEAN, way * _rng.randf_range(55, 85))
		2:
			_break(AL_ELBOW if way > 0.0 else AR_ELBOW, 180.0)
		3:
			_break(LL_KNEE if way > 0.0 else LR_KNEE, way * 80.0)


func _change(pose: String, pull: float) -> void:
	if pose != _pose:
		take(pose, false, 6.0 if calm and pull == 0.0 else pull)
		cracked.emit(_head_at(), 0.7)


func _part_of(what: int) -> int:
	for p in PARTS.size():
		if what >= PARTS[p][0] and what < PARTS[p][1]:
			return p
	return 0


## One joint goes, all at once, where it shouldn't. It stays like that.
func _break(what: int, by: float) -> void:
	_out = what
	_out_left = _rng.randf_range(1.1, 1.8)
	_want[what] = POSES[_pose][what] + by
	_pull[_part_of(what)] = 20.0
	cracked.emit(_head_at(), 1.0)


## And is wound back, a click at a time.
func _mend() -> void:
	var p := _part_of(_out)
	_out = -1
	_from_pose = _want.duplicate()
	_done[p] = 0
	_clicks[p] = 5
	_every[p] = 0.16
	_delay[p] = 0.0
	_pull[p] = 24.0


func _head_at() -> Vector3:
	return _at + UP * 1.9


func _spring(dt: float) -> void:
	for p in PARTS.size():
		if _done[p] < _clicks[p]:
			_delay[p] -= dt
			if _delay[p] <= 0.0:
				_done[p] += 1
				_delay[p] += _every[p]
				var share := float(_done[p]) / _clicks[p]
				for k in range(PARTS[p][0], PARTS[p][1]):
					_want[k] = lerpf(_from_pose[k], _next[k], share)
				if _clicks[p] > 1 and p == 3:
					cracked.emit(_head_at(), 0.28)
		# Clicks go a hair too far; slow pulls arrive and stop.
		var w := minf(_pull[p], 9.0) if calm else _pull[p]
		var damp := 2.0 * w * (0.62 if w > 15.0 and not calm else 1.0)
		for k in range(PARTS[p][0], PARTS[p][1]):
			_pace[k] += (w * w * (_want[k] - _now[k]) - damp * _pace[k]) * dt
			_now[k] += _pace[k] * dt


# --- hands and feet ---------------------------------------------------------------------------------------------------

func _facing() -> Basis:
	return Basis(UP, _yaw)


## Where a hold would like to be, for the pose and the speed it is going at.
func _home(k: int) -> Vector3:
	var over := cos(deg_to_rad(_now[YAW]))  # rolled on to its back, left is right
	var x: float = _now[[AL_X, AR_X, LL_X, LR_X][k]] * over
	var z: float = _now[[AL_Z, AR_Z, LL_Z, LR_Z][k]]
	return _at + _facing() * Vector3(x, 0, z) 


func _floor(at: Vector3) -> Vector3:
	if ground.is_valid():
		var y: float = ground.call(at)
		if not is_nan(y):
			return Vector3(at.x, y, at.z)
	return Vector3(at.x, _at.y, at.z)


func _holds(delta: float) -> void:
	var way := Vector3(_vel.x, 0, _vel.z)
	var fast := way.length()
	var running := fast > 1.2
	var worst := -1
	var most := 0.14
	var up := 0
	for k in 4:
		var hangs: bool = k < 2 and _want[[AL_GRIP, AR_GRIP][k]] < 0.5
		if _step[k] < 1.0:
			up += 1
			_step[k] = minf(_step[k] + delta / (STEP if fast > 4.0 else (0.46 if running else 0.34)), 1.0)
			var t := _step[k]
			_held[k] = _from[k].lerp(_to[k], t * t * (3.0 - 2.0 * t)) + UP * sin(t * PI) * (0.14 + minf(fast * 0.04, 0.28))
			continue
		if hangs:
			_held[k] = _floor(_home(k))
			continue
		var off := _home(k) - _held[k]
		off.y = 0.0
		if running:
			# Long even strides, one after another: the ground is taken as far ahead as it is let go behind.
			var beat := fposmod(_gone / STRIDE + BEAT[k], 1.0)
			var due: bool = beat < float(_beat[k])
			_beat[k] = beat
			if due or off.length() > STRIDE * 0.42:
				_lift(k, way.normalized() * minf(STRIDE * 0.32, fast * 0.2) + way * STEP)
		elif off.length() > most:
			most = off.length()
			worst = k
	if worst >= 0 and up == 0:  # standing, one foot at a time
		_lift(worst, Vector3.ZERO)


func _lift(k: int, ahead: Vector3) -> void:
	_from[k] = _held[k]
	_to[k] = _floor(_home(k) + ahead)
	_step[k] = 0.0


# --- the body, from the pelvis out ------------------------------------------------------------------------------------

func _rad(k: int) -> float:
	return deg_to_rad(_now[k])


func _solve() -> void:
	var face := _facing()
	var low := (_held[2].y + _held[3].y) * 0.5  # it stands on its holds, not on a line
	var breath := 0.012 * sin(_clock * 1.7)
	var hips := _at + face * Vector3(_now[HIP_X], 0, _now[HIP_Z])
	hips.y = lerpf(_at.y, low, 0.7) + _now[HIP_Y] + breath
	global_transform = Transform3D(Basis.IDENTITY, _at)
	hips -= _at
	var b := face * Basis(Vector3.RIGHT, _rad(PITCH)) * Basis(Vector3.BACK, _rad(ROLL)) * Basis(UP, _rad(YAW))
	_turn[_i.hips] = b
	_bones.set_bone_pose_position(_i.hips, hips)
	var p := hips
	# Spine: each joint takes its share, and the share runs up it like something swallowed.
	var trunk := ["hips", "spine1", "spine2", "spine3", "spine4", "chest"]
	for k in range(1, 6):
		p += b * _along(trunk[k - 1], trunk[k])
		var wave := 0.0 if calm else 0.022 * sin(_clock * 1.9 - k * 1.1)
		b = b * Basis(Vector3.RIGHT, _rad(CURL) / 5.0 + wave * 0.6) * Basis(Vector3.BACK, _rad(LEAN) / 5.0) * Basis(UP, _rad(TWIST) / 5.0)
		_turn[_i[trunk[k]]] = b
	var chest := b
	var chest_at := p
	p += b * _along("chest", "neck1")
	for k in range(1, 6):
		b = b * Basis(Vector3.RIGHT, _rad(NECK) / 5.0) * Basis(Vector3.BACK, _rad(NECK_LEAN) / 5.0) * Basis(UP, _rad(NECK_TWIST) / 5.0)
		_turn[_i["neck%d" % k]] = b
		p += b * _along("neck%d" % k, "neck%d" % (k + 1) if k < 5 else "head")
	_turn[_i.head] = _head(b, p)
	for s in 2:
		_arm(s, chest, chest_at, face)
		_leg(s, hips, face)
	for bone in _turn.size():
		var parent := _up_of[bone]
		var base := _turn[bone] * _rest[bone].basis
		if parent >= 0:
			base = (_turn[parent] * _rest[parent].basis).inverse() * base
		_bones.set_bone_pose_rotation(bone, base.get_rotation_quaternion())


func _along(a: String, b: String) -> Vector3:
	return _rest[_i[b]].origin - _rest[_i[a]].origin


## Its face is the top of the skull as it is built: chin along +z, face along +y.
func _head(neck: Basis, at: Vector3) -> Basis:
	var roll := _rad(TILT)
	var loose := neck * Basis(Vector3.RIGHT, _rad(NOD)) * Basis(UP, roll)
	if _now[LOOK] <= 0.01:
		return loose
	var to := (prey - _at - at).normalized()
	var chin := (-UP - to * to.dot(-UP)).normalized()
	if not chin.is_normalized():
		return loose
	chin = chin.rotated(to, roll)
	var fixed := Basis(to.cross(chin), to, chin)
	return Basis(loose.get_rotation_quaternion().slerp(fixed.get_rotation_quaternion(), clampf(_now[LOOK], 0.0, 1.0)))


## Turns what lies along `d0`, with `h0` across it, on to `d1` and `h1`.
static func _swing(d0: Vector3, h0: Vector3, d1: Vector3, h1: Vector3) -> Basis:
	return _frame(d1, h1) * _frame(d0, h0).transposed()


static func _frame(d: Vector3, h: Vector3) -> Basis:
	d = d.normalized()
	var x := d.cross(h)
	if x.length_squared() < 1e-6:
		x = d.cross(Vector3(0.31, 0.7, 0.64))
	x = x.normalized()
	return Basis(x, d, x.cross(d))


## The joint between two lengths that have to span `a` to `c`, on the side `pole` points to.
static func _bend(a: Vector3, c: Vector3, l1: float, l2: float, pole: Vector3) -> Vector3:
	var to := c - a
	var far := clampf(to.length(), absf(l1 - l2) + 0.02, l1 + l2 - 0.004)
	var axis := to.normalized()
	var x := (l1 * l1 - l2 * l2 + far * far) / (2.0 * far)
	var side := pole - axis * pole.dot(axis)
	side = side.normalized() if side.length() > 0.001 else axis.cross(Vector3.RIGHT).normalized()
	return a + axis * x + side * sqrt(maxf(l1 * l1 - x * x, 0.0))


func _arm(s: int, chest: Basis, chest_at: Vector3, face: Basis) -> void:
	var tag := "_l" if s == 0 else "_r"
	var hand_side := 1.0 if s == 0 else -1.0
	var k := s * (AR_GRIP - AL_GRIP)
	var clav := chest_at + chest * _along("chest", "clav" + tag)
	var reach := chest * _along("clav" + tag, "arm" + tag)
	var over := cos(_rad(YAW))
	var hung := clav + reach + face * Vector3(_now[AL_X + k] * over, _now[AL_Y + k], _now[AL_Z + k])
	var grip := clampf(_now[AL_GRIP + k], 0.0, 1.0)
	var held := _held[s] - _at + UP * 0.075
	var target := hung.lerp(held, grip)
	# The shoulder comes out of its place after the hand.
	var pull := target - clav - reach
	var far := maxf(pull.length() - 1.36, 0.0)
	var girdle := _swing(reach, chest.z, reach + pull.normalized() * minf(far * 0.5, 0.14), chest.z) * chest
	_turn[_i["clav" + tag]] = girdle
	var shoulder := clav + girdle * _along("clav" + tag, "arm" + tag)
	var upper := _along("arm" + tag, "fore" + tag)
	var lower := _along("fore" + tag, "hand" + tag)
	var axis := (target - shoulder).normalized()
	var outside := hand_side * over
	var pole := (face * Vector3(outside * 0.55, 0.15, -0.85)).rotated(axis, _rad(AL_ELBOW + k) * outside)
	var elbow := _bend(shoulder, target, upper.length(), lower.length(), pole)
	var wrist := elbow + (target - elbow).normalized() * lower.length()
	var fold := (elbow - (shoulder + wrist) * 0.5)
	_turn[_i["arm" + tag]] = _swing(upper, Vector3.FORWARD, elbow - shoulder, fold)
	_turn[_i["fore" + tag]] = _swing(lower, Vector3.FORWARD, wrist - elbow, fold)
	# The hand: flat on the ground with the fingers fanned, or hanging off the wrist.
	var d0 := upper.normalized()
	var palm0 := d0.cross(Vector3.BACK) * hand_side
	var out := face * Vector3(outside * 0.30, 0, 1)
	var droop := ((wrist - elbow).normalized() + Vector3.DOWN * 0.5 + face.z * 0.1).normalized()
	var flat := _swing(d0, palm0, out - UP * 0.12, Vector3.DOWN)
	var limp := _swing(d0, palm0, droop, face * Vector3(-outside, 0, -0.25))
	var hand := Basis(limp.get_rotation_quaternion().slerp(flat.get_rotation_quaternion(), grip))
	_turn[_i["hand" + tag]] = hand
	var hinge := d0.cross(palm0).normalized()
	for f in 5:
		var ripple := 0.0 if calm else 9.0 * sin(_clock * 1.7 + f * 0.9 + s * 2.0) * (1.0 - grip)
		var curl := deg_to_rad(_now[AL_CLAW + k] + ripple)
		var b := hand
		for joint: String in ["a", "b", "c"]:
			# On the ground they stand up in the middle, like legs.
			var arch: float = {"a": -0.62, "b": 0.95, "c": 0.22}[joint] * grip
			b = b * Basis(hinge, curl + arch)
			_turn[_i["f%d%s%s" % [f, joint, tag]]] = b


func _leg(s: int, hips: Vector3, face: Basis) -> void:
	var tag := "_l" if s == 0 else "_r"
	var k := s * (LR_X - LL_X)
	var hip := hips + _turn[_i.hips] * _along("hips", "thigh" + tag)
	var ankle := _held[2 + s] - _at + UP * 0.15
	var thigh := _along("thigh" + tag, "shin" + tag)
	var shin := _along("shin" + tag, "shank" + tag)
	var shank := _along("shank" + tag, "foot" + tag)
	var long := shank.length()
	var reach := thigh.length() + shin.length() - 0.02
	var out := Vector3(ankle.x - hip.x, 0, ankle.z - hip.z)
	out = out - face.z * out.dot(face.z)  # sideways part: the shank leans with the leg
	var hock := ankle + (UP - face.z * tan(_rad(LL_HOCK + k)) - out * 0.35).normalized() * long
	for n in 5:
		if hip.distance_to(hock) <= reach:
			break
		hock = hip + (hock - hip).normalized() * reach
		hock = ankle + (hock - ankle).normalized() * long
	if hip.distance_to(hock) > reach:  # too far for it: the foot comes off the ground
		hock = hip + (hock - hip).normalized() * reach
		ankle = hock + (ankle - hock).normalized() * long
	var axis := (hock - hip).normalized()
	var pole := (face.z + UP * 0.15).rotated(axis, _rad(LL_KNEE + k))
	var knee := _bend(hip, hock, thigh.length(), shin.length(), pole)
	_turn[_i["thigh" + tag]] = _swing(thigh, Vector3.BACK, knee - hip, knee - (hip + hock) * 0.5)
	_turn[_i["shin" + tag]] = _swing(shin, Vector3.BACK, hock - knee, knee - (hip + hock) * 0.5)
	_turn[_i["shank" + tag]] = _swing(shank, Vector3.BACK, ankle - hock, face.z)
	# Feet lie flat, turned out a little, and peel off when they step.
	var peel := sin(_step[2 + s] * PI) * 0.7
	var foot := face * Basis(Vector3.RIGHT, peel) * Basis(UP, 0.0)
	_turn[_i["foot" + tag]] = foot
	_turn[_i["toes" + tag]] = foot * Basis(Vector3.RIGHT, -peel * 0.6)
