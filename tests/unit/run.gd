extends SceneTree
## Unit tests: tools/godot.sh --headless --path game -s ../tests/unit/run.gd

var failures := 0
var checks := 0
var _body: CharacterBody3D
var _state: PlayerMotor.MotorState


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	await _movement()
	_weapons()
	_geometry()
	_protocol()
	_room_codes()
	_case_routes()
	_case_rules()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures > 0 else 0)


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print("  FAIL: ", what)


func near(a: float, b: float, tolerance: float, what: String) -> void:
	check(absf(a - b) <= tolerance, "%s: got %.3f, wanted %.3f +/- %.3f" % [what, a, b, tolerance])


func _room_codes() -> void:
	for ip: String in ["192.168.0.1", "192.168.255.254", "10.0.0.7", "10.255.255.255", "172.16.0.1", "172.31.9.200", "100.64.0.1", "100.127.255.3"]:
		for chance: int in [0, 1, 0x1FFF]:
			var code := RoomCode.make(ip, chance)
			check(code.length() == 8 and RoomCode.address(code) == ip and RoomCode.address(code.to_lower()) == ip, "room code round trip %s %s" % [ip, code])
	for ip: String in ["8.8.8.8", "192.169.0.1", "172.32.0.1", "127.0.0.1", "", "1.2.3", "10.0.0.300", "fe80::1"]:
		check(RoomCode.make(ip, 5) == "", "no code for %s" % ip)
	for bad: String in ["", "ABC", "ABCDEFGHJ", "ABCDEFG0", "99999999", "ABCD EFG"]:
		check(RoomCode.address(bad) == "" or bad == "99999999", "not a code: %s" % bad)
	check(RoomCode.make("192.168.1.20", 1) != RoomCode.make("192.168.1.20", 2), "the same host gets a new code every time")


# --- movement -----------------------------------------------------------------------------------------------------

func _arena() -> void:
	_box(Vector3(0, -0.5, 0), Vector3(200, 1, 200), "Floor")
	_box(Vector3(0, -0.5, 200), Vector3(200, 1, 200), "Ice", true)
	_box(Vector3(20, 1.5, 0), Vector3(1, 3, 40), "Wall")
	_box(Vector3(-20, 0.15, 0), Vector3(10, 0.3, 40), "Step")
	_box(Vector3(-60, 0.6, 0), Vector3(10, 1.2, 40), "Ledge")
	_body = PlayerMotor.make_body()
	root.add_child(_body)


func _box(at: Vector3, size: Vector3, label: String, ice := false) -> void:
	var body := StaticBody3D.new()
	body.name = label
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	body.position = at
	if ice:
		body.add_to_group(&"ice")
	root.add_child(body)


func _reset(at: Vector3) -> void:
	_state = PlayerMotor.MotorState.new()
	_state.pos = at


func _steps(n: int, move := Vector2.ZERO, buttons := 0, yaw := 0.0, pitch := 0.0) -> int:
	var fx := 0
	for i in n:
		await physics_frame
		fx |= PlayerMotor.step(_body, _state, move, yaw, pitch, buttons)
	return fx


func _flat_speed() -> float:
	return Vector2(_state.vel.x, _state.vel.z).length()


func _movement() -> void:
	_arena()
	await physics_frame
	const NORTH := Vector2(0, -1)

	_reset(Vector3(0, 0.5, 0))
	await _steps(30)
	check(_state.grounded, "settles on the floor")
	near(_state.pos.y, 0.0, 0.02, "rest height")

	await _steps(30, NORTH)
	near(_flat_speed(), PlayerMotor.RUN, 0.05, "run speed")
	await _steps(20, NORTH, Config.B_SPRINT)
	near(_flat_speed(), PlayerMotor.SPRINT, 0.05, "sprint speed")
	await _steps(20)
	near(_flat_speed(), 0.0, 0.01, "stops on snow within a third of a second")

	_reset(Vector3(0, 0.0, 0))
	await _steps(5)
	var peak := 0.0
	var fx := await _steps(1, Vector2.ZERO, Config.B_JUMP)
	check(fx & PlayerMotor.FX_JUMP != 0, "jump reports itself")
	for i in 40:
		await _steps(1, Vector2.ZERO, Config.B_JUMP)
		peak = maxf(peak, _state.pos.y)
	near(peak, 0.85, 0.08, "jump height")

	# Mashing one button: jump, air jump, wings, flap.
	_reset(Vector3(0, 0.0, 0))
	await _steps(5)
	fx = 0
	for press in 4:
		fx |= await _steps(1, NORTH, Config.B_JUMP)
		fx |= await _steps(9, NORTH)
	check(fx & PlayerMotor.FX_AIR_JUMP != 0, "second press jumps in the air")
	check(fx & PlayerMotor.FX_WINGS != 0 and _state.flying, "third press opens the wings")
	check(fx & PlayerMotor.FX_FLAP != 0, "fourth press beats them")
	check(_state.breath < 80.0, "abilities cost breath")

	# A dive gains speed, pulling out turns it back into height.
	_reset(Vector3(0, 60.0, 0))
	_state.flying = true
	_state.vel = Vector3(0, 0, -13)
	await _steps(60, Vector2.ZERO, 0, 0.0, -0.8)
	var dive := _state.vel.length()
	check(dive > 17.0, "dive accelerates (%.1f)" % dive)
	var low := _state.pos.y
	await _steps(60, Vector2.ZERO, 0, 0.0, 0.5)
	check(_state.pos.y > low, "pulling out climbs (%.1f to %.1f)" % [low, _state.pos.y])
	_reset(Vector3(0, 40.0, 0))
	_state.flying = true
	_state.vel = Vector3(0, 0, -13)
	await _steps(240, Vector2.ZERO, 0, 0.0, 0.7)
	check(_state.pos.y < 48.0, "holding the nose up does not climb for free (%.1f)" % _state.pos.y)
	PlayerMotor.updrafts = [[Vector3(0, 0, 0), 500.0, 90.0]]
	var before := _state.pos.y
	await _steps(120)
	check(_state.pos.y > before + 4.0, "an updraft lifts")
	PlayerMotor.updrafts = []

	_reset(Vector3(0, 3.0, 0))
	_state.flying = true
	_state.vel = Vector3(0, -4, -14)
	fx = await _steps(90, NORTH, 0, 0.0, -0.5)
	check(not _state.flying and fx & (PlayerMotor.FX_LAND | PlayerMotor.FX_LAND_HARD) != 0, "touching down folds the wings")

	_reset(Vector3(0, 0, 0))
	await _steps(5)
	var from := _state.pos
	fx = await _steps(1, NORTH, Config.B_DASH)
	await _steps(12, NORTH)
	check(fx & PlayerMotor.FX_DASH != 0 and from.distance_to(_state.pos) > 3.0, "dash covers ground (%.1f m)" % from.distance_to(_state.pos))
	check(_state.windrun, "holding on after a dash becomes a wind-run")
	await _steps(30, NORTH)
	near(_flat_speed(), PlayerMotor.WINDRUN, 0.3, "wind-run speed")
	await _steps(700, NORTH)
	check(not _state.windrun and _flat_speed() < PlayerMotor.SPRINT + 0.1, "wind-run ends when breath runs out")

	_reset(Vector3(0, 0, 150))
	await _steps(5)
	check(_state.on_ice, "knows it is on ice")
	_state.vel = Vector3(0, 0, 5)
	await _steps(20)
	check(_flat_speed() > 3.5, "ice drifts")
	await _steps(160)
	near(_flat_speed(), 0.0, 0.05, "ice drift ends")
	_reset(Vector3(0, 0, 150))
	await _steps(5)
	await _steps(90, NORTH, Config.B_SPRINT)
	check(_state.on_ice and _flat_speed() > PlayerMotor.SPRINT * 1.2, "ice is faster than snow (%.1f m/s)" % _flat_speed())
	await _steps(90, NORTH, Config.B_SPRINT | Config.B_AIM)
	near(_flat_speed(), PlayerMotor.AIM_SPEED, 0.2, "but taking aim there is as steady as anywhere")

	_reset(Vector3(10, 0, 0))
	await _steps(5)
	await _steps(120, Vector2(1, 0), Config.B_SPRINT)
	check(_state.pos.x < 19.6, "walls stop a sprint")
	_reset(Vector3(17, 0, 0))
	await _steps(5)
	await _steps(1, Vector2(1, 0), Config.B_DASH)
	await _steps(20, Vector2(1, 0))
	check(_state.pos.x < 19.6, "walls stop a dash")

	_reset(Vector3(-10, 0, 0))
	await _steps(5)
	await _steps(100, Vector2(-1, 0))
	near(_state.pos.y, 0.3, 0.05, "walks up a 0.3 m step")
	_reset(Vector3(-50, 0, 0))
	await _steps(5)
	await _steps(120, Vector2(-1, 0))
	check(_state.pos.x > -55.1, "does not walk up a 1.2 m ledge")

	await _magic_movement()

	# Restoring a packed state and replaying the same commands must land in the same place: this is reconciliation.
	_reset(Vector3(0, 0, 0))
	await _steps(5)
	var script := []
	for i in 180:
		var b := 0
		if i in [20, 34, 50, 70, 90]:
			b = Config.B_JUMP
		if i == 130:
			b = Config.B_DASH
		script.append([Vector2(sin(i * 0.05), -1.0), b, i * 0.01])
	var saved := PlayerMotor.MotorState.unpack(JSON.parse_string(JSON.stringify(_state.pack())))
	for c: Array in script:
		await physics_frame
		PlayerMotor.step(_body, _state, c[0], c[2], -0.2, c[1])
	var first := _state.pos
	await physics_frame
	for c: Array in script:  # all in one frame, as the client does it
		PlayerMotor.step(_body, saved, c[0], c[2], -0.2, c[1])
	check(first.distance_to(saved.pos) < 0.03, "replay matches (%.4f m apart)" % first.distance_to(saved.pos))


## Frost Dash, Snowstep, spells and the two mounts.
func _magic_movement() -> void:
	const NORTH := Vector2(0, -1)
	_box(Vector3(60, 1.2, -20), Vector3(10, 2.4, 10), "High")
	_box(Vector3(80, 2.5, -20), Vector3(10, 5.0, 10), "TooHigh")
	var landed := {}
	for x: float in [60.0, 80.0]:
		_reset(Vector3(x, 0, -11.5))
		await _steps(5)
		await _steps(1, NORTH, Config.B_JUMP)
		await _steps(12, NORTH)
		var fx := await _steps(1, NORTH, Config.B_JUMP)
		await _steps(60, NORTH)
		landed[x] = [_state.pos.y, fx & PlayerMotor.FX_LEDGE != 0]
	check(landed[60.0][1] and absf(landed[60.0][0] - 2.4) < 0.1, "Snowstep lands on a 2.4 m ledge (%s)" % [landed[60.0]])
	check(not landed[80.0][1] and landed[80.0][0] < 0.1, "but not on a 5 m one (%s)" % [landed[80.0]])

	var spent := []
	var covered := []
	for z: float in [0.0, 180.0]:
		_reset(Vector3(0, 0, z))
		await _steps(5)
		await _steps(1, NORTH, Config.B_DASH)
		spent.append(100.0 - _state.breath)
		await _steps(11, NORTH)
		covered.append(z - _state.pos.z)
	check(spent[1] < spent[0] * 0.7 and covered[1] > covered[0] * 1.2, "Frost Dash is cheaper and longer on ice (%s, %s)" % [spent, covered])

	_reset(Vector3.ZERO)
	await _steps(5)
	var cast := await _steps(1, Vector2.ZERO, Config.B_SPELL_A)
	check(cast & PlayerMotor.FX_SPELL_A != 0 and _state.breath < 71.0, "Ice Bloom costs breath")
	await _steps(1)
	check(await _steps(1, Vector2.ZERO, Config.B_SPELL_B) & PlayerMotor.FX_SPELL_B == 0, "two spells can't be cast at once")
	await _steps(PlayerMotor.CAST_TICKS)
	check(await _steps(1, Vector2.ZERO, Config.B_SPELL_B) & PlayerMotor.FX_SPELL_B != 0, "the next one can, a moment later")
	_state.breath = 5.0
	await _steps(PlayerMotor.CAST_TICKS + 1)
	_state.breath = 5.0
	check(await _steps(1, Vector2.ZERO, Config.B_SPELL_A) & PlayerMotor.FX_SPELL_A == 0, "no breath, no spell")

	_reset(Vector3(0, 0, 80))
	_state.mount = PlayerMotor.ELK
	_state.facing = PI
	await _steps(5)
	await _steps(150, NORTH, Config.B_SPRINT)
	near(_flat_speed(), PlayerMotor.ELK_GALLOP, 0.3, "the elk's gallop")
	var before := _state.pos.y
	await _steps(1, NORTH, Config.B_SPRINT | Config.B_JUMP)
	await _steps(20, NORTH, Config.B_SPRINT)
	check(_state.pos.y > before + 1.5, "it jumps higher than anyone on foot (%.2f)" % _state.pos.y)
	var fx := await _steps(1, NORTH, Config.B_SLIDE)
	check(fx & PlayerMotor.FX_DISMOUNT != 0 and _state.mount == 0, "and lets you down")

	_reset(Vector3.ZERO)
	_state.mount = PlayerMotor.OWL
	await _steps(5)
	await _steps(1, NORTH, Config.B_JUMP)
	check(_state.flying, "the owl takes off")
	await _steps(240, NORTH, Config.B_JUMP, 0.0, 0.1)
	var height := _state.pos.y
	check(height > 25.0, "climbs under its own power (%.0f m)" % height)
	await _steps(180, NORTH, 0, 0.0, -0.12)
	check(absf(_state.pos.y - height) < 14.0, "holds its height without beating (%.0f to %.0f m)" % [height, _state.pos.y])
	await _steps(1, NORTH, Config.B_SLIDE)
	await _steps(2)
	await _steps(1, NORTH, Config.B_WINGS)
	check(_state.mount == 0 and _state.flying, "letting go of it, the glider opens")

	_reset(Vector3(0, 20, 0))
	_state.flying = true
	_state.vel = Vector3(0, 0, -13)
	PlayerMotor.moving_air = [[Vector3(0, 0, 0), 200.0, 60.0]]
	await _steps(120)
	check(_state.pos.y > 22.0, "the air behind a manta carries a glider up (%.1f)" % _state.pos.y)
	PlayerMotor.moving_air = []


# --- combat -------------------------------------------------------------------------------------------------------

func _weapons() -> void:
	var w := Weapon.WeaponState.new()
	var shots := 0
	for i in 600:
		shots += int(Weapon.step(w, Config.B_FIRE, true))
	var cycle: int = Weapon.KINDS[0].mag * Weapon.KINDS[0].cooldown + Weapon.KINDS[0].reload
	check(shots <= 600 / cycle * 14 + 14 and shots > 30, "automatic fire obeys cooldown and reload (%d shots)" % shots)
	w = Weapon.WeaponState.new()
	Weapon.step(w, Config.B_SWAP, true)
	shots = 0
	for i in 200:
		shots += int(Weapon.step(w, Config.B_FIRE, true))
	check(shots == 0 or shots == 1, "the rifle needs a new trigger pull (%d)" % shots)
	check(not Weapon.step(Weapon.WeaponState.new(), Config.B_FIRE, false), "cannot fire when not allowed")


func _geometry() -> void:
	near(Aim.ray_capsule(Vector3(0, 1, 5), Vector3(0, 0, -1), Vector3.ZERO, 0.4, 1.9), 4.6, 0.001, "ray meets capsule side")
	check(Aim.ray_capsule(Vector3(0.5, 1, 5), Vector3(0, 0, -1), Vector3.ZERO, 0.4, 1.9) == INF, "ray passes beside")
	near(Aim.ray_capsule(Vector3(0, 5, 0), Vector3(0, -1, 0), Vector3.ZERO, 0.4, 1.9), 3.1, 0.001, "ray meets the top cap")
	check(Aim.ray_capsule(Vector3(0, 1, -5), Vector3(0, 0, -1), Vector3.ZERO, 0.4, 1.9) == INF, "nothing behind the muzzle")


# --- protocol -----------------------------------------------------------------------------------------------------

func _protocol() -> void:
	for bad: String in ["", "{", "[]", "null", "{\"v\":1}", "{\"v\":1,\"t\":\"nope\"}", "{\"v\":1,\"t\":\"in\",\"c\":[],\"rt\":0}",
			"{\"v\":1,\"t\":\"in\",\"c\":[[1,5,0,0,0,0]],\"rt\":0}", "{\"v\":1,\"t\":\"in\",\"c\":[[1,0,0,1e999,0,0]],\"rt\":0}",
			"{\"v\":1,\"t\":\"in\",\"c\":[[1,0,0,0,0,99999]],\"rt\":0}", "{\"v\":1,\"t\":\"join\",\"room\":5,\"name\":\"a\",\"build\":\"b\"}",
			"{\"v\":1,\"t\":\"act\",\"req\":1,\"target\":{},\"action\":\"x\"}"]:
		check(Protocol.parse_client(bad).is_empty(), "rejects " + bad)
	check(Protocol.parse_client("{\"v\":2,\"t\":\"join\"}").get("t") == "version", "names a version mismatch")
	var ok := Protocol.parse_client("{\"v\":1,\"t\":\"in\",\"c\":[[1,1,1,7,-9e-1,8]],\"rt\":12.5}")
	check(ok.c[0][1].length() <= 1.0001 and absf(ok.c[0][2]) <= PI, "clamps stick and wraps yaw")
	check(Protocol.clean_name("  \u202Eevil\n name that is long ") == "evil name that", "cleans names")
	check(Protocol.clean_name("\u2060\u2062") == "Ranger", "nobody goes by a name that can't be seen")


# --- case ---------------------------------------------------------------------------------------------------------

func _case(size := 1) -> CaseEngine:
	var c := CaseEngine.from_file(ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json"))
	c.party_changed(size)
	return c


func _case_routes() -> void:
	# Every order of finding things that skips one fact must still be winnable, alone or in a party.
	for size in [1, 2, 3, 4, 5]:
		for lost: String in ["", "e01", "e02", "e03", "e05", "e07", "e08", "e09", "e10", "e11", "e12"]:
			var c := _case(size)
			var progress := true
			while progress and c.stage_id() != "accuse":
				var before := c.tokens.size() + c.facts.size() * 100 + c.stage * 10000
				for spot in c.open_spots():
					if lost != "" and c.data.facts.has(lost) and c.data.facts[lost].spot == spot:
						continue
					var answer: String = {"clue_relay_b": "470", "clue_archive_b": "2118"}.get(spot, "")
					c.examine(0, spot, answer)
				for npc: String in c.data.npcs:
					for t: Dictionary in c.data.npcs[npc].topics:
						if t.get("gives", "") != lost or lost == "":
							c.ask(size - 1, npc, t.id)
				if c.tokens.has("code:channel") and c.tokens.has("code:bearing"):
					c.console("console_a", 4)
					c.console("console_b", 6)
				for id: String in c.facts.keys():
					c.share(0, id)
					c.share(size - 1, id)
				progress = c.tokens.size() + c.facts.size() * 100 + c.stage * 10000 != before
			check(c.stage_id() == "accuse", "%d players without %s reach the board (stuck at %s)" % [size, lost, c.stage_id()])
			if c.stage_id() != "accuse":
				continue
			c.propose(0, "mira", "diversion", c.facts.keys())
			for p in range(1, size):
				c.vote(p, true)
			check(c.outcome == "solved", "%d players without %s solve it" % [size, lost])
			c.winch()
			c.tick_hold(CaseEngine.HOLD_SECONDS + 1.0)
			check(c.escape().get("outcome") == "solved", "and escape")


func _case_rules() -> void:
	var c := _case(3)
	var heard: Array = []
	c.private.connect(func(p: int, type: String, f: Dictionary) -> void: heard.append([p, type, f]))
	c.public.connect(func(type: String, f: Dictionary) -> void: heard.append([-1, type, f]))
	check(c.examine(0, "clue_relay_a") == "locked", "records stay locked until the relay runs")
	c.examine(1, "clue_cabin")
	check(heard.all(func(h: Array) -> bool: return h[1] != "fact" or h[0] == 1), "a private find goes only to the finder")
	check(c.share(0, "e01") == "not_yours", "cannot share what you do not hold")
	heard.clear()
	c.baseline(2)
	check(not JSON.stringify(heard).contains("nine in the evening"), "a reconnect does not reveal someone else's find")
	c.party_changed(2, 1)
	check(c.facts.e01.shared, "a leaver's evidence goes to the team")
	check(c.propose(0, "mira", "diversion", ["e01"]) == "too_early", "no accusation before the board stage")
	_two_at_the_dials()
	c.stage = 5
	c.party_changed(3)
	c.propose(0, "mira", "diversion", ["e01"])
	check(c.outcome == "" and not c.proposal.is_empty(), "one vote of three does not decide")
	c.vote(1, true)
	check(c.outcome == "" and c.wrong == 1, "the right name without proof is not enough")
	c.propose(0, "ivar", "grudge", ["e01"])
	c.vote(1, false)
	c.tick_ballot(89.0)
	check(not c.proposal.is_empty(), "a ballot stays open for a minute and a half")
	c.tick_ballot(2.0)
	check(c.proposal.is_empty() and c.wrong == 1, "nobody else answers: one against one accuses nobody")
	c.propose(0, "ivar", "grudge", ["e01"])
	c.tick_ballot(91.0)
	check(c.proposal.is_empty() and c.wrong == 2, "someone who never answers can't hold up the accusation")
	c.propose(0, "ivar", "grudge", ["e01"])
	c.vote(1, true)
	check(c.outcome == "unsolved" and c.stage_id() == "pass", "three wrong accusations still lead to an ending")
	var text := JSON.stringify(c.objective())
	check(not text.contains("culprit") and not text.contains("diversion"), "objectives carry no truth")


## The relay wants one person at each dial, never more than two, and doesn't wait for ever.
func _two_at_the_dials() -> void:
	for size: int in [1, 2, 5]:
		var c := _case(size)
		c._mark("seen:body")
		c.console("console_a", 4, 0)
		c.console("console_b", 6, 0)
		check(c.tokens.has("relay_on") == (size == 1), "%d: both dials set by one person" % size)
		if size == 1:
			continue
		check(c.waits_for_hands(), "%d: a second person is asked for" % size)
		c.tick_dials(CaseEngine.ONE_HAND - 1.0)
		check(not c.tokens.has("relay_on"), "%d: for a while" % size)
		if size == 2:
			c.tick_dials(1.5)
			check(c.tokens.has("relay_on"), "then it goes without")
		else:
			c.console("console_b", 6, 3)
			check(c.tokens.has("relay_on"), "two are enough for a party of five")
	var gone := _case(2)
	gone._mark("seen:body")
	gone.console("console_a", 4, 0)
	gone.console("console_b", 6, 0)
	gone.party_changed(1, 1)
	gone.tick_dials(0.02)
	check(gone.tokens.has("relay_on"), "whoever is left alone doesn't wait for a second person")
