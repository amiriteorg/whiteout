extends SceneTree
## How long the real client takes: frames in the places that cost most, hitches the first time a thing appears, the way in, and memory.
##   tools/godot.sh --path game --disable-vsync --resolution 1280x720 -s ../tools/bench/frames.gd -- --solo --measure=places|parts|firsts|levels|boot|memory
##     [--only=lodge,birch] [--secs=6] [--level=0] [--shots=DIR] [--minutes=10]
## The valley is the same every time (seed 77) and everything goes through the network and the predictor. A window has to be on screen:
## macOS stops drawing one that is covered. Numbers come from the machine it runs on and are only good against others from the same one.

const PEERS := 4

var client: Node
var room: Room
var seat: Room.Seat
var o := {}
var born := 0
var _last := 0
var _ms := PackedFloat32Array()
var _cpu := PackedFloat32Array()
var _gpu := PackedFloat32Array()
var _think := PackedFloat32Array()
var _tick := PackedFloat32Array()
var _draws := 0
var _tris := 0
var _most_draws := 0
var _taking := false
var thinking := 0.0  # spent in every _process of this frame
var ticking := 0.0  # and in every _physics_process
var _others := false
var _k := 0


func _initialize() -> void:
	born = Time.get_ticks_usec()
	_run.call_deferred()


func _run() -> void:
	o = Args.parse()
	var t0 := Time.get_ticks_usec()
	client = (load("res://scripts/core/client_main.gd") as GDScript).new()
	var solo: bool = o.get("measure", "places") != "boot"
	var parsed := Time.get_ticks_usec()
	root.add_child(client)
	var built := Time.get_ticks_usec()
	client.quality.fixed = true
	client.quality.set_level(int(o.get("level", "0")))
	client._leave()
	if o.has("scale"):
		root.scaling_3d_scale = float(o.scale)
	for end: int in [-1, 1]:
		var probe := Probe.new(self, end)
		probe.process_priority = end * 100000
		probe.process_physics_priority = end * 100000
		root.add_child(probe)
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	process_frame.connect(_frame)
	await RenderingServer.frame_post_draw
	var title := Time.get_ticks_usec()
	while client.veil.color.a > 0.0:
		await process_frame
	var behind := Time.get_ticks_usec()
	var host_at := Time.get_ticks_usec()
	_host()
	var hosted := Time.get_ticks_usec()
	while not client._started or not client.player.ready_to_play:
		await process_frame
	var joined := Time.get_ticks_usec()
	var worst := 0.0
	while client.veil.color.a > 0.0 or Time.get_ticks_usec() - joined < 300000:
		var was := Time.get_ticks_usec()
		await process_frame
		worst = maxf(worst, (Time.get_ticks_usec() - was) / 1000.0)
	print("BOOT ", JSON.stringify({"engine": roundi(t0 / 1000.0), "script_ms": _msec(t0, parsed), "valley_ms": _msec(parsed, built), "first_frame_ms": _msec(built, title), "valley_shown_ms": _msec(title, behind), "host_ms": _msec(host_at, hosted), "join_ms": _msec(hosted, joined),
		"veil_ms": _msec(joined, Time.get_ticks_usec()), "worst_behind_veil_ms": snappedf(worst, 0.1), "gpu": RenderingServer.get_video_adapter_name(), "api": RenderingServer.get_video_adapter_api_version()}))
	room = client._host.room
	seat = room.seats[0]
	physics_frame.connect(_drive_others)
	match o.get("measure", "places"):
		"places":
			await _places()
		"parts":
			await _parts()
		"firsts":
			await _firsts()
		"memory":
			await _memory()
		"levels":
			await _levels()
	quit()


## As client_main does it, but with a valley that is the same every time.
func _host() -> void:
	client._host = (load("res://scripts/server/server_main.gd") as GDScript).new()
	client._host.room = Room.new()
	client._host.room.valley_seed = 77
	client.hosting = o.has("party")
	var port := 20000 + randi() % 20000
	client._host.options = {"port": str(port), "bind": "127.0.0.1", "case": client._case_path()}
	client.add_child(client._host)
	client._join("Ranger", 0, client._host.code, "ws://127.0.0.1:%d" % port)


static func _msec(from: int, to: int) -> float:
	return snappedf((to - from) / 1000.0, 0.1)


func _frame() -> void:
	var now := Time.get_ticks_usec()
	if _taking and _last > 0:
		_ms.append((now - _last) / 1000.0)
		_think.append(thinking)
		_tick.append(ticking)
		_cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(root.get_viewport_rid()) + RenderingServer.get_frame_setup_time_cpu())
		_gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()))
		var d := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
		_draws += d
		_most_draws = maxi(_most_draws, d)
		_tris += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
	thinking = 0.0
	ticking = 0.0
	_last = now


## The first and the last node of every frame, to time all the scripts between them.
class Probe:
	extends Node
	var _bench: SceneTree
	var _end: int

	func _init(bench: SceneTree, end: int) -> void:
		_bench = bench
		_end = end

	func _process(_delta: float) -> void:
		if _end < 0:
			_bench.set_meta(&"p", Time.get_ticks_usec())
		else:
			_bench.thinking += (Time.get_ticks_usec() - _bench.get_meta(&"p")) / 1000.0

	func _physics_process(_delta: float) -> void:
		if _end < 0:
			_bench.set_meta(&"t", Time.get_ticks_usec())
		else:
			_bench.ticking += (Time.get_ticks_usec() - _bench.get_meta(&"t")) / 1000.0


static func _mean(a: PackedFloat32Array) -> float:
	var sum := 0.0
	for x in a:
		sum += x
	return snappedf(sum / maxi(a.size(), 1), 0.01)


func _take(label: String, seconds: float) -> void:
	_ms = PackedFloat32Array()
	_cpu = PackedFloat32Array()
	_gpu = PackedFloat32Array()
	_think = PackedFloat32Array()
	_tick = PackedFloat32Array()
	_draws = 0
	_tris = 0
	_most_draws = 0
	_last = 0
	_taking = true
	await create_timer(seconds).timeout
	_taking = false
	var n := _ms.size()
	var sorted := _ms.duplicate()
	sorted.sort()
	print("PLACE ", JSON.stringify({"at": label, "n": n, "avg": _mean(_ms), "p10": snappedf(sorted[n / 10], 0.01), "p50": snappedf(sorted[n / 2], 0.01), "p95": snappedf(sorted[int(n * 0.95)], 0.01), "max": snappedf(sorted[n - 1], 0.1),
		"think": _mean(_think), "tick": _mean(_tick), "draw_cpu": _mean(_cpu), "draw_gpu": _mean(_gpu), "draws": _draws / n, "most_draws": _most_draws, "ktris": _tris / n / 1000, "scale": snappedf(root.scaling_3d_scale, 0.01)}))
	if o.has("shots"):
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(String(o.shots).path_join("%s.png" % label))


func _wants(label: String) -> bool:
	return not o.has("only") or label in String(o.only).split(",")


func _places() -> void:
	var secs := float(o.get("secs", "6"))
	_peers()
	if _wants("lodge"):
		client.sky.change("clear", true)
		_lodge(17.0)
		await create_timer(1.5).timeout
		await _take("lodge", secs)
	if _wants("lodge_night"):
		client.sky.change("night", true)
		_lodge(17.0)
		await create_timer(2.0).timeout
		await _take("lodge_night", secs)
	client.sky.change("clear", true)
	if _wants("birch"):
		_put(Vector3(-86, 7, 92), 1.0)
		_hold(Vector2(0, -1), Config.B_SPRINT)
		await create_timer(1.0).timeout
		await _take("birch", secs)
	if _wants("lake"):
		_put(Vector3(78, 0, 40), 1.0)
		_hold(Vector2(0, -1), Config.B_SPRINT)
		await create_timer(1.0).timeout
		await _take("lake", secs)
	if _wants("glide"):
		_put(Vector3(40, 60, 100), 0.5)
		seat.motor.flying = true
		seat.motor.vel = Vector3(-6, 0, -12)
		client.input.pitch = -0.1
		_hold(Vector2(0, -1), 0)
		await create_timer(1.0).timeout
		await _take("glide", secs)
	for i in client.world.starts.size() if "starts" in client.world else 0:  # looking about in the wide land
		if _wants("start_%d" % i):
			var at: Transform3D = client.world.starts[i]
			_put(at.origin, at.basis.get_euler().y)
			_hold(Vector2.ZERO, 0)
			await create_timer(2.0).timeout
			await _take("start_%d" % i, secs)
	if _wants("glide_wide"):
		_put(Vector3(-60, 95, 190), -0.6)
		seat.motor.flying = true
		seat.motor.vel = Vector3(6, 0, -12)
		client.input.pitch = -0.1
		_hold(Vector2(0, -1), 0)
		await create_timer(1.0).timeout
		await _take("glide_wide", secs)
	if _wants("fight"):
		await _fight()
		await _take("fight", secs)
	if _wants("night_fight"):
		client.sky.change("night", true)
		await _fight()
		await _take("night_fight", secs)
	_calm()


## What each part of the picture costs at the lodge and in a fight: leaves one out at a time, with everything back in between.
func _parts() -> void:
	_peers()
	for place: String in ["lodge", "apart", "fight"]:
		if not _wants(place):
			continue
		if place == "lodge":
			_lodge(17.0)
			await create_timer(1.5).timeout
		elif place == "apart":
			await _apart()
		else:
			await _fight()
		var people: Array = client.avatars.values() + client.suspects.values()
		var foes: Array = client.creatures.hostiles.values().map(func(h: Dictionary) -> Node: return h.avatar)
		var hide_ := func(list: Array) -> Callable:
			var seen := list.filter(func(n: Node) -> bool: return n.visible)
			for n: Node3D in seen:
				n.visible = false
				n.process_mode = Node.PROCESS_MODE_DISABLED
			return func() -> void:
				for n: Node3D in seen:
					n.visible = true
					n.process_mode = Node.PROCESS_MODE_INHERIT
		# Those who draw them say every frame whether they are seen, so they can only be stopped.
		var stop_ := func(list: Array) -> Callable:
			var seen: Array = []
			for n: Node in list:
				for t: Node in n.find_children("*", "AnimationMixer", true, false) + n.find_children("*", "SkeletonModifier3D", true, false):
					if t.active:
						t.active = false
						seen.append(t)
			return func() -> void:
				for t: Node in seen:
					t.active = true
		var rest_ := func(list: Array) -> Callable:
			var seen: Array = []
			for n: Node in list:
				for s: Node in n.find_children("*", "Skeleton3D", true, false):
					s.process_mode = Node.PROCESS_MODE_DISABLED
					seen.append(s)
			return func() -> void:
				for s: Node in seen:
					s.process_mode = Node.PROCESS_MODE_INHERIT
		var parts := {
			"shadow": func() -> Callable:
				client.sky.sun.shadow_enabled = false
				return func() -> void: client.sky.sun.shadow_enabled = true,
			"msaa": func() -> Callable:
				root.msaa_3d = Viewport.MSAA_DISABLED
				return func() -> void: root.msaa_3d = Viewport.MSAA_2X,
			"tiny": func() -> Callable:
				var was := root.scaling_3d_scale
				root.scaling_3d_scale = 0.3
				return func() -> void: root.scaling_3d_scale = was,
			"feet": func() -> Callable:
				var all := client.find_children("*", "SkeletonModifier3D", true, false).filter(func(m: SkeletonModifier3D) -> bool: return m.active)
				for m: SkeletonModifier3D in all:
					m.active = false
				return func() -> void:
					for m: SkeletonModifier3D in all:
						m.active = true,
			"interface": func() -> Callable:
				var layer: CanvasLayer = client.hud.get_parent()
				layer.visible = false
				return func() -> void: layer.visible = true,
			"scenery": func() -> Callable: return hide_.call(client.world.near_nodes + client.world.grass_nodes + client.world.far_nodes),
			"flakes": func() -> Callable: return hide_.call([client.fx.flakes]),
			"their shadows": func() -> Callable:
				var all: Array = []
				for a: Node in people + foes:
					all.append_array(a.find_children("Shade*", "MeshInstance3D", true, false))
				all = all.filter(func(m: MeshInstance3D) -> bool: return m.visible)
				for m: MeshInstance3D in all:
					m.visible = false
				return func() -> void:
					for m: MeshInstance3D in all:
						m.visible = true,
			"their bodies": func() -> Callable:
				var all: Array = []
				for a: Node in people + foes:
					all.append_array(a.find_children("*", "MeshInstance3D", true, false).filter(func(m: Node) -> bool: return not m.name.begins_with("Shade") and m.visible))
				for m: MeshInstance3D in all:
					m.visible = false
				return func() -> void:
					for m: MeshInstance3D in all:
						m.visible = true,
			"people processed": func() -> Callable:
				for a: Node in people:
					a.process_mode = Node.PROCESS_MODE_DISABLED
				return func() -> void:
					for a: Node in people:
						a.process_mode = Node.PROCESS_MODE_INHERIT,
			"twins": func() -> Callable:  # one body for both, instead of a second that only casts the shadow
				var all: Array = []
				for a: Node in people + foes:
					for m: MeshInstance3D in a.find_children("Shade*", "MeshInstance3D", true, false):
						if m.visible:
							m.visible = false
							all.append(m)
							(m.get_parent().get_child(m.get_index() - 1) as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
				return func() -> void:
					for m: MeshInstance3D in all:
						m.visible = true
						(m.get_parent().get_child(m.get_index() - 1) as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF,
			"people still": func() -> Callable:
				var one: Callable = stop_.call(people)
				var two: Callable = rest_.call(people)
				return func() -> void:
					one.call()
					two.call(),
			"foes still": func() -> Callable:
				var one: Callable = stop_.call(foes)
				var two: Callable = rest_.call(foes)
				return func() -> void:
					one.call()
					two.call(),
			"beasts still": func() -> Callable:
				var all: Array = client.creatures.get_children().filter(func(n: Node) -> bool: return not n in foes)
				var one: Callable = stop_.call(all)
				var two: Callable = rest_.call(all)
				return func() -> void:
					one.call()
					two.call(),
			"people skinned": func() -> Callable: return rest_.call(people),
			"foes skinned": func() -> Callable: return rest_.call(foes),
			"beasts skinned": func() -> Callable: return rest_.call(client.creatures.get_children().filter(func(n: Node) -> bool: return not n in foes)),
			"unseen beasts skinned": func() -> Callable: return rest_.call(client.creatures.get_children().filter(func(n: Node) -> bool: return not n in foes and not n.visible)),
			"foes moving": func() -> Callable: return stop_.call(foes),
			"people moving": func() -> Callable: return stop_.call(people),
			"suspects moving": func() -> Callable: return stop_.call(client.suspects.values()),
			"beasts moving": func() -> Callable: return stop_.call(client.creatures.get_children().filter(func(n: Node) -> bool: return not n in foes)),
			"valley": func() -> Callable: return hide_.call([client.world.root]),
		}
		print("COUNT ", JSON.stringify({"at": place, "away": people.map(func(n: Node3D) -> int: return int(minf(n.global_position.distance_to(client.rig.camera.global_position), 999.0))), "people": people.filter(func(n: Node) -> bool: return n.visible).size(), "foes": foes.filter(func(n: Node) -> bool: return n.visible).size(), "of": foes.size(),
			"beasts": client.creatures.get_children().filter(func(n: Node) -> bool: return not n in foes and n.visible).size(), "of_beasts": client.creatures.get_child_count() - foes.size()}))
		for part: String in parts:
			if o.has("parts") and not part in String(o.parts).split(","):
				continue
			# With and without by turns, and the tenth of the frames that were least disturbed: other work on the machine comes and goes.
			var whole := PackedFloat32Array()
			var less := PackedFloat32Array()
			var draws := Vector2i.ZERO
			for k in 5:
				_ms = PackedFloat32Array()
				_last = 0
				_draws = 0
				_taking = true
				await create_timer(0.6).timeout
				_taking = false
				whole.append_array(_ms)
				draws.x = _draws / _ms.size()
				var back: Callable = parts[part].call()
				await create_timer(0.15).timeout
				_ms = PackedFloat32Array()
				_last = 0
				_draws = 0
				_taking = true
				await create_timer(0.6).timeout
				_taking = false
				less.append_array(_ms)
				draws.y = _draws / _ms.size()
				back.call()
				await create_timer(0.15).timeout
			whole.sort()
			less.sort()
			print("PART ", JSON.stringify({"at": place, "what": part, "p10": snappedf(whole[whole.size() / 10], 0.01), "p50": snappedf(whole[whole.size() / 2], 0.01), "costs_p10": snappedf(whole[whole.size() / 10] - less[less.size() / 10], 0.01),
				"costs_p50": snappedf(whole[whole.size() / 2] - less[less.size() / 2], 0.01), "draws": draws.x, "draws_without": draws.y}))


func _fight() -> void:
	_put(Vector3(66, 0, 34), 0.6)
	await create_timer(0.6).timeout
	_calm()
	var n := 0
	for h in room.hostiles:
		if h is Drifter or h is Listener or n == 6:
			continue
		var way := Vector3.FORWARD.rotated(Vector3.UP, 0.6 + (n - 2.5) * 0.22)
		h.global_position = room._ground(seat.motor.pos + way * (8.0 + n % 2 * 4.0) + Vector3.UP * 4.0)
		h.home = h.global_position
		h.awake = true
		h.target_id = 0
		h.hp = 100000.0
		h._called = true
		h._enter(Hostile.State.AWAKE)
		n += 1
	_others = true
	seat.hp = 100000
	for s in room.seats:
		if s != null:
			s.hp = 100000
	_hold(Vector2.ZERO, Config.B_AIM | Config.B_FIRE)
	await create_timer(1.0).timeout


func _calm() -> void:
	_others = false
	client.input.bot = null
	client.input.release_all()


## Four more, without a socket, as the rest of a full party.
func _peers() -> void:
	for i in range(1, PEERS + 1):
		if room.seats[i] == null:
			var s: Room.Seat = room.join("Bot%d" % i, "", i).seat
			s.motor.pos = room._ground(seat.motor.pos + Vector3(4.0 + i * 1.5, 6.0, -6.0 - i))


## They run in circles and hit out while a fight is on, or keep beside the player.
func _drive_others() -> void:
	_k += 1
	for i in range(1, PEERS + 1):
		var s: Room.Seat = room.seats[i]
		if s == null:
			continue
		var yaw := snappedf(i * 1.3 + _k * 0.02, 0.0001)
		room.commands(s, [[_k, Vector2.UP if _others else Vector2.ZERO, yaw, -0.05, (Config.B_FIRE if _k % 80 < 12 else 0) if _others else 0]], room.tick)


func _put(at: Vector3, yaw: float) -> void:
	_calm()
	var ground := room._ground(at + Vector3.UP * 30.0)
	seat.motor = PlayerMotor.MotorState.new()
	seat.motor.pos = at if ground == Vector3.INF or at.y > ground.y + 8.0 else ground + Vector3.UP * 0.05
	seat.motor.who = seat.look
	seat.hp = Config.MAX_HP
	for i in range(1, PEERS + 1):
		var s: Room.Seat = room.seats[i]
		if s != null:
			var way := Vector3.FORWARD.rotated(Vector3.UP, yaw)
			var spot := room._ground(at + way * (5.0 + i) + Vector3(cos(yaw), 0, -sin(yaw)) * (i - 2.5) * 1.8 + Vector3.UP * 20.0)
			s.motor.pos = spot if spot != Vector3.INF else at
			s.motor.vel = Vector3.ZERO
	client.input.yaw = yaw
	client.input.pitch = -0.08
	client.rig.snap()


## The party spread over the valley, the way it is when it wakes: ahead at 45, 90 and 150 metres, and one at 300.
func _apart() -> void:
	_put(Vector3(78, 0, 40), 0.6)
	for i in range(1, PEERS + 1):
		var s: Room.Seat = room.seats[i]
		if s != null:
			var spot := Vector3.INF
			for turn: float in [0.6, 0.9, 0.3, 1.2, 0.0]:
				for up: float in [90.0, 60.0, 30.0, 10.0]:
					if spot == Vector3.INF:
						spot = room._ground(seat.motor.pos + Vector3.FORWARD.rotated(Vector3.UP, turn) * [45.0, 90.0, 150.0, 300.0][(i - 1) % 4] + Vector3.UP * up)
			s.motor.pos = spot
	await create_timer(1.5).timeout


func _lodge(far: float) -> void:
	var lodge: Node3D = client.world.root.get_node("lodge")
	var out := lodge.transform.basis.z.normalized()
	var turn := atan2(out.x, out.z) + 0.18
	_put(lodge.transform * Vector3(0, 0, 6.2) + Vector3(sin(turn), 0, cos(turn)) * far, turn)
	client.input.pitch = 0.04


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


## The worst frame in the second after each thing happens for the first time, and again when it happens for the second.
func _firsts() -> void:
	client.sky.change("clear", true)
	await create_timer(3.0).timeout
	var here := Vector3(78, 0, 40)
	_put(here, 0.6)
	await create_timer(1.5).timeout
	var foe: Hostile
	var things := {
		"nothing": func() -> void: pass,
		"run": func() -> void: _hold(Vector2(0, -1), Config.B_SPRINT),
		"glide": func() -> void:
			_put(Vector3(40, 40, 60), 0.5)
			seat.motor.flying = true
			seat.motor.vel = Vector3(-6, 0, -12)
			_hold(Vector2(0, -1), 0),
		"friend": func() -> void:
			_put(here, 0.6)
			_peers(),
		"sentinel": func() -> void: _foe("sentinel", 9.0),
		"warden": func() -> void: _foe("warden", 11.0),
		"shoot": func() -> void: _hold(Vector2.ZERO, Config.B_AIM | Config.B_FIRE),
		"hit": func() -> void:
			_calm()
			room.arms.strike(_foe("sentinel", 6.0), 0, 20, false, Vector3(-3, 1, -4), 40.0, seat.motor.pos),
		"kill": func() -> void:
			var h := _foe("sentinel", 6.0)
			room.arms.strike(h, 0, 9999, true, Vector3(-3, 1, -4), 100.0, h.global_position + Vector3.UP * 1.4),
		"hurt": func() -> void: room._hurt(seat, 30, seat.motor.pos + Vector3(3, 0, 1), Vector3.ZERO),
		"spell_a": func() -> void: client.input.press(Config.B_SPELL_A),
		"spell_b": func() -> void: client.input.press(Config.B_SPELL_B),
		"night": func() -> void: client.sky.change("night", true),
		"lamp": func() -> void: seat.lamp = 1,
		"dusk_lodge": func() -> void:
			client.sky.change("dusk", true)
			_lodge(12.0),
		"room": func() -> void:
			var lodge: Node3D = client.world.root.get_node("lodge")
			_put(lodge.transform * Vector3(0, 0.6, 0), 1.0)
			seat.motor.pos = lodge.transform * Vector3(0, 0.6, 0),
		"birch": func() -> void:
			client.sky.change("clear", true)
			_put(Vector3(-86, 7, 92), 1.0),
		"beyond": func() -> void: _put(Vector3(-330, 90, 60), 1.0),
		"map": func() -> void: client._on_ui(&"map"),
		"notebook": func() -> void:
			client.screens.close()
			client._on_ui(&"notebook"),
		"menu": func() -> void:
			client.screens.close()
			client._on_ui(&"menu"),
		"squall": func() -> void:
			client.screens.close()
			_put(here, 0.6)
			client.sky.squall(Vector2(1, 0), 40.0),
		"sight": func() -> void:
			seat.sight_ready = 0
			client._on_ui(&"sight"),
	}
	for round_ in 2:
		for key: String in things:
			if not _wants(key):
				continue
			client.screens.close()
			_last = 0
			_ms = PackedFloat32Array()
			_taking = true
			things[key].call()
			await create_timer(1.3).timeout
			_taking = false
			var sorted := _ms.duplicate()
			sorted.sort()
			var long := 0
			for ms in _ms:
				long += int(ms > 25.0)
			print("FIRST ", JSON.stringify({"what": key, "time": round_ + 1, "worst": snappedf(sorted[-1], 0.1), "next": snappedf(sorted[-2], 0.1), "p50": snappedf(sorted[sorted.size() / 2], 0.1), "over_25ms": long, "at_frame": _ms.find(sorted[-1])}))


func _foe(kind: String, ahead: float) -> Hostile:
	for h in room.hostiles:
		if h.kind == kind and h.state != Hostile.State.DOWN:
			h.global_position = room._ground(seat.motor.pos + Vector3.FORWARD.rotated(Vector3.UP, client.input.yaw) * ahead + Vector3.UP * 4.0)
			h.home = h.global_position
			h.awake = true
			h.target_id = 0
			h.hp = h.full
			h._called = true
			h._enter(Hostile.State.AWAKE)
			return h
	return null


## Ten minutes of the soak bot touring the valley, at four times the speed. What is still held at the end that wasn't after the first minute?
func _memory() -> void:
	_peers()
	var tour := Bot.new()
	for key: String in ["cabin", "hamlet", "refuge", "woods", "bridge", "relay", "archive", "pass", "lake"]:
		tour.points.append(client.world.landmarks[key])
	client.input.bot = tour
	_others = true
	var minutes := float(o.get("minutes", "10"))
	var pace := float(o.get("pace", "3"))
	Engine.time_scale = pace
	for m in int(minutes) + 1:
		print("MEMORY ", JSON.stringify({"minute": m, "static_mb": snappedf(OS.get_static_memory_usage() / 1048576.0, 0.1), "video_mb": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0, 0.1),
			"texture_mb": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0, 0.1), "buffer_mb": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0, 0.1),
			"objects": Performance.get_monitor(Performance.OBJECT_COUNT), "nodes": Performance.get_monitor(Performance.OBJECT_NODE_COUNT), "orphans": Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT), "resources": Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT),
			"down": client.net.bytes_in, "up": client.net.bytes_out, "at": str(client.player.view_position.round())}))
		if m < int(minutes):
			tour._index = m  # a tour that is stuck somewhere goes on from the next place
			_put(tour.points[m % tour.points.size()], m * 0.7)
			await create_timer(60.0).timeout  # of game time
	Engine.time_scale = 1.0


## The worst frame while the picture steps down to the lightest level and back, a step every two seconds.
func _levels() -> void:
	_lodge(17.0)
	await create_timer(2.0).timeout
	for to: int in [1, 2, 3, 4, 5, 4, 3, 2, 1, 0]:
		_last = 0
		_ms = PackedFloat32Array()
		_taking = true
		client.quality.set_level(to)
		await create_timer(2.0).timeout
		_taking = false
		var sorted := _ms.duplicate()
		sorted.sort()
		print("LEVEL ", JSON.stringify({"to": to, "worst": snappedf(sorted[-1], 0.1), "next": snappedf(sorted[-2], 0.1), "p50": snappedf(sorted[sorted.size() / 2], 0.1), "at_frame": _ms.find(sorted[-1]), "scale": root.scaling_3d_scale}))
		if o.has("shots"):
			root.get_texture().get_image().save_png(String(o.shots).path_join("level_%d.png" % to))
