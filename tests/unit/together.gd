extends SceneTree
## Two real seats, their commands, the room's decisions and the snapshots both receive.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/together.gd

var failures := 0
var checks := 0
var room: Room
var kira: Room.Seat
var silva: Room.Seat
var lake := Vector3.ZERO
var latest := {}
var cloaks: Array[Array] = []


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	kira = room.join("One", "", Kit.by_model("scout")).seat
	silva = room.join("Two", "", Kit.by_model("ranger")).seat
	room.send.connect(_receive)
	await _ticks(10)
	for h in room.hostiles:
		h.queue_free()
	room.hostiles.clear()
	room.caller._until = 1 << 40
	room.pace._next = 1 << 40
	lake = room._ground(room.world.landmarks.lake + Vector3.UP * 6.0)
	await _boost()
	await _wake()
	await _low_pass()
	await _cloak(false)
	await _cloak(true)
	await _alone()
	_hints()
	await _effects()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _receive(seat: Room.Seat, text: String) -> void:
	var m := Protocol.parse_server(text)
	if m.t == "s":
		latest[seat.id] = m
	elif m.t == "ev":
		for e: Array in m.e:
			if e[0] == "snowcloak":
				cloaks.append(e)


func _ticks(n: int, first := 0, second := 0, move := Vector2.ZERO) -> void:
	for i in n:
		for seat: Room.Seat in [kira, silva]:
			if seat.connected:
				var buttons := first if seat == kira else second
				room.commands(seat, [[seat.last_queued + 1, move, 0.0, -0.12, buttons]], room.tick)
		await physics_frame


func _place() -> void:
	for seat: Room.Seat in [kira, silva]:
		seat.motor = PlayerMotor.MotorState.new()
		seat.motor.who = seat.look
		seat.motor.pos = lake + (Vector3.RIGHT * 1.6 if seat == silva else Vector3.ZERO)
	await _ticks(6)


func _boost() -> void:
	await _place()
	check(latest[silva.id].get("team") == "brace", "a nearby friend learns how to brace")
	await _ticks(6, 0, Config.B_SLIDE)
	var ready := PlayerMotor.MotorState.unpack(latest[kira.id].me)
	check(ready.aid == PlayerMotor.Aid.BOOST and latest[kira.id].get("team") == "jump", "the room offers the lift only to the jumper")
	_replay(latest[kira.id])
	check(silva.motor.aid == PlayerMotor.Aid.NONE, "holding Slide alone grants no lift")
	await _ticks(1, Config.B_JUMP, Config.B_SLIDE)
	check(kira.motor.vel.y > 12.0 and kira.motor.aid == PlayerMotor.Aid.NONE, "the jump spends the boost")
	await _ticks(37)
	check(kira.motor.pos.y > lake.y + 4.0 and kira.motor.air_jumps == 2, "even a tap clears four metres and keeps Kira's two air jumps")
	await _place()
	await _ticks(3, 0, Config.B_SLIDE)
	silva.downed_until = room.tick + 100
	check(room.spells.assist(kira) == PlayerMotor.Aid.NONE, "a downed player cannot brace")
	silva.downed_until = 0
	silva.motor.vel.x = 2.0
	check(room.spells.assist(kira) == PlayerMotor.Aid.NONE, "a moving friend must plant their feet")
	silva.motor.vel.x = 0
	var wall := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	wall.add_child(shape)
	wall.position = lake + Vector3(0.8, 1, 0)
	root.add_child(wall)
	await _ticks(3, 0, Config.B_SLIDE)
	check(kira.motor.aid == PlayerMotor.Aid.NONE, "a wall cuts off the boost")
	wall.queue_free()
	await _ticks(3)
	await _ticks(1, Config.B_JUMP)
	check(kira.motor.vel.y <= PlayerMotor.JUMP_SPEED, "releasing Slide cancels the offer")


func _replay(snapshot: Dictionary) -> void:
	var player := LocalPlayer.new()
	root.add_child(player)
	player.begin(snapshot.a)
	var unassisted: Array = snapshot.me.duplicate()
	unassisted[24] = PlayerMotor.Aid.NONE
	player._settle(snapshot.a, unassisted, snapshot.wp)
	var input := InputHub.new()
	input.enabled = true
	input.press(Config.B_JUMP)
	var net := NetClient.new()
	player.tick(input, net, 0)
	check(player.motor.vel.y > 5 and player.motor.vel.y < 6, "a predicted jump cannot grant itself a boost")
	player._settle(snapshot.a, snapshot.me, snapshot.wp)
	check(player.motor.vel.y > 12 and player.corrections == 1, "an authoritative boost replays a pending jump")
	player._settle(snapshot.a, snapshot.me, snapshot.wp)
	check(player.corrections == 1, "a repeated acknowledgement needs no further correction")
	input.free()
	net.free()
	player.free()


func _wake() -> void:
	await _place()
	for seat: Room.Seat in [kira, silva]:
		seat.motor.pos = lake + Vector3.UP * 50.0 + (Vector3.FORWARD * 6.0 if seat == silva else Vector3.ZERO)
		seat.motor.grounded = false
		seat.motor.flying = true
		seat.motor.vel = Vector3(0, -PlayerMotor._sink(seat.motor), -22)
	await _ticks(45)
	var follower := PlayerMotor.MotorState.unpack(latest[kira.id].me)
	check(follower.aid == PlayerMotor.Aid.WAKE and latest[kira.id].get("team") == "wake", "slipstream is in the follower's snapshot")
	check(silva.motor.aid == PlayerMotor.Aid.NONE and -silva.motor.vel.z < 21, "the leader still pays drag")
	check(-kira.motor.vel.z >= 21.99 and absf(kira.motor.vel.y) < 0.1, "the follower keeps speed and almost all height")
	silva.motor.vel.z *= -1
	check(room.spells.assist(kira) == PlayerMotor.Aid.NONE, "no wake head-on")
	silva.motor.vel.z *= -1
	silva.motor.pos.x += 5.0
	await _ticks(6)
	check(kira.motor.aid == PlayerMotor.Aid.NONE and -kira.motor.vel.z < 21.99 and latest[kira.id].get("team") == "follow", "bank aside and the wind falls away")
	silva.motor.pos = kira.motor.pos + Vector3.FORWARD * 20.0
	check(room.spells.assist(kira) == PlayerMotor.Aid.NONE, "a distant friend gives no lift")
	silva.motor.pos = kira.motor.pos + Vector3.FORWARD * 4.0
	silva.motor.flying = false
	check(room.spells.assist(kira) == PlayerMotor.Aid.NONE, "both wings must be open")


func _low_pass() -> void:
	await _place()
	kira.motor.pos = lake + Vector3.UP * 1.3
	kira.motor.grounded = false
	kira.motor.flying = true
	kira.motor.vel = Vector3(0, -PlayerMotor._sink(kira.motor), -24)
	await _ticks(6)
	var mine := PlayerMotor.MotorState.unpack(latest[kira.id].me)
	var bits := int(latest[silva.id].p[kira.id][9])
	check(mine.skim > 0 and bits >> 19 & 15 == mine.skim, "both clients see the same clearance for the lake spray")
	await _ticks(6, 0, 0, Vector2.DOWN)
	bits = int(latest[silva.id].p[kira.id][9])
	check(bits >> 23 & 1 and PlayerMotor.MotorState.unpack(latest[kira.id].me).flaring, "a friend sees the flare as soon as the stick comes back")
	await _ticks(150, 0, 0, Vector2.DOWN)
	bits = int(latest[silva.id].p[kira.id][9])
	check(kira.motor.grounded and bits >> 19 & 31 == 0, "landing clears the spray and the flare")


func _cloak(air_first: bool) -> void:
	room.spells.clear()
	room.veils.clear()
	cloaks.clear()
	await _place()
	await _ticks(1, 0 if air_first else Config.B_SPELL_B, Config.B_SPELL_B if air_first else 0)
	await _ticks(5)
	var next := kira if air_first else silva
	check(cloaks.is_empty() and latest[next.id].get("team") == ("veil" if air_first else "air"), "one spell offers the other half to the right caster")
	await _ticks(1, Config.B_SPELL_B if air_first else 0, 0 if air_first else Config.B_SPELL_B)
	await _ticks(3)
	check(cloaks.size() == 2 and cloaks[0] == cloaks[1], "the combined column appears once for each player")
	var wind: Array = Protocol.parse_server(room.welcome(kira)).wind
	check(wind.size() == 3 and wind[0][0] == "air" and wind[1][0] == "snowcloak" and wind[2][0] == "veil" and wind[1][-1] < cloaks[0][-1],
		"a returning player receives all three effects with remaining time")
	check(kira.motor.cast > 0 and silva.motor.cast > 0 and kira.motor.breath < 80 and silva.motor.breath < 80, "both casters pay and rest")
	var base: Vector3 = room.spells.columns[0].pos
	kira.motor.pos = base + Vector3.UP * 15
	await _ticks(3)
	check(kira.hidden and kira.unseen_until > room.tick, "the rising veil hides a glider high above the dome")
	kira.motor.pos = base + Vector3.RIGHT * 10
	await _ticks(4)
	check(not kira.hidden and kira.unseen_until > room.tick, "concealment from hunters travels with you")
	await _ticks(Spells.CLOAK_TIME)
	check(kira.unseen_until <= room.tick, "cover wears off after leaving the column")
	await _ticks(Room.VEIL_TIME - Spells.CLOAK_TIME)
	check(not room.spells.columns.is_empty() and not room.spells.cloaks(silva), "when the veil expires only ordinary wind remains")
	check(room.spells.wind_events().size() == 1, "rejoining does not revive expired effects")


func _alone() -> void:
	room.spells.clear()
	room.veils.clear()
	cloaks.clear()
	await _place()
	await _ticks(3, 0, Config.B_SLIDE)
	room.drop(silva)
	await _ticks(4)
	check(kira.motor.aid == PlayerMotor.Aid.NONE and not latest[kira.id].has("team"), "a disconnected friend cannot help")
	room.spells.cast(kira, "veil")
	room.spells.cast(kira, "updraft")
	await _ticks(2)
	check(cloaks.is_empty(), "even a kit with both spells cannot pair with itself")


func _hints() -> void:
	var magic := Magic.new()
	root.add_child(magic)
	var hud := Hud.new()
	Prefs.choose("language", "en")
	for key: String in ["brace", "jump", "follow", "wake", "lead", "veil", "air"]:
		var line := magic.team_hint(key, 1)
		hud.team_hint(line)
		check(not line.is_empty() and magic.team_hint(key, 5).is_empty() and hud._toasts.size() == 1, key + " has one hint without repeated reminders")
	Prefs.choose("language", "da")
	check(magic.team_hint("jump", 2000) == "Hop nu for at få et løft", "the hint is in the player's language")
	check(magic.team_hint("lead", 2000) == "Spring frem for at give vennerne bag dig ekstra fart", "the leader learns what to press in Danish")
	hud.free()
	magic.free()


func _effects() -> void:
	var magic := Magic.new()
	var fx := Fx.new()
	var sound := Sound.new()
	root.add_child(magic)
	root.add_child(fx)
	root.add_child(sound)
	magic.setup(room.world, fx, sound)
	var at := lake + Vector3.UP
	magic.skim(kira.id, at, Vector3.FORWARD * 24, 6, 0)
	check(fx._next_clod == 2 and fx._clods[0].direction.x < 0 and fx._clods[1].direction.x > 0 and absf(fx._clods[0].position.y - lake.y) < 0.1,
		"the spray fans outward from the surface on both sides")
	magic.skim(kira.id, at + Vector3.FORWARD, Vector3.FORWARD * 24, 6, 0)
	check(fx._next_clod == 2 and sound._next == 1, "rendering an extra frame does not repeat the spray or sound")
	magic.skim(silva.id, at, Vector3.FORWARD * 24, 6, 0)
	check(fx._next_clod == 4 and sound._next == 1, "a close friend has a separate wake without doubling the sound")
	sound._voices[0].stop()
	magic.snowcloak(lake, Spells.AIR_RADIUS, Spells.AIR_HEIGHT, 0.1)
	check(magic._cloaks.size() == 1, "the paired wind has its own visible column")
	await _ticks(15)
	check(magic._cloaks.is_empty(), "the extra column fades out")
	var lead := Node3D.new()
	var follower := Node3D.new()
	root.add_child(lead)
	root.add_child(follower)
	follower.position = Vector3.BACK * 6
	magic.tailwind(lead, follower)
	var gust := magic.get_child(-1) as MeshInstance3D
	await _ticks(7)
	var light := gust.material_override as ShaderMaterial
	check(light.get_shader_parameter("strength") > 0.5 and light.get_shader_parameter("to_point").z > 1.0,
		"the light travels from the leader to the follower")
	follower.free()
	await _ticks(3)
	check(not is_instance_valid(gust), "a lost wing cancels its ripple immediately")
	follower = Node3D.new()
	root.add_child(follower)
	follower.position = Vector3.BACK * 6
	magic.tailwind(lead, follower)
	var second := magic.get_child(-1)
	await _ticks(22)
	check(not is_instance_valid(gust) and not is_instance_valid(second) and magic._threads.is_empty(), "the ripple ends on its own and never holds a seal")
	magic.tailwind(lead, follower)
	var third := magic.get_child(-1)
	lead.free()
	await _ticks(3)
	check(not is_instance_valid(third), "the leader can leave before the next frame, too")
	follower.free()
	magic.free()
	fx.free()
	sound.free()
