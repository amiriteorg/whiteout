class_name Room
extends Node3D
## Authoritative game state for one party. Knows nothing about sockets: `outbox` carries (seat, text) pairs and
## `broadcast` text goes to every connected seat. Never exported to the web client.

signal send(seat: Seat, text: String)

const CHARACTERS := ["scout", "tracker", "courier", "ranger"]
const COMMAND_BURST := 30.0
const NEUTRAL_AFTER := 15  # ticks without a command before the server steps the player itself
const DOWNED_TICKS := 180
const INTERACT_RANGE := 2.6
const INTERACTABLES := {
	"lantern": {"at": "refuge", "flag": "lantern"},
	"relay": {"at": "relay", "flag": "relay"},
}


class Seat:
	var id := 0
	var name := ""
	var token := ""
	var connected := false
	var held_until := 0  # tick at which a dropped seat is released
	var body: CharacterBody3D
	var motor := PlayerMotor.MotorState.new()
	var weapon := Weapon.WeaponState.new()
	var hp := Config.MAX_HP
	var downed_until := 0
	var queue: Array[Array] = []
	var last_seq := 0
	var last_queued := 0
	var budget := COMMAND_BURST
	var idle_ticks := 0
	var yaw := 0.0
	var pitch := 0.0
	var buttons := 0
	var render_tick := 0.0

	func alive() -> bool:
		return downed_until == 0


var hold_ticks := 90 * Config.TICK_RATE
var tick := 0
var seats: Array[Seat] = [null, null, null, null]
var world: WorldBuilder.World
var sentinel: Sentinel
var flags := {"lantern": false, "relay": false}
var events: Array[Array] = []
var npc_downs := 0


func _ready() -> void:
	world = WorldBuilder.build(self, false)
	sentinel = Sentinel.create(world.landmarks.sentinel)
	add_child(sentinel)


func join(player_name: String, token: String) -> Dictionary:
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
			seat.body = PlayerMotor.make_body()
			add_child(seat.body)
			_spawn(seat)
			seats[i] = seat
			_attach(seat)
			return {"seat": seat, "resumed": false}
	return {}


func drop(seat: Seat) -> void:
	seat.connected = false
	seat.queue.clear()
	seat.buttons = 0
	seat.held_until = tick + hold_ticks
	_event(["leave", seat.id])


func commands(seat: Seat, cmds: Array, render_tick: float) -> void:
	seat.render_tick = clampf(render_tick, tick - Config.MAX_REWIND_TICKS, tick)
	for c: Array in cmds:
		if c[0] <= seat.last_queued:
			continue  # duplicate or out of order
		seat.last_queued = c[0]
		seat.queue.append(c)
	while seat.queue.size() > int(COMMAND_BURST):
		seat.last_seq = seat.queue.pop_front()[0]


func act(seat: Seat, req: int, target: String, action: String) -> void:
	var code := _act(seat, target, action)
	send.emit(seat, Protocol.encode("res", {"req": req, "ok": code == "", "code": code}))


func welcome(seat: Seat) -> String:
	var roster := []
	for s in seats:
		if s != null:
			roster.append([s.id, s.name, CHARACTERS[s.id]])
	return Protocol.encode("welcome", {
		"id": seat.id, "token": seat.token, "tick": tick, "rate": Config.TICK_RATE, "snap": Config.SNAPSHOT_EVERY,
		"world": "gate_a", "seq": seat.last_queued, "roster": roster,
	})


func player_count() -> int:
	return seats.filter(func(s: Seat) -> bool: return s != null and s.connected).size()


func _physics_process(_delta: float) -> void:
	tick += 1
	for i in seats.size():
		var seat := seats[i]
		if seat == null:
			continue
		if not seat.connected and tick >= seat.held_until:
			seat.body.queue_free()
			seats[i] = null
			_event(["gone", i])
			continue
		_step_seat(seat)
	var targets := {}
	for seat in seats:
		if seat != null and seat.connected and seat.alive():
			targets[seat.id] = seat.motor.pos
	for id in sentinel.tick(targets):
		_hurt(seats[id], Sentinel.DAMAGE)
	if not events.is_empty():
		_broadcast(Protocol.encode("ev", {"k": tick, "e": events}))
		events.clear()
	if tick % Config.SNAPSHOT_EVERY == 0:
		_snapshot()


func _step_seat(seat: Seat) -> void:
	seat.budget = minf(seat.budget + 1.0, COMMAND_BURST)
	if seat.downed_until > 0 and tick >= seat.downed_until:
		_spawn(seat)
		_event(["respawn", seat.id])
	if seat.queue.is_empty():
		seat.idle_ticks += 1
		if seat.idle_ticks > NEUTRAL_AFTER:
			seat.buttons = 0
			PlayerMotor.step(seat.body, seat.motor, Vector2.ZERO, seat.yaw, 0)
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
		PlayerMotor.step(seat.body, seat.motor, c[1] if seat.alive() else Vector2.ZERO, seat.yaw, seat.buttons)
		if Weapon.step(seat.weapon, seat.buttons, seat.alive() and not seat.motor.sliding):
			_shoot(seat)
	if seat.motor.pos.y < -20.0 or absf(seat.motor.pos.x) > world.bounds + 5.0 or absf(seat.motor.pos.z) > world.bounds + 5.0:
		_spawn(seat)


func _shoot(seat: Seat) -> void:
	var space := get_world_3d().direct_space_state
	var left := seat.buttons & Config.B_LEFT_SHOULDER != 0
	var from := Aim.shoulder_point(space, seat.motor.pos, seat.yaw, left)
	var dir := Aim.direction(seat.yaw, seat.pitch)
	var reach := Weapon.RANGE
	var query := PhysicsRayQueryParameters3D.create(from, from + dir * reach, Config.LAYER_WORLD)
	var wall := space.intersect_ray(query)
	if not wall.is_empty():
		reach = from.distance_to(wall.position)
	var hit := 0  # 0 nothing, 1 world, 2 npc
	if not wall.is_empty():
		hit = 1
	if sentinel.state != Sentinel.State.DOWN:
		var then := sentinel.position_at(tick - seat.render_tick)
		var distance := Aim.ray_capsule(from, dir, then, Sentinel.RADIUS + 0.08, Sentinel.HEIGHT)
		if distance < reach:
			reach = distance
			hit = 2
	var end := from + dir * reach
	_event(["shot", seat.id, _r(end.x), _r(end.y), _r(end.z), hit])
	if hit == 2 and sentinel.damage(Weapon.DAMAGE, seat.id):
		npc_downs += 1
		_event(["npc_down", sentinel.id, seat.id])


func _hurt(seat: Seat, amount: int) -> void:
	if not seat.alive():
		return
	seat.hp = maxi(seat.hp - amount, 0)
	_event(["hit", seat.id, seat.hp])
	if seat.hp == 0:
		seat.downed_until = tick + DOWNED_TICKS
		seat.motor.sliding = false


func _act(seat: Seat, target: String, action: String) -> String:
	if not seat.alive():
		return "downed"
	if action != "toggle" or not INTERACTABLES.has(target):
		return "unknown"
	var item: Dictionary = INTERACTABLES[target]
	var at: Vector3 = world.landmarks[item.at] + Vector3.UP
	var eye := seat.motor.pos + Vector3.UP * 1.3
	if eye.distance_to(at) > INTERACT_RANGE:
		return "range"
	flags[item.flag] = not flags[item.flag]
	_event(["flag", item.flag, flags[item.flag], seat.id])
	return ""


func _spawn(seat: Seat) -> void:
	var at := world.spawns[seat.id]
	seat.motor = PlayerMotor.MotorState.new()
	seat.motor.pos = at.origin + Vector3.UP * 0.05
	seat.motor.facing = at.basis.get_euler().y + PI
	seat.yaw = at.basis.get_euler().y
	seat.weapon = Weapon.WeaponState.new()
	seat.hp = Config.MAX_HP
	seat.downed_until = 0


func _attach(seat: Seat) -> void:
	seat.connected = true
	seat.token = Crypto.new().generate_random_bytes(16).hex_encode()
	seat.queue.clear()
	seat.idle_ticks = 0
	_event(["join", seat.id, seat.name, CHARACTERS[seat.id]])


func _snapshot() -> void:
	var players := []
	for s in seats:
		if s == null:
			continue
		var state := int(s.motor.grounded) | int(s.motor.on_ice) << 1 | int(s.motor.sliding) << 2 \
			| int(s.buttons & (Config.B_AIM | Config.B_FIRE) != 0) << 3 | int(not s.alive()) << 4 \
			| int(not s.connected) << 5 | int(s.weapon.reload > 0) << 6
		players.append([s.id, _r(s.motor.pos.x), _r(s.motor.pos.y), _r(s.motor.pos.z), _r(s.motor.vel.x), _r(s.motor.vel.y),
			_r(s.motor.vel.z), _r(s.motor.facing), _r(s.pitch), state, s.hp])
	var p := sentinel.global_position
	var npcs := [[sentinel.id, _r(p.x), _r(p.y), _r(p.z), _r(sentinel.yaw), sentinel.state, sentinel.hp]]
	for s in seats:
		if s != null and s.connected:
			send.emit(s, Protocol.encode("s", {"k": tick, "a": s.last_seq, "me": s.motor.pack(), "wp": s.weapon.pack(),
				"p": players, "n": npcs, "w": flags}))


func _broadcast(text: String) -> void:
	for s in seats:
		if s != null and s.connected:
			send.emit(s, text)


func _event(e: Array) -> void:
	events.append(e)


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
