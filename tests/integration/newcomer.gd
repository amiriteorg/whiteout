extends SceneTree
## Somebody who knows no story: alone, going for the mark on the HUD and pressing what the prompt offers. If they can't reach the end, a goal
## is marked in the wrong place or a step is missing. Knows the answers of the locks, and is let into a house after ten seconds at its wall.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/integration/newcomer.gd -- --solo --bot [--case=borrowed_light] [--seed=1]

const PATIENCE := 90 * 60  # frames on one step before they are carried there, and it is told
const VERDICT := {"silent_relay": "mira|diversion|e01,e02,e03,e10", "borrowed_light": "runa|exchange|b03,b05,b06,b07"}


class Walker extends Bot:
	var client: Node
	var busy := false
	var _side := 0.0
	var _detour := 0.0
	var _shot := 0

	func drive(input: InputHub, delta: float) -> void:
		var me: Vector3 = client.player.motor.pos
		var goal: Vector3 = client.hud.marker - Vector3.UP * 1.5 if client.hud.marker_door else client.map.goal
		if goal == Vector3.INF or busy:
			input.move = Vector2.ZERO
			return
		_detour -= delta
		_beat -= delta
		_shot += 1
		_stuck = _stuck + delta if me.distance_to(_last) < 1.2 * delta else maxf(_stuck - delta * 0.5, 0.0)
		_last = me
		if _stuck > 1.0 and _detour <= 0.0:
			_side = [1.2, -1.2, 2.2, -2.2].pick_random()
			_detour = randf_range(1.0, 5.0)
			_stuck = 0.0
		if _stuck > 0.4:
			input.press(Config.B_JUMP)
		var to := goal - me
		var flat := Vector2(to.x, to.z).length()
		input.yaw = rotate_toward(input.yaw, atan2(-to.x, -to.z) + (_side if _detour > 0.0 else 0.0), 3.0 * delta)
		input.pitch = -0.1
		input.move = Vector2(0, -1) if flat > 1.0 or absf(to.y) > 2.0 else Vector2.ZERO
		if _fly(input, me, goal, flat):
			return
		var foe := _foe(me)
		if foe != Vector3.INF:
			var d := foe + Vector3.UP * 1.1 - (client.rig.camera as Camera3D).global_position
			input.yaw = rotate_toward(input.yaw, atan2(-d.x, -d.z), 6.0 * delta)
			input.pitch = atan2(d.y, Vector2(d.x, d.z).length())
			if Weapon.KINDS[client.player.weapon.id()].how == "melee":  # an axe has to be carried there, and a blow seen coming is stepped away from
				var near := Vector2(foe.x - me.x, foe.z - me.z).length()
				input.move = Vector2(0, -1) if near > 1.9 else Vector2.ZERO
				input.pitch = -0.1
				if near < 2.6 and _shot % 26 == 0:
					input.press(Config.B_FIRE)
				if near < 3.2 and _shot % 130 == 0:
					input.move = Vector2(1, 0)
					input.press(Config.B_DASH)
				return
			input.move = Vector2(0.4, 1) if foe.distance_to(me) < 7.0 else Vector2.ZERO
			if _shot % 60 < 46:  # a bow has to be let go of
				input.press(Config.B_FIRE)

	func _fly(input: InputHub, me: Vector3, goal: Vector3, flat: float) -> bool:
		var up: bool = client.player.motor.flying
		if up and flat < 14.0 and me.y > goal.y + 6.0:
			input.press(Config.B_WINGS)
		if flat < (14.0 if up else 45.0) and (flat < 5.0 or goal.y < me.y + 8.0):  # it may be up on a cliff
			return false
		if up and flat < 40.0:  # brakes, or it would shoot past what is narrow
			var pace: Vector3 = client.player.motor.vel
			input.move = Vector2(0, 1) if Vector2(pace.x, pace.z).length() > 7.0 else Vector2.ZERO
		var want := goal.y + (22.0 if flat > 60.0 else 5.0)
		input.pitch = clampf((want - me.y) * 0.03, -0.5, 0.45)
		if _beat <= 0.0:
			_beat = 0.4
			if not up and not client.player.motor.grounded:
				input.press(Config.B_WINGS)
			elif not up or me.y < want:
				input.press(Config.B_JUMP)
		return up

	func _foe(me: Vector3) -> Vector3:
		var out := Vector3.INF
		var space: PhysicsDirectSpaceState3D = client.get_world_3d().direct_space_state
		for h: Dictionary in client.creatures.hostiles.values():
			var at: Vector3 = h.avatar.position
			if h.avatar.visible and not h.state in [Hostile.State.STILL, Hostile.State.DOWN, Hostile.State.KNEEL, Hostile.State.HUSHED] \
					and at.distance_to(me) < (16.0 if out == Vector3.INF else out.distance_to(me)) \
					and space.intersect_ray(PhysicsRayQueryParameters3D.create(me + Vector3.UP * 1.5, at + Vector3.UP * 1.2, Config.LAYER_WORLD)).is_empty():
				out = at
		return out


var client: Node
var room: Room
var walker := Walker.new()
var frames := 0
var carried := 0


func _initialize() -> void:
	_run.call_deferred()


func _wait(n: int) -> void:
	for i in n:
		await process_frame
		frames += 1


func _run() -> void:
	var o := Args.parse()
	var story: String = o.get("case", "silent_relay")
	client = (load("res://scripts/core/client_main.gd") as GDScript).new()
	root.add_child(client)
	while not (client._started and client.player.ready_to_play) and frames < 1500:
		await _wait(1)
	room = client._host.room
	room.case_path = room.case_path.get_base_dir().path_join(story + ".json")
	room._restart()
	await _wait(240)
	seed(int(o.get("seed", "1")))
	walker.client = client
	client.input.bot = walker
	frames = 0
	var step := ""
	var since := 0
	var beside := 0
	var lost := false
	while not room.ended and frames < 60 * 60 * 25 and not lost:
		await _wait(1)
		var state: Dictionary = client.case_state
		var sought: String = state.get("sought", "")
		if step != state.stage + "/" + sought:
			step = state.stage + "/" + sought
			since = frames
			beside = 0
			print("%5d s  %-34s %3d m  %s" % [frames / 60, step, _way().length(), state.text])
		if client.screens.is_open() or client.opening.visible:
			if frames % 60 == 0:
				_away_with_it()
			continue
		if state.stage != "hold" and frames - since > PATIENCE:
			since = frames
			carried += 1
			print("FAR   %d m from %s after %d s, at %s" % [_way().length(), step, PATIENCE / 60, client.player.motor.pos.round()])
			lost = not _put_beside() or carried > 6
		var there: bool = client._nearest_spot() == sought
		beside = beside + 1 if not there and Vector2(_way().x, _way().z).length() < 9.0 and absf(_way().y) < 9.0 else 0
		if beside > 600 and state.stage != "hold":
			beside = 0
			lost = not _put_beside()
		if there and client.hud.prompt != "" and frames % 20 == 0:
			await _use(sought)
	var stats: Dictionary = room.seats[0].stats
	var good: bool = room.ended and room.case.outcome == "solved"
	print("%s %s: %s after %d s, carried %d times, down %d times, %d flames left, %d of %d shots hit" % ["PASS" if good else "FAIL", story, room.case.outcome if room.ended else "never reached the end, last " + step,
		frames / 60, carried, stats.falls, room.seven.lit, stats.hits, stats.shots])
	quit(0 if good else 1)


func _way() -> Vector3:
	return client.map.goal - client.player.motor.pos if client.map.goal != Vector3.INF else Vector3.ZERO


func _away_with_it() -> void:
	if client.opening.visible:
		var key := InputEventKey.new()
		key.pressed = true
		key.keycode = KEY_SPACE
		client.opening._input(key)
	else:
		client._on_ui(&"menu")


## The last steps through a door, which anybody can see.
func _put_beside() -> bool:
	var goal: Vector3 = client.map.goal
	for reach: float in [0.9, 1.4, 1.9, 2.3]:
		for turn in 12:
			var at := room._ground(goal + Vector3(0, 0.3, reach).rotated(Vector3.UP, turn * TAU / 12.0), 2.5)
			if at != Vector3.INF and room._fits(room.seats[0], at) and WorldBuilder.can_reach(room.get_world_3d().direct_space_state, at, goal, 2.6, true):
				room.seats[0].motor.pos = at + Vector3.UP * 0.05
				return true
	print("FAIL  nowhere to stand at ", goal)
	return false


func _use(sought: String) -> void:
	walker.busy = true
	client._on_ui(&"interact")
	await _wait(20)
	var data: Dictionary = room.case.data
	match client.screens.current:
		"lock":
			for id: String in data.locks:
				if data.facts[id].spot == sought:
					await _act(sought, "examine", data.locks[id].answer)
		"console":
			await _act(sought, "set", str(int(data.puzzle[data.puzzle[sought]])))
		"dialogue":
			for t: Dictionary in data.npcs[sought.trim_prefix("npc_")].topics:
				if t.has("gives") and room.case._can_ask(t, 0):
					await _act(sought, "ask", t.id)
		"board":
			await _act("board", "propose", VERDICT[data.id])
	await _wait(40)
	if client.screens.is_open():
		client._on_ui(&"menu")
	walker.busy = false


func _act(target: String, verb: String, arg: String) -> void:
	client._act(target, verb, arg)
	await _wait(12)
