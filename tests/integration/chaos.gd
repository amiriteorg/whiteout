extends SceneTree
## Run through node tests/integration/chaos.mjs so engine script errors also fail the run.
## One real host, five clients with independent physics spaces and loopback WebSockets.
## Fixtures position players, bring Orm and an elk near, unlock a chest, down a friend and
## shorten the winch timer. Both cases must progress through accepted actions and finish solved.

const Driver := preload("chaos_bot.gd")
const HZ := Config.TICK_RATE
const ROAM := 24 * HZ

class App extends "res://scripts/core/client_main.gd":
	var driver := Driver.new()
	var replies := {}
	var welcomes := 0
	var offer := ""

	func _remember_seat() -> void:
		pass  # the five clients must never overwrite a local player's reservation

	func _forget_seat() -> void:
		pass


var host := preload("res://scripts/server/server_main.gd").new()
var room := Room.new()
var apps: Array[App] = []
var rng := RandomNumberGenerator.new()
var run_seed := 0
var phase := "boot"
var failed := false
var actions := {}
var screens := {}
var weapons := {}
var spells := {}
var effects := 0
var walked := 0
var stages := 0
var url := ""
var _steps_up := false  # somebody thrown out of reach while they were asking steps up once more; refused within reach is a fault


func _initialize() -> void:
	_run.call_deferred()


func _fail(reason: String) -> void:
	if failed:
		return
	failed = true
	print("FAIL seed=%d tick=%d %s %s" % [run_seed, room.tick, phase, reason])
	for a in apps:
		if a.me >= 0 and room.seats[a.me] != null:
			var s := room.seats[a.me]
			print("  seat=%d at=%s velocity=%s bits=%d screen=%s enabled=%s blocked=%d" % [s.id, s.motor.pos, s.motor.vel, a.driver.bits, a.screens.current, a.input.enabled, a.driver.blocked])
	quit(1)


func _wait(ticks: int) -> void:
	for i in ticks:
		await physics_frame


func _until(test: Callable, why: String, ticks := 8 * HZ) -> void:
	for i in ticks:
		if test.call():
			return
		await physics_frame
	_fail("timeout " + why)


func _message(m: Dictionary, a: App) -> void:
	if not _finite(m):
		_fail("non-finite " + m.t)
	match m.t:
		"welcome":
			a.welcomes += 1
		"find":
			a.offer = m.offer[0]
		"res":
			a.replies[int(m.req)] = m.code
		"said":
			actions.chat = true
		"err":
			_fail("socket " + m.code)
		"ev":
			if a == apps.front():
				for e: Array in m.e:
					match e[0]:
						"mark":
							actions.mark = true
						"sight":
							actions.sight = true
						"shot", "loose", "swing":
							var id := int(e[1])
							# Swing events carry the combo index, so read the equipped weapon at the host.
							var w := int(e[6]) if e[0] == "shot" else (int(e[3]) if e[0] == "loose" else room.seats[id].weapon.id())
							weapons["%d/%d" % [id, w]] = true
						"fx":
							var bits := int(e[2])
							effects |= bits
							for flag in [PlayerMotor.FX_SPELL_A, PlayerMotor.FX_SPELL_B]:
								if bits & flag:
									spells[Kit.spell_id(room.seats[int(e[1])].look, flag == PlayerMotor.FX_SPELL_B)] = true


func _finite(v: Variant) -> bool:
	match typeof(v):
		TYPE_FLOAT:
			return is_finite(v)
		TYPE_ARRAY, TYPE_DICTIONARY:
			for item: Variant in v:
				if not _finite(v[item] if v is Dictionary else item):
					return false
	return true


func _watch() -> void:
	for h in room.hostiles:
		if not h.global_transform.is_finite():
			_fail("non-finite hostile transform")
	for a in apps:
		if a.screens.is_open():
			screens[a.screens.current] = true
		if a.net.unreadable > 0 or a.net.state == NetClient.State.FAILED:
			_fail("unreadable message or failed socket")
			return
		if a.me < 0 or room.seats[a.me] == null:
			continue
		var s := room.seats[a.me]
		var bot := a.driver
		if s.lamp != 0:
			actions.lantern = true
		if s.weapon.reload > 0:
			actions.reload = true
		if s.buttons & Config.B_SPRINT:
			actions.sprint = true
		for avatar: Avatar in a.avatars.values():
			if not avatar.global_transform.is_finite() or not avatar._pivot.transform.is_finite() or avatar._pivot.basis.determinant() <= 0.0:
				_fail("invalid avatar in client %d" % s.id)
		if not is_finite(s.yaw) or not is_finite(s.pitch) or not _finite(s.motor.pack()) or not _finite(a.player.motor.pack()) \
				or not a.player.view_position.is_finite() or not a.rig.camera.global_transform.is_finite():
			_fail("non-finite pose for seat %d" % s.id)
		if not s.connected or not s.alive() or room.caller.holds(s) or s.escaped or room.company.lobby or room.ended or bot.anchor.distance_to(s.motor.pos) > 0.6:
			bot.anchor = s.motor.pos
			bot.blocked = 0
		elif bot.stick != Vector2.ZERO and a.input.enabled and not a.screens.is_open() and not a.chatter.writing and not a.opening.visible:
			bot.blocked += 1
			bot.longest = maxi(bot.longest, bot.blocked)
			if bot.blocked >= 20 * HZ:
				_fail("seat %d cannot move for 20 seconds" % s.id)


func _act(a: App, target: String, verb: String, arg := "") -> void:
	a._act(target, verb, arg)
	var req := a._req
	await _until(func() -> bool: return a.replies.has(req), "answer to " + verb)
	if a.replies.get(req, "missing") != "":
		var s := room.seats[a.me]
		for r in room.residents:
			if _steps_up and r.key == target and a.replies.get(req) == "range" and not WorldBuilder.can_reach(room.get_world_3d().direct_space_state, s.motor.pos, r.pos, Room.INTERACT_RANGE, true):
				var close := room.hostiles.filter(func(h: Hostile) -> bool: return h.global_position.distance_to(s.motor.pos) < 12.0).map(func(h: Hostile) -> Array: return [h.kind, h.state])
				print("moved seat=%d tick=%d from %s, now at %s going %s, near %s" % [s.id, room.tick, target, s.motor.pos, s.motor.vel, close])
				_near(a, r.pos)
				_steps_up = false
				await _act(a, target, verb, arg)
				return
		var there := room.residents.filter(func(r: Resident) -> bool: return r.key == target).map(func(r: Resident) -> Array: return [r.pos, r.act, r.goal])
		_fail("seat %d %s %s refused %s: stands at %s looking %.2f %.2f, opened %s, %s" % [a.me, verb, target, a.replies.get(req), s.motor.pos, s.yaw, s.pitch, room.opened.keys(), there])
	else:
		actions[verb] = true


func _close(a: App) -> void:
	if a.chatter.writing:
		a.chatter.close()
		if a.chatter.writing:
			_fail("cannot close chat")
	if a.screens.is_open():
		var which := a.screens.current
		screens[which] = true
		a._on_ui(&"menu")
		if a.screens.is_open():
			_fail("cannot close " + which)
	if a._started and a.net.state == NetClient.State.JOINED and not a.opening.visible and not a.input.enabled:
		_fail("input still disabled after closing screen")


func _run() -> void:
	var opts := Args.parse()
	if not opts.has("bot"):
		_fail("use --bot for ephemeral preferences")
		return
	run_seed = int(opts.seed)
	rng.seed = run_seed
	room.valley_seed = maxi(1, run_seed)
	host.room = room
	host.options = {"room": "CHAOS5", "port": "0", "bind": "127.0.0.1", "lobby": ""}
	root.add_child(host)
	url = "ws://127.0.0.1:%d" % host._listener.get_local_port()
	for i in 5:
		var view := SubViewport.new()
		view.own_world_3d = true
		view.size = Vector2i(1280, 720)
		root.add_child(view)
		var a := App.new()
		apps.append(a)
		view.add_child(a)
		a.driver.rng.seed = run_seed * 10 + i
		a.input.bot = a.driver
		a.net.message.connect(_message.bind(a))
	physics_frame.connect(_watch)
	await _wait(2)
	for i in 5:
		var a := apps[i]
		a._join("Bot %d" % i, i, host.code, url)
		await _until(func() -> bool: return a.me == i and a.screens.current == "lobby", "first lobby")
	print("CHAOS seed=%d joined five" % run_seed)
	var stats := await _evening()
	for a in apps:
		a.net.leave()
	await _wait(8)
	physics_frame.disconnect(_watch)
	for a in apps:
		a.get_viewport().queue_free()
	apps.clear()
	host.queue_free()
	await _wait(120)
	print("PASS chaos seed=", run_seed, " ", stats)
	quit()


func _evening() -> String:
	var start_ms := Time.get_ticks_msec()
	for story in ["silent_relay", "borrowed_light"]:
		weapons.clear()
		spells.clear()
		actions.clear()
		effects = 0
		await _begin(story)
		for stage: Dictionary in room.case.data.stages:
			phase = story + "/" + stage.id
			await _until(func() -> bool: return room.case.stage_id() == stage.id and apps.all(func(a: App) -> bool: return a.case_state.get("stage") == stage.id), "stage on all five clients")
			stages += 1
			print("stage ", phase, " tick=", room.tick)
			await _roam()
			await _conversations()
			await _finish_stage(stage.id, story == "borrowed_light")
		await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.screens.current == "ending"), "all five endings")
		if room._last_page.outcome != "solved":
			_fail("wrong outcome")
		await _replay()
		await _act(apps.front(), "self", "story", story)
		await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.screens.catalogue.selected == story), "change story")
		_check_coverage()
		screens.clear()
	var longest := 0
	for a in apps:
		longest = maxi(longest, a.driver.longest)
	var stats := "stages=%d roaming=%.2fmin elapsed=%.2fmin longest_stall=%.2fs" % [stages, walked / (60.0 * HZ), (Time.get_ticks_msec() - start_ms) / 60000.0, longest / float(HZ)]
	return stats


func _replay() -> void:
	_press(apps.front(), "Play again")
	await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a._company.get("open", false)), "new lobby")
	for i in range(1, apps.size()):
		if apps[i].screens.current != "ending":
			_fail("somebody else closed the last page")
		_press(apps[i], "Play again")
	await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.screens.current == "lobby"), "replay")


func _begin(story: String) -> void:
	phase = story + "/lobby"
	var lead := apps[0]
	await _act(lead, "self", "story", story)
	for i in range(1, 5):
		await _act(apps[i], "self", "ready", "1")
	await _act(lead, "self", "begin")
	await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a._started and a.opening.visible), "five openings")
	for a in apps:
		var key := InputEventKey.new()
		key.pressed = true
		key.keycode = KEY_SPACE
		a.opening._input(key)
	await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.input.enabled and a.player.ready_to_play and room.seats[a.me].watching_until == 0), "skip opening")
	actions.skip = true


func _check_coverage() -> void:
	print("screens ", screens.keys(), " actions ", actions.keys())
	print("weapon slots ", weapons.keys(), " spells ", spells.keys(), " effects ", effects)
	for name in ["title", "lobby", "read", "find", "dialogue", "history", "notebook", "console", "lock", "board", "vote", "map", "menu", "ending"]:
		if not screens.has(name):
			_fail("missed screen " + name)
	for action in ["sprint", "reload", "lantern", "chat", "mark", "sight", "ride", "revive", "thread", "vote", "ask", "pin", "share", "examine"]:
		if not actions.has(action):
			_fail("missed action " + action)
	for i in Kit.PEOPLE.size():
		for w: int in Kit.PEOPLE[i].weapons:
			if not weapons.has("%d/%d" % [i, w]):
				_fail("missed seat %d weapon %d" % [i, w])
		for spell: String in Kit.PEOPLE[i].spells:
			if not spells.has(spell):
				_fail("missed spell " + spell)
	for flag in [PlayerMotor.FX_SLIDE, PlayerMotor.FX_DASH, PlayerMotor.FX_JUMP, PlayerMotor.FX_WINGS, PlayerMotor.FX_DISMOUNT]:
		if not effects & flag:
			_fail("missed motor effect %d" % flag)


func _press(a: App, label: String) -> void:
	for b: Button in a.screens._root.find_children("*", "Button", true, false):
		if b.text == label and b.is_visible_in_tree() and not b.disabled:
			b.pressed.emit()
			return
	_fail("missing button " + label)


func _interrupt(a: App) -> void:
	var bot := a.driver
	if a.screens.is_open() or a.chatter.writing:
		_close(a)
		return
	var choices := [&"map", &"menu", &"notebook", &"sight", &"ping_look", &"ping_danger", &"ping_gather", &"chat"]
	# Stage objectives are exercised below. Anything else within reach is fair game.
	var spot := a._nearest_spot()
	if spot == "" or spot.begins_with("npc_") or spot.begins_with("console"):
		choices.append(&"interact")
	a._on_ui(choices[bot.rng.randi() % choices.size()])
	if a.chatter.writing:
		if bot.rng.randf() < 0.5:
			a.chatter._next_person()
		a.chatter._send("Over here %d" % bot.rng.randi_range(1, 1000))
	elif a.screens.current == "notebook" and bot.rng.randf() < 0.5:
		a.screens._show_history("notebook")


func _place(a: App, at: Vector3) -> void:
	var s := room.seats[a.me]
	if not at.is_finite():
		_fail("no ground for fixture")
		return
	if room.caller.holds(s):
		room.caller._free("driven")
	s.below = false
	room._spawn(s)
	s.motor.pos = at + Vector3.UP * 0.05


func _roam() -> void:
	var places := room.world.landmarks.values()
	for a in apps:
		var p: Vector3 = places[rng.randi() % places.size()]
		var at := room.level_ground(p.x + rng.randf_range(-15, 15), p.z + rng.randf_range(-15, 15), 1.0)
		if at == Vector3.INF:
			at = room.world.spawns[a.me].origin
		_place(a, at)
	var t := 0
	while t < ROAM or apps.any(func(a: App) -> bool: return a.driver.blocked > 2 * HZ):
		for a in apps:
			a.driver.move(t)
			if t < ROAM and t >= 300 and t % 60 == a.me * 11:
				_interrupt(a)
			elif t >= ROAM:
				_close(a)
		await physics_frame
		walked += 1
		t += 1
		if room.ended:
			_fail("ended before extraction")
	for a in apps:
		a.driver.stop()
	await _wait(8)
	for a in apps:
		_close(a)


func _near(a: App, target: Vector3) -> void:
	var body := room.seats[a.me].body
	for i in 16:
		var step := Vector3.BACK.rotated(Vector3.UP, i * TAU / 16) * 1.4
		var at := room._ground(target + step + Vector3.UP * 1.0)
		if at == Vector3.INF:
			continue
		var pose := Transform3D(Basis.IDENTITY, at + Vector3.UP * 0.05)
		if body.test_move(pose, Vector3.ZERO, null, body.safe_margin, true):
			continue
		if WorldBuilder.can_reach(room.get_world_3d().direct_space_state, pose.origin, target, Room.INTERACT_RANGE):
			_place(a, at)
			return
	_fail("unreachable fixture at " + str(target))


func _visit(a: App, key: String, verb: String, arg := "") -> void:
	var at := room._spot(key)
	for r in room.residents:
		if r.key == key:
			at = r.pos
	_near(a, at)
	await _wait(5)
	# A strolling resident can return to their post while the player settles.
	for r in room.residents:
		if r.key == key and not WorldBuilder.can_reach(room.get_world_3d().direct_space_state, room.seats[a.me].motor.pos, r.pos, Room.INTERACT_RANGE, true):
			_near(a, r.pos)
	_steps_up = true
	await _act(a, key, verb, arg)
	_steps_up = false
	_close(a)


func _find(a: App, id: String) -> void:
	var key: String = room.case.data.facts[id].spot
	await _visit(a, key, "examine")
	if room.case.data.locks.has(id):
		await _act(a, key, "examine", room.case.data.locks[id].answer)
		_close(a)
	await _act(a, "fact", "share", id)
	await _until(func() -> bool: return apps.all(func(other: App) -> bool: return other.screens.facts.get(id, {}).get("shared", false)), "sharing " + id)


func _finish_stage(stage: String, second: bool) -> void:
	var a := apps[0]
	match stage:
		"find_aksel", "crossing":
			await _visit(a, "clue_bag" if second else "body", "examine")
		"his_last_day":
			await _find(apps[2], "e12")
			await _find(apps[3], "e01")
			await _find(apps[1], "e05")
		"flags":
			await _find(apps[1], "b01")
			await _find(apps[2], "b02")
			await _find(apps[3], "b03")
		"windows":
			await _find(apps[4], "b04")
			await _find(a, "b05")
		"relay":
			await _rejoin()
			for i in 2:
				var user := apps[i]
				var dial := "console_a" if i == 0 else "console_b"
				user._release_for_ui()
				user.screens.console(dial, 1)
				await _wait(2)
				_close(user)
				await _visit(user, dial, "set", (["7", "2"] if second else ["4", "6"])[i])
		"station_records":
			await _treasure()
			if not second:
				await _find(apps[4], "e02")
			await _find(apps[3], "b06" if second else "e03")
		"observatory":
			await _find(apps[2], "e08")
			await _find(apps[1], "e10")
		"laundry":
			await _visit(apps[3], "npc_ivar", "ask", "windows")
			await _visit(apps[1], "npc_mira", "ask", "knock")
			await _find(apps[2], "b07")
		"accuse":
			await _act(a, "board", "pin", "q2" if second else "p1")
			await _visit(a, "board", "board")
			apps[2]._on_ui(&"notebook")
			await _act(a, "board", "propose", "runa|exchange|b03,b05,b06,b07" if second else "mira|diversion|e01,e02,e03,e10")
			await _until(func() -> bool: return apps[2].screens.current == "vote", "vote over notebook")
			await _resume_socket(apps[2])
			await _until(func() -> bool: return apps[2].screens.current == "vote", "restored ballot")
			for i in [1, 2, 3]:
				var voter := apps[i]
				await _until(func() -> bool: return voter.screens.current == "vote", "ballot")
				_press(voter, "Disagree" if i == 1 else "Agree")
				await _until(func() -> bool: return voter.replies.has(voter._req), "ballot reply")
				if voter.replies[voter._req] != "":
					_fail("vote refused")
			actions.vote = true
			for voter in apps:
				await _until(func() -> bool: return voter.screens.current == "read", "verdict")
				_close(voter)
		"pass":
			await _fieldwork()
			await _visit(a, "lift", "winch")
		"hold":
			room.case.hold_left = 0.25
		"leave":
			for user in apps:
				_place(user, room._spot("extract") + Vector3.RIGHT * (user.me - 2))
		_:
			_fail("no route for " + stage)


func _conversations() -> void:
	for i in room.residents.size():
		await _visit(apps[(i + stages) % apps.size()], room.residents[i].key, "talk")
	var orm := room.guide
	orm._stage = room.case.stage_id()
	orm.pos = orm._post(room.case.data.guide.stages[orm._stage])
	orm.here = true
	orm._spoken = false
	var a := apps[(room.residents.size() + stages) % apps.size()]
	_near(a, orm.pos)
	await _act(a, Wayfarer.KEY, "talk")
	await _act(a, Wayfarer.KEY, "ask", "help")
	_close(a)


func _resume_socket(a: App) -> void:
	var seat := a.me
	var token := a.net.token
	var before := a.welcomes
	a.net._ws.close(-1)
	await _until(func() -> bool: return a.welcomes > before and a.player.ready_to_play and a._started, "resume socket", 15 * HZ)
	if a.me != seat or a.net.token == token or a.opening.visible:
		_fail("lost seat or watched opening twice")


func _rejoin() -> void:
	var a := apps[rng.randi_range(1, 3)]
	a._on_ui(&"map")
	await _resume_socket(a)
	_close(a)
	var late := apps[4]
	late._leave()
	await _until(func() -> bool: return late.screens.current == "title", "return to title")
	await _until(func() -> bool: return room.seats[4] == null, "release seat")
	late._join("Bot 4", 4, host.code, url)
	await _until(func() -> bool: return late.me == 4 and late._started and late.player.ready_to_play and late.case_state.get("stage") == room.case.stage_id(), "late join")
	if late.opening.visible:
		_fail("late join replayed opening")
	_close(late)


func _treasure() -> void:
	var user := apps[1]
	var c := room.hoard.chests[0]
	_near(user, c.pos)
	room.hoard._open(c, null, true)
	await _act(user, c.id, "open")
	await _until(func() -> bool: return user.screens.current == "find", "chest")
	_close(user)
	await _act(user, c.id, "take", user.offer)
	_close(user)


func _fieldwork() -> void:
	var a := apps[0]
	var s := room.seats[0]
	var down := room.seats[1]
	_place(a, room.world.spawns[0].origin)
	_place(apps[1], s.motor.pos + Vector3.RIGHT)
	room._hurt(down, 10000)
	await _act(a, "1", "revive")
	await _until(func() -> bool: return down.alive(), "revival")
	var seal: Vector3 = room.world.seals.eyrie.pos
	_place(a, room._ground(seal + Vector3.BACK * 4 + Vector3.UP * 5))
	a.driver.turn = 0.0
	a.driver.tilt = 0.0
	a.input.yaw = 0.0
	a.input.pitch = 0.0
	# The host turns whoever it places; what counts is where the client says it looks after that.
	await _until(func() -> bool: return absf(s.yaw) < 0.01 and a.player.motor.pos.distance_to(s.motor.pos) < 1.0 and room._can_thread(s, "eyrie"), "face seal")
	await _act(a, "eyrie", "thread", "on")
	await _until(func() -> bool: return s.thread == "eyrie", "thread attached")
	await _act(a, "eyrie", "thread", "off")
	for animal in room.animals:
		if animal is Spirit and animal.kind == "elk":
			await _ask_a_ride(a, animal)
			await _until(func() -> bool: return s.steed == animal, "mounted")
			a.driver.stick = Vector2.UP
			await _wait(35)
			a.driver.bits = Config.B_SLIDE
			await _until(func() -> bool: return s.steed == null, "dismount")
			a.driver.stop()
			await _wait(6)
			return
	_fail("no elk")


## A wild elk with an enemy awake within 22 m is afraid and rightly carries nobody, and in the storm one may come out of the dark at any moment.
## That is the only refusal there may be; anything else is a fault.
func _ask_a_ride(a: App, elk: Animal) -> void:
	for tries in 5:
		var level := room.level_ground(elk.pos.x, elk.pos.z, 1.7)
		if level != Vector3.INF:
			elk.pos = level
		_near(a, elk.pos)
		for h in room.hostiles:
			if not h is Listener and not h.parked and h.global_position.distance_to(elk.pos) < 60.0:
				h.park(room.world.landmarks.lake + Vector3.UP * 300.0)
		elk.trust[0] = 1.0
		elk.fear = 0.0
		elk.state = Animal.State.BOW
		a._act(str(elk.id), "ride", "")
		var req := a._req
		await _until(func() -> bool: return a.replies.has(req), "answer to ride")
		var said: String = a.replies.get(req, "missing")
		if said == "":
			actions["ride"] = true
			return
		var close := room.senses.hunters.filter(func(h: Dictionary) -> bool: return h.pos.distance_to(elk.pos) < 23.0)
		if said != "wary" or elk.fear <= 0.3 or close.is_empty():
			_fail("elk %d refused %s: fear %.2f, state %d, enemies near %s, at %s" % [elk.id, said, elk.fear, elk.state, close, elk.pos])
			return
		print("afraid tick=%d of %s" % [room.tick, close])
	_fail("an elk that stays afraid")
