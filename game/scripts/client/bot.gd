class_name Bot
extends RefCounted
## Drives a player for soak tests and captures: tours the landmarks on foot and by air, using every ability.

var points: Array[Vector3] = []
var at := Vector3.ZERO
var flying := false
var grounded := true
var _index := 0
var _clock := 0.0
var _stuck := 0.0
var _last := Vector3.ZERO
var _beat := 0.0


func drive(input: InputHub, delta: float) -> void:
	if points.is_empty():
		return
	_clock += delta
	_beat -= delta
	var goal := points[_index % points.size()]
	var to := goal - at
	var flat := Vector2(to.x, to.z)
	if flat.length() < 9.0:
		_index += 1
		return
	input.yaw = rotate_toward(input.yaw, atan2(-to.x, -to.z), 1.6 * delta)
	input.move = Vector2(0, -1)
	var airborne_leg := _index % 2 == 1
	var want_pitch := -0.08
	if flying:
		want_pitch = clampf((goal.y + 14.0 - at.y) * 0.03, -0.5, 0.35) if flat.length() > 40.0 else -0.45
	input.pitch = move_toward(input.pitch, want_pitch, 0.8 * delta)
	if at.distance_to(_last) < 0.6 * delta:
		_stuck += delta
	else:
		_stuck = maxf(_stuck - delta * 2.0, 0.0)
	_last = at
	if _beat <= 0.0:
		_beat = 0.35
		if _stuck > 0.5:
			input.press(Config.B_JUMP)
			input.yaw += 0.8
		elif airborne_leg and (not flying or at.y < goal.y + 9.0) and flat.length() > 30.0:
			input.press(Config.B_JUMP)
		elif fmod(_clock, 7.0) < 0.35:
			input.press(Config.B_DASH)
		elif fmod(_clock, 11.0) < 0.35:
			input.press(Config.B_SLIDE)
		elif fmod(_clock, 5.0) < 0.7:
			input.press(Config.B_FIRE)
