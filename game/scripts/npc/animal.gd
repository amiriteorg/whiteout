class_name Animal
extends RefCounted
## One creature with a mind: needs that grow, senses, a memory of who and where frightened it, trust in each player, and kin.
## Ten times a second it scores everything it could do and does what matters most to it, with some reluctance to change its mind.
## No bodies: position follows the ground with a whisker for steering and a sweep for clearance. Ordinary wildlife is never a combat target.

enum State { IDLE, GRAZE, WALK, RUN, LOOK, FLY, SOAR, PERCH, HOWL, BOW, CROUCH, PROWL, LEAP, STAND, RISE, BLOCK, SLAM, RUBBLE, SWIM, BREACH,
	VANISH, DRIFT, GLIDE, RIDDEN, STAMP, GROWL, HIDDEN, DIVE, BITE, LIMP }

const SPECS := {
	"reindeer": {"walk": 1.3, "run": 8.5, "fear": 11.0, "calm": 7.0, "herd": 14.0, "size": 1.0, "prey_of": ["wolf", "snow_leopard"]},
	"fox": {"walk": 1.5, "run": 7.5, "fear": 6.0, "calm": 4.0, "herd": 0.0, "size": 0.4, "hunts": ["hare", "ptarmigan"]},
	"hare": {"walk": 1.0, "run": 9.0, "fear": 9.0, "calm": 3.0, "herd": 0.0, "size": 0.3, "prey_of": ["wolf", "fox", "snow_leopard"]},
	"wolf": {"walk": 1.6, "run": 8.0, "fear": 5.0, "calm": 5.0, "herd": 12.0, "size": 0.7, "hunts": ["hare", "reindeer"]},
	"raven": {"walk": 0.4, "run": 9.0, "fear": 8.0, "calm": 14.0, "herd": 18.0, "size": 0.2, "wings": true},
	"ptarmigan": {"walk": 0.5, "run": 8.0, "fear": 5.0, "calm": 9.0, "herd": 5.0, "size": 0.2, "wings": true, "prey_of": ["fox", "snow_leopard"]},
	"musk_ox": {"walk": 1.2, "run": 6.0, "fear": 7.0, "calm": 12.0, "herd": 9.0, "size": 1.2, "stands": true, "prey_of": ["wolf"]},
	"snow_leopard": {"walk": 1.05, "run": 7.5, "stalk": 1.1, "fear": 5.0, "calm": 9.0, "herd": 0.0, "size": 0.7, "growls": 9.0, "hunts": ["hare", "ptarmigan", "reindeer"]},
	"stoat": {"walk": 0.55, "run": 3.6, "fear": 4.0, "calm": 2.5, "herd": 0.0, "size": 0.15, "rears": true, "prey_of": ["fox"]},
	"snowy_owl": {"walk": 0.4, "run": 8.0, "fear": 9.0, "calm": 26.0, "herd": 0.0, "size": 0.3, "wings": true, "roosts": true},
	"eagle": {"walk": 9.0, "run": 12.0, "fear": 0.0, "calm": 0.0, "herd": 0.0, "size": 0.4},
}
const STEP := Senses.STEP
const GATHERS_SPEED := 14.0  # metres a second, every second: nothing with legs is at a gallop at once
## Who lives in the valley besides those the map itself puts down: [x, height to look down from, z, radius].
const RESIDENTS := {
	"stoat": [[22, 40, 104, 12.0], [-74, 40, 96, 12.0], [96, 24, -40, 14.0]],
	"snowy_owl": [[-96, 40, 40, 18.0], [60, 40, 120, 18.0]],
	"snow_leopard": [[130, 50, -96, 26.0]],
}

var id := 0
var kind := ""
var spec: Dictionary
var home := Vector3.ZERO
var radius := 20.0
var pos := Vector3.ZERO
var yaw := 0.0
var state := State.IDLE
var timer := 0.0
var goal := Vector3.ZERO
var guide := false  # leading players to something

# The mind
var doing := &"rest"
var hunger := 0.0
var tired := 0.0
var fear := 0.0
var bold := 0.5  # temperament, different in each one
var trust := {}  # player id -> 0..1, earned by being near without frightening it
var friend := -1  # the player it has chosen; Friends does its thinking from then on
var rider := -1
var scares: Array[Array] = []  # [place, seconds it stays bad]
var quarry: Animal
var _rng: RandomNumberGenerator
var _angle := 0.0
var _turn := 1.0
var _blocked := 0.0
var _pace := 0.0  # how fast it is going, on foot


func _init(new_id: int, new_kind: String, area: Array, rng: RandomNumberGenerator) -> void:
	id = new_id
	kind = new_kind
	spec = SPECS.get(new_kind, {})
	_rng = rng
	home = Vector3(area[0], area[1], area[2])
	radius = area[3] if area.size() > 3 else 20.0
	var a := rng.randf() * TAU
	pos = home + Vector3(cos(a), 0, sin(a)) * radius * sqrt(rng.randf())
	yaw = rng.randf() * TAU
	timer = rng.randf() * 4.0
	hunger = rng.randf()
	tired = rng.randf() * 0.5
	bold = rng.randf()
	_angle = a
	_turn = 1.0 if rng.randf() < 0.5 else -1.0
	if kind == "eagle":
		state = State.SOAR


func rideable() -> bool:
	return friend >= 0 and rider < 0 and Beasts.TABLE[kind].mount > 0


func mount_by(player: int) -> void:
	rider = player
	state = State.RIDDEN


func set_down(at: Vector3, facing: float) -> void:
	rider = -1
	pos = at
	yaw = facing
	doing = &"rest"
	state = State.IDLE
	timer = 4.0
	_pace = 0.0


func think(s: Senses) -> void:
	timer -= STEP
	if kind == "eagle":
		_soar()
		return
	hunger = minf(hunger + STEP * 0.012, 1.0)
	tired = minf(tired + STEP * (0.03 if state == State.RUN else 0.005), 1.0)
	var danger := _feel(s)
	if guide:
		var near := s.nearest_player(pos, true)
		lead(goal, near.pos if not near.is_empty() else pos, s)
		return
	if state == State.FLY:
		_travel(s, spec.run, true)
		return
	if s.dread != Vector3.INF and not s.dread_moves and fear < 0.3 and pos.distance_to(s.dread) < Senses.DREADED:
		# It is out there and hasn't moved. Everything that lives here stops and looks at the same place.
		doing = &"still"
		timer = 0.0
		state = State.LOOK
		_turn_to(s.dread - pos, 1.1)
		return
	if doing == &"still":
		doing = &"rest"
	var kin := _kin(s)
	var scores := {
		&"flee": fear * 2.4,
		&"stand": fear * 2.6 if spec.get("stands", false) and kin.size() > 1 and danger.distance_to(pos) < 26.0 else 0.0,
		&"gather": 0.0,
		&"apart": 0.0,
		&"watch": 0.0,
		&"hunt": 0.0,
		&"graze": hunger * 0.75,
		&"rest": tired * 0.8,
		&"wander": 0.30 + 0.1 * bold if not spec.get("roosts", false) else (0.6 if s.night and tired < 0.1 else 0.0),
		&"howl": 0.42 if kind == "wolf" and s.night and _rng.randf() < 0.02 else 0.0,
	}
	if spec.herd > 0.0 and not kin.is_empty():
		var middle := Vector3.ZERO
		for k in kin:
			middle += k.pos
			if pos.distance_to(k.pos) < 0.7 + 0.9 * spec.size:
				scores[&"apart"] = 0.95  # not in each other's coats
				_too_near = k.pos
			if k.doing == &"flee" and pos.distance_to(k.pos) < spec.herd * 1.5:
				fear = maxf(fear, k.fear * 0.85)  # panic travels
				danger = k.pos - (k.goal - k.pos).normalized() * 8.0 if danger == Vector3.INF else danger
		middle /= kin.size()
		scores[&"gather"] = clampf((pos.distance_to(middle) - spec.herd) / 20.0, 0.0, 0.95)
		if doing != &"gather":
			_gather_at = middle
	var watcher := s.nearest_player(pos)
	if not watcher.is_empty() and pos.distance_to(watcher.pos) < spec.fear * 2.2:
		scores[&"watch"] = 0.35 + 0.35 * bold + 0.2 * _trust(watcher.id) if not _ready_for(watcher) else 1.2
	if spec.has("hunts") and hunger > 0.55 and fear < 0.2:
		if quarry == null or quarry.pos.distance_to(pos) > 60.0:
			quarry = _pick_quarry(s)
		if quarry != null:
			scores[&"hunt"] = hunger * (1.05 if s.night or spec.has("stalk") else 0.7)
	scores[doing] = scores.get(doing, 0.0) + (0.22 if timer > 0.0 else 0.0)  # it finishes what it started
	var best := doing
	for what: StringName in scores:
		if scores[what] > scores.get(best, 0.0):
			best = what
	if best != doing or timer <= 0.0:
		_begin(best, s, danger)
	_act(s, danger, watcher)


var _gather_at := Vector3.ZERO
var _too_near := Vector3.ZERO


## Updates fear and trust from what it can see and hear; returns the place it is most afraid of.
func _feel(s: Senses) -> Vector3:
	var worst := Vector3.INF
	var level := 0.0
	for n in s.noise:
		var d := pos.distance_to(n)
		if d < 60.0:
			var f := 1.0 - d / 90.0
			if f > level:
				level = f
				worst = n
			if scares.is_empty() or scares[-1][0].distance_to(n) > 10.0:
				scares.append([n, 60.0])
	for p in s.players:
		var d: float = pos.distance_to(p.pos)
		var t := _trust(p.id)
		if p.hidden:
			continue
		if t > spec.get("patient", 2.0) and p.speed < 3.4:
			continue  # it has made up its mind about this one, as long as they don't rush
		if _ready_for(p) and p.speed < 3.4:
			continue
		# Walking up slowly is fine at half the distance, and closer still once it knows you: patience is rewarded.
		var reach: float = spec.fear * (1.0 if p.speed > 3.2 else 0.4) * (1.0 - 0.6 * t) * (1.25 - 0.5 * bold)
		if d < reach:
			var f := 1.0 - 0.4 * d / reach
			if f > level:
				level = f
				worst = p.pos
			trust[p.id] = maxf(t - STEP * 0.25, 0.0)
		elif d < 14.0 and p.speed < 3.2 and not Beasts.TABLE.get(kind, {}).has("won"):
			trust[p.id] = minf(t + STEP * 0.035 * Beasts.warmth(kind, p.get("look", -1)), 1.0)
	for h in s.hunters:
		var d: float = pos.distance_to(h.pos)
		if d < 22.0 and 1.0 - d / 30.0 > level:
			level = 1.0 - d / 30.0
			worst = h.pos
	if s.dread_moves and pos.distance_to(s.dread) < Senses.DREADED:
		level = 1.0
		worst = s.dread
	for other: String in spec.get("prey_of", []):
		for a in s.around(pos, 20.0):
			if a.state == State.PROWL and pos.distance_to(a.pos) > 8.0:
				continue  # belly to the snow: it isn't seen until it is close
			if a.friend >= 0 and a.state != State.RUN:
				continue  # it walks at somebody's heel
			if a.kind == other and a.doing == &"hunt" and a.quarry == self or a.kind == other and pos.distance_to(a.pos) < 7.0 * (1.0 + spec.size):
				var f := 1.0 - pos.distance_to(a.pos) / 30.0
				if f > level:
					level = f
					worst = a.pos
	for place in scares:
		place[1] -= STEP
	scares = scares.filter(func(x: Array) -> bool: return x[1] > 0.0)
	fear = level if level > fear else move_toward(fear, level, STEP * 0.22)
	return worst


func _trust(player: int) -> float:
	return trust.get(player, 0.0)


## Whether it trusts this one enough to be asked.
func _ready_for(p: Dictionary) -> bool:
	return _trust(p.id) >= Beasts.needs(kind, p.get("look", -1))


func _kin(s: Senses) -> Array[Animal]:
	if spec.herd <= 0.0:
		return []
	var out: Array[Animal] = []
	for a in s.around(pos, 45.0):
		if a != self and a.kind == kind and a.friend < 0:
			out.append(a)
	return out


func _pick_quarry(s: Senses) -> Animal:
	var best: Animal = null
	var reach := 45.0
	for a in s.around(pos, reach):
		if a.kind in spec.hunts and a.friend < 0 and a.state != State.FLY and pos.distance_to(a.pos) < reach:
			reach = pos.distance_to(a.pos)
			best = a
	return best


func _begin(what: StringName, s: Senses, danger: Vector3) -> void:
	doing = what
	match what:
		&"flee":
			_flee(danger if danger != Vector3.INF else pos + Vector3(sin(yaw), 0, cos(yaw)))
		&"stand", &"watch":
			timer = _rng.randf_range(1.5, 4.0)
		&"gather":
			goal = _gather_at + _near(spec.herd * 0.6)
			timer = 12.0
		&"apart":
			goal = pos + Vector3(pos.x - _too_near.x + 0.01, 0, pos.z - _too_near.z).normalized().rotated(Vector3.UP, _rng.randf_range(-0.7, 0.7)) * (1.5 + spec.size)
			timer = 3.0
		&"hunt":
			timer = 9.0 if not spec.has("stalk") else 40.0  # patience
		&"graze":
			state = State.GRAZE
			timer = _rng.randf_range(4.0, 11.0)
		&"rest":
			state = State.IDLE
			timer = spec.calm * _rng.randf_range(0.7, 1.6)
		&"howl":
			state = State.HOWL
			timer = 3.2
			for a in s.around(pos, 45.0):  # the pack answers
				if a != self and a.kind == kind and a.fear < 0.2:
					a.doing = &"howl"
					a.state = State.HOWL
					a.timer = _rng.randf_range(2.6, 4.4)
		_:
			goal = home + _near(radius)
			for place in scares:
				if goal.distance_to(place[0]) < 18.0:
					goal = home + _near(radius)  # it remembers what happened there
			timer = 20.0
			if spec.get("roosts", false):
				state = State.FLY  # from one lookout to the next, never on foot


func _act(s: Senses, danger: Vector3, watcher: Dictionary) -> void:
	match doing:
		&"flee":
			_travel(s, spec.run, state == State.FLY)  # what has wings takes off
			if state != State.FLY and pos.distance_to(goal) < 1.5:
				timer = 0.0
				tired = minf(tired + 0.1, 1.0)
		&"stand":
			# Musk oxen: rumps together, horns out.
			var out := danger - pos if danger != Vector3.INF else Vector3(sin(yaw), 0, cos(yaw))
			_turn_to(out, 3.0)
			state = State.STAMP if fmod(s.now + id, 5.0) < 1.2 else State.LOOK
		&"watch":
			state = State.LOOK
			if not watcher.is_empty():
				var ready := _ready_for(watcher)
				if ready and pos.distance_to(watcher.pos) < 5.0:
					state = State.BOW  # its head goes down: it may be touched
				elif pos.distance_to(watcher.pos) < spec.get("growls", 0.0) and _trust(watcher.id) < 0.5:
					state = State.GROWL
				elif spec.get("rears", false):
					state = State.STAND  # up on its hind legs, to see over the snow
				_turn_to(watcher.pos - pos, 1.4)
				if (ready or _trust(watcher.id) > 0.6) and pos.distance_to(watcher.pos) > (3.4 if ready else 4.5) and watcher.speed < 1.0:
					goal = watcher.pos  # curiosity wins
					_travel(s, spec.walk, false)
		&"hunt":
			if quarry == null or timer <= 0.0:
				hunger *= 0.7
				quarry = null
				return
			goal = quarry.pos
			var d := pos.distance_to(goal)
			_travel(s, spec.get("stalk", spec.walk * 1.2) if d > (9.0 if spec.has("stalk") else 18.0) else spec.run, false)
			if spec.has("stalk") and state == State.WALK:
				state = State.PROWL
			if d < 1.6:
				# Never shown: the prey bolts clear at the last moment and the hunter gives up, out of breath.
				quarry._begin(&"flee", s, pos)
				quarry = null
				hunger = 0.15
				tired = 0.9
				timer = 0.0
		&"graze":
			hunger = maxf(hunger - STEP * 0.09, 0.0)
		&"rest":
			tired = maxf(tired - STEP * 0.09, 0.0)
		&"howl":
			pass
		_:
			_travel(s, spec.run if state == State.FLY else spec.walk * (1.6 if doing == &"gather" else 1.0), state == State.FLY)
			if state != State.FLY and pos.distance_to(goal) < 1.5:
				timer = 0.0


## Knows the way: goes ahead, waits for the players to catch up, looks back.
func lead(target: Vector3, nearest: Vector3, s: Senses) -> void:
	var to := target - pos
	to.y = 0.0
	if to.length() < 3.0:
		guide = false
		doing = &"rest"
		timer = 3.0
		state = State.LOOK
		return
	if pos.distance_to(nearest) > 13.0:
		state = State.LOOK
		_turn_to(nearest - pos, 4.0)
		return
	goal = target
	_travel(s, 5.5, false)


func girth() -> float:
	return clampf(spec.size * 0.3, 0.1, 0.46)


## One step toward `goal`, bending round trees and rocks and refusing cliffs.
func _travel(s: Senses, speed: float, flying: bool) -> void:
	var to := goal - pos
	to.y = 0.0
	if flying:
		state = State.FLY
		if to.length() < 1.5 or timer < -8.0:
			var ground := s.ground(pos, 1.0, 80.0)
			if ground != Vector3.INF:
				pos = ground
			state = State.IDLE
			doing = &"rest"
			timer = spec.calm
			return
		_turn_to(to, 5.0)
		var air := pos + Vector3(sin(yaw), 0, cos(yaw)) * speed * STEP
		var below := s.ground(air, 20.0, 80.0)
		var height := 9.0 if to.length() > 14.0 else to.length() * 0.5
		air.y = move_toward(pos.y, (below.y if below != Vector3.INF else pos.y) + height, 6.0 * STEP)
		pos = air
		return
	state = State.RUN if speed > spec.walk * 2.0 else State.WALK
	if to.length() < 0.5:
		return
	_pace = minf(speed, maxf(_pace, spec.walk * 0.6) + GATHERS_SPEED * (3.0 if doing == &"flee" else 1.0) * STEP)  # frightened, it bolts
	speed = _pace
	_turn_to(to, 5.0 if state == State.RUN else 2.2)
	var ahead := Vector3(sin(yaw), 0, cos(yaw))
	var chest: Vector3 = pos + Vector3.UP * (0.35 + 0.35 * spec.size)
	if s.blocked(chest, chest + ahead * (0.7 + speed * 0.22 + spec.size)):
		yaw += 0.55 * _turn
		_blocked += STEP
		if _blocked > 1.2:
			_blocked = 0.0
			_turn = -_turn
		speed *= 0.45
		ahead = Vector3(sin(yaw), 0, cos(yaw))
	else:
		_blocked = maxf(_blocked - STEP * 0.5, 0.0)
	var next := s.ground(pos + ahead * speed * STEP, 3.0)
	if next == Vector3.INF or absf(next.y - pos.y) > 0.35 + speed * STEP * 1.1 or not s.can_move(self, next):
		yaw += 0.7 * _turn
		_pace = 0.0
		return
	pos = next


func _turn_to(to: Vector3, rate: float) -> void:
	if Vector2(to.x, to.z).length_squared() > 0.01:
		yaw = rotate_toward(yaw, atan2(to.x, to.z), rate * STEP)


func _near(reach: float) -> Vector3:
	var a := _rng.randf() * TAU
	return Vector3(cos(a), 0, sin(a)) * reach * sqrt(_rng.randf())


func _flee(from: Vector3) -> void:
	var away := pos - from
	away.y = 0.0
	away = away.normalized().rotated(Vector3.UP, _rng.randf_range(-0.5, 0.5))
	goal = pos + away * _rng.randf_range(22.0, 34.0)
	if goal.distance_to(home) > maxf(radius * 2.5, 60.0):
		# At the edge of its range it doubles back past the danger, never into it.
		var side := away.cross(Vector3.UP)
		if side.dot(home - pos) < 0.0:
			side = -side
		goal = pos + (side + away * 0.3).normalized() * 28.0
	state = State.FLY if spec.get("wings", false) else State.RUN
	timer = 6.0


func _soar() -> void:
	_angle += 0.09 * STEP * 2.0
	pos = home + Vector3(cos(_angle) * radius, 34.0 + sin(_angle * 1.7) * 7.0, sin(_angle) * radius)
	yaw = -_angle
