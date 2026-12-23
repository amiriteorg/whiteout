class_name Listener
extends Hostile
## The First: what the Still Ones learned it from. It has stood on the lake with its ear to a stone for longer than there have been names.
##
## It is blind. It goes to whatever is loudest and strikes there; whoever is quiet can stand beside it. The encounter round it (`First`)
## tells it what it hears, how many threads hold it and which stone it may break; this decides how it walks and strikes.
##
## Every blow announces itself for at least 0.9 s and lands where the noise was, not where somebody has gone since.

const TALL := 5.0
const GIRTH := 1.0
const STAND_UP := 4.0
const SWEEP := 1.8  # of which the stone comes round at 1.1
const SWEEP_LEFT := 0.7
const SWEEP_REACH := 4.6
const RING := 2.0
const RING_LEFT := 0.7
const CALL_TIME := 2.4
const CALL_LEFT := 1.5
const CAST := 1.4
const CAST_LEFT := 0.5
const LEAN := 5.0  # seconds at a stone until its thread gives
const KNEELS := 2.5
const PATIENCE := 45.0  # seconds without a sound and without a thread, and it goes back to its stone
const PACE := 2.1
const FORGETS := 5.0  # loudness a second
const REST := [3.4, 2.6, 1.9, 1.9]  # seconds between blows, by how many threads hold it
const TOUGH := 0.34  # what gets through while it stands
const LEAST := 0.4  # and it can't be brought under this while it stands

var bound := 0
var thread_at := Vector3.INF  # the stone that has held it longest
var gave := false  # it has just pulled that thread out
var bored := false  # it has just gone back to listening
var heard := Vector3.INF
var loud := 0.0
var _idle := 0.0
var _calls := false


static func rise(new_id: int, at: Vector3, facing: float) -> Listener:
	var h := Listener.new()
	h.id = new_id
	h.kind = "first"
	h.spec = SPECS.first
	h.full = h.spec.hp
	h.hp = h.full
	h.home = at
	h.home_yaw = facing
	h.yaw = facing
	h.position = at
	h._rng.seed = new_id * 7919
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = GIRTH
	capsule.height = TALL
	shape.shape = capsule
	shape.position.y = TALL * 0.5
	h.add_child(shape)
	h.collision_layer = Config.LAYER_NPCS
	h.collision_mask = Config.LAYER_WORLD | Config.LAYER_NPCS
	h.floor_max_angle = PlayerMotor.FLOOR_ANGLE
	h.floor_snap_length = 0.5
	return h


func up() -> bool:
	return not state in [State.STILL, State.DOWN, State.KNEEL, State.HUSHED]


func attacking() -> bool:
	return state in [State.WINDUP, State.SLAM, State.FAN]


## Only the encounter wakes it.
func wake() -> void:
	pass


func hear(_at: Vector3) -> void:
	pass


func stand_up() -> void:
	awake = true
	_idle = 0.0
	loud = 0.0
	heard = Vector3.INF
	throw_cooldown = 1.5
	_enter(State.WAKE, STAND_UP)


func lie_down() -> void:
	awake = false
	bound = 0
	thread_at = Vector3.INF
	hp = full
	global_position = home
	yaw = home_yaw
	history.clear()
	_enter(State.STILL)


func kneel() -> void:
	hp = maxi(hp, roundi(full * 0.6))
	_enter(State.KNEEL, KNEELS)


## The next thread has caught: it answers, and others come.
func call_out() -> void:
	_calls = true


## The loudest thing it has heard lately, near things louder than far ones.
func mind(at: Vector3, amount: float) -> void:
	if not up():
		return
	var weight := amount / (1.0 + at.distance_to(global_position) / 35.0)
	if weight > loud or heard != Vector3.INF and heard.distance_to(at) < 3.0:
		loud = maxf(weight, loud)
		heard = at


func tick(targets: Dictionary, now: int, out: Array[Array]) -> void:
	_now = now
	timer = maxf(timer - Config.DT, 0.0)
	var pace := 0.6 if chill > 0 else 1.0
	chill = maxi(chill - 1, 0)
	throw_cooldown = maxf(throw_cooldown - Config.DT * pace, 0.0)
	_steady = maxf(_steady - Config.DT, 0.0)
	_poise = maxf(_poise - 30.0 * Config.DT, 0.0)
	loud = maxf(loud - FORGETS * Config.DT, 0.0)
	if loud == 0.0:
		heard = Vector3.INF
	var walk := Vector3.ZERO
	match state:
		State.WAKE, State.STAGGER, State.RECOVER:
			if timer == 0.0:
				_enter(State.AWAKE)
		State.AWAKE:
			walk = _listen_and_go()
		State.SEARCH:  # leaning on a thread
			if loud > 9.0:
				_enter(State.AWAKE)  # somebody drew it off in time
			elif thread_at == Vector3.INF:
				_enter(State.AWAKE)
			elif timer == 0.0:
				gave = true
				_enter(State.RECOVER, 0.8)
		State.WINDUP:
			if heard != Vector3.INF and timer > SWEEP - 0.6:
				_face(heard - global_position, 3.0)
			if _passed(SWEEP_LEFT):
				for pid: int in targets:
					var to := _flat(targets[pid] - global_position)
					if to.length() < SWEEP_REACH and absf(targets[pid].y - global_position.y) < 2.4 \
							and (to.length() < 1.4 or to.normalized().dot(_ahead()) > -0.1) and _sees(targets[pid]):
						out.append(["strike", pid, roundi(spec.damage * might), to.normalized() * 11.0 + Vector3.UP * 4.0])
			if timer == 0.0:
				_rest()
		State.SLAM:
			if _passed(RING_LEFT):
				out.append(["ring", global_position + _ahead() * 1.4])
			if timer == 0.0:
				_rest()
		State.FAN:
			if heard != Vector3.INF and timer > CAST_LEFT + 0.25:
				_face(heard - global_position, 4.0)
			if _passed(CAST_LEFT) and heard != Vector3.INF:
				_drift = Vector3.ZERO  # it throws at a sound: somebody who keeps moving is missed
				for k: float in ([-0.16, 0.0, 0.16] if bound < 2 else [-0.3, -0.15, 0.0, 0.15, 0.3]):
					_cast_lance(heard, k, 0.6, out)
			if timer == 0.0:
				_rest()
		State.HORN:
			if _passed(CALL_LEFT):
				out.append(["horn", global_position])
			if timer == 0.0:
				_rest()
	walk *= pace
	velocity.x = move_toward(velocity.x, walk.x, 9.0 * Config.DT)
	velocity.z = move_toward(velocity.z, walk.z, 9.0 * Config.DT)
	velocity.y = maxf(velocity.y - PlayerMotor.GRAVITY * Config.DT, -30.0)
	if state != State.STILL:
		move_and_slide()
	if global_position.y < -20.0:
		global_position = home
	history.append(global_position)
	if history.size() > Config.MAX_REWIND_TICKS + 1:
		history.pop_front()


func _listen_and_go() -> Vector3:
	if _calls:
		_calls = false
		_enter(State.HORN, CALL_TIME)
		return Vector3.ZERO
	if heard != Vector3.INF:
		_idle = 0.0
		var to := _flat(heard - global_position)
		_face(to, 1.8)
		if throw_cooldown == 0.0 and to.normalized().dot(_ahead()) > 0.6:
			if to.length() < SWEEP_REACH - 0.6:
				_enter(State.WINDUP, SWEEP)
				return Vector3.ZERO
			if to.length() < 10.0 and _rng.randf() < 0.55:
				_enter(State.SLAM, RING)
				return Vector3.ZERO
			if to.length() > 9.0 and bound > 0 and _sees(heard):
				_enter(State.FAN, CAST)
				return Vector3.ZERO
			throw_cooldown = 0.5
		return _go(heard, _speed()) if to.length() > 2.6 else Vector3.ZERO
	if thread_at != Vector3.INF:
		_idle = 0.0
		var to := _flat(thread_at - global_position)
		_face(to, 1.8)
		if to.length() < 3.6:
			_enter(State.SEARCH, LEAN)
			return Vector3.ZERO
		return _go(thread_at, _speed())
	_idle += Config.DT
	if _idle > PATIENCE:
		var back := _flat(home - global_position)
		_face(back, 1.8)
		if back.length() < 0.8:
			bored = true
			return Vector3.ZERO
		return _go(home, _speed())
	return Vector3.ZERO


func _speed() -> float:
	return PACE + 0.35 * bound


func _rest() -> void:
	throw_cooldown = REST[clampi(bound, 0, REST.size() - 1)]
	_enter(State.AWAKE)


## While it stands hardly anything gets through, and it can't be brought down. On its knees it can.
func damage(amount: int, by: int, _push := Vector3.ZERO, poise := 0.0) -> bool:
	if by < 0 or state in [State.STILL, State.DOWN, State.HUSHED]:
		return false
	if state == State.KNEEL:
		hp = maxi(hp - amount, 0)
		if hp == 0:
			_enter(State.DOWN, INF)
			return true
		return false
	hp = maxi(hp - ceili(amount * TOUGH), mini(roundi(full * LEAST), hp))
	if _steady == 0.0 and state != State.WAKE:
		_poise += poise
		if _poise >= spec.poise:
			_poise = 0.0
			_steady = 7.0
			_enter(State.STAGGER, 1.0)
	return false
