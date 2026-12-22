class_name Room
extends Node3D
## Authoritative state for one party. Knows nothing about sockets: `send` carries one text frame for one seat.
## Never exported to the web client.

signal send(seat: Seat, text: String)

const CHARACTERS := ["scout", "tracker", "courier", "ranger"]
const COMMAND_BURST := 30.0
const NEUTRAL_AFTER := 15  # ticks without a command before the server steps the player itself
const DOWNED_TICKS := 14 * Config.TICK_RATE
const REVIVE_TICKS := 150
const INTERACT_RANGE := 3.0
const SIGHT_COOLDOWN := 9 * Config.TICK_RATE
const SIGHT_RANGE := 60.0
const REGEN_DELAY := 6 * Config.TICK_RATE
const NPC_RANGE := 110.0
const ANIMAL_RANGE := 150.0
const ANIMAL_EVERY := 6
const LANCE_RADIUS := 0.55
const ENEMY_WAKE_RANGE := 95.0


class Seat:
	var id := 0
	var look := 0
	var name := ""
	var token := ""
	var connected := false
	var held_until := 0  # tick at which a dropped seat is released
	var body: CharacterBody3D
	var motor := PlayerMotor.MotorState.new()
	var weapon := Weapon.WeaponState.new()
	var hp := Config.MAX_HP
	var hurt_at := 0
	var downed_until := 0
	var reviving := -1  # seat id this player is helping up
	var revive_at := 0
	var queue: Array[Array] = []
	var last_seq := 0
	var last_queued := 0
	var budget := COMMAND_BURST
	var idle_ticks := 0
	var yaw := 0.0
	var pitch := 0.0
	var buttons := 0
	var render_tick := 0.0
	var checkpoint := "refuge"
	var sight_ready := 0
	var escaped := false
	var personal := {}
	var stats := {"flown": 0.0, "befriended": 0, "downs": 0, "found": 0, "shots": 0, "hits": 0, "falls": 0}

	func alive() -> bool:
		return downed_until == 0


class Lance:
	var id := 0
	var pos := Vector3.ZERO
	var vel := Vector3.ZERO
	var life := 2.6


var case_path := ""
var case: CaseEngine
var hold_ticks := 90 * Config.TICK_RATE
var tick := 0
var seats: Array[Seat] = [null, null, null, null]
var world: WorldBuilder.World
var hostiles: Array[Hostile] = []
var animals: Array[Animal] = []
var lances: Array[Lance] = []
var events: Array[Array] = []
var noise: Array[Array] = []  # [position, expiry tick]
var rng := RandomNumberGenerator.new()
var ended := false
var _next_id := 1000
var _unsettled := true  # animals still have to be put on the ground, which needs a running physics space
var _wave_at := 0
var _escape_deadline := 0


func _ready() -> void:
	world = WorldBuilder.build(self, false)
	if world != null:
		_populate()
	else:
		set_physics_process(false)


func _populate() -> void:
	rng.seed = 20261214
	case = CaseEngine.from_file(case_path)
	if case == null:
		return
	case.private.connect(_on_case_private)
	case.public.connect(func(type: String, fields: Dictionary) -> void: _broadcast(Protocol.encode(type, fields)))
	for h in hostiles:
		h.queue_free()
	hostiles.clear()
	animals.clear()
	_unsettled = true
	lances.clear()
	ended = false
	_escape_deadline = 0
	for i in world.enemies.size():
		var e: Array = world.enemies[i]
		var h := Hostile.create(100 + i, "warden" if i % 4 == 3 else "sentinel", Vector3(e[0], e[1], e[2]), e[3])
		add_child(h)
		hostiles.append(h)
	var n := 200
	for kind: String in world.wildlife:
		for area: Array in world.wildlife[kind]:
			for k in {"reindeer": 5, "wolf": 3, "raven": 3, "hare": 2}.get(kind, 1):
				animals.append(Animal.new(n, kind, area, rng))
				n += 1


func join(player_name: String, token: String, look := 0) -> Dictionary:
	if token != "":
		for seat in seats:
			if seat != null and _same_token(seat.token, token):
				seat.name = player_name
				_attach(seat)
				return {"seat": seat, "resumed": true}
	for i in seats.size():
		if seats[i] == null:
			var seat := Seat.new()
			seat.id = i
			seat.name = player_name
			var taken := seats.filter(func(s: Seat) -> bool: return s != null).map(func(s: Seat) -> int: return s.look)
			seat.look = look
			while seat.look in taken:
				seat.look = (seat.look + 1) % 4
			seat.body = PlayerMotor.make_body()
			add_child(seat.body)
			seats[i] = seat
			seat.personal = case.data.personal[(i + rng.randi()) % case.data.personal.size()]
			_spawn(seat)
			_attach(seat)
			return {"seat": seat, "resumed": false}
	return {}


func drop(seat: Seat) -> void:
	seat.connected = false
	seat.queue.clear()
	seat.buttons = 0
	seat.reviving = -1
	seat.held_until = tick + hold_ticks
	events.append(["leave", seat.id])
	case.party_changed(player_count())


func commands(seat: Seat, cmds: Array, render_tick: float) -> void:
	seat.render_tick = clampf(render_tick, tick - Config.MAX_REWIND_TICKS, tick)
	for c: Array in cmds:
		if c[0] <= seat.last_queued:
			continue  # duplicate or out of order
		seat.last_queued = c[0]
		seat.queue.append(c)
	while seat.queue.size() > int(COMMAND_BURST):
		seat.last_seq = seat.queue.pop_front()[0]


func act(seat: Seat, req: int, target: String, action: String, arg: String) -> void:
	var code := _act(seat, target, action, arg)
	send.emit(seat, Protocol.encode("res", {"req": req, "ok": code == "", "code": code}))


func welcome(seat: Seat) -> String:
	var fauna := []
	for a in animals:
		fauna.append([a.id, a.kind])
	return Protocol.encode("welcome", {
		"id": seat.id, "token": seat.token, "tick": tick, "rate": Config.TICK_RATE, "snap": Config.SNAPSHOT_EVERY,
		"seq": seat.last_queued, "roster": _roster(), "fauna": fauna, "yaw": seat.yaw, "hostiles": hostiles.map(
			func(h: Hostile) -> Array: return [h.id, h.kind]),
	})


func baseline(seat: Seat) -> void:
	case.baseline(seat.id)
	send.emit(seat, Protocol.encode("goal", {"text": seat.personal.text, "goal": seat.personal.goal, "stat": seat.personal.stat}))


func player_count() -> int:
	return seats.filter(func(s: Seat) -> bool: return s != null and s.connected).size()


func _physics_process(_delta: float) -> void:
	tick += 1
	if _unsettled and tick > 1:
		_unsettled = false
		for a in animals:
			if a.kind != "eagle":
				a.pos = _ground(a.pos + Vector3.UP * 25.0, 60.0)
		animals = animals.filter(func(a: Animal) -> bool: return a.pos != Vector3.INF)
	for i in seats.size():
		var seat := seats[i]
		if seat == null:
			continue
		if not seat.connected and tick >= seat.held_until:
			seat.body.queue_free()
			seats[i] = null
			events.append(["gone", i])
			case.party_changed(player_count(), i)
			continue
		_step_seat(seat)
	if player_count() == 0:
		events.clear()
		return  # nobody is here: the valley holds its breath
	_step_hostiles()
	_step_lances()
	if tick % ANIMAL_EVERY == 0:
		_step_animals()
	_step_case()
	if not events.is_empty():
		_broadcast(Protocol.encode("ev", {"k": tick, "e": events}))
		events.clear()
	if tick % Config.SNAPSHOT_EVERY == 0:
		_snapshot()


func _step_seat(seat: Seat) -> void:
	seat.budget = minf(seat.budget + 1.0, COMMAND_BURST)
	if not seat.alive() and tick >= seat.downed_until:
		_spawn(seat)
		events.append(["respawn", seat.id])
	if seat.alive() and seat.hp < Config.MAX_HP and tick - seat.hurt_at > REGEN_DELAY and tick % 6 == 0:
		seat.hp = mini(seat.hp + 1, Config.MAX_HP)
	_step_revive(seat)
	var fx := 0
	if seat.queue.is_empty():
		seat.idle_ticks += 1
		if seat.idle_ticks > NEUTRAL_AFTER:
			seat.buttons = 0
			fx |= PlayerMotor.step(seat.body, seat.motor, Vector2.ZERO, seat.yaw, seat.pitch, 0)
			Weapon.step(seat.weapon, 0, false)
	else:
		seat.idle_ticks = 0
	# Everything queued runs now; the token bucket is what stops a fast sender from moving faster.
	while not seat.queue.is_empty() and seat.budget >= 1.0:
		seat.budget -= 1.0
		var c: Array = seat.queue.pop_front()
		seat.last_seq = c[0]
		seat.yaw = c[2]
		seat.pitch = c[3]
		seat.buttons = c[4] if seat.alive() else 0
		var before := seat.motor.pos
		fx |= PlayerMotor.step(seat.body, seat.motor, c[1] if seat.alive() else Vector2.ZERO, seat.yaw, seat.pitch, seat.buttons)
		if seat.motor.flying:
			seat.stats.flown += before.distance_to(seat.motor.pos)
		if Weapon.step(seat.weapon, seat.buttons, seat.alive() and not seat.motor.sliding):
			_shoot(seat)
	if fx != 0:
		events.append(["fx", seat.id, fx])
	if seat.motor.pos.y < -30.0 or absf(seat.motor.pos.x) > world.bounds + 12.0 or absf(seat.motor.pos.z) > world.bounds + 12.0:
		_spawn(seat)
		events.append(["respawn", seat.id])
	if tick % 30 == seat.id:
		for key: String in world.landmarks:
			if seat.motor.pos.distance_to(world.landmarks[key]) < 16.0:
				seat.checkpoint = key


func _step_revive(seat: Seat) -> void:
	if seat.reviving < 0:
		return
	var other := seats[seat.reviving]
	if other == null or other.alive() or not seat.alive() or seat.motor.pos.distance_to(other.motor.pos) > INTERACT_RANGE:
		seat.reviving = -1
	elif tick >= seat.revive_at:
		seat.reviving = -1
		other.downed_until = 0
		other.hp = 50
		other.hurt_at = tick
		events.append(["revive", other.id, seat.id])


func _step_hostiles() -> void:
	var targets := {}
	var eyes: Array[Seat] = []
	for seat in seats:
		if seat != null and seat.connected:
			eyes.append(seat)
			if seat.alive() and not seat.escaped:
				targets[seat.id] = seat.motor.pos
	var out: Array[Array] = []
	for h in hostiles:
		var near := INF
		for s in eyes:
			near = minf(near, s.motor.pos.distance_to(h.global_position))
		h.active = near < ENEMY_WAKE_RANGE
		if not h.active:
			continue
		if (tick + h.id) % 3 == 0:
			h.observed = _is_observed(h, eyes)
		out.clear()
		h.tick(targets, tick, out)
		for o: Array in out:
			if o[0] == "strike":
				_hurt(seats[o[1]], h.spec.damage)
			else:
				_next_id += 1
				var lance := Lance.new()
				lance.id = _next_id
				lance.pos = o[1]
				lance.vel = o[2]
				lances.append(lance)
				events.append(["lance", lance.id, _r(o[1].x), _r(o[1].y), _r(o[1].z), _r(o[2].x), _r(o[2].y), _r(o[2].z)])


## True when any player has this point on screen: inside the view cone and not behind the world.
func _is_observed(h: Hostile, eyes: Array[Seat]) -> bool:
	var chest := h.global_position + Vector3.UP * 1.3
	var space := get_world_3d().direct_space_state
	for s in eyes:
		var dir := Aim.direction(s.yaw, s.pitch)
		var eye := s.motor.pos + Vector3.UP * Config.PIVOT_HEIGHT - dir * 2.0
		var to := chest - eye
		if to.length() > 90.0:
			continue
		var flat := Vector2(dir.x, dir.z).angle_to(Vector2(to.x, to.z))
		if absf(flat) > 0.74 or absf(to.normalized().y - dir.y) > 0.6:
			continue
		var head := s.motor.pos + Vector3.UP * Config.PIVOT_HEIGHT
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(head, chest, Config.LAYER_WORLD)).is_empty():
			return true
	return false


func _step_lances() -> void:
	var space := get_world_3d().direct_space_state
	for lance: Lance in lances.duplicate():
		var step := lance.vel * Config.DT
		lance.life -= Config.DT
		var end := Vector3.INF
		var wall := space.intersect_ray(PhysicsRayQueryParameters3D.create(lance.pos, lance.pos + step, Config.LAYER_WORLD))
		if not wall.is_empty():
			end = wall.position
		for s in seats:
			if s == null or not s.alive() or not s.connected:
				continue
			var d := Aim.ray_capsule(lance.pos, step.normalized(), s.motor.pos, LANCE_RADIUS, Config.CAPSULE_HEIGHT)
			if d <= step.length():
				_hurt(s, Hostile.SPECS.warden.damage)
				end = lance.pos + step.normalized() * d
		if end != Vector3.INF or lance.life <= 0.0:
			lances.erase(lance)
			var at := end if end != Vector3.INF else lance.pos
			events.append(["lance_end", lance.id, _r(at.x), _r(at.y), _r(at.z)])
		else:
			lance.pos += step


func _step_animals() -> void:
	var threats := []
	for s in seats:
		if s != null and s.connected:
			threats.append([s.motor.pos, s.motor.vel.length()])
	noise = noise.filter(func(n: Array) -> bool: return n[1] > tick)
	var heard := noise.map(func(n: Array) -> Vector3: return n[0])
	var space := get_world_3d().direct_space_state
	for a in animals:
		var near := INF
		var nearest := Vector3.ZERO
		for t: Array in threats:
			var d: float = a.pos.distance_to(t[0])
			if d < near:
				near = d
				nearest = t[0]
		if near > ANIMAL_RANGE + 30.0:
			continue
		if a.guide:
			a.lead(a.goal, nearest, space)
			continue
		a.decide(threats, heard, space)
		if near < 3.2 and a.state != Animal.State.RUN and a.state != Animal.State.FLY and a.kind != "eagle":
			for s in seats:
				if s != null and s.connected and s.motor.pos.distance_to(a.pos) < 3.2 and s.stats.befriended == 0:
					s.stats.befriended = 1
					events.append(["befriend", s.id, a.id])


func _step_case() -> void:
	case.tick_hold(Config.DT)
	var stage := case.stage_id()
	if stage == "hold":
		if tick >= _wave_at:
			_wave_at = tick + 9 * Config.TICK_RATE
			_send_wave()
	elif stage == "leave" and not ended:
		var here := 0
		var living := 0
		for s in seats:
			if s == null or not s.connected:
				continue
			living += 1
			if not s.escaped and s.alive() and s.motor.pos.distance_to(_spot("extract")) < 7.0:
				s.escaped = true
				events.append(["escaped", s.id])
			here += int(s.escaped)
		if here > 0 and _escape_deadline == 0:
			_escape_deadline = tick + 45 * Config.TICK_RATE
		if living > 0 and (here == living or (_escape_deadline > 0 and tick > _escape_deadline)):
			_finish()


## Two of the farthest-from-view Still Ones arrive at the pass, already awake.
func _send_wave() -> void:
	var sent := 0
	for h in hostiles:
		if sent == 2 or h.state == Hostile.State.AWAKE or h.observed:
			continue
		if h.home.distance_to(world.landmarks["pass"]) > 60.0 and h.state != Hostile.State.STILL:
			continue
		var angle := rng.randf() * TAU
		var around: Vector3 = _spot("lift") + Vector3(cos(angle), 0, sin(angle)) * 24.0
		var ground := _ground(around + Vector3.UP * 14.0)
		if ground == Vector3.INF or absf(ground.y - _spot("lift").y) > 7.0:
			continue
		h.global_position = ground
		h.home = ground
		h.hp = h.spec.hp
		h.history.clear()
		h.wake()
		sent += 1


func _finish() -> void:
	ended = true
	var fields := case.escape()
	var party := []
	for s in seats:
		if s == null:
			continue
		var done: bool = s.stats[s.personal.stat] >= s.personal.goal
		party.append({"id": s.id, "name": s.name, "character": CHARACTERS[s.look], "stats": s.stats, "goal": s.personal.text,
			"done": done, "title": s.personal.title if done else ""})
	fields["party"] = party
	_broadcast(Protocol.encode("end", fields))


func _shoot(seat: Seat) -> void:
	var kind := seat.weapon.kind()
	var space := get_world_3d().direct_space_state
	var left := seat.buttons & Config.B_LEFT_SHOULDER != 0
	var from := Aim.shoulder_point(space, seat.motor.pos, seat.yaw, left)
	var dir := Aim.direction(seat.yaw, seat.pitch)
	if kind.spread > 0.0:
		dir = (dir + Vector3(rng.randfn(), rng.randfn(), rng.randfn()) * kind.spread).normalized()
	var reach: float = kind.range
	var hit := 0  # 0 nothing, 1 world, 2 hostile, 3 hostile head
	var wall := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + dir * reach, Config.LAYER_WORLD))
	if not wall.is_empty():
		reach = from.distance_to(wall.position)
		hit = 1
	var victim: Hostile = null
	for h in hostiles:
		if h.state == Hostile.State.DOWN or not h.active:
			continue
		var then := h.position_at(tick - seat.render_tick)
		var distance := Aim.ray_capsule(from, dir, then, Hostile.RADIUS + 0.1, h.spec.height)
		if distance < reach:
			reach = distance
			victim = h
			hit = 3 if from.y + dir.y * distance > then.y + h.spec.height - 0.42 else 2
	var end := from + dir * reach
	seat.stats.shots += 1
	events.append(["shot", seat.id, _r(end.x), _r(end.y), _r(end.z), hit, seat.weapon.slot])
	noise.append([seat.motor.pos, tick + 30])
	if victim != null:
		seat.stats.hits += 1
		var amount := int(kind.damage * (1.75 if hit == 3 else 1.0))
		if victim.damage(amount, seat.id):
			seat.stats.downs += 1
			events.append(["npc_down", victim.id, seat.id])
		else:
			events.append(["npc_hit", victim.id, amount])


func _hurt(seat: Seat, amount: int) -> void:
	if seat == null or not seat.alive() or seat.escaped:
		return
	seat.hp = maxi(seat.hp - amount, 0)
	seat.hurt_at = tick
	events.append(["hit", seat.id, seat.hp])
	if seat.hp == 0:
		seat.stats.falls += 1
		# Alone, nobody can help you up, so don't make a solo player wait for it.
		seat.downed_until = tick + (DOWNED_TICKS if player_count() > 1 else 3 * Config.TICK_RATE)
		seat.motor.sliding = false
		seat.motor.flying = false
		events.append(["down", seat.id])


func _act(seat: Seat, target: String, action: String, arg: String) -> String:
	if action == "again":
		if not ended:
			return "too_early"
		_restart()
		return ""
	if not seat.alive():
		return "downed"
	match action:
		"share":
			return case.share(seat.id, arg)
		"vote":
			return case.vote(seat.id, arg == "yes")
		"sight":
			return _sight(seat)
		"revive":
			var other: Seat = seats[target.to_int()] if target.is_valid_int() and target.to_int() in [0, 1, 2, 3] else null
			if other == null or other == seat or other.alive():
				return "unknown"
			if seat.motor.pos.distance_to(other.motor.pos) > INTERACT_RANGE:
				return "range"
			seat.reviving = other.id
			seat.revive_at = tick + REVIVE_TICKS
			return ""
	# Everything below happens at a place, so the player has to be there.
	if not world.spots.has(target):
		return "unknown"
	if not WorldBuilder.can_reach(get_world_3d().direct_space_state, seat.motor.pos, _spot(target), INTERACT_RANGE):
		return "range"
	match action:
		"examine":
			var before := case.facts.size()
			var code := case.examine(seat.id, target)
			seat.stats.found += case.facts.size() - before
			return code
		"talk":
			return case.talk(seat.id, target.trim_prefix("npc_"))
		"ask":
			var before := case.facts.size()
			var code := case.ask(seat.id, target.trim_prefix("npc_"), arg)
			seat.stats.found += case.facts.size() - before
			return code
		"set":
			return case.console(target, arg.to_int()) if arg.is_valid_int() else "range"
		"board":
			return case.board(seat.id)
		"propose":
			var parts := arg.split("|")
			return case.propose(seat.id, parts[0], parts[1], Array(parts[2].split(",", false))) if parts.size() == 3 else "bad_vote"
		"winch":
			var code := case.winch()
			if code == "":
				_wave_at = tick
				for h in hostiles:
					h.wake()
			return code
	return "unknown"


## Snowsight: shows the party what is worth walking to, and sends the nearest fox ahead to lead the way.
func _sight(seat: Seat) -> String:
	if tick < seat.sight_ready:
		return "cooldown"
	seat.sight_ready = tick + SIGHT_COOLDOWN
	var seen := []
	var goal := Vector3.INF
	for key in case.open_spots():
		if not world.spots.has(key):
			continue
		var at := _spot(key)
		var distance := seat.motor.pos.distance_to(at)
		if distance < SIGHT_RANGE:
			seen.append(key)
		if goal == Vector3.INF or distance < seat.motor.pos.distance_to(goal):
			goal = at
	var still := []
	for h in hostiles:
		if h.state != Hostile.State.DOWN and h.global_position.distance_to(seat.motor.pos) < SIGHT_RANGE:
			still.append(h.id)
	events.append(["sight", seat.id, seen, still])
	if goal != Vector3.INF and seat.motor.pos.distance_to(goal) < 140.0:
		var best: Animal = null
		for a in animals:
			if a.kind == "fox" and a.pos.distance_to(seat.motor.pos) < 45.0 \
					and (best == null or a.pos.distance_to(seat.motor.pos) < best.pos.distance_to(seat.motor.pos)):
				best = a
		if best != null:
			best.guide = true
			best.goal = goal
	return ""


func _restart() -> void:
	_populate()
	for s in seats:
		if s == null:
			continue
		s.checkpoint = "refuge"
		s.escaped = false
		s.stats = {"flown": 0.0, "befriended": 0, "downs": 0, "found": 0, "shots": 0, "hits": 0, "falls": 0}
		s.personal = case.data.personal[(s.id + rng.randi()) % case.data.personal.size()]
		_spawn(s)
	case.party_changed(player_count())
	for s in seats:
		if s != null and s.connected:
			send.emit(s, welcome(s))
			baseline(s)
			events.append(["respawn", s.id])


func _spawn(seat: Seat) -> void:
	var at := world.spawns[seat.id]
	var where := at.origin
	if seat.checkpoint != "refuge":
		var near: Vector3 = world.landmarks[seat.checkpoint] + Vector3(seat.id * 1.2 - 1.8, 0, 0)
		var ground := _ground(near + Vector3.UP * 2.0)
		where = ground if ground != Vector3.INF else near
	var held := seat.motor.held
	seat.motor = PlayerMotor.MotorState.new()
	seat.motor.held = held
	seat.motor.pos = where + Vector3.UP * 0.05
	seat.motor.facing = at.basis.get_euler().y + PI
	if seat.checkpoint == "refuge":
		seat.yaw = at.basis.get_euler().y
	seat.weapon = Weapon.WeaponState.new()
	seat.hp = Config.MAX_HP
	seat.downed_until = 0


func _attach(seat: Seat) -> void:
	seat.connected = true
	seat.token = Crypto.new().generate_random_bytes(16).hex_encode()
	seat.queue.clear()
	seat.idle_ticks = 0
	events.append(["join", seat.id, seat.name, CHARACTERS[seat.look]])
	case.party_changed(player_count())


func _roster() -> Array:
	var roster := []
	for s in seats:
		if s != null:
			roster.append([s.id, s.name, CHARACTERS[s.look]])
	return roster


func _snapshot() -> void:
	var players := []
	for s in seats:
		if s == null:
			continue
		var m := s.motor
		var bits := int(m.grounded) | int(m.on_ice) << 1 | int(m.sliding) << 2 \
			| int(s.buttons & (Config.B_AIM | Config.B_FIRE) != 0) << 3 | int(not s.alive()) << 4 \
			| int(not s.connected) << 5 | int(s.weapon.reload > 0) << 6 | int(m.flying) << 7 | int(m.windrun) << 8 \
			| int(m.dash > 0) << 9 | s.weapon.slot << 10 | int(s.reviving >= 0) << 11 | int(s.escaped) << 12
		players.append([s.id, _r(m.pos.x), _r(m.pos.y), _r(m.pos.z), _r(m.vel.x), _r(m.vel.y), _r(m.vel.z), _r(m.facing),
			_r(s.pitch), bits, s.hp])
	for s in seats:
		if s == null or not s.connected:
			continue
		var npcs := []
		for h in hostiles:
			var p := h.global_position
			if p.distance_to(s.motor.pos) < NPC_RANGE:
				npcs.append([h.id, _r(p.x), _r(p.y), _r(p.z), _r(h.yaw), h.state, int(100.0 * h.hp / h.spec.hp),
					int(h.observed and h.state == Hostile.State.STALK)])
		var out := {"k": tick, "a": s.last_seq, "me": s.motor.pack(), "wp": s.weapon.pack(), "p": players, "n": npcs}
		if not s.alive():
			out["dn"] = _r((s.downed_until - tick) / float(Config.TICK_RATE))
		if case.hold_left > 0.0:
			out["hold"] = snappedf(case.hold_left, 0.1)
		if tick % (Config.SNAPSHOT_EVERY * 3) == 0:
			var fauna := []
			for a in animals:
				if a.pos.distance_to(s.motor.pos) < ANIMAL_RANGE:
					fauna.append([a.id, snappedf(a.pos.x, 0.01), snappedf(a.pos.y, 0.01), snappedf(a.pos.z, 0.01),
						snappedf(a.yaw, 0.01), a.state])
			out["f"] = fauna
			out["st"] = snappedf(minf(s.stats[s.personal.stat], s.personal.goal), 1.0)
			out["sr"] = maxi(s.sight_ready - tick, 0)
		send.emit(s, Protocol.encode("s", out))


func _on_case_private(player: int, type: String, fields: Dictionary) -> void:
	var seat := seats[player]
	if seat != null and seat.connected:
		send.emit(seat, Protocol.encode(type, fields))


func _broadcast(text: String) -> void:
	for s in seats:
		if s != null and s.connected:
			send.emit(s, text)


func _spot(key: String) -> Vector3:
	var s: Array = world.spots[key]
	return Vector3(s[0], s[1], s[2])


func _ground(from: Vector3, depth := 40.0) -> Vector3:
	var hit := get_world_3d().direct_space_state.intersect_ray(
		PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * depth, Config.LAYER_WORLD))
	return hit.position if not hit.is_empty() else Vector3.INF


static func _r(v: float) -> float:
	return snappedf(v, 0.001)


## Compares every byte so timing says nothing about how much of a guess was right.
static func _same_token(a: String, b: String) -> bool:
	var x := a.to_utf8_buffer()
	var y := b.to_utf8_buffer()
	if x.size() != y.size():
		return false
	var diff := 0
	for i in x.size():
		diff |= x[i] ^ y[i]
	return diff == 0
