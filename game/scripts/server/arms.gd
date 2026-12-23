class_name Arms
extends RefCounted
## Everything that is shot, thrown or swung, decided here. Things in the air are simulated at the shooter's own view of the world: a
## bolt remembers how far back its shooter was seeing and is tested against where the Still Ones were then.

const SWING_DELAY := 8  # ticks from the press to the blade arriving
const SWING_ARC := 0.42  # cosine of the half angle
const HEAD := 1.6


class Bolt:
	var id := 0
	var owner := -1  # seat, or -1
	var kind := {}
	var pos := Vector3.ZERO
	var vel := Vector3.ZERO
	var life := 0.0
	var lag := 0.0
	var power := 1.0
	var amount := 0
	var left := 0  # how many more it goes through
	var struck: Array[int] = []


var room: Room
var bolts: Array[Bolt] = []
var swings: Array[Array] = []  # [seat, tick, power]


func _init(in_room: Room) -> void:
	room = in_room


func clear() -> void:
	bolts.clear()
	swings.clear()


func fire(seat: Room.Seat) -> void:
	var kind := seat.weapon.kind()
	seat.stats.shots += 1
	if kind.how == "melee":
		swings.append([seat, room.tick + SWING_DELAY, seat.weapon.power, kind])
		room.events.append(["swing", seat.id, 2 if seat.weapon.power > 0.5 else (seat.weapon.chain + 2) % 3])
		_heard(seat.motor.pos, 14.0)
		return
	var space := room.get_world_3d().direct_space_state
	var left := seat.buttons & Config.B_LEFT_SHOULDER != 0
	var from := Aim.shoulder_point(space, seat.motor.pos, seat.yaw, left, seat.motor.mount)
	var dir := Aim.direction(seat.yaw, seat.pitch)
	if kind.how != "hit":
		_loose(seat, kind, from, dir)
		_heard(seat.motor.pos, 16.0 if kind.get("shaft") == "arrow" else 30.0)
		return
	if kind.spread > 0.0:
		dir = (dir + Vector3(room.rng.randfn(), room.rng.randfn(), room.rng.randfn()) * kind.spread).normalized()
	var reach: float = kind.range
	var hit := 0  # 0 nothing, 1 world, 2 hostile, 3 hostile head
	var wall := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + dir * reach, Config.LAYER_WORLD | Config.LAYER_LOOSE))
	if not wall.is_empty():
		reach = from.distance_to(wall.position)
		hit = 1
	var found := _first_hostile(from, dir, reach, room.tick - seat.render_tick, [])
	if not found.is_empty():
		reach = found.distance
		hit = 3 if found.head else 2
	var end := from + dir * reach
	room.events.append(["shot", seat.id, Room._r(end.x), Room._r(end.y), Room._r(end.z), hit, seat.weapon.id()])
	_heard(seat.motor.pos, 38.0)
	if not found.is_empty():
		_landed(seat.id)
		strike(found.h, seat.id, roundi(kind.damage * (HEAD if hit == 3 else 1.0)), hit == 3, dir * kind.push, kind.poise, end)
	elif hit == 1 and wall.collider is RigidBody3D:
		(wall.collider as RigidBody3D).apply_impulse(dir * kind.push * 5.0, end - wall.collider.global_position)
	elif hit == 1:
		room.hoard.struck(room.hoard.of_body(wall.collider), kind.damage, seat.id)
		room.caller.struck(wall.collider, kind.damage)


func _loose(seat: Room.Seat, kind: Dictionary, from: Vector3, dir: Vector3) -> void:
	var b := Bolt.new()
	b.owner = seat.id
	b.power = seat.weapon.power
	b.vel = dir * Weapon.speed(kind, b.power)
	b.amount = Weapon.damage(kind, b.power)
	b.lag = room.tick - seat.render_tick
	launch(b, kind, from)


func launch(b: Bolt, kind: Dictionary, from: Vector3) -> void:
	room._next_id += 1
	b.id = room._next_id
	b.kind = kind
	b.pos = from
	b.life = kind.range / maxf(b.vel.length(), 1.0)
	b.left = kind.get("pierce", 0)
	bolts.append(b)
	room.events.append(["loose", b.owner, b.id, Weapon.KINDS.find(kind), Room._r(from.x), Room._r(from.y), Room._r(from.z),
		Room._r(b.vel.x), Room._r(b.vel.y), Room._r(b.vel.z), snappedf(b.power, 0.01)])


func step() -> void:
	for s: Array in swings.duplicate():
		if room.tick >= s[1]:
			swings.erase(s)
			if s[0].alive():
				_swing(s[0], s[2], s[3])
	var space := room.get_world_3d().direct_space_state
	for b: Bolt in bolts.duplicate():
		b.vel.y -= b.kind.drop * Config.DT
		b.life -= Config.DT
		var move := b.vel * Config.DT
		var reach := move.length()
		var dir := move / maxf(reach, 0.0001)
		var end := -1  # 0 ran out, 1 world, 2 hostile
		var wall := space.intersect_ray(PhysicsRayQueryParameters3D.create(b.pos, b.pos + move, Config.LAYER_WORLD | Config.LAYER_LOOSE))
		if not wall.is_empty():
			reach = b.pos.distance_to(wall.position)
			end = 1
		var victim := -1
		while true:
			var found := _first_hostile(b.pos, dir, reach, b.lag, b.struck)
			if found.is_empty():
				break
			var at: Vector3 = b.pos + dir * found.distance
			victim = found.h.id
			if b.struck.is_empty():
				_landed(b.owner)
			b.struck.append(victim)
			if b.kind.has("blast") and b.power > 0.5:
				reach = found.distance
				end = 2
				break
			strike(found.h, b.owner, roundi(b.amount * (HEAD if found.head else 1.0)), found.head, dir * b.kind.push * lerpf(0.4, 1.0, b.power), b.kind.poise * lerpf(0.5, 1.0, b.power), at)
			_frost(found.h, b.kind, b.owner)
			if b.left <= 0:
				reach = found.distance
				end = 2
				break
			b.left -= 1
		b.pos += dir * reach
		if end < 0 and b.life <= 0.0:
			end = 0
		if end < 0:
			continue
		bolts.erase(b)
		if b.kind.has("blast") and b.power > 0.5:
			if burst(b.pos, b.kind.blast, b.amount, b.kind.push * 2.5, 60.0, b.owner, b.kind.get("slow", 0)) and b.struck.is_empty():
				_landed(b.owner)
			if end == 1:
				room.caller.struck(wall.collider, b.amount)
		elif end == 1 and wall.collider is RigidBody3D:
			(wall.collider as RigidBody3D).apply_impulse(dir * b.kind.push * 6.0, b.pos - wall.collider.global_position)
		elif end == 1:
			room.hoard.struck(room.hoard.of_body(wall.collider), b.amount, b.owner)
			room.caller.struck(wall.collider, b.amount)
			if b.kind.has("slow"):
				room.hoard.chilled(b.pos, 0.5, b.owner)
		room.events.append(["bolt_end", b.id, end, Room._r(b.pos.x), Room._r(b.pos.y), Room._r(b.pos.z), victim if end == 2 else -1])


## Everything near a point is hurt by how near it is, thrown outwards and chilled. True when anything was.
func burst(at: Vector3, radius: float, amount: int, push: float, poise: float, by: int, slow := 0) -> bool:
	var any := false
	for h in room.hostiles:
		if h.state == Hostile.State.DOWN or not h.active:
			continue
		var middle: Vector3 = h.global_position + Vector3.UP * h.spec.height * 0.5
		var d := maxf(middle.distance_to(at) - Hostile.girth(h.kind), 0.0)
		if d < radius:
			var share := 1.0 - 0.6 * d / radius
			strike(h, by, roundi(amount * share), false, Hostile._flat(middle - at).normalized() * push * share, poise * share, middle)
			h.chill = maxi(h.chill, cold(by, slow))
			any = true
	room.hoard.blast(at, radius, amount, by)
	if slow > 0:
		room.hoard.chilled(at, radius, by)
	if room.loose != null:
		room.loose.blow(at, radius * 1.3, push * 7.0)
	return any


## A shot or a swing counts as one hit, however many it goes through.
func _landed(by: int) -> void:
	if by >= 0 and by < room.seats.size() and room.seats[by] != null:
		room.seats[by].stats.hits += 1


func strike(h: Hostile, by: int, amount: int, head: bool, push: Vector3, poise: float, at: Vector3) -> void:
	if h.state == Hostile.State.DOWN:
		return
	var seat: Room.Seat = room.seats[by] if by >= 0 and by < room.seats.size() else null
	if seat != null:
		if seat.relics.has("railway_spike") and room.tick - seat.dashed < 3 * Config.TICK_RATE:
			amount = roundi(amount * 1.6)
		seat.dashed = -1000
		if seat.relics.has("wolf_tooth") and h.state in [Hostile.State.STAGGER, Hostile.State.FLOORED]:
			amount = roundi(amount * 1.35)
	if h.damage(amount, by, push, poise * (1.5 if head else 1.0)):
		if seat != null:
			seat.stats.downs += 1
		room.events.append(["npc_down", h.id, by, snappedf(push.x, 0.1), snappedf(push.y, 0.1), snappedf(push.z, 0.1)])
	else:
		room.events.append(["npc_hit", h.id, amount, Room._r(at.x), Room._r(at.y), Room._r(at.z), int(head)])


func _frost(h: Hostile, kind: Dictionary, by: int) -> void:
	if kind.has("slow"):
		h.chill = maxi(h.chill, cold(by, kind.slow))


## A Rime Ring makes what its bearer freezes stay frozen.
func cold(by: int, ticks: int) -> int:
	var seat: Room.Seat = room.seats[by] if by >= 0 and by < room.seats.size() else null
	return roundi(ticks * 1.5) if seat != null and seat.relics.has("rime_ring") else ticks


func _swing(seat: Room.Seat, power: float, kind: Dictionary) -> void:
	var ahead := Vector3.FORWARD.rotated(Vector3.UP, seat.yaw)
	var hit := false
	for h in room.hostiles:
		if h.state == Hostile.State.DOWN or not h.active:
			continue
		var to := h.position_at(room.tick - SWING_DELAY - seat.render_tick) - seat.motor.pos
		var flat := Vector3(to.x, 0, to.z)
		if flat.length() > kind.range + Hostile.girth(h.kind) - Hostile.RADIUS or absf(to.y) > 1.8 or flat.length() > 0.7 and flat.normalized().dot(ahead) < SWING_ARC:
			continue
		if not h._sees(seat.motor.pos):
			continue
		# What frost has slowed, an axe breaks.
		strike(h, seat.id, roundi(Weapon.damage(kind, power) * (1.4 if h.chill > 0 else 1.0)), false, (ahead + flat.normalized()).normalized() * kind.push * (1.8 if power > 0.5 else 1.0),
			kind.poise * (1.7 if power > 0.5 else 1.0), seat.motor.pos + flat * 0.8 + Vector3.UP * 1.2)
		hit = true
	if hit:
		_landed(seat.id)
	if room.loose != null:
		room.loose.blow(seat.motor.pos + ahead * 1.3 + Vector3.UP * 0.5, 1.5, 32.0)
	for c in room.hoard.chests:
		var to: Vector3 = c.pos - seat.motor.pos
		if to.length() < kind.range and Hostile._flat(to).normalized().dot(ahead) > SWING_ARC:
			room.hoard.struck(c, Weapon.damage(kind, power), seat.id)
	if not hit:
		var from := seat.motor.pos + Vector3.UP * 1.1
		var wall := room.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + Aim.direction(seat.yaw, seat.pitch) * 1.9, Config.LAYER_WORLD))
		if not wall.is_empty():
			room.events.append(["chip", Room._r(wall.position.x), Room._r(wall.position.y), Room._r(wall.position.z)])
			room.caller.struck(wall.collider, Weapon.damage(kind, power))


func _first_hostile(from: Vector3, dir: Vector3, reach: float, lag: float, skip: Array[int]) -> Dictionary:
	var best := {}
	for h in room.hostiles:
		if h.state == Hostile.State.DOWN or not h.active or h.id in skip:
			continue
		var then := h.position_at(lag)
		var distance := Aim.ray_capsule(from, dir, then, Hostile.girth(h.kind) + 0.1, h.spec.height)
		if distance < reach:
			reach = distance
			best = {"h": h, "distance": distance, "head": from.y + dir.y * distance > then.y + h.spec.height - 0.42}
	return best


func _heard(at: Vector3, reach: float) -> void:
	room.noise.append([at, room.tick + 30])
	room.first.sound(at, reach)
	for h in room.hostiles:
		if h.active and h.global_position.distance_to(at) < reach:
			h.hear(at)
