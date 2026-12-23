class_name Friends
extends RefCounted
## Creatures that have chosen a player, one each: they walk at their heel, warn, fight beside them, carry them. What each kind does is in
## Beasts.TABLE; here is how. It thinks ten times a second, like the rest of the valley. Nothing here can kill an animal: hurt, it limps off
## and comes back when it has rested.

const STEP := Senses.STEP
const REACH := Spirit.MOUNT_RANGE + 1.2
const COURT := 14.0  # metres at which somebody sees how far they have got with it
const LOST := 42.0  # further behind than this it takes a way round nobody sees
const GUARD := 15.0  # it fights what comes this near its friend, and goes no further from them
const WARN := 24.0
const DREAD := 45.0
const GROWL_EVERY := 9.0
const REST := 40.0
const LIMPS := 7.0  # of those, on its feet
const POUNCE_FROM := 7.0
const POUNCE_SPEED := 12.0
const SWING := 1.0  # a heavy blow, and when in it the paw comes down
const LANDS := 0.5
const DRAWN := 4 * Config.TICK_RATE  # how long a bitten enemy turns on it
const WISER := 4 * Config.TICK_RATE  # and for how long after that it won't
const RAM_SPEED := 5.0
const RAM_REACH := 1.9
const RAM_AGAIN := 90
const LIFT_EVERY := 26 * Config.TICK_RATE  # a manta raises the air under a friend who flies
const WIND_REACH := 6.0


class Bond:
	var animal: Animal
	var seat: Room.Seat
	var how: Dictionary  # its row of the table
	var hp := 0.0
	var hurt := 0.0  # seconds before it is itself again
	var rest := 0.0  # seconds before it strikes again
	var busy := 0.0  # seconds left of what it is doing with its body
	var back_off := 0.0
	var side := 1.0
	var going := false
	var stuck := 0.0
	var tried := 0
	var growl := 0.0
	var calm := 0.0  # seconds its friend has stood about
	var perch := Vector3.INF
	var prey: Hostile  # whom it is in the middle of leaping or striking at
	var drawn: Hostile  # the enemy that has turned on it
	var drawn_from := -1
	var drawn_until := 0


var room: Room
var bonds := {}  # seat id -> Bond
var _wise := {}  # hostile id -> the tick from which it can be drawn away again
var _rammed := {}  # the same for being run into
var _rested := {}  # animal id -> the tick from which it can protect somebody again
var _hidden := {}  # seat id -> until
var _shield := {}
var _winds: Array[Dictionary] = []  # {animal, seat, until}
var _lift := 0


func _init(in_room: Room) -> void:
	room = in_room


func reset() -> void:
	for all: Dictionary in [bonds, _wise, _rammed, _rested, _hidden, _shield]:
		all.clear()
	_winds.clear()


## [animal, player] for whoever joins now.
func pairs() -> Array:
	return bonds.values().map(func(b: Bond) -> Array: return [b.animal.id, b.seat.id])


# --- becoming friends -----------------------------------------------------------------------------------------------

## What somebody standing near a wild one gets to know: [which, how much of the trust it takes].
func courting(seat: Room.Seat) -> Array:
	if seat.motor.mount != 0 or seat.below or not seat.alive():
		return []
	var best: Animal
	var reach := COURT
	for a in room.senses.around(seat.motor.pos, COURT):
		if Beasts.TABLE.has(a.kind) and a.friend < 0 and a.rider < 0 and (not a is Spirit or (a as Spirit).shown()) and a.pos.distance_to(seat.motor.pos) < reach:
			reach = a.pos.distance_to(seat.motor.pos)
			best = a
	if best == null:
		return []
	var share := minf(best._trust(seat.id) / Beasts.needs(best.kind, seat.look), 1.0)
	return [best.id, snappedf(share, 0.01) if share < 1.0 else 1.0] if share > 0.1 else []


## Being near, the way this one likes it. The ordinary animals and the elk have their own way of getting to know people (Animal._feel).
func woo(a: Animal) -> void:
	var how: Dictionary = Beasts.TABLE.get(a.kind, {})
	if not how.has("won"):
		return
	for p in room.senses.players:
		var d: float = a.pos.distance_to(p.pos)
		if d > how.won[0] or p.hidden or a is Spirit and not (a as Spirit).shown():
			continue
		if p.speed < how.won[1] and (not how.has("aloft") or p.pos.y > a.pos.y - 18.0):
			a.trust[p.id] = minf(a._trust(p.id) + how.won[2] * STEP * Beasts.warmth(a.kind, p.look), 1.0)
		elif d < how.won[0] * 0.5 and p.speed > how.won[1] * 1.5:
			a.trust[p.id] = maxf(a._trust(p.id) - 0.25 * STEP, 0.0)


## The guardian knows who freed its door.
func opened(key: String) -> void:
	for a in room.animals:
		if key == "sanctuary" and a.kind == "guardian":
			for s in room.seats:
				if s != null and s.thread == key:
					a.trust[s.id] = 1.0


## Somebody holds out a hand. "?" when it is about to carry them.
func meet(seat: Room.Seat, a: Animal) -> String:
	if not Beasts.TABLE.has(a.kind):
		return "unknown"
	var how: Dictionary = Beasts.TABLE[a.kind]
	if a.friend == seat.id:
		return "?" if how.mount > 0 and a.rider < 0 and bonds[seat.id].hurt == 0.0 else "wary"
	if a.friend >= 0 or a.rider >= 0:
		return "taken"
	if seat.motor.pos.distance_to(a.pos) > how.get("asks", REACH):
		return "range"
	if a._trust(seat.id) < Beasts.needs(a.kind, seat.look) or a.fear > 0.3 or how.has("once") and not a.rideable():
		return "wary"
	if how.has("once") and bonds.has(seat.id):
		return "?"  # it takes them where they are going, and the one they have waits for them
	var up := Vector3.UP * 0.8
	if room.senses.blocked(seat.motor.pos + up, a.pos + up):
		return "range"
	let_go(seat.id)
	var b := Bond.new()
	b.animal = a
	b.seat = seat
	b.how = how
	b.hp = how.get("health", 1.0)
	bonds[seat.id] = b
	a.friend = seat.id
	a.guide = false
	a.quarry = null
	a.trust[seat.id] = 1.0
	a.state = Animal.State.LOOK
	if a is Spirit:
		(a as Spirit).awake = true
		if a.kind == "guardian":
			a.state = Animal.State.RISE
			b.busy = Spirit.RISE_TIME
	seat.stats.befriended = 1
	room.events.append(["friend", seat.id, a.id])
	return "?" if how.has("once") else ""


## It goes its own way, still on good terms.
func let_go(id: int) -> void:
	var b: Bond = bonds.get(id)
	if b == null:
		return
	_undraw(b, true)
	bonds.erase(id)
	var a := b.animal
	if a.rider >= 0:
		room._unseat(b.seat)
	a.friend = -1
	a.trust[id] = Beasts.needs(a.kind, b.seat.look) * 0.7
	a.fear = 0.0
	if a.pos.distance_to(a.home) > 90.0:
		a.home = a.pos
	a.doing = &"wander"
	a.goal = a.pos + (a.pos - b.seat.motor.pos + Vector3(0.1, 0, 0)).normalized() * 16.0
	a.timer = 12.0
	match a.kind:
		"spirit_wolf", "lynx":  # back into the snow it came from
			a.state = Animal.State.VANISH if a.kind == "spirit_wolf" else Animal.State.RUN
			a.timer = 1.2 if a.kind == "spirit_wolf" else 3.5
			(a as Spirit).visit = 80.0
		"guardian":
			a.state = Animal.State.STAND
			(a as Spirit).angry = 0.0
		"owl":
			a.state = Animal.State.PERCH
	room.events.append(["unfriend", id, a.id])


# --- what it does all day -------------------------------------------------------------------------------------------

func think(a: Animal) -> void:
	var b: Bond = bonds.get(a.friend)
	if b == null or b.animal != a:
		a.friend = -1
		return
	a.timer -= STEP
	b.rest = maxf(b.rest - STEP, 0.0)
	b.growl = maxf(b.growl - STEP, 0.0)
	_undraw(b, false)
	if a.rider >= 0:
		a.state = Animal.State.RIDDEN
		return
	if b.hurt > 0.0:
		_recover(b)
		return
	if b.how.has("health"):
		b.hp = minf(b.hp + STEP * 1.5, b.how.health)
	if b.busy > 0.0:
		b.busy = maxf(b.busy - STEP, 0.0)
		if b.prey != null:
			if b.how.fights == "swat":
				_land(b)
			else:
				_spring(b)
		return
	if b.seat.below:
		_still(b)  # it waits by the door
		return
	if b.how.has("flies"):
		_hover(b)
	elif _behind(b):
		return
	var foe := _foe(b) if b.seat.alive() else null
	if foe != null and _steps_in(b, foe):
		return
	if foe != null and b.how.has("fights"):
		if b.how.fights != "pounce":
			_worry(b, foe)
			return
		if b.rest == 0.0:
			_hunt(b, foe)
			return
	if not b.how.has("flies"):
		_heel(b)
	var threat := _threat(b)
	if threat == Vector3.INF:
		return
	if b.how.get("protects", {}).has("marks") and _ready(a) and threat.distance_to(b.seat.motor.pos) < b.how.protects.within:
		_protect(a, b.seat)
	if a.state in [Animal.State.IDLE, Animal.State.GRAZE, Animal.State.LOOK]:
		a._turn_to(threat - a.pos, 5.0)
		a.state = Animal.State.GROWL if b.how.has("fights") else Animal.State.LOOK
	if b.how.has("fights") and b.growl == 0.0:
		b.growl = GROWL_EVERY
		room.events.append(["growl", a.id])


## Beside its friend, a little behind, at their pace. When they stand it stands, and finds something to sniff at.
func _heel(b: Bond) -> void:
	var a := b.animal
	var m := b.seat.motor
	var gap := _flat(m.pos - a.pos).length()
	var pace := _flat(m.vel).length()
	var ahead := Vector3(sin(m.facing), 0, cos(m.facing))
	var right := ahead.cross(Vector3.UP)
	if absf(right.dot(a.pos - m.pos)) > 1.0:
		b.side = signf(right.dot(a.pos - m.pos))  # whichever side it is on already
	var spot: Vector3 = m.pos + right * b.side * (1.3 + 0.6 * a.spec.size) - ahead * 0.5
	var far := _flat(spot - a.pos).length()
	if b.going:
		b.going = far > 0.7 and (pace > 0.8 or gap > 3.0)
	else:
		b.going = gap > 4.5 or (pace > 0.8 and far > 1.6)
	if not b.going:
		_still(b)
		return
	a.goal = spot + _flat(m.vel) * 0.3
	_go(b, clampf(pace + (far - 0.8) * 1.4, a.spec.walk, b.how.follows))


func _still(b: Bond) -> void:
	var a := b.animal
	var beat := fmod(room.senses.now + a.id * 3.7, 21.0)
	a.state = Animal.State.GRAZE if beat < 5.0 else (Animal.State.LOOK if beat > 12.0 and beat < 15.0 else Animal.State.IDLE)
	a._pace = 0.0


func _go(b: Bond, speed: float) -> void:
	var a := b.animal
	var from := a.pos
	a._travel(room.senses, speed, false)
	b.stuck = b.stuck + STEP if from.distance_to(a.pos) < 0.04 else maxf(b.stuck - STEP * 2.0, 0.0)
	if b.stuck == 0.0 and _flat(b.seat.motor.pos - a.pos).length() < 6.0:
		b.tried = 0


## Those with wings: over their friend while they travel, down beside them when they stand about.
func _hover(b: Bond) -> void:
	var a := b.animal
	var m := b.seat.motor
	var pace := m.vel.length()
	b.calm = b.calm + STEP if m.grounded and pace < 0.6 else 0.0
	if a.pos.distance_to(m.pos) > LOST * 2.0:
		a.pos = m.pos + Vector3(sin(b.seat.yaw), 0, cos(b.seat.yaw)) * 34.0 + Vector3.UP * (float(b.how.flies) + 8.0)
	var floats := 1.3 if a.kind == "manta" else 0.0
	if b.calm > 2.0:
		if b.perch == Vector3.INF:
			b.perch = room.beside(b.seat, Vector3(cos(m.facing), 0, -sin(m.facing)) * (4.5 if a.kind == "manta" else 2.8), a) + Vector3.UP * floats
	else:
		b.perch = Vector3.INF
	var goal: Vector3 = b.perch if b.perch != Vector3.INF else m.pos + Vector3.UP * float(b.how.flies) + Vector3(cos(room.senses.now * 0.35), 0, sin(room.senses.now * 0.35)) * 6.0
	var to := goal - a.pos
	if b.perch != Vector3.INF and to.length() < 0.6:
		a.pos = goal
		a._turn_to(m.pos - a.pos, 1.5)
		a.state = Animal.State.GLIDE if a.kind == "manta" else Animal.State.PERCH
		return
	a.state = Animal.State.GLIDE if a.kind == "manta" else Animal.State.FLY
	a._turn_to(to, 2.4)
	var next := a.pos + to.limit_length(clampf(pace + to.length() * 0.7, 2.0, b.how.follows) * STEP)
	if room.senses.can_move(a, next):
		a.pos = next
	elif room.senses.can_move(a, a.pos + Vector3.UP * 0.8):
		a.pos.y += 0.8
	elif b.perch == Vector3.INF:
		a.pos = m.pos + Vector3.UP * float(b.how.flies)  # caught under something
	if a.kind == "manta" and m.flying and m.mount == 0 and room.tick >= _lift and m.vel.y < 0.5:
		_lift = room.tick + LIFT_EVERY
		var under := room._ground(m.pos + m.vel * 1.2, 60.0)
		if under != Vector3.INF:
			room.spells.columns.append({"pos": under, "until": room.tick + Spells.AIR_TIME, "owner": b.seat, "cloak": 0})
			room.events.append(room.spells._air_event(room.spells.columns[-1]))


## Too far back, or caught behind something: it comes out of the trees behind them, where nobody is looking, once they are on the ground.
func _behind(b: Bond) -> bool:
	var a := b.animal
	var m := b.seat.motor
	var gap := a.pos.distance_to(m.pos)
	if gap < LOST and (b.stuck < 2.5 or gap < 7.0):
		return false
	if not m.grounded or _flat(m.vel).length() > PlayerMotor.WINDRUN + 0.5:
		if gap < LOST:
			return false
		_still(b)
		return true
	var back := Vector3(sin(b.seat.yaw), 0, cos(b.seat.yaw))
	var at := Vector3.INF
	if b.tried < 3:
		for turn: float in [0.0, 0.5, -0.5, 1.0, -1.0]:
			var spot: Vector3 = room.senses.ground(m.pos + back.rotated(Vector3.UP, turn) * (15.0 - b.tried * 3.0), 5.0, 10.0)
			if spot != Vector3.INF and room.senses.vacant(spot, a) and not _in_view(spot):
				at = spot
				break
	b.tried += 1
	if at == Vector3.INF and b.tried > 3:
		at = room.beside(b.seat, back * 2.2, a)
	if at != Vector3.INF:
		a.pos = at
		a.yaw = atan2(m.pos.x - at.x, m.pos.z - at.z)
		b.stuck = 0.0
		b.going = true
	return at == Vector3.INF


func _in_view(at: Vector3) -> bool:
	for s in room.seats:
		if s != null and s.connected and s.motor.pos.distance_to(at) < 60.0 and Aim.direction(s.yaw, 0.0).dot((at - s.motor.pos).normalized()) > 0.3 \
				and not room.senses.blocked(s.motor.pos + Vector3.UP * 1.6, at + Vector3.UP * 0.6):
			return true
	return false


# --- warning and fighting -------------------------------------------------------------------------------------------

## The nearest thing its friend should know about.
func _threat(b: Bond) -> Vector3:
	var s := room.senses
	var at := b.seat.motor.pos
	if s.dread != Vector3.INF and s.dread.distance_to(at) < DREAD:
		return s.dread
	var best := Vector3.INF
	var reach := WARN
	for h in s.hunters:
		if h.pos.distance_to(at) < reach:
			reach = h.pos.distance_to(at)
			best = h.pos
	return best


## Only what is awake and up to something. The First, a Drifter, and whatever still has to be looked at to be held are left alone.
func _foe(b: Bond) -> Hostile:
	var best: Hostile = null
	var reach := INF
	for h in room.hostiles:
		if not h.active or h is Listener or h is Drifter or h.figure or room.tick < h.hushed_until or not (h.awake or h.kind == "warden") \
				or h.state in [Hostile.State.STILL, Hostile.State.SEARCH, Hostile.State.STALK, Hostile.State.DOWN]:
			continue
		if h.global_position.distance_to(b.seat.motor.pos) < GUARD and h.global_position.distance_to(b.animal.pos) < reach:
			reach = h.global_position.distance_to(b.animal.pos)
			best = h
	return best


## In, a blow, and a wolf is out again.
func _worry(b: Bond, foe: Hostile) -> void:
	var a := b.animal
	var to := _flat(foe.global_position - a.pos)
	if b.back_off > 0.0:
		b.back_off -= STEP
		a.goal = a.pos - to.normalized().rotated(Vector3.UP, 0.7 * b.side) * 4.0
		_go(b, a.spec.run * 0.7)
		return
	if not _at(a, foe, 1.5 + 0.6 * a.spec.size):
		a.goal = foe.global_position
		_go(b, minf(a.spec.run * 1.15, b.how.follows))
		return
	a._turn_to(to, 30.0)
	a._pace = 0.0
	if b.rest > 0.0:
		a.state = Animal.State.GROWL
		return
	b.rest = b.how.bite.every
	if b.how.fights == "swat":
		a.state = Animal.State.SLAM if a.kind == "guardian" else Animal.State.BITE
		b.prey = foe
		b.busy = SWING
		return
	a.state = Animal.State.BITE
	b.busy = 0.4
	b.back_off = 0.7
	b.side = -b.side
	room.arms.strike(foe, -1, b.how.bite.damage, false, to.normalized(), b.how.bite.poise, foe.global_position + Vector3.UP * 0.8)
	_draws(b, foe)


## What a heavy one lifts its paw for lands when the paw comes down, if it is still there.
func _land(b: Bond) -> void:
	if b.busy > SWING - LANDS:
		return
	var foe: Hostile = b.prey if is_instance_valid(b.prey) else null
	b.prey = null
	if foe != null and foe.state != Hostile.State.DOWN and _at(b.animal, foe, 2.0 + 0.6 * b.animal.spec.size):
		room.arms.strike(foe, -1, b.how.bite.damage, false, _flat(foe.global_position - b.animal.pos).normalized() * 4.0, b.how.bite.poise, foe.global_position + Vector3.UP * 0.8)
		_draws(b, foe)


## Now and then the one it struck turns round to it.
func _draws(b: Bond, foe: Hostile) -> void:
	if foe.state == Hostile.State.AWAKE and foe.target_id >= 0 and foe.target_id < Spells.DECOY and b.drawn == null and room.tick >= _wise.get(foe.id, 0):
		b.drawn = foe
		b.drawn_from = foe.target_id
		b.drawn_until = room.tick + DRAWN
		foe.target_id = Spells.DECOY + b.animal.id


## A cat: down on its belly, one leap with all of it behind, and then a long breath.
func _hunt(b: Bond, foe: Hostile) -> void:
	var a := b.animal
	if _at(a, foe, POUNCE_FROM):
		a._turn_to(foe.global_position - a.pos, 30.0)
		a.state = Animal.State.CROUCH
		a._pace = 0.0
		b.prey = foe
		b.busy = 1.4
	else:
		a.goal = foe.global_position
		_go(b, a.spec.run * 1.2)


func _spring(b: Bond) -> void:
	var a := b.animal
	if not is_instance_valid(b.prey) or b.prey.state == Hostile.State.DOWN or b.busy <= 0.0:
		b.prey = null
		b.busy = 0.0
		b.rest = 2.0
		return
	var foe := b.prey
	var to := _flat(foe.global_position - a.pos)
	a._turn_to(to, 30.0)
	if b.busy > 0.85:
		return  # gathers itself
	if _at(a, foe, 1.7):
		room.arms.strike(foe, -1, b.how.bite.damage, false, to.normalized() * 5.0, foe.spec.poise * 1.05, foe.global_position + Vector3.UP * 1.2)
		b.prey = null
		b.busy = 0.3
		b.rest = b.how.bite.every
		return
	a.goal = foe.global_position
	a._pace = POUNCE_SPEED
	a._travel(room.senses, clampf((to.length() - 1.0) / STEP, 1.0, POUNCE_SPEED), false)
	a.state = Animal.State.LEAP


func _at(a: Animal, foe: Hostile, reach: float) -> bool:
	return _flat(foe.global_position - a.pos).length() < reach and absf(foe.global_position.y - a.pos.y) < 1.5 \
		and not room.senses.blocked(a.pos + Vector3.UP * 0.7, foe.global_position + Vector3.UP * 0.7)


## Whom this enemy may go for: the players, and the creature it has turned on, if it has. It walks, winds up and commits as it always does.
func seen_by(h: Hostile, targets: Dictionary) -> Dictionary:
	if h.target_id < Spells.DECOY:
		return targets
	for b: Bond in bonds.values():
		if b.drawn == h and h.target_id == Spells.DECOY + b.animal.id:
			var more := targets.duplicate()
			more[h.target_id] = b.animal.pos
			return more
	return targets


## Goes back to whoever it was after, but never in the middle of a blow: one meant for the creature doesn't land on a player.
func _undraw(b: Bond, now: bool) -> void:
	if not is_instance_valid(b.drawn):
		b.drawn = null
		return
	var h := b.drawn
	var mine := h.target_id == Spells.DECOY + b.animal.id
	if mine and not now and (room.tick < b.drawn_until or h.attacking()):
		return
	b.drawn = null
	_wise[h.id] = room.tick + WISER
	if mine:
		var before: Room.Seat = room.seats[b.drawn_from]
		h.target_id = b.drawn_from if before != null and before.connected and before.alive() else -1
		if h.attacking():
			h._enter(Hostile.State.RECOVER, Hostile.RECOVER_TIME)


## A blow meant for one of them has landed. False when it was nobody's here.
func struck(id: int, amount: int) -> bool:
	for b: Bond in bonds.values():
		if Spells.DECOY + b.animal.id != id:
			continue
		b.hp -= amount
		b.back_off = 0.9 if b.how.fights == "worry" else 0.0
		room.events.append(["yelp", b.animal.id, int(b.hp <= 0.0)])
		if b.hp <= 0.0:
			b.hurt = REST
			b.prey = null
			b.busy = 0.0
			_undraw(b, true)
		return true
	return false


## Off to one side on three legs, then it lies up until it is whole.
func _recover(b: Bond) -> void:
	var a := b.animal
	b.hurt = maxf(b.hurt - STEP, 0.0)
	if b.hurt > REST - LIMPS:
		var from := _threat(b)
		var away := _flat(a.pos - (from if from != Vector3.INF else b.seat.motor.pos))
		a.goal = a.pos + away.normalized() * 8.0
		a._travel(room.senses, a.spec.walk * 1.5, false)
		a.state = Animal.State.LIMP
	else:
		a.state = Animal.State.CROUCH  # lies up
	if b.hurt == 0.0:
		b.hp = b.how.get("health", 1.0)
		room.events.append(["mended", b.seat.id, a.id])


# --- protecting -----------------------------------------------------------------------------------------------------

## Sixty times a second: what heavy ones do to whoever they run into, and what the wind keeps out.
func step() -> void:
	for s in room.seats:
		if s != null and s.steed != null and Beasts.TABLE[s.steed.kind].has("rams"):
			_ram(s, Beasts.TABLE[s.steed.kind].rams)
	for w: Dictionary in _winds.duplicate():
		if room.tick >= w.until or not w.seat.connected:
			_winds.erase(w)
		elif room.tick % 12 == 0:
			for h in room.hostiles:
				var to: Vector3 = _flat(h.global_position - w.seat.motor.pos)
				if h.active and not h is Listener and not h.state in [Hostile.State.STILL, Hostile.State.DOWN] and to.length() < WIND_REACH and not h.figure:
					h.damage(0, -1, to.normalized() * 6.0)


func _ready(a: Animal) -> bool:
	return room.tick >= _rested.get(a.id, 0)


## Its rider calls on it.
func protect(seat: Room.Seat) -> void:
	if seat.alive() and Beasts.TABLE[seat.steed.kind].has("protects") and _ready(seat.steed):
		_protect(seat.steed, seat)


## Without a rider it judges for itself.
func _steps_in(b: Bond, foe: Hostile) -> bool:
	if not b.how.has("protects") or not _ready(b.animal):
		return false
	var p: Dictionary = b.how.protects
	var from := b.seat.motor.pos if p.has("hides") or p.has("wind") or p.has("marks") else b.animal.pos
	if foe.global_position.distance_to(from) > p.within or b.seat.hp > b.seat.full() * float(p.get("hurt", 1.0)):
		return false
	_protect(b.animal, b.seat)
	if p.has("reach"):
		b.animal.state = Animal.State.SLAM if b.how.get("fights", "") == "swat" else (Animal.State.HOWL if b.animal.kind == "spirit_wolf" else Animal.State.STAMP)
		b.busy = p.get("takes", 0.8)
		return true
	return false


func _protect(a: Animal, seat: Room.Seat) -> void:
	var p: Dictionary = Beasts.TABLE[a.kind].protects
	var at := seat.motor.pos if a.rider >= 0 or not p.has("reach") else a.pos
	_rested[a.id] = room.tick + roundi(p.rest * Config.TICK_RATE)
	if p.has("reach"):
		var left: int = p.get("most", 99)
		for h in room.hostiles:
			var to := _flat(h.global_position - at)
			if left <= 0 or not h.active or h.figure or h.state in [Hostile.State.STILL, Hostile.State.DOWN] or to.length() > p.reach or absf(h.global_position.y - at.y) > 4.0 \
					or room.senses.blocked(at + Vector3.UP, h.global_position + Vector3.UP):
				continue
			left -= 1
			if p.has("slow"):
				h.chill = maxi(h.chill, p.slow)
			room.arms.strike(h, seat.id if a.rider >= 0 else -1, p.damage, false, to.normalized() * p.push, h.spec.poise * float(p.poise) if not h is Listener else 30.0,
				h.global_position + Vector3.UP)
	if p.has("marks"):
		var still := []
		for h in room.hostiles:
			if h.state != Hostile.State.DOWN and not h.figure and h.global_position.distance_to(at) < p.marks:
				still.append(h.id)
		var spots := []
		if a.kind == "owl":
			for key in room.case.open_spots():
				if room.world.spots.has(key) and room._spot(key).distance_to(at) < p.marks:
					spots.append(key)
		room.events.append(["sight", seat.id, spots, still, []])
	if p.has("hides"):
		_hidden[seat.id] = room.tick + roundi(p.hides * Config.TICK_RATE)
	if p.has("shields"):
		_shield[seat.id] = room.tick + roundi(p.shields * Config.TICK_RATE)
	if p.has("wind"):
		_winds.append({"seat": seat, "until": room.tick + roundi(p.wind * Config.TICK_RATE)})
	room.events.append(["protect", seat.id, a.id, Room._r(at.x), Room._r(at.y), Room._r(at.z), p.rest])


## Nobody finds them until this is over, or until they strike.
func hides(seat: Room.Seat) -> bool:
	if not _hidden.has(seat.id):
		return false
	if room.tick >= _hidden[seat.id] or seat.buttons & Config.B_FIRE:
		_hidden.erase(seat.id)
		return false
	return true


## How well they can be seen on its back.
func shows(seat: Room.Seat) -> float:
	return Beasts.TABLE[seat.steed.kind].get("quiet", 1.0) if seat.steed != null else 1.0


## What is left of a blow when something large is in between.
func softened(seat: Room.Seat, amount: int) -> int:
	if room.tick < _shield.get(seat.id, 0):
		return roundi(amount * 0.15)
	return roundi(amount * float(Beasts.TABLE[seat.steed.kind].get("shares", 1.0))) if seat.steed != null else amount


## A lance is blown aside by a manta's wind, and breaks on a guardian.
func stops(lance: Room.Lance) -> bool:
	for w in _winds:
		if lance.pos.distance_to(w.seat.motor.pos + Vector3.UP) < WIND_REACH:
			return true
	for b: Bond in bonds.values():
		if b.how.has("cover") and b.hurt == 0.0:
			var to := lance.pos - b.animal.pos
			if _flat(to).length() < b.how.cover and to.y > -0.5 and to.y < 4.6:
				return true
	return false


## At a gallop a heavy one doesn't go round.
func _ram(seat: Room.Seat, harm: int) -> void:
	var m := seat.motor
	var speed := _flat(m.vel).length()
	if speed < RAM_SPEED or not m.grounded:
		return
	var ahead := _flat(m.vel) / speed
	for h in room.hostiles:
		if not h.active or h is Listener or h is Drifter or h.figure or h.state == Hostile.State.DOWN or room.tick < _rammed.get(h.id, 0):
			continue
		var to := _flat(h.global_position - m.pos)
		if to.length() < RAM_REACH and absf(h.global_position.y - m.pos.y) < 1.6 and (to.length() < 0.8 or to.normalized().dot(ahead) > 0.3) \
				and not room.senses.blocked(m.pos + Vector3.UP, h.global_position + Vector3.UP):
			_rammed[h.id] = room.tick + RAM_AGAIN
			var aside := ahead.cross(Vector3.UP) * (1.0 if ahead.cross(Vector3.UP).dot(to) >= 0.0 else -1.0)
			seat.grace_until = 0
			room.arms.strike(h, seat.id, harm, false, (ahead + aside * 0.6).normalized() * 9.0, h.spec.poise * 1.05, h.global_position + Vector3.UP)
			room.events.append(["ram", seat.id])


static func _flat(v: Vector3) -> Vector3:
	return Vector3(v.x, 0.0, v.z)
