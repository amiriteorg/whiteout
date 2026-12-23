class_name Vigil
## The cave under the sanctuary and its one rule: be quiet. A serpent sleeps round a door. Light the three bowls and the door opens; make a noise,
## or move while it is listening, and it wakes and blows everybody back to where they came in, and one flame out.

const WALKING := 3.6  # a little over a walk: downhill counts as walking too
const MOVING := 0.5
const HEARD := 0.6  # a second of moving while it listens
const FORGETS := 0.10  # a second
const LISTENS := 3.0  # seconds
const WARNING := 1.3
const BREATH := 45  # ticks between its waking and the blow
const BLOW := 22
const RESTS := 8 * Config.TICK_RATE  # after it has been woken
const SPELL := 0.3
const SHOT := 0.5

enum Ear { ASLEEP, STIRRING, LISTENING, AWAKE }

var room: Room
var cave: Node3D
var lit: Array[int] = []  # which bowls burn, in the order they were lit
var din := 0.0
var ear := Ear.ASLEEP
var open := false
var _door := 0.0
var _until := 0  # when `ear` changes next
var _heard_to := 0
var _told := -1.0


func _init(r: Room) -> void:
	room = r


func reset() -> void:
	lit.clear()
	din = 0.0
	ear = Ear.ASLEEP
	open = false
	_door = 0.0
	_told = -1.0
	_until = 0
	if cave != null:
		cave.queue_free()
		cave = null


## The seal above has given way.
func unlock() -> void:
	if cave == null:
		cave = Grotto.build(room, false)


func state() -> Dictionary:
	return {"lit": lit, "open": open, "ear": ear}


func visitors() -> Array:
	return room.seats.filter(func(s: Room.Seat) -> bool: return s != null and s.connected and s.below)


## Returns "?" for a target that is none of its business.
func act(seat: Room.Seat, target: String, action: String) -> String:
	var spots := Grotto.spots(room.world)
	if not spots.has(target):
		return "?"
	if cave == null:
		return "locked"
	if seat.motor.mount != 0:
		return "mounted"
	if not WorldBuilder.can_reach(room.get_world_3d().direct_space_state, seat.motor.pos, spots[target], Room.INTERACT_RANGE):
		return "range"
	match [target, action]:
		["way_down", "pass"]:
			carry(seat, true)
			return ""
		["way_up", "pass"]:
			carry(seat, false)
			return ""
		["hollow", "take"]:
			return _take(seat)
	var i := Grotto.BOWLS.find(target)
	if i < 0 or action != "kindle":
		return "unknown"
	if i in lit:
		return "too_early"
	if ear == Ear.AWAKE:
		return "too_early"
	if not room.lit(seat):
		return "lamp"
	lit.append(i)
	room.events.append(["kindle", seat.id, i, lit.size()])
	if lit.size() == Grotto.BOWLS.size():
		open = true
		din = 0.0
		ear = Ear.ASLEEP
		room.events.append(["ear", ear])
		room.events.append(["hollow"])
	return ""


func carry(seat: Room.Seat, down: bool) -> void:
	seat.below = down
	var m := seat.motor
	if down:
		m.pos = Grotto.arrival(seat.id)
		seat.yaw = 0.0
	else:
		var seal: Dictionary = room.world.seals.sanctuary
		var out := Vector3(sin(seal.yaw), 0, cos(seal.yaw))
		var ground := room._ground(Grotto.way_down(room.world) + out * 0.4 + out.cross(Vector3.UP) * (seat.id - 1.5) * 0.7 + Vector3.UP * 1.5)
		m.pos = (ground if ground != Vector3.INF else Grotto.way_down(room.world)) + Vector3.UP * 0.05
		seat.yaw = seal.yaw + PI
	m.vel = Vector3.ZERO
	m.facing = seat.yaw + PI
	m.flying = false
	m.sliding = false
	m.dash = 0
	seat.thread = ""
	room.events.append(["pass", seat.id, int(down), Room._r(seat.yaw)])


## What the door kept: a story, and a silence that stays with whoever has heard it.
func _take(seat: Room.Seat) -> String:
	if not open or _door < 1.0:
		return "locked"
	var found: Dictionary = room.case.data.get("hollow", {})
	if not found.is_empty():
		room.tell(seat, "read", {"title": found.title, "text": found.text})
	seat.hp = seat.full()
	if not seat.hushed:
		seat.hushed = true
		room.events.append(["hushed", seat.id])
	return ""


## Somebody down there did something loud.
func noise(seat: Room.Seat, amount: float) -> void:
	if seat.below and not open and ear != Ear.AWAKE:
		din += amount


func step() -> void:
	if cave == null:
		return
	if open:
		if _door < 1.0:
			_door = minf(_door + Config.DT / Grotto.OPENING, 1.0)
			Grotto.set_door(cave, _door)
		return
	var here := visitors()
	if here.is_empty():
		din = 0.0
		if ear != Ear.ASLEEP:
			ear = Ear.ASLEEP
			room.events.append(["ear", ear])
		_until = 0
		return
	if _until == 0:
		_until = room.tick + 10 * Config.TICK_RATE
	if room.tick >= _until:
		_turn(here)
	if ear == Ear.AWAKE:
		return
	# The loudest step is what it hears, so four people are no louder than one of them.
	var loudest := 0.0
	for s: Room.Seat in here:
		if not s.alive():
			continue
		var pace := s.motor.vel.length()
		if ear == Ear.LISTENING:
			loudest = maxf(loudest, HEARD if pace > MOVING else 0.0)
		elif s.motor.grounded and not s.motor.sliding and pace > WALKING:
			loudest = maxf(loudest, 0.1 + (pace - WALKING) * 0.09)
	for n in room.noise:
		if n[1] > _heard_to and Grotto.below(n[0]):
			_heard_to = n[1]
			din += SHOT
	din = maxf(din + (loudest if loudest > 0.0 else -FORGETS) * Config.DT, 0.0)
	if room.tick % 6 == 0 and absf(din - _told) > 0.015:
		_told = din
		room.events.append(["din", snappedf(minf(din, 1.0), 0.01)])
	if din >= 1.0:
		ear = Ear.AWAKE
		_until = room.tick + BREATH
		room.events.append(["ear", ear])


func _turn(here: Array) -> void:
	match ear:
		Ear.ASLEEP:
			ear = Ear.STIRRING
			_until = room.tick + roundi(WARNING * Config.TICK_RATE)
		Ear.STIRRING:
			ear = Ear.LISTENING
			_until = room.tick + roundi(LISTENS * Config.TICK_RATE)
		Ear.LISTENING:
			ear = Ear.ASLEEP
			_until = room.tick + roundi((room.rng.randf_range(11.0, 16.0) - lit.size() * 2.5) * Config.TICK_RATE)
		Ear.AWAKE:
			_blow(here)
			ear = Ear.ASLEEP
			din = 0.0
			_told = -1.0
			_until = room.tick + RESTS
	room.events.append(["ear", ear])


func _blow(here: Array) -> void:
	if not lit.is_empty():
		room.events.append(["snuff", lit.pop_back()])
	var mouth := Grotto.point(Grotto.data().serpent_curve.head)
	for s: Room.Seat in here:
		if not s.alive():
			continue
		room._hurt(s, BLOW, mouth, Vector3.ZERO, "serpent")
		if s.alive():
			carry(s, true)
