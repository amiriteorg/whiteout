class_name Room
extends Node3D
## Authoritative state for one party. Knows nothing about sockets: `send` carries one text frame for one seat.
## Never exported to the web client.

signal send(seat: Seat, text: String)

const COMMAND_BURST := 30.0
const AWAY := 45 * Config.TICK_RATE  # without touching anything: they have put it down, and are left alone until they pick it up
const NEUTRAL_AFTER := 15  # ticks without a command before the server steps the player itself
const DOWNED_TICKS := 20 * Config.TICK_RATE  # long enough to be reached in the big valley; alone it is 3 s, there is nobody to wait for
const INTERACT_RANGE := 3.0
const LOBBY_HOLD := 60 * Config.TICK_RATE  # a phone that falls asleep before the start finds its place and its hero again for a minute
const UNHEARD := 40  # ticks; a client that got its welcome answers within a round trip
const WINCH_REACH := 11.0
const PULL := [0.35, 0.65, 1.0, 1.3]  # by how many stand at the winch
const SHOWS := 7.0  # this near to each other
const SHOWING := 3 * Config.TICK_RATE  # and this long, and they show what they have found
const ONLY_AT := {"winch": "lift", "board": "board", "propose": "board"}  # what can only be done at one place
const SIGHT_COOLDOWN := 9 * Config.TICK_RATE
const SIGHT_RANGE := 60.0
const COLD := 6  # what open water takes, this often
const COLD_EVERY := 45
const REGEN_DELAY := 6 * Config.TICK_RATE
const NPC_RANGE := 110.0
const GIANT_RANGE := 430.0
const DRIFTERS := 3
const DARKENED := 18 * Config.TICK_RATE  # how long a lantern stays out after a Drifter has had it
const ANIMAL_RANGE := 150.0
const ANIMAL_EVERY := 6
const LANCE_RADIUS := 0.55
const ENEMY_WAKE_RANGE := 95.0
const BLOOM_TIME := 9 * Config.TICK_RATE
const VEIL_TIME := 8 * Config.TICK_RATE
const VEIL_RADIUS := 6.0
const THREAD_TIME := 4.5  # seconds for one person
const MEMORY_RANGE := 24.0
const SECRET_RANGE := 3.0
const BLOCK_COST := 14.0  # breath
const RING_SPEED := 9.0
const RING_REACH := 11.0

const PEACE := 22.0  # m; nobody wakes nearer than this to something that is awake
const GRACE := 4 * Config.TICK_RATE  # after waking at a checkpoint; half of it after a friend's hand
const SNAG_REACH := 0.6  # m; somebody who has not left this circle has not got anywhere
const HUNG_LONG := 60  # ticks
const STRAINED_LONG := 240


class Seat:
	var id := 0
	var look := 0
	var name := ""
	var token := ""
	var connected := false
	var held_until := 0  # tick at which a dropped seat is released
	var previous := ""  # the token before this one, until something is heard from whoever got the new one
	var attached := 0
	var named := true  # otherwise they go by their hero's name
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
	var still := 0  # commands since they last touched anything
	var yaw := 0.0
	var pitch := 0.0
	var buttons := 0
	var render_tick := 0.0
	var checkpoint := "refuge"
	var sight_ready := 0
	var escaped := false
	var beside := 0  # ticks next to a friend with something to show
	var personal := {}
	var orm := {}  # stage -> number of hints heard, plus the tales this traveller asked for
	var steed: Animal  # what this player is riding
	var thread := ""  # the seal they are holding a thread on
	var hidden := false  # inside a White Veil
	var below := false  # in the cave under the sanctuary
	var relics: Array[String] = []
	var dashed := -1000  # the tick of the last dash, until a blow is struck
	var hushed := false  # has heard what was kept there: the Still Ones notice them later
	var lamp := 0  # 0: lit whenever it is dark, 1: lit, 2: put out
	var darkened := 0  # until this tick their lantern has nothing left to burn
	var pressing := 0
	var pushed := 0  # the same, but also while they lie in the snow
	var line: Variant = null  # whom the Frostline under way has cut already
	var unseen_until := 0  # nobody looks for them before this tick
	var woke := 0  # times the cold has had them lately, and when it last did: see Wounds
	var woke_at := 0
	var grace_until := 0  # just back on their feet: neither found nor hurt, unless they strike first
	var lang := "en"
	var ready := false  # in the lobby
	var watching_until := 0  # protected only while the opening is playing
	var lines := Company.BURST
	var marked_at := -1000
	var way := Vector3.INF
	var trail: Array[Vector3] = []  # where they last walked freely, oldest first
	var calm: Array[Vector3] = []  # where they last stood on the ground with nothing awake around them, oldest first
	var snag := Vector3.INF  # where they have been since they last got anywhere
	var hung := 0  # ticks of falling there without coming down
	var strained := 0  # ticks of pushing there without moving
	var tried := 0  # the directions they pushed in, one bit for each eighth of a turn
	var stats := {"flown": 0.0, "befriended": 0, "downs": 0, "found": 0, "shots": 0, "hits": 0, "falls": 0}

	func alive() -> bool:
		return downed_until == 0

	func full() -> int:
		return Kit.of(look, "hp")


class Lance:
	var id := 0
	var pos := Vector3.ZERO
	var vel := Vector3.ZERO
	var damage := 0
	var life := 2.6


var case_path := ""
var case: CaseEngine
var hold_ticks := 90 * Config.TICK_RATE
var tick := 0
var step_probe: Callable  # optional observer of phase boundaries in an active room
var seats: Array[Seat] = []
var world: WorldBuilder.World
var hostiles: Array[Hostile] = []
var animals: Array[Animal] = []
var lances: Array[Lance] = []
var events: Array[Array] = []
var noise: Array[Array] = []  # [position, expiry tick]
var rng := RandomNumberGenerator.new()
var ended := false
var _last_page := {}  # what `end` said, for whoever comes back to it
var _next_id := 1000
var _unsettled := true  # animals still have to be put on the ground, which needs a running physics space
var _wave_at := 0
var _suited := 0  # the party size the Still Ones are matched to
var _escape_deadline := 0
const SQUALL_SPEED := 17.0  # with SQUALL_START and SQUALL_DEEP, the same as in Atmosphere, which the server never loads
const SQUALL_START := -700.0
const SQUALL_DEEP := 420.0
const SQUALL_SIGHT := 0.3

var dark := false
var squall: Array = []  # [way x, way z, tick it set out], or empty
var _next_squall := 200 * Config.TICK_RATE
var _sky_rng := RandomNumberGenerator.new()
var tonight := 0  # the seed this game grew from; clients need it to grow the same wilds
var valley_seed := 0  # 0: a new one every game. Tests set it.
var residents: Array[Resident] = []
var _places := {}  # token -> where somebody who fell out of the lobby was standing
var blooms: Array[Dictionary] = []  # {id, pos, yaw, until, body}
var veils: Array[Dictionary] = []  # {pos, until}
var opened := {}  # seal -> true
var threads := {}  # seal -> progress 0..1
var secrets: Array[Dictionary] = []  # {pos, title, text, found}
var remembered := {}  # memory -> true
var senses := Senses.new()
var arms := Arms.new(self)
var spells := Spells.new(self)
var company := Company.new(self)
var _starts_in_lobby := false
var vigil := Vigil.new(self)
var guide := Wayfarer.new(self)
var hoard := Hoard.new(self)
var skipping := Skipping.new(self)
var caller := Caller.new(self)
var blind := Blind.new(self)
var pace := Pace.new(self)
var lost := Lost.new(self)
var seven := Seven.new(self)
var first := First.new(self)
var wounds := Wounds.new(self)
var friends := Friends.new(self)
var loose: Loose
var rings: Array[Dictionary] = []  # frost running over the ground: {pos, r, hit}


func _init() -> void:
	seats.resize(Config.MAX_PLAYERS)


func _ready() -> void:
	_starts_in_lobby = company.lobby
	world = WorldBuilder.build(self, false)
	if world != null:
		senses.space = get_world_3d().direct_space_state
		senses.helpers = spells.helpers
		loose = Loose.new(self, world.loose)
		Hostile.way = Way.new(world.core)
		_populate()
	else:
		set_physics_process(false)


func open_story(path: String) -> bool:
	var next := CaseEngine.from_file(path)
	if next == null:
		return false
	if case != null:
		for key: String in case.traces:
			world.spots.erase(key)
	case = next
	case_path = path
	company.learn(path)
	case.private.connect(_on_case_private)
	case.public.connect(_broadcast_as)
	case.forced.connect(func(spot: String) -> void:
		arms._heard(_spot(spot), Hoard.LOUD)
		events.append(["forced", spot]))
	return true


func _populate() -> void:
	# Two seeds that say nothing about each other: clients are told the first, and the second deals the private objectives.
	var dice := Crypto.new().generate_random_bytes(12)
	tonight = valley_seed if valley_seed != 0 else maxi(dice.decode_u32(0), 1)
	rng.seed = hash([valley_seed, "private"]) if valley_seed != 0 else dice.decode_s64(4)
	WorldBuilder.grow(world, tonight, false)
	if not open_story(case_path):
		return
	for h in hostiles:
		h.queue_free()
	squall = []
	_next_squall = tick + 200 * Config.TICK_RATE
	_sky_rng.seed = tonight
	hostiles.clear()
	animals.clear()
	_unsettled = true
	_suited = 0
	lances.clear()
	rings.clear()
	arms.clear()
	spells.clear()
	loose.reset()
	Hostile.known = {}
	Hostile.hunting = {}
	ended = false
	_escape_deadline = 0
	for i in world.enemies.size():
		var e: Array = world.enemies[i]
		var h := Hostile.create(100 + i, "warden" if i % 4 == 3 else "sentinel", Vector3(e[0], e[1], e[2]), e[3])
		add_child(h)
		hostiles.append(h)
	for i in Pace.SMALL:
		var small := Hostile.create(Pace.FROST + i, "frostling", world.landmarks.lake + Vector3.UP * 300.0, 0.0)
		add_child(small)
		small.park(small.position)
		hostiles.append(small)
	first.reset()
	for i in DRIFTERS:
		var d := Drifter.gather(90 + i, i)
		add_child(d)
		d.global_position = world.landmarks.lake + Vector3.UP * 60.0
		hostiles.append(d)
	var n := 200
	for kind: String in world.wildlife:
		for area: Array in world.wildlife[kind]:
			if Spirit.KINDS.has(kind):
				animals.append(Spirit.new(n, kind, area, rng))
				n += 1
				continue
			if not Animal.SPECS.has(kind):
				continue
			# Tonight's valley: herds differ in size and have moved on a little since last time.
			var usual: int = {"reindeer": 5, "wolf": 3, "raven": 3, "hare": 2, "musk_ox": 4, "ptarmigan": 5}.get(kind, 1)
			var moved: Array = [area[0] + rng.randf_range(-9, 9), area[1], area[2] + rng.randf_range(-9, 9), area[3]]
			for k in maxi(usual + rng.randi_range(-1, 1), 1):
				animals.append(Animal.new(n, kind, moved, rng))
				n += 1
	for kind: String in world.wilds.herds:
		for area: Array in world.wilds.herds[kind]:
			if Spirit.KINDS.has(kind):
				animals.append(Spirit.new(n, kind, area, rng))
				n += 1
				continue
			for k in {"reindeer": 6, "musk_ox": 5, "ptarmigan": 5, "wolf": 3}.get(kind, 1):
				animals.append(Animal.new(n, kind, area, rng))
				n += 1
	for kind: String in Animal.RESIDENTS:
		for area: Array in Animal.RESIDENTS[kind]:
			animals.append(Animal.new(n, kind, area, rng))
			n += 1
	_populate_spirits(n)


func join(player_name: String, token: String, look := 0, lang := "en") -> Dictionary:
	if token != "":
		for seat in seats:
			if seat != null and (_same_token(seat.token, token) or _unheard(seat, token)):
				seat.named = player_name != ""
				if seat.named:
					seat.name = player_name
				seat.lang = lang
				_attach(seat)
				return {"seat": seat, "resumed": true}
	var order := range(seats.size())
	for old: String in _places.keys():
		if tick > _places[old].until:
			_places.erase(old)
		elif token != "" and _same_token(old, token):
			look = _places[old].look
			order.push_front(_places[old].id)
			_places.erase(old)
	for i: int in order:
		if seats[i] == null:
			var seat := Seat.new()
			seat.id = i
			seat.lang = lang
			var taken := seats.filter(func(s: Seat) -> bool: return s != null).map(func(s: Seat) -> int: return s.look)
			seat.look = look
			var people := Kit.PEOPLE.size()
			seat.look %= people
			while seat.look in taken and taken.size() < people:
				seat.look = (seat.look + 1) % people
			seat.named = player_name != ""
			seat.name = player_name if seat.named else String(Kit.PEOPLE[seat.look].name)
			seat.body = PlayerMotor.make_body()
			add_child(seat.body)
			seats[i] = seat
			seat.personal = case.data.personal[(i + rng.randi()) % case.data.personal.size()]
			seat.weapon = Weapon.WeaponState.of(seat.look)
			_spawn(seat)
			_attach(seat)
			return {"seat": seat, "resumed": false}
	return {}


## `left`: they said goodbye, so nobody holds their place and their hero is free again.
func drop(seat: Seat, left := false) -> void:
	seat.connected = false
	seat.motor.tailwind = 0
	seat.queue.clear()
	seat.buttons = 0
	seat.reviving = -1
	_unseat(seat)
	friends.let_go(seat.id)
	seat.held_until = tick + (0 if left else hold_ticks)
	events.append(["leave", seat.id, int(left)])
	seat.ready = false
	if company.lobby and not left:
		_places[seat.token] = {"id": seat.id, "look": seat.look, "until": tick + LOBBY_HOLD}
	if company.lobby:
		company.tell_lobby()
	case.party_changed(player_count(), seat.id, true)


func commands(seat: Seat, cmds: Array, render_tick: float) -> void:
	seat.render_tick = clampf(render_tick, tick - Config.MAX_REWIND_TICKS, tick)
	for c: Array in cmds:
		if c[0] <= seat.last_queued:
			continue  # duplicate or out of order
		seat.last_queued = c[0]
		if tick < seat.watching_until:
			seat.last_seq = c[0]
			continue
		seat.queue.append(c)
	while seat.queue.size() > int(COMMAND_BURST):
		seat.last_seq = seat.queue.pop_front()[0]


func act(seat: Seat, req: int, target: String, action: String, arg: String) -> void:
	var code := _act(seat, target, action, arg)
	send.emit(seat, Protocol.encode("res", {"req": req, "ok": code == "", "code": code}))


func welcome(seat: Seat, resumed := false) -> String:
	var fauna := []
	for a in animals:
		fauna.append([a.id, a.kind])
	return Protocol.encode("welcome", {
		"story": case.data.id, "wilds": tonight, "resumed": resumed,
		"wind": spells.wind_events(), "skipping": skipping.state(),
		"seals": opened.keys(), "blooms": blooms.map(func(b: Dictionary) -> Array: return [b.id, _r(b.pos.x), _r(b.pos.y), _r(b.pos.z), _r(b.yaw), (b.until - tick) / 60.0]),
		"loose": loose.moved(), "squall": squall, "ways": company.ways(), "lobby": company.state(), "deep": vigil.state(), "chests": hoard.state(), "snare": caller.welcome(seat), "flames": seven.lit, "lost": (2 if lost.shown else 1) if lost.on else 0, "first": first.welcome(), "bleeding": wounds.open.keys(), "friends": friends.pairs(), "relics": seat.relics,
		"id": seat.id, "token": seat.token, "tick": tick, "rate": Config.TICK_RATE, "snap": Config.SNAPSHOT_EVERY,
		"seq": seat.last_queued, "roster": _roster(), "fauna": fauna, "yaw": seat.yaw, "hostiles": hostiles.map(
			func(h: Hostile) -> Array: return [h.id, h.kind]),
	})


func baseline(seat: Seat) -> void:
	tell(seat, "stories", company.stories())
	case.baseline(seat.id)
	tell(seat, "goal", {"text": seat.personal.text, "goal": seat.personal.goal, "stat": seat.personal.stat})
	if ended:
		tell(seat, "end", _last_page)


func player_count() -> int:
	return seats.filter(func(s: Seat) -> bool: return s != null and s.connected).size()


func _physics_process(_delta: float) -> void:
	var profiling := step_probe.is_valid()
	if profiling:
		step_probe.call(&"begin")
	tick += 1
	if tick > 1 and case != null and case.traces.is_empty():
		for key: String in case.data.get("traces", {}):
			var site: Array = case.data.traces[key]
			var at := _ground(Vector3(site[0], 100, site[1]), 150)
			if at != Vector3.INF:
				world.spots[key] = [at.x, at.y, at.z, site[2]]
				case.traces[key] = world.spots[key]
		if not case.traces.is_empty():
			case.public.emit("obj", case.objective())
	if _unsettled and tick > 1:
		_unsettled = false
		for a in animals:
			if a.kind == "eagle" or a is Spirit and a.kind not in ["elk", "guardian", "bear", "lynx"]:
				continue
			a.pos = _ground(a.pos + Vector3.UP * 25.0, 60.0)
		animals = animals.filter(func(a: Animal) -> bool: return a.pos != Vector3.INF)
		senses.animals = animals
		senses.index()
		for a in animals:
			if a.kind != "eagle" and (not a is Spirit or a.kind in ["elk", "bear", "lynx"]):
				senses.place(a)
	Hostile.way.grow(get_world_3d().direct_space_state)
	_step_magic()
	if profiling:
		step_probe.call(&"world")
	for i in seats.size():
		var seat := seats[i]
		if seat == null:
			continue
		if not seat.connected and (tick >= seat.held_until or company.lobby):
			_unseat(seat)
			seat.body.queue_free()
			seats[i] = null
			events.append(["gone", i])
			case.party_changed(player_count(), i)
			# Keep the game through an outage, even when everybody lost signal together.
			# Only the last expired reservation releases this case for a new party.
			if not company.lobby and seats.count(null) == seats.size():
				events.clear()
				noise.clear()
				company.lobby = _starts_in_lobby
				_populate()
				return
			continue
		if company.lobby:
			seat.queue.clear()
			continue
		_step_seat(seat)
	if profiling:
		step_probe.call(&"players")
	company.step()
	if player_count() == 0:
		events.clear()
		return  # nobody is here: the valley holds its breath
	if company.lobby:
		_tell_events()
		return  # they are still getting dressed
	if _suited != player_count():
		_suited = player_count()
		for h in hostiles:
			h.suit(_suited)
			if h is Drifter:
				h.allowed = h.place < clampi((_suited + 1) / 2, 1, DRIFTERS)
	_step_hostiles()
	if profiling:
		step_probe.call(&"hostiles")
	arms.step()
	_step_lances()
	_step_rings()
	spells.step()
	loose.step()
	vigil.step()
	hoard.step()
	skipping.step()
	caller.step()
	blind.step()
	pace.step()
	lost.step()
	seven.step()
	first.step()
	wounds.step()
	friends.step()
	if profiling:
		step_probe.call(&"systems")
	if tick % ANIMAL_EVERY == 0:
		_step_animals()
		_step_squall()
	if profiling:
		step_probe.call(&"animals")
	_step_case()
	_tell_events()
	if profiling:
		step_probe.call(&"events")
	if tick % Config.SNAPSHOT_EVERY == 0:
		_snapshot()
	if profiling:
		step_probe.call(&"snapshots")


func _step_seat(seat: Seat) -> void:
	seat.budget = minf(seat.budget + 1.0, COMMAND_BURST)
	if not seat.alive() and tick >= seat.downed_until and _helped(seat) == null:  # nobody is taken out of a friend's hands
		seven.lose("snow", seat)
		wounds.spare(seat)
		_spawn(seat)
		seat.grace_until = tick + GRACE
		events.append(["respawn", seat.id])
	var warm := seat.relics.has("ember_heart") and lit(seat)
	if seat.alive() and seat.hp < wounds.ceiling(seat) and tick - seat.hurt_at > (REGEN_DELAY / 2 if warm else REGEN_DELAY) and tick % (3 if warm else 6) == 0:
		seat.hp = mini(seat.hp + 1, seat.full())
	if (tick + seat.id * 7) % COLD_EVERY == 0 and seat.alive() and seat.motor.grounded and WorldBuilder.wet(world, seat.motor.pos):
		_hurt(seat, COLD, Vector3.INF, Vector3.ZERO, "water")
		events.append(["splash", seat.id])
	_step_revive(seat)
	var fx := 0
	if seat.queue.is_empty():
		seat.idle_ticks += 1
		if seat.idle_ticks > NEUTRAL_AFTER:
			seat.buttons = 0
			seat.motor.aid = PlayerMotor.Aid.NONE
			fx |= PlayerMotor.step(seat.body, seat.motor, Vector2.ZERO, seat.yaw, seat.pitch, 0)
			Weapon.step(seat.weapon, 0, false)
	else:
		seat.idle_ticks = 0
	if seat.steed != null:
		seat.steed.pos = seat.motor.pos
		seat.steed.yaw = seat.motor.facing
	# Everything queued runs now; the token bucket is what stops a fast sender from moving faster.
	var from := seat.motor.pos
	var wish := Vector2.ZERO
	while not seat.queue.is_empty() and seat.budget >= 1.0:
		seat.budget -= 1.0
		var c: Array = seat.queue.pop_front()
		seat.last_seq = c[0]
		seat.yaw = c[2]
		seat.pitch = c[3]
		seat.buttons = c[4] if seat.alive() else 0
		if seat.buttons & ~seat.pressing & Config.B_LANTERN and tick >= seat.darkened:
			seat.lamp = 2 if lit(seat) else 1
		if seat.steed != null and seat.buttons & ~seat.pressing & Config.B_DASH:
			friends.protect(seat)
		# The view turns by itself at times and a held button can stick, so neither says that anybody is there.
		var touched: bool = c[1].length() > 0.1 or c[4] != seat.pushed or c[4] & (Config.B_FIRE | Config.B_AIM) != 0
		seat.pushed = c[4]
		seat.still = 0 if touched else seat.still + 1
		seat.pressing = seat.buttons
		wish = c[1]
		var before := seat.motor.pos
		seat.motor.aid = spells.assist(seat)
		var falling := seat.motor.plunge
		var step_fx := PlayerMotor.step(seat.body, seat.motor, c[1] if seat.alive() else Vector2.ZERO, seat.yaw, seat.pitch, seat.buttons)
		if step_fx & PlayerMotor.FX_AIR_DASH:
			spells.share_dash(seat)
		if step_fx & PlayerMotor.FX_PLUNGE:
			arms.plunged(seat, falling)
		fx |= step_fx
		if seat.motor.flying:
			seat.stats.flown += before.distance_to(seat.motor.pos)
		if Weapon.use(seat.weapon, seat.body, seat.motor, seat.yaw, seat.pitch, seat.buttons, seat.alive()):
			seat.grace_until = 0
			arms.fire(seat)
	_free(seat, from, wish)
	if fx != 0:
		events.append(["fx", seat.id, fx])
		if fx & (PlayerMotor.FX_DASH | PlayerMotor.FX_LAND_HARD | PlayerMotor.FX_SPELL_A | PlayerMotor.FX_SPELL_B):
			first.sound(seat.motor.pos, 20.0)
		if fx & (PlayerMotor.FX_SPELL_A | PlayerMotor.FX_SPELL_B):
			vigil.noise(seat, Vigil.SPELL)
		if fx & PlayerMotor.FX_DASH:
			seat.dashed = tick
		if fx & PlayerMotor.FX_LAND_HARD:
			vigil.noise(seat, Vigil.SPELL)
		if fx & PlayerMotor.FX_SPELL_A:
			spells.cast(seat, Kit.spell_id(seat.look, false))
		if fx & PlayerMotor.FX_SPELL_B:
			spells.cast(seat, Kit.spell_id(seat.look, true))
	if seat.steed != null and seat.motor.mount == PlayerMotor.NO_MOUNT:
		_unseat(seat)
	if not seat.motor.pos.is_finite() or not seat.motor.vel.is_finite() or seat.motor.pos.y < (Grotto.AT.y - 12.0 if seat.below else -30.0) or absf(seat.motor.pos.x) > Wilds.REACH + 90.0 or absf(seat.motor.pos.z) > Wilds.REACH + 90.0:
		_spawn(seat)
		events.append(["respawn", seat.id])
	if tick % 30 == seat.id and not seat.below:
		for key: String in world.landmarks:
			if seat.motor.pos.distance_to(world.landmarks[key]) < 16.0:
				seat.checkpoint = key
		if seat.motor.grounded and seat.alive() and (seat.calm.is_empty() or seat.calm[-1].distance_to(seat.motor.pos) > 6.0) and _peaceful(seat.motor.pos):
			seat.calm.append(seat.motor.pos)
			if seat.calm.size() > 12:
				seat.calm.pop_front()


## Nobody's evening ends in a crevice. Whoever hangs in one, or has pushed every way without getting
## anywhere, is put back where they last walked freely. Leaning on a wall is only one way.
func _free(seat: Seat, from: Vector3, wish: Vector2) -> void:
	var m := seat.motor
	if m.pos.distance_to(seat.snag) > SNAG_REACH:
		seat.snag = m.pos
		seat.hung = 0
		seat.strained = 0
		seat.tried = 0
		if m.grounded and (seat.trail.is_empty() or seat.trail[-1].distance_to(m.pos) > 2.0):
			seat.trail.append(m.pos)
			if seat.trail.size() > 8:
				seat.trail.pop_front()
		return
	if not seat.alive() or not m.pos.is_finite() or caller.holds(seat):
		return
	if not m.grounded and not m.flying and m.mount == PlayerMotor.NO_MOUNT and m.vel.y < -5.0:
		seat.hung += 1
	if wish.length() > 0.5 and from.distance_to(m.pos) < 0.02:
		seat.strained += 1
		seat.tried |= 1 << posmod(roundi((seat.yaw + wish.angle()) / (TAU / 8.0)), 8)
	var ways := 0
	for i in 8:
		ways += seat.tried >> i & 1
	if seat.hung < HUNG_LONG and (seat.strained < STRAINED_LONG or ways < 5):
		return
	var out := Vector3.INF
	for i in range(seat.trail.size() - 1, -1, -1):
		var at := seat.trail[i]
		if at.distance_to(m.pos) > 2.5 and not seat.body.test_move(Transform3D(Basis.IDENTITY, at + Vector3.UP * 0.25), Vector3.ZERO, null, 0.001, true):
			out = at
			seat.trail.resize(i)  # if it happens again at once, go back further
			break
	if out == Vector3.INF:
		out = Grotto.arrival(seat.id) if seat.below else _by_checkpoint(seat)
	print("freed seat=%d from %s to %s" % [seat.id, m.pos, out])
	m.pos = out + Vector3.UP * 0.05
	m.vel = Vector3.ZERO
	seat.snag = Vector3.INF


## Whoever is helping this person up right now, or null.
func _helped(seat: Seat) -> Seat:
	for s in seats:
		if s != null and s.connected and s.alive() and s.reviving == seat.id and s.motor.pos.distance_to(seat.motor.pos) <= INTERACT_RANGE:
			return s
	return null


func _step_revive(seat: Seat) -> void:
	if seat.reviving < 0:
		return
	var other := seats[seat.reviving]
	if other == null or other.alive() or not seat.alive() or seat.motor.pos.distance_to(other.motor.pos) > INTERACT_RANGE:
		seat.reviving = -1
	elif tick >= seat.revive_at:
		seat.reviving = -1
		other.downed_until = 0
		other.grace_until = tick + GRACE / 2
		other.hp = other.full() / 2
		other.hurt_at = tick
		events.append(["revive", other.id, seat.id])


func _step_hostiles() -> void:
	var targets := {}
	var eyes: Array[Seat] = []
	for seat in seats:
		if seat != null and seat.connected:
			eyes.append(seat)
			if seat.alive() and not away(seat) and not seat.escaped and not seat.hidden and not seat.below and tick >= maxi(maxi(seat.unseen_until, seat.grace_until), seat.watching_until) and not caller.holds(seat):
				targets[seat.id] = seat.motor.pos
	targets.merge(spells.bait())
	var views := {}
	for s in eyes:
		views[s.id] = s.yaw
	Hostile.pressing = {}
	Hostile.hunting = {}
	for h in hostiles:
		if h.target_id < 0:
			continue
		if h.attacking():
			Hostile.pressing[h.target_id] = Hostile.pressing.get(h.target_id, 0) + 1
		Hostile.hunting.get_or_add(h.target_id, []).append(h.id)
	var out: Array[Array] = []
	for h in hostiles:
		h.views = views
		h.active = h is Drifter
		if h.parked:
			continue
		var at := h.global_position
		for s in eyes:
			if s.motor.pos.distance_to(at) < ENEMY_WAKE_RANGE:
				h.active = true
				break
		if not h.active:
			continue
		if tick < h.hushed_until and h.state != Hostile.State.DOWN:
			continue
		if (tick + h.id) % 3 == 0:
			h.observed = _is_observed(h, eyes) or tick < h.held_by_stone
		out.clear()
		h.tick(friends.seen_by(h, targets), tick, out)
		# Wildlife has no physics bodies. Keep the rewind history on the same side of it too.
		var step := h.global_position - at
		if not h is Drifter and h.state != Hostile.State.DOWN and step.length_squared() < 1.0 and Hostile._flat(step).length_squared() > 0.000001 \
				and not senses.room_for(at, h.global_position, Hostile.girth(h.kind)):
			h.global_position = at
			if step.y < 0:
				h.move_and_collide(Vector3.UP * step.y)
			h.history[-1] = h.global_position
			h.go_round()
		for o: Array in out:
			match o[0]:
				"strike":
					if o[1] >= Spells.DECOY:
						if not friends.struck(o[1], o[2]):
							spells.broke(o[1])
					elif _hurt(seats[o[1]], o[2], h.global_position, o[3], h.kind):
						h.damage(12, o[1], h.global_position - seats[o[1]].motor.pos, 200.0)  # its own weight, thrown back at it
				"throw":
					_next_id += 1
					var lance := Lance.new()
					lance.id = _next_id
					lance.pos = o[1]
					lance.vel = o[2]
					lance.damage = o[3]
					lances.append(lance)
					events.append(["lance", lance.id, _r(o[1].x), _r(o[1].y), _r(o[1].z), _r(o[2].x), _r(o[2].y), _r(o[2].z)])
				"snatch":
					var caught: Seat = seats[o[1]] if o[1] < Spells.DECOY else null
					if caught == null:
						spells.broke(o[1])
					elif _hurt(caught, roundi(h.spec.damage * h.might), h.global_position, o[2], h.kind):
						h.damage(40, o[1], Vector3.UP * 6.0, 200.0)
					elif lit(caught) and not caught.escaped:
						caught.darkened = tick + DARKENED
						events.append(["snuffed", caught.id, DARKENED / Config.TICK_RATE])
				"ring":
					rings.append({"pos": o[1], "r": 0.6, "hit": {}, "damage": roundi(26 * h.might)})
					events.append(["ring", _r(o[1].x), _r(o[1].y), _r(o[1].z)])
				"horn":
					events.append(["horn", h.id])
					for other in hostiles:
						if other.active and other != h and other.global_position.distance_to(o[1]) < 40.0 and other.state != Hostile.State.DOWN:
							other.wake()


## True when any player has this point on screen: inside the view cone and not behind the world.
func _is_observed(h: Hostile, eyes: Array[Seat]) -> bool:
	var chest := h.global_position + Vector3.UP * 1.3
	h.aimed_at = false
	if spells.watches(chest):
		return true
	var space := get_world_3d().direct_space_state
	for s in eyes:
		var dir := Aim.direction(s.yaw, s.pitch)
		var eye := s.motor.pos + Vector3.UP * Config.PIVOT_HEIGHT - dir * 2.0
		var to := chest - eye
		if to.length() > (24.0 if in_squall(chest) or in_squall(s.motor.pos) else 90.0):
			continue
		var flat := Vector2(dir.x, dir.z).angle_to(Vector2(to.x, to.z))
		if absf(flat) > 0.74 or absf(to.normalized().y - dir.y) > 0.6:
			continue
		var head := s.motor.pos + Vector3.UP * Config.PIVOT_HEIGHT
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(head, chest, Config.LAYER_WORLD)).is_empty():
			if s.buttons & Config.B_AIM and dir.angle_to(chest - head) < 0.05 + 0.4 / maxf(to.length(), 1.0):
				h.aimed_at = true
			if s.relics.has("stone_eye"):
				h.held_by_stone = tick + 55
			return true
	return false


func _step_lances() -> void:
	var space := get_world_3d().direct_space_state
	for lance: Lance in lances.duplicate():
		var step := lance.vel * Config.DT
		lance.life -= Config.DT
		var end := Vector3.INF
		var wall := space.intersect_ray(PhysicsRayQueryParameters3D.create(lance.pos, lance.pos + step, Config.LAYER_WORLD))
		var reach := step.length()
		if not wall.is_empty():
			end = wall.position
			reach = lance.pos.distance_to(end)
		if friends.stops(lance):
			end = lance.pos
			reach = -1.0
		for s in seats:
			if s == null or not s.alive() or not s.connected:
				continue
			var d := Aim.ray_capsule(lance.pos, step.normalized(), s.motor.pos, LANCE_RADIUS, Config.CAPSULE_HEIGHT)
			if d <= reach:
				# The generous hit radius can protrude through cover before the tip reaches it.
				var at := lance.pos + step.normalized() * d
				var height := clampf(at.y - s.motor.pos.y, Config.CAPSULE_RADIUS, Config.CAPSULE_HEIGHT - Config.CAPSULE_RADIUS)
				if senses.blocked(at, s.motor.pos + Vector3.UP * height):
					continue
				if _hurt(s, lance.damage, lance.pos - step * 20.0, lance.vel * 0.18, "lance"):
					_send_back(s, lance)
				end = at
		if end != Vector3.INF or lance.life <= 0.0:
			lances.erase(lance)
			var at := end if end != Vector3.INF else lance.pos
			events.append(["lance_end", lance.id, _r(at.x), _r(at.y), _r(at.z)])
		else:
			lance.pos += step


## A shield raised at the last moment turns a lance round.
func _send_back(seat: Seat, lance: Lance) -> void:
	var b := Arms.Bolt.new()
	b.owner = seat.id
	b.vel = Aim.direction(seat.yaw, seat.pitch) * 40.0
	b.amount = 80
	arms.launch(b, Weapon.THROWN_BACK, lance.pos)


## Rings of frost run out along the ground. Whoever is off it when they pass is untouched.
func _step_rings() -> void:
	for ring: Dictionary in rings.duplicate():
		ring.r += RING_SPEED * Config.DT
		if ring.r > RING_REACH:
			rings.erase(ring)
			continue
		for s in seats:
			if s == null or not s.connected or not s.alive() or ring.hit.has(s.id):
				continue
			var to: Vector3 = s.motor.pos - ring.pos
			if absf(Vector2(to.x, to.z).length() - ring.r) < 0.45 and absf(to.y) < 2.5 and s.motor.grounded:
				ring.hit[s.id] = true
				if senses.blocked(ring.pos + Vector3.UP * 0.7, s.motor.pos + Vector3.UP * 0.7):
					continue  # it runs along the snow and breaks on a wall
				_hurt(s, ring.damage, ring.pos, Vector3(to.x, 0, to.z).normalized() * 5.0 + Vector3.UP * 4.0, "ring")


func lit(seat: Seat) -> bool:
	return seat.alive() and tick >= seat.darkened and (seat.lamp == 1 or (seat.lamp == 0 and (dark or seat.below)))


func in_squall(at: Vector3) -> bool:
	if squall.is_empty():
		return false
	var behind: float = SQUALL_START + (tick - int(squall[2])) * Config.DT * SQUALL_SPEED - Vector2(at.x, at.z).dot(Vector2(squall[0], squall[1]))
	return behind > 0.0 and behind < SQUALL_DEEP


## Now and then a wall of snow crosses the valley. Inside it nobody sees further than a few steps, and what stands still when it is
## watched is no longer watched.
func _step_squall() -> void:
	if not squall.is_empty():
		if (tick - int(squall[2])) * Config.DT * SQUALL_SPEED > SQUALL_DEEP - 2.0 * SQUALL_START:
			squall = []
		return
	if tick < _next_squall:
		return
	_next_squall = tick + int(_sky_rng.randf_range(300.0, 520.0) * Config.TICK_RATE)
	if case.data.stages[case.stage].weather in ["clear", "haze", "dusk", "night"]:
		var way := Vector2.from_angle(_sky_rng.randf_range(-0.7, 0.7))
		squall = [_r(way.x), _r(way.y), tick]
		events.append(["squall", squall[0], squall[1], tick])


## Everything that has a mind decides here, ten times a second.
func _step_animals() -> void:
	noise = noise.filter(func(n: Array) -> bool: return n[1] > tick)
	senses.space = get_world_3d().direct_space_state
	senses.world = world
	senses.now = tick * Config.DT
	var positions := PackedVector3Array()
	senses.players.clear()
	senses.noise.clear()
	senses.hunters.clear()
	senses.events.clear()
	for s in seats:
		if s != null and s.connected and not s.below:
			positions.append(s.motor.pos)
			senses.players.append({"id": s.id, "pos": s.motor.pos, "vel": s.motor.vel, "speed": s.motor.vel.length(), "yaw": s.yaw,
				"hidden": s.hidden, "mount": s.motor.mount, "look": s.look})
	for n in noise:
		senses.noise.append(n[0])
	for h in hostiles:
		if h.active and not h.state in [Hostile.State.STILL, Hostile.State.DOWN, Hostile.State.SEARCH]:
			senses.hunters.append({"id": h.id, "pos": h.global_position, "target": h.target_id})
	var weather: String = case.data.stages[case.stage].weather
	dark = weather in ["dusk", "night", "storm"]
	senses.night = weather in ["dusk", "night"]
	Hostile.shows.clear()
	Drifter.dark = dark and first.state == First.QUIET and not world.landmarks.is_empty()
	Drifter.roofed.clear()
	for s in seats:
		if s != null and s.connected:
			Hostile.shows[s.id] = (SQUALL_SIGHT if in_squall(s.motor.pos) else ((1.5 if lit(s) else 0.6) if dark else 1.0)) * (0.7 if s.hushed else 1.0) * friends.shows(s)
			if Hostile.shows[s.id] < Drifter.BRIGHT:
				continue  # A Drifter cannot see them anyway. No roof ray needed.
			# The lodge's seven flames and a hearth keep it off as well as a roof does.
			Drifter.roofed[s.id] = s.motor.pos.distance_to(world.landmarks.get("refuge", Vector3.INF)) < 24.0 or spells.warms(s.motor.pos) or not senses.space.intersect_ray(PhysicsRayQueryParameters3D.create(s.motor.pos + Vector3.UP * 1.8, s.motor.pos + Vector3.UP * 12.0, Config.LAYER_WORLD)).is_empty()
	senses.dread = caller.pos if caller.state != Caller.AWAY else Vector3.INF
	senses.dread_moves = caller.state == Caller.COMING
	if blind.state != Blind.AWAY:
		senses.dread = blind.pos
		senses.dread_moves = blind.state == Blind.RUSHES
	senses.storm = weather in ["storm", "whiteout"]
	senses.animals = animals
	senses.index()
	for a in animals:
		if a.friend >= 0:
			friends.think(a)
			continue
		var near := INF
		for at in positions:
			near = minf(near, a.pos.distance_to(at))
		if near > (a.spec.view if a is Spirit else ANIMAL_RANGE) + 30.0 and not (a is Spirit and a.kind in ["owl", "manta", "ribbon_fox"]):
			continue
		friends.woo(a)
		a.think(senses)
		if near < 3.2 and not a.state in [Animal.State.RUN, Animal.State.FLY, Animal.State.RIDDEN, Animal.State.HIDDEN] and a.kind != "eagle":
			for s in seats:
				if s != null and s.connected and s.motor.pos.distance_to(a.pos) < 3.2 and s.stats.befriended == 0:
					s.stats.befriended = 1
					events.append(["befriend", s.id, a.id])
	for r in residents:
		r.think(senses)
	guide.step()
	for e in senses.events:
		if e[0] == "knock":
			for h in hostiles:
				if h.id == e[1] and h.state != Hostile.State.DOWN:
					h.damage(9999, -1)
					events.append(["npc_down", h.id, -1])
		else:
			events.append(e)
	_step_secrets()


## The ancient ones that aren't tied to a feeding ground in the layout.
func _populate_spirits(n: int) -> void:
	residents.clear()
	opened.clear()
	vigil.reset()
	guide.reset()
	hoard.reset()
	skipping = Skipping.new(self)
	caller.reset()
	blind.reset()
	pace.reset()
	lost.reset()
	seven.reset()
	wounds.reset()
	friends.reset()
	threads.clear()
	remembered.clear()
	veils.clear()
	for b in blooms:
		b.body.queue_free()
	blooms.clear()
	for key: String in world.seals:
		WorldBuilder.set_seal(world, key, 0.0)
	for s in seats:
		if s != null:
			s.steed = null
			s.thread = ""
	for key: String in world.spots:
		if key.begins_with("npc_"):
			residents.append(Resident.new(key, world.spots[key], rng))
	var add := func(kind: String, at: Array, path: Array[Vector3] = []) -> Spirit:
		var spirit := Spirit.new(n + _born, kind, at, rng)
		_born += 1
		if not path.is_empty():
			spirit.path = path
			spirit._leg = rng.randi() % path.size()
			spirit.pos = path[spirit._leg]
		animals.append(spirit)
		return spirit
	_born = 0
	if world.seals.has("eyrie") and not world.perches.is_empty():
		var nest: Vector3 = world.seals.eyrie.pos
		var perches := WorldBuilder.points(world.perches)
		var first := perches[0]
		for p in perches:
			if p.distance_to(nest) < first.distance_to(nest):
				first = p
		var owl: Spirit = add.call("owl", [first.x, first.y, first.z, 0.0, world.seals.eyrie.yaw])
		owl.perches = perches
	if world.seals.has("sanctuary"):
		var door: Vector3 = world.seals.sanctuary.pos
		var out := Vector3(sin(world.seals.sanctuary.yaw), 0, cos(world.seals.sanctuary.yaw))
		var rest: Vector3 = door + out * 9.0 + out.cross(Vector3.UP) * 4.5
		var guardian: Spirit = add.call("guardian", [rest.x, rest.y, rest.z, 0.0, world.seals.sanctuary.yaw])
		guardian.post = door + out * 2.6
	for i in 2:
		if world.paths.manta.size() > 2:
			add.call("manta", [0, 0, 0, 0.0], world.paths.manta)
	if world.paths.walker.size() > 2:
		add.call("branchwalker", [0, 0, 0, 0.0], world.paths.walker)
	if world.paths.serpent.size() > 2:
		add.call("serpent", [0, 0, 0, 0.0], world.paths.serpent)
	for key: String in world.memories:
		var at: Array = world.memories[key][0]
		add.call("wisp", [at[0], at[1], at[2], 0.0])
	var centre: Vector3 = world.landmarks.lake
	add.call("spirit_wolf", [centre.x, centre.y, centre.z, 10.0])
	if not world.secrets.is_empty():
		add.call("ribbon_fox", [centre.x, centre.y, centre.z, 10.0])
	deal_secrets()
	for site in world.wilds.sites:
		if site.kind == "stones":
			add.call("wisp", [site.pos.x, site.pos.y, site.pos.z, 0.0])
	var luck := RandomNumberGenerator.new()  # its own, so that whoever was here before stays where they were
	luck.seed = tonight
	animals.append(Spirit.new(n + _born, "bear", [-66.0, 30.0, 74.0, 16.0], luck))  # at the edge of the woods
	_born += 1
	for i in 2:  # and two mantas that fly the long way round, along the mountains
		if world.paths.manta_far.size() > 2:
			var far := Spirit.new(n + _born, "manta", [0, 0, 0, 0.0], luck)
			_born += 1
			far.spec = far.spec.duplicate()
			far.spec.view = 260.0  # nobody in the old valley is told of them, so they cost its players nothing
			far.path = world.paths.manta_far
			far._leg = (i * far.path.size()) / 2
			far.pos = far.path[far._leg]
			animals.append(far)
	for kind: String in world.far_wildlife:
		for area: Array in world.far_wildlife[kind]:
			for k in 1 if Spirit.KINDS.has(kind) else {"reindeer": 5, "wolf": 3, "raven": 3, "hare": 2, "musk_ox": 4, "ptarmigan": 5}.get(kind, 1):
				animals.append(Spirit.new(n + _born, kind, area, luck) if Spirit.KINDS.has(kind) else Animal.new(n + _born, kind, area, luck))
				_born += 1


func deal_secrets() -> void:
	secrets.clear()
	# Which story lies where changes every game.
	var texts: Array = case.data.get("secrets", []).duplicate()
	for i in world.secrets.size():
		if texts.is_empty():
			break
		var pick: Dictionary = texts.pop_at(rng.randi() % texts.size())
		var at: Array = world.secrets[i]
		secrets.append({"pos": Vector3(at[0], at[1], at[2]), "title": pick.title, "text": pick.text, "found": false})
	texts = case.data.get("wilds", []).duplicate()
	for at in world.wilds.secrets:
		if texts.is_empty():
			break
		var pick: Dictionary = texts.pop_at(rng.randi() % texts.size())
		secrets.append({"pos": at, "title": pick.title, "text": pick.text, "found": false})
	# In the wide land each place has its own.
	texts = case.data.get("far", [])
	for i in mini(world.far_secrets.size(), texts.size()):
		var at: Array = world.far_secrets[i]
		secrets.append({"pos": Vector3(at[0], at[1], at[2]), "title": texts[i].title, "text": texts[i].text, "found": false})

var _born := 0


func _step_secrets() -> void:
	for a in animals:
		if a.kind == "ribbon_fox" and a.state == Animal.State.HIDDEN and a.wait == 0.0:
			for i in secrets.size():
				for p in senses.players:
					if not secrets[i].found and p.pos.distance_to(secrets[i].pos) < 75.0 and p.pos.distance_to(secrets[i].pos) > 16.0:
						a.secret = i
						a.goal = secrets[i].pos
	for i in secrets.size():
		if secrets[i].found:
			continue
		for s in seats:
			if s != null and s.connected and s.alive() and s.motor.pos.distance_to(secrets[i].pos) < SECRET_RANGE:
				secrets[i].found = true
				var count := secrets.filter(func(x: Dictionary) -> bool: return x.found).size()
				events.append(["secret", s.id, count, secrets.size()])
				tell(s, "read", {"title": secrets[i].title, "text": secrets[i].text, "passing": true})
				break


# --- magic --------------------------------------------------------------------------------------------------------

func _bloom(seat: Seat) -> void:
	var ahead := seat.motor.pos + Vector3.FORWARD.rotated(Vector3.UP, seat.yaw) * 3.4
	var ground := _ground(ahead + Vector3.UP * 3.0, 9.0)
	if ground == Vector3.INF:
		ground = seat.motor.pos
	_next_id += 1
	var bloom := {"id": _next_id, "pos": ground, "yaw": seat.yaw, "until": tick + BLOOM_TIME, "body": WorldBuilder.bloom_body(ground, seat.yaw)}
	add_child(bloom.body)
	blooms.append(bloom)
	hoard.chilled(ground, 2.0, seat.id)
	events.append(["bloom", seat.id, bloom.id, _r(ground.x), _r(ground.y), _r(ground.z), _r(seat.yaw), BLOOM_TIME / 60.0])
	while blooms.size() > Config.MAX_PLAYERS * 2:
		blooms[0].until = 0
		break


func _step_magic() -> void:
	PlayerMotor.moving_air = moving_air()
	for b: Dictionary in blooms.duplicate():
		if tick >= b.until:
			b.body.queue_free()
			blooms.erase(b)
			events.append(["bloom_end", b.id])
	if not veils.is_empty():
		veils = veils.filter(func(v: Dictionary) -> bool: return v.until > tick)
	for s in seats:
		if s != null:
			s.hidden = spells.cloaks(s) or friends.hides(s) or (not veils.is_empty() and veils.any(func(v: Dictionary) -> bool: return s.motor.pos.distance_to(v.pos) < VEIL_RADIUS))
	_step_threads()
	for key: String in opened:
		var seal: Dictionary = world.seals[key]
		if seal.open < 1.0:
			WorldBuilder.set_seal(world, key, minf(seal.open + Config.DT / 3.5, 1.0))


## Air rises in the wake of the Sky Mantas; a glider that keeps under one is carried across the valley.
func moving_air() -> Array[Array]:
	var out: Array[Array] = []
	for a in animals:
		if a.kind == "manta" and a.friend < 0 and a.rider < 0:
			out.append([a.pos + Vector3.DOWN * 34.0, 13.0, 32.0])
	for c in spells.columns:
		out.append([c.pos, Spells.AIR_RADIUS, Spells.AIR_HEIGHT])
	return out


func _step_threads() -> void:
	var holding := {}
	for s in seats:
		if s == null or s.thread == "":
			continue
		if not s.connected or not s.alive() or s.motor.mount != 0 or not _can_thread(s, s.thread):
			events.append(["thread", s.id, ""])
			s.thread = ""
			continue
		holding[s.thread] = holding.get(s.thread, 0) + 1
	for key: String in holding:
		if animals.any(func(a: Animal) -> bool: return key == "sanctuary" and a is Spirit and a.blocks_seal()):
			continue
		threads[key] = threads.get(key, 0.0) + Config.DT / THREAD_TIME * holding[key]
		if tick % 6 == 0:
			events.append(["seal", key, snappedf(minf(threads[key], 1.0), 0.01)])
		if threads[key] >= 1.0:
			_open_seal(key)
	for key: String in threads.keys():
		if not holding.has(key) and not opened.has(key):
			threads[key] = maxf(threads[key] - Config.DT * 0.1, 0.0)


func _open_seal(key: String) -> void:
	opened[key] = true
	threads.erase(key)
	events.append(["opened", key])
	if key == "sanctuary":
		vigil.unlock()
	friends.opened(key)
	for s in seats:
		if s != null and s.thread == key:
			s.thread = ""
			events.append(["thread", s.id, ""])
	if key == "eyrie":
		for a in animals:
			if a.kind == "owl":
				(a as Spirit).awake = true


func _can_thread(s: Seat, key: String) -> bool:
	if not world.seals.has(key) or opened.has(key):
		return false
	var at: Vector3 = world.seals[key].pos + Vector3.UP * 1.6
	var head := s.motor.pos + Vector3.UP * Config.PIVOT_HEIGHT
	if head.distance_to(at) > Config.THREAD_RANGE or Aim.direction(s.yaw, s.pitch).angle_to(at - head) > 0.9:
		return false
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(head, at, Config.LAYER_WORLD))
	return hit.is_empty() or hit.position.distance_to(at) < 1.6


func _mount(seat: Seat, target: String) -> String:
	if seat.motor.mount != 0:
		return "too_early"
	for a in animals:
		if str(a.id) != target:
			continue
		var asked := friends.meet(seat, a)
		if asked != "?":
			return asked
		var spirit := a
		if seat.motor.pos.distance_to(spirit.pos) > Beasts.TABLE[spirit.kind].get("asks", Friends.REACH):
			return "range"
		if not _fits_beside(seat, spirit.pos):
			return "range"
		spirit.mount_by(seat.id)
		seat.steed = spirit
		seat.thread = ""
		var m := seat.motor
		m.pos = spirit.pos + Vector3.UP * 0.05
		m.vel = Vector3.ZERO
		m.facing = spirit.yaw
		m.sliding = false
		m.flying = false
		m.windrun = false
		m.dash = 0
		m.mount = Beasts.TABLE[spirit.kind].mount
		events.append(["ride", seat.id, spirit.id])
		return ""
	return "unknown"


## Mounting cannot move a player across a wall or leave them inside the saddle's surroundings.
func _fits_beside(seat: Seat, at: Vector3) -> bool:
	# A step above the snow: closer than this, any slope over thirty degrees would count as a wall.
	var destination := Transform3D(Basis.IDENTITY, at + Vector3.UP * 0.25)
	if seat.body.test_move(destination, Vector3.ZERO, null, 0.001, true):
		return false
	var chest := Vector3.UP * 0.8
	var space := get_world_3d().direct_space_state
	return Aim.sweep(space, Aim.probe(Config.CAPSULE_RADIUS), seat.motor.pos + chest, at + chest) == at + chest


## Try both sides before falling back to the ground directly underneath. Never pick a roof overhead.
func beside(seat: Seat, offset: Vector3, animal: Animal = null) -> Vector3:
	var at := seat.motor.pos
	for turn: float in [0.0, PI, PI * 0.5, -PI * 0.5, PI * 0.25, -PI * 0.25]:
		var ground := _ground(at + offset.rotated(Vector3.UP, turn) + Vector3.UP * 0.8, 2.0)
		if ground != Vector3.INF and _fits_beside(seat, ground) and senses.vacant(ground, animal):
			return ground
	var below := _ground(at + Vector3.UP * 0.4, 250.0)
	return below if below != Vector3.INF else at


## Puts whatever they were riding down beside them.
func _unseat(seat: Seat) -> void:
	if seat.steed == null or not is_inside_tree():  # the game is being closed: there is no snow left to be put down on
		return
	var steed := seat.steed
	seat.steed = null
	seat.motor.mount = PlayerMotor.NO_MOUNT
	var side := Vector3(cos(seat.motor.facing), 0, -sin(seat.motor.facing)) * 1.6
	var ground := beside(seat, side, steed)
	steed.set_down(ground, seat.motor.facing)
	if steed is Spirit and Beasts.TABLE[steed.kind].has("flies") and seat.motor.pos.y - ground.y > 6.0:
		steed.pos = seat.motor.pos  # in the air the rider jumps clear, the owl flies off by itself
		steed.goal = ground
		steed.state = Animal.State.FLY
	events.append(["unride", seat.id, steed.id])


## A place that remembers shows what happened there, to everybody near. No faces, no names.
func _recall(seat: Seat) -> void:
	var echoes: Dictionary = case.data.get("echoes", {})
	for key: String in world.memories:
		var at: Array = world.memories[key][0]
		if not echoes.has(key) or seat.motor.pos.distance_to(Vector3(at[0], at[1], at[2])) > MEMORY_RANGE:
			continue
		events.append(["echo", key, echoes[key].actors, echoes[key].text])
		remembered[key] = true
		return


## How fast the winch turns. Two or three at it are best; it never stops, so nobody can hold up the others.
func _pull() -> float:
	if case.hold_left <= 0.0 or player_count() < 2:
		return 1.0
	var near := 0
	for s in seats:
		near += int(s != null and s.connected and s.alive() and s.motor.pos.distance_to(_spot("lift")) < WINCH_REACH)
	return PULL[mini(near, Config.TEAM)]


## What somebody has found is shown to a friend by standing together for a moment. No page has to be opened for it.
func _show_and_tell() -> void:
	if tick % 15 != 0 or case.party_size < 2:
		return
	for s in seats:
		if s == null or not s.connected:
			continue
		var beside := s.alive() and s.motor.mount == 0 and seats.any(func(o: Seat) -> bool:
			return o != null and o != s and o.connected and o.alive() and o.below == s.below and o.motor.pos.distance_to(s.motor.pos) < SHOWS)
		var held: String = case.held_by(s.id) if beside else ""
		if held == "":
			s.beside = 0
			continue
		s.beside += 15
		if s.beside >= SHOWING:
			s.beside = 0
			case.share(s.id, held)


func _step_case() -> void:
	if tick % 30 == 0:
		var there := seats.filter(func(s: Seat) -> bool: return s != null and s.connected and not away(s)).map(func(s: Seat) -> int: return s.id)
		if not there.is_empty():
			case.regroup(there)
	case.tick_hold(Config.DT * _pull())
	case.tick_dials(Config.DT)
	_show_and_tell()
	case.tick_ballot(Config.DT)
	if case.waiting_cue == "windows":
		var board := _spot("board")
		for s in seats:
			if s != null and s.connected and s.alive() and s.motor.pos.distance_to(board) < 22.0:
				case.waiting_cue = ""
				for r in residents:
					r.watch_windows(board)
				events.append(["windows"])
				break
	var stage := case.stage_id()
	if stage == "hold":
		if tick >= _wave_at:
			_wave_at = tick + 9 * Config.TICK_RATE
			_send_wave(_spot("lift"), clampi(player_count(), 2, 4), clampi(player_count() + 1, 3, 6))
	elif stage == "leave" and not ended and not first.over():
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
		elif _escape_deadline > 0 and first.state in [First.UP, First.KNEELING]:
			_escape_deadline += 1  # the gate waits for whoever is still down on the ice with it
		if living > 0 and (here == living or (_escape_deadline > 0 and tick > _escape_deadline)):
			_finish()


## Still Ones nobody has anything to do with arrive round a place, already awake, where nobody is looking. Never more than `most` there at once.
func _send_wave(to: Vector3, many: int, most := 6) -> void:
	var free: Array[Hostile] = []
	var fallen: Array[Hostile] = []
	for h in hostiles:
		if h is Listener or h is Drifter or h.figure or h.kind == "frostling":
			continue
		if h.state == Hostile.State.DOWN:
			if not h.observed and h.timer < Hostile.DOWN_TIME - 6.0:
				fallen.append(h)
		elif h.global_position.distance_to(to) < 40.0 and (h.awake or h.target_id >= 0):
			most -= 1
		elif not h.observed and h.target_id < 0 and h.state in [Hostile.State.STILL, Hostile.State.SEARCH, Hostile.State.STALK, Hostile.State.AWAKE]:
			free.append(h)
	# When there are not enough of them left, some that broke stand up again out there.
	for h in free + fallen:
		if many <= 0 or most <= 0:
			return
		var ground := _way_in(to)
		if ground == Vector3.INF:
			return
		h.global_position = ground
		h.home = ground
		h.hp = h.full
		h.history.clear()
		if h.state == Hostile.State.DOWN:
			h.awake = false
			h._enter(Hostile.State.STILL)
		h.wake()
		many -= 1
		most -= 1


## Firm ground 24 m from a place: behind everybody's back if there is any.
func _way_in(to: Vector3) -> Vector3:
	var any := Vector3.INF
	var from := rng.randf() * TAU
	for i in 12:
		var around := to + Vector3(24.0, 0, 0).rotated(Vector3.UP, from + i * TAU / 12.0 * 5.0)
		var ground := _ground(around + Vector3.UP * 14.0)
		if ground == Vector3.INF or absf(ground.y - to.y) > 7.0:
			continue
		if not seats.any(func(s: Seat) -> bool: return s != null and s.connected and Aim.direction(s.yaw, 0.0).dot(Hostile._flat(ground - s.motor.pos).normalized()) > 0.6):
			return ground
		any = ground
	return any


func _finish() -> void:
	_close(case.escape())


## The last flame is out. The page says what put them out, and nothing of what really happened to Aksel: that is still there to be found.
func lose() -> void:
	var ending: Dictionary = case.data.endings.lost
	_close({"outcome": "lost", "title": ending.title, "text": ending.text, "chain": [], "out": seven.out})


func _close(fields: Dictionary) -> void:
	ended = true
	case.proposal = {}  # neither a late answer nor a departure can decide it after the last flame
	var party := []
	for s in seats:
		if s == null:
			continue
		var done: bool = s.stats[s.personal.stat] >= s.personal.goal
		party.append({"id": s.id, "name": s.name, "character": Kit.of(s.look, "model"), "stats": s.stats, "goal": s.personal.text,
			"done": done, "title": s.personal.title if done else ""})
	fields["party"] = party
	fields["solved"] = case.outcome == "solved"
	if not fields.solved and not case.accused.is_empty():
		fields["accused"] = case.accused.duplicate()
	fields["night"] = case.night(fields)
	_last_page = fields
	_broadcast_as("end", fields)


## Returns true when a shield turned the blow at the last moment.
## `why` is what did it, for the words on their screen: a kind of creature, or "water", "lance", "ring" ...
func _hurt(seat: Seat, amount: int, from := Vector3.INF, push := Vector3.ZERO, why := "") -> bool:
	seat.motor.angel = 0
	if seat == null or not seat.alive() or seat.escaped or away(seat) or first.over() or tick < maxi(seat.watching_until, seat.grace_until):
		return false
	seat.hurt_at = tick
	amount = wounds.spared(seat, friends.softened(seat, amount))
	if from != Vector3.INF and seat.weapon.blocking():
		var to := Hostile._flat(from - seat.motor.pos)
		if to.length() < 0.5 or to.normalized().dot(Vector3.FORWARD.rotated(Vector3.UP, seat.yaw)) > 0.1:
			var parried := seat.weapon.guard <= Weapon.PARRY_TICKS
			if parried:
				events.append(["block", seat.id, 1])
				seat.weapon.riposte = Weapon.RIPOSTE_TICKS
				return true
			if not Weapon.covers(seat.weapon.kind()):
				return _wound(seat, roundi(amount * 0.8), from, push, why)
			events.append(["block", seat.id, 0])
			seat.motor.breath = maxf(seat.motor.breath - BLOCK_COST, 0.0)
			amount = roundi(amount * (0.12 if seat.motor.breath > 0.0 else 0.6))
			push *= 0.4
	return _wound(seat, amount, from, push, why)


func _wound(seat: Seat, amount: int, from: Vector3, push: Vector3, why: String) -> bool:
	seat.hp = maxi(seat.hp - amount, 0)
	if push != Vector3.ZERO and seat.motor.mount == PlayerMotor.NO_MOUNT:
		PlayerMotor.push(seat.motor, push)
	events.append(["hit", seat.id, seat.hp, amount, _r(from.x) if from != Vector3.INF else 0.0, _r(from.z) if from != Vector3.INF else 0.0, why])
	wounds.struck(seat)
	if seat.hp == 0:
		seat.stats.falls += 1
		# Alone, nobody can help you up, so don't make a solo player wait for it.
		_unseat(seat)
		seat.downed_until = tick + (DOWNED_TICKS if player_count() > 1 else 3 * Config.TICK_RATE)
		seat.motor.sliding = false
		seat.motor.flying = false
		events.append(["down", seat.id])
	return false


func away(seat: Seat) -> bool:
	return seat.still > AWAY


func _act(seat: Seat, target: String, action: String, arg: String) -> String:
	seat.still = 0
	if action == "again":
		if not ended:
			return "too_early"
		if arg == "lobby":
			company.replay()
		_restart()
		return ""
	if target == "self" and action in ["lang", "mark", "way", "ready", "look", "begin", "story"]:
		return company.act(seat, action, arg)
	if target == "self" and action == "skip" and seat.watching_until > tick:
		seat.watching_until = 0
		return ""
	if ended or company.lobby or tick < seat.watching_until:
		return "too_early"
	if action == "vote":  # lying in the snow takes nobody's say away
		if target.begins_with("board:") and target != "board:%d" % int(case.proposal.get("n", -1)):
			return "no_vote"
		return case.vote(seat.id, arg == "yes")
	if not seat.alive():
		return "downed"
	match action:
		"share":
			return case.share(seat.id, arg)
		"pin", "unpin":
			return case.pin(arg, action == "pin") if target == "board" else "unknown"
		"sight":
			return _sight(seat)
		"revive":
			var other: Seat = seats[target.to_int()] if target.is_valid_int() and target.to_int() >= 0 and target.to_int() < seats.size() else null
			if other == null or other == seat or other.alive():
				return "unknown"
			if seat.motor.pos.distance_to(other.motor.pos) > INTERACT_RANGE:
				return "range"
			if seat.reviving == other.id:
				return ""  # asked again, it doesn't begin again
			seat.reviving = other.id
			seat.revive_at = tick + roundi(Config.REVIVE_TICKS * float(Kit.of(seat.look, "revive")))
			return ""
		"ride":
			return _mount(seat, target)
		"thread":
			if arg == "off":
				if seat.thread != "":
					seat.thread = ""
					events.append(["thread", seat.id, ""])
				return ""
			if not _can_thread(seat, target):
				return "range"
			if seat.thread != target:
				seat.thread = target
				events.append(["thread", seat.id, target])
			return ""
	if target == Wayfarer.KEY:
		return guide.act(seat, action, arg)
	var chest := hoard.act(seat, target, action, arg)
	if chest != "?":
		return chest
	var stone := caller.act(seat, target, action)
	if stone != "?":
		return stone
	var ice := first.act(seat, target, action)
	if ice != "?":
		return ice
	var there := vigil.act(seat, target, action)
	if there != "?":
		return there
	# Everything below happens at a place, so the player has to be there.
	if not world.spots.has(target):
		return "unknown"
	var place := _spot(target)
	for r in residents:
		if r.key == target:
			place = r.pos
	if ONLY_AT.get(action, target) != target:
		return "unknown"
	if seat.motor.mount != 0:
		return "mounted"
	if not WorldBuilder.can_reach(get_world_3d().direct_space_state, seat.motor.pos, place, INTERACT_RANGE, target.begins_with("npc_")):
		return "range"
	for r in residents:
		if r.key == target:
			r.addressed(seat.id)
	match action:
		"examine":
			var before := case.facts.size()
			var code := case.examine(seat.id, target, arg, Kit.of(seat.look, "opens"))
			seat.stats.found += case.facts.size() - before
			return code
		"talk":
			return case.talk(seat.id, target.trim_prefix("npc_"), first.state in [First.UP, First.KNEELING])
		"ask":
			var before := case.facts.size()
			var code := case.ask(seat.id, target.trim_prefix("npc_"), arg)
			seat.stats.found += case.facts.size() - before
			return code
		"set":
			var code := case.console(target, arg.to_int(), seat.id) if arg.is_valid_int() else "range"
			if code == "" and case.waits_for_hands():
				events.append(["hands"])
			return code
		"board":
			return case.board(seat.id)
		"propose":
			if not case.proposal.is_empty():  # two boards can submit before either sees the ballot
				return "taken"
			var parts := arg.split("|")
			return case.propose(seat.id, parts[0], parts[1], Array(parts[2].split(",", false))) if parts.size() == 3 else "bad_vote"
		"winch":
			var code := case.winch()
			if code == "":
				_wave_at = tick
				for h in hostiles:
					if h.active:  # the others come in waves
						h.wake()
			return code
	return "unknown"


## Snowsight: shows the party what is worth walking to, and sends the nearest fox ahead to lead the way.
func _sight(seat: Seat) -> String:
	if tick < seat.sight_ready:
		return "cooldown"
	seat.sight_ready = tick + SIGHT_COOLDOWN
	var moth := seat.relics.has("moth_lantern")
	var reach: float = SIGHT_RANGE * float(Kit.of(seat.look, "sight")) * (1.7 if moth else 1.0)
	var seen := []
	var goal := Vector3.INF
	for key in case.open_spots():
		if not world.spots.has(key):
			continue
		var at := _spot(key)
		var distance := seat.motor.pos.distance_to(at)
		if distance < reach:
			seen.append(key)
		if goal == Vector3.INF or distance < seat.motor.pos.distance_to(goal):
			goal = at
	var still := []
	for h in hostiles:
		if h.state != Hostile.State.DOWN and h.global_position.distance_to(seat.motor.pos) < SIGHT_RANGE:
			still.append(h.id)
	hoard.read(seat.motor.pos, Hoard.SIGHT_NEAR, seat)
	var boxes := []
	for c in hoard.chests:
		if moth and c.state != Hoard.OPEN and c.pos.distance_to(seat.motor.pos) < reach * 1.5:
			boxes.append(c.id)
	events.append(["sight", seat.id, seen, still, boxes])
	_recall(seat)
	if goal != Vector3.INF and seat.motor.pos.distance_to(goal) < 140.0:
		var best: Animal = null
		for a in animals:
			if a.kind in ["fox", "ribbon_fox"] and a.state != Animal.State.HIDDEN and a.pos.distance_to(seat.motor.pos) < 45.0 \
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
		s.calm.clear()
		s.way = Vector3.INF
		s.escaped = false
		s.below = false
		s.hushed = false
		s.darkened = 0
		s.reviving = -1
		s.grace_until = 0
		s.woke = 0
		s.stats = {"flown": 0.0, "befriended": 0, "downs": 0, "found": 0, "shots": 0, "hits": 0, "falls": 0}
		s.personal = case.data.personal[(s.id + rng.randi()) % case.data.personal.size()]
		s.weapon = Weapon.WeaponState.of(s.look)
		_spawn(s)
	case.party_changed(player_count())
	for s in seats:
		if s != null and s.connected:
			send.emit(s, welcome(s))
			baseline(s)
			events.append(["respawn", s.id])


## Nobody comes back into the middle of the fight that took them: rather a little way off, where they last had peace.
func _waking(seat: Seat) -> Vector3:
	var at := _by_checkpoint(seat)
	if _peaceful(at):
		return at
	for i in range(seat.calm.size() - 1, -1, -1):
		if seat.calm[i].distance_to(at) < 90.0 and _peaceful(seat.calm[i]) and _fits(seat, seat.calm[i]):
			return seat.calm[i]
	for reach: float in [28.0, 36.0, 44.0]:
		for turn in 12:
			var out := _ground(at + Vector3.FORWARD.rotated(Vector3.UP, (turn + seat.id * 0.2) * TAU / 12.0) * reach + Vector3.UP * 6.0, 12.0)
			if out != Vector3.INF and not WorldBuilder.wet(world, out) and _peaceful(out) and _fits(seat, out):
				return out
	return at


func _peaceful(at: Vector3) -> bool:
	return not hostiles.any(func(h: Hostile) -> bool:
		return not h.parked and not h.state in [Hostile.State.STILL, Hostile.State.DOWN, Hostile.State.KNEEL, Hostile.State.HUSHED] and h.global_position.distance_to(at) < PEACE)


func _fits(seat: Seat, at: Vector3) -> bool:
	return not seat.body.test_move(Transform3D(Basis.IDENTITY, at + Vector3.UP * 0.3), Vector3.ZERO, null, 0.001, true)


## Room for one of the five beside a landmark: on its own floor, not under it, and in nobody's wall.
func _by_checkpoint(seat: Seat) -> Vector3:
	var middle: Vector3 = world.landmarks[seat.checkpoint]
	var beside_it := Vector3(seat.id * 1.2 - 1.8, 0, 0)
	for reach: float in [1.0, 2.0]:
		for turn in 8:
			var at := _ground(middle + (beside_it * reach).rotated(Vector3.UP, turn * TAU / 8.0) + Vector3.UP * 2.0, 4.5)
			if at != Vector3.INF and not WorldBuilder.wet(world, at) and _fits(seat, at):
				return at
	return middle


func _spawn(seat: Seat) -> void:
	var at := world.spawns[seat.id % world.spawns.size()]
	var where := at.origin + Vector3.RIGHT * 0.8 * floorf(float(seat.id) / world.spawns.size())
	if seat.checkpoint != "refuge":
		where = _waking(seat)
	if seat.below:
		where = Grotto.arrival(seat.id)
	_unseat(seat)
	seat.thread = ""
	var held := seat.motor.held
	seat.motor = PlayerMotor.MotorState.new()
	seat.motor.held = held
	seat.motor.pos = where + Vector3.UP * 0.05
	seat.motor.facing = at.basis.get_euler().y + PI
	if seat.below:
		seat.yaw = 0.0
		seat.motor.facing = PI
	elif seat.checkpoint == "refuge":
		# The first thing anybody sees is the lodge, the lake and the way to go, not the wood behind the house.
		var out: Vector3 = world.landmarks.lake - where
		seat.yaw = atan2(-out.x, -out.z)
		seat.motor.facing = seat.yaw + PI
	seat.motor.who = seat.look
	seat.motor.charms = Kit.charms(seat.relics)
	seat.motor.air_jumps = Kit.of(seat.look, "air_jumps")
	seat.line = null
	seat.trail.clear()
	seat.snag = Vector3.INF
	var carried := seat.weapon.ids
	seat.weapon = Weapon.WeaponState.new()
	seat.weapon.carry(carried)
	seat.hp = seat.full()
	seat.downed_until = 0


func _attach(seat: Seat) -> void:
	seat.watching_until = 0
	seat.connected = true
	seat.previous = seat.token
	seat.attached = tick
	seat.token = Crypto.new().generate_random_bytes(16).hex_encode()
	seat.queue.clear()
	seat.idle_ticks = 0
	events.append(["join", seat.id, seat.name, Kit.of(seat.look, "model")])
	if company.lobby:
		company.tell_lobby()
	case.party_changed(player_count())


func _roster() -> Array:
	var roster := []
	for s in seats:
		if s != null:
			roster.append([s.id, s.name, Kit.of(s.look, "model")])
	return roster


## Fairly level ground near a place that one can walk up to, with nothing standing within `clear` of it.
func level_ground(x: float, z: float, clear: float) -> Vector3:
	var space := get_world_3d().direct_space_state
	var ball := SphereShape3D.new()
	ball.radius = clear
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = ball
	query.collision_mask = Config.LAYER_WORLD
	for k in 90:
		var from := Vector3(x, 0, z) + Vector3(sin(k * 2.4), 0, cos(k * 2.4)) * sqrt(float(k)) * 0.8 + Vector3.UP * 160.0
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * 220.0, Config.LAYER_WORLD))
		if hit.is_empty() or hit.normal.y < 0.93:
			continue
		query.transform.origin = hit.position + Vector3.UP * (clear + 0.4)
		if not space.intersect_shape(query, 1).is_empty():
			continue
		var drops := 0  # on a boulder or a roof, where nobody gets up
		for side in 6:
			var by := _ground(hit.position + Vector3(sin(side * TAU / 6), 0, cos(side * TAU / 6)) * 1.6 + Vector3.UP * 1.5, 4.0)
			drops += int(by == Vector3.INF or absf(by.y - hit.position.y) > 0.8)
		if drops < 3:
			return hit.position
	return Vector3.INF


func _snapshot() -> void:
	var players := []
	var here: Array[Seat] = []
	for s in seats:
		if s == null:
			continue
		if s.connected:
			here.append(s)
		var m := s.motor
		var bits := int(m.grounded) | int(m.on_ice) << 1 | int(m.sliding) << 2 \
			| int(s.buttons & (Config.B_AIM | Config.B_FIRE) != 0) << 3 | int(not s.alive()) << 4 \
			| int(not s.connected) << 5 | int(s.weapon.reload > 0) << 6 | int(m.flying) << 7 | int(m.windrun) << 8 \
			| int(m.dash > 0) << 9 | s.weapon.slot << 10 | int(s.reviving >= 0) << 11 | int(s.escaped) << 12 | Beasts.flags(m.mount) | int(s.hidden) << 15 | int(s.thread != "") << 16 \
			| int(s.weapon.blocking()) << 17 | int(lit(s)) << 18 | m.wing_flags() << 19 | int(m.angel > 0) << 24 | int(away(s)) << 25
		players.append([s.id, _r(m.pos.x), _r(m.pos.y), _r(m.pos.z), _r(m.vel.x), _r(m.vel.y), _r(m.vel.z), _r(m.facing),
			_r(s.pitch), bits, s.hp, s.weapon.id(), snappedf(s.weapon.drawn(), 0.01), _r(m.turn)])
	# Pack a visible creature only once, while keeping each player's view and private fields separate.
	var npcs: Array[Array] = []
	var fauna: Array[Array] = []
	var wildlife := tick % (Config.SNAPSHOT_EVERY * 3) == 0
	for i in here.size():
		npcs.append([])
		if wildlife:
			fauna.append([])
	for h in hostiles:
		if h.parked:
			continue
		if h is Drifter and h.state in [Hostile.State.STILL, Hostile.State.DOWN] and h.timer < Drifter.GONE - 1.0:
			continue
		var p := h.global_position
		var reach := GIANT_RANGE if h is Listener else NPC_RANGE
		var row: Array
		for i in here.size():
			if p.distance_to(here[i].motor.pos) < reach:
				if row.is_empty():
					row = [h.id, _r(p.x), _r(p.y), _r(p.z), _r(h.yaw), h.state, int(100.0 * h.hp / h.full),
						int(h.observed and (h.state == Hostile.State.STALK or (h.state == Hostile.State.SEARCH and h._shy()))) | int(h.chill > 0) << 1]
				npcs[i].append(row)
	if wildlife:
		for a in animals:
			if a is Spirit and not a.shown() and a.state != Animal.State.RIDDEN:
				continue
			var reach: float = a.spec.view if a is Spirit else ANIMAL_RANGE
			var row: Array
			for i in here.size():
				if a.pos.distance_to(here[i].motor.pos) < reach:
					if row.is_empty():
						row = [a.id, snappedf(a.pos.x, 0.01), snappedf(a.pos.y, 0.01), snappedf(a.pos.z, 0.01),
							snappedf(a.yaw, 0.01), a.state]
					fauna[i].append(row)
	for i in here.size():
		var s := here[i]
		var out := {"k": tick, "a": s.last_seq, "me": s.motor.pack(), "wp": s.weapon.pack(), "p": players, "n": npcs[i]}
		var offer := spells.offer(s)
		if offer != "":
			out["team"] = offer
		var help := spells.snapshot(s.motor.pos)
		if not help.is_empty():
			out["h"] = help
		if tick % (Config.SNAPSHOT_EVERY * 2) == 0:
			var rolling := loose.moving(s.motor.pos)
			if not rolling.is_empty():
				out["b"] = rolling
		if not s.alive():
			out["dn"] = _r(maxf(s.downed_until - tick, 1.0) / float(Config.TICK_RATE))
			var friend := _helped(s)
			if friend != null:
				out["by"] = friend.id
		var hunter := caller.row(s) if caller.state != Caller.AWAY else blind.row(s)
		if not hunter.is_empty():
			out["c"] = hunter
		if case.hold_left > 0.0:
			out["hold"] = snappedf(case.hold_left, 0.1)
		if _escape_deadline > 0:
			out["gate"] = ceili(maxf(_escape_deadline - tick, 0.0) / Config.TICK_RATE)
		if wildlife:
			out["f"] = fauna[i]
			var court := friends.courting(s)
			if not court.is_empty():
				out["court"] = court
			var people := []
			for r in residents:
				if r.pos.distance_to(s.motor.pos) < NPC_RANGE:
					people.append([r.key, snappedf(r.pos.x, 0.01), snappedf(r.pos.y, 0.01), snappedf(r.pos.z, 0.01), snappedf(r.yaw, 0.01), r.act])
			var orm := guide.row(s)
			if not orm.is_empty():
				people.append(orm)
			out["r"] = people
			out["st"] = snappedf(minf(s.stats[s.personal.stat], s.personal.goal), 1.0)
			out["sr"] = maxi(s.sight_ready - tick, 0)
		send.emit(s, Protocol.encode("s", out))


func _on_case_private(player: int, type: String, fields: Dictionary) -> void:
	var seat := seats[player]
	if seat != null and seat.connected:
		tell(seat, type, fields)


func tell(seat: Seat, type: String, fields: Dictionary) -> void:
	send.emit(seat, Protocol.encode(type, company.said_in(seat.lang, fields)))


## One message for everybody, written once for each language somebody here reads.
func _broadcast_as(type: String, fields: Dictionary) -> void:
	if type == "chapter":
		for r in residents:
			r.hear(fields.id, world.landmarks, case.data.chapters[fields.id].get("face", ""))
	var written := {}
	for s in seats:
		if s != null and s.connected:
			if type == "obj" and [case.marker(s.id), case.sought(s.id)] != [fields.marker, fields.sought]:
				tell(s, type, case.objective(s.id))
				continue
			if not written.has(s.lang):
				written[s.lang] = Protocol.encode(type, company.said_in(s.lang, fields))
			send.emit(s, written[s.lang])


func _tell_events() -> void:
	if not events.is_empty():
		for e: Array in events:
			# Whoever it happened to may have closed the game in the same tick.
			if e[0] == "revive" and seats[e[1]] != null and seats[e[2]] != null:
				case.last_return = {"how": "helped", "names": [seats[e[2]].name, seats[e[1]].name]}
			elif e[0] == "freed" and e[2] != "lost" and seats[e[1]] != null:
				case.last_return = {"how": "ice", "names": [seats[e[1]].name]}
			elif e[0] == "flame" and e[2] == "snow" and e[1] > 0 and seats[e[3]] != null:
				case.last_return = {"how": "snow", "names": [seats[e[3]].name]}
		var told := events
		events = []  # telling somebody can drop them, and that is news too
		_broadcast_as("ev", {"k": tick, "e": told})


## Everybody is ready: the clocks start now.
func begin() -> void:
	_next_squall = tick + 200 * Config.TICK_RATE
	caller.reset()
	blind.reset()
	for s in seats:
		if s != null:
			_spawn(s)
			if s.connected and case.data.has("opening"):
				s.watching_until = tick + 36 * Config.TICK_RATE
				tell(s, "opening", {"until": s.watching_until, "lines": case.data.opening, "name": case.data.guide.name.title})
			events.append(["respawn", s.id])
	lost.scatter()


## Somebody chose to be another of the travellers.
func redress(seat: Seat) -> void:
	seat.weapon = Weapon.WeaponState.of(seat.look)
	_spawn(seat)
	events.append(["join", seat.id, seat.name, Kit.of(seat.look, "model")])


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
## The welcome that carried the new token never arrived: the one before still opens the door, once nobody answers behind it.
func _unheard(seat: Seat, token: String) -> bool:
	return seat.previous != "" and _same_token(seat.previous, token) and (not seat.connected or tick - seat.attached > UNHEARD)


static func _same_token(a: String, b: String) -> bool:
	var x := a.to_utf8_buffer()
	var y := b.to_utf8_buffer()
	if x.size() != y.size():
		return false
	var diff := 0
	for i in x.size():
		diff |= x[i] ^ y[i]
	return diff == 0
