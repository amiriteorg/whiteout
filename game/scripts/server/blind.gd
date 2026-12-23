class_name Blind
## The same thing that hunts whoever is alone (Caller), when it comes for no reason at all. Everybody sees it. It has no eyes: it goes by
## what it hears, so whoever stands still is safe even with its face a hand's breadth from theirs, and whoever runs is not.
##
## Now and then it only stands among the trees and is gone once somebody has looked at it. Otherwise it creeps about between them on its
## hands, stops, listens. A run or a shot turns its head; it gives them a moment, and then it is where the sound was.
##
## What sends it away: a clear bell, thunder, a hearth, the lodge's flames, or keeping quiet until it loses patience.

enum { AWAY, CREEPS = 4, LISTENS, RUSHES, STANDS }  # Caller has 1 to 3; both share one body on the clients

const FIRST := 90 * Config.TICK_RATE
const FIRST_MORE := 70 * Config.TICK_RATE
const REST := 80 * Config.TICK_RATE
const REST_MORE := 110 * Config.TICK_RATE
const GLIMPSES := 0.4  # how many of its visits are only that
const LOOKED := 45
const GLIMPSE := 10 * Config.TICK_RATE
const STAYS := 48 * Config.TICK_RATE
const STAYS_MORE := 20 * Config.TICK_RATE
const CREEP := 2.1
const RUSH := 8.0
const RUSH_LONG := 5 * Config.TICK_RATE
const TELL := 52  # ticks from its hearing somebody to its moving
const STILL := 0.7  # metres a second below which there is nothing to hear
const REACH := 3.0  # of its hands, at somebody who makes a noise
const SHORT := 1.7  # it stops this far from whoever keeps quiet
const HEIGHT := 3.2
const BLOW := 30
const BLOWS := 2  # and it has had enough
const DEAF := 3 * Config.TICK_RATE  # after a blow, so that they can get away
const SHOT := 85.0  # metres at which it hears one
const REFUGE := 30.0

var room: Room
var state := AWAY
var pos := Vector3.ZERO
var yaw := 0.0
var prey := -1  # whom it creeps about, not whom it knows of
var mark := Vector3.INF  # where it goes
var blows := 0
var _until := 0  # when the visit ends, or the next begins
var _turn := 0  # when it does something else
var _tell := 0
var _deaf := 0
var _seen := 0
var _heard_to := 0
var _ear := {}  # seat id -> how sure it is of them, 0..1
var _path := PackedVector3Array()
var _path_at := -1000
var _stuck := 0
var _rng := RandomNumberGenerator.new()


func _init(in_room: Room) -> void:
	room = in_room


func reset() -> void:
	_rng.seed = hash([room.rng.seed, "blind"])
	state = AWAY
	prey = -1
	_until = room.tick + FIRST + _rng.randi() % FIRST_MORE


func step() -> void:
	if state == AWAY:
		if room.tick >= _until and room.tick % 30 == 0 and _may():
			_begin()
		return
	if not _may():
		leave("")
	elif room.spells.warms(pos) or _by_the_lodge(pos):
		leave("driven")
	elif state == STANDS:
		_stand()
	elif room.tick >= _until and state != RUSHES:
		leave("lost")
	else:
		_hunt()


func _may() -> bool:
	return room.caller.state == Caller.AWAY and room.caller.ring.is_empty() and room.caller._may()


func _by_the_lodge(at: Vector3) -> bool:
	return at.distance_to(room.world.landmarks.get("refuge", Vector3.INF)) < REFUGE


func _fit(seat: Room.Seat) -> bool:
	return room.caller._fit(seat) and room.tick >= maxi(seat.watching_until, seat.grace_until)


func _begin() -> void:
	var about := room.seats.filter(func(s: Room.Seat) -> bool:
		return _fit(s) and s.motor.grounded and room.caller._quiet(s) and not _by_the_lodge(s.motor.pos))
	if about.is_empty():
		return
	var seat: Room.Seat = about[_rng.randi() % about.size()]
	var only_seen := _rng.randf() < GLIMPSES
	come(seat, only_seen)


## Puts it near somebody: before their eyes if it is only to be seen, otherwise behind them.
func come(seat: Room.Seat, only_seen: bool) -> bool:
	var at := room.caller.somewhere(seat, _rng.randf_range(20.0, 32.0), [0.3, -0.3, 0.6, -0.6, 0.1, 1.0, -1.0] if only_seen else [2.8, -2.8, 2.2, -2.2, 1.6, -1.6, 1.0, -1.0])
	if at == Vector3.INF or _by_the_lodge(at):
		return false
	pos = at
	prey = seat.id
	_look(seat.motor.pos)
	blows = 0
	_seen = 0
	_deaf = 0
	_tell = 0
	_stuck = 0
	_ear.clear()
	_heard_to = room.tick
	if only_seen:
		state = STANDS
		_until = room.tick + GLIMPSE
	else:
		_until = room.tick + STAYS + _rng.randi() % STAYS_MORE
		_listen(2.0)
		room.events.append(["stirs", Room._r(pos.x), Room._r(pos.y), Room._r(pos.z)])
	return true


func leave(how: String) -> void:
	if state != AWAY and how != "":
		room.events.append(["goes", Room._r(pos.x), Room._r(pos.y), Room._r(pos.z), how])
	state = AWAY
	prey = -1
	mark = Vector3.INF
	_until = room.tick + REST + _rng.randi() % REST_MORE


## A bell, or thunder, near it: it has nothing but its ears.
func rung(at: Vector3, reach: float) -> void:
	if state != AWAY and pos.distance_to(at) < maxf(reach, 1.0) * 1.6:
		leave("driven")


func _stand() -> void:
	for s in room.seats:
		if _fit(s) and Aim.direction(s.yaw, s.pitch).dot((pos + Vector3.UP * 1.6 - s.motor.pos - Vector3.UP * 1.6).normalized()) > 0.9:
			_seen += 1
			break
	if _seen >= LOOKED or room.tick >= _until:
		leave("")


## How far off somebody can be heard, from how they are moving.
static func loud(seat: Room.Seat) -> float:
	var m := seat.motor
	if seat.hidden:
		return 0.0
	var pace := m.vel.length()
	var far := 0.0
	if m.flying:
		far = 15.0
	elif pace > PlayerMotor.RUN + 0.5:
		far = 34.0
	elif pace > PlayerMotor.WALK * 1.25 + 0.2:  # a walk downhill is quicker, and still quiet
		far = 23.0
	elif pace > STILL:
		far = 5.0
	return far * (0.5 if seat.hushed else 1.0) * (Beasts.TABLE[seat.steed.kind].get("quiet", 1.0) if seat.steed != null else 1.0)


func _hunt() -> void:
	if room.tick < _deaf:
		return
	_hear()
	match state:
		CREEPS:
			var near := _nearest()
			if near != null and _gap(near) < SHORT:
				_look(near.motor.pos)
				_listen(_rng.randf_range(2.6, 3.8))  # right in front of them
			elif room.tick >= _turn or not _go(mark, CREEP):
				_listen(_rng.randf_range(1.6, 3.0))
		LISTENS:
			if _tell > 0:
				_tell -= 1
				_look(mark)
				if _tell == 0:
					state = RUSHES
					_turn = room.tick + RUSH_LONG
					_stuck = 0
			elif room.tick >= _turn:
				_wander()
		RUSHES:
			var far := Hostile._flat(mark - pos).length()
			if _strike():
				return
			if far < SHORT or room.tick >= _turn or not _go(mark, RUSH):
				_listen(3.2)  # nothing. It feels about.


func _listen(seconds: float) -> void:
	state = LISTENS
	_tell = 0
	_turn = room.tick + roundi(seconds * Config.TICK_RATE)


## On to somewhere near one of them, or right past.
func _wander() -> void:
	var about := room.seats.filter(func(s: Room.Seat) -> bool: return _fit(s) and s.motor.pos.distance_to(pos) < 70.0)
	if about.is_empty():
		leave("lost")
		return
	if prey < 0 or not _fit(room.seats[prey]) or _rng.randf() < 0.35:
		prey = about[_rng.randi() % about.size()].id
	var to: Vector3 = room.seats[prey].motor.pos + Vector3(_rng.randf_range(1.0, 7.0), 0, 0).rotated(Vector3.UP, _rng.randf() * TAU)
	mark = room._ground(to + Vector3.UP * 6.0, 20.0)
	if mark == Vector3.INF:
		mark = room.seats[prey].motor.pos
	state = CREEPS
	_stuck = 0
	_turn = room.tick + 7 * Config.TICK_RATE


func _hear() -> void:
	for n: Array in room.noise:
		if n[1] > _heard_to and n[0].distance_to(pos) < SHOT:
			_know(n[0])
	_heard_to = room.noise.reduce(func(last: int, n: Array) -> int: return maxi(last, n[1]), _heard_to)
	for s in room.seats:
		if not _fit(s):
			continue
		var far := loud(s)
		var gap := s.motor.pos.distance_to(pos)
		var sure: float = _ear.get(s.id, 0.0)
		if gap < far:
			sure += (0.5 + 2.0 * (1.0 - gap / far)) * Config.DT
			if sure >= 1.0:
				_know(s.motor.pos)
		else:
			sure -= 0.7 * Config.DT
		_ear[s.id] = clampf(sure, 0.0, 1.0)


func _know(at: Vector3) -> void:
	if _by_the_lodge(at):
		return
	mark = at
	if state == RUSHES or _tell > 0:
		return
	_listen(4.0)
	_tell = TELL
	room.events.append(["hears", Room._r(pos.x), Room._r(pos.y), Room._r(pos.z)])


## Only at somebody it can hear: whoever stands still while it goes by isn't touched.
func _strike() -> bool:
	for s in room.seats:
		if _fit(s) and _gap(s) < REACH and absf(s.motor.pos.y - pos.y) < HEIGHT and loud(s) > _gap(s) + 1.0:
			_look(s.motor.pos)
			room._hurt(s, BLOW, pos, Hostile._flat(s.motor.pos - pos).normalized() * 6.5 + Vector3.UP * 2.5, "blind")
			blows += 1
			if blows >= BLOWS:
				leave("struck")
			else:
				_deaf = room.tick + DEAF
				_ear.clear()
				_heard_to = _deaf + 30
				_listen(DEAF / float(Config.TICK_RATE) + 1.5)
			return true
	return false


func _gap(seat: Room.Seat) -> float:
	return Hostile._flat(seat.motor.pos - pos).length()


func _nearest() -> Room.Seat:
	var best: Room.Seat = null
	for s in room.seats:
		if _fit(s) and (best == null or _gap(s) < _gap(best)):
			best = s
	return best


func _look(at: Vector3) -> void:
	var to := at - pos
	if Hostile._flat(to).length() > 0.05:
		yaw = atan2(to.x, to.z)


## One step over the ground, round what is in the way. False once it has got nowhere for a while.
func _go(to: Vector3, speed: float) -> bool:
	var goal := to
	if not _open(to):
		if Hostile.way != null and Hostile.way.ready:
			if room.tick - _path_at > 40:
				_path_at = room.tick
				_path = Hostile.way.between(pos, to)
			while _path.size() > 1 and Hostile._flat(_path[0] - pos).length() < 1.2:
				_path.remove_at(0)
			if not _path.is_empty():
				goal = _path[0]
	var ahead := Hostile._flat(goal - pos)
	if ahead.length() < 0.35:
		return false
	var by := minf(speed * Config.DT, ahead.length())
	for turn: float in [0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5]:
		var dir := ahead.normalized().rotated(Vector3.UP, turn)
		var from := pos + Vector3.UP * 1.0
		if not room.caller._open(from, from + dir * 1.5 + Vector3.UP * 0.5):
			continue
		var ground := room._ground(pos + dir * by + Vector3.UP * 1.4, 3.6)
		if ground == Vector3.INF or absf(ground.y - pos.y) > maxf(by * 1.6, 0.3) or _by_the_lodge(ground):
			continue
		pos = ground
		yaw = rotate_toward(yaw, atan2(dir.x, dir.z), 7.0 * Config.DT)
		_stuck = maxi(_stuck - 1, 0)
		return true
	_stuck += 1
	return _stuck < 40


func _open(to: Vector3) -> bool:
	var from := pos + Vector3.UP
	return room.caller._open(from, from + (to + Vector3.UP - from).limit_length(16.0))


## Everybody near sees it.
func row(seat: Room.Seat) -> Array:
	if state == AWAY or seat.motor.pos.distance_to(pos) > Caller.SEEN:
		return []
	return [Room._r(pos.x), Room._r(pos.y), Room._r(pos.z), Room._r(yaw), state]
