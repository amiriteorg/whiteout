class_name Resident
extends RefCounted
## One of the four suspects, living out the night near their post: working, pacing, warming their hands, keeping an eye on you.
## Everybody grows uneasy when questioned or when shots fall, the guilty no more than the rest: a mannerism must never be evidence.

enum Act { WORK, STROLL, WATCH, TALK, FLINCH, STARE, SIT }

const SPEED := 1.5
const TETHER := 4.0
const ROOM := 0.6  # from the middle of one person to the middle of the next

var key := ""  # spot key, npc_*
var post := Vector3.ZERO
var post_yaw := 0.0
var pos := Vector3.ZERO
var yaw := 0.0
var act := Act.WORK
var timer := 0.0
var goal := Vector3.ZERO
var nerves := 0.0
var _watch := 0.0
var _still := 0  # times in a row they chose to stay at it
var talk_with := -1
var speed := 0.0
var _rng: RandomNumberGenerator


func _init(spot: String, at: Array, rng: RandomNumberGenerator) -> void:
	key = spot
	post = Vector3(at[0], at[1], at[2])
	post_yaw = at[3]
	pos = post
	yaw = post_yaw
	_rng = rng
	timer = rng.randf_range(2.0, 9.0)


func addressed(player: int) -> void:
	talk_with = player
	act = Act.TALK
	timer = 12.0
	nerves = minf(nerves + 0.12, 1.0)


## The same four heads turn. Nobody gives the game away.
func hear(stage: String, places: Dictionary, face := "") -> void:
	var where: String = face if face != "" else {"station_records": "relay", "accuse": "archive", "pass": "lake"}.get(stage, "")
	if where != "" and act != Act.FLINCH:
		goal = places[where]
		act = Act.STARE
		timer = 5.0


func watch_windows(board: Vector3) -> void:
	goal = board
	act = Act.STARE
	speed = 0.0
	_watch = 7.2
	timer = _watch


func think(s: Senses) -> void:
	timer -= Senses.STEP
	nerves = maxf(nerves - Senses.STEP * 0.004, 0.0)
	speed = 0.0
	if _watch > 0.0:
		_watch -= Senses.STEP
		_turn(goal - pos, 4.0)
		return
	var near := s.nearest_player(pos)
	if not near.is_empty():
		_make_room(s, near.pos)
	for n in s.noise:
		if n.distance_to(pos) < 45.0 and act != Act.FLINCH:
			act = Act.FLINCH
			timer = 2.5 + nerves * 3.0
			nerves = minf(nerves + 0.2, 1.0)
	for h in s.hunters:
		if h.pos.distance_to(pos) < 24.0 and act != Act.FLINCH:
			act = Act.STARE
			timer = 2.0
			goal = h.pos
			_turn(h.pos - pos, 5.0)
			return
	match act:
		Act.STARE:
			_turn(goal - pos, 3.0)
			if timer <= 0.0:
				_next(near)
		Act.TALK:
			for p in s.players:
				if p.id == talk_with:
					_turn(p.pos - pos, 4.0)
					if p.pos.distance_to(pos) > 6.0:
						timer = minf(timer, 1.0)
			if timer <= 0.0:
				_next(near)
		Act.STROLL:
			if not near.is_empty() and near.pos.distance_to(pos) < 4.0:
				act = Act.WATCH  # they are here already: walking past them would be rude, and hard to talk to
				return
			# Someone is coming: go back and receive them.
			if not near.is_empty() and near.pos.distance_to(post) < 18.0:
				goal = post
			if goal == Vector3.INF:
				_choose(s)
				return
			var to := goal - pos
			to.y = 0.0
			if to.length() < 0.25:
				_next(near)
				return
			_turn(to, 5.0)
			speed = SPEED * (1.4 if goal == post else 1.0)
			var next := s.ground(pos + to.limit_length(speed * Senses.STEP), 1.0, 3.0)
			if next == Vector3.INF or absf(next.y - pos.y) > 0.4:
				goal = post
				if next == Vector3.INF:
					pos = post
				return
			pos = next
		Act.WATCH:
			if near.is_empty() or near.pos.distance_to(pos) > 20.0:
				_next(near)
			else:
				_turn(near.pos - pos, 2.5)
		_:
			if act == Act.WORK and pos.distance_to(post) < 0.5:
				yaw = rotate_toward(yaw, post_yaw, 1.5 * Senses.STEP)
			if not near.is_empty() and near.pos.distance_to(pos) < 11.0 and act != Act.FLINCH:
				act = Act.WATCH
			elif timer <= 0.0:
				_next(near)


## Nobody stands inside anybody: a step back for whoever walks right into them, unless something is in the way.
func _make_room(s: Senses, who: Vector3) -> void:
	var away := Vector3(pos.x - who.x, 0.0, pos.z - who.z)
	if away.length() >= ROOM or absf(pos.y - who.y) > 1.2:
		return
	away = away.normalized() if away.length() > 0.05 else Vector3(-sin(yaw), 0.0, -cos(yaw))
	for turn: float in [0.0, 0.8, -0.8, 1.6, -1.6]:
		var dir := away.rotated(Vector3.UP, turn)
		var at := s.ground(pos + dir * SPEED * Senses.STEP, 1.0, 1.0)
		if at != Vector3.INF and absf(at.y - pos.y) < 0.2 and not s.blocked(pos + Vector3.UP * 0.8, pos + Vector3.UP * 0.8 + dir * 0.45):
			pos = at
			return


func _next(near: Dictionary) -> void:
	timer = _rng.randf_range(5.0, 14.0)
	if not near.is_empty() and near.pos.distance_to(pos) < 18.0:
		act = Act.WATCH if pos.distance_to(post) < 0.6 else Act.STROLL
		goal = post
		return
	var restless := 0.35 + 0.4 * nerves + 0.35 * _still  # nobody works on through three rounds without getting up
	if pos.distance_to(post) > 0.6:
		act = Act.STROLL
		goal = post
	elif _rng.randf() < restless:
		act = Act.STROLL
		goal = Vector3.INF  # picked by _choose, which needs to see the ground
		_still = 0
	else:
		act = Act.WORK
		_still += 1


## A place to pace to: on the same floor, nothing in between.
func _choose(s: Senses) -> void:
	for i in 12:
		var a := _rng.randf() * TAU
		var there := s.ground(post + Vector3(cos(a), 0, sin(a)) * _rng.randf_range(1.8, TETHER), 1.0, 2.5)
		if there != Vector3.INF and absf(there.y - post.y) < 0.35 and not s.blocked(post + Vector3.UP * 0.8, there + Vector3.UP * 0.8) and _clear(s, there):
			goal = there
			return
	act = Act.WORK
	goal = post


## Benches, stools and crates are lower than a line of sight and still not to be walked over.
func _clear(s: Senses, there: Vector3) -> bool:
	var last := pos
	var steps := ceili(pos.distance_to(there) / 0.3)
	for i in range(1, steps + 1):
		var at := s.ground(pos.lerp(there, float(i) / steps), 1.0, 3.0)
		if at == Vector3.INF or absf(at.y - last.y) > 0.3:
			return false
		last = at
	return true


func _turn(to: Vector3, rate: float) -> void:
	if Vector2(to.x, to.z).length_squared() > 0.01:
		yaw = rotate_toward(yaw, atan2(to.x, to.z), rate * Senses.STEP)
