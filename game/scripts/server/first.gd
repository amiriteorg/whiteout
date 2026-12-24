class_name First
## The other way to end the night. Once a name has been said the party can leave over the pass, or go down on the ice to the First.
##
## Striking one of the five bell stones wakes it. A stone somebody stays beside takes hold of it with a thread, one stone after another; three threads and it
## kneels. It is blind and goes for whatever is loudest, so the work is: some are loud far off, some are quiet at a stone. With nothing to
## hear it goes and pulls the oldest thread out. On its knees there is a minute to choose how it ends, and the choice is everybody's:
##   sleep   all of them stand still beside it
##   listen  one of them keeps a hand on its stone, and stays
##   broken  they break it
## Left alone it goes back to listening, and nothing is lost but the time.

enum { QUIET, UP, KNEELING, OVER }

const NEED := 3
const NEAR := 4.5  # this close to a struck stone it takes hold
const TAKES := [3.5, 3.5, 4.5, 6.0]  # seconds, by the size of the party, up to three; two there are quicker than one, more than two are not
const RESTS := 6 * Config.TICK_RATE  # a stone whose thread was pulled out
const RINGS := 24.0  # how loud a stone is while it takes hold
const KNEEL := 60 * Config.TICK_RATE
const BESIDE := 9.0
const WONDER := 6 * Config.TICK_RATE  # after it kneels, standing about means nothing yet
const HUSH := 6.0  # seconds of everybody standing still
const HAND := 7.0  # seconds with a hand on the stone
const REACH := 3.4
const LAST := 7 * Config.TICK_RATE  # between the choice and the last page
const LONELY := 20 * Config.TICK_RATE  # with nobody near it goes back to listening
const FACES := {"find_aksel": "cabin", "his_last_day": "cabin", "relay": "relay", "station_records": "relay", "observatory": "archive"}  # then the lodge

var room: Room
var body: Listener
var state := QUIET
var stones: Array[Dictionary] = []  # {pos, taken 0..1, struck, bound, order, rest}
var hush := 0.0
var hand := 0.0
var holder := -1
var _who := ""  # who stayed, even if they have closed the game by the last page
var how := ""
var _until := 0
var _knelt := 0
var _order := 0
var _alone := 0
var _told := {}


func _init(in_room: Room) -> void:
	room = in_room


func reset() -> void:
	stones.clear()
	for i in Rite.STONES:
		stones.append({"pos": Rite.stone_at(room.world, i), "taken": 0.0, "struck": false, "bound": false, "order": 0, "rest": 0})
	state = QUIET
	how = ""
	holder = -1
	_who = ""
	hush = 0.0
	hand = 0.0
	_order = 0
	_alone = 0
	_told = {}
	var at := Rite.middle(room.world)
	body = Listener.rise(99, at, _facing(at, "cabin"))
	room.add_child(body)
	room.hostiles.append(body)


func _facing(at: Vector3, landmark: String) -> float:
	var to: Vector3 = room.world.landmarks.get(landmark, Vector3.ZERO) - at
	return atan2(to.x, to.z)


## A name has been said, right or wrong. Before that it stands there and nothing touches it.
func open() -> bool:
	return room.case != null and room.case.stage_id() in ["pass", "hold", "leave"]


func over() -> bool:
	return state == OVER


func bound() -> int:
	return stones.filter(func(s: Dictionary) -> bool: return s.bound).size()


func welcome() -> Dictionary:
	return {"state": state, "bound": range(stones.size()).filter(func(i: int) -> bool: return stones[i].bound),
		"struck": range(stones.size()).filter(func(i: int) -> bool: return stones[i].struck), "left": maxf((_until - room.tick) / float(Config.TICK_RATE), 0.0) if state == KNEELING else 0.0}


func sound(at: Vector3, loud: float) -> void:
	if state == UP and body != null:
		body.mind(at, loud)
	elif state == KNEELING and at.distance_to(body.global_position) < 40.0:
		hush = 0.0


func step() -> void:
	if body == null:
		return
	match state:
		QUIET:
			_turn_unseen()
		UP:
			_hear_everybody()
			_step_stones()
			_step_body()
		KNEELING:
			_step_choice()
		OVER:
			if room.tick >= _until and not room.ended:
				_last_page()


## Nobody ever sees it move. But every time the night goes on, it faces somewhere else.
func _turn_unseen() -> void:
	if room.tick % 30 != 0:
		return
	var yaw := _facing(body.home, FACES.get(room.case.stage_id(), "refuge"))
	if absf(angle_difference(body.yaw, yaw)) > 0.05 and not room.guide._watched(body.global_position + Vector3.UP * 2.0):
		body.yaw = yaw
		body.home_yaw = yaw


func _present(reach := 95.0) -> Array:
	return room.seats.filter(func(s: Room.Seat) -> bool:
		return s != null and s.connected and s.alive() and not s.escaped and not s.below and not room.caller.holds(s) and s.motor.pos.distance_to(body.global_position) < reach)


func act(seat: Room.Seat, target: String, action: String) -> String:
	if target == "first":
		if action != "listen" or state != KNEELING:
			return "too_early"
		if seat.motor.mount != 0:
			return "mounted"
		if Hostile._flat(seat.motor.pos - body.global_position).length() > REACH + 0.6:
			return "range"
		if holder >= 0 and holder != seat.id:
			return "taken"
		holder = -1 if holder == seat.id else seat.id
		hand = 0.0
		room.events.append(["first", "hand", holder, 0.0])
		return ""
	if not target.begins_with("stone_") or action != "strike":
		return "?"
	var i := target.trim_prefix("stone_").to_int()
	if i < 0 or i >= stones.size():
		return "unknown"
	if not open() or state in [KNEELING, OVER]:
		return "too_early"
	if seat.motor.mount != 0:
		return "mounted"
	var s := stones[i]
	if seat.motor.pos.distance_to(s.pos) > Room.INTERACT_RANGE + 0.8:
		return "range"
	if s.bound or s.struck:
		return "too_early"
	if room.tick < s.rest:
		return "resting"
	s.struck = true
	s.taken = 0.0
	room.events.append(["first", "ring", i, seat.id])
	if state == QUIET:
		state = UP
		_alone = 0
		body.stand_up()
		room.events.append(["first", "wake", seat.id])
	body.mind(s.pos, RINGS)
	return ""


## Running is heard, walking isn't. Wings make no sound; landing hard does.
func _hear_everybody() -> void:
	for s: Room.Seat in _present():
		var pace := Vector2(s.motor.vel.x, s.motor.vel.z).length()
		if s.motor.mount != 0:
			body.mind(s.motor.pos, 16.0)
		elif s.motor.grounded and pace > 6.2:
			body.mind(s.motor.pos, 15.0)
		elif s.motor.grounded and pace > 4.0:
			body.mind(s.motor.pos, 9.0)
	var decoys := room.spells.bait()
	for id: int in decoys:
		body.mind(decoys[id], 18.0)


func _step_stones() -> void:
	var here := _present()
	var turn := _whose_turn(here)
	for i in stones.size():
		var s := stones[i]
		if not s.struck or s.bound:
			continue
		var by := here.filter(func(p: Room.Seat) -> bool: return p.motor.pos.distance_to(s.pos) < NEAR).size()
		if by > 0 and i != turn:
			continue  # it has to wait until the one before has hold
		if by > 0:
			s.taken += Config.DT / float(TAKES[clampi(room.player_count(), 0, Config.TEAM)]) * (1.5 if by > 1 else 1.0)
			body.mind(s.pos, RINGS)
		else:
			s.taken -= Config.DT * 0.12
		if s.taken >= 1.0:
			s.bound = true
			_order += 1
			s.order = _order
			room.events.append(["first", "bound", i, bound()])
			if bound() < NEED:
				body.call_out()
				room._send_wave(body.global_position, clampi(room.player_count() - 1, 1, 3), clampi(room.player_count(), 2, 5))
		elif s.taken < 0.0:
			s.struck = false
			s.taken = 0.0
			room.events.append(["first", "loose", i, bound()])
		elif room.tick % 6 == 0:
			room.events.append(["first", "hold", i, snappedf(s.taken, 0.01)])


## Only one stone takes hold at a time: the one that is furthest along of those with somebody beside them.
func _whose_turn(here: Array) -> int:
	var best := -1
	for i in stones.size():
		var s := stones[i]
		if s.struck and not s.bound and (best < 0 or s.taken > stones[best].taken) and here.any(func(p: Room.Seat) -> bool: return p.motor.pos.distance_to(s.pos) < NEAR):
			best = i
	return best


func _step_body() -> void:
	var oldest := _oldest()
	body.bound = bound()
	body.thread_at = oldest.pos if not oldest.is_empty() else Vector3.INF
	if body.gave:
		body.gave = false
		if not oldest.is_empty():
			_let_go(oldest)
	if bound() >= NEED:
		state = KNEELING
		hush = 0.0
		hand = 0.0
		holder = -1
		_until = room.tick + KNEEL
		_knelt = room.tick
		body.kneel()
		room.rings.clear()
		_hush(_until)
		room.events.append(["first", "kneel", KNEEL / Config.TICK_RATE])
		return
	_alone = 0 if not _present().is_empty() else _alone + 1
	if body.bored or _alone > LONELY:
		_go_quiet()


func _oldest() -> Dictionary:
	var out := {}
	for s in stones:
		if s.bound and (out.is_empty() or s.order < out.order):
			out = s
	return out


func _let_go(s: Dictionary) -> void:
	s.bound = false
	s.struck = false
	s.taken = 0.0
	s.rest = room.tick + RESTS
	room.events.append(["first", "loose", stones.find(s), bound()])


func _go_quiet() -> void:
	for s in stones:
		s.bound = false
		s.struck = false
		s.taken = 0.0
	body.bored = false
	body.lie_down()
	state = QUIET
	room.events.append(["first", "quiet"])


func _step_choice() -> void:
	if body.state == Hostile.State.DOWN:
		_end("broken", -1)
		return
	if room.tick >= _until:
		var oldest := _oldest()
		if not oldest.is_empty():
			_let_go(oldest)
		state = UP
		body._enter(Hostile.State.WAKE, 1.5)
		_hush(room.tick)
		room.events.append(["first", "rise"])
		return
	if holder >= 0:
		var s := room.seats[holder]
		if s == null or not s.connected or not s.alive() or Hostile._flat(s.motor.pos - body.global_position).length() > REACH + 1.2:
			holder = -1
			hand = 0.0
			room.events.append(["first", "hand", -1, 0.0])
			return
		hand += Config.DT / HAND
		if hand >= 1.0:
			_end("listen", holder)
		elif room.tick % 6 == 0:
			_say("hand", [holder, snappedf(hand, 0.01)])
		return
	var living := room.seats.filter(func(s: Room.Seat) -> bool: return s != null and s.connected and s.alive() and not s.escaped and not s.below and not room.caller.holds(s))
	# Three beside it are enough, or all there are. Whoever is near has to be still; the others may keep the Still Ones off.
	var near := living.filter(func(s: Room.Seat) -> bool: return s.motor.pos.distance_to(body.global_position) < BESIDE)
	var still := room.tick - _knelt > WONDER and not near.is_empty() and near.size() >= mini(living.size(), Config.TEAM) and near.all(func(s: Room.Seat) -> bool:
		return s.motor.vel.length() < 0.4 and not s.weapon.blocking() and room.tick - s.hurt_at > 30)
	hush = clampf(hush + Config.DT / HUSH if still else hush - Config.DT * 0.4, 0.0, 1.0)
	if hush >= 1.0:
		_end("sleep", -1)
	elif room.tick % 6 == 0:
		_say("hush", [snappedf(hush, 0.01)])


## Only when it has changed.
func _say(what: String, rest: Array) -> void:
	if _told.get(what) != rest:
		_told[what] = rest
		room.events.append(["first", what] + rest)


func _end(which: String, seat: int) -> void:
	how = which
	holder = seat
	_who = room.seats[seat].name if seat >= 0 and room.seats[seat] != null else ""
	state = OVER
	_until = room.tick + LAST
	room.events.append(["first", "end", which, seat])
	if which != "broken":
		body._enter(Hostile.State.HUSHED, INF)
	if which == "broken":
		_hush(room.tick)
		for h in room.hostiles:
			h.wake()
	else:
		_hush(_until + LAST)


## They hear what it hears. While it is quiet they stand still again, wherever they are.
func _hush(until: int) -> void:
	for h in room.hostiles:
		if h == body or h.state == Hostile.State.DOWN:
			continue
		h.hushed_until = until
		if until > room.tick:
			h.velocity = Vector3.ZERO
			h.target_id = -1
			h.last_known = Vector3.INF
			h._enter(Hostile.State.STILL)


func _last_page() -> void:
	var ending: Dictionary = room.case.data.endings[how]
	room._close({"outcome": how, "title": ending.title, "text": ending.text, "who": _who, "after": ending[room.case.outcome], "chain": room.case.data.chain})
