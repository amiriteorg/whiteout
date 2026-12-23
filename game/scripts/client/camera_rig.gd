class_name CameraRig
extends Node3D
## Shoulder camera. The view direction is immediate; only position, distance and field of view are eased.

const FOV := 54.0

var camera := Camera3D.new()
var steady := false  # reduced motion: no roll, no field-of-view kicks
var shake := 1.0
var _pivot := Vector3.ZERO
var _distance := 3.15
var _side := Config.SHOULDER
var _fov := FOV
var _roll := 0.0
var _lift := 0.0
var _shake := 0.0
var _probe := SphereShape3D.new()
var _placed := false


func _init() -> void:
	add_child(camera)
	camera.near = 0.08
	camera.far = 2600.0
	camera.fov = FOV
	_probe.radius = 0.2


func kick(amount: float) -> void:
	if not steady:
		_shake = minf(_shake + amount * shake, 0.6)


func snap() -> void:
	_placed = false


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
	if m.mount == PlayerMotor.OWL:
		want = 11.0 + clampf((speed - 14.0) * 0.12, 0.0, 2.4)
		fov += 9.0 * smoothstep(10.0, PlayerMotor.OWL_MAX, speed)
	elif m.mount == PlayerMotor.ELK:
		want = 4.2 if aiming else 6.6 + clampf((speed - 8.0) * 0.12, 0.0, 1.0)
		fov = 46.0 if aiming else FOV + clampf((speed - 8.0) * 1.3, 0.0, 10.0)
	elif m.flying:
		want = 7.0 + clampf((speed - 12.0) * 0.14, 0.0, 2.6)
		fov += 9.0 * smoothstep(6.0, PlayerMotor.FLY_MAX, speed)
		lift = 0.0 if aiming else 1.15  # look past the wing, not into it
	elif aiming:
		want = 2.35
		fov = 38.0 if input._buttons_now() & Config.B_AIM else 48.0
	elif m.windrun or m.dash > 0:
		want = 4.5
		fov += 9.0
	_lift = lerpf(_lift, lift, 1.0 - exp(-3.5 * delta))
	var side := -Config.SHOULDER if input.left_shoulder else Config.SHOULDER
	_side = lerpf(_side, side * (0.4 if m.flying else 1.0), 1.0 - exp(-10.0 * delta))
	if steady and (m.flying or not aiming):
		fov = FOV
	_fov = lerpf(_fov, fov, 1.0 - exp(-7.0 * delta))
	var basis_ := Basis.from_euler(Vector3(input.pitch, input.yaw, 0))
	var shoulder := _pivot + basis_.x * _side + Vector3.UP * _lift
	var back := basis_.z
	var space := get_world_3d().direct_space_state
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = _probe
	query.collision_mask = Config.LAYER_WORLD
	query.transform.origin = _pivot
	query.motion = shoulder - _pivot
	var clear: float = space.cast_motion(query)[0]
	shoulder = _pivot + (shoulder - _pivot) * clear
	query.transform.origin = shoulder
	# Ease both ways, including folding the wings. Only an obstruction can shorten the arm instantly.
	var arm := lerpf(_distance, want, 1.0 - exp(-5.0 * delta))
	query.motion = back * arm
	_distance = space.cast_motion(query)[0] * arm
	# The horizon tips with the wing, never with the thumb.
	var bank := atan(m.turn * Vector2(m.vel.x, m.vel.z).length() / PlayerMotor.GRAVITY)
	_roll = 0.0 if steady else lerpf(_roll, bank * 0.09 if m.flying else 0.0, 1.0 - exp(-4.5 * delta))
	_shake = 0.0 if steady else maxf(_shake - delta * 1.8, 0.0)
	var jitter := Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * _shake * _shake * 0.12
	camera.global_transform = Transform3D(basis_ * Basis(Vector3.BACK, _roll), shoulder + back * _distance + basis_ * jitter)
	camera.fov = _fov
	RenderingServer.global_shader_parameter_set("hero", Vector4(_pivot.x, _pivot.y, _pivot.z, 0.0))


## Slow drift for the title screen.
func orbit(delta: float, centre: Vector3, from: Vector3, time: float) -> void:
	var sway := Vector3(sin(time * 0.05) * 5.0, sin(time * 0.083) * 0.9, 0)
	camera.global_position = from + sway
	camera.look_at(centre + Vector3(sin(time * 0.037) * 8.0, 0, 0))
	camera.fov = 48.0
	_placed = false
	RenderingServer.global_shader_parameter_set("hero", Vector4(0, 0, 0, 1))


## Two people talking: from behind one shoulder, with the other's face where the light is.
func converse(delta: float, feet: Vector3, other: Vector3) -> void:
	var to := Vector3(other.x - feet.x, 0, other.z - feet.z)
	var way := to.normalized() if to.length() > 0.2 else Vector3.FORWARD
	var side := way.cross(Vector3.UP)
	var from := feet + Vector3.UP * 1.62 - way * 0.95 + side * 0.62
	var query := PhysicsRayQueryParameters3D.create(feet + Vector3.UP * 1.5, from, Config.LAYER_WORLD)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if not hit.is_empty():
		from = hit.position.lerp(feet + Vector3.UP * 1.5, 0.15)
	var goal := Transform3D(Basis.IDENTITY, from).looking_at(other + Vector3.UP * 1.06 + side * 0.12)  # the words take the lower half, so the face goes above them
	camera.global_transform = camera.global_transform.interpolate_with(goal, 1.0 - exp(-4.5 * delta))
	_fov = lerpf(_fov, 36.0, 1.0 - exp(-4.0 * delta))
	camera.fov = _fov
	_placed = false


func regard(from: Vector3, at: Vector3, fov: float) -> void:
	camera.global_position = from
	camera.look_at(at)
	camera.fov = fov
	_placed = false
	RenderingServer.global_shader_parameter_set("hero", Vector4(0, 0, 0, 1))
