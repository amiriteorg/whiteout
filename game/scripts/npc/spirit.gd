class_name Spirit
extends Animal
## The ancient creatures. Same senses and memory as the wildlife, but each has a job in the valley: docs/04b-ancient-wilds.md.

const MOUNT_RANGE := 3.6
const KINDS := {
	"elk": {"walk": 2.0, "run": 14.0, "fear": 13.0, "calm": 8.0, "herd": 0.0, "size": 1.8, "patient": 0.25, "view": 260.0, "mount": PlayerMotor.ELK},
	"owl": {"walk": 1.0, "run": 15.0, "fear": 0.0, "calm": 20.0, "herd": 0.0, "size": 1.4, "view": 420.0, "mount": PlayerMotor.OWL},
	"manta": {"walk": 9.0, "run": 9.0, "fear": 0.0, "calm": 1.0, "herd": 0.0, "size": 3.0, "view": 700.0},
	"ribbon_fox": {"walk": 1.5, "run": 8.5, "fear": 0.0, "calm": 3.0, "herd": 0.0, "size": 0.4, "view": 120.0},
	"lynx": {"walk": 1.8, "run": 11.0, "fear": 0.0, "calm": 6.0, "herd": 0.0, "size": 0.8, "view": 150.0},
	"wisp": {"walk": 0.6, "run": 2.0, "fear": 0.0, "calm": 5.0, "herd": 0.0, "size": 0.2, "view": 160.0},
	"branchwalker": {"walk": 1.6, "run": 1.6, "fear": 0.0, "calm": 9.0, "herd": 0.0, "size": 5.0, "view": 450.0},
	"guardian": {"walk": 1.8, "run": 1.8, "fear": 0.0, "calm": 9.0, "herd": 0.0, "size": 2.0, "view": 200.0},
	"serpent": {"walk": 6.0, "run": 6.0, "fear": 0.0, "calm": 1.0, "herd": 0.0, "size": 4.0, "view": 450.0},
	"spirit_wolf": {"walk": 1.8, "run": 9.5, "fear": 0.0, "calm": 4.0, "herd": 0.0, "size": 0.7, "view": 140.0},
	"bear": {"walk": 1.3, "run": 6.4, "fear": 2.0, "calm": 11.0, "herd": 0.0, "size": 1.5, "growls": 7.0, "view": 200.0},
}
const RISE_TIME := 3.0
const BREACH_TIME := 7.0

var path: Array[Vector3] = []  # closed polyline for those that travel one
var awake := false  # owl: its seal is open; guardian: it has stood up
var angry := 0.0
var post := Vector3.ZERO  # guardian: the door it stands before
var perches: Array[Vector3] = []
var wait := 0.0
var secret := -1
var visit := 70.0  # spirit wolf: seconds until it comes to look at somebody although nothing is wrong
var _leg := 0
var _along := 0.0


func _init(new_id: int, new_kind: String, area: Array, rng: RandomNumberGenerator) -> void:
	super(new_id, new_kind, area, rng)
	spec = KINDS[new_kind]
	match kind:
		"owl", "guardian", "wisp":
			pos = home
			yaw = area[4] if area.size() > 4 else 0.0
			state = {"owl": State.PERCH, "guardian": State.RUBBLE, "wisp": State.DRIFT}[kind]
		"lynx", "ribbon_fox", "spirit_wolf":
			state = State.HIDDEN
			wait = rng.randf_range(4.0, 20.0)


func shown() -> bool:
	return state != State.HIDDEN and state != State.RIDDEN


func rideable() -> bool:
	if friend >= 0:
		return rider < 0
	return spec.has("mount") and rider < 0 and (kind != "owl" or awake) and state != State.FLY and state != State.RUN


func think(s: Senses) -> void:
	timer -= STEP
	wait = maxf(wait - STEP, 0.0)
	if rider >= 0:
		state = State.RIDDEN
		return
	match kind:
		"elk":
			_elk(s)
		"owl":
			_owl(s)
		"manta":
			_along_path(6.0, 0.35)
			state = State.GLIDE
		"ribbon_fox":
			_ribbon_fox(s)
		"lynx":
			_lynx(s)
		"wisp":
			var near := s.nearest_player(home, true)
			var lean := Vector3.ZERO
			if not near.is_empty() and home.distance_to(near.pos) < 12.0:
				lean = (near.pos - home).limit_length(1.2)
			pos = pos.lerp(home + lean + Vector3(sin(s.now * 0.5 + id), 1.5 + 0.3 * sin(s.now * 0.9), cos(s.now * 0.4)) * 0.8, 0.08)
			pos.y = maxf(pos.y, home.y + 0.7)
			state = State.DRIFT
		"branchwalker":
			_branchwalker(s)
		"guardian":
			_guardian(s)
		"serpent":
			_serpent(s)
		"spirit_wolf":
			_spirit_wolf(s)
		"bear":
			super.think(s)
			timer += STEP


func mount_by(player: int) -> void:
	rider = player
	state = State.RIDDEN
	trust[player] = 1.0


func set_down(at: Vector3, facing: float) -> void:
	rider = -1
	pos = at
	yaw = facing
	home = at
	doing = &"rest"
	state = State.IDLE
	timer = 18.0
	if kind == "owl":
		wait = 14.0


# --- one mind each ------------------------------------------------------------------------------------------------

## The elk uses the ordinary mind, except that it holds still for someone who comes slowly, and bows once it trusts them.
func _elk(s: Senses) -> void:
	var near := s.nearest_player(pos)
	if not near.is_empty() and near.speed < 3.4 and fear < 0.25 and pos.distance_to(near.pos) < 12.0:
		_feel(s)
		trust[near.id] = minf(_trust(near.id) + STEP * 0.12, 1.0)
		_turn_to(near.pos - pos, 1.2)
		state = State.BOW if pos.distance_to(near.pos) < MOUNT_RANGE + 1.0 and _trust(near.id) > 0.3 else State.LOOK
		doing = &"watch"
		timer = 2.0
		return
	super.think(s)
	timer += STEP  # super counted this tick a second time


## Asleep behind its seal. Awake, it moves from perch to perch so that it is never far from the party.
func _owl(s: Senses) -> void:
	if state == State.FLY:
		var to := goal - pos
		var flat := Vector2(to.x, to.z).length()
		if to.length() < 2.0 and s.can_move(self, goal):
			pos = goal
			state = State.PERCH
			timer = 25.0
			return
		_turn_to(to, 1.6)
		var height := goal.y + minf(flat * 0.35, 26.0)
		var next := pos + Vector3(sin(yaw), 0, cos(yaw)) * minf(spec.run, 3.0 + flat * 0.6) * STEP
		next.y = move_toward(pos.y, height, 7.0 * STEP)
		if s.can_move(self, next):
			pos = next
		elif s.can_move(self, pos + Vector3.UP * 7.0 * STEP):
			pos.y += 7.0 * STEP
		else:
			yaw += 0.6 * _turn
		return
	state = State.PERCH
	var near := s.nearest_player(pos, true)
	if near.is_empty():
		return
	if pos.distance_to(near.pos) < 16.0:
		state = State.LOOK
		_turn_to(near.pos - pos, 1.0)
		return
	if not awake or wait > 0.0 or perches.is_empty() or pos.distance_to(near.pos) < 90.0:
		return
	var best := pos
	for p in perches:
		if p.distance_to(near.pos) < best.distance_to(near.pos):
			best = p
	if best.distance_to(pos) > 10.0:
		goal = best
		state = State.FLY
	wait = 20.0


## Turns up when someone is near a thing nobody has found, and takes them to it. Gone before they can touch it.
func _ribbon_fox(s: Senses) -> void:
	match state:
		State.HIDDEN:
			if wait > 0.0 or secret < 0:
				return  # the room gives it something to show
			var near := s.nearest_player(goal, true)
			if near.is_empty():
				return
			var at := s.ground(near.pos + Vector3(goal.x - near.pos.x, 0, goal.z - near.pos.z).normalized() * 11.0 + _near(2.0), 12.0)
			if at != Vector3.INF:
				pos = at
				state = State.LOOK
				timer = 2.0
				_turn_to(near.pos - pos, 99.0)
		State.VANISH:
			if timer <= 0.0:
				state = State.HIDDEN
				wait = 40.0
				secret = -1
		_:
			var near := s.nearest_player(pos, true)
			if near.is_empty() or pos.distance_to(near.pos) > 70.0:
				state = State.VANISH
				timer = 1.0
				return
			if Vector2(goal.x - pos.x, goal.z - pos.z).length() < 2.5:
				state = State.LOOK
				_turn_to(near.pos - pos, 3.0)
				if pos.distance_to(near.pos) < 5.0:
					state = State.VANISH
					timer = 1.0
			elif pos.distance_to(near.pos) > 14.0:
				state = State.LOOK
				_turn_to(near.pos - pos, 4.0)
			else:
				_travel(s, spec.run * 0.75, false)


## Evening and night. Keeps to the edge of sight, and once puts a Still One down for you.
func _lynx(s: Senses) -> void:
	if not (s.night or s.storm):
		if state != State.HIDDEN and not _watched(s, 40.0):
			state = State.HIDDEN
		return
	match state:
		State.HIDDEN:
			if wait == 0.0 and not s.players.is_empty():
				var p: Dictionary = s.players[_rng.randi() % s.players.size()]
				var behind := Vector3(sin(p.yaw), 0, cos(p.yaw)).rotated(Vector3.UP, _rng.randf_range(-0.9, 0.9)) * _rng.randf_range(26.0, 36.0)
				var at := s.ground(p.pos + behind, 14.0)
				if at != Vector3.INF and absf(at.y - p.pos.y) < 12.0:
					pos = at
					state = State.CROUCH
					timer = 40.0
				wait = 3.0
		State.LEAP:
			var to := goal - pos
			pos += to.limit_length(14.0 * STEP)
			if to.length() < 1.6 or timer <= 0.0:
				if quarry_id >= 0:
					s.events.append(["knock", quarry_id])
				quarry_id = -1
				state = State.RUN
				goal = pos + Vector3(sin(yaw), 0, cos(yaw)) * 40.0
				timer = 3.5
		State.RUN:
			_travel(s, spec.run, false)
			if timer <= 0.0:
				state = State.HIDDEN
				wait = 90.0
		_:
			var near := s.nearest_player(pos, true)
			if near.is_empty() or timer <= 0.0:
				goal = pos * 2.0 - (near.pos if not near.is_empty() else pos + Vector3.FORWARD)
				state = State.RUN
				timer = 3.0
				return
			for h in s.hunters:
				if h.pos.distance_to(near.pos) < 16.0 and h.pos.distance_to(pos) < 45.0 and not s.blocked(pos + Vector3.UP, h.pos + Vector3.UP):
					if h.pos.distance_to(pos) < 11.0:
						quarry_id = h.id
						goal = h.pos
						yaw = atan2(h.pos.x - pos.x, h.pos.z - pos.z)
						state = State.LEAP
						timer = 1.2
					else:
						goal = h.pos
						_travel(s, spec.run, false)
					return
			var d := pos.distance_to(near.pos)
			var known := clampf(_trust(near.id) / Beasts.needs(kind, near.get("look", -1)), 0.0, 1.0)
			if known > 0.25 and near.speed < 1.8:
				# Somebody who sits still gets to see it from nearer and nearer.
				timer = maxf(timer, 6.0)
				if known >= 1.0 and d < 4.0:
					state = State.BOW
					_turn_to(near.pos - pos, 2.0)
					return
				if d > lerpf(20.0, 3.0, known) + 0.8:
					goal = near.pos
					_travel(s, spec.walk, false)
					state = State.PROWL
					return
				state = State.CROUCH
				_turn_to(near.pos - pos, 2.0)
				return
			if d > 34.0:
				goal = near.pos
				_travel(s, spec.walk, false)
				state = State.PROWL
			elif d < 18.0:
				goal = pos * 2.0 - near.pos
				_travel(s, spec.walk * 2.4, false)
				state = State.PROWL  # backs off; it isn't leaving
			else:
				state = State.CROUCH
				_turn_to(near.pos - pos, 2.0)

var quarry_id := -1


## Seventeen metres of patience. Stops when someone is under it, and bends down to look.
func _branchwalker(s: Senses) -> void:
	var near := s.nearest_player(pos)
	if not near.is_empty() and pos.distance_to(near.pos) < 24.0 and wait == 0.0:
		state = State.LOOK
		_turn_to(near.pos - pos, 0.35)
		angry += STEP
		if angry > 9.0:
			angry = 0.0
			wait = 40.0
		return
	if timer <= 0.0 and state == State.STAND:
		timer = _rng.randf_range(40.0, 80.0)
		state = State.WALK
	elif timer <= 0.0:
		timer = _rng.randf_range(6.0, 14.0)
		state = State.STAND
	if state == State.STAND:
		return
	state = State.WALK
	_along_path(0.0, 0.3)
	var ground := s.ground(pos, 40.0, 80.0)
	if ground != Vector3.INF:
		pos.y = lerpf(pos.y, ground.y, 0.2)


## Rubble until the sanctuary is disturbed. Then it stands in the doorway until things are quiet, and it doesn't care who started it.
func _guardian(s: Senses) -> void:
	var provoked := false
	for n in s.noise:
		provoked = provoked or n.distance_to(home) < 32.0
	for h in s.hunters:
		if h.pos.distance_to(home) < 26.0:
			provoked = true
			if awake and h.pos.distance_to(pos) < 5.5 and wait == 0.0:
				_turn_to(h.pos - pos, 99.0)
				state = State.SLAM
				timer = 1.6
				wait = 5.0
				s.events.append(["knock", h.id])
				return
	if state == State.RISE or state == State.SLAM:
		if timer <= 0.0:
			state = State.STAND
		return
	if provoked:
		angry = 18.0
		if not awake:
			awake = true
			state = State.RISE
			timer = RISE_TIME
			s.events.append(["rise", id])
			return
	if not awake:
		state = State.RUBBLE
		return
	angry = maxf(angry - STEP, 0.0)
	var target := post if angry > 0.0 else home
	if Vector2(target.x - pos.x, target.z - pos.z).length() > 0.7:
		goal = target
		_travel(s, spec.walk, false)
		state = State.WALK
	elif angry > 0.0:
		state = State.BLOCK
		var near := s.nearest_player(pos)
		if not near.is_empty():
			_turn_to(near.pos - pos, 1.2)
	else:
		awake = false
		state = State.RUBBLE


## True while it stands between the party and the seal.
func blocks_seal() -> bool:
	return kind == "guardian" and friend < 0 and awake and angry > 0.0


func _serpent(s: Senses) -> void:
	if state == State.BREACH:
		if timer <= 0.0:
			state = State.SWIM
			wait = 240.0
		return
	state = State.SWIM
	_along_path(0.0, 0.5)
	if s.storm and wait == 0.0:
		var near := s.nearest_player(pos, true)
		if not near.is_empty() and pos.distance_to(near.pos) > 55.0 and pos.distance_to(near.pos) < 230.0:
			state = State.BREACH
			timer = BREACH_TIME
			s.events.append(["breach", id])


## Comes out of the snow when something that shouldn't move has moved, and stands on your side of it.
func _spirit_wolf(s: Senses) -> void:
	var threat := {}
	var who := {}
	for h in s.hunters:
		var near := s.nearest_player(h.pos, true)
		if not near.is_empty() and h.pos.distance_to(near.pos) < 45.0 and (threat.is_empty() or h.pos.distance_to(near.pos) < threat.pos.distance_to(who.pos)):
			threat = h
			who = near
	match state:
		State.HIDDEN:
			visit = maxf(visit - STEP, 0.0)
			if threat.is_empty() and visit == 0.0:
				_come_and_look(s)
			if threat.is_empty() or wait > 0.0:
				return
			var side: Vector3 = (threat.pos - who.pos).normalized().rotated(Vector3.UP, 0.7 * _turn) * 7.0
			var at := s.ground(who.pos + side, 6.0)
			if at != Vector3.INF:
				pos = at
				_turn_to(threat.pos - pos, 99.0)
				state = State.HOWL
				timer = 2.4
				s.events.append(["howl", id])
		State.HOWL:
			if timer <= 0.0:
				state = State.GROWL
		State.VANISH:
			if timer <= 0.0:
				state = State.HIDDEN
				wait = 25.0
		_:
			if threat.is_empty():
				if wait > 0.0 and visit == 0.0:
					_keep_company(s)
				if wait == 0.0:
					visit = 80.0
					state = State.VANISH
					timer = 1.2
				return
			wait = 6.0
			goal = who.pos + (threat.pos - who.pos).limit_length(4.5)
			if pos.distance_to(goal) > 2.0:
				_travel(s, spec.run if pos.distance_to(goal) > 8.0 else spec.walk, false)
			else:
				state = State.GROWL
				_turn_to(threat.pos - pos, 6.0)


## Nothing is wrong. It has come to see who these people are, and stays a while.
func _come_and_look(s: Senses) -> void:
	var near := s.nearest_player(home, true)
	if near.is_empty():
		return
	var at := s.ground(near.pos + Vector3(sin(near.yaw), 0, cos(near.yaw)).rotated(Vector3.UP, PI + 0.8 * _turn) * 11.0, 6.0, 12.0)
	if at == Vector3.INF or not s.vacant(at, self):
		return
	pos = at
	_turn_to(near.pos - pos, 99.0)
	state = State.LOOK
	wait = 45.0


## Whoever lets it be there gets to know it.
func _keep_company(s: Senses) -> void:
	var near := s.nearest_player(pos, true)
	if near.is_empty() or pos.distance_to(near.pos) > 40.0:
		wait = 0.0
		return
	var d := pos.distance_to(near.pos)
	var known := clampf(_trust(near.id) / Beasts.needs(kind, near.get("look", -1)), 0.0, 1.0)
	if known > 0.3:
		wait = maxf(wait, 5.0)
	if d > lerpf(12.0, 3.0, known) + 0.8:
		goal = near.pos
		_travel(s, maxf(spec.walk, minf(near.speed, 5.0)), false)
		return
	state = State.BOW if known >= 1.0 and d < 4.5 else State.LOOK
	_turn_to(near.pos - pos, 3.0)


# --- shared -------------------------------------------------------------------------------------------------------

func _watched(s: Senses, reach: float) -> bool:
	var near := s.nearest_player(pos, true)
	return not near.is_empty() and pos.distance_to(near.pos) < reach


## Follows its closed path at walking speed, turning smoothly, with a slow rise and fall.
func _along_path(bob: float, rate: float) -> void:
	if path.size() < 2:
		return
	var to := path[_leg] - pos
	if Vector2(to.x, to.z).length() < 12.0 + spec.size * 2.0:
		_leg = (_leg + 1) % path.size()
		to = path[_leg] - pos
	_turn_to(to, rate)
	_along += STEP
	pos += Vector3(sin(yaw), 0, cos(yaw)) * spec.walk * STEP
	pos.y = move_toward(pos.y, path[_leg].y + sin(_along * 0.25) * bob, 2.5 * STEP)
