class_name Drifter
extends Hostile
## What the wind has left of a Still One. It comes with the dark, out of the air, and it wants light: whoever carries a burning lantern under
## the open sky. It circles them, cries out, and falls on them; whoever it reaches loses their light and is thrown away from their friends.
##
## Put the lantern out and it can't find you. Stand under a roof or by a hearth, or let somebody else be the bright one while the others aim.

const RING := 9.0  # how far out it circles
const OVER := 6.0  # and how far up
const CIRCLES := 7.0  # metres a second
const DIVES := 17.0
const CRY := 1.0  # it hangs still and cries before it falls; that long to put the light out or step aside
const FALLS := 1.6  # at most
const GRABS := 1.5  # this near and it has them
const LIFT := 13.0
const THROW := 9.0
const BRIGHT := 1.4  # how well seen somebody is with a lantern lit (Hostile.shows)
const LOOKS := 7.0  # seconds it hangs about where the light went out
const RESTS := 26.0  # seconds between one visit and the next
const GONE := 55.0  # and after it has been brought down

static var dark := false  # the room says when
static var roofed := {}  # player id -> under a roof, by a hearth or at the lodge

var place := 0  # the first comes to anybody, the second and third only to a larger party
var allowed := true
var _vel := Vector3.ZERO
var _goal := Vector3.ZERO
var _turn := 1.0
var _angle := 0.0
var _cooldown := 5.0
var _lost := 0.0
var _friends := {}


static func gather(new_id: int, which: int) -> Drifter:
	var h := Drifter.new()
	h.id = new_id
	h.kind = "drifter"
	h.spec = SPECS.drifter
	h.full = h.spec.hp
	h.hp = h.full
	h.place = which
	h._rng.seed = new_id * 7919
	h.collision_layer = 0  # nothing walks into it, and it goes through trees
	h.collision_mask = 0
	h.timer = 14.0 + 9.0 * which
	return h


func attacking() -> bool:
	return state in [State.CROUCH, State.LEAP]


func wake() -> void:
	pass


func hear(_at: Vector3) -> void:
	pass


## True for somebody it could find.
func _bright(pid: int) -> bool:
	return float(shows.get(pid, 0.0)) >= BRIGHT and not roofed.get(pid, false)


func tick(targets: Dictionary, now: int, out: Array[Array]) -> void:
	_now = now
	timer = maxf(timer - Config.DT, 0.0)
	_cooldown = maxf(_cooldown - Config.DT * (0.5 if chill > 0 else 1.0), 0.0)
	_steady = maxf(_steady - Config.DT, 0.0)
	chill = maxi(chill - 1, 0)
	_friends = targets
	var target: Variant = targets.get(target_id)
	if target != null:
		if _was != Vector3.INF:
			_drift = _drift.lerp(((target - _was) / Config.DT).limit_length(24.0), 0.12)
		_was = target
	else:
		_was = Vector3.INF
	var want := Vector3.ZERO
	match state:
		State.STILL:
			if timer == 0.0 and allowed and dark:
				_come(targets)
			return
		State.DOWN:
			if timer == 0.0:
				hp = full
				_enter(State.STILL, 1.0)
			return
		State.WAKE:
			if target != null:
				_face(target - global_position, 4.0)
			if timer == 0.0:
				_enter(State.STALK)
		State.STALK:
			if target == null or not _bright(target_id) or not dark:
				_lost += Config.DT
				if _lost > 0.8 or target == null:
					last_known = target if target != null else global_position
					_enter(State.SEARCH, LOOKS)
			else:
				_lost = 0.0
				_angle += _turn * CIRCLES / RING * Config.DT
				var at: Vector3 = target + Vector3(sin(_angle) * RING, OVER + sin(now * 0.04 + id) * 0.8, cos(_angle) * RING)
				want = (at - global_position) * 2.2
				want = want.limit_length(CIRCLES * 1.7)
				_face(want, 5.0)
				if _cooldown == 0.0 and global_position.distance_to(at) < 5.0 and int(pressing.get(target_id, 0)) < PACK:
					_enter(State.CROUCH, CRY)
		State.CROUCH:
			if target == null or not _bright(target_id):
				last_known = global_position + Vector3.DOWN * OVER
				_enter(State.SEARCH, LOOKS)  # the light went out in time
			else:
				_face(target - global_position, 7.0)
				want = Vector3.UP * 0.8
				if timer == 0.0:
					_goal = target + Vector3.UP * 0.2 + _drift * 0.45
					_enter(State.LEAP, FALLS)
		State.LEAP:
			var to := _goal - global_position
			want = to.normalized() * DIVES
			_vel = _vel.lerp(want, 0.2)
			_face(to, 9.0)
			for pid: int in targets:
				if global_position.distance_to(targets[pid] + Vector3.UP * 0.2) < GRABS:
					out.append(["snatch", pid, _away(pid, targets) * THROW + Vector3.UP * LIFT])
					_enter(State.STRIKE, 0.5)
					break
			if state == State.LEAP and (timer == 0.0 or to.length() < 0.7):
				_enter(State.RECOVER, 2.4)
		State.STRIKE:
			want = Vector3.UP * 8.0
			if timer == 0.0:
				_enter(State.RECOVER, 2.4)
		State.RECOVER:
			want = _ahead() * 4.0 + Vector3.UP * 5.0
			if timer == 0.0:
				_cooldown = _rng.randf_range(5.0, 8.0)
				_turn = -_turn
				_enter(State.STALK)
		State.STAGGER:
			want = Vector3.UP * 2.0
			if timer == 0.0:
				_enter(State.RECOVER, 1.6)
		State.SEARCH:
			want = (last_known + Vector3(sin(now * 0.02) * 4.0, OVER * 0.7, cos(now * 0.017) * 4.0) - global_position).limit_length(4.0)
			_face(want, 2.0)
			var seen := _nearest_light(targets, 30.0)
			if seen >= 0 and dark and timer < LOOKS - 1.5:
				target_id = seen
				_lost = 0.0
				_enter(State.STALK)
			elif timer == 0.0:
				target_id = -1
				_enter(State.STILL, RESTS + _rng.randf_range(0.0, 12.0))
	_vel = _vel.lerp(want, 0.09)
	global_position += _vel * Config.DT
	history.append(global_position)
	if history.size() > Config.MAX_REWIND_TICKS + 1:
		history.pop_front()


## Out of the dark, high up and behind them.
func _come(targets: Dictionary) -> void:
	timer = 2.0
	var pid := _nearest_light(targets, INF)
	if pid < 0:
		return
	target_id = pid
	var back := Vector3(sin(views.get(pid, 0.0)), 0, cos(views.get(pid, 0.0))).rotated(Vector3.UP, _rng.randf_range(-0.8, 0.8))
	global_position = targets[pid] + back * 15.0 + Vector3.UP * (OVER + 3.0)
	history.clear()
	_angle = atan2(back.x, back.z)
	_vel = Vector3.ZERO
	_cooldown = 3.5
	_lost = 0.0
	yaw = atan2(-back.x, -back.z)
	_enter(State.WAKE, 1.2)


func _nearest_light(targets: Dictionary, reach: float) -> int:
	var best := -1
	for pid: int in targets:
		if pid < 100 and _bright(pid):
			var d := global_position.distance_to(targets[pid])
			if reach == INF:
				d = float(int(hunting.get(pid, []).size()) * 1000) + _rng.randf() * 100.0  # each to a light of its own
			if d < reach:
				reach = d
				best = pid
	return best


## Away from whoever is nearest to them, so that it takes a moment to be together again.
func _away(pid: int, targets: Dictionary) -> Vector3:
	var best := INF
	var dir := _flat(_vel).normalized()
	for other: int in targets:
		var to := _flat(targets[pid] - targets[other])
		if other != pid and to.length() > 0.3 and to.length() < minf(best, 40.0):
			best = to.length()
			dir = to.normalized()
	return dir


func damage(amount: int, by: int, push := Vector3.ZERO, poise := 0.0) -> bool:
	if state in [State.DOWN, State.STILL]:
		return false
	hp = maxi(hp - amount, 0)
	if hp == 0:
		target_id = -1
		_enter(State.DOWN, GONE)
		return true
	_vel += push * 0.5
	if by >= 0 and _steady == 0.0 and poise >= spec.poise:
		_steady = 2.0
		_enter(State.STAGGER, 0.6)
	return false
