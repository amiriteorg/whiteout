class_name Hoard
## Old chests and what lies in them. Nothing is left to luck: each is shut in one of four ways, and each way has its quiet answers and a
## loud one. Anybody can force any of them; whoever does it quietly finds more, and nobody hears.
##   frozen  warmth beside it (a burning lantern, a hearth), or hands that know cold; blows break it
##   locked  fine fingers; blows break it
##   runes   Echo Sight close by, a clear bell, or eyes that can read them
##   hums    two people touching it together, anything cold, or somebody it trusts; forced, it calls

enum { SHUT, WORKING, OPEN }
enum { FROZEN, LOCKED, RUNES, HUMS }
## What is being done to it, as clients are told.
enum { NOTHING, HANDS, FORCE, TOUCH, WARM, BLOWS }

const RANGE := 3.0
const QUIET := 2 * Config.TICK_RATE  # for hands that know how
const PRISE := 7 * Config.TICK_RATE  # for everybody else, by force
const TOUCH_WAIT := 4 * Config.TICK_RATE  # a humming one waits this long for a second hand
const THAW := 5 * Config.TICK_RATE
const WARMTH := 3.0
const TOUGH := 90  # what blows have to add up to
const SIGHT_NEAR := 6.0
const LOUD := 48.0
const IN_VALLEY := 5
const BEYOND := 5
const FAR_OFF := 4  # and these in the wide land round the valley, of those the map has places for
## Where they may stand in the valley; five of these every game.
const ANCHORS := [[20, 110], [-130, 86], [-104, -74], [116, -24], [90, -130], [-106, -96], [152, 62], [146, -142]]

var room: Room
var chests: Array[Dictionary] = []  # {id, pos, yaw, how, state, way, since, until, by, hands, thaw, cracks, offer, body}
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
	var tonight := room.rng.randi() % 4  # every night has some of each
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
	var wide := room.world.chests.duplicate()
	for i in mini(FAR_OFF, wide.size()):
		var a: Array = wide.pop_at(hash([room.tonight, i]) % wide.size())
		spots.append(Vector2(a[0], a[1]))
	for at in spots:
		var ground := room.level_ground(at.x, at.y, 2.8)
		if ground == Vector3.INF:
			continue
		ground = ground.snappedf(0.01)
		var yaw := snappedf(room.rng.randf() * TAU, 0.01)
		var body := Kit.chest_body(ground, yaw)
		room.add_child(body)
		chests.append({"id": "chest_%d" % chests.size(), "pos": ground, "yaw": yaw, "how": (chests.size() + tonight) % 4,
			"state": SHUT, "way": NOTHING, "until": 0, "by": -1, "hands": [], "thaw": 0, "cracks": 0, "offer": [], "body": body})
	room.events.append(["chests", state()])


## The ice gives this one up already open. Leave the choice to the people at the lid,
## including anybody with a full pack. Never replace a carried relic for them.
func unearth(at: Vector3) -> void:
	var body := Kit.chest_body(at, 0)
	room.add_child(body)
	var offer := []
	for id: String in ["owl_feather", "rime_ring", "moth_lantern", "stone_eye", "ember_heart"]:
		if room.seats.any(func(s: Room.Seat) -> bool: return s != null and s.connected and id not in s.relics):
			offer.append(id)
			if offer.size() == 2:
				break
	chests.append({"id": "chest_ice", "pos": at, "yaw": 0.0, "how": FROZEN, "state": OPEN, "offer": offer, "body": body})
	room.events.append(["chest_rise", state().back()])


func state() -> Array:
	return chests.map(func(c: Dictionary) -> Array: return [c.id, c.pos.x, c.pos.y, c.pos.z, c.yaw, c.how, int(c.state == OPEN) + int(c.state == OPEN and c.offer.is_empty())])


func step() -> void:
	if not _placed and room.tick > 30:
		_place()
	for c in chests:
		if c.state == OPEN:
			continue
		if c.how == FROZEN:
			_warm(c)
		if c.state != WORKING:
			continue
		var s: Room.Seat = room.seats[c.by]
		if s == null or not s.connected or not s.alive() or s.motor.pos.distance_to(c.pos) > RANGE + 1.0:
			c.state = SHUT
			_tell(c, NOTHING, 0.0, 0)
		elif room.tick >= c.until:
			if c.way == TOUCH:
				_force(c, s)  # nobody came
			else:
				_open(c, s, c.way == HANDS)


func _warm(c: Dictionary) -> void:
	var by: Room.Seat = null
	for s in room.seats:
		if s != null and s.connected and room.lit(s) and s.motor.pos.distance_to(c.pos) < WARMTH:
			by = s
	var before: int = c.thaw
	var warm: bool = by != null or room.spells.warms(c.pos)
	c.thaw = clampi(c.thaw + (1 if warm else -1), 0, THAW)
	if c.thaw >= THAW:
		_open(c, by, true)
	elif c.state == SHUT and (c.thaw > before and (c.way != WARM or before == 0) or c.thaw < before and c.way == WARM):
		_tell(c, WARM if warm else NOTHING, float(c.thaw) / THAW, THAW - c.thaw)


## Whoever stands nearest comes to see what the noise is.
func _company(at: Vector3) -> void:
	var idle := room.hostiles.filter(func(h: Hostile) -> bool: return h.state != Hostile.State.DOWN and not h.parked)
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
			return _touch(seat, c)
		"take":
			return _take(seat, c, arg)
	return "unknown"


func _touch(seat: Room.Seat, c: Dictionary) -> String:
	if c.state == WORKING:
		if c.hands.has(seat.id):
			return "cooldown"
		c.hands.append(seat.id)
		if c.way == TOUCH:
			_open(c, seat, true)
		elif c.way == FORCE:  # two at it are twice as quick
			c.until = room.tick + (c.until - room.tick) / 2
			_tell(c, FORCE, 0.5, c.until - room.tick)
		return ""
	c.state = WORKING
	c.by = seat.id
	c.hands = [seat.id]
	if int(Kit.of(seat.look, "opens")) == c.how:
		c.until = room.tick + QUIET
		_tell(c, HANDS, 0.0, QUIET)
	elif c.how == HUMS:
		c.until = room.tick + TOUCH_WAIT
		_tell(c, TOUCH, 0.0, TOUCH_WAIT)
	else:
		_force(c, seat)
	return ""


func _force(c: Dictionary, seat: Room.Seat) -> void:
	var ticks := roundi(PRISE * float(Kit.of(seat.look, "force")))
	c.until = room.tick + ticks
	_tell(c, FORCE, 0.0, ticks)
	room.arms._heard(c.pos, LOUD)
	if c.how == HUMS:
		_company(c.pos)


## `way` and how far along it is, 0..1, and how many ticks the rest takes: the client draws the rest by itself.
func _tell(c: Dictionary, way: int, share: float, ticks: int) -> void:
	c.way = way
	room.events.append(["chest_at", c.id, way, snappedf(share, 0.01), snappedf(ticks * Config.DT, 0.01), int(c.by) if c.state == WORKING else -1])


func _open(c: Dictionary, seat: Room.Seat, quiet: bool) -> void:
	c.state = OPEN
	c.way = NOTHING
	var has: Array = seat.relics if seat != null else []
	var free := Kit.RELICS.keys().filter(func(r: String) -> bool: return not has.has(r))
	while c.offer.size() < (2 if quiet else 1) and not free.is_empty():
		c.offer.append(free.pop_at(room.rng.randi() % free.size()))
	room.events.append(["chest_open", c.id, int(quiet)])
	room.seven.light("chest", seat)
	if seat != null and seat.connected and seat.alive() and seat.motor.mount == 0 and seat.motor.pos.distance_to(c.pos) < RANGE + 1.5:
		_show(seat, c)


## A blow, a bolt or a bullet on one of them. Ice and iron give way in the end; runes and what hums don't care.
func struck(c: Dictionary, amount: int, by: int) -> void:
	if c.is_empty() or c.state == OPEN or not c.how in [FROZEN, LOCKED] or by < 0 or by >= room.seats.size():
		return
	c.cracks += amount
	room.arms._heard(c.pos, LOUD)
	if c.cracks >= TOUGH:
		_open(c, room.seats[by], false)
	elif c.state == SHUT:
		_tell(c, BLOWS, float(c.cracks) / TOUGH, 0)


## Cold on one that hums stills it.
func chilled(at: Vector3, reach: float, by: int) -> void:
	for c in chests:
		if c.how == HUMS and c.state != OPEN and c.pos.distance_to(at) < reach + 0.6:
			_open(c, room.seats[by] if by >= 0 and by < room.seats.size() else null, true)


## Echo Sight close by, or a clear bell, and the runes give up what they say.
func read(at: Vector3, reach: float, seat: Room.Seat) -> void:
	for c in chests:
		if c.how == RUNES and c.state != OPEN and c.pos.distance_to(at) < reach:
			_open(c, seat, true)


func blast(at: Vector3, radius: float, amount: int, by: int) -> void:
	for c in chests:
		if c.pos.distance_to(at) < radius + 0.4:
			struck(c, amount, by)


func of_body(body: Object) -> Dictionary:
	for c in chests:
		if c.body == body:
			return c
	return {}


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
