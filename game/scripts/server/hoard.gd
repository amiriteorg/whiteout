class_name Hoard
## Old chests and what lies in them. Opening one is a roll of a twenty-sided die, and it is rolled here: a client asks, and is told.
## A bad roll still opens the chest, slowly and loudly. A one brings company.

enum { SHUT, TURNING, PRISING, OPEN }

const RANGE := 3.0
const TURN := 165  # ticks the die is in the air and then read
const PRISE := 7 * Config.TICK_RATE
const LOUD := 48.0
const HOW := ["might", "grace", "wits", "spirit"]
const IN_VALLEY := 5
const BEYOND := 5
## Where they may stand in the valley; five of these every game.
const ANCHORS := [[20, 110], [-130, 86], [-104, -74], [116, -24], [90, -130], [-106, -96], [152, 62], [146, -142]]

var room: Room
var chests: Array[Dictionary] = []  # {id, pos, yaw, how, dc, state, until, by, offer, body}
var _placed := false


func _init(r: Room) -> void:
	room = r


func reset() -> void:
	for c in chests:
		c.body.queue_free()
	chests.clear()
	_placed = false
	for s in room.seats:
		if s != null:
			s.relics.clear()
			s.motor.charms = 0


## Once the ground is there to stand on.
func _place() -> void:
	_placed = true
	var near := ANCHORS.duplicate()
	var spots: Array[Vector2] = []
	while spots.size() < IN_VALLEY:
		var a: Array = near.pop_at(room.rng.randi() % near.size())
		spots.append(Vector2(a[0], a[1]))
	var sites := room.world.wilds.sites.filter(func(s: Dictionary) -> bool: return s.kind != "procession")
	while spots.size() < IN_VALLEY + BEYOND and not sites.is_empty():
		var s: Dictionary = sites.pop_at(room.rng.randi() % sites.size())
		var side: float = s.yaw + room.rng.randf_range(0.6, 1.4)
		spots.append(Vector2(s.pos.x, s.pos.z) + Vector2(sin(side), cos(side)) * 7.0)
	for at in spots:
		var ground := room.level_ground(at.x, at.y, 2.8)
		if ground == Vector3.INF:
			continue
		ground = ground.snappedf(0.01)
		var yaw := snappedf(room.rng.randf() * TAU, 0.01)
		var body := Kit.chest_body(ground, yaw)
		room.add_child(body)
		chests.append({"id": "chest_%d" % chests.size(), "pos": ground, "yaw": yaw, "how": room.rng.randi() % 4, "dc": 10 + room.rng.randi() % 7,
			"state": SHUT, "until": 0, "by": -1, "offer": [], "body": body})
	room.events.append(["chests", state()])


func state() -> Array:
	return chests.map(func(c: Dictionary) -> Array: return [c.id, c.pos.x, c.pos.y, c.pos.z, c.yaw, c.how, int(c.state == OPEN) + int(c.state == OPEN and c.offer.is_empty())])


func step() -> void:
	if not _placed and room.tick > 30:
		_place()
	for c in chests:
		if c.state != TURNING and c.state != PRISING or room.tick < c.until:
			continue
		if c.state == TURNING and not c.good:
			c.state = PRISING
			c.until = room.tick + PRISE
			room.arms._heard(c.pos, LOUD)
			if c.worst:
				_company(c.pos)
			continue
		c.state = OPEN
		room.events.append(["chest_open", c.id])
		var s: Room.Seat = room.seats[c.by]
		if s != null and s.connected and s.alive() and s.motor.pos.distance_to(c.pos) < RANGE + 1.5:
			_show(s, c)


## Whoever stands nearest comes to see what the noise is.
func _company(at: Vector3) -> void:
	var idle := room.hostiles.filter(func(h: Hostile) -> bool: return h.state != Hostile.State.DOWN)
	idle.sort_custom(func(a: Hostile, b: Hostile) -> bool: return a.global_position.distance_squared_to(at) < b.global_position.distance_squared_to(at))
	for h: Hostile in idle.slice(0, 2):
		if h.global_position.distance_to(at) < 120.0:
			h.wake()
			h.hear(at)


func find(id: String) -> Dictionary:
	for c in chests:
		if c.id == id:
			return c
	return {}


## "?" when the target is no chest.
func act(seat: Room.Seat, target: String, action: String, arg: String) -> String:
	if not target.begins_with("chest_"):
		return "?"
	var c := find(target)
	if c.is_empty():
		return "unknown"
	if seat.motor.mount != 0:
		return "mounted"
	if not WorldBuilder.can_reach(room.get_world_3d().direct_space_state, seat.motor.pos, c.pos + Vector3.UP * 0.5, RANGE):
		return "range"
	match action:
		"open":
			if c.state == OPEN:
				if c.offer.is_empty():
					return "unknown"
				_show(seat, c)
				return ""
			if c.state != SHUT:
				return "cooldown"
			_roll(seat, c)
			return ""
		"take":
			return _take(seat, c, arg)
	return "unknown"


func _roll(seat: Room.Seat, c: Dictionary) -> void:
	var die := room.rng.randi_range(1, 20)
	var hands := 0
	for s in room.seats:
		if s != null and s != seat and s.connected and s.alive() and s.motor.pos.distance_to(c.pos) < 7.0:
			hands += 1
	var bonus: int = Kit.of(seat.look, "rolls")[c.how] + mini(hands, 2)
	var total := die + bonus
	c.good = die == 20 or die > 1 and total >= c.dc
	c.worst = die == 1
	c.state = TURNING
	c.until = room.tick + TURN
	c.by = seat.id
	var free := Kit.RELICS.keys().filter(func(r: String) -> bool: return not seat.relics.has(r))
	var many := 1
	if c.good:
		many = 3 if die == 20 else (2 if total >= c.dc + 4 else 1)
	while c.offer.size() < many and not free.is_empty():
		c.offer.append(free.pop_at(room.rng.randi() % free.size()))
	room.events.append(["roll", seat.id, c.id, die, bonus, c.dc, int(c.good)])


func _show(seat: Room.Seat, c: Dictionary) -> void:
	room.tell(seat, "find", {"chest": c.id, "offer": c.offer, "have": seat.relics})


func _take(seat: Room.Seat, c: Dictionary, arg: String) -> String:
	var parts := arg.split("|")
	var want := parts[0]
	if c.state != OPEN or not c.offer.has(want) or seat.relics.has(want):
		return "unknown"
	var left := ""
	if seat.relics.size() >= Kit.CARRIED:
		left = parts[1] if parts.size() > 1 else ""
		if not seat.relics.has(left):
			return "full"
		seat.relics.erase(left)
	seat.relics.append(want)
	seat.motor.charms = Kit.charms(seat.relics)
	# The rest crumbles; what was put down stays for somebody else.
	c.offer = [left] if left != "" else []
	room.events.append(["relic", seat.id, want, left, c.id, int(left != "")])
	return ""
