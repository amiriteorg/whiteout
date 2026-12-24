class_name Caller
## What hunts the party. It can't be shot and it doesn't want a fight: it wants one of them alone.
##
## It stands far off where one person can see it, nearer each time they look. When they have strayed from the others it lights a false
## lantern that only they can see. Whoever follows it alone, or stays alone too long, it comes for; and whoever it reaches wakes inside a
## ring of ice some way off, still playing. Three signs glow in there. The stones outside carry six, and the friends have to touch those
## three in that order, so the two sides have to talk. A hearth thaws the ring as well, and blows break it in the end, loudly.
##
## What sends it away: a friend coming near, a hearth, a clear bell, a White Veil, or running until it gives up.
## Somebody who plays alone is never shut in; it strikes and is gone.

enum { AWAY, WATCHING, CALLING, COMING }

const FIRST := 240 * Config.TICK_RATE  # nobody is troubled before this
const REST := 150 * Config.TICK_RATE
const REST_MORE := 90 * Config.TICK_RATE
const BREATHER := 12 * Config.TICK_RATE  # after a blow
const CROWDED := 35.0  # metres to anything awake
const ALONE := 22.0  # this far from everybody else is alone
const HELP := 11.0  # a friend this near and it lets go
const STEPS := [52.0, 38.0, 27.0]  # where it stands, each time they have looked at it
const LOOKED := 70  # ticks it lets itself be looked at
const WATCHES := 26 * Config.TICK_RATE
const CALLS := 34 * Config.TICK_RATE
const LIGHT_AT := 30.0
const LIGHT_NEAR := 5.0
const COMES := 8 * Config.TICK_RATE
const WARNS := 110  # ticks between its showing itself and its moving
const SPEED := 7.6  # a sprint gets away from it, a run doesn't
const TOUCH := 1.5
const BLOW := 34
const SEEN := 110.0
const ICE := 300.0  # what blows have to add up to
const GIVES := 9.0  # and how much of that the ice takes in a second, however hard it is hit: about half a minute alone
const GIVES_MOST := 20.0  # at one blow
const THAW := 6 * Config.TICK_RATE
const SIGNS := 3
const CHILL := 8  # what a wrong stone costs whoever is inside
const LOUD := 60.0
const NEAREST := 40.0
const FARTHEST := 210.0
## Level open snow beside the ways. The chests take five of their eight places, and on some nights that left no room for a ring anywhere.
const SITES := [[34, -154], [-146, -42], [118, 110], [30, -62], [-58, 30], [-54, 118], [138, 42], [74, 130]]
const CLEAR := 9.0  # a ring never closes round a chest, or puts a stone on one

var room: Room
var state := AWAY
var prey := -1
var pos := Vector3.ZERO
var yaw := 0.0
var light := Vector3.INF
var ring: Dictionary = {}  # {id, pos, body, stones: sign of each stone, order, got, hits, thaw} while somebody is held
var _until := 0
var _seen := 0
var _step := 0


func _init(in_room: Room) -> void:
	room = in_room


func reset() -> void:
	_drop_ring()
	state = AWAY
	prey = -1
	light = Vector3.INF
	_until = room.tick + FIRST


func holds(seat: Room.Seat) -> bool:
	return not ring.is_empty() and ring.id == seat.id


func step() -> void:
	if not ring.is_empty():
		_step_ring()
		return
	if state == AWAY:
		if room.tick >= _until and room.tick % 30 == 0 and _may() and room.blind.state == Blind.AWAY:
			_begin()
		return
	var seat: Room.Seat = room.seats[prey]
	if not _fit(seat) or not _may():
		leave("")
		return
	if seat.hidden or room.spells.warms(seat.motor.pos):
		leave("driven")
		return
	match state:
		WATCHING:
			_watch(seat)
		CALLING:
			_call(seat)
		COMING:
			_come(seat)


## Not while the story needs everybody in one place.
func _may() -> bool:
	return not room.ended and room.first.state == First.QUIET and not room.case.stage_id() in ["hold", "leave"] and not room.pace.busy() and not room.lost.on


## One fear at a time: it doesn't come for somebody who is being fought over already.
func _quiet(seat: Room.Seat) -> bool:
	if seat.hurt_at > 0 and room.tick - seat.hurt_at < BREATHER:
		return false
	return not room.hostiles.any(func(h: Hostile) -> bool:
		return h.awake and h.state != Hostile.State.DOWN and h.global_position.distance_to(seat.motor.pos) < CROWDED)


func _fit(seat: Room.Seat) -> bool:
	return seat != null and seat.connected and seat.alive() and not room.away(seat) and not seat.below and not seat.escaped


## Metres to the nearest friend who could help; INF for somebody on their own.
func company_of(seat: Room.Seat) -> float:
	var near := INF
	for s in room.seats:
		if s != seat and _fit(s):
			near = minf(near, s.motor.pos.distance_to(seat.motor.pos))
	return near


func _begin() -> void:
	var worst := ALONE
	prey = -1
	for s in room.seats:
		if _fit(s) and s.motor.mount == PlayerMotor.NO_MOUNT and s.motor.grounded and _quiet(s):
			var far := company_of(s)
			if far > worst:
				worst = far
				prey = s.id
	if prey < 0:
		return
	_step = 0
	if _stand(room.seats[prey], STEPS[0]):
		state = WATCHING
		_seen = 0
		_until = room.tick + WATCHES
	else:
		prey = -1


## Somewhere at that distance with nothing between it and their eyes, in front of them if it can be.
func _stand(seat: Room.Seat, far: float) -> bool:
	var at := somewhere(seat, far, [0.35, -0.35, 0.7, -0.7, 0.1, 1.2, -1.2, 1.9, -1.9, 2.7])
	if at == Vector3.INF:
		return false
	pos = at
	_face(seat)
	return true


## `turns`: how far from where they look, in the order in which to try.
func somewhere(seat: Room.Seat, far: float, turns: Array) -> Vector3:
	var eye := seat.motor.pos + Vector3.UP * 1.6
	var ahead := Vector3.FORWARD.rotated(Vector3.UP, seat.yaw)
	for turn: float in turns:
		var ground := room._ground(seat.motor.pos + ahead.rotated(Vector3.UP, turn) * far + Vector3.UP * 14.0, 34.0)
		if ground == Vector3.INF or not _open(eye, ground + Vector3.UP * 1.8):
			continue
		return ground
	return Vector3.INF


func _open(from: Vector3, to: Vector3) -> bool:
	return room.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, Config.LAYER_WORLD)).is_empty()


func _face(seat: Room.Seat) -> void:
	var to := seat.motor.pos - pos
	yaw = atan2(to.x, to.z)


func _watch(seat: Room.Seat) -> void:
	_face(seat)
	var to := (pos + Vector3.UP * 1.6 - seat.motor.pos - Vector3.UP * 1.6).normalized()
	if Aim.direction(seat.yaw, seat.pitch).dot(to) > 0.86:
		_seen += 1
	if _seen >= LOOKED:
		_seen = 0
		_step += 1
		if _step < STEPS.size() and _stand(seat, STEPS[_step]):
			return
		_until = 0
	if room.tick < _until:
		return
	if company_of(seat) < ALONE:
		leave("")
		return
	# The light stands on the side away from everybody else.
	var away := _away_from_friends(seat)
	for turn: float in [0.0, 0.5, -0.5, 1.0, -1.0, 1.6, -1.6]:
		var ground := room._ground(seat.motor.pos + away.rotated(Vector3.UP, turn) * LIGHT_AT + Vector3.UP * 14.0, 34.0)
		if ground != Vector3.INF:
			light = ground
			state = CALLING
			_until = room.tick + CALLS
			room.tell(seat, "lure", {"x": Room._r(light.x), "y": Room._r(light.y), "z": Room._r(light.z), "s": CALLS / float(Config.TICK_RATE)})
			return
	leave("")


func _away_from_friends(seat: Room.Seat) -> Vector3:
	var from := Vector3.ZERO
	for s in room.seats:
		if s != seat and _fit(s):
			from += Hostile._flat(seat.motor.pos - s.motor.pos).normalized()
	return from.normalized() if from.length() > 0.1 else Vector3.FORWARD.rotated(Vector3.UP, seat.yaw)


func _call(seat: Room.Seat) -> void:
	if company_of(seat) < HELP:
		leave("driven")
	elif seat.motor.pos.distance_to(light) < LIGHT_NEAR or room.tick >= _until:
		if company_of(seat) < ALONE * 0.7 or not _stand(seat, 11.0):
			leave("")
			return
		_unlight(seat)
		state = COMING
		_until = room.tick + WARNS + COMES
		room.events.append(["comes", seat.id, Room._r(pos.x), Room._r(pos.y), Room._r(pos.z)])


func _come(seat: Room.Seat) -> void:
	_face(seat)
	if company_of(seat) < HELP:
		leave("driven")
		return
	if room.tick >= _until:
		leave("")
		return
	if room.tick < _until - COMES:
		return
	var to := seat.motor.pos - pos
	pos += to.limit_length(SPEED * Config.DT)  # it doesn't walk, and nothing is in its way
	if to.length() > TOUCH:
		return
	if company_of(seat) == INF or not _shut_in(seat):
		room._hurt(seat, BLOW, pos, Hostile._flat(to).normalized() * 7.0 + Vector3.UP * 3.0, "gaunt")
		leave("struck")


## It is gone. `how`: "" it lost interest, "driven" somebody sent it off, "struck", "taken".
func leave(how: String) -> void:
	if prey >= 0 and room.seats[prey] != null:
		_unlight(room.seats[prey])
	if state == COMING or how != "":
		room.events.append(["goes", Room._r(pos.x), Room._r(pos.y), Room._r(pos.z), how])
	state = AWAY
	prey = -1
	_until = room.tick + REST + room.rng.randi() % REST_MORE


func _unlight(seat: Room.Seat) -> void:
	if light != Vector3.INF:
		light = Vector3.INF
		room.tell(seat, "lure", {})


## A bell, or thunder, near it.
func rung(at: Vector3, reach: float) -> void:
	room.blind.rung(at, reach)
	if state != AWAY and pos.distance_to(at) < maxf(reach, 1.0) * 1.6:
		leave("driven")


# --- the ring ------------------------------------------------------------------------------------------------------

func _shut_in(seat: Room.Seat) -> bool:
	var near := Hoard.ANCHORS + SITES
	near.sort_custom(func(a: Array, b: Array) -> bool: return Vector2(a[0], a[1]).distance_squared_to(Vector2(seat.motor.pos.x, seat.motor.pos.z)) < Vector2(b[0], b[1]).distance_squared_to(Vector2(seat.motor.pos.x, seat.motor.pos.z)))
	for clear: bool in [true, false]:  # round a tree only where there is nothing better: its branches hide the signs
		for a: Array in near:
			var far := Vector2(a[0], a[1]).distance_to(Vector2(seat.motor.pos.x, seat.motor.pos.z))
			if far < NEAREST or far > FARTHEST:
				continue
			var at := _place_at(a, clear)
			if at == Vector3.INF:
				continue
			_build(seat, at)
			return true
	return false


## Where the ring would stand there tonight, or INF.
func _place_at(a: Array, clear: bool) -> Vector3:
	var at := room.level_ground(a[0], a[1], 3.4)
	if at == Vector3.INF or room.hoard.chests.any(func(c: Dictionary) -> bool: return c.pos.distance_to(at) < CLEAR) or not _roomy(at) or clear and _wooded(at):
		return Vector3.INF
	return at


## Something grows inside the ring.
func _wooded(at: Vector3) -> bool:
	var inside := PhysicsShapeQueryParameters3D.new()
	var round_ := CylinderShape3D.new()
	round_.radius = 4.2
	round_.height = 0.6
	inside.shape = round_
	inside.transform.origin = at + Vector3.UP * 2.6
	inside.collision_mask = Config.LAYER_WORLD
	return not room.get_world_3d().direct_space_state.intersect_shape(inside, 1).is_empty()


## Every stone has to stand on ground one can walk to.
func _roomy(at: Vector3) -> bool:
	for i in Snare.STONES:
		var stone := Snare.stone_at(at, i)
		var ground := room._ground(stone + Vector3.UP * 4.0, 9.0)
		if ground == Vector3.INF or absf(ground.y - at.y) > 2.4 or not _open(at + Vector3.UP * 3.4, ground + Vector3.UP * 1.2):
			return false
	return true


func _build(seat: Room.Seat, at: Vector3) -> void:
	at = at.snappedf(0.01)
	var stones := _dealt()
	var order := _dealt()
	ring = {"id": seat.id, "pos": at, "body": Snare.body(at), "stones": stones, "order": order.slice(0, SIGNS), "got": 0, "hits": 0.0, "soak": GIVES_MOST, "thaw": 0}
	room.add_child(ring.body)
	room._unseat(seat)
	seat.thread = ""
	var m := seat.motor
	m.pos = at + Vector3.UP * 0.05
	m.vel = Vector3.ZERO
	m.flying = false
	m.sliding = false
	m.dash = 0
	leave("taken")
	room.events.append(["held", seat.id] + shown())
	room.tell(seat, "signs", {"order": ring.order})


## The six signs in some order, from the host's private numbers: nothing a client is told lets it work out the next one.
func _dealt() -> Array:
	var left := range(Snare.SIGNS.size())
	var out := []
	while not left.is_empty():
		out.append(left.pop_at(room.rng.randi() % left.size()))
	return out


## What everybody may know of the ring: where it is and which stone carries which sign. The order is told to nobody but the one inside.
func shown() -> Array:
	return [Room._r(ring.pos.x), Room._r(ring.pos.y), Room._r(ring.pos.z), ring.stones, ring.got, ring.order.slice(0, ring.got).map(func(sign_: int) -> int: return ring.stones.find(sign_))]


func welcome(seat: Room.Seat) -> Dictionary:
	if ring.is_empty():
		return {}
	var out := {"id": ring.id, "at": shown()}
	if ring.id == seat.id:
		out["order"] = ring.order
	return out


func _step_ring() -> void:
	var seat: Room.Seat = room.seats[ring.id]
	if seat == null or not seat.connected or seat.motor.pos.distance_to(ring.pos + Vector3.UP * 2.0) > 6.0:
		_free("lost")
		return
	ring.soak = minf(ring.soak + GIVES * Config.DT, GIVES_MOST)
	ring.thaw = maxi(ring.thaw + (1 if room.spells.warms(ring.pos + Vector3.UP * 0.5) else -1), 0)
	if ring.thaw >= THAW:
		_free("thawed")


func _free(how: String) -> void:
	if ring.is_empty():
		return
	room.events.append(["freed", ring.id, how])
	_drop_ring()
	_until = room.tick + REST + room.rng.randi() % REST_MORE


func _drop_ring() -> void:
	if not ring.is_empty():
		ring.body.collision_layer = 0  # broken ice stops nobody, not even for the rest of this tick
		ring.body.queue_free()
		ring = {}


## "?" when the target is no stone of its.
func act(seat: Room.Seat, target: String, action: String) -> String:
	if not target.begins_with("sign_"):
		return "?"
	var i := target.trim_prefix("sign_").to_int()
	if ring.is_empty() or action != "touch" or i < 0 or i >= Snare.STONES:
		return "unknown"
	if holds(seat):
		return "range"
	if Hostile._flat(seat.motor.pos - Snare.stone_at(ring.pos, i)).length() > Snare.STONE_REACH + 0.6 or absf(seat.motor.pos.y - ring.pos.y) > 4.0:
		return "range"
	if ring.stones[i] == ring.order[ring.got]:
		ring.got += 1
		room.events.append(["sign", i, ring.got, 1])
		if ring.got == SIGNS:
			room.seven.light("signs", seat)
			_free("signs")
		return ""
	ring.got = 0
	room.events.append(["sign", i, 0, 0])
	var held: Room.Seat = room.seats[ring.id]
	if held.hp > CHILL:  # the cold bites, but it isn't what kills them
		room._hurt(held, CHILL, Vector3.INF, Vector3.ZERO, "stone")
	room.arms._heard(ring.pos, LOUD * 0.5)
	return ""


## Blows on the ice, from either side.
func struck(body: Object, amount: int) -> void:
	if ring.is_empty() or body != ring.body:
		return
	var before: float = ring.hits
	var gave := minf(amount, ring.soak)
	ring.soak -= gave
	ring.hits += gave
	room.arms._heard(ring.pos, LOUD)
	if ring.hits >= ICE:
		_free("broken")
	elif floori(before * 4 / ICE) != floori(ring.hits * 4 / ICE):
		room.events.append(["cracks", snappedf(ring.hits / ICE, 0.01)])


## Who sees it, and where. While it only watches or calls, nobody sees it but the one it is after.
func row(seat: Room.Seat) -> Array:
	if state == AWAY or state != COMING and seat.id != prey or seat.motor.pos.distance_to(pos) > SEEN:
		return []
	return [Room._r(pos.x), Room._r(pos.y), Room._r(pos.z), Room._r(yaw), state]
