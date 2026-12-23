extends SceneTree
## Runs the real client against its own in-process server, stages moments and photographs them:
##   tools/godot.sh --path game --resolution 1280x720 -s ../tools/capture/play.gd -- --solo --out=DIR [--only=a,b] [--look=0..3]
## Staging moves the server's player, so everything on screen has gone through the network and the predictor.

var client: Node
var room: Room
var seat: Room.Seat
var out := ""
var only := PackedStringArray()


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var o := Args.parse()
	out = o.get("out", "/tmp")
	only = String(o.get("only", "")).split(",", false)
	if "five" in only and o.has("tablet"):
		# macOS caps a decorated window to the desktop height at launch.
		root.borderless = true
		root.size = Vector2i(2752, 2064)
		await process_frame
	client = (load("res://scripts/core/client_main.gd") as GDScript).new()
	root.add_child(client)
	if _wants("title"):
		client._leave()
		await _wait(1.5)
		await _shot("title")
		client._start_host("Ranger", int(o.get("look", "0")), "127.0.0.1")
	for i in 600:
		await process_frame
		if client._started and client.player.ready_to_play:
			break
	if not client._started:
		print("FAIL the client never joined")
		quit(1)
		return
	room = client._host.room
	seat = room.seats[0]
	await _wait(1.0)
	if Args.parse().has("danish"):
		Prefs.choose("language", "da")
		room.company.act(seat, "lang", "da")
	if "five" in only:
		await _five()
		quit()
		return
	await _scene("start", 1.0, func() -> void: pass)
	await _scene("run", 1.2, func() -> void:
		_put("lake", Vector3(60, 0, 30), 2.4)
		_hold(Vector2(0, -1), Config.B_SPRINT))
	if _wants("tracks"):  # what the snow keeps: steps, a slide, somebody come down, a snow angel
		_put("lake", Vector3(74, 0, 58), 0.4)
		_hold(Vector2(0, -1), 0)
		await _wait(2.2)
		client.input.bot = null
		client.input.release_all()
		await _wait(0.5)
		var space: PhysicsDirectSpaceState3D = client.get_world_3d().direct_space_state
		var on := func(x: float, z: float) -> Dictionary:
			var top: Vector3 = client.player.view_position + client.rig.camera.global_basis.x * x + Vector3(client.rig.camera.global_basis.z.x, 0, client.rig.camera.global_basis.z.z).normalized() * z + Vector3.UP * 4.0
			return space.intersect_ray(PhysicsRayQueryParameters3D.create(top, top + Vector3.DOWN * 9.0, Config.LAYER_WORLD))
		for i in 12:
			var spot: Dictionary = on.call(1.5 + 0.12 * i, 2.0 - 0.6 * i)
			client.fx.furrow("show", spot.position, spot.normal, 0.19, 0.11)
			for s: float in [-1.0, 1.0]:
				spot = on.call(-3.6 + s * 1.1, 2.0 - 0.6 * i)
				client.fx.furrow("wing%d" % s, spot.position, spot.normal, 0.035, 0.05)
		var fell: Dictionary = on.call(-1.0, -1.6)
		client.fx.hollow(fell.position, fell.normal, 0.5, 0.18)
		fell = on.call(0.6, -2.6)
		client.fx.angel(fell.position, fell.normal, 0.6, 1.0)
		await _wait(0.3)
		await _shot("tracks")
		client.input.pitch = -0.75
		await _wait(0.5)
		await _shot("tracks_down")
	for who: String in ["Kira", "Silva", "Boden", "Eli", "Freya"]:
		if not _wants("angel_" + who.to_lower()):
			continue
		_become(who)
		_put("cabin", Vector3(17, 0, 30), 0.4)
		await _wait(0.8)
		_hold(Vector2.ZERO, Config.B_ANGEL)
		await _wait(0.3)
		client.input.bot = null
		client.input.release_all()
		client.input.pitch = -0.6
		await _wait(1.55)
		await _shot("angel_" + who.to_lower())
		await _wait(2.6)
		await _shot("angel_" + who.to_lower() + "_after")
	if _wants("spray"):
		for on_elk: bool in [false, true]:
			_put("lake", Vector3(66, 0, 34), 1.2)
			if on_elk:
				_become("Silva")
				client.sky.change("dusk", true)
				_ride("elk")
			_hold(Vector2(-1, 0.25), Config.B_SPRINT)
			await _wait(1.3)
			for k in 4:
				await _wait(0.12)
				await _shot("spray_%s%d" % ["elk" if on_elk else "", k])
		client.sky.change("clear", true)
	# The two children in the birch wood: as you come, and again after you have looked the other way.
	var straw: Node3D = null if client.effigies._figures.is_empty() else client.effigies._figures[2].node
	var past := func(turn: float) -> void:
		var side := straw.position - Vector3(sin(straw.rotation.y), 0, cos(straw.rotation.y)) * 4.0
		if not straw.has_meta(&"from"):
			straw.set_meta(&"from", side)
		side = straw.get_meta(&"from")
		var to := straw.position - side
		_place(side, atan2(-to.x, -to.z) + turn)
	await _scene("effigy_back", 1.0, func() -> void: past.call(0.12))
	await _scene("effigy_turned", 0.6, func() -> void:
		past.call(PI)
		await _wait(2.0)
		past.call(0.12))
	await _scene("windrun", 0.9, func() -> void:
		_put("lake", Vector3(66, 0, 34), 1.2)
		client.input.press(Config.B_DASH)
		_hold(Vector2(0, -1), 0))
	await _scene("jump", 0.42, func() -> void:
		_put("cabin", Vector3(-14, 0, 8), 2.2)
		_hold(Vector2(0, -1), Config.B_SPRINT)
		client.input.press(Config.B_JUMP))
	await _scene("fly", 1.6, func() -> void:
		_put("lake", Vector3(40, 34, 60), 0.5)
		seat.motor.flying = true
		seat.motor.vel = Vector3(-6, 0, -12)
		client.input.pitch = -0.12
		_hold(Vector2(0, -1), 0))
	await _scene("aim", 0.8, func() -> void:
		_near_enemy("sentinel", 7.0)
		_hold(Vector2.ZERO, Config.B_AIM))
	await _scene("fight", 0.35, func() -> void:
		_near_enemy("sentinel", 6.0)
		room.hostiles[0].wake()
		_hold(Vector2.ZERO, Config.B_AIM | Config.B_FIRE))
	for light: String in ["dusk", "night"]:
		await _scene("still_" + light, 1.0, func() -> void:
			client.sky.change(light, true)
			seat.lamp = 1
			_near_enemy("sentinel", 4.2)
			_hold(Vector2.ZERO, Config.B_AIM))
	await _scene("warden", 1.3, func() -> void: _near_enemy("warden", 14.0))
	await _scene("wolves", 0.8, func() -> void: _near_animal("wolf", 9.0))
	await _scene("reindeer", 0.8, func() -> void: _near_animal("reindeer", 12.0))
	await _scene("fox", 0.8, func() -> void: _near_animal("fox", 6.0))
	await _hearths()
	await _vistas()
	await _far_country()
	await _moods()
	await _fights()
	await _wilds()
	await _under()
	await _scene("body", 0.8, func() -> void: _at_spot("body", 2.4))
	await _scene("talk", 1.2, func() -> void:
		room.case._mark("seen:body")
		_at_spot("npc_runa", 2.0)
		await _wait(0.4)
		client._on_ui(&"interact"))
	for who: String in ["soren", "tor", "mira", "ivar"]:
		if room.world.spots.has("npc_" + who):
			await _scene("talk_" + who, 1.4, func() -> void:
				_at_spot("npc_" + who, 2.0)
				await _wait(0.4)
				client._on_ui(&"interact"))
	# A chest: shut, being forced, and what was in it.
	await _scene("chest", 1.0, func() -> void:
		client.screens.close()
		client.sky.change("clear", true)
		_chest(0))
	await _scene("chest_forced", 1.6, func() -> void:
		_chest(1)
		await _wait(0.6)
		client._on_ui(&"interact"))
	await _scene("chest_open", 1.2, func() -> void:
		_chest(2)
		await _wait(0.6)
		room.hoard.chests[2].offer = ["owl_feather", "stone_eye", "moth_lantern"]
		room.hoard._open(room.hoard.chests[2], seat, true))
	await _scene("chest_after", 1.0, func() -> void:
		client.screens.close()
		_chest(2)
		await _wait(0.6)
		room._act(seat, "chest_2", "take", "stone_eye")
		seat.relics.append_array(["owl_feather", "compass"])
		client._carry(["owl_feather", "compass"]))
	# The seven flames: all of them, one going out, the words over somebody who is down, and the night lost.
	await _scene("seven", 1.0, func() -> void:
		client.screens.close()
		client.sky.change("dusk", true)
		_lodge_front(9.0))
	await _scene("seven_far", 1.0, func() -> void:
		client.sky.change("night", true)
		_lodge_front(17.0))
	await _scene("seven_out", 1.1, func() -> void:
		client.sky.change("dusk", true)
		_lodge_front(7.0)
		await _wait(0.5)
		for i in 3:
			room.seven.lose("snow", seat))
	await _scene("seven_down", 1.0, func() -> void:
		_lodge_front(9.0)
		await _wait(0.3)
		room._hurt(seat, 999))
	await _scene("seven_lost", 1.6, func() -> void:
		_lodge_front(9.0)
		room.seven.out.append(["ice", 1, "Boden"])
		while room.seven.lit > 0:
			room.seven.lose("snow", seat))
	await _scene("seven_again", 1.5, func() -> void:
		client.screens.close()
		room._act(seat, "self", "again", "")
		await _wait(0.5)
		_lodge_front(9.0))
	await _the_first()
	# The Drifters: circling, crying, falling, and somebody thrown.
	var it: Drifter = room.hostiles.filter(func(h: Hostile) -> bool: return h is Drifter)[0]
	for moment: Array in [["drifter_circle", Hostile.State.STALK], ["drifter_cry", Hostile.State.CROUCH], ["drifter_fall", Hostile.State.LEAP], ["drifter_grab", Hostile.State.STRIKE]]:
		await _scene(moment[0], [1.6, 0.7, 0.32, 0.25][["drifter_circle", "drifter_cry", "drifter_fall", "drifter_grab"].find(moment[0])], func() -> void:
			client.screens.close()
			room.case.stage = room.case.data.stages.find_custom(func(s: Dictionary) -> bool: return s.id == "observatory")
			client.sky.change("night", true)
			seat.lamp = 1
			seat.hp = seat.full()
			_look_at(room.world.landmarks.lake + Vector3(0, 0, -12), 26.0, 0.6)
			it._enter(Hostile.State.STILL)
			await _wait(0.4)
			it.timer = 0.0
			await _until(func() -> bool: return it.state == moment[1], 12.0)
			var to := it.global_position + Vector3.UP * 1.2 - seat.motor.pos - Vector3.UP * 1.5
			client.input.yaw = atan2(-to.x, -to.z)
			client.input.pitch = clampf(atan2(to.y, Vector2(to.x, to.z).length()) - 0.1, -0.5, 0.75))
	# Orm: his light from far off, and close by.
	await _scene("orm_far", 1.0, func() -> void:
		client.screens.close()
		client.sky.change("dusk", true)
		_orm("his_last_day")
		_look_at(room.guide.pos, 60.0, room.guide.yaw + 0.3))
	await _scene("orm", 2.6, func() -> void:
		client.screens.close()
		_orm("relay")
		_look_at(room.guide.pos, 4.4, room.guide.yaw + 0.2))
	await _scene("orm_talks", 1.6, func() -> void:
		_orm("relay")
		_look_at(room.guide.pos, 2.2, room.guide.yaw)
		await _wait(1.0)
		client._on_ui(&"interact"))
	await _scene("clue", 1.0, func() -> void:
		client.screens.close()
		_at_spot("clue_storage", 1.8)
		await _wait(0.4)
		client._on_ui(&"interact"))
	await _scene("console", 1.0, func() -> void:
		client.screens.close()
		_at_spot("console_a", 1.8)
		await _wait(0.4)
		client._on_ui(&"interact"))
	await _scene("notebook", 0.8, func() -> void:
		client.screens.close()
		client._on_ui(&"notebook"))
	await _scene("sight", 0.7, func() -> void:
		client.screens.close()
		_put("relay", Vector3(0, 0, 10), 0.0)
		seat.sight_ready = 0
		await _wait(0.4)
		client._on_ui(&"sight"))
	await _scene("menu", 0.6, func() -> void: client._on_ui(&"menu"))
	await _interface()
	for thing: Array in [["satchel", "clue_satchel"], ["drawer", "clue_relay_b"], ["tape", "clue_archive_b"]]:
		await _scene(thing[0], 0.8, func() -> void:
			client.screens.close()
			room.case._mark("relay_on")
			_at_spot(thing[1], 2.2)
			await _wait(0.8))
		await _scene(thing[0] + "_open", 0.8, func() -> void:
			client.screens.close()
			room.case._mark("relay_on")
			_at_spot(thing[1], 1.8)
			await _wait(0.4)
			client._on_ui(&"interact"))
	await _scene("evidence", 0.8, func() -> void:
		client.screens.close()
		room.case._mark("relay_on")
		for id: String in room.case.data.facts:
			room.case._grant(0, id)
		await _wait(0.3)
		client.screens.close()
		client._on_ui(&"notebook"))
	await _scene("board", 0.8, func() -> void:
		client.screens.close()
		_at_spot("board", 1.8)
		await _wait(0.5)
		client._on_ui(&"interact"))
	await _scene("vote", 0.8, func() -> void:
		client.screens.close()
		room.case.party_size = 3
		client.me = 1  # look at it as somebody else
		room.case.propose(0, room.case.data.resolution.culprit, room.case.data.resolution.motive, room.case.facts.keys()))
	client.me = 0
	await _scene("night", 2.0, func() -> void:
		room.case.party_size = 1
		room.case._count()
		await _wait(0.3)
		client.screens.close()
		client.sky.change("night", true)
		_put("relay", Vector3(6, 0, 16), 0.1))
	await _scene("pass", 1.0, func() -> void:
		client.sky.change("storm", true)
		_put("pass", Vector3(-10, 0, 14), -0.9)
		room.case._mark("winch")
		room.case.hold_left = 41.0)
	await _scene("hold", 1.6, func() -> void:
		client.sky.change("whiteout", true)
		_put("pass", Vector3(-6, 0, 12), 0.2)
		client.screens.close()
		_friends(3)
		room.case._mark("winch")
		room.case.hold_left = 33.0
		await _wait(0.5)
		for i in 5:
			var h: Hostile = room.hostiles[i]
			h.global_position = room._ground(seat.motor.pos + Vector3(-7 + i * 3.6, 6, -9 - (i % 2) * 4))
			h.home = h.global_position
			h.wake()
		_hold(Vector2.ZERO, Config.B_AIM))
	await _scene("ending", 1.2, func() -> void:
		room.case.hold_left = 0.0
		room.case._mark("gate_open")
		room._finish())
	await _scene("down", 0.8, func() -> void:
		client.screens.close()
		room._hurt(seat, 100))
	print("done")
	quit()


## --only=five [--touch] [--tablet] [--danish] [--left] stages the same five seats from joining to the last page.
func _five() -> void:
	if Args.parse().has("left"):
		Prefs.choose("left_handed", true)
	if Args.parse().has("danish"):
		Prefs.choose("language", "da")
		room.company.act(seat, "lang", "da")
	var screen := root.get_visible_rect().size
	var safe := Vector4.ZERO
	if client.input.touch_mode:
		safe = Vector4(62, 0, 62, 21) * (screen.y / 440.0) if screen.aspect() > 1.6 else Vector4(0, 24, 0, 20) * (screen.y / 1032.0)
	for layer in [client.hud, client.touch, client.map, client.chatter, client.screens]:
		layer.inset = safe
	print("layout ", root.size, " logical ", screen, " safe ", safe)
	var code := RoomCode.make("192.168.1.23", 1305)
	client._release_for_ui()
	client.screens.title(seat.name, code, client.ERRORS.unreachable, Kit.PEOPLE.size() - 1)
	await _keep("five_join", 0.6)
	if client.input.touch_mode:
		client.screens.find_children("*", "LineEdit", true, false).back().grab_focus()
		await _keep("five_keys", 0.5)
	for i in range(1, 5):
		room.join(["", "Margrethe", "Bjørn", "Silje", "Alexander Otto"][i], "", i)
	await _wait(0.5)
	client.hosting = true
	client.net.room = code
	room.company.lobby = true
	for i in range(1, 4):
		room.seats[i].ready = true
	room.company.tell_lobby()
	await _keep("five_lobby", 1.4)
	client.screens.menu(code, true, true)
	await _keep("five_controls", 0.5)
	client.screens._root.get_child(-1).show_page("Help")
	await _keep("five_code", 0.5)
	client.screens.close()
	room.company.act(room.seats[4], "ready", "1")
	room.company.act(seat, "begin", "")
	await _keep("five_opening", 3.6)
	client.opening.cancel()
	client.opening.finished.emit()
	for i in range(1, 5):
		room.seats[i].watching_until = 0
	await _wait(1.3)
	_put("lake", Vector3(66, 0, 34), 1.2)
	for i in range(1, 5):
		var p := seat.motor.pos + Vector3((i - 2.5) * 2.1, 5, -8 - i).rotated(Vector3.UP, 1.2)
		room.seats[i].motor.pos = room._ground(p)
	client.hud.remind()
	await _keep("five_party", 1.1)
	room._hurt(room.seats[4], 500)
	await _keep("five_help", 0.6)
	if client.input.touch_mode:
		for b: Array in TouchPad.BUTTONS:
			if b[0] == &"tools":
				client.touch._begin(8, client.touch.centre(b))
		await _keep("five_ping", 0.6)
		client.touch.release_all()
	for key: String in ["refuge", "cabin", "hamlet", "woods", "lake"]:
		client.map.see(client.world.landmarks[key], true)
		client.map.found[key] = true
	client._on_ui(&"map")
	await _keep("five_map", 0.6)
	client.screens.close()
	room.seats[4].motor.pos = seat.motor.pos + Vector3(1.0, 0, -1.5).rotated(Vector3.UP, 1.2)
	await _keep("five_revive", 0.8)
	room.case.stage = room.case.data.stages.find_custom(func(stage: Dictionary) -> bool: return stage.id == "leave")
	room.case.outcome = "solved"
	room._finish()
	await _keep("five_ending", 0.6)


## The interface with other people in it. They are seats without a socket.
func _interface() -> void:
	await _scene("party", 1.0, func() -> void:
		client.screens.close()
		_friends(3)
		_put("lake", Vector3(66, 0, 34), 1.2)
		await _wait(0.4)
		client._on_objective({"stage": "find_aksel", "text": room.case.data.stages[0].objective, "marker": "cabin", "weather": "clear", "open": [], "relay": false, "consoles": {"channel": 1, "bearing": 1}, "outcome": "", "hold": 0})
		client._on_said(1, -1, "Tracks here. Fresh ones.")
		client._on_said(2, 0, "Don't tell Kira, but I think we're being followed.")
		room.seats[2].hp = 30
		room.company.act(room.seats[1], "mark", "danger")
		seat.hp = 62
		seat.motor.breath = 48.0
		_hold(Vector2.ZERO, Config.B_AIM))
	await _scene("map", 0.8, func() -> void:
		for key: String in ["refuge", "cabin", "hamlet", "woods"]:
			client.map.see(client.world.landmarks[key], true)
			client.map.found[key] = true
		client._on_ui(&"map"))
	await _scene("chat", 0.6, func() -> void:
		client.screens.close()
		client._on_ui(&"chat"))
	for page: String in ["Graphics", "Audio", "Accessibility", "Help"]:
		await _scene("menu_" + page.to_lower(), 0.4, func() -> void:
			client.chatter.close()
			client.screens.close()
			client._on_ui(&"menu")
			client.screens._root.get_child(-1).show_page(page))
	await _scene("lobby", 2.5, func() -> void:
		client.screens.close()
		_friends(3)
		room.company.lobby = true
		room.seats[1].ready = true
		client.hosting = true
		client.sky.change("dusk", true)
		client.net.room = "K7Q2-M9XD"
		room.company.tell_lobby())
	room.company.lobby = false
	room.company.tell_lobby()
	client.sky.change("clear", true)
	for i in range(1, 4):
		if room.seats[i] != null:
			room.seats[i].connected = false
			room.seats[i].held_until = 0


func _friends(n: int) -> void:
	for i in range(1, n + 1):
		if room.seats[i] == null:
			var s: Room.Seat = room.join(["", "Aren", "Lyra", "Miro"][i], "", i).seat
			s.motor.pos = room._ground(seat.motor.pos + Vector3(4.0 + i * 5.0, 6.0, -6.0 - i * 4.0))
			s.yaw = 1.0 * i


func _become(who: String) -> void:
	for i in Kit.PEOPLE.size():
		if Kit.PEOPLE[i].name == who:
			seat.look = i
			seat.weapon = Weapon.WeaponState.of(i)
			seat.motor.who = i
			room.events.append(["gone", 0])
			room.events.append(["join", 0, who, Kit.PEOPLE[i].model])


## Puts a Still One in front of the player and tells it what to do.
func _foe(kind: String, ahead: float, aside := 0.0) -> Hostile:
	for h in room.hostiles:
		if h.kind == kind and h.state != Hostile.State.DOWN and h.get_meta(&"used", -1) != Engine.get_process_frames():
			h.set_meta(&"used", Engine.get_process_frames())
			var side := Vector3(cos(client.input.yaw), 0, -sin(client.input.yaw))
			h.global_position = room._ground(seat.motor.pos + Vector3.FORWARD.rotated(Vector3.UP, client.input.yaw) * ahead + side * aside + Vector3.UP * 4.0)
			h.home = h.global_position
			h.yaw = client.input.yaw
			h.awake = true
			h.target_id = 0
			h.hp = h.full
			h._called = true
			h._enter(Hostile.State.AWAKE)
			return h
	return null


## A lantern by the lodge, one in the hamlet, one from across the ice, and the fire at a camp from a few steps away and from across the snow. --light=clear for the day,
## --fear for the pursuer beside it.
func _hearths() -> void:
	var fire: Node3D = client.world.wilds_root.get_node("firepit")
	var gate: Transform3D = client.world.root.get_node("pass_gate").transform
	for one: Array in [["lodge", Vector3(-9.6, 15.2, 124.9), Vector3(4.5, 0.9, 4.5)], ["hamlet", Vector3(90.4, 9.2, 111.6), Vector3(-5.5, 1.0, 3.5)],
			["far", Vector3(88.2, 3.0, -14.5), Vector3(-40, 1.5, 38)], ["gate", gate * Vector3(4.6, 11.5, 0), gate.basis * Vector3(4, 1, 9)], ["fire", fire.position + Vector3.UP * 0.5, fire.basis * Vector3(-2.2, 1.3, 4.8)], ["fire_far", fire.position + Vector3.UP * 1.5, fire.basis * Vector3(8, 5, 34)]]:
		await _scene("hearth_" + one[0], 2.2, func() -> void:
			client.sky.change(Args.parse().get("light", "night"), true)
			_place(one[1] + one[2] * 1.6, 0.0)
			var lens := Camera3D.new()
			lens.fov = 45.0
			client.add_child(lens)
			lens.global_position = one[1] + one[2]
			var ground := room._ground(lens.global_position + Vector3.UP * 20.0)
			if ground != Vector3.INF:
				lens.global_position.y = maxf(lens.global_position.y, ground.y + 1.4)
			lens.look_at(one[1])
			lens.make_current()
			create_timer(1.6).timeout.connect(lens.make_current)  # the game takes the picture back when somebody is moved this far
			create_timer(2.6).timeout.connect(lens.queue_free)
			if Args.parse().has("fear"):
				client.stalker.set_process(false)
				client.set_process(false)
				client.sky.fear = 1.0
				client.sky.fear_at = one[1]
			for layer in client.find_children("*", "CanvasLayer", true, false):
				layer.visible = false)


## What a player sees from where players stand, with nothing drawn over it: the pictures to hold against docs/concept.
## [name, who, where they stand, what they look at]
const VISTAS := [
	["shelter", "Kira", Vector3(-1.6, 14, 122), Vector3(18, 20, -60)],
	["shore", "Silva", Vector3(58, 1, 52), Vector3(-54, 34, -140)],
	["ice", "Kira", Vector3(30, 0.3, 30), Vector3(-54, 26, -140)],
	["ice_night", "Silva", Vector3(30, 0.3, 30), Vector3(-10, 34, -140), "night"],
	["shore_night", "Kira", Vector3(40, 1, 62), Vector3(94, 8, -10), "night"],
	["village", "Silva", Vector3(98, 4, 112), Vector3(134, 8, 80), "dusk"],
	["trestle", "Silva", Vector3(-134, 22, -34), Vector3(-97, 26, -88)],
	["forest", "Eli", Vector3(-112, 9, 78), Vector3(-116, 10, 30)],
	["gold", "Eli", Vector3(-108, 9, 86), Vector3(-178, 38, 48.5)],
	["cliffs", "Boden", Vector3(34, 1, -78), Vector3(40, 24, -122)],
	["relay", "Kira", Vector3(-24, 30.2, -104), Vector3(-54, 46, -142)],
	["sanctuary", "Eli", Vector3(-98.5, 30.6, -102.5), Vector3(-123, 33, -112.5)],
	["hamlet", "Silva", Vector3(108, 4, 104), Vector3(134, 6, 80)],
	["dome", "Freya", Vector3(84, 45, -116), Vector3(72, 50, -147)],
]


func _vistas() -> void:
	for v: Array in VISTAS:
		await _scene("vista_" + v[0], 0.9, func() -> void:
			_become(v[1])
			client.sky.change(v[4] if v.size() > 4 else "clear", true)
			seat.lamp = 1 if v.size() > 4 else 0
			_place(v[2], 0.0)
			var to: Vector3 = v[3] - seat.motor.pos
			client.input.yaw = atan2(-to.x, -to.z)
			seat.motor.facing = client.input.yaw + PI
			client.input.pitch = clampf(atan2(to.y - 1.7, Vector2(to.x, to.z).length()), -0.3, 0.25)
			client.rig.snap()
			for layer in client.find_children("*", "CanvasLayer", true, false):
				layer.visible = false)
	# The company itself, from the front, close enough to judge the modelling; and one of them from where the player looks.
	for close: bool in [true, false]:
		await _scene("vista_people" if close else "vista_villagers", 0.9, func() -> void:
			_become("Kira")
			client.sky.change("clear", true)
			_place(Vector3(66, 1, 40), 0.0)
			var row := ["scout", "tracker", "courier", "freya", "ranger"] if close else ["mira", "ivar", "soren", "runa"]
			var sun: Vector3 = (client.find_children("*", "DirectionalLight3D", true, false)[0] as Node3D).global_basis.z
			var front := Vector3(sun.x, 0, sun.z).normalized().rotated(Vector3.UP, -0.75)  # three quarters into the light
			var spot := room._ground(Vector3(98, 12, 106))
			_place(spot - front * 60.0 + Vector3.UP * 12.0, 0.0)
			var mid := (row.size() - 1) * 0.5
			for k in row.size():
				var other := Avatar.create(row[k], true)
				client.add_child(other)
				var side := front.cross(Vector3.UP)
				other.position = room._ground(spot + side * (k - mid) * 1.02 + front * (0.25 if absf(k - mid) < 1.0 else 0.0) + Vector3.UP * 3.0)
				other.rotation.y = atan2(front.x, front.z) + (mid - k) * 0.16
				create_timer(1.6).timeout.connect(other.queue_free)
			var lens := Camera3D.new()
			lens.fov = 27.0
			client.add_child(lens)
			lens.global_position = spot + front * (5.6 if row.size() < 5 else 6.4) + Vector3.UP * 1.25
			lens.look_at(spot + Vector3.UP * 0.98)
			lens.make_current()
			create_timer(1.6).timeout.connect(lens.queue_free)
			for layer in client.find_children("*", "CanvasLayer", true, false):
				layer.visible = false)
	# Two of the animals close by, one walking and one running past, as the light in the valley shows them. --beasts=wolf,fox --light=night
	await _scene("vista_beasts", 0.62, func() -> void:
		_become("Kira")
		client.sky.change(Args.parse().get("light", "clear"), true)
		var sun: Vector3 = (client.find_children("*", "DirectionalLight3D", true, false)[0] as Node3D).global_basis.z
		var front := Vector3(sun.x, 0, sun.z).normalized().rotated(Vector3.UP, -0.75)
		var spot := room._ground(Vector3(98, 12, 106))
		_place(spot - front * 60.0 + Vector3.UP * 12.0, 0.0)
		var names := String(Args.parse().get("beasts", "wolf,fox")).split(",")
		var across := front.cross(Vector3.UP)
		for k in names.size():
			client.creatures._add_animal(9000 + k, names[k])
			var a: Dictionary = client.creatures.animals[9000 + k]
			client.creatures.animals.erase(9000 + k)
			a.node.visible = true
			a.node.position = room._ground(spot + across * (k - (names.size() - 1) * 0.5) * 1.9 + front * (0.6 if k % 2 else 0.0) + Vector3.UP * 3.0)
			a.node.rotation.y = atan2(front.x, front.z) + [0.95, -0.75, 0.6, -0.5][k % 4]
			client.creatures._play(a, "walk" if k % 2 == 0 else "run", 1.0)
			create_timer(1.6).timeout.connect(a.node.queue_free)
		var lens := Camera3D.new()
		lens.fov = 25.0
		client.add_child(lens)
		lens.global_position = spot + front * 6.0 + Vector3.UP * 0.95
		lens.look_at(spot + Vector3.UP * 0.45)
		lens.make_current()
		create_timer(1.6).timeout.connect(lens.queue_free)
		for layer in client.find_children("*", "CanvasLayer", true, false):
			layer.visible = false)
	# How the four move: one row a person, a frame every STEP ticks. Start Godot with --fixed-fps 60, or the photographs steal time from the stride.
	for gait: Array in [["walk", 2.8, 5], ["run", 4.7, 4], ["sprint", 6.5, 4]]:
		if _wants("stride_" + gait[0]):
			await _strides(gait[0], gait[1], gait[2])
	if _wants("holster"):
		await _holsters()
	if _wants("foes"):
		await _foes()
	for kind: String in Beasts.TABLE:
		if _wants("kin_" + kind):
			await _kin(kind)
	if _wants("faces"):
		await _faces()
	if _wants("still"):
		await _still(String(Args.parse().get("glb", "")), float(Args.parse().get("tall", "1.68")), float(Args.parse().get("turn", "0")))
	if _wants("hunter"):
		await _hunter()
	if _wants("blind"):
		await _blind()
	if _wants("giants"):
		await _giants()
	if _wants("tame"):
		await _tame()
	# Marks to the lower right and lower left, where the thumbs are.
	await _scene("pings", 0.4, func() -> void:
		_place(room._ground(room.world.landmarks["lake"] + Vector3(34, 8, 26)), 0.6)
		for side: float in [-1.0, 1.0]:
			var to := Vector3(side * 5.0, 0, -4.0).rotated(Vector3.UP, 0.6)
			client.hud.pings.append({"who": -1, "at": seat.motor.pos + to, "kind": &"danger" if side > 0 else &"look", "name": "Freya", "left": 9.0}))
	if _wants("freya"):
		await _freya()
	if _wants("heads"):
		await _heads()
	if _wants("bodies"):
		await _bodies()
	# Walk on, then look back at what was left in the snow.
	for hurt: bool in [false, true]:
		await _scene("vista_trail_" + ("red" if hurt else "clean"), 0.5, func() -> void:
			_become("Silva")
			client.sky.change("dusk" if hurt else "clear", true)
			seat.lamp = 1 if hurt else 0
			_place(Vector3(100, 4, 104), 0.0)
			client.input.yaw = -0.6
			for k in 9:
				seat.hp = 22 if hurt else 100
				seat.hurt_at = room.tick
				_hold(Vector2(0, -1), 0)
				await _wait(0.35)
			client.input.release_all()
			client.input.yaw += PI
			client.input.pitch = -0.30
			for layer in client.find_children("*", "CanvasLayer", true, false):
				layer.visible = false)
	for layer in client.find_children("*", "CanvasLayer", true, false):
		layer.visible = true


## The same places under every sky the story can bring.
## How far the land goes, from the ground and from the air: --only=far_spawn,far_high,far_high_dusk,far_down,far_east,far_south
func _far_country() -> void:
	for v: Array in [["spawn", Vector3(-1.6, 14, 122), 0.0, 0.10, "clear"], ["high", Vector3(20, 150, 130), 0.25, -0.05, "clear"], ["high_dusk", Vector3(20, 150, 130), 0.25, -0.05, "dusk"],
		["down", Vector3(20, 190, 130), 0.25, -0.35, "clear"], ["east", Vector3(20, 110, 60), -1.2, 0.0, "clear"], ["south", Vector3(20, 110, 0), 3.0, 0.0, "clear"], ["lake", Vector3(58, 1, 52), 0.0, 0.16, "clear"],
		["night", Vector3(20, 110, 130), 0.25, 0.05, "night"], ["storm", Vector3(20, 110, 130), 0.25, 0.05, "storm"], ["whiteout", Vector3(20, 110, 130), 0.25, 0.05, "whiteout"]]:
		await _scene("far_" + v[0], 0.7, func() -> void:
			client.sky.change(v[4], true)
			_place(v[1], v[2])
			client.input.pitch = v[3]
			if v[1].y > 50.0:
				seat.motor.flying = true
				seat.motor.vel = Vector3(0, 0, -12).rotated(Vector3.UP, v[2])
			for layer in client.find_children("*", "CanvasLayer", true, false):
				layer.visible = false)


func _moods() -> void:
	for mood: String in Atmosphere.MOODS:
		for view: Array in [["shore", "lake", Vector3(78, 0, 40), 0.6], ["wood", "lake", Vector3(-150, 0, 120), 2.4], ["high", "lake", Vector3(40, 46, 60), 0.5], ["sun", "hamlet", Vector3(20, 0, 20), 1.08]]:
			await _scene("mood_%s_%s" % [mood, view[0]], 0.6, func() -> void:
				_put(view[1], view[2], view[3])
				client.sky.change(mood, true)
				seat.lamp = 1 if mood in ["dusk", "night", "storm"] else 2
				if view[0] == "high":
					seat.motor.flying = true
					seat.motor.vel = Vector3(0, 0, -12).rotated(Vector3.UP, view[3]))
	for mood: String in ["clear", "night"]:
		await _scene("up_" + mood, 0.8, func() -> void:
			client.sky.change(mood, true)
			seat.lamp = 0 if mood == "clear" else 1
			_put("lake", Vector3(60, 0, -40), 1.08)
			client.input.pitch = 0.22)
	for k in 3:
		await _scene("squall_%d" % k, 0.5, func() -> void:
			client.sky.change("clear", true)
			seat.lamp = 0
			_put("lake", Vector3(78, 0, 40), 0.6)
			var ahead := Vector3.FORWARD.rotated(Vector3.UP, 0.6)
			var here := Vector2(seat.motor.pos.x, seat.motor.pos.z).dot(-Vector2(ahead.x, ahead.z))
			client.sky.squall(-Vector2(ahead.x, ahead.z), (here - [260.0, 70.0, -90.0][k] - Atmosphere.SQUALL_START) / Atmosphere.SQUALL_SPEED))


func _fights() -> void:
	var stand := func(who: String, yaw := 0.6) -> void:
		_become(who)
		_put("lake", Vector3(78, 0, 40), yaw)
		seat.motor.who = seat.look
		await _wait(0.35)
	await _scene("bow", 0.95, func() -> void:
		await stand.call("Kira")
		_foe("sentinel", 9.0)
		_hold(Vector2.ZERO, Config.B_AIM | Config.B_FIRE))
	await _scene("arrow", 0.12, func() -> void:
		await stand.call("Kira")
		_foe("warden", 16.0, -2.0)
		client.input.pitch = 0.03
		_hold(Vector2.ZERO, Config.B_AIM | Config.B_FIRE)
		await _wait(0.8)
		_hold(Vector2.ZERO, Config.B_AIM))
	await _scene("frostline", 0.16, func() -> void:
		await stand.call("Kira")
		_foe("sentinel", 3.5, 0.6)
		_hold(Vector2(0, -1), 0)
		client.input.press(Config.B_SPELL_A))
	await _scene("orb", 0.42, func() -> void:
		await stand.call("Eli")
		_foe("sentinel", 9.0)
		_foe("warden", 11.0, 2.0)
		_hold(Vector2.ZERO, Config.B_AIM | Config.B_FIRE)
		await _wait(1.1)
		_hold(Vector2.ZERO, Config.B_AIM))
	await _scene("lens", 1.0, func() -> void:
		await stand.call("Eli")
		_foe("sentinel", 9.0, 2.0)
		client.input.press(Config.B_SPELL_A))
	await _scene("double", 0.9, func() -> void:
		await stand.call("Eli")
		client.input.press(Config.B_SPELL_B))
	await _scene("axe", 0.24, func() -> void:
		await stand.call("Boden")
		_foe("sentinel", 1.8)
		_hold(Vector2.ZERO, Config.B_FIRE))
	await _scene("shield", 1.0, func() -> void:
		await stand.call("Boden")
		_foe("sentinel", 1.9)
		_hold(Vector2.ZERO, Config.B_AIM))
	await _scene("thunder", 0.25, func() -> void:
		await stand.call("Boden")
		for k in 3:
			_foe("sentinel", 3.0, k * 2.0 - 2.0)
		client.input.press(Config.B_SPELL_B))
	await _scene("breaking", 0.3, func() -> void:
		await stand.call("Silva")
		var h := _foe("sentinel", 6.0)
		await _wait(0.3)
		room.arms.strike(h, 0, 999, true, Vector3(-3, 1, -4), 100.0, h.global_position + Vector3.UP * 1.4))
	await _scene("broken", 3.5, func() -> void:
		await stand.call("Silva")
		var h := _foe("sentinel", 5.0)
		await _wait(0.3)
		room.arms.strike(h, 0, 999, true, Vector3(-2, 1, -2), 100.0, h.global_position + Vector3.UP * 1.4))
	for part: Array in [["cut", "sentinel", Hostile.State.WINDUP, Hostile.WINDUP_TIME, 2.2], ["leap", "sentinel", Hostile.State.CROUCH, Hostile.CROUCH_TIME, 5.5], ["fan", "warden", Hostile.State.FAN, Hostile.FAN_TIME, 8.0],
			["slam", "warden", Hostile.State.SLAM, Hostile.SLAM_TIME, 5.0], ["floored", "sentinel", Hostile.State.FLOORED, Hostile.FLOORED_TIME, 4.0], ["wake", "sentinel", Hostile.State.WAKE, Hostile.WAKE_TIME, 4.0],
			["chase", "sentinel", Hostile.State.AWAKE, 0.0, 14.0]]:
		for k in 4:
			await _scene("foe_%s_%d" % [part[0], k], 0.0, func() -> void:
				for h in room.hostiles:
					h.global_position = h.home + Vector3(0, 0, 0) if h.home.distance_to(seat.motor.pos) > 40.0 else Vector3(-150, 60, -150)
				await stand.call("Kira")
				seat.hp = 90
				var h := _foe(part[1], part[4], 1.2)
				h._enter(part[2], part[3])
				h.awake = part[0] != "wake"
				await _wait(0.12 + maxf(part[3], 0.8) * [0.15, 0.45, 0.75, 1.0][k]))
	await _scene("wolf", 1.7, func() -> void:
		await stand.call("Silva")
		_foe("sentinel", 11.0, 2.0)
		client.input.press(Config.B_SPELL_A))
	await _scene("wave", 0.5, func() -> void:
		await stand.call("Kira")
		var h := _foe("warden", 9.0)
		h._enter(Hostile.State.SLAM, Hostile.SLAM_RELEASE + 0.1))
	await _scene("water", 1.0, func() -> void:
		await stand.call("Kira")
		_place(Vector3(80.5, 0.5, -7), 1.75)
		await _wait(0.6))
	await _scene("wounded", 1.3, func() -> void:
		await stand.call("Kira")
		room._hurt(seat, 40, seat.motor.pos + Vector3(3, 0, 1), Vector3.ZERO)
		room._hurt(seat, 22, seat.motor.pos + Vector3(-3, 0, 1), Vector3.ZERO)
		_hold(Vector2(0, -1), 0))
	await _scene("trail", 3.4, func() -> void:
		await stand.call("Kira")
		_hold(Vector2(0, -1), 0)
		room._hurt(seat, 72, seat.motor.pos + Vector3(3, 0, 1), Vector3.ZERO)
		await _wait(3.0)
		_hold(Vector2.ZERO, 0)
		client.input.yaw += PI
		seat.hurt_at = room.tick + 6000)
	await _scene("barrels", 0.5, func() -> void:
		_become("Boden")
		var body: RigidBody3D = room.loose.bodies[room.loose.bodies.size() - 1]
		_look_at(body.global_position, 3.5, 0.4)
		await _wait(0.4)
		client.input.press(Config.B_SPELL_B))
	for who: String in ["Kira", "Eli", "Boden", "Silva", "Freya"]:
		await _scene("wings_" + who.to_lower(), 1.1, func() -> void:
			await stand.call(who)
			_put("lake", Vector3(40, 34, 60), 0.5)
			seat.motor.who = seat.look
			seat.motor.flying = true
			seat.motor.vel = Vector3(-6, 0, -12)
			client.input.pitch = 0.22
			_hold(Vector2(0, -1), 0))
	await _scene("lost", 1.0, func() -> void:
		_put("lake", Vector3(-58, 40, 18), 2.0)
		client._set_lost(1)
		client._on_event(["mark", 1, "gather", 14.0, 6.0, 60.0]))
	await _scene("wave_of", 1.6, func() -> void:
		await stand.call("Kira")
		var out := 0
		for h in room.hostiles:
			if h.kind == "frostling" and out < 4:
				var ahead := Vector3.FORWARD.rotated(Vector3.UP, seat.yaw)
				h.set_out(room._ground(seat.motor.pos + ahead * (7.0 + out * 1.5) + ahead.cross(Vector3.UP) * (out * 2.4 - 3.0) + Vector3.UP * 4.0), seat.id, seat.motor.pos)
				out += 1
		_foe("warden", 15.0, 2.0)
		await _wait(0.9)
		room.arms.strike(room.hostiles.filter(func(h: Hostile) -> bool: return h.kind == "frostling")[1], seat.id, 14, false, Vector3.ZERO, 0.0, seat.motor.pos)
		room.arms.strike(room.hostiles.filter(func(h: Hostile) -> bool: return h.kind == "warden")[0], seat.id, 24, false, Vector3.ZERO, 0.0, seat.motor.pos))
	await _scene("harm", 0.45, func() -> void:
		_near_enemy("sentinel", 5.0)
		room.hostiles[0].wake()
		room.arms.strike(room.hostiles[0], seat.id, 65, true, Vector3.ZERO, 0.0, room.hostiles[0].global_position + Vector3.UP * 1.6)
		room.arms.strike(room.hostiles[0], seat.id, 16, false, Vector3.ZERO, 0.0, room.hostiles[0].global_position + Vector3.UP * 1.2)
		room._hurt(seat, 28, room.hostiles[0].global_position, Vector3.ZERO, "sentinel"))
	await _scene("flames", 0.8, func() -> void: client._tell_of_flames.call_deferred(); client.hud.flame(7, tr(Hud.FLAMES)))
	await _scene("glide_turn", 1.1, func() -> void:
		await stand.call("Silva")
		_put("lake", Vector3(40, 34, 60), 0.5)
		seat.motor.who = seat.look
		seat.motor.flying = true
		seat.motor.vel = Vector3(-6, 0, -12)
		client.input.pitch = -0.1
		_hold(Vector2(-1, -0.1), 0))


## The ancient wilds. Spirits the layout doesn't place yet are put in by hand.
func _wilds() -> void:
	for on: bool in [false, true]:
		for who: String in ["person", "beast"]:
			await _scene("feet_%s_%s" % [who, "ik" if on else "clip"], 1.2, func() -> void:
				_slope_spot()
				if who == "beast":
					_ride("elk")
				await _wait(0.4)
				for f: Footing in client.find_children("*", "Footing", true, false) + client.find_children("*", "SkeletonModifier3D", true, false).filter(func(n: Node) -> bool: return n is Footing):
					f.weight = 1.0
					f.set_meta("off", not on)
					f._legs = f._legs if on else ([] as Array[Array])
				client.input.pitch = -0.02)
	# Every creature in the valley's own light, posed on the client so none of them has to be waited for.
	for pose: Array in [["elk", "idle", 5.5, 0.9], ["ribbon_fox", "walk", 4.0, 1.2], ["lynx", "prowl", 4.5, 1.1], ["spirit_wolf", "howl", 5.0, 0.8], ["guardian", "stand", 9.0, 0.3],
			["guardian_sleeping", "rubble", 7.0, 0.3], ["branchwalker", "stand", 13.0, 0.4], ["serpent", "breach", 16.0, 1.2], ["manta", "glide", 16.0, 0.6], ["wisp", "drift", 3.0, 0.0], ["owl", "perch", 5.0, 0.5],
			["snow_leopard", "stalk", 3.6, 1.1], ["stoat", "look", 1.7, 0.7], ["snowy_owl", "perch", 2.4, 0.5], ["wolf", "growl", 3.6, 0.9], ["reindeer", "look", 4.6, 1.0], ["raven", "idle", 1.6, 0.8], ["musk_ox", "idle", 4.6, 0.8]]:
		await _scene("beast_" + pose[0], 1.1, func() -> void:
			_put("lake", Vector3(66, 0, 34), 0.8)
			await _wait(0.2)
			var kind: String = pose[0].trim_suffix("_sleeping")
			client.creatures._add_animal(4000, kind)
			var beast: Dictionary = client.creatures.animals[4000]
			var ahead := Vector3.FORWARD.rotated(Vector3.UP, client.input.yaw - 0.12) * float(pose[2])
			var at := room._ground(seat.motor.pos + ahead + Vector3.UP * 6.0)
			beast.rider = 99  # nobody moves it but this
			beast.node.position = at + Vector3.UP * (5.0 if kind == "manta" else (1.2 if kind == "wisp" else 0.0))
			beast.node.rotation.y = client.input.yaw + pose[3]
			beast.node.visible = true
			beast.anim.active = true
			if beast.footing != null:
				beast.footing.active = kind != "guardian"
			beast.anim.play(pose[1]))
	for look in 4:
		await _scene("cast_%d" % look, 1.0, func() -> void:
			_put("lake", Vector3(66, 0, 34), 0.8)
			var other := Avatar.create(Kit.PEOPLE[look].model, true)
			client.add_child(other)
			var ahead := Vector3.FORWARD.rotated(Vector3.UP, client.input.yaw - 0.25) * 2.2
			other.position = room._ground(seat.motor.pos + ahead + Vector3.UP * 3.0)
			other.rotation.y = client.input.yaw + 0.35
			create_timer(1.2).timeout.connect(other.queue_free))
	for k in 3:
		await _scene("wilds_%d" % k, 1.6, func() -> void:
			var a := k * 2.1 + 0.4
			_place(Vector3(sin(a) * 420.0, 150.0, cos(a) * 420.0), a + PI + k * 1.2)
			seat.motor.flying = true
			seat.motor.vel = Vector3.FORWARD.rotated(Vector3.UP, client.input.yaw) * 15.0
			client.input.pitch = -0.22
			_hold(Vector2(0, -1), 0))
	for kind: String in ["camp", "stones", "procession", "arch", "house"]:
		await _scene("site_" + kind, 1.4, func() -> void:
			for s in room.world.wilds.sites:
				if s.kind == kind:
					_look_at(s.pos, 14.0 if kind != "arch" else 24.0, s.yaw + 0.5)
					if kind == "procession":
						_look_at(s.pos, 16.0, s.yaw + 0.9)
					break)
	await _scene("elk_bow", 1.6, func() -> void:
		_put("lake", Vector3(60, 0, 34), 0.0)
		_spirit("elk", 5.5, 0.35).trust[0] = 0.9)
	await _scene("elk_ride", 1.4, func() -> void:
		_put("lake", Vector3(60, 0, 34), 0.3)
		_ride("elk")
		_hold(Vector2(0, -1), Config.B_SPRINT))
	await _scene("elk_stand", 1.0, func() -> void:
		_put("hamlet", Vector3(-6, 0, 10), 0.8)
		_ride("elk")
		await _wait(0.3)
		client.input.yaw = 2.6)
	await _scene("owl_perch", 1.2, func() -> void:
		_put("lake", Vector3(66, 0, 20), 0.6)
		_spirit("owl", 7.0, 0.0).awake = true)
	await _scene("owl_fly", 2.2, func() -> void:
		_put("lake", Vector3(40, 40, 70), 0.4)
		_ride("owl")
		seat.motor.flying = true
		seat.motor.vel = Vector3(-6, 0, -16)
		client.input.pitch = -0.16
		_hold(Vector2(0, -1), 0))
	await _scene("owl_side", 1.4, func() -> void:
		_put("lake", Vector3(20, 30, 60), 0.4)
		_ride("owl")
		seat.motor.flying = true
		seat.motor.vel = Vector3(-6, 0, -16)
		_hold(Vector2(1, -0.4), Config.B_JUMP))
	await _scene("bloom", 0.9, func() -> void:
		_put("lake", Vector3(70, 0, 30), 0.9)
		await _wait(0.2)
		client.input.press(Config.B_SPELL_A))
	await _scene("veil_in", 1.4, func() -> void:
		_put("lake", Vector3(78, 0, 40), 0.6)
		await _wait(0.2)
		client.input.press(Config.B_SPELL_B))
	await _scene("veil_out", 1.4, func() -> void:
		_put("lake", Vector3(60, 0, 44), 0.6)
		await _wait(0.2)
		room.veils.append({"pos": Vector3.ZERO, "until": 0})
		client.magic.veil(room._ground(seat.motor.pos + Vector3(-8, 4, -12)), 8.0))
	await _scene("thread", 1.4, func() -> void:
		var key: String = room.world.seals.keys()[0] if not room.world.seals.is_empty() else ""
		if key == "":
			return
		var seal: Dictionary = room.world.seals[key]
		_place(seal.pos + Vector3(sin(seal.yaw), 0.3, cos(seal.yaw)).rotated(Vector3.UP, 0.4) * 8.0, 0.0)
		var to: Vector3 = seal.pos - seat.motor.pos
		client.input.yaw = atan2(-to.x, -to.z)
		await _wait(0.3)
		client._on_ui(&"interact"))
	await _scene("echo", 3.6, func() -> void:
		_put("lake", Vector3(66, 0, 34), 0.8)
		var at := seat.motor.pos
		var line := [[at.x - 10.0, at.y, at.z - 14.0], [at.x + 4.0, at.y, at.z - 7.0]]
		client.world.memories["woods"] = line
		client._on_event(["echo", "woods", room.case.data.echoes.woods.actors, room.case.data.echoes.woods.text]))
	await _scene("updraft", 1.0, func() -> void:
		var u: Array = PlayerMotor.updrafts[0]
		_place(u[0] + Vector3(0, 42, 44), 0.0)
		seat.motor.flying = true
		seat.motor.vel = Vector3(0, 0, -9)
		client.input.pitch = -0.2)


func _clear_spirits() -> void:
	room._unseat(seat)
	for a in room.animals.duplicate():
		if a.id >= 3000:
			room.animals.erase(a)
	for id: int in client.creatures.animals.keys():
		if id >= 3000:
			client.creatures.animals[id].node.queue_free()
			client.creatures.animals.erase(id)


func _spirit(kind: String, ahead: float, turn: float) -> Spirit:
	var at := room._ground(seat.motor.pos + Vector3.FORWARD.rotated(Vector3.UP, client.input.yaw) * ahead + Vector3.UP * 4.0)
	if at == Vector3.INF:
		at = seat.motor.pos
	var spirit := Spirit.new(3000 + room.animals.size(), kind, [at.x, at.y, at.z, 0.0, client.input.yaw + turn], room.rng)
	spirit.pos = at
	spirit.home = at
	spirit.yaw = client.input.yaw + turn
	room.animals.append(spirit)
	client.creatures._add_animal(spirit.id, kind)
	return spirit


## Somewhere steep, looked at from the side.
func _slope_spot() -> void:
	var centre: Vector3 = room.world.landmarks.cabin
	for k in 400:
		var at := centre + Vector3.FORWARD.rotated(Vector3.UP, k * 0.7) * (14.0 + k * 0.12)
		var hit := room.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * 40.0, at + Vector3.DOWN * 40.0, Config.LAYER_WORLD))
		if not hit.is_empty() and hit.normal.y < 0.90 and hit.normal.y > 0.82 and not String(hit.collider.name).begins_with("Scatter"):
			var downhill := Vector3(hit.normal.x, 0, hit.normal.z).normalized()
			_place(hit.position, atan2(-downhill.z, downhill.x))
			seat.motor.facing = client.input.yaw + PI * 0.5
			return


func _ride(kind: String) -> void:
	var spirit := _spirit(kind, 1.0, 0.0)
	spirit.awake = true
	spirit.mount_by(0)
	seat.steed = spirit
	seat.motor.mount = Beasts.TABLE[kind].mount
	seat.motor.facing = client.input.yaw + PI
	room.events.append(["ride", 0, spirit.id])


## The serpent's cave, from where one comes in to what the door kept.
func _under() -> void:
	const DOWN := ["cave_door", "cave_enter", "cave_bridge", "cave_bowl", "cave_listens", "cave_open", "cave_flight"]
	if not DOWN.any(_wants):
		return
	_clear_spirits()
	room._open_seal("sanctuary")
	for k in 230:
		await process_frame
	var seal: Dictionary = room.world.seals.sanctuary
	await _scene("cave_door", 1.5, func() -> void:
		_place(seal.pos + Vector3(sin(seal.yaw), 0.3, cos(seal.yaw)) * 5.0, seal.yaw))
	_become("Kira")
	room.vigil.carry(seat, true)
	await _wait(5.0)
	var stand := func(at: Vector3, yaw: float) -> void:
		room.vigil._until = room.tick + 6000
		seat.motor.pos = Grotto.AT + at
		seat.motor.vel = Vector3.ZERO
		seat.motor.facing = yaw + PI
		client.input.yaw = yaw
		client.input.pitch = -0.02
		client.rig.snap()
	await _scene("cave_enter", 0.5, func() -> void: stand.call(Vector3(-4.6, 2.9, 20.4), -0.12))
	await _scene("cave_bridge", 1.0, func() -> void:
		stand.call(Vector3(-9.2, 1.7, -4.2), -0.75)
		client.input.pitch = 0.08)
	await _scene("cave_bowl", 2.0, func() -> void:
		stand.call(Vector3(6.0, 0.8, 5.6), 0.25)
		await _wait(0.4)
		print("kindle: '", room.vigil.act(seat, "bowl_2", "kindle"), "'"))
	await _scene("cave_listens", 2.2, func() -> void:
		stand.call(Vector3(0.0, 1.6, -11.0), 0.15)
		client.input.pitch = 0.22
		room.vigil._until = room.tick)
	await _scene("cave_open", 7.0, func() -> void:
		for i: int in [0, 2]:
			room.vigil.lit.append(i)
			room.events.append(["kindle", 0, i, 3])
		room.vigil.open = true
		room.events.append(["hollow"])
		stand.call(Vector3(-0.9, 4.0, -17.2), -0.12))
	await _scene("cave_flight", 1.2, func() -> void:
		stand.call(Vector3(9.0, 9.0, 14.0), 0.6)
		_hold(Vector2(0, -1), Config.B_WINGS))
	room.vigil.carry(seat, false)
	await _wait(1.0)


func _strides(label: String, pace: float, step: int) -> void:
	const SHOTS := 9
	_become("Kira")
	client.sky.change("clear", true)
	var spot := room._ground(room.world.landmarks["lake"] + Vector3(40, 6, 30))
	_place(spot + Vector3(40, 12, 40), 0.0)
	for layer in client.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	var sun: Vector3 = (client.find_children("*", "DirectionalLight3D", true, false)[0] as Node3D).global_basis.z
	var front := Vector3(sun.x, 0, sun.z).normalized().rotated(Vector3.UP, 0.5)
	var ahead := front.cross(Vector3.UP)
	var lens := Camera3D.new()
	lens.fov = 24.0
	client.add_child(lens)
	lens.make_current()
	var sheet: Image
	var row := 0
	for who: Dictionary in Kit.PEOPLE.slice(0, 4):
		var a := Avatar.create(who.model, true)
		client.add_child(a)
		var walked := -pace * 1.2
		var taken := 0
		var tick := 0
		while taken < SHOTS:
			await process_frame
			walked += pace / 60.0
			tick += 1
			var under := room._ground(spot + ahead * walked + Vector3.UP * 4.0)
			a.position = under if under != Vector3.INF else spot + ahead * walked
			var facts := Avatar.motion(ahead * pace, atan2(ahead.x, ahead.z))
			facts.weapon = who.weapons[0]
			facts.spare = who.weapons[1]
			a.drive(1.0 / 60.0, facts)
			lens.global_position = a.position + front * 6.4 + Vector3.UP * 1.0
			lens.look_at(a.position + Vector3.UP * 0.98)
			if tick > 90 and tick % step == 0:
				await RenderingServer.frame_post_draw
				var shot := root.get_texture().get_image()
				var tall := shot.get_height()
				var cut := Vector2i(int(tall * 0.62), int(tall * 0.92))
				if sheet == null:
					sheet = Image.create(cut.x * SHOTS, cut.y * 4, false, shot.get_format())
				sheet.blit_rect(shot, Rect2i((shot.get_width() - cut.x) / 2, tall - cut.y, cut.x, cut.y), Vector2i(cut.x * taken, cut.y * row))
				taken += 1
		a.queue_free()
		row += 1
	sheet.save_png(out.path_join("play_stride_%s.png" % label))
	lens.queue_free()


## The heads of the four, turned the way the cast sheet has them, and straight on.
func _faces() -> void:
	_become("Kira")
	client.sky.change("clear", true)
	var spot := room._ground(room.world.landmarks["lake"] + Vector3(40, 6, 30))
	_place(spot + Vector3(40, 12, 40), 0.0)
	for layer in client.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	var sun: Vector3 = (client.find_children("*", "DirectionalLight3D", true, false)[0] as Node3D).global_basis.z
	var front := Vector3(sun.x, 0, sun.z).normalized().rotated(Vector3.UP, -0.75)
	var lens := Camera3D.new()
	lens.fov = 12.0
	client.add_child(lens)
	lens.make_current()
	var sheet: Image
	var n := 0
	for who: Dictionary in Kit.PEOPLE.slice(0, 4):
		for turn: float in [0.0, 0.42]:
			var a := Avatar.create(who.model, false)
			client.add_child(a)
			a.position = spot
			for i in 40:
				await process_frame
				a.drive(1.0 / 60.0, Avatar.motion(Vector3.ZERO, atan2(front.x, front.z) + turn))
				var head := (a.skeleton.global_transform * a.skeleton.get_bone_global_pose(a.skeleton.find_bone("head"))).origin
				lens.global_position = head + front * 3.0 + Vector3.UP * 0.12
				lens.look_at(head + Vector3.UP * 0.10)
			await RenderingServer.frame_post_draw
			var taken := root.get_texture().get_image()
			var tall := taken.get_height()
			if sheet == null:
				sheet = Image.create(tall * 4, tall * 2, false, taken.get_format())
			sheet.blit_rect(taken, Rect2i((taken.get_width() - tall) / 2, 0, tall, tall), Vector2i(tall * (n / 2), tall * (n % 2)))
			n += 1
			a.queue_free()
	sheet.save_png(out.path_join("play_faces.png"))
	lens.queue_free()


## The whole of each of the four from the front, the left, the back and the right, as the turnaround sheet has them. Nothing in their hands.
func _bodies() -> void:
	_become("Kira")
	client.sky.change("clear", true)
	var spot := room._ground(room.world.landmarks["lake"] + Vector3(40, 6, 30))
	_place(spot + Vector3(40, 12, 40), 0.0)
	for layer in client.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	var sun: Vector3 = (client.find_children("*", "DirectionalLight3D", true, false)[0] as Node3D).global_basis.z
	var front := Vector3(sun.x, 0, sun.z).normalized().rotated(Vector3.UP, -0.75)
	var lens := Camera3D.new()
	lens.fov = 9.0
	client.add_child(lens)
	lens.make_current()
	var sheet: Image
	var n := 0
	for who: Dictionary in Kit.PEOPLE.slice(0, 4):
		for turn: float in [0.0, -PI / 2, PI, PI / 2]:
			var a := Avatar.create(who.model, false)
			client.add_child(a)
			a.position = spot
			for i in 40:
				await process_frame
				a.drive(1.0 / 60.0, Avatar.motion(Vector3.ZERO, atan2(front.x, front.z) + turn))
				lens.global_position = spot + front * 14.0 + Vector3.UP * 1.0
				lens.look_at(spot + Vector3.UP * 0.98)
			await RenderingServer.frame_post_draw
			var taken := root.get_texture().get_image()
			var tall := taken.get_height()
			var cut := Vector2i(int(tall * 0.62), tall)
			if sheet == null:
				sheet = Image.create(cut.x * 8, cut.y * 2, false, taken.get_format())
			sheet.blit_rect(taken, Rect2i((taken.get_width() - cut.x) / 2, 0, cut.x, cut.y), Vector2i(cut.x * (n % 8), cut.y * (n / 8)))
			n += 1
			a.queue_free()
	sheet.save_png(out.path_join("play_bodies.png"))
	lens.queue_free()


## Whoever hunts, seen from the front, from behind and in the middle of what they do. --foe=warden --clips=idle,strike
func _foes() -> void:
	var args := Args.parse()
	var who := String(args.get("foe", "warden"))
	_become("Kira")
	client.sky.change(String(args.get("sky", "dusk")), true)
	var spot := room._ground(room.world.landmarks["lake"] + Vector3(40, 6, 30))
	_place(spot + Vector3(40, 12, 40), 0.0)
	for layer in client.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	var sun: Vector3 = (client.find_children("*", "DirectionalLight3D", true, false)[0] as Node3D).global_basis.z
	var front := Vector3(sun.x, 0, sun.z).normalized().rotated(Vector3.UP, 0.5)
	var lens := Camera3D.new()
	lens.fov = 24.0
	client.add_child(lens)
	lens.make_current()
	var sheet: Image
	var n := 0
	var shots: Array = [["idle", 0.4, 0.5], ["idle", 0.4, -0.9], ["idle", 0.4, PI + 0.4]]
	for clip: String in String(args.get("clips", "")).split(",", false):
		for at: float in [0.35, 0.7]:
			shots.append([clip, at, 0.7])
	for shot: Array in shots:
		var a := Avatar.create(who, false)
		client.add_child(a)
		a.position = spot
		var length: float = (a.tree.get_node(a.tree.anim_player) as AnimationPlayer).get_animation(shot[0]).length if a.has.has(shot[0]) else 1.0
		for i in maxi(int(length * shot[1] * 60.0), 20):
			await process_frame
			a.pose(1.0 / 60.0, atan2(front.x, front.z) + shot[2], shot[0])
			lens.global_position = spot + front * 8.6 + Vector3.UP * 1.2
			lens.look_at(spot + Vector3.UP * 1.25)
		await RenderingServer.frame_post_draw
		var taken := root.get_texture().get_image()
		var tall := taken.get_height()
		var cut := Vector2i(int(tall * 0.8), tall)
		if sheet == null:
			sheet = Image.create(cut.x * shots.size(), cut.y, false, taken.get_format())
		sheet.blit_rect(taken, Rect2i((taken.get_width() - cut.x) / 2, 0, cut.x, cut.y), Vector2i(cut.x * n, 0))
		n += 1
		a.queue_free()
	sheet.save_png(out.path_join("play_foes.png"))
	lens.queue_free()


## One creature as somebody's friend, seven pictures: getting to know it, at their heel, its rider from the side and from behind at rest and at speed, and as they see it themselves.
## A fighter gets one more of a Still One it goes for.
func _kin(kind: String) -> void:
	_become("Eli")
	client.sky.change("clear", true)
	var row: Dictionary = Beasts.TABLE[kind]
	var home := Vector3(66, 0, 20)
	var lens := Camera3D.new()
	lens.fov = 32.0
	client.add_child(lens)
	var shots: Array[Image] = []
	var take := func(turn: float, far: float, up: float) -> void:
		for i in 3:
			var face: float = seat.motor.facing if seat.motor.mount != 0 else client.input.yaw + PI
			var from := Vector3(sin(face + turn), 0, cos(face + turn))
			lens.make_current()
			lens.global_position = client.player.view_position + from * far + Vector3.UP * (up + 0.6)
			lens.look_at(client.player.view_position + Vector3.UP * up)
			await process_frame
		await RenderingServer.frame_post_draw
		shots.append(root.get_texture().get_image())
	_put("lake", home, 0.3)
	_clear_spirits()
	room.friends.reset()
	var a: Animal
	if Spirit.KINDS.has(kind):
		a = _spirit(kind, 3.0, 1.0)
		(a as Spirit).awake = true
	else:
		a = Animal.new(3500, kind, [0.0, 0.0, 0.0, 0.0, 0.0], room.rng)
		a.pos = room._ground(seat.motor.pos + Vector3(2.5, 4.0, 0))
		room.animals.append(a)
		client.creatures._add_animal(a.id, kind)
	a.trust[0] = Beasts.needs(kind, seat.look) * 0.7
	seat.motor.pos = room._ground(a.pos + Vector3(sin(client.input.yaw), 1.0, cos(client.input.yaw)) * 5.0) + Vector3.UP * 0.05
	for i in 90:
		a.pos = a.home if a is Spirit else a.pos
		await physics_frame
	client.rig.camera.make_current()
	await RenderingServer.frame_post_draw
	shots.append(root.get_texture().get_image())
	a.trust[0] = 1.0
	seat.motor.pos = a.pos + Vector3(2.0, 0.05, 0)
	print(kind, " ride: ", room._act(seat, str(a.id), "ride", ""))
	var big := 1.0 + float(row.get("up", 0.4)) * 0.5
	if row.has("once"):
		_hold(Vector2.ZERO, Config.B_SLIDE)
		await _wait(0.2)
	_hold(Vector2(0, -1), 0)
	await _wait(2.5)
	await take.call(0.7, 9.0 * big, 0.9 * big)
	client.input.bot = null
	client.input.release_all()
	if row.has("fights"):
		await _wait(1.0)
		var foe := _foe("sentinel", 7.0)
		for i in 400:
			await physics_frame
			seat.hp = 100
			if a.state in [Animal.State.BITE, Animal.State.LEAP, Animal.State.SLAM] and foe.hp < foe.full:
				break
		await _wait(0.12)
		await take.call(0.9, 11.0 * big, 0.9 * big)
		room.friends._undraw(room.friends.bonds[0], true)
		foe.global_position += Vector3(0, -300, 0)
		foe.active = false
	if row.mount > 0:
		await _wait(1.5)
		if a.friend == 0:
			seat.motor.pos = a.pos + Vector3(1.2, 0.05, 0)
			print(kind, " again: ", room._act(seat, str(a.id), "ride", ""))
		await _wait(0.8)
		await take.call(PI / 2, 7.0 * big, 1.0 * big)
		await take.call(PI, 7.0 * big, 1.0 * big)
		if row.ride.has("air"):
			seat.motor.pos += Vector3.UP * 26.0
			seat.motor.flying = true
			seat.motor.vel = Vector3.FORWARD.rotated(Vector3.UP, client.input.yaw) * 14.0
		_hold(Vector2(0, -1), Config.B_SPRINT if not row.ride.has("air") else 0)
		await _wait(1.3)
		await take.call(PI / 2, 7.5 * big, 1.0 * big)
		await take.call(PI, 7.5 * big, 1.0 * big)
		client.rig.camera.make_current()
		await _wait(0.3)
		await RenderingServer.frame_post_draw
		shots.append(root.get_texture().get_image())
	client.input.bot = null
	client.input.release_all()
	lens.queue_free()
	client.rig.camera.make_current()
	for i in shots.size():
		shots[i].save_png(out.path_join("play_kin_%s_%d.png" % [kind, i]))
	seat.motor.mount = 0
	room.friends.let_go(0)


## A model from anywhere on the disk, under the game's own light, before it has bones: whole and face. --glb=PATH --tall=METRES --turn=DEGREES
func _still(path: String, tall_: float, turned: float) -> void:
	_become("Kira")
	client.sky.change(String(Args.parse().get("sky", "clear")), true)
	var spot := room._ground(room.world.landmarks["lake"] + Vector3(40, 6, 30))
	_place(spot + Vector3(40, 12, 40), 0.0)
	for layer in client.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	var sun: Vector3 = (client.find_children("*", "DirectionalLight3D", true, false)[0] as Node3D).global_basis.z
	var front := Vector3(sun.x, 0, sun.z).normalized().rotated(Vector3.UP, -0.75)
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	if document.append_from_file(path, state) != OK:
		print("FAIL no model at ", path)
		return
	var model: Node3D = document.generate_scene(state)
	var stand := Node3D.new()
	client.add_child(stand)
	stand.add_child(model)
	var box := AABB()
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = Avatar.paint(mesh)
		var b := mesh.global_transform * mesh.get_aabb()
		box = b if box.size == Vector3.ZERO else box.merge(b)
	var k := tall_ / box.size.y
	model.scale *= k
	model.position -= Vector3(box.get_center().x, box.position.y, box.get_center().z) * k
	stand.global_position = spot
	var lens := Camera3D.new()
	client.add_child(lens)
	lens.make_current()
	var sheet: Image
	var n := 0
	for close: bool in [false, true]:
		for turn: float in [0.0, 0.55, PI / 2, PI]:
			stand.rotation.y = atan2(front.x, front.z) + turn + deg_to_rad(turned)
			lens.fov = 5.2 if close else 11.0
			var at := spot + Vector3.UP * (tall_ * (0.86 if close else 0.5))
			lens.global_position = at + front * (6.0 if close else 11.0) + Vector3.UP * 0.1
			lens.look_at(at)
			for i in 6:
				await process_frame
			await RenderingServer.frame_post_draw
			var taken := root.get_texture().get_image()
			var tall := taken.get_height()
			if sheet == null:
				sheet = Image.create(tall * 4, tall * 2, false, taken.get_format())
			sheet.blit_rect(taken, Rect2i((taken.get_width() - tall) / 2, 0, tall, tall), Vector2i(tall * (n % 4), tall * (n / 4)))
			n += 1
	sheet.save_png(out.path_join("play_still.png"))
	stand.queue_free()
	lens.queue_free()


## What hunts the party: far off, its false lantern, coming; and the ring of ice from outside and from inside.
func _hunter() -> void:
	_become("Kira")
	client.sky.change("dusk", true)
	for h in room.hostiles:
		h.global_position += Vector3(0, 0, 900)
	var friend: Room.Seat = room.join("Boden", "", 2).seat
	var c := room.caller
	friend.motor.pos = room._ground(Vector3(-60, 40, 70))
	_place(room._ground(room.world.landmarks["lake"] + Vector3(34, 8, 26)), 0.6)
	c.prey = seat.id
	c.state = Caller.WATCHING
	c._until = room.tick + 100000
	c._stand(seat, 24.0)
	_toward(c.pos, 0.02)
	await _keep("hunter_far", 3.0)
	c._until = room.tick
	await _wait(0.3)
	_toward(c.light, 0.0)
	await _keep("hunter_light", 1.8)
	var lamp := c.light
	var home := seat.motor.pos
	for far: float in [13.0, 6.4]:
		_place(room._ground(lamp + (home - lamp).normalized() * far + Vector3.UP * 4.0), 0.0)
		_toward(lamp, 0.0)
		await _keep("hunter_double_%d" % int(far), 1.2 if far > 10.0 else 5.0)
	_place(home, 0.0)
	c._stand(seat, 11.0)
	c._unlight(seat)
	c.state = Caller.COMING
	c._until = room.tick + Caller.WARNS + Caller.COMES
	room.events.append(["comes", seat.id, c.pos.x, c.pos.y, c.pos.z])
	_toward(c.pos, 0.0)
	await _keep("hunter_near", 0.9)
	await _keep("hunter_drops", 0.7)
	await _keep("hunter_runs", 0.75)
	c.state = Caller.AWAY
	c._until = room.tick + 100000
	_place(room._ground(room.world.landmarks["lake"] + Vector3(34, 8, 26)), 0.6)
	if not c._shut_in(seat):
		print("nowhere to shut them in")
		return
	var at: Vector3 = c.ring.pos
	client.input.yaw = 0.8
	await _wait(1.8)
	await _keep("ring_inside", 0.8)
	c._free("signs")
	await _wait(1.0)
	c._build(friend, at)
	var stone := Snare.stone_at(at, 0)
	_place(room._ground(stone + (stone - at).normalized() * 3.0 + Vector3.UP * 4.0), 0.0)
	_toward(at, 0.0)
	await _wait(1.6)
	await _keep("ring_outside", 0.8)


## The creatures one can befriend, each by itself on the snow by the cabin.
func _tame() -> void:
	_become("Kira")
	client.sky.change("clear", true)
	for h in room.hostiles:
		h.global_position += Vector3(0, 0, 900)
	for kind: String in ["spirit_wolf", "lynx", "elk", "bear"]:
		_clear_spirits()
		_put("cabin", Vector3(16, 0, 20), 0.5)
		await _wait(0.4)
		if not Spirit.KINDS.has(kind):
			print(kind, " has no manners yet")
			continue
		var one := _spirit(kind, 5.0, PI * 0.72)
		one.awake = true
		one.state = {"spirit_wolf": Spirit.State.HOWL, "lynx": Spirit.State.CROUCH}.get(kind, Spirit.State.IDLE)  # two of them keep out of sight otherwise
		one.timer = 99.0
		for k in 60:
			one.pos = one.home + Vector3.FORWARD.rotated(Vector3.UP, client.input.yaw - 0.7) * 1.2
			one.yaw = client.input.yaw + PI * 0.72
			await process_frame
		client.input.pitch = -0.02
		await _keep("tame_" + kind, 0.2)


## The stone guardian risen on the open snow, walked round, and the manta overhead.
func _giants() -> void:
	_become("Kira")
	client.sky.change("clear", true)
	for h in room.hostiles:
		h.global_position += Vector3(0, 0, 900)
	_place(room._ground(room.world.landmarks["lake"] + Vector3(34, 8, 26)), 0.6)
	await _wait(0.5)
	var stone := _spirit("guardian", 9.0, PI)
	await _keep("giants_rubble", 1.0)
	stone.awake = true
	stone.angry = 600.0
	stone.post = stone.pos
	stone.state = Spirit.State.RISE
	stone.timer = Spirit.RISE_TIME
	await _keep("giants_rises", 1.6)
	await _keep("giants_stands", 3.0)
	client.input.pitch = 0.12
	await _keep("giants_above", 0.6)
	for a in room.animals:
		if a.kind == "manta":
			for i in 3:
				var side: float = [1.1, 2.4, -0.6][i]
				for k in 40:
					seat.motor.pos = a.pos + Vector3(sin(a.yaw + side), -0.25, cos(a.yaw + side)) * 24.0
					seat.motor.vel = Vector3.ZERO
					_toward(a.pos, 0.1)
					await process_frame
				await _shot("giants_manta_%d" % i)
			return


## The blind one: standing among the trees, creeping, with its head before theirs, and coming at a sound.
func _blind() -> void:
	_become("Freya")
	for h in room.hostiles:
		h.global_position += Vector3(0, 0, 900)
	var b := room.blind
	_place(room._ground(room.world.landmarks["lake"] + Vector3(34, 8, 26)), 0.6)
	await _wait(0.5)
	print("seen ", b.come(seat, true))
	_toward(b.pos, 0.02)
	await _keep("blind_stands", 0.6)
	print("comes ", b.come(seat, false))
	_toward(b.pos, 0.0)
	await _keep("blind_far", 1.2)
	b.mark = seat.motor.pos
	b.state = Blind.CREEPS
	b._turn = room.tick + 100000
	for i in 4:
		_toward(b.pos, -0.05)
		await _keep("blind_creeps_%d" % i, 2.0)
	b.pos = room._ground(seat.motor.pos + (b.pos - seat.motor.pos).normalized() * 2.6 + Vector3.UP * 3.0)
	b._listen(30.0)
	b._look(seat.motor.pos)
	_toward(b.pos, 0.0)
	await _keep("blind_listens", 2.2)
	await _keep("blind_listens_on", 1.6)
	print("hp ", seat.hp)
	b.pos = b.pos + (b.pos - seat.motor.pos).normalized() * 16.0
	room.arms._heard(seat.motor.pos, 38.0)
	_toward(b.pos, 0.0)
	await _keep("blind_hears", 0.7)
	await _keep("blind_rushes", 0.95)


func _toward(at: Vector3, up: float) -> void:
	var to := at - seat.motor.pos
	client.input.yaw = atan2(-to.x, -to.z)
	client.input.pitch = up
	client.rig.snap()


func _keep(called: String, after: float) -> void:
	await _wait(after)
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("play_%s.png" % called))
	if Args.parse().has("cost") and called in ["five_party", "five_lobby"]:
		print("fps= whole ", await _count())
		await _cost()
	print(called)


## They all turn their heads at once: to the dish, then to whoever looks.
func _heads() -> void:
	_become("Kira")
	client.sky.change("night", true)
	var near := room.hostiles.filter(func(h: Hostile) -> bool: return h.kind == "sentinel")
	var middle: Vector3 = room.world.landmarks["lake"] + Vector3(30, 4, 22)
	for i in 5:
		near[i].global_position = room._ground(middle + Vector3(i * 3.2 - 6.0, 8, absf(i - 2) * -2.4))
		near[i].yaw = 0.5 * i
		near[i].state = Hostile.State.STILL
		near[i].spec = near[i].spec.merged({"sight": 0.0}, true)
	_place(middle + Vector3(-1, 4, 7.5), 0.0)
	_toward(middle + Vector3(1.5, 0, 0), 0.0)
	await _keep("heads_before", 2.0)
	client.creatures.heed(room.world.landmarks.relay + Vector3.UP * 8.0, 60.0)
	await _keep("heads_relay", 3.6)
	await _keep("heads_you", 7.0)


## The fire that mends and the bell that stops them.
func _freya() -> void:
	_become("Freya")
	client.sky.change("dusk", true)
	_place(room.world.landmarks["lake"] + Vector3(40, 6, 30), 0.0)
	for k in 2:
		seat.motor.breath = PlayerMotor.BREATH_MAX
		seat.motor.cast = 0
		seat.hp = 50
		_hold(Vector2.ZERO, [Config.B_SPELL_A, Config.B_SPELL_B][k])
		await _wait(0.12)
		client.input.release_all()
		await _wait(1.6 if k == 0 else 0.35)
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(out.path_join("play_freya_%d.png" % k))
		await _wait(1.5)


## From behind: what hangs on the catch, how it is drawn, and how it goes back. One row a person.
func _holsters() -> void:
	const AT := [40, 100, 103, 106, 110, 150, 154, 159, 164, 166, 168, 171, 200]
	_become("Kira")
	client.sky.change("clear", true)
	var spot := room._ground(room.world.landmarks["lake"] + Vector3(40, 6, 30))
	_place(spot + Vector3(40, 12, 40), 0.0)
	for layer in client.find_children("*", "CanvasLayer", true, false):
		layer.visible = false
	var sun: Vector3 = (client.find_children("*", "DirectionalLight3D", true, false)[0] as Node3D).global_basis.z
	var front := Vector3(sun.x, 0, sun.z).normalized()
	var lens := Camera3D.new()
	lens.fov = 21.0
	client.add_child(lens)
	lens.make_current()
	var sheet: Image
	var row := 0
	for who: Dictionary in Kit.PEOPLE.slice(0, 4):
		var a := Avatar.create(who.model, true)
		client.add_child(a)
		a.position = spot
		var taken := 0
		for tick in AT[-1] + 1:
			await process_frame
			var facts := Avatar.motion(Vector3.ZERO, atan2(-front.x, -front.z) + 0.55)
			facts.weapon = who.weapons[0]
			facts.spare = who.weapons[1]
			facts.aiming = tick >= 100 and tick < 150
			if tick == 150:
				a._out = 0.0
			a.drive(1.0 / 60.0, facts)
			lens.global_position = spot + front * 6.4 + Vector3.UP * 1.3
			lens.look_at(spot + Vector3.UP * 0.98)
			if tick == AT[taken]:
				await RenderingServer.frame_post_draw
				var shot := root.get_texture().get_image()
				var tall := shot.get_height()
				var cut := Vector2i(int(tall * 0.62), int(tall * 0.92))
				if sheet == null:
					sheet = Image.create(cut.x * AT.size(), cut.y * 4, false, shot.get_format())
				sheet.blit_rect(shot, Rect2i((shot.get_width() - cut.x) / 2, tall - cut.y, cut.x, cut.y), Vector2i(cut.x * taken, cut.y * row))
				taken += 1
		a.queue_free()
		row += 1
	sheet.save_png(out.path_join("play_holster.png"))
	lens.queue_free()


func _wants(label: String) -> bool:
	return only.is_empty() or label in only


func _scene(label: String, settle: float, stage: Callable) -> void:
	if not _wants(label):
		return
	client.input.bot = null
	_clear_spirits()
	await stage.call()
	await _wait(settle)
	await _shot(label)
	client.input.bot = null
	client.input.release_all()


func _until(done: Callable, seconds: float) -> void:
	var left := seconds
	while left > 0.0 and not done.call():
		await process_frame
		left -= root.get_process_delta_time()


func _shot(label: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("play_%s.png" % label))
	print("%s fps=%d draws=%d tris=%d" % [label, Engine.get_frames_per_second(),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
	if Args.parse().has("beds"):  # what one hears there
		var beds := {}
		for bed: String in client.sound._levels:
			if client.sound._levels[bed] > 0.02:
				beds[bed] = snappedf(client.sound._levels[bed], 0.01)
		print("   beds fps= ", beds)
	if Args.parse().has("cost"):
		await _cost()


## Where the triangles go: hides one part at a time and counts what is missing.
func _cost() -> void:
	var bodies := []
	for a: Avatar in client.avatars.values():
		bodies.append_array(a.find_children("*", "MeshInstance3D", true, false))
	var beasts: Array = client.creatures.find_children("*", "MeshInstance3D", true, false)
	var parts := {"shadow of people": bodies, "layer people": bodies.duplicate(), "layer beasts": beasts, "trees near": Array(client.world.near_nodes), "trees far": Array(client.world.far_nodes), "grass": Array(client.world.grass_nodes),
		"shadows": [client.sky.sun]}
	var counted: Array = parts["trees near"] + parts["trees far"] + parts["grass"]
	for node in client.world.root.get_children():
		if node is Node3D and not counted.has(node) and not node is OmniLight3D:
			parts["world " + String(node.name).rstrip("0123456789")] = parts.get("world " + String(node.name).rstrip("0123456789"), []) + [node]
	print("   cost threshold is ", root.mesh_lod_threshold)
	for t: float in [1.0, 2.0, 3.0, 4.0, 6.0]:
		root.mesh_lod_threshold = t
		print("   cost at a mesh threshold of %.0f: " % t, await _count())
		root.get_texture().get_image().save_png(out.path_join("lod_%d.png" % t))
	root.mesh_lod_threshold = 2.0
	for t: float in [1.0, 0.5, 0.25, 0.12, 0.06, 0.03, 1.0]:
		for m: MeshInstance3D in bodies:
			m.lod_bias = t
		print("   cost with people at a bias of %.2f: " % t, await _count())
	var whole := await _count()
	var rows := []
	for node in client.world.root.find_children("*", "GeometryInstance3D", true, false):
		if node.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			parts.get_or_add("shadow of " + String(node.get_parent().name if node is MeshInstance3D else node.name).rstrip("0123456789"), []).append(node)
	for part: String in parts:
		var hidden := []
		for node: Node in parts[part]:
			if node is DirectionalLight3D:
				node.shadow_enabled = false
			elif part.begins_with("layer"):
				node.layers = 0
			elif part.begins_with("shadow of"):
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			elif node is Node3D and node.visible:
				node.visible = false
				hidden.append(node)
		var now := await _count()
		rows.append([whole[0] - now[0], whole[1] - now[1], part])
		for node: Node in parts[part]:
			if part.begins_with("layer"):
				node.layers = 1
			elif part.begins_with("shadow of"):
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		for node: Node3D in hidden:
			node.visible = true
		client.sky.sun.shadow_enabled = true
	rows.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	for r: Array in rows.slice(0, 14):
		print("   cost %7d tris %4d draws  %s" % r)


func _count() -> Array:
	for i in 3:
		await RenderingServer.frame_post_draw
	return [RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)]


func _wait(seconds: float) -> void:
	await create_timer(seconds).timeout


func _put(mark: String, offset: Vector3, yaw: float) -> void:
	_place(room.world.landmarks[mark] + offset, yaw)


func _place(at: Vector3, yaw: float) -> void:
	var ground := room._ground(at + Vector3.UP * 30.0) if at.y < 80.0 else Vector3.INF
	seat.motor = PlayerMotor.MotorState.new()
	seat.motor.pos = at if ground == Vector3.INF or at.y > ground.y + 8.0 else ground + Vector3.UP * 0.05
	seat.hp = Config.MAX_HP
	seat.downed_until = 0
	client.input.yaw = yaw
	client.input.pitch = -0.08
	client.rig.snap()


func _look_at(target: Vector3, distance: float, from_yaw: float) -> void:
	var at := target + Vector3(sin(from_yaw), 0, cos(from_yaw)) * distance
	var ground := room._ground(at + Vector3.UP * 3.0)
	_place(ground if ground != Vector3.INF else at, 0.0)
	var to := target - seat.motor.pos
	client.input.yaw = atan2(-to.x, -to.z)


func _lodge_front(far: float) -> void:
	var lodge: Node3D = client.world.root.get_node("lodge")
	var out := lodge.transform.basis.z.normalized()
	_look_at(lodge.transform * Vector3(0, 0, 6.2), far, atan2(out.x, out.z) + 0.18)
	client.input.pitch = 0.04


func _near_enemy(kind: String, distance: float) -> void:
	for h in room.hostiles:
		if h.kind == kind and h.state != Hostile.State.DOWN:
			_look_at(h.global_position, distance, h.yaw)
			return


func _near_animal(kind: String, distance: float) -> void:
	for a in room.animals:
		if a.kind == kind:
			_look_at(a.pos, distance, 0.6)
			return


func _chest(i: int) -> void:
	var c: Dictionary = room.hoard.chests[i]
	for h in room.hostiles:
		h.global_position += Vector3(0, 0, 400) if h.global_position.distance_to(c.pos) < 60.0 else Vector3.ZERO
	for turn in 12:
		var yaw: float = c.yaw + turn * TAU / 12
		var at := room._ground(c.pos + Vector3(sin(yaw), 0, cos(yaw)) * 1.9 + Vector3.UP * 1.5, 4.0)
		if at != Vector3.INF and absf(at.y - c.pos.y) < 0.6:
			_place(at, yaw)
			seat.motor.pos = at + Vector3.UP * 0.03
			client.input.pitch = -0.22
			return


## Puts Orm where he waits in `stage`, whoever is looking.
## The First: far off by day, woken, held, striking, on its knees, and the three last pages.
func _the_first() -> void:
	var f := room.first
	var at := f.body.home
	var begin := func(stage: String, sky: String) -> void:
		client.screens.close()
		client.sky.change(sky, true)
		room.case.outcome = "solved"
		room.case.stage = room.case.data.stages.find_custom(func(s: Dictionary) -> bool: return s.id == stage)
		room.case.public.emit("obj", room.case.objective())
	var bind := func(n: int) -> void:
		for i in n:
			f.stones[i].struck = true
			f.stones[i].bound = true
			f.stones[i].order = i + 1
			room.events.append(["first", "bound", i, i + 1])
	await _scene("first_far", 1.0, func() -> void:
		client.sky.change("clear", true)
		_look_at(at, 46.0, 0.3))
	await _scene("first_dusk", 1.0, func() -> void:
		client.sky.change("dusk", true)
		_look_at(at + Vector3.UP * 2.0, 13.0, f.body.yaw + 0.6)
		client.input.pitch = 0.1)
	await _scene("first_stone", 1.0, func() -> void:
		begin.call("pass", "storm")
		_look_at(f.stones[0].pos, 2.4, 0.4 + PI))
	await _scene("first_wake", 2.6, func() -> void:
		begin.call("pass", "night")
		_look_at(at + Vector3.UP * 2.0, 12.0, 0.4)
		seat.motor.pos = at + Vector3(4, 0, 12)
		f.act(seat, "stone_0", "strike")
		f.stones[0].struck = true
		f.state = First.UP
		f.body.stand_up()
		room.events.append(["first", "wake", 0]))
	await _scene("first_held", 1.6, func() -> void:
		begin.call("pass", "night")
		f.state = First.UP
		bind.call(2)
		f.body._enter(Hostile.State.AWAKE)
		f.body.mind(at + Vector3(0, 0, 40), 60.0)
		_look_at(at + Vector3.UP * 2.5, 15.0, 0.5))
	await _scene("first_sweep", 0.9, func() -> void:
		f.body._enter(Hostile.State.WINDUP, Listener.SWEEP)
		_look_at(f.body.global_position + Vector3.UP * 2.0, 8.0, f.body.yaw + 0.3))
	await _scene("first_kneel", 3.4, func() -> void:
		begin.call("pass", "night")
		f.state = First.UP
		bind.call(3)
		await _wait(0.2)
		_look_at(f.body.global_position + Vector3.UP * 1.5, 7.5, f.body.yaw + 0.5))
	await _scene("first_still", 2.6, func() -> void:
		_look_at(f.body.global_position + Vector3.UP * 1.0, 3.2, f.body.yaw - 0.4))
	for how: String in ["sleep", "listen", "broken"]:
		await _scene("first_" + how, 8.6, func() -> void:
			client.screens.close()
			if room.ended:
				room._act(seat, "self", "again", "")
				await _wait(0.6)
			begin.call("pass", "night")
			f.state = First.UP
			bind.call(3)
			_look_at(at + Vector3.UP * 2.0, 9.0, 0.6)
			await _wait(0.4)
			if how == "broken":
				room.arms.strike(f.body, 0, 99999, false, Vector3.ZERO, 0.0, at + Vector3.UP * 2.0)
			else:
				f._end(how, 0 if how == "listen" else -1)
			await _wait(1.2)
			await _shot("first_%s_moment" % how))
	client.screens.close()


func _orm(stage: String) -> void:
	room.case.stage = room.case.data.stages.find_custom(func(s: Dictionary) -> bool: return s.id == stage)
	var g := room.guide
	g._stage = stage
	g.pos = g._post(room.case.data.guide.stages[stage])
	g.yaw = deg_to_rad(float(room.case.data.guide.stages[stage].at[2]))
	g.here = true
	g._spoken = false


func _at_spot(key: String, distance: float) -> void:
	var s: Array = room.world.spots[key]
	var target := Vector3(s[0], s[1], s[2])
	var space := room.get_world_3d().direct_space_state
	# Somewhere on foot with a clear line, preferably in front.
	for turn in 16:
		var yaw: float = s[3] + (turn / 2 + turn % 2) * (0.4 if turn % 2 else -0.4)
		var ground := room._ground(target + Vector3(sin(yaw), 0.6, cos(yaw)) * Vector3(distance, 1, distance))
		if ground != Vector3.INF and absf(ground.y - target.y) < 1.6 and WorldBuilder.can_reach(space, ground, target, Room.INTERACT_RANGE):
			_place(ground, 0.0)
			seat.motor.pos = ground + Vector3.UP * 0.03
			var to := target - ground
			client.input.yaw = atan2(-to.x, -to.z)
			return
	print("nowhere to stand near ", key)


func _hold(move: Vector2, buttons: int) -> void:
	client.input.bot = Held.new(move, buttons)


class Held:
	extends Bot
	var _move: Vector2
	var _buttons: int

	func _init(move: Vector2, buttons: int) -> void:
		_move = move
		_buttons = buttons

	func drive(input: InputHub, _delta: float) -> void:
		input.move = _move
		input._held = _buttons
