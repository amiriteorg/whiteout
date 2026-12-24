class_name Lost
## The first thing a party has to do: find each other. The snow has scattered them over the valley, and until three of them (or both, if they
## are two) stand together nothing hunts anyone. Whoever is still missing then is shown on the compass. Nobody waits for ever: finding Aksel first ends it too, and so does time.

const PLACES := [Vector2(-84, 104), Vector2(122, 94), Vector2(-58, 18), Vector2(66, 88), Vector2(14, -80), Vector2(108, 24), Vector2(-20, 60)]
const MET := 14.0  # metres at which two have found each other
const SHOWN := 210 * Config.TICK_RATE  # after this everybody is shown on the compass
const LONGEST := 420 * Config.TICK_RATE

var room: Room
var on := false
var shown := false
var _since := 0
var _met := {}  # "a b" -> true


func _init(in_room: Room) -> void:
	room = in_room


func reset() -> void:
	on = false
	shown = false
	_met.clear()


## Puts each of them somewhere else, as far from the others as can be.
func scatter() -> void:
	reset()
	var here := _here()
	if here.size() < 2:
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([room.rng.seed, "lost"])
	var free: Array[Vector3] = []
	for p: Vector2 in PLACES:
		var at := room._ground(Vector3(p.x, 90.0, p.y), 100.0)
		if at != Vector3.INF and not WorldBuilder.wet(room.world, at):
			free.append(at)
	if free.size() < here.size():
		return
	var taken: Array[Vector3] = [free.pop_at(rng.randi() % free.size())]
	while taken.size() < here.size():
		var best := 0
		var far := -1.0
		for i in free.size():
			var near := INF
			for t in taken:
				near = minf(near, t.distance_to(free[i]))
			if near > far:
				far = near
				best = i
		taken.append(free.pop_at(best))
	for i in here.size():
		var seat: Room.Seat = here[i]
		seat.motor.pos = taken[i] + Vector3.UP * 0.05
		var out: Vector3 = room.world.landmarks.lake - taken[i]
		seat.yaw = atan2(-out.x, -out.z)
		seat.motor.facing = seat.yaw + PI
	on = true
	_since = room.tick
	room.events.append(["lost", 1])


func _here() -> Array:
	return room.seats.filter(func(s: Room.Seat) -> bool: return s != null and s.connected)


func step() -> void:
	if not on or room.tick % 15 != 0:
		return
	var here := _here()
	if here.size() < 2 or room.case.stage > 0 or room.tick - _since > LONGEST:
		_done(false)
		return
	if not shown and room.tick - _since > SHOWN:
		shown = true
		room.events.append(["lost", 2])
	for i in here.size():
		for k in range(i + 1, here.size()):
			var a: Room.Seat = here[i]
			var b: Room.Seat = here[k]
			var pair := "%d %d" % [a.id, b.id]
			if not _met.has(pair) and a.below == b.below and a.motor.pos.distance_to(b.motor.pos) <= MET:
				_met[pair] = true
				room.events.append(["met", a.id, b.id])
	if _largest(here) >= mini(here.size(), Config.TEAM):
		_done(true)


## How many stand together in the largest group, going from friend to friend.
func _largest(here: Array) -> int:
	var most := 0
	for first: Room.Seat in here:
		var group := [first]
		for s: Room.Seat in group:
			for o: Room.Seat in here:
				if not o in group and s.below == o.below and s.motor.pos.distance_to(o.motor.pos) <= MET:
					group.append(o)
		most = maxi(most, group.size())
	return most


## Now the night begins, for all of them at once.
func _done(together: bool) -> void:
	on = false
	if room.caller.ring.is_empty():
		room.caller.reset()
	room.blind.reset()
	room.pace.reset()
	room.events.append(["lost", 0, int(together), int(together and _largest(_here()) < _here().size())])
