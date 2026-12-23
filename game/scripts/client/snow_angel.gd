class_name SnowAngel
extends SkeletonModifier3D
## Somebody on their back in the snow, arms and legs going. Only what is seen: that they lie there is the motor's business (MotorState.angel).

const SWEEP := 0.95  # seconds for arms to go up, or down again
const ARMS := Vector2(0.42, 2.10)  # radians from the side of the body: down, and as far up as they go
const HIGH := 0.15  # metres the hips are over the snow
const LEGS := Vector2(0.06, 0.50)

var on := 0.0  # 0 to 1, how much of this there is in the pose
var age := 0.0
var most := 0.0  # 0 to 1, the furthest they have swept: how much of the angel there is
var _limbs := []  # [upper, lower, end, side, is an arm]
var _hips := -1
var _back: Array[int] = []  # what bends between the hips and the head
var _neck := -1
var _left := -1
var _right := -1


static func upon(skeleton: Skeleton3D) -> SnowAngel:
	var it := SnowAngel.new()
	it._hips = skeleton.find_bone("hips")
	it._neck = skeleton.find_bone("neck")
	it._left = skeleton.find_bone("upper_arm_l")
	it._right = skeleton.find_bone("upper_arm_r")
	for bone: String in ["spine", "chest", "neck", "head"]:
		it._back.append(skeleton.find_bone(bone))
	for side: Array in [["l", -1.0], ["r", 1.0]]:
		it._limbs.append([skeleton.find_bone("upper_arm_" + side[0]), skeleton.find_bone("lower_arm_" + side[0]), skeleton.find_bone("hand_" + side[0]), side[1], true])
		it._limbs.append([skeleton.find_bone("upper_leg_" + side[0]), skeleton.find_bone("lower_leg_" + side[0]), skeleton.find_bone("foot_" + side[0]), side[1], false])
	skeleton.add_child(it)
	return it


func advance(delta: float, lies: bool) -> void:
	on = move_toward(on, float(lies), delta * 3.5)
	active = on > 0.0
	if not lies:
		if on == 0.0:
			age = 0.0
			most = 0.0
		return
	age += delta
	most = maxf(most, _swept())


## 0 with the arms down, 1 with them up.
func _swept() -> float:
	return 0.5 - 0.5 * cos(maxf(age - 0.45, 0.0) / SWEEP * PI)


func _process_modification() -> void:
	var s := get_skeleton()
	# The clip lies on its face. On the back is the whole body turned over: head where it was, face to the sky, nothing bent.
	var hips := s.get_bone_global_pose(_hips)
	var ahead := s.get_bone_global_pose(_neck).origin - hips.origin
	ahead = Vector3(ahead.x, 0, ahead.z).normalized() if Vector2(ahead.x, ahead.z).length() > 0.05 else Vector3.BACK
	var flat := Basis(ahead.cross(Vector3.UP), ahead, Vector3.UP) * s.get_bone_global_rest(_hips).basis.orthonormalized()
	hips.basis = Basis(hips.basis.get_rotation_quaternion().slerp(flat.get_rotation_quaternion(), on)).scaled(hips.basis.get_scale())
	hips.origin.y = lerpf(hips.origin.y, HIGH, on)
	s.set_bone_global_pose(_hips, hips)
	for bone: int in _back:
		s.set_bone_pose_rotation(bone, s.get_bone_pose_rotation(bone).slerp(s.get_bone_rest(bone).basis.get_rotation_quaternion(), on))
	var up := (s.get_bone_global_pose(_neck).origin - s.get_bone_global_pose(_hips).origin).normalized()
	var right := s.get_bone_global_pose(_right).origin - s.get_bone_global_pose(_left).origin
	right = (right - up * right.dot(up)).normalized()
	var k := _swept()
	for limb: Array in _limbs:
		var span: Vector2 = ARMS if limb[4] else LEGS
		var a := lerpf(span.x, span.y, k)
		var way: Vector3 = right * limb[3] * sin(a) - up * cos(a)
		for i in 2:
			var bone: int = limb[i]
			var now := s.get_bone_global_pose(bone)
			var goes := (s.get_bone_global_pose(limb[i + 1]).origin - now.origin).normalized()
			now.basis = Basis(Quaternion.IDENTITY.slerp(Quaternion(goes, way), on)) * now.basis
			s.set_bone_global_pose(bone, now)
