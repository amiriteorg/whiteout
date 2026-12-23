class_name Pace
## Keeps the night moving. After a quiet stretch some of them come for the party, a few at a time, first the weak ones and then something
## worse; then it's quiet for certain. Later in the story there are more and stronger ones.
##
## What keeps it from wearing people down: a warning five seconds ahead that says from where, never near the lodge, never during another
## fight or while somebody lies fallen, a pause after everything they find, and a longer rest when it went badly for them.

enum { QUIET, WARNED, WAVE }

const FIRST := 170 * Config.TICK_RATE
const FIRST_MORE := 50 * Config.TICK_RATE
const REST := 95 * Config.TICK_RATE
const REST_MORE := 45 * Config.TICK_RATE
const HURT_REST := 45 * Config.TICK_RATE  # longer when somebody went down in the last one
const LOW_REST := 45 * Config.TICK_RATE  # and when few flames are left
const FOUND_REST := 40 * Config.TICK_RATE  # time to read what they have just found
const LINGER := 240 * Config.TICK_RATE  # this long without finding anything and the rests become shorter
const WARNING := 5 * Config.TICK_RATE
const BEAT := 16 * Config.TICK_RATE  # the next few come after this long, or when no more than one is left
const GIVE_UP := 60 * Config.TICK_RATE  # after the last ones came
const LOST := 8 * Config.TICK_RATE  # with nobody near them they give up
const TOGETHER := 35.0
const REFUGE := 45.0
const FAR := 60.0  # those who stand guard nearer than this to anybody stay where they are
const SMALL := 7  # how many frostlings there are
const FROST := 80  # the first one's id
## Who comes, by how far the story has got: a list of arrivals, each [frostlings, still ones, wardens] for three people.
const WAVES := [
	[[2, 0, 0]],
	[[2, 0, 0], [1, 1, 0]],
	[[2, 0, 0], [2, 1, 0]],
	[[3, 0, 0], [1, 2, 0]],
	[[3, 0, 0], [0, 2, 0], [2, 0, 1]],
	[[3, 1, 0], [2, 2, 0], [2, 0, 1]],
]
const SHARE := [0.5, 0.5, 0.75, 1.0, 1.2, 1.4, 1.6]  # by how many are together

var room: Room
var state := QUIET
var prey := -1
var from := Vector3.ZERO  # where the first of them come from
var _next := 0
var _beats: Array = []
var _beat_at := 0
var _sent: Array[Hostile] = []
var _posts := {}  # id -> [home, yaw] of those called away from where they stand
var _alone := 0
var _fell := false
var _found := 0
var _found_at := 0
var _rng := RandomNumberGenerator.new()


func _init(in_room: Room) -> void:
	room = in_room


func reset() -> void:
	_rng.seed = hash([room.rng.seed, "pace"])
	state = QUIET
	_sent.clear()
	_posts.clear()
	_beats = []
	_found = 0
	_found_at = room.tick
	_next = room.tick + FIRST + _rng.randi() % FIRST_MORE


func busy() -> bool:
	return state != QUIET


func step() -> void:
	_put_away()
	if room.tick % 30 == 0:
		_notice()
	match state:
		QUIET:
			if room.tick >= _next and room.tick % 30 == 0 and _may():
				_warn()
		WARNED:
			if not _may():
				_rest()
			elif room.tick >= _beat_at:
				state = WAVE
				_arrive()
		WAVE:
			_follow()


## Finding something buys a moment's peace.
func _notice() -> void:
	var found: int = room.case.facts.size() + room.case.stage * 100
	if found != _found:
		_found = found
		_found_at = room.tick
		_next = maxi(_next, room.tick + FOUND_REST)


func _may() -> bool:
	return not room.ended and not room.lost.on and room.first.state == First.QUIET and not room.case.stage_id() in ["hold", "leave"] \
		and room.caller.state == Caller.AWAY and room.caller.ring.is_empty() and room.blind.state == Blind.AWAY \
		and not room.seats.any(func(s: Room.Seat) -> bool: return s != null and s.connected and s.downed_until > 0)


func _fit(seat: Room.Seat) -> bool:
	return room.blind._fit(seat) and not seat.hidden and seat.motor.pos.distance_to(room.world.landmarks.get("refuge", Vector3.INF)) > REFUGE


func _near(at: Vector3) -> int:
	return room.seats.filter(func(s: Room.Seat) -> bool: return room.caller._fit(s) and s.motor.pos.distance_to(at) < TOGETHER).size()


## It's the largest group they come for. Whoever walks alone has other things to be afraid of.
func _warn() -> void:
	var most := 0
	prey = -1
	for s in room.seats:
		if _fit(s) and s.motor.grounded and room.caller._quiet(s) and _near(s.motor.pos) > most:
			most = _near(s.motor.pos)
			prey = s.id
	if prey < 0:
		return
	come(room.seats[prey])


## Sends them for this player and whoever is with them.
func come(seat: Room.Seat) -> bool:
	prey = seat.id
	from = _way_in(seat)
	if from == Vector3.INF:
		return false
	state = WARNED
	_fell = false
	_alone = 0
	_sent.clear()
	_beats = _party(clampi(room.case.stage, 0, WAVES.size() - 1), _near(seat.motor.pos))
	_beat_at = room.tick + WARNING
	room.events.append(["pack", Room._r(from.x), Room._r(from.y), Room._r(from.z)])
	return true


## Who comes: never nobody, and no warden for somebody on their own.
static func _party(depth: int, many: int) -> Array:
	var share: float = SHARE[clampi(many, 0, SHARE.size() - 1)]
	var out := []
	for beat: Array in WAVES[depth]:
		var row := [roundi(beat[0] * share), roundi(beat[1] * share), int(beat[2] > 0 and many > 1)]
		if row[0] + row[1] + row[2] == 0:
			row[0] = 1
		out.append(row)
	return out


func _way_in(seat: Room.Seat) -> Vector3:
	return room.caller.somewhere(seat, _rng.randf_range(24.0, 32.0), [2.2, -2.2, 1.5, -1.5, 2.9, 0.8, -0.8, 0.0])


func _arrive() -> void:
	var seat: Room.Seat = room.seats[prey] if prey >= 0 else null
	if seat == null or not _fit(seat):
		seat = _somebody()
	if seat == null:
		_beats.clear()
		return
	prey = seat.id
	var beat: Array = _beats.pop_front()
	_beat_at = room.tick + BEAT
	var small: int = beat[0]
	for i: int in beat[1]:
		small += 0 if _call("sentinel", seat) else 2
	for i: int in beat[2]:
		small += 0 if _call("warden", seat) else 3
	for i in small:
		_call("frostling", seat)


func _somebody() -> Room.Seat:
	for s in room.seats:
		if _fit(s) and not _sent.is_empty() and s.motor.pos.distance_to(_sent[0].global_position) < FAR:
			return s
	return null


func _call(kind: String, seat: Room.Seat) -> bool:
	for h in room.hostiles:
		if h.kind != kind or h in _sent and h.state != Hostile.State.DOWN:
			continue
		if kind == "frostling":
			if not h.parked:
				continue
		elif h.figure or h.state != Hostile.State.STILL or h.target_id >= 0 or h.observed or _guards(h):
			continue
		var ground := _way_in(seat) if not _sent.is_empty() else from
		for tries in 4:
			if ground != Vector3.INF and not _sent.any(func(o: Hostile) -> bool: return o.global_position.distance_to(ground) < 2.0):
				break
			ground = _way_in(seat)
		if ground == Vector3.INF:
			return false
		if kind != "frostling":
			_posts[h.id] = [h.home, h.home_yaw]
		h.set_out(ground, seat.id, seat.motor.pos)
		if not h in _sent:
			_sent.append(h)
		return true
	return false


func _guards(h: Hostile) -> bool:
	return room.seats.any(func(s: Room.Seat) -> bool: return s != null and s.connected and s.motor.pos.distance_to(h.global_position) < FAR)


func _follow() -> void:
	var left := _sent.filter(func(h: Hostile) -> bool: return h.state != Hostile.State.DOWN and not h.parked)
	_fell = _fell or room.seats.any(func(s: Room.Seat) -> bool: return s != null and s.connected and s.downed_until > 0)
	if room.ended or room.first.state != First.QUIET or room.case.stage_id() in ["hold", "leave"]:
		_over(false)
		return
	if not _beats.is_empty():
		# Nobody more while one of them lies there: getting a friend up is fight enough.
		if (left.size() <= 1 or room.tick >= _beat_at) and room.tick >= _beat_at - BEAT + 4 * Config.TICK_RATE and not _down_now():
			_arrive()
		return
	if left.is_empty():
		_over(true)
		return
	var met := left.any(func(h: Hostile) -> bool: return room.seats.any(func(s: Room.Seat) -> bool:
		return room.caller._fit(s) and s.motor.pos.distance_to(h.global_position) < 45.0))
	_alone = 0 if met else _alone + 1
	if _alone >= LOST or room.tick >= _beat_at + GIVE_UP:
		_over(false)


func _down_now() -> bool:
	return room.seats.any(func(s: Room.Seat) -> bool: return s != null and s.connected and s.downed_until > 0)


## What is left of the small ones falls apart; the others go back to where they stood.
func _over(won: bool) -> void:
	for h in _sent:
		if _posts.has(h.id):
			h.home = _posts[h.id][0]
			h.home_yaw = _posts[h.id][1]
			if h.state != Hostile.State.DOWN:
				h.give_up()
		elif h.state != Hostile.State.DOWN and not h.parked:
			h.damage(9999, -1)
			room.events.append(["npc_down", h.id, -1])
	_posts.clear()
	_sent.clear()
	room.events.append(["pack_over", int(won)])
	_rest()


func _rest() -> void:
	state = QUIET
	prey = -1
	_beats = []
	var rest := REST + _rng.randi() % REST_MORE
	if _fell:
		rest += HURT_REST
	if room.seven.lit <= 2:
		rest += LOW_REST
	if room.tick - _found_at > LINGER:
		rest = rest * 3 / 4
	_next = room.tick + rest


## A small one that broke is gone for good, once its pieces have lain a while.
func _put_away() -> void:
	for h in room.hostiles:
		if h.kind == "frostling" and h.state == Hostile.State.DOWN and h.timer < Hostile.DOWN_TIME - 3.0:
			h.park(room.world.landmarks.lake + Vector3.UP * 300.0)
