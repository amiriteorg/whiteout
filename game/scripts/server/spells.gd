class_name Spells
extends RefCounted
## What the spells of the party do. The room asks this for eyes that never blink, bodies that aren't there, and air that rises.

const DECOY := 1000  # ids of things hunted in place of a player start here
const LENS_TIME := 14 * Config.TICK_RATE
const LENS_REACH := 16.0
const DOUBLE_TIME := 8 * Config.TICK_RATE
const DOUBLE_RUN := 150
const VANISH := 150  # ticks in which whoever cast it is not looked for
const WOLF_TIME := 25 * Config.TICK_RATE
const WOLF_SPEED := 9.5
const WOLF_STARE := 8.0
const AIR_TIME := 14 * Config.TICK_RATE
const AIR_RADIUS := 4.5
const AIR_HEIGHT := 34.0
const CLOAK_TIME := 4 * Config.TICK_RATE
const BOOST_REACH := 2.4
const WAKE_REACH := 12.0
const THUNDER_REACH := 7.5
const LINE_REACH := 1.8
const HEARTH_TIME := 10 * Config.TICK_RATE
const HEARTH_RADIUS := 5.0
const HEARTH_EVERY := 8  # ticks for each point it mends
const BELL_REACH := 13.0

enum Act { STAND, RUN, BITE, HOWL }

var room: Room
var lenses: Array[Dictionary] = []  # {id, pos, yaw, until}
var helpers: Array[Dictionary] = []  # {id, kind "wolf"|"double", owner, pos, yaw, until, act, ...}
var columns: Array[Dictionary] = []  # {pos, until, owner, cloak}
var hearths: Array[Dictionary] = []  # {pos, until}


func _init(in_room: Room) -> void:
	room = in_room


func clear() -> void:
	lenses.clear()
	helpers.clear()
	columns.clear()
	hearths.clear()


func cast(seat: Room.Seat, spell: String) -> void:
	var at := seat.motor.pos
	var ahead := Vector3.FORWARD.rotated(Vector3.UP, seat.yaw)
	match spell:
		"bloom":
			room._bloom(seat)
		"veil":
			room.veils.append({"pos": at, "until": room.tick + Room.VEIL_TIME, "owner": seat})
			room.events.append(_veil_event(room.veils[-1]))
			_pair(seat, room.veils[-1], columns, false)
		"frostline":
			seat.line = {}
		"lens":
			var from := at + Vector3.UP * Config.PIVOT_HEIGHT
			var dir := Aim.direction(seat.yaw, seat.pitch)
			var hit := room.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + dir * 9.0, Config.LAYER_WORLD))
			var where: Vector3 = from + dir * 9.0 if hit.is_empty() else hit.position - dir * 0.4
			var ground := room._ground(where + Vector3.UP * 0.5, 12.0)
			if ground != Vector3.INF:
				where.y = maxf(ground.y + 1.7, minf(where.y, ground.y + 3.0))
			lenses.append({"id": _id(), "pos": where, "yaw": seat.yaw, "until": room.tick + LENS_TIME})
			if lenses.size() > 6:
				lenses[0].until = 0
			room.events.append(["lens", seat.id, lenses[-1].id, Room._r(where.x), Room._r(where.y), Room._r(where.z), LENS_TIME / 60.0])
		"double":
			var id := _id()
			helpers.append({"id": id, "kind": "double", "owner": seat.id, "pos": at, "yaw": seat.yaw + PI, "until": room.tick + DOUBLE_TIME, "act": Act.RUN,
				"dir": ahead, "stop": room.tick + DOUBLE_RUN})
			seat.unseen_until = room.tick + VANISH
			for h in room.hostiles:
				if h.target_id == seat.id:
					h.target_id = DECOY + id
			room.events.append(["double", seat.id, id])
		"thunder":
			seat.grace_until = 0
			room.arms.burst(at + Vector3.UP * 0.8, THUNDER_REACH, 45, 11.0, 130.0, seat.id)
			room.caller.rung(at, THUNDER_REACH)
			room.events.append(["thunder", seat.id, Room._r(at.x), Room._r(at.y), Room._r(at.z)])
		"wolf":
			for h in helpers:
				if h.kind == "wolf" and h.owner == seat.id:
					h.until = 0
			helpers.append({"id": _id(), "kind": "wolf", "owner": seat.id, "pos": room.beside(seat, ahead * 2.0), "yaw": seat.yaw + PI, "until": room.tick + WOLF_TIME, "act": Act.HOWL,
				"busy": 50, "prey": -1})
			room.events.append(["wolf", seat.id, helpers[-1].id])
		"hearth":
			var stones := _ground_at(at + ahead * 1.6, at)
			hearths.append({"pos": stones, "until": room.tick + HEARTH_TIME})
			room.events.append(["hearth", seat.id, Room._r(stones.x), Room._r(stones.y), Room._r(stones.z), HEARTH_RADIUS, HEARTH_TIME / 60.0])
		"bell":
			# Whatever they were about to do, they don't. It rings through walls; the ones asleep sleep on.
			room.events.append(["bell", seat.id, Room._r(at.x), Room._r(at.y), Room._r(at.z), BELL_REACH])
			room.hoard.read(at, BELL_REACH, seat)
			room.caller.rung(at, BELL_REACH)
			for h in room.hostiles:
				if h.active and not h.state in [Hostile.State.DOWN, Hostile.State.STILL] and h.global_position.distance_to(at) < BELL_REACH:
					room.arms.strike(h, seat.id, 6, false, Hostile._flat(h.global_position - at).normalized() * 2.5, h.spec.poise * 1.1, h.global_position + Vector3.UP)
		"updraft":
			var base := _ground_at(at + ahead * 3.5, at)
			columns.append({"pos": base, "until": room.tick + AIR_TIME, "owner": seat, "cloak": 0})
			room.events.append(_air_event(columns[-1]))
			_pair(seat, columns[-1], room.veils, true)
			for h in room.hostiles:
				if h.active and Hostile._flat(h.global_position - base).length() < AIR_RADIUS:
					room.arms.strike(h, seat.id, 12, false, Hostile._flat(h.global_position - base).normalized() * 8.0, 200.0, h.global_position + Vector3.UP)


func _ready_to_help(s: Room.Seat) -> bool:
	return s != null and s.connected and s.alive() and not s.escaped and not room.caller.holds(s)


func _clear(a: Vector3, b: Vector3) -> bool:
	var ray := PhysicsRayQueryParameters3D.create(a + Vector3.UP, b + Vector3.UP, Config.LAYER_WORLD)
	return room.get_world_3d().direct_space_state.intersect_ray(ray).is_empty()


func _in_wake(m: PlayerMotor.MotorState, lead: PlayerMotor.MotorState) -> bool:
	var to := lead.pos - m.pos
	var heading := lead.vel.normalized()
	var along := heading.dot(to)
	return along >= 1.0 and along <= WAKE_REACH and (to - heading * along).length_squared() <= 9.0 \
		and heading.dot(m.vel.normalized()) > 0.8 and _clear(m.pos, lead.pos)


func _hands_free(s: Room.Seat) -> bool:
	if s.thread != "" or room.first.holder == s.id:
		return false
	if room.first.state == First.UP:
		for stone in room.first.stones:
			if stone.struck and not stone.bound and s.motor.pos.distance_to(stone.pos) < First.NEAR:
				return false
	return true


func _can_catch(s: Room.Seat, lead: Room.Seat) -> bool:
	return s != lead and _ready_to_help(s) and s.below == lead.below and s.motor.flying and not s.motor.mount \
		and not s.motor.stun and not s.motor.tailwind and s.motor.aid == PlayerMotor.Aid.WAKE \
		and _hands_free(s) and _in_wake(s.motor, lead.motor)


## Only the motor can report a paid wing dash. A friend's push never counts as one.
func share_dash(lead: Room.Seat) -> void:
	if not _ready_to_help(lead) or not lead.motor.flying or lead.motor.mount or lead.motor.stun or not _hands_free(lead):
		return
	for s in room.seats:
		if _can_catch(s, lead):
			s.motor.tailwind = PlayerMotor.TAILWIND_TICKS
			room.events.append(["tailwind", lead.id, s.id])


## Check each command against the other players in the room. No client chooses a partner or grants lift.
func assist(seat: Room.Seat) -> PlayerMotor.Aid:
	var m := seat.motor
	if m.tailwind and not _hands_free(seat):
		m.tailwind = 0
	if not _ready_to_help(seat) or m.mount or m.stun or not (m.flying or m.grounded):
		return PlayerMotor.Aid.NONE
	for other in room.seats:
		# Most commands are on foot with nobody bracing. Check the button before the partner's full state.
		if other == null or other == seat or (not m.flying and not other.buttons & Config.B_SLIDE):
			continue
		if not _ready_to_help(other) or other.below != seat.below:
			continue
		var lead := other.motor
		if lead.mount or lead.stun or lead.flying != m.flying:
			continue
		if m.flying:
			if _in_wake(m, lead):
				return PlayerMotor.Aid.WAKE
		elif lead.grounded and not lead.sliding and lead.vel.length_squared() < 0.36 \
				and absf(lead.pos.y - m.pos.y) < 0.8 and m.pos.distance_to(lead.pos) <= BOOST_REACH and _clear(m.pos, lead.pos):
			return PlayerMotor.Aid.BOOST
	return PlayerMotor.Aid.NONE


## The wind carries the veil out of the dome. Either caster may go first.
func _partner(seat: Room.Seat, at: Vector3, fields: Array[Dictionary]) -> Dictionary:
	for field in fields:
		var other: Room.Seat = field.get("owner")
		if other != seat and _ready_to_help(other) and field.until > room.tick and field.get("cloak", 0) <= room.tick \
				and at.distance_to(field.pos) <= Room.VEIL_RADIUS and _clear(at, field.pos):
			return field
	return {}


func _pair(seat: Room.Seat, fresh: Dictionary, fields: Array[Dictionary], air: bool) -> void:
	if not _ready_to_help(seat):
		return
	var partner := _partner(seat, fresh.pos, fields)
	if partner.is_empty():
		return
	var column := fresh if air else partner
	column.cloak = mini(fresh.until, partner.until)
	room.events.append(_cloak_event(column))


func _air_event(c: Dictionary) -> Array:
	return ["air", c.owner.id, Room._r(c.pos.x), Room._r(c.pos.y), Room._r(c.pos.z), AIR_RADIUS, AIR_HEIGHT, (c.until - room.tick) * Config.DT]


func _veil_event(v: Dictionary) -> Array:
	return ["veil", v.owner.id, Room._r(v.pos.x), Room._r(v.pos.y), Room._r(v.pos.z), (v.until - room.tick) * Config.DT]


func _cloak_event(c: Dictionary) -> Array:
	return ["snowcloak", Room._r(c.pos.x), Room._r(c.pos.y), Room._r(c.pos.z), AIR_RADIUS, AIR_HEIGHT, (c.cloak - room.tick) * Config.DT]


## Rejoining clears the client's spell effects. Restore the wind the motor will be flying through.
func wind_events() -> Array:
	var out := []
	for c in columns:
		if c.until > room.tick:
			out.append(_air_event(c))
			if c.cloak > room.tick:
				out.append(_cloak_event(c))
	for v in room.veils:
		if v.has("owner") and v.until > room.tick:
			out.append(_veil_event(v))
	return out


func cloaks(seat: Room.Seat) -> bool:
	for c in columns:
		if c.cloak <= room.tick:
			continue
		var offset: Vector3 = seat.motor.pos - c.pos
		if offset.y >= -1.0 and offset.y <= AIR_HEIGHT and Vector2(offset.x, offset.z).length() < AIR_RADIUS:
			seat.unseen_until = maxi(seat.unseen_until, room.tick + CLOAK_TIME)
			return true
	return false


func offer(seat: Room.Seat) -> String:
	var m := seat.motor
	if not _ready_to_help(seat) or m.mount or m.stun:
		return ""
	if m.aid == PlayerMotor.Aid.BOOST and m.grounded:
		return "jump"
	if m.aid == PlayerMotor.Aid.WAKE and m.flying:
		return "wake"
	if m.flying and m.dash == 0 and m.breath >= PlayerMotor.COST_DASH * float(Kit.of(m.who, "dash")) and _hands_free(seat):
		for friend in room.seats:
			if _can_catch(friend, seat):
				return "lead"
	if m.cast == 0 and m.breath >= Kit.spell(seat.look, true).cost:
		match Kit.spell_id(seat.look, true):
			"veil":
				if not _partner(seat, m.pos, columns).is_empty():
					return "veil"
			"updraft":
				if not room.veils.is_empty():
					var base := _ground_at(m.pos + Vector3.FORWARD.rotated(Vector3.UP, seat.yaw) * 3.5, m.pos)
					if not _partner(seat, base, room.veils).is_empty():
						return "air"
	for other in room.seats:
		if other == seat or not _ready_to_help(other) or other.motor.mount or other.below != seat.below:
			continue
		var d := m.pos.distance_to(other.motor.pos)
		if m.flying and other.motor.flying and d < 22.0 and _clear(m.pos, other.motor.pos):
			return "follow"
		if m.grounded and other.motor.grounded and m.vel.length_squared() < 0.36 and d <= BOOST_REACH \
				and not seat.buttons & Config.B_SLIDE and _clear(m.pos, other.motor.pos):
			return "brace"
	return ""


func step() -> void:
	for l: Dictionary in lenses.duplicate():
		if room.tick >= l.until:
			lenses.erase(l)
			room.events.append(["lens_end", l.id])
	columns = columns.filter(func(c: Dictionary) -> bool: return c.until > room.tick)
	hearths = hearths.filter(func(f: Dictionary) -> bool: return f.until > room.tick)
	if room.tick % HEARTH_EVERY == 0:
		for s in room.seats:
			if s != null and s.alive() and s.hp < s.full() and warms(s.motor.pos):
				s.hp += 1
	for h: Dictionary in helpers.duplicate():
		if room.tick >= h.until or room.seats[h.owner] == null:
			dispel(h)
		elif h.kind == "double":
			_run_double(h)
		else:
			_run_wolf(h)
	for s in room.seats:
		if s != null and s.line != null:
			_cut_line(s)


## Bodies the Still Ones will take for a player: id -> feet.
func bait() -> Dictionary:
	var out := {}
	for h in helpers:
		if h.kind == "double":
			out[DECOY + int(h.id)] = h.pos
	return out


## A blow that was meant for a player lands on a copy: it breaks and leaves frost.
func broke(target: int) -> void:
	for h: Dictionary in helpers.duplicate():
		if DECOY + int(h.id) == target:
			dispel(h)
			room.arms.burst(h.pos + Vector3.UP, 3.2, 12, 4.0, 40.0, h.owner, 150)


func dispel(h: Dictionary) -> void:
	helpers.erase(h)
	room.events.append(["helper_end", h.id, Room._r(h.pos.x), Room._r(h.pos.y), Room._r(h.pos.z)])


## True within the light of a hearth. Two of them mend no faster than one.
func warms(at: Vector3) -> bool:
	return hearths.any(func(f: Dictionary) -> bool: return f.pos.distance_to(at) < HEARTH_RADIUS)


## True when a lens or the wolf is looking at this point.
func watches(at: Vector3) -> bool:
	for h in helpers:
		if h.kind == "wolf" and h.pos.distance_to(at) < WOLF_STARE:
			return true
	for l in lenses:
		if l.pos.distance_to(at) < LENS_REACH and room.get_world_3d().direct_space_state.intersect_ray(
				PhysicsRayQueryParameters3D.create(l.pos, at, Config.LAYER_WORLD)).is_empty():
			return true
	return false


func _cut_line(s: Room.Seat) -> void:
	if s.motor.dash <= 0:
		s.line = null
		return
	room.hoard.chilled(s.motor.pos, LINE_REACH, s.id)
	for h in room.hostiles:
		if h.state == Hostile.State.DOWN or not h.active or s.line.has(h.id) or h.global_position.distance_to(s.motor.pos) > LINE_REACH:
			continue
		s.line[h.id] = true
		s.grace_until = 0
		h.chill = maxi(h.chill, room.arms.cold(s.id, 200))
		room.arms.strike(h, s.id, 34, false, s.motor.vel.normalized() * 2.0, 45.0, h.global_position + Vector3.UP * 1.1)


func _run_double(h: Dictionary) -> void:
	h.act = Act.STAND
	if room.tick < h.stop:
		var next := _walk(h.pos, h.dir * PlayerMotor.RUN * Config.DT)
		if next != Vector3.INF:
			h.pos = next
			h.act = Act.RUN


func _run_wolf(w: Dictionary) -> void:
	w.busy = maxi(w.busy - 1, 0)
	if w.busy > 0:
		return
	var owner: Room.Seat = room.seats[w.owner]
	var prey: Hostile = null
	var reach := 26.0
	for h in room.hostiles:
		if h.active and not h is Listener and not h is Drifter and not h.state in [Hostile.State.DOWN, Hostile.State.STILL]:
			var d: float = h.global_position.distance_to(w.pos)
			if d < reach and h.global_position.distance_to(owner.motor.pos) < 34.0:
				reach = d
				prey = h
	var goal: Vector3 = prey.global_position if prey != null else owner.motor.pos + Vector3(cos(owner.yaw), 0, -sin(owner.yaw)) * 2.2
	var to := Hostile._flat(goal - w.pos)
	if w.pos.distance_to(owner.motor.pos) > 45.0:
		w.pos = room.beside(owner, Vector3(1.5, 0, 0))
		return
	if prey != null and to.length() < 1.9 and absf(prey.global_position.y - w.pos.y) < 1.6 and _clear(w.pos, prey.global_position):
		w.yaw = atan2(to.x, to.z)
		w.act = Act.BITE
		w.busy = 70
		room.arms.strike(prey, w.owner, 24, false, to.normalized() * 3.0, 62.0, prey.global_position + Vector3.UP)
		return
	if to.length() < 1.2:
		w.act = Act.STAND
		return
	var speed := WOLF_SPEED if prey != null or to.length() > 7.0 else 3.4
	for turn: float in [0.0, 0.5, -0.5, 1.1, -1.1]:
		var dir := to.normalized().rotated(Vector3.UP, turn)
		var next := _walk(w.pos, dir * speed * Config.DT, 1.1)
		if next != Vector3.INF:
			w.pos = next
			w.yaw = rotate_toward(w.yaw, atan2(dir.x, dir.z), 9.0 * Config.DT)
			w.act = Act.RUN
			return
	w.act = Act.STAND


## One step over the ground, or INF when something is in the way.
func _walk(from: Vector3, by: Vector3, feel := 0.6) -> Vector3:
	var chest := from + Vector3.UP * 0.8
	var space := room.get_world_3d().direct_space_state
	if not space.intersect_ray(PhysicsRayQueryParameters3D.create(chest, chest + by.normalized() * feel, Config.LAYER_WORLD)).is_empty():
		return Vector3.INF
	var ground := room._ground(from + by + Vector3.UP * 0.9, 2.4)
	if ground == Vector3.INF or not room.senses.clear_step(from, ground, 0.21, 0.6) or not room.senses.room_for(from, ground, 0.21):
		return Vector3.INF
	return ground


func _ground_at(at: Vector3, otherwise: Vector3) -> Vector3:
	var ground := room._ground(at + Vector3.UP * 3.0, 9.0)
	return ground if ground != Vector3.INF else otherwise


func _id() -> int:
	room._next_id += 1
	return room._next_id


func snapshot(near: Vector3) -> Array:
	var out := []
	for h in helpers:
		if h.pos.distance_to(near) < Room.NPC_RANGE:
			out.append([h.id, h.kind, Room._r(h.pos.x), Room._r(h.pos.y), Room._r(h.pos.z), Room._r(h.yaw), h.act, h.owner])
	return out
