extends SceneTree
## Five seats, with the leader in the middle of the server's command order.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/tailwind.gd

var room: Room
var leader: Room.Seat
var latest := {}
var gusts: Array[Array] = []
var failures := 0
var checks := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print("FAIL ", what)


func _run() -> void:
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	for i in 5:
		room.join("Wing %d" % i, "", i)
	leader = room.seats[2]
	room.send.connect(_receive)
	room.caller._until = 1 << 40
	room.pace._next = 1 << 40
	await _ticks(6)
	await _formation()
	await _pass()
	await _brake()
	await _interrupt()
	await _refusals()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _receive(seat: Room.Seat, text: String) -> void:
	var m := Protocol.parse_server(text)
	if m.t == "s":
		latest[seat.id] = m
	elif m.t == "ev":
		for event: Array in m.e:
			if event[0] == "tailwind":
				gusts.append(event)


func _command(s: Room.Seat, buttons: int, move := Vector2.ZERO) -> void:
	room.commands(s, [[s.last_queued + 1, move, 0.0, -0.12, buttons]], room.tick)


func _ticks(n: int, dash := false, brake := false) -> void:
	for i in n:
		for s in room.seats:
			_command(s, Config.B_DASH if dash and s == leader else 0, Vector2.DOWN if brake and s.id == 0 else Vector2.ZERO)
		await physics_frame


func _formation() -> void:
	gusts.clear()
	for s in room.seats:
		var m := PlayerMotor.MotorState.new()
		s.motor = m
		m.who = s.look
		m.flying = true
		m.pos = room.world.landmarks.lake + Vector3.UP * 50
		if s != leader:
			m.pos += Vector3(-1 if s.id < 2 else 1, 0, 4 if s.id in [0, 3] else 7)
		m.vel = Vector3(0, -PlayerMotor._sink(m), -18)
	await _ticks(6)


func _pass() -> void:
	check(latest[leader.id].get("team") == "lead", "only the front wing gets the Dash hint")
	for s in room.seats:
		if s != leader:
			check(s.motor.aid == PlayerMotor.Aid.WAKE and latest[s.id].get("team") == "wake", "wing %d starts in the slipstream" % s.id)
	await _ticks(1, true)
	await _ticks(5)
	var mid: Dictionary = latest[0]
	await _ticks(18, true)
	var speeds := []
	for s in room.seats:
		if s != leader:
			speeds.append(-s.motor.vel.z)
			check(-s.motor.vel.z > 23.9 and -s.motor.vel.z < 24.1, "one bounded push for wing %d" % s.id)
			check(s.motor.breath == 100 and s.motor.dash == 0 and s.dashed < 0, "no cost, cooldown or dash attack for wing %d" % s.id)
	print("Party of five at 18 m/s, 24 ticks after Dash: leader %.3f m/s, followers %s m/s" % [-leader.motor.vel.z, speeds])
	check(leader.motor.breath < 85 and leader.motor.dash < 0, "the leader pays once")
	check(gusts.size() == 20 and gusts.all(func(e: Array) -> bool: return e[1] == leader.id and e[2] != leader.id),
		"all five see four hand-offs, no relay or repeat on cooldown")
	check(mid.me.size() > 25 and mid.me[25] > 0, "a snapshot carries the remainder of the push")
	_replay(mid)
	await _ticks(8)
	check(-room.seats[0].motor.vel.z <= 24.1, "no further acceleration from coasting behind a friend")


func _replay(mid: Dictionary) -> void:
	var player := LocalPlayer.new()
	root.add_child(player)
	player.begin(mid.a)
	# A late grant can arrive on the same acknowledgement as the old movement state.
	player._settle(mid.a, mid.me.slice(0, 25), mid.wp)
	check(player.motor.tailwind == 0, "an older snapshot gives no tailwind")
	var input := InputHub.new()
	input.enabled = true
	input.pitch = -0.12
	var net := NetClient.new()
	var expected := PlayerMotor.MotorState.unpack(mid.me)
	for i in 4:
		player.tick(input, net, 0)
		PlayerMotor.step(room.seats[0].body, expected, Vector2.ZERO, 0, input.pitch, 0)
	check(-player.motor.vel.z < -expected.vel.z, "a follower cannot predict a grant on its own")
	player._settle(mid.a, mid.me, mid.wp)
	check(player.motor.pack() == expected.pack() and player.corrections == 1, "the grant replays four pending commands exactly")
	player._settle(mid.a, mid.me, mid.wp)
	check(player.corrections == 1, "a repeated acknowledgement does not add a second push or correction")
	var fast := PlayerMotor.MotorState.unpack(mid.me)
	fast.vel.z = -29
	for i in PlayerMotor.TAILWIND_TICKS:
		PlayerMotor.step(player.body, fast, Vector2.ZERO, 0, input.pitch, 0)
	check(-fast.vel.z == PlayerMotor.FLY_MAX, "the push cannot exceed the wing speed limit")
	input.free()
	net.free()
	player.free()


func _brake() -> void:
	await _formation()
	await _ticks(1, true)
	await _ticks(5, false, true)
	await _ticks(18)
	check(-room.seats[0].motor.vel.z < 18.0 and -room.seats[1].motor.vel.z > 23.9, "braking cancels just your own push")


func _interrupt() -> void:
	await _formation()
	await _ticks(1, true)
	var turning := room.seats[0]
	turning.motor.pos.x += 8
	var binding := room.seats[1]
	binding.thread = "eyrie"
	var closing := room.seats[3]
	var leaving := room.seats[4]
	room.drop(leaving)
	for s: Room.Seat in [turning, binding, closing]:
		check(s.motor.tailwind > 0, "wing %d had the push" % s.id)
		_command(s, Config.B_WINGS if s == closing else 0)
		room._step_seat(s)
		check(s.motor.tailwind == 0, "wing %d can break away immediately" % s.id)
	check(leaving.motor.tailwind == 0, "no stored burst after reconnect")
	room.join(leaving.name, leaving.token)
	binding.thread = ""


func _refusals() -> void:
	await _formation()
	leader.motor.breath = 0
	await _ticks(1, true)
	await _ticks(5)
	check(gusts.is_empty() and -room.seats[0].motor.vel.z <= 18.01, "no breath, no gift")
	await _formation()
	# Run the dash before the world steps again, with each follower busy or out of position.
	room.seats[0].thread = "eyrie"
	room.seats[1].motor.pos.x += 8
	room.seats[3].motor.vel.z *= -1
	room.caller.ring = {"id": 4}
	_command(leader, Config.B_DASH)
	room._step_seat(leader)
	check(leader.motor.dash < 0 and not room.events.any(func(e: Array) -> bool: return e[0] == "tailwind"),
		"a real dash cannot tug a seal thread, someone aside, a head-on flier or a captive")
	room.caller.ring.clear()
	room.seats[0].thread = ""
	await _formation()
	room.first.holder = 0
	room.seats[1].motor.mount = PlayerMotor.OWL
	room.seats[3].motor.stun = 2
	room.seats[4].below = true
	_command(leader, Config.B_DASH)
	room._step_seat(leader)
	check(leader.motor.dash < 0 and not room.events.any(func(e: Array) -> bool: return e[0] == "tailwind"),
		"no push for the First's listener, a rider, a stunned friend or someone in the cave")
	room.first.holder = -1
	room.seats[4].below = false
	await _formation()
	room.first.state = First.UP
	room.first.stones[0].struck = true
	room.first.stones[0].pos = room.seats[1].motor.pos
	_command(leader, Config.B_DASH)
	room._step_seat(leader)
	check(leader.motor.dash < 0 and not room.events.any(func(e: Array) -> bool: return e[0] == "tailwind" and e[2] == 1),
		"a friend binding a bell stone stays in control")
	room.first.state = First.QUIET
	room.first.stones[0].struck = false
	await _formation()
	var wall := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(12, 8, 0.3)
	wall.add_child(shape)
	wall.position = leader.motor.pos + Vector3.BACK * 2
	root.add_child(wall)
	await _ticks(1, true)
	check(gusts.is_empty(), "a wall cuts off the hand-off even if a friend was just in the wake")
	wall.queue_free()
