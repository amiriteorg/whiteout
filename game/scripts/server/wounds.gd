class_name Wounds
## A deep wound bleeds. It doesn't kill, but it doesn't close by itself either: whoever bleeds mends only halfway and leaves drops in the snow,
## and a Still One that has nobody in sight follows the drops to where they end.
##
## Whoever the cold has had is hurt less for a while. The way back leads past the same ones who felled them, and it is everybody's flames
## that go out.
##
## It is bound by standing still for a while, much sooner with a friend beside, and by itself where it is warm.

const DEEP := 0.35  # a blow that leaves less than this opens it
const MENDS := 0.5  # as far as one mends while it is open
const BIND := 5.0 * Config.TICK_RATE
const HELPED := 3.0  # so many times faster with somebody beside
const BESIDE := 2.8
const STILL := 0.6  # metres a second; anything slower is standing
const AFTER_BLOW := 60  # nobody binds anything while they are being hit
const SPARED := 300 * Config.TICK_RATE  # this long after waking at a shelter
const SHARES := [1.0, 0.75, 0.5]  # what a blow still takes, by how often they have woken there
const APART := 1.7  # between two drops
const LASTS := 70 * Config.TICK_RATE
const MOST := 48
const SMELLS := 9.0
const FELL := -2

var room: Room
var open := {}  # seat id -> how far it has been bound, in ticks
var drops := {}  # seat id -> [[position, tick], ...], oldest first


func _init(in_room: Room) -> void:
	room = in_room


func reset() -> void:
	open.clear()
	drops.clear()


func bleeds(seat: Room.Seat) -> bool:
	return open.has(seat.id)


## The most health they can mend to by themselves now.
func ceiling(seat: Room.Seat) -> int:
	return roundi(seat.full() * MENDS) if bleeds(seat) else seat.full()


## The cold has had them.
func spare(seat: Room.Seat) -> void:
	seat.woke = seat.woke + 1 if seat.woke > 0 and room.tick - seat.woke_at < SPARED else 1
	seat.woke_at = room.tick


func spared(seat: Room.Seat, amount: int) -> int:
	if seat.woke == 0 or room.tick - seat.woke_at >= SPARED:
		return amount
	return ceili(amount * SHARES[mini(seat.woke, SHARES.size() - 1)])


func struck(seat: Room.Seat) -> void:
	if seat.hp <= 0:
		_close(seat.id, FELL)
	elif seat.hp < seat.full() * DEEP and not bleeds(seat):
		open[seat.id] = 0.0
		room.events.append(["bleed", seat.id, 1, -1])


func step() -> void:
	for id: int in open.keys():
		var seat: Room.Seat = room.seats[id]
		if seat == null or not seat.alive() or seat.escaped:
			_close(id, FELL)
			continue
		_bind(seat)
	for id: int in drops.keys():
		var trail: Array = drops[id]
		while not trail.is_empty() and (room.tick - trail[0][1] > LASTS or trail.size() > MOST):
			trail.pop_front()
		if trail.is_empty():
			drops.erase(id)
	if room.tick % 30 == 0 and not drops.is_empty():
		for h in room.hostiles:
			_follow(h)


func _bind(seat: Room.Seat) -> void:
	var m := seat.motor
	if m.grounded and m.mount == PlayerMotor.NO_MOUNT and not seat.below:
		var trail: Array = drops.get_or_add(seat.id, [])
		if trail.is_empty() or (trail[-1][0] as Vector3).distance_to(m.pos) > APART:
			trail.append([m.pos, room.tick])
	var before: float = open[seat.id]
	var friend := _beside(seat)
	var still := Vector2(m.vel.x, m.vel.z).length() < STILL and m.grounded
	if room.tick - seat.hurt_at < AFTER_BLOW:
		open[seat.id] = 0.0
	elif room.spells.warms(m.pos):
		open[seat.id] += 2.0
	elif still:
		open[seat.id] += HELPED if friend >= 0 else 1.0
	else:
		open[seat.id] = maxf(before - 2.0, 0.0)
	if open[seat.id] >= BIND:
		_close(seat.id, friend if still else -1)
	elif floori(open[seat.id] * 5.0 / BIND) != floori(before * 5.0 / BIND):
		room.events.append(["bind", seat.id, floori(open[seat.id] * 5.0 / BIND)])


func _beside(seat: Room.Seat) -> int:
	for s in room.seats:
		if s != null and s != seat and s.connected and s.alive() and s.motor.pos.distance_to(seat.motor.pos) < BESIDE:
			return s.id
	return -1


## `by`: the friend who helped, -1 for nobody, FELL when there is nothing left to bind.
func _close(id: int, by: int) -> void:
	if open.erase(id):
		room.events.append(["bleed", id, 0, by])


## One that has lost everybody, or never saw them, goes from drop to newer drop.
func _follow(h: Hostile) -> void:
	if not h.active or h is Listener or h is Drifter or h.target_id >= 0 or not h.state in [Hostile.State.STILL, Hostile.State.SEARCH]:
		return
	var best := SMELLS
	var next := Vector3.INF
	for id: int in drops:
		var trail: Array = drops[id]
		for i in trail.size():
			var away: float = h.global_position.distance_to(trail[i][0])
			if away < best:
				best = away
				next = trail[mini(i + 4, trail.size() - 1)][0]
	if next != Vector3.INF:
		h.last_known = next
