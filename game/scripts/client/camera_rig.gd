class_name CameraRig
extends Node3D
## Shoulder camera. The view direction is immediate; only position, distance and field of view are eased.

const FOV := 54.0

var camera := Camera3D.new()
var contour := Contour.new()
var blade := false  # what is in the hand is swung, not aimed: the eye stays back, or the hero hides whoever they fight
var steady := false  # reduced motion: no roll, no field-of-view kicks
var shake := 1.0
var _pivot := Vector3.ZERO
var _distance := 3.15
var _side := Config.SHOULDER
var _fov := FOV
var _roll := 0.0
var _lift := 0.0
var _shake := 0.0
var past: Array[RID] = []:  # trees fold away between the eye and the hero, so they don't push the camera into the hero's neck
	set(value):
		past = value
		_probe.exclude = value
		_near.exclude = value
var _probe := Aim.probe()
var _aim := Aim.probe()  # with the trees in it: a shot starts where the server says it does
var _near := Aim.probe(0.14)
var _return := 0.0
var _conversation := Transform3D.IDENTITY
var _placed := false


func _init() -> void:
	add_child(camera)
	camera.add_child(contour)
	camera.near = 0.08
	camera.far = 2600.0
	camera.fov = FOV


func kick(amount: float) -> void:
	if not steady:
		_shake = minf(_shake + amount * shake, 0.6)


func snap() -> void:
	_placed = false
	_return = 0.0


func follow(delta: float, feet: Vector3, input: InputHub, m: PlayerMotor.MotorState) -> void:
	var aiming := input.aiming() and not m.sliding
	var pivot := feet + Vector3.UP * (Aim.pivot_height(m.mount) - (0.45 if m.sliding else 0.0))
	if not _placed or _pivot.distance_to(pivot) > 8.0:
		_pivot = pivot
		_placed = true
	# Sideways the pivot is locked to the player so aim stays honest; vertically it eases over steps and landings.
	_pivot = Vector3(pivot.x, lerpf(_pivot.y, pivot.y, 1.0 - exp(-(24.0 if m.flying or aiming else 15.0) * delta)), pivot.z)
	var speed := 0.0 if steady and m.flying else m.vel.length()
	var want := 3.15
	var fov := FOV
	var lift := 0.0
	var ridden: Dictionary = Beasts.ride(m.mount) if m.mount else {}
	if ridden.has("air"):
		want = 11.0 + clampf((speed - 14.0) * 0.12, 0.0, 2.4)
		fov += 9.0 * smoothstep(10.0, PlayerMotor.OWL_MAX, speed)
	elif m.mount:
		var tall := Beasts.up(m.mount)
		want = 3.06 + 0.6 * tall if aiming else 4.7 + tall + clampf((speed - 8.0) * 0.12, 0.0, 1.0)
		fov = 46.0 if aiming else FOV + clampf((speed - 8.0) * 1.3, 0.0, 10.0)
	elif m.flying:
		want = 7.0 + clampf((speed - 12.0) * 0.14, 0.0, 2.6)
		fov += 9.0 * smoothstep(6.0, PlayerMotor.FLY_MAX, speed)
		lift = 0.0 if aiming else 1.15  # look past the wing, not into it
	elif aiming and blade:
		want = 3.75
		lift = 0.22
	elif aiming:
		want = 2.35
		fov = 38.0 if input._buttons_now() & Config.B_AIM else 48.0
	elif m.windrun or m.dash > 0:
		want = 4.5
		fov += 9.0
	_lift = lerpf(_lift, lift, 1.0 - exp(-3.5 * delta))
	var side := -Config.SHOULDER if input.left_shoulder else Config.SHOULDER
	_side = lerpf(_side, side * (0.4 if m.flying else 1.0), 1.0 - exp(-10.0 * delta))
	if steady and (m.flying or not aiming or blade):
		fov = FOV
	_fov = lerpf(_fov, fov, 1.0 - exp(-7.0 * delta))
	var basis_ := Basis.from_euler(Vector3(input.pitch, input.yaw, 0))
	var shoulder := _pivot + basis_.x * _side + Vector3.UP * _lift
	var back := basis_.z
	var space := get_world_3d().direct_space_state
	var chest := feet + Vector3.UP
	shoulder = Aim.sweep(space, _aim if aiming else _probe, chest, shoulder)
	# Ease both ways, including folding the wings. Only an obstruction can shorten the arm instantly.
	var arm := lerpf(_distance, want, 1.0 - exp(-5.0 * delta))
	var eye := Aim.sweep(space, _probe, shoulder, shoulder + back * arm)
	# A clear shoulder and arm can still wrap around a corner. Shorten along the
	# view axis so the reticle stays on the firing line and extension stays eased.
	if Aim.sweep(space, _near, chest, eye) != eye:
		# The larger probe can already overlap a cliff at the starting point.
		var low := Aim.sweep(space, _near, chest, shoulder)
		var high := eye
		for i in 7:
			var mid := low.lerp(high, 0.5)
			if Aim.sweep(space, _near, chest, mid) == mid:
				low = mid
			else:
				high = mid
		eye = low
	_distance = shoulder.distance_to(eye)
	# The horizon tips with the wing, never with the thumb.
	var bank := atan(m.turn * Vector2(m.vel.x, m.vel.z).length() / PlayerMotor.GRAVITY)
	_roll = 0.0 if steady else lerpf(_roll, bank * 0.09 if m.flying else 0.0, 1.0 - exp(-4.5 * delta))
	_shake = 0.0 if steady else maxf(_shake - delta * 1.8, 0.0)
	var jitter := Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * _shake * _shake * 0.12
	var view := Transform3D(basis_ * Basis(Vector3.BACK, _roll), eye + basis_ * jitter)
	if _return > 0.0:
		_return = maxf(0.0, _return - delta * 3.0)
		view = view.interpolate_with(_conversation, smoothstep(0.0, 1.0, _return))
		view.origin = Aim.sweep(space, _probe, chest, view.origin)
	camera.global_transform = view
	camera.fov = _fov
	RenderingServer.global_shader_parameter_set("hero", Vector4(_pivot.x, _pivot.y, _pivot.z, 0.0))


## Slow drift for the title screen.
func orbit(delta: float, centre: Vector3, from: Vector3, time: float) -> void:
	var sway := Vector3(sin(time * 0.05) * 5.0, sin(time * 0.083) * 0.9, 0)
	camera.global_position = from + sway
	camera.look_at(centre + Vector3(sin(time * 0.037) * 8.0, 0, 0))
	camera.fov = 48.0
	snap()
	RenderingServer.global_shader_parameter_set("hero", Vector4(0, 0, 0, 1))


## Two people talking: from behind one shoulder, with the other's face where the light is.
func converse(delta: float, feet: Vector3, other: Vector3) -> void:
	var to := Vector3(other.x - feet.x, 0, other.z - feet.z)
	var way := to.normalized() if to.length() > 0.2 else Vector3.FORWARD
	var side := way.cross(Vector3.UP)
	var from := feet + Vector3.UP * 1.62 - way * 0.95 + side * 0.62
	var space := get_world_3d().direct_space_state
	var chest := feet + Vector3.UP
	from = Aim.sweep(space, _probe, chest, from)
	var goal := Transform3D(Basis.IDENTITY, from).looking_at(other + Vector3.UP * 1.06 + side * 0.12)
	_conversation = camera.global_transform.interpolate_with(goal, 1.0 - exp(-4.5 * delta))
	_conversation.origin = Aim.sweep(space, _probe, chest, _conversation.origin)
	camera.global_transform = _conversation
	_return = 1.0
	_fov = lerpf(_fov, 36.0, 1.0 - exp(-4.0 * delta))
	camera.fov = _fov
	_placed = false


func regard(from: Vector3, at: Vector3, fov: float) -> void:
	camera.global_position = from
	camera.look_at(at)
	camera.fov = fov
	snap()
	RenderingServer.global_shader_parameter_set("hero", Vector4(0, 0, 0, 1))
