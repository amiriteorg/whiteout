extends Node3D
## The client: builds the valley, connects, predicts the local player, shows everyone else, and runs the interface.
##
## Options after `--`: --join=ws://host:port --room=CODE --name=NAME --solo --bot --touch --lag=MS --look=0..3 --quality=0..4 --print-perf --keep-perf
## Web page parameters with the same names work too.

const PLAYER_VIEW := 220.0
const PORT := 9080
const SEAT_FILE := "user://seat.json"
const SEAT_AGE := 900.0  # seconds; the host decides whether the seat is still there
const PROPS := {
	"clue_cabin": "journal", "clue_refuge": "map_note", "clue_relay_a": "ledger", "clue_relay_b": "radio", "clue_storage": "ledger",
	"clue_woods": "map_note", "clue_archive_a": "ledger", "clue_archive_b": "tape", "clue_ridge": "radio", "clue_pass": "map_note",
}
const PLACE_NAMES := {"cabin": "Lake cabin", "refuge": "Lodge", "relay": "Relay station", "archive": "Observatory", "pass": "Mountain pass"}
const ERRORS := {
	"bad_room": "There is no room with that code.", "room_full": "That party already has four players.",
	"version": "This game and the host are different versions.", "replaced": "You joined from another window.",
	"unreachable": "The host didn't answer. Check the address and try again.",
}

var world: WorldBuilder.World
var net := NetClient.new()
var input := InputHub.new()
var player := LocalPlayer.new()
var rig := CameraRig.new()
var fx := Fx.new()
var sky := Atmosphere.new()
var sound := Sound.new()
var creatures := Creatures.new()
var quality := Quality.new()
var hud := Hud.new()
var touch := TouchPad.new()
var screens := Screens.new()
var me := -1
var avatars := {}  # player id -> Avatar
var tracks := {}
var roster := {}  # id -> [name, character]
var states := {}  # id -> newest snapshot row
var suspects := {}
var spot_nodes := {}
var open_spots: Array = []
var case_state := {}
var options := {}
var _host: Node
var _clock := 0.0
var _server_tick := 0.0  # smoothed estimate of the newest tick
var _have_tick := false
var _started := false
var _talking := ""
var _glints: Array[MeshInstance3D] = []
var _notice_wait := 0.0
var _boot_ms := 0
var _report_in := 10.0
var _goal := {}
var _friend_down := -1
var hosting := false
var _kept := 0
var _req := 0
var _frames := 0


func _ready() -> void:
	options = Args.parse()
	if OS.has_feature("web"):
		var query: Variant = JavaScriptBridge.eval("JSON.stringify(Object.fromEntries(new URLSearchParams(location.search)))", true)
		var parsed: Variant = JSON.parse_string(query) if query is String else null
		if parsed is Dictionary:
			options.merge(parsed, true)
	RenderingServer.set_default_clear_color(Color("a8cbe7"))
	world = WorldBuilder.build(self, DisplayServer.get_name() != "headless" or options.has("visual"))
	if world == null:
		set_process(false)
		set_physics_process(false)
		get_tree().quit(1)
		return
	for n: Node in [net, input, sky, fx, sound, creatures, rig, player, quality]:
		add_child(n)
	if world.root.has_node("backdrop"):
		sky.adopt(world)
	var layer := CanvasLayer.new()
	add_child(layer)
	for c: Control in [hud, touch, screens]:
		layer.add_child(c)
	input.touch = touch
	net.lag = float(options.get("lag", "0")) / 1000.0
	net.message.connect(_on_message)
	net.status.connect(_on_status)
	player.acted.connect(_on_local_fx)
	player.fired.connect(_on_local_shot)
	creatures.hostile_state.connect(_on_hostile_state)
	input.ui_action.connect(_on_ui)
	touch.ui_action.connect(_on_ui)
	hud.ui_action.connect(_on_ui)
	screens.act.connect(_act)
	screens.closed.connect(func() -> void:
		_talking = ""
		_resume())
	screens.leave.connect(_leave)
	screens.play_alone.connect(func(who: String, look: int) -> void: _start_host(who, look, "127.0.0.1"))
	screens.host.connect(func(who: String, look: int) -> void: _start_host(who, look, "*"))
	screens.join.connect(func(who: String, look: int, code: String) -> void: _join(who, look, code))
	if OS.has_feature("mobile"):
		DisplayServer.screen_set_keep_on(true)
	elif OS.has_feature("macos") and OS.has_feature("template") and options.is_empty():
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	if options.has("touch"):
		input.touch_mode = true
	quality.setup(_on_quality)
	if options.has("quality"):
		quality.fixed = true
		quality.set_level(int(options.quality))
	screens.web = OS.has_feature("web")
	screens.can_host = not screens.web and FileAccess.file_exists(_case_path())
	screens.touch = input.touch_mode
	_dress_world()
	_load_settings()
	hud.visible = false
	touch.visible = false
	if options.has("bot"):
		input.bot = Bot.new()
		for key: String in ["cabin", "hamlet", "refuge", "woods", "bridge", "relay", "archive", "pass", "lake"]:
			input.bot.points.append(world.landmarks[key])
	_boot_ms = Time.get_ticks_msec()
	if options.has("solo"):
		_start_host(options.get("name", "Ranger"), int(options.get("look", "0")), "127.0.0.1")
	elif not options.has("join") and not options.has("bot") and _resume_seat():
		pass
	elif options.has("join") or (screens.web and options.has("bot")):
		_join(options.get("name", "Ranger"), int(options.get("look", "0")), String(options.get("room", "")).to_upper(), options.get("join", ""))
	else:
		_title()


## The case ships inside the native apps, which can host; the web build has neither it nor the server.
func _case_path() -> String:
	var packed := "res://hosting/silent_relay.json"
	return packed if FileAccess.file_exists(packed) else ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")


func _title(message := "") -> void:
	_started = false
	hud.visible = false
	touch.visible = false
	input.enabled = false
	input.capture_mouse(false)
	screens.title(options.get("name", ""), String(options.get("room", "")), message)


func _start_host(who: String, look: int, bind: String) -> void:
	_stop_host()
	_host = (load("res://scripts/server/server_main.gd") as GDScript).new()
	var port := PORT if bind == "*" else 20000 + randi() % 20000
	_host.options = {"port": str(port), "bind": bind, "case": _case_path()}
	if bind == "*":
		var code := RoomCode.make(RoomCode.local_address(), Crypto.new().generate_random_bytes(2).decode_u16(0))
		if code == "":
			_stop_host()
			_title("You're not on a network your friends can reach. Join a Wi-Fi network and try again.")
			return
		_host.options["room"] = code
	add_child(_host)
	if _host.failed:
		_stop_host()
		_title("Couldn't open a room on this device. Is another game already hosting?")
		return
	hosting = bind == "*"
	_join(who, look, _host.code, "ws://127.0.0.1:%d" % port)


## At once, not at the end of the frame: a new room may want the same port straight away.
func _stop_host() -> void:
	hosting = false
	if _host != null:
		_host.free()
		_host = null


## `code` is a room code, or CODE@host for a server elsewhere.
func _join(who: String, look: int, code: String, address := "") -> void:
	options["name"] = who
	var url := address
	if screens.web:
		url = JavaScriptBridge.eval("(location.protocol==='https:'?'wss://':'ws://')+location.host+'/ws'", true)
	elif url == "":
		url = code.get_slice("@", 1) if "@" in code else RoomCode.address(code)
		if url == "":
			screens.set_status("That isn't a room code. It has eight letters and numbers; the host finds it in their menu.")
			return
	if not url.begins_with("ws"):
		url = "ws://%s" % url if ":" in url else "ws://%s:%d" % [url, PORT]
	options["room"] = code if _host == null else ""
	screens.set_status("Joining…")
	net.open(url, code.get_slice("@", 0), who, look)


## A game that was closed or thrown away by the system comes back to its own seat while the host still holds it.
func _remember_seat() -> void:
	if _host != null:
		return
	var seat := {"room": net.room, "name": net.player_name, "look": net.look, "token": net.token, "url": net.url, "at": Time.get_unix_time_from_system()}
	if screens.web:
		JavaScriptBridge.eval("sessionStorage.setItem('whiteout-seat',%s)" % JSON.stringify(JSON.stringify(seat)), true)
	else:
		var file := FileAccess.open(SEAT_FILE, FileAccess.WRITE)
		if file != null:
			file.store_string(JSON.stringify(seat))


func _forget_seat() -> void:
	if screens.web:
		JavaScriptBridge.eval("sessionStorage.removeItem('whiteout-seat')", true)
	elif FileAccess.file_exists(SEAT_FILE):
		DirAccess.remove_absolute(SEAT_FILE)


func _resume_seat() -> bool:
	var raw: Variant = JavaScriptBridge.eval("sessionStorage.getItem('whiteout-seat')", true) if screens.web \
		else FileAccess.get_file_as_string(SEAT_FILE) if FileAccess.file_exists(SEAT_FILE) else ""
	var seat: Variant = JSON.parse_string(raw) if raw is String and raw != "" else null
	if not seat is Dictionary or not seat.has_all(["room", "name", "look", "token", "url", "at"]) \
			or Time.get_unix_time_from_system() - float(seat.at) > SEAT_AGE:
		_forget_seat()
		return false
	net.token = str(seat.token)
	_join(str(seat.name), int(seat.look), str(seat.room), str(seat.url))
	return true


func _leave() -> void:
	_forget_seat()
	net.leave()
	for id: int in avatars.keys():
		avatars[id].queue_free()
	avatars.clear()
	tracks.clear()
	states.clear()
	me = -1
	_have_tick = false
	_stop_host()
	screens.facts.clear()
	screens.fact_order.clear()
	sky.change("clear", true)
	_title()


func _on_status(state: NetClient.State, detail: String) -> void:
	match state:
		NetClient.State.JOINED:
			hud.connection = ""
			_remember_seat()
		NetClient.State.RETRYING:
			hud.connection = "Lost the others. Finding them again…" if _started else ""
			input.release_all()
		NetClient.State.FAILED:
			_forget_seat()
			_title(ERRORS.get(detail, "The connection was lost."))


# --- messages -----------------------------------------------------------------------------------------------------

func _on_message(m: Dictionary) -> void:
	match m.t:
		"welcome":
			_on_welcome(m)
		"s":
			_on_snapshot(m)
		"ev":
			for e: Array in m.e:
				_on_event(e)
		"obj":
			_on_objective(m)
		"fact":
			_on_fact(m)
		"found":
			if int(m.player) != me:
				hud.toast("%s found something" % _name_of(int(m.player)))
		"dlg":
			_talking = m.npc
			_release_for_ui()
			screens.dialogue(m)
			if suspects.has(m.npc):
				suspects[m.npc].play_state("talk", 2.5)
		"read":
			_release_for_ui()
			screens.read(m.title, m.text)
			sound.ui("bell", -10.0)
		"board":
			_release_for_ui()
			screens.board(m)
		"vote":
			_on_vote(m)
		"goal":
			_goal = m
		"end":
			_release_for_ui()
			screens.ending(m, me)
			for a: Avatar in avatars.values():
				a.play_state("victory", 4.0)
		"res":
			if not m.ok:
				_on_refused(m.code)


func _on_welcome(m: Dictionary) -> void:
	me = int(m.id)
	roster.clear()
	for r: Array in m.roster:
		roster[int(r[0])] = [r[1], r[2]]
	for id: int in avatars.keys():
		avatars[id].queue_free()
	avatars.clear()
	tracks.clear()
	states.clear()
	for id: int in roster:
		_ensure_avatar(id)
	creatures.reset(m.hostiles, m.fauna)
	player.begin(int(m.seq))
	screens.facts.clear()
	screens.fact_order.clear()
	input.yaw = m.yaw
	input.pitch = -0.06
	_have_tick = false
	rig.snap()
	_started = true
	hud.visible = true
	hud.downed_for = -1.0
	screens.close()
	_resume()


func _on_snapshot(m: Dictionary) -> void:
	var tick := float(m.k)
	if not _have_tick or absf(tick - _server_tick) > 40.0:
		_server_tick = tick
		_have_tick = true
	else:
		_server_tick = lerpf(_server_tick, tick, 0.1)
	var living := false
	for row: Array in m.p:
		var id := int(row[0])
		states[id] = row
		if id == me:
			living = int(row[9]) & 16 == 0
			hud.hp = int(row[10])
			continue
		if not tracks.has(id):
			tracks[id] = Track.new()
		_ensure_avatar(id)
		tracks[id].push(tick, Vector3(row[1], row[2], row[3]), row[7], [Vector3(row[4], row[5], row[6]), float(row[8]), int(row[9])])
	player.downed = not living
	player.reconcile(int(m.a), m.me, m.wp)
	creatures.snapshot(tick, m.n, m.get("f"))
	hud.downed_for = float(m.get("dn", -1.0))
	hud.hold = float(m.get("hold", 0.0))
	if m.has("sr"):
		hud.sight_wait = m.sr / 60.0
	if m.has("st") and not _goal.is_empty():
		hud.goal = _goal.text + ("  Done." if m.st >= _goal.goal else ("  %d of %d" % [m.st, _goal.goal] if _goal.goal > 1 else ""))


func _on_event(e: Array) -> void:
	match e[0]:
		"join":
			roster[int(e[1])] = [e[2], e[3]]
			_ensure_avatar(int(e[1]))
			if int(e[1]) != me:
				hud.toast("%s is here" % e[2])
		"leave":
			hud.toast("%s lost the way. Holding their place." % _name_of(int(e[1])))
		"gone":
			var id := int(e[1])
			if avatars.has(id):
				avatars[id].queue_free()
				avatars.erase(id)
				tracks.erase(id)
				states.erase(id)
		"fx":
			if int(e[1]) != me and avatars.has(int(e[1])):
				_show_fx(avatars[int(e[1])], int(e[2]), avatars[int(e[1])].position, false)
		"shot":
			_on_shot(int(e[1]), Vector3(e[2], e[3], e[4]), int(e[5]), int(e[6]))
		"hit":
			if int(e[1]) == me:
				hud.hurt()
				_buzz(45)
				rig.kick(0.5)
				sound.ui("hurt", -2.0)
			if avatars.has(int(e[1])):
				avatars[int(e[1])].shot("hit")
		"down":
			sound.play("down", _where(int(e[1])), 2.0)
			if int(e[1]) != me:
				hud.toast("%s is down" % _name_of(int(e[1])))
		"revive":
			hud.toast("%s is back up" % _name_of(int(e[1])))
		"respawn":
			if int(e[1]) == me:
				rig.snap()
		"npc_down":
			var h: Variant = creatures.hostiles.get(int(e[1]))
			if h != null:
				var at: Vector3 = h.avatar.position
				fx.puff(at + Vector3.UP, 34, 4.5, 0.5, Color(0.93, 0.93, 1.0), 0.4, 0.5, 1.3)
				fx.puff(at + Vector3.UP * 0.4, 14, 2.0, 0.9, Color(0.75, 0.78, 0.92), 0.5, 0.4, 1.8)
				sound.play("shatter", at, 4.0, 0.7)
				sound.play("down", at, 0.0)
			if int(e[2]) == me:
				rig.kick(0.25)
		"npc_hit":
			pass
		"lance":
			fx.lance(int(e[1]), Vector3(e[2], e[3], e[4]), Vector3(e[5], e[6], e[7]))
			sound.play("throw", Vector3(e[2], e[3], e[4]), 3.0)
		"lance_end":
			fx.lance_end(int(e[1]), Vector3(e[2], e[3], e[4]))
			sound.play("shatter", Vector3(e[2], e[3], e[4]), 2.0)
		"sight":
			_on_sight(int(e[1]), e[2], e[3])
		"befriend":
			if int(e[1]) == me:
				hud.toast("It isn't afraid of you")
				sound.ui("clue", -8.0, 1.2)
		"escaped":
			hud.toast("%s made it through" % _name_of(int(e[1])))


func _on_objective(m: Dictionary) -> void:
	var before: String = case_state.get("stage", "")
	case_state = m
	open_spots = m.open
	hud.set_objective(m.text)
	hud.marker = world.landmarks[m.marker] + Vector3.UP * 5.0 if m.marker != "" and world.landmarks.has(m.marker) else Vector3.INF
	hud.marker_name = PLACE_NAMES.get(m.marker, "")
	sky.change(m.weather, before == "")
	_refresh_props()
	if before != "" and before != m.stage:
		sound.ui("bell", -6.0)
	if screens.current == "console" and m.relay:
		screens.close()
		hud.toast("The relay wakes. Far off, something answers.")
		sound.ui("wake", -2.0)


func _on_fact(m: Dictionary) -> void:
	var known: bool = screens.facts.has(m.id) and not screens.facts[m.id].shared
	var fresh := screens.add_fact(m)
	hud.unshared = screens.unshared()
	_refresh_props()
	if not _started:
		return
	if fresh and int(m.finder) == me and Time.get_ticks_msec() - _boot_ms > 0 and _recent_act("examine", "ask"):
		_release_for_ui()
		screens.read(m.title, m.text, m.category, "" if m.shared else m.id)
		sound.ui("clue", -4.0)
	elif fresh and m.shared:
		hud.toast("%s showed you: %s" % [_name_of(int(m.finder)), m.title])
		sound.ui("clue", -8.0)
	elif known and m.shared:
		hud.toast("Everyone knows about: %s" % m.title)


func _on_vote(m: Dictionary) -> void:
	if m.open:
		screens.vote(m, int(m.by) == me, _name_of(int(m.by)))
		if screens.current == "vote":
			_release_for_ui()
		elif m.need > 1:
			hud.toast("%d of %d agree" % [m.yes, m.need], 8.0)
		return
	screens.vote_over()
	match m.result:
		"rejected":
			hud.toast("The party isn't convinced")
		"wrong":
			_release_for_ui()
			screens.read("It doesn't hold", m.text + ("\n\nYou can try once more." if m.left == 1 else ""))
		_:
			_release_for_ui()
			screens.read(m.title, m.text)
			sound.ui("wake", 0.0)


func _on_refused(code: String) -> void:
	var text: String = {"locked": "It's dead without the relay running", "range": "Too far away", "too_early": "Not yet", "cooldown": "Your eyes need a moment",
		"not_yours": "You don't have that"}.get(code, "")
	if text != "":
		hud.toast(text, 2.0)


func _on_shot(who: int, end: Vector3, hit: int, slot: int) -> void:
	var from := _where(who) + Vector3.UP * 1.3
	if avatars.has(who):
		from = avatars[who].muzzle_position()
		if who != me:
			avatars[who].shot("fire")
			sound.play("shot_rifle" if slot == 1 else "shot_burst", from, 6.0 if slot == 1 else 0.0)
			fx.tracer(from, end, slot == 1)
	if hit == 1:
		fx.puff(end, 9, 3.0, 0.16, Color(0.95, 0.95, 1.0), 0.6)
	elif hit >= 2:
		fx.puff(end, 12, 4.0, 0.14, Color(0.80, 0.84, 0.97), 0.3)
		sound.play("hit_stone", end, 2.0, 1.25 if hit == 3 else 1.0)
		if who == me:
			hud.hit_marker(hit == 3)


func _on_sight(who: int, spots: Array, still: Array) -> void:
	var at := _where(who)
	fx.ring(at, 60.0, Color(Look.GLACIER, 0.9), 1.6)
	sound.play("sight", at, 4.0)
	for key: String in spots:
		if world.spots.has(key) and not _known_spot(key):
			fx.beacon(_spot(key), Color(1.0, 0.86, 0.66))
	for id: float in still:
		var h: Variant = creatures.hostiles.get(int(id))
		if h != null:
			fx.beacon(h.avatar.position, Color(0.80, 0.36, 0.30), h.avatar)
	hud.remind()


func _on_hostile_state(_id: int, kind: String, state: int, at: Vector3) -> void:
	var near := at.distance_to(player.view_position)
	match state:
		Hostile.State.STALK:
			if near < 45.0 and _notice_wait <= 0.0:
				_notice_wait = 14.0
				sound.play("notice", at, 6.0)
		Hostile.State.AWAKE:
			if near < 50.0 and _notice_wait <= 6.0:
				_notice_wait = 12.0
				sound.play("wake", at, 6.0, 0.8 if kind == "warden" else 1.0)
		Hostile.State.WINDUP:
			sound.play("throw", at, 4.0, 0.55)


# --- local player -------------------------------------------------------------------------------------------------

func _on_local_fx(bits: int) -> void:
	if avatars.has(me):
		_show_fx(avatars[me], bits, player.motor.pos, true)


func _show_fx(a: Avatar, bits: int, at: Vector3, mine: bool) -> void:
	a.effect(bits)
	var v := 0.0 if mine else -4.0
	if bits & PlayerMotor.FX_JUMP:
		fx.puff(at, 8, 1.6, 0.2)
		sound.play("jump", at, v - 4.0)
	if bits & PlayerMotor.FX_AIR_JUMP:
		fx.puff(at, 14, 2.6, 0.22, Color(0.85, 0.93, 1.0), 0.0, 0.3)
		fx.ring(at, 1.6, Color(Look.GLACIER, 0.8), 0.4)
		sound.play("air_jump", at, v - 2.0)
	if bits & PlayerMotor.FX_DASH:
		fx.puff(at + Vector3.UP * 0.5, 18, 3.5, 0.32, Color(0.95, 0.94, 0.99), 0.1, 0.3)
		sound.play("dash", at, v)
		if mine:
			rig.kick(0.15)
	if bits & PlayerMotor.FX_WINGS:
		fx.puff(at + Vector3.UP, 12, 2.4, 0.2, Color(0.95, 0.94, 0.99), 0.2, 0.5)
		sound.play("wings", at, v)
	if bits & PlayerMotor.FX_FLAP:
		sound.play("flap", at, v)
		fx.puff(at, 6, 2.0, 0.25, Color(0.9, 0.94, 1.0), 0.0, 0.6)
	if bits & PlayerMotor.FX_LAND:
		fx.puff(at, 10, 2.0, 0.24, Color(0.95, 0.94, 0.99), 0.5, 0.2)
		sound.play("land", at, v - 6.0)
	if bits & PlayerMotor.FX_LAND_HARD:
		fx.puff(at, 26, 4.0, 0.42, Color(0.95, 0.94, 0.99), 0.45, 0.35, 0.9)
		sound.play("land", at, v + 2.0, 0.8)
		if mine:
			rig.kick(0.35)
	if bits & PlayerMotor.FX_SLIDE:
		fx.puff(at, 14, 3.0, 0.26, Color(0.95, 0.94, 0.99), 0.4, 0.2)


func _buzz(ms: int) -> void:
	if OS.has_feature("mobile"):
		Input.vibrate_handheld(ms)


func _on_local_shot(from: Vector3, dir: Vector3, slot: int) -> void:
	hud.fired()
	rig.kick(0.42 if slot == 1 else 0.12)
	if slot == 1:
		_buzz(25)
	sound.play("shot_rifle" if slot == 1 else "shot_burst", player.view_position + Vector3.UP, 0.0)
	input.pitch = minf(input.pitch + (0.035 if slot == 1 else 0.004), Config.PITCH_MAX)
	if avatars.has(me):
		avatars[me].shot("fire")
		var reach: float = Weapon.KINDS[slot].range
		var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + dir * reach, Config.LAYER_WORLD))
		var muzzle: Vector3 = avatars[me].muzzle_position()
		fx.tracer(muzzle, hit.position if not hit.is_empty() else from + dir * reach, slot == 1)
		fx.puff(muzzle, 4, 1.2, 0.1, Color(1.0, 0.9, 0.78), 0.2, 0.05, 0.35)


func _physics_process(_delta: float) -> void:
	if _started and net.state == NetClient.State.JOINED:
		_server_tick += 1.0
		player.tick(input, net, _render_tick())


func _render_tick() -> float:
	return maxf(_server_tick - Config.INTERP_TICKS, 0.0)


func _process(delta: float) -> void:
	_clock += delta
	_frames += 1
	if _frames == 3 and OS.has_feature("web"):
		JavaScriptBridge.eval("window.whiteoutReady&&window.whiteoutReady()", true)
	_notice_wait = maxf(_notice_wait - delta, 0.0)
	input.mouse_speed = 0.0024 * screens.settings.sensitivity
	input.touch_speed = 0.0052 * screens.settings.sensitivity
	input.invert_y = screens.settings.invert_y
	rig.steady = screens.settings.steady
	sound.music_volume = screens.settings.music
	if input.touch_mode != touch.visible and _started:
		touch.visible = input.touch_mode and not screens.is_open()
	hud.touch = input.touch_mode
	hud.visible = _started and (not screens.is_open() or screens.current == "dialogue")
	screens.touch = input.touch_mode
	_update_safe_area()

	sky.update(delta)
	fx.weather(delta, sky.wind, sky.snow)
	fx.update(delta)
	if _started and player.ready_to_play:
		player.update_view(delta)
		_aim_assist(delta)
		rig.follow(delta, player.view_position, input, player.motor)
		_update_avatars(delta)
		_update_hud()
		if input.bot != null:
			input.bot.at = player.motor.pos
			input.bot.flying = player.motor.flying
	else:
		var from: Vector3 = world.spawns[0].origin + Vector3(4, 6, 10)
		rig.orbit(delta, world.landmarks.lake + Vector3(-12, 16, -60), from, _clock)
	creatures.update(delta, _render_tick(), rig.camera.global_position)
	_update_suspects(delta)
	_update_glints()
	_update_sound(delta)
	_report(delta)


func _update_avatars(delta: float) -> void:
	var m := player.motor
	if avatars.has(me):
		var a: Avatar = avatars[me]
		a.position = player.view_position
		a.drive(delta, {"vel": m.vel, "facing": m.facing, "grounded": m.grounded or m.coyote > 3, "sliding": m.sliding, "flying": m.flying,
			"windrun": m.windrun, "dash": m.dash > 0, "aiming": input.aiming(), "downed": player.downed, "pitch": input.pitch,
			"slot": player.weapon.slot, "reload": player.weapon.reload > 0})
		if player.weapon.reload == Weapon.KINDS[player.weapon.slot].reload - 1:
			a.shot("reload")
			sound.play("reload", a.position, -6.0)
		# Too close to a wall the camera would sit inside the player's own head.
		a.visible = rig.camera.global_position.distance_to(a.position + Vector3.UP * 1.4) > 0.75
	for id: int in tracks:
		if not avatars.has(id):
			continue
		var a: Avatar = avatars[id]
		var now: Array = tracks[id].at(_render_tick())
		if now.is_empty():
			a.visible = false
			continue
		a.position = now[0]
		var bits: int = now[2][2]
		a.visible = a.position.distance_to(rig.camera.global_position) < PLAYER_VIEW
		a.drive(delta, {"vel": now[2][0], "facing": now[1], "grounded": bits & 1 != 0, "sliding": bits & 4 != 0, "flying": bits & 128 != 0,
			"windrun": bits & 256 != 0, "dash": bits & 512 != 0, "aiming": bits & 8 != 0, "downed": bits & 16 != 0, "pitch": now[2][1],
			"slot": bits >> 10 & 1, "reload": bits & 64 != 0})


func _aim_assist(delta: float) -> void:
	hud.on_target = false
	if not input.enabled or player.motor.sliding:
		return
	var from := rig.camera.global_position
	var dir := Aim.direction(input.yaw, input.pitch)
	var target := creatures.nearest_hostile(from, dir, 0.13, 70.0)
	if target.is_empty():
		return
	hud.on_target = target.angle < 0.02 + 0.5 / maxf(target.to.length(), 1.0)
	if not (input.touch_mode or not Input.get_connected_joypads().is_empty()) or not input.aiming():
		return
	# Thumbs get a gentle pull toward the target. A mouse never does.
	var goal_yaw := atan2(-target.to.x, -target.to.z)
	var goal_pitch := asin(clampf(target.to.normalized().y, -1.0, 1.0))
	var pull := 1.0 - exp(-4.5 * delta)
	input.yaw = lerp_angle(input.yaw, goal_yaw, pull)
	input.pitch = lerpf(input.pitch, goal_pitch, pull)


func _update_hud() -> void:
	hud.breath = player.motor.breath
	hud.weapon = player.weapon
	hud.aiming = input.aiming()
	touch.wings_out = player.motor.flying or (not player.motor.grounded and player.motor.air_jumps == 0)
	hud.mates.clear()
	_friend_down = -1
	for id: int in tracks:
		if not avatars.has(id) or not states.has(id):
			continue
		var down: bool = int(states[id][9]) & 16 != 0
		hud.mates.append({"name": _name_of(id), "at": avatars[id].position + Vector3.UP * 2.1, "hp": float(states[id][10]), "down": down})
		if down and avatars[id].position.distance_to(player.motor.pos) < 2.8:
			_friend_down = id
	var near := _nearest_spot()
	hud.prompt = ""
	if screens.is_open():
		return
	if _friend_down >= 0:
		hud.prompt = "Help %s up" % _name_of(_friend_down)
	elif near != "":
		hud.prompt = _prompt_for(near)


func _prompt_for(key: String) -> String:
	if key.begins_with("npc_"):
		return "Talk to %s" % key.trim_prefix("npc_").capitalize()
	return {"body": "Look at him", "board": "Accuse someone", "console_a": "Set the channel", "console_b": "Set the bearing", "lift": "Start the winch"}.get(key, "Examine")


func _nearest_spot() -> String:
	var best := ""
	var reach := 2.7
	for key: String in world.spots:
		if key == "extract" or (key == "board" and case_state.get("stage") != "accuse") or (key == "lift" and case_state.get("stage") != "pass"):
			continue
		if key.begins_with("console") and case_state.get("relay", false):
			continue
		if (key.begins_with("clue") or key == "body") and (not key in open_spots or _known_spot(key)):
			continue
		var d := player.motor.pos.distance_to(_spot(key))
		if d < reach and WorldBuilder.can_reach(get_world_3d().direct_space_state, player.motor.pos, _spot(key), reach):
			reach = d
			best = key
	return best


func _on_ui(action: StringName) -> void:
	if not _started:
		return
	if screens.is_open():
		if action in [&"menu", &"notebook"] and not screens.current in ["ending", "vote"]:
			screens.close()
		return
	match action:
		&"interact":
			if _friend_down >= 0:
				_act(str(_friend_down), "revive", "")
				hud.toast("Stay close…", 2.5)
				avatars[me].play_state("revive", 2.5)
				return
			var key := _nearest_spot()
			if key == "":
				return
			avatars[me].shot("interact")
			if key.begins_with("npc_"):
				_act(key, "talk", "")
			elif key.begins_with("console"):
				_release_for_ui()
				screens.console(key, int(case_state.consoles["channel" if key == "console_a" else "bearing"]))
			elif key == "board":
				_act(key, "board", "")
			elif key == "lift":
				_act(key, "winch", "")
			else:
				_act(key, "examine", "")
		&"sight":
			_act("self", "sight", "")
		&"notebook":
			_release_for_ui()
			screens.notebook()
		&"menu":
			_release_for_ui()
			screens.menu(net.room if hosting or _host == null else "", hosting)


var _last_act := ""
var _last_act_at := -10000


func _act(target: String, action: String, arg: String) -> void:
	_req += 1
	_last_act = action
	_last_act_at = Time.get_ticks_msec()
	net.send("act", {"req": _req, "target": target, "action": action, "arg": arg})
	sound.ui("ui", -8.0)


func _recent_act(a: String, b: String) -> bool:
	return Time.get_ticks_msec() - _last_act_at < 3000 and _last_act in [a, b]


func _release_for_ui() -> void:
	input.enabled = false
	input.capture_mouse(false)
	touch.visible = false


func _resume() -> void:
	if not _started or screens.is_open():
		return
	input.enabled = true
	input.capture_mouse(true)
	touch.visible = input.touch_mode
	_save_settings()


# --- world dressing -----------------------------------------------------------------------------------------------

func _dress_world() -> void:
	for key: String in world.spots:
		if key.begins_with("npc_"):
			var who := key.trim_prefix("npc_")
			if ResourceLoader.exists(Avatar.RIG % who):
				var a := Avatar.create(who, false)
				add_child(a)
				a.position = _spot(key)
				a.rotation.y = world.spots[key][3]
				suspects[who] = a
	if ResourceLoader.exists(Avatar.RIG % "aksel"):
		var body := Avatar.create("aksel", false)
		add_child(body)
		body.position = _spot("body")
		body.rotation.y = world.spots["body"][3]
		body.play_state("dead")
	for key: String in PROPS:
		var path: String = WorldBuilder.MODELS % PROPS[key]
		if world.spots.has(key) and ResourceLoader.exists(path):
			var prop: Node3D = (load(path) as PackedScene).instantiate()
			WorldBuilder.paint(prop, PROPS[key])
			add_child(prop)
			prop.position = _spot(key)
			prop.rotation.y = world.spots[key][3]
			spot_nodes[key] = prop
	for i in 10:
		var glint := MeshInstance3D.new()
		glint.mesh = QuadMesh.new()
		var material := ShaderMaterial.new()
		material.shader = load("res://assets/materials/glow.gdshader")
		material.set_shader_parameter("colour", Color(1.0, 0.84, 0.6))
		glint.material_override = material
		glint.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		glint.visible = false
		add_child(glint)
		_glints.append(glint)


func _refresh_props() -> void:
	for key: String in spot_nodes:
		spot_nodes[key].visible = key in open_spots and not _known_spot(key) or key in ["clue_relay_a", "clue_relay_b"]


func _known_spot(key: String) -> bool:
	for f: Dictionary in screens.facts.values():
		if f.spot == key:
			return true
	return false


## A small warm shimmer over things worth examining, only once the player is near enough to be looking for it.
func _update_glints() -> void:
	var n := 0
	if _started:
		for key: String in open_spots:
			if n == _glints.size() or key == "body" or not world.spots.has(key) or _known_spot(key):
				continue
			var at := _spot(key) + Vector3.UP * 0.35
			var d := at.distance_to(player.view_position)
			if d > 24.0:
				continue
			var g := _glints[n]
			n += 1
			g.visible = true
			g.global_position = at
			g.global_basis = rig.camera.global_basis.scaled(Vector3.ONE * (0.55 + 0.12 * sin(_clock * 2.4 + n)))
			(g.material_override as ShaderMaterial).set_shader_parameter("strength", (0.5 + 0.35 * sin(_clock * 3.1 + n * 2.0)) * clampf((24.0 - d) / 10.0, 0.0, 1.0))
	for i in range(n, _glints.size()):
		_glints[i].visible = false


func _update_suspects(delta: float) -> void:
	for who: String in suspects:
		var a: Avatar = suspects[who]
		var d := a.position.distance_to(rig.camera.global_position)
		a.visible = d < 90.0
		a.process_mode = Node.PROCESS_MODE_INHERIT if a.visible else Node.PROCESS_MODE_DISABLED
		if not a.visible:
			continue
		var facing: float = world.spots["npc_" + who][3]
		if _started and player.view_position.distance_to(a.position) < 6.0:
			var to := player.view_position - a.position
			facing = atan2(to.x, to.z)
		var turned := lerp_angle(a.rotation.y, facing, 1.0 - exp(-3.0 * delta))
		a.drive(delta, {"vel": Vector3.ZERO, "facing": turned, "grounded": true, "sliding": false, "flying": false, "windrun": false, "dash": false,
			"aiming": false, "downed": false, "pitch": 0.0, "slot": 0, "reload": false})
		if _talking == who:
			a.play_state("talk")


func _ensure_avatar(id: int) -> void:
	if avatars.has(id) or not roster.has(id):
		return
	var a := Avatar.create(roster[id][1], true)
	add_child(a)
	a.footstep.connect(_on_footstep.bind(a, id == me))
	avatars[id] = a
	if id != me and not tracks.has(id):
		tracks[id] = Track.new()


func _on_footstep(at: Vector3, running: bool, a: Avatar, mine: bool) -> void:
	if at.distance_to(rig.camera.global_position) > 45.0:
		return
	var hit := get_world_3d().direct_space_state.intersect_ray(
		PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.4, at + Vector3.DOWN * 0.5, Config.LAYER_WORLD))
	if hit.is_empty():
		return
	var ice := (hit.collider as Node).is_in_group(&"ice")
	fx.print_at(hit.position, hit.normal, a.rotation.y, ice)
	sound.play(("step_ice_%d" % (randi() % 3)) if ice else ("step_snow_%d" % (randi() % 4)), at, (-9.0 if running else -14.0) - (0.0 if mine else 3.0))
	if running:
		fx.puff(hit.position, 4, 1.1, 0.13, Color(0.95, 0.94, 0.99), 0.6, 0.08, 0.5)


func _update_sound(delta: float) -> void:
	var m := player.motor
	var speed := m.vel.length()
	var stage: String = case_state.get("stage", "")
	var dread := stage in ["observatory", "accuse", "pass", "hold"]
	var danger := 0.0
	for h: Dictionary in creatures.hostiles.values():
		if h.avatar.visible and h.state in [Hostile.State.STALK, Hostile.State.AWAKE, Hostile.State.WINDUP, Hostile.State.THROW]:
			danger = maxf(danger, 1.0 - h.avatar.position.distance_to(player.view_position) / 50.0)
	var relay := 0.0
	if case_state.get("relay", false):
		relay = clampf(1.0 - player.view_position.distance_to(world.landmarks.relay) / 190.0, 0.06, 0.6)
	sound.update(delta, {
		"wind": 0.28 if sky.wind.length() < 6.0 else 0.12, "storm": clampf((sky.wind.length() - 5.0) / 9.0, 0.0, 0.55),
		"rush": clampf((speed - 10.0) / 18.0, 0.0, 0.6) if m.flying or m.windrun else 0.0,
		"slide": clampf(speed / 14.0, 0.0, 0.4) if m.sliding and m.grounded else 0.0, "relay_tone": relay,
		"music_calm": 0.0 if dread or danger > 0.2 else 0.34, "music_dread": 0.42 if dread or danger > 0.2 else 0.0,
	}, rig.camera.global_position, not dread)


func _on_quality(level: int) -> void:
	fx.detail = [1.0, 0.8, 0.6, 0.5, 0.4, 0.3][level]
	WorldBuilder.set_detail(world, [1.0, 0.85, 0.72, 0.62, 0.55, 0.5][level])
	sky.sun.directional_shadow_max_distance = [90.0, 60.0, 45.0, 36.0, 28.0, 22.0][level]


func _report(delta: float) -> void:
	_report_in -= delta
	if _report_in > 0.0:
		return
	_report_in = 10.0
	var s := quality.sample()
	if s.is_empty():
		return
	s.merge({"rtt": snappedf(net.rtt * 1000.0, 0.1), "fix": player.corrections, "worst": snappedf(player.worst_correction, 0.001),
		"up": net.bytes_out, "down": net.bytes_in, "boot": _boot_ms, "os": OS.get_name(), "gpu": RenderingServer.get_video_adapter_name().left(80)})
	if screens.web:
		s["ua"] = String(JavaScriptBridge.eval("navigator.userAgent", true)).left(200)
	net.send("perf", s)
	if options.has("print-perf"):
		print("perf ", JSON.stringify(s))
	if options.has("keep-perf"):
		_keep(s)


## For test runs on phones, whose release builds keep print() to themselves: numbers and a picture in the app's own folder.
func _keep(s: Dictionary) -> void:
	_kept += 1
	s.merge({"t": Time.get_ticks_msec() / 1000.0, "window": str(DisplayServer.window_get_size()), "safe": str(DisplayServer.get_display_safe_area()),
		"inset": str(hud.inset), "memory": roundi(OS.get_static_memory_usage() / 1e6), "video": roundi(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1e6),
		"at": str(player.view_position.round()), "goal": case_state.get("stage", "")})
	var file := FileAccess.open("user://perf.jsonl", FileAccess.WRITE if _kept == 1 else FileAccess.READ_WRITE)
	file.seek_end()
	file.store_line(JSON.stringify(s))
	file.close()
	get_viewport().get_texture().get_image().save_jpg("user://shot_%02d.jpg" % (_kept % 60), 0.85)


func _update_safe_area() -> void:
	if OS.has_feature("ios") or OS.has_feature("android"):
		if Engine.get_process_frames() % 60 == 0:
			var window := Vector2(DisplayServer.window_get_size())
			var safe := DisplayServer.get_display_safe_area()
			var scale_ := get_viewport().get_visible_rect().size.x / maxf(window.x, 1.0)
			hud.inset = Vector4(safe.position.x, safe.position.y, window.x - safe.end.x, window.y - safe.end.y).max(Vector4.ZERO) * scale_
			touch.inset = hud.inset
		return
	if not OS.has_feature("web") or Engine.get_process_frames() % 60 != 0:
		return
	var raw: Variant = JavaScriptBridge.eval("window.whiteoutInsets?window.whiteoutInsets():''", true)
	if raw is String and raw != "":
		var p: PackedStringArray = raw.split(",")
		var k := get_viewport().get_visible_rect().size.x / maxf(float(p[4]), 1.0)
		hud.inset = Vector4(float(p[0]), float(p[1]), float(p[2]), float(p[3])) * k
		touch.inset = hud.inset


func _load_settings() -> void:
	var file := ConfigFile.new()
	if file.load("user://settings.cfg") == OK:
		for key: String in screens.settings:
			screens.settings[key] = file.get_value("settings", key, screens.settings[key])
		if not options.has("name"):
			options["name"] = file.get_value("player", "name", "")


func _save_settings() -> void:
	var file := ConfigFile.new()
	for key: String in screens.settings:
		file.set_value("settings", key, screens.settings[key])
	file.set_value("player", "name", options.get("name", ""))
	file.save("user://settings.cfg")


func _spot(key: String) -> Vector3:
	var s: Array = world.spots[key]
	return Vector3(s[0], s[1], s[2])


func _where(id: int) -> Vector3:
	if id == me:
		return player.view_position
	return avatars[id].position if avatars.has(id) else Vector3.ZERO


func _name_of(id: int) -> String:
	return roster[id][0] if roster.has(id) else "Someone"
