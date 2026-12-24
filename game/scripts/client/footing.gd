class_name Footing
extends SkeletonModifier3D
## Inverse kinematics for everything with legs and a head: feet find the ground they are really over, hips give way on slopes,
## and eyes follow what matters. Runs after the animation, so the clips stay the source of all movement.

const REACH := 0.75  # metres a foot may be moved, times `size`

## Set by the owner every frame.
var grounded := true
var gaze := Vector3.INF  # world point to look at
var carriage := Vector2.ZERO  # how far the trunk leans, radians: forward, and to its left
var turned := 0.0  # how far the hips turn to the left without the shoulders and the feet, radians, and how far they sink, metres
var sunk := 0.0
var bare := PackedInt32Array()  # bones whose part has come off: they stay shrunk to nothing, whatever the clip says
var weight := 1.0  # 0 turns the legs off (far away, sitting, in the air)

## Shared by everyone: where the camera is, what the wind does, and how far away this is still worth its cost.
static var eye := Vector3.INF
static var ahead := Vector3.ZERO  # which way it looks
static var wind := Vector3.ZERO
static var reach := 30.0

const LOOSE := {"scarf": [0.55, 0.32, 0.9], "scarf_b": [0.55, 0.32, 0.9], "hair": [5.0, 0.55, 0.3], "hair_b": [3.0, 0.5, 0.4], "hair_c": [3.0, 0.5, 0.4],
	"coat_l": [3.0, 0.55, 0.4], "coat_r": [3.0, 0.55, 0.4], "coat_b": [2.6, 0.5, 0.4], "skirt_fl": [6.0, 0.55, 0.2], "skirt_fr": [6.0, 0.55, 0.2],
	"skirt_l": [5.0, 0.5, 0.3], "skirt_r": [5.0, 0.5, 0.3], "skirt_bl": [4.0, 0.5, 0.3], "skirt_br": [4.0, 0.5, 0.3], "skirt_lamp": [1.2, 0.18, 1.0],
	"tail": [1.6, 0.4, 0.5], "mane": [2.6, 0.5, 0.4], "ribbon_l": [0.35, 0.25, 0.1], "ribbon_r": [0.35, 0.25, 0.1]}  # stiffness, drag, gravity

var loose: SpringBoneSimulator3D
var size := 1.0
var body: Node3D  # its +Y is the clip's floor plane
var _legs: Array[Array] = []  # [upper, lower, foot, smoothed offset, ground normal]
var _hips := -1
var _necks: Array[int] = []
var _back: Array[int] = []
var _drop := 0.0
var _pitch := 0.0  # four legs: how far the trunk tips forward, radians
var _on := 0.0
var _look := Vector2.ZERO
var _gaze_on := 0.0
var _arms := [[], []]  # right, left: [upper, lower, hand]
var _reach := [0.0, 0.0]  # seconds each arm still reaches over its shoulder
var _reached := [0.0, 0.0]  # how far it is there
var _low := [false, false]  # to the hip instead


static func attach(skeleton: Skeleton3D, owner_node: Node3D, scale_: float) -> Footing:
	var f := Footing.new()
	f.body = owner_node
	f.size = scale_
	f._hips = skeleton.find_bone("hips")
	for prefix: String in ["", "front_", "hind_"]:
		for side: String in ["_l", "_r"]:
			var part := "" if prefix != "" else "_leg"  # animals: front_upper_l; people: upper_leg_l
			var upper := skeleton.find_bone(prefix + "upper" + part + side)
			var lower := skeleton.find_bone(prefix + "lower" + part + side)
			var foot := skeleton.find_bone(prefix + "cannon" + side)
			if foot < 0:
				foot = skeleton.find_bone(prefix + "foot" + side)
			if upper >= 0 and lower >= 0 and foot >= 0:
				f._legs.append([upper, lower, foot, 0.0, Vector3.UP])
	for bone: String in ["spine", "chest"]:
		var i := skeleton.find_bone(bone)
		if i >= 0:
			f._back.append(i)
	for bone: String in ["neck", "head"]:
		var i := skeleton.find_bone(bone)
		if i >= 0:
			f._necks.append(i)
	for side in 2:
		for part: String in ["upper_arm", "lower_arm", "hand"]:
			var i := skeleton.find_bone(part + ["_r", "_l"][side])
			if i >= 0:
				f._arms[side].append(i)
	skeleton.add_child(f)
	f._loosen(skeleton)
	return f


## Cloth, hair and tails hang from springs on top of their clips, so they answer to every turn, stop and gust.
func _loosen(skeleton: Skeleton3D) -> void:
	var chains: Array[Array] = []
	for stem: String in LOOSE:
		var last := 0
		while skeleton.find_bone("%s_%d" % [stem, last + 1]) >= 0:
			last += 1
		if last > 1:
			chains.append(["%s_1" % stem, "%s_%d" % [stem, last], LOOSE[stem]])
		elif skeleton.find_bone(stem) >= 0:  # a lantern on its ring
			chains.append([stem, stem, LOOSE[stem]])
	if chains.is_empty():
		return
	loose = SpringBoneSimulator3D.new()
	loose.active = false
	skeleton.add_child(loose)
	loose.setting_count = chains.size()
	for i in chains.size():
		var feel: Array = chains[i][2]
		loose.set_root_bone_name(i, chains[i][0])
		loose.set_end_bone_name(i, chains[i][1])
		loose.set_extend_end_bone(i, true)
		loose.set_end_bone_length(i, 0.2 * size)
		loose.set_end_bone_direction(i, SkeletonModifier3D.BONE_DIRECTION_FROM_PARENT)
		loose.set_stiffness(i, feel[0])
		loose.set_drag(i, feel[1])
		loose.set_gravity(i, feel[2])


func _process(_delta: float) -> void:
	if loose == null or body == null:
		return
	var near := eye == Vector3.INF or eye.distance_to(body.global_position) < reach * maxf(size, 0.7)
	if near != loose.active:
		loose.active = near
		loose.reset()
	if near:
		var beat := 0.7 + 0.5 * sin(Time.get_ticks_msec() * 0.004 + body.global_position.x)
		loose.external_force = wind * 0.16 * beat


func _process_modification_with_delta(delta: float) -> void:
	var s := get_skeleton()
	if s == null or body == null:
		return
	for bone in bare:
		s.set_bone_pose_scale(bone, Vector3.ONE * 0.01)
	if absf(turned) + sunk > 0.002 and _hips >= 0 and _legs.size() == 2:
		_twist(s)
	_on = move_toward(_on, weight if grounded else 0.0, delta * 6.0)
	if _on > 0.01 and not _legs.is_empty():
		_plant(s, delta)
	if carriage.length_squared() > 0.00002:
		_carry(s)
	_follow(s, delta)
	for side in 2:
		_reach[side] = maxf(_reach[side] - delta, 0.0)
		_reached[side] = move_toward(_reached[side], 1.0 if _reach[side] > 0.0 else 0.0, delta * (9.0 if _reach[side] > 0.0 else 4.5))
		if _reached[side] > 0.01 and _arms[side].size() == 3:
			_over_shoulder(s, _arms[side], -1.0 if side == 0 else 1.0, smoothstep(0.0, 1.0, _reached[side]), _low[side])


## Hand `side` (0 right, 1 left) goes to the catch between the shoulders and is back after `seconds` and a little.
func reach_back(side: int, seconds: float, hip := false) -> void:
	_reach[side] = seconds + 0.1
	_low[side] = hip


## Elbow up and forward, hand behind the neck: the way anybody reaches for what is on their back. Or elbow back, hand on the hip.
func _over_shoulder(s: Skeleton3D, arm: Array, out: float, on: float, hip: bool) -> void:
	var a := s.get_bone_global_pose(arm[0])
	var b := s.get_bone_global_pose(arm[1])
	var c := s.get_bone_global_pose(arm[2])
	var upper := a.origin.distance_to(b.origin)
	var lower := b.origin.distance_to(c.origin)
	var there := a.origin + (Vector3(out * 0.35, -1.35, -0.25) if hip else Vector3(-out * 0.04, 0.55, -0.42)) * upper
	var round_ := Vector3(out * 0.5, 0.0, 0.2) if hip else Vector3(out * 0.5, 0.3, 0.9)
	var to := c.origin.lerp(there, on) + round_ * upper * 0.7 * sin(on * PI) - a.origin
	var length := clampf(to.length(), absf(upper - lower) + 0.01, (upper + lower) * 0.995)
	var dir := to.normalized()
	var pole := (b.origin - a.origin - dir * (b.origin - a.origin).dot(dir)).normalized().lerp((Vector3(out * 0.5, 0.0, -1.0) if hip else Vector3(out * 0.45, 0.75, 0.6)).normalized(), on)
	pole = (pole - dir * pole.dot(dir)).normalized()
	if pole == Vector3.ZERO:
		return
	var along := (upper * upper - lower * lower + length * length) / (2.0 * length)
	var elbow := a.origin + dir * along + pole * sqrt(maxf(upper * upper - along * along, 0.0))
	a.basis = Basis(Quaternion((b.origin - a.origin).normalized(), (elbow - a.origin).normalized())) * a.basis
	s.set_bone_global_pose(arm[0], a)
	var fore := s.get_bone_global_pose(arm[1])
	var old := s.get_bone_global_pose(arm[2]).origin - fore.origin
	fore.basis = Basis(Quaternion(old.normalized(), (a.origin + dir * length - fore.origin).normalized())) * fore.basis
	s.set_bone_global_pose(arm[1], fore)


func _plant(s: Skeleton3D, delta: float) -> void:
	var frame := s.global_transform
	var inverse := frame.affine_inverse()
	var floor_ := body.global_transform
	var space := body.get_world_3d().direct_space_state
	var scale_ := frame.basis.get_scale().y
	var ease_ := 1.0 - exp(-18.0 * delta)
	var lowest := 0.0
	var feet: Array[Vector3] = []
	for leg in _legs:
		feet.append(s.get_bone_global_pose(leg[2]).origin)
		var at := frame * s.get_bone_global_pose(leg[2]).origin
		var above: float = (at - floor_.origin).dot(floor_.basis.y.normalized())
		var query := PhysicsRayQueryParameters3D.create(at + Vector3.UP * (REACH * size + 0.3), at + Vector3.DOWN * (above + REACH * size), Config.LAYER_WORLD)
		var hit := space.intersect_ray(query)
		var want := 0.0
		if not hit.is_empty() and hit.normal.y > 0.5:
			want = clampf(hit.position.y + above - at.y, -REACH * size, REACH * size)
			leg[4] = (leg[4] as Vector3).lerp(hit.normal, ease_).normalized()
		leg[3] = lerpf(leg[3], want, ease_)
		lowest = minf(lowest, leg[3])
	# The body sinks until the lowest foot can stand; the others bend. On four legs each end does that by itself, and the back follows the slope.
	var tips := 0.0
	if _legs.size() == 4:
		lowest = minf(_legs[2][3], _legs[3][3])
		var apart := absf(feet[0].z + feet[1].z - feet[2].z - feet[3].z) * 0.5 * scale_
		tips = clampf(atan2(lowest - minf(_legs[0][3], _legs[1][3]), maxf(apart, 0.1)), -0.5, 0.5)
	_drop = lerpf(_drop, lowest, ease_)
	_pitch = lerpf(_pitch, tips, ease_)
	var up := inverse.basis * Vector3.UP * scale_
	up = up.normalized() / scale_
	if _hips >= 0:
		var pose := s.get_bone_global_pose(_hips)
		pose.origin += up * _drop * _on
		pose.basis = Basis(Vector3.RIGHT, _pitch * _on) * pose.basis
		s.set_bone_global_pose(_hips, pose)
		if absf(_pitch) > 0.01:
			# No leg longer than it is: whatever one still lacks, the whole body comes down.
			var lacks := 0.0
			for i in _legs.size():
				var from := s.get_bone_global_pose(_legs[i][0]).origin
				var knee := s.get_bone_global_pose(_legs[i][1]).origin
				var length := (from.distance_to(knee) + knee.distance_to(s.get_bone_global_pose(_legs[i][2]).origin)) * 0.995
				var to: Vector3 = feet[i] + up * _legs[i][3] * _on - from
				var down: float = -to.dot(up.normalized())
				lacks = maxf(lacks, down - sqrt(maxf(length * length - (to.length_squared() - down * down), 0.0)))
			pose.origin -= up.normalized() * lacks
			s.set_bone_global_pose(_hips, pose)
			if not _necks.is_empty():
				_turn(s, _necks[0], Vector2(_pitch * _on * -0.7, 0.0))
	for i in _legs.size():
		_bend(s, _legs[i], feet[i] + up * _legs[i][3] * _on - s.get_bone_global_pose(_legs[i][2]).origin)


## The hips work under a blow: what is above them keeps its direction and the ankles keep their place, so only the legs and the waist show it.
func _twist(s: Skeleton3D) -> void:
	var feet: Array[Transform3D] = []
	for leg in _legs:
		feet.append(s.get_bone_global_pose(leg[2]))
	var trunk := s.get_bone_global_pose(_back[0]).basis if not _back.is_empty() else Basis.IDENTITY
	var hips := s.get_bone_global_pose(_hips)
	hips.basis = Basis(Vector3.UP, turned) * hips.basis
	hips.origin.y -= sunk * size
	s.set_bone_global_pose(_hips, hips)
	if not _back.is_empty():
		var waist := s.get_bone_global_pose(_back[0])
		waist.basis = trunk
		s.set_bone_global_pose(_back[0], waist)
	for i in _legs.size():
		_bend(s, _legs[i], feet[i].origin - s.get_bone_global_pose(_legs[i][2]).origin)
		var foot := s.get_bone_global_pose(_legs[i][2])
		foot.basis = feet[i].basis
		s.set_bone_global_pose(_legs[i][2], foot)


## Two-bone solve: moves the ankle by `by`, keeps the plane the knee bends in and the way the foot points.
func _bend(s: Skeleton3D, leg: Array, by: Vector3) -> void:
	var a := s.get_bone_global_pose(leg[0])
	var b := s.get_bone_global_pose(leg[1])
	var c := s.get_bone_global_pose(leg[2])
	var foot_basis := c.basis
	if by.length_squared() < 0.000001:
		return
	var target := c.origin + by
	var thigh := a.origin.distance_to(b.origin)
	var shin := b.origin.distance_to(c.origin)
	var to := target - a.origin
	var length := clampf(to.length(), absf(thigh - shin) + 0.001, (thigh + shin) * 0.999)
	var dir := to.normalized()
	var straight := (c.origin - a.origin).normalized()
	var knee := (b.origin - a.origin) - straight * (b.origin - a.origin).dot(straight)
	if knee.length_squared() < 0.000001:
		return
	# Carry the bend direction along with the turn of the whole leg.
	var turn := Quaternion(straight, dir)
	var side := (turn * knee.normalized())
	side = (side - dir * side.dot(dir)).normalized()
	var along := (thigh * thigh - shin * shin + length * length) / (2.0 * length)
	var out := sqrt(maxf(thigh * thigh - along * along, 0.0))
	var new_knee := a.origin + dir * along + side * out
	a.basis = Basis(Quaternion((b.origin - a.origin).normalized(), (new_knee - a.origin).normalized())) * a.basis
	s.set_bone_global_pose(leg[0], a)
	var ankle := a.origin + dir * length
	var moved := s.get_bone_global_pose(leg[1])
	var old := s.get_bone_global_pose(leg[2]).origin - moved.origin
	moved.basis = Basis(Quaternion(old.normalized(), (ankle - moved.origin).normalized())) * moved.basis
	s.set_bone_global_pose(leg[1], moved)
	var foot := s.get_bone_global_pose(leg[2])
	var normal: Vector3 = (s.global_transform.basis.inverse() * (leg[4] as Vector3)).normalized()
	var lean := Quaternion(Vector3.UP, normal)
	foot.basis = Basis(Quaternion.IDENTITY.slerp(lean, 0.7 * _on)) * foot_basis
	s.set_bone_global_pose(leg[2], foot)


## The trunk leans from the waist up, and the head stays level: the eyes are on where one is going.
func _carry(s: Skeleton3D) -> void:
	for bone in _back:
		_turn(s, bone, carriage / _back.size())
	if not _necks.is_empty():
		_turn(s, _necks[0], carriage * -0.75)


func _turn(s: Skeleton3D, bone: int, by: Vector2) -> void:
	var pose := s.get_bone_global_pose(bone)
	pose.basis = Basis(Vector3.RIGHT, by.x) * Basis(Vector3.BACK, by.y) * pose.basis
	s.set_bone_global_pose(bone, pose)


func _follow(s: Skeleton3D, delta: float) -> void:
	if _necks.is_empty():
		return
	var want := Vector2.ZERO
	var on := 0.0
	if gaze != Vector3.INF:
		var head := s.get_bone_global_pose(_necks[-1]).origin
		var to := s.global_transform.affine_inverse() * gaze - head
		var yaw := atan2(to.x, to.z)
		if absf(yaw) < 2.1:
			on = 1.0
			want = Vector2(clampf(yaw, -1.25, 1.25), clampf(-atan2(to.y, Vector2(to.x, to.z).length()), -0.6, 0.6))
	_gaze_on = move_toward(_gaze_on, on, delta * 2.2)
	_look = _look.lerp(want, 1.0 - exp(-6.0 * delta))
	if _gaze_on < 0.01:
		return
	var part := smoothstep(0.0, 1.0, _gaze_on) / _necks.size()
	for bone in _necks:
		var pose := s.get_bone_global_pose(bone)
		pose.basis = Basis(Vector3.UP, _look.x * part) * Basis(Vector3.RIGHT, _look.y * part) * pose.basis
		s.set_bone_global_pose(bone, pose)
