extends Node3D
## The client: builds the valley, connects, predicts the local player, shows everyone else, and runs the interface.
##
## Options after `--`: --join=ws://host:port --room=CODE --name=NAME --solo --bot --touch --lag=MS --look=0..3 --quality=0..4 --print-perf --keep-perf
## Web page parameters with the same names work too.

const SKY := Color("a8cbe7")  # what is there before anything else, the same as the launch screen's
const PLAYER_VIEW := 220.0
const PORT := 9080
const SEAT_FILE := "user://seat.json"
const SEAT_AGE := 900.0  # seconds since it was last in use; the host decides whether the seat is still there
var _still := 0.0  # seconds they have stood on snow doing nothing
const WING_REACH := 1.7  # metres above the snow at which wing tips still touch it
const WING_SPAN := 1.15  # and how far out they do
const NIGHT_FILE := "user://night.json"
const KEEP_EVERY := 5.0
const PROPS := {
	"clue_bag": "satchel", "clue_flags": "map_note", "clue_kettle": "map_note", "clue_parcel": "journal", "clue_glass": "journal",
	"clue_satchel": "satchel",
	"clue_kindling": "journal", "clue_ticket": "map_note", "clue_sketch": "map_note", "clue_wind": "tape",
	"clue_cabin": "journal", "clue_refuge": "map_note", "clue_relay_a": "ledger", "clue_relay_b": "radio", "clue_storage": "ledger",
	"clue_woods": "map_note", "clue_archive_a": "ledger", "clue_archive_b": "tape", "clue_ridge": "radio", "clue_pass": "map_note",
}
const PATIENCE := 20.0  # seconds without a host before the way out is offered
const ERRORS := {
	"bad_room": "There is no room with that code.", "room_full": "That party is full.",
	"version": "This game and the host are different versions. Update both, then try again.", "replaced": "You joined from another window.", "host_left": "The host has ended the game.",
	"unreachable": "Can't reach the host. Use the same Wi-Fi. On iPhone or iPad, allow Local Network access.",
}

var world: WorldBuilder.World
var net := NetClient.new()
var input := InputHub.new()
var player := LocalPlayer.new()
var recoil := Recoil.new()
var rig := CameraRig.new()
var fx := Fx.new()
var trail := Trail.new()
var tending := Tending.new()
var sky := Atmosphere.new()
var sound := Sound.new()
var creatures := Creatures.new()
var whale := SkyWhale.new()
var vapour := Vapour.new()
var magic := Magic.new()
var battle := Battle.new()
var procession := Procession.new()
var effigies := Effigies.new()
var cavern := Cavern.new()
var quality := Quality.new()
var hud := Hud.new()
var touch := TouchPad.new()
var screens := Screens.new()
var opening := Opening.new()
var chatter := Chatter.new()
var map := MapView.new()
var round_map := MapView.Round.new(map)
var veil := ColorRect.new()  # between the title and the valley
var me := -1
var avatars := {}  # player id -> Avatar
var tracks := {}
var roster := {}  # id -> [name, character]
var states := {}  # id -> newest snapshot row
var suspects := {}
var spot_nodes := {}
var open_spots: Array = []
var case_state := {}
var _ice_scene := Node3D.new()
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
var _unveiling := false
var _report_in := 10.0
var _goal := {}
var _restoring := false  # each baseline starts with stories and ends with the personal goal
var _helping := 0.0  # seconds a hand has been on them
var _was_kneeling := false
var _friend_down := -1
var hosting := false
var _kept := 0
var _trial := 0
var _req := 0
var _frames := 0
var _seal_near := ""
var _deep_near := ""
var _chest_near := ""
var trove := Trove.new()
var jump_rings := JumpRings.new()
var stalker := Stalker.new()
var flames := Flames.new()
var hearths := Hearths.new()
var ritual := Ritual.new()
var _stone_near := -1
var _beside_it := false
var _was_doing := false
var _drifter_met := false
var _fought := false  # had a hand in the fight that is on
var _sign_near := -1
var _steed_near := {}
var kinship := Kinship.new()
var _residents := {}  # name -> {track, act}
var _beacon: Beacon
var _orm_met := false
var _orm_lifts := 0.0
var _lost_for := -1.0  # seconds without the host; below 0 while there is one
var _orm_heard := -100000.0  # the last tick anybody told us where he stands
var _was_mounted := 0
var _songs := 20.0
var _story := ""  # the case this seat is in
var _keep_in := KEEP_EVERY
var _night_kept := ""


func _ready() -> void:
	options = Args.parse()
	if OS.has_feature("web"):
		var query: Variant = JavaScriptBridge.eval("JSON.stringify(Object.fromEntries(new URLSearchParams(location.search)))", true)
		var parsed: Variant = JSON.parse_string(query) if query is String else null
		if parsed is Dictionary:
			options.merge(parsed, true)
	RenderingServer.set_default_clear_color(SKY)
	if AudioServer.get_bus_effect_count(0) == 0:  # five fights at once are louder than a phone's speaker can say
		var ceiling := AudioEffectHardLimiter.new()
		ceiling.ceiling_db = -1.0
		AudioServer.add_bus_effect(0, ceiling)
	world = WorldBuilder.build(self, DisplayServer.get_name() != "headless" or options.has("visual"))
	if world == null:
		set_process(false)
		set_physics_process(false)
		get_tree().quit(1)
		return
	for n: Node in [net, input, sky, fx, trail, sound, creatures, whale, vapour, magic, battle, procession, effigies, cavern, trove, stalker, flames, hearths, ritual, rig, player, quality]:
		add_child(n)
	if world.root.has_node("backdrop"):
		sky.adopt(world)
		vapour.setup(world)
	var layer := CanvasLayer.new()
	add_child(layer)
	veil.color = Color(Look.INK, 0.0)
	veil.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for c: Control in [hud, round_map, touch, chatter, opening, veil, screens]:
		layer.add_child(c)
	opening.finished.connect(_tell_of_flames)
	opening.finished.connect(func() -> void:
		sky.change(options.get("sky", case_state.get("weather", "clear")))
		hud.remind()  # it was read out while nobody could walk yet
		_act("self", "skip", "")
		_resume())
	map.setup(world)
	screens.map = map
	map.waypoint.connect(func(at: Vector3) -> void:
		_act("self", "way", "" if at == Vector3.INF else "%.1f,%.1f" % [at.x, at.z]))
	chatter.say.connect(_say)
	screens.say.connect(_say)
	chatter.opened.connect(_release_for_ui)
	chatter.closed.connect(_resume)
	magic.setup(world, fx, sound)
	cavern.setup(world, fx, sound)
	trove.setup(fx, sound)
	add_child(jump_rings)
	stalker.setup(fx, sound)
	flames.setup(world, fx, sound)
	hearths.setup(world, sky)
	ritual.setup(world, fx, sound, magic, creatures)
	battle.setup(world, fx, sound, creatures)
	kinship.setup(creatures, fx, sound, hud)
	battle.look_of = func(id: int) -> String: return roster[id][1] if roster.has(id) else "scout"
	creatures.cracked.connect(func(at: Vector3) -> void: sound.play("joint", at, 2.0, randf_range(0.5, 0.8)))
	creatures.frosted.connect(func(at: Vector3) -> void: fx.puff(at, 3, 0.5, 0.09, Color(0.78, 0.94, 1.0), 0.6, 0.05, 0.8))
	creatures.came.connect(func(_kind: String, at: Vector3) -> void:
		fx.puff(at + Vector3.UP * 0.5, 22, 2.6, 0.45, Color(0.93, 0.95, 1.0), 0.4, 0.5, 1.2)
		sound.play("veil", at, -8.0, 1.5))
	input.touch = touch
	net.lag = float(options.get("lag", "0")) / 1000.0
	net.message.connect(_on_message)
	net.status.connect(_on_status)
	player.acted.connect(_on_local_fx)
	player.fired.connect(_on_local_shot)
	creatures.hostile_state.connect(_on_hostile_state)
	creatures.stepped.connect(_on_tread)
	input.ui_action.connect(_on_ui)
	touch.ui_action.connect(_on_ui)
	touch.pressed.connect(_buzz.bind(9))
	hud.ui_action.connect(_on_ui)
	screens.act.connect(_act)
	screens.closed.connect(func() -> void:
		_talking = ""
		_resume())
	screens.leave.connect(_leave)
	screens.setting.connect(_on_setting)
	screens.mute = func(id: int, quiet: bool) -> void: _muted[id] = quiet
	hud.watch.connect(_watch_next)
	screens.play_alone.connect(func(who: String, look: int) -> void: _start_host(who, look, "127.0.0.1"))
	screens.host.connect(func(who: String, look: int) -> void: _start_host(who, look, "*"))
	screens.join.connect(func(who: String, look: int, code: String) -> void:
		if code.get_slice("@", 0) != net.room:
			net.token = ""  # another room, so not the seat this game was still looking for
		_join(who, look, code))
	if OS.has_feature("mobile"):
		DisplayServer.screen_set_keep_on(true)
	elif OS.has_feature("macos") and OS.has_feature("template") and options.is_empty():
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	if options.has("touch"):
		input.touch_mode = true
	if options.has("fps"):
		Engine.max_fps = int(options.fps)
	quality.setup(_on_quality)
	screens.web = OS.has_feature("web")
	screens.can_host = not screens.web and FileAccess.file_exists(_case_path())
	screens.touch = input.touch_mode
	_dress_world()
	Prefs.ephemeral = options.has("bot") or options.has("out")
	Prefs.read()
	for key: String in ["quality", "blood"]:
		_on_setting(key)
	hud.visible = false
	touch.visible = false
	if options.has("bot"):
		input.bot = Bot.new()
		for key: String in ["cabin", "hamlet", "refuge", "woods", "bridge", "relay", "archive", "pass", "lake"]:
			input.bot.points.append(world.landmarks[key])
	_boot_ms = Time.get_ticks_msec()
	if options.has("solo"):
		_start_host(options.get("name", "Ranger"), int(options.get("look", "0")), "127.0.0.1")
	elif options.has("host"):
		_start_host(options.get("name", "Ranger"), int(options.get("look", "0")), "*")
		if hosting:
			print("hosting room ", _host.code)
	elif (screens.web or not options.has("join") and not options.has("bot")) and _resume_seat():
		pass
	elif options.has("join") or (screens.web and options.has("bot")):
		_join(options.get("name", "Ranger"), int(options.get("look", "0")), String(options.get("room", "")).to_upper(),
			"" if options.get("join", "") == "1" else options.get("join", ""))  # a bare --join finds the host from the code
	else:
		_title()
	_unveil()


## The title first, then the valley behind it: the shaders of a whole valley take seconds to make, and nobody should wait for them before
## there is anything to read. A kind of thing a frame comes in behind a plain sky, which then clears.
func _unveil() -> void:
	if DisplayServer.get_name() == "headless" or screens.current != "title":
		return
	_unveiling = true
	quality.loading = true
	veil.color = SKY
	var hidden: Array[Array] = []
	for thing: GeometryInstance3D in find_children("*", "GeometryInstance3D", true, false):
		hidden.append([thing, thing.layers])
		thing.layers = 0
	await RenderingServer.frame_post_draw
	var made := {}
	for pair: Array in hidden:
		if not is_instance_valid(pair[0]):
			continue
		var thing: GeometryInstance3D = pair[0]
		thing.layers = pair[1]
		var kind := [thing.material_override, thing is MultiMeshInstance3D]
		if _unveiling and thing.is_visible_in_tree() and not made.has(kind):
			made[kind] = true
			await get_tree().process_frame
	if _unveiling:
		await RenderingServer.frame_post_draw
	if _unveiling:
		_unveiling = false
		quality.loading = false
		create_tween().tween_property(veil, "color:a", 0.0, 0.6).set_trans(Tween.TRANS_SINE)


## The case ships inside the native apps, which can host; the web build has neither it nor the server.
func _case_path() -> String:
	var packed := "res://hosting/silent_relay.json"
	return packed if FileAccess.file_exists(packed) else ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")


func _title(message := "") -> void:
	opening.cancel()
	_started = false
	chatter.close()
	_muted.clear()
	hud.forget()
	hud.visible = false
	touch.visible = false
	input.enabled = false
	input.capture_mouse(false)
	screens.title(options.get("name", Prefs.values.name), String(options.get("room", "")), message, int(options.get("look", Prefs.values.look)))


func _start_host(who: String, look: int, bind: String) -> void:
	_stop_host()
	_host = (load("res://scripts/server/server_main.gd") as GDScript).new()
	_host.options = {"port": str(PORT if bind == "*" else 0), "bind": bind, "case": _case_path()}
	if bind == "*" or not options.has("solo"):
		_host.options["lobby"] = ""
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
		_title("Couldn't open a room on this device. Is another game already running?")
		return
	hosting = bind == "*"
	_join(who, look, _host.code, "ws://127.0.0.1:%d" % _host.port)


## At once, not at the end of the frame: a new room may want the same port straight away.
func _stop_host() -> void:
	hosting = false
	if _host != null:
		_host.free()
		_host = null


## `code` is a room code, or CODE@host for a server elsewhere.
func _join(who: String, look: int, code: String, address := "") -> void:
	options["name"] = who
	options["look"] = str(look)
	Prefs.values.name = who
	Prefs.values.look = look
	Prefs.write()
	var url := address
	if screens.web:
		url = JavaScriptBridge.eval("(location.protocol==='https:'?'wss://':'ws://')+location.host+'/ws'", true)
	elif url == "":
		url = code.get_slice("@", 1) if "@" in code else RoomCode.address(code)
		if url == "":
			screens.set_status("Check the eight characters in the host’s room code.")
			return
	if not url.begins_with("ws"):
		url = "ws://%s" % url if ":" in url else "ws://%s:%d" % [url, PORT]
	options["room"] = code if _host == null else ""
	screens.set_status("Joining…")
	# WebKit can spend the entire join window compiling the first frame on reload.
	while screens.web and _frames < 3:
		await get_tree().process_frame
	net.open(url, code.get_slice("@", 0), who, look)


## A game that was closed or thrown away by the system comes back to its own seat while the host still holds it.
func _remember_seat() -> void:
	if _host != null:
		return
	var seat := {"room": net.room, "name": net.player_name, "look": net.look, "token": net.token, "url": net.url, "at": Time.get_unix_time_from_system()}
	_store(SEAT_FILE, JSON.stringify(seat))


func _forget_seat() -> void:
	_store(SEAT_FILE, "")
	_forget_night()


## A small note to this game itself after a restart. In a browser it lives as long as the tab. No words: take it away.
func _store(file_name: String, words: String) -> void:
	if screens.web:
		var key := "whiteout-" + file_name.get_file().get_basename()
		JavaScriptBridge.eval("sessionStorage.setItem('%s',%s)" % [key, JSON.stringify(words)] if words != "" else "sessionStorage.removeItem('%s')" % key, true)
	elif words == "":
		if FileAccess.file_exists(file_name):
			DirAccess.remove_absolute(file_name)
	else:
		var file := FileAccess.open(file_name, FileAccess.WRITE)
		if file != null:
			file.store_string(words)


func _stored(file_name: String) -> Dictionary:
	var raw: Variant = JavaScriptBridge.eval("sessionStorage.getItem('whiteout-%s')" % file_name.get_file().get_basename(), true) if screens.web \
		else FileAccess.get_file_as_string(file_name) if FileAccess.file_exists(file_name) else ""
	var found: Variant = JSON.parse_string(raw) if raw is String and raw != "" else null
	return found if found is Dictionary else {}


## What this player has seen of the map and been told, for coming back after the app was closed. The host sends evidence again itself.
func _keep_night() -> void:
	if _host != null or not _started or net.state != NetClient.State.JOINED or world.wilds == null:
		return
	var night := map.memory()
	night.merge({"room": net.room, "id": me, "story": _story, "wilds": world.wilds.seed_, "said": screens.history})
	var words := JSON.stringify(night)
	if words != _night_kept:
		_night_kept = words
		_store(NIGHT_FILE, words)


## Only for the same seat in the same game. Anything else is another night, and this one is over.
func _recall_night(m: Dictionary) -> void:
	var night := _stored(NIGHT_FILE)
	if not m.get("resumed", false) or _company.get("open", false) or night.get("room") != net.room or night.get("id") != float(m.id) \
			or night.get("story") != m.get("story", "") or night.get("wilds") != float(m.wilds):
		_forget_night()
		return
	map.recall(night)
	if screens.history.is_empty() and night.get("said") is Array:
		for line: Variant in night.said:
			if line is Array and line.size() == 2 and line[0] is String and line[1] is String:
				screens.history.append(line)


func _forget_night() -> void:
	_night_kept = ""
	_store(NIGHT_FILE, "")


## The system may throw the app away at any moment after this without another word.
func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_WM_CLOSE_REQUEST] and world != null:
		if screens.current == "menu":
			Prefs.write()
		if net.state == NetClient.State.JOINED:
			_remember_seat()
			_keep_night()


func _resume_seat() -> bool:
	var seat := _stored(SEAT_FILE)
	if not seat.has_all(["room", "name", "look", "token", "url", "at"]) \
			or Time.get_unix_time_from_system() - float(seat.at) > SEAT_AGE:
		_forget_seat()
		return false
	# A web invite can name a different room in the same tab. Only reuse the token on the same invite.
	if screens.web and options.has("room") and str(options.room).to_upper() != seat.room:
		return false
	options["room"] = str(seat.room)
	_title()  # the host may be long gone; whoever wants another room can type its code meanwhile
	net.token = str(seat.token)
	_join(str(seat.name), int(seat.look), str(seat.room), str(seat.url))
	return true


func _exit_tree() -> void:
	if map.get_parent() == null:
		map.free()


func _leave() -> void:
	_forget_seat()
	net.leave()
	_clear_room()
	sky.change("clear", true)
	_title()


## Nothing of the room they were in stands behind the title, or in the next one.
func _clear_room() -> void:
	for id: int in avatars.keys():
		avatars[id].queue_free()
	avatars.clear()
	tending.forget()
	tracks.clear()
	states.clear()
	me = -1
	_have_tick = false
	_stop_host()
	screens.clear_evidence()
	_forget_words()
	screens.catalogue.clear()
	chatter.close()
	_company = {}
	roster.clear()
	case_state = {}
	_shared_out = false


## What was said in one room is nobody's business in the next.
func _forget_words() -> void:
	screens.history.clear()
	screens.said.clear()
	chatter.lines.clear()


func _on_status(state: NetClient.State, detail: String) -> void:
	var retrying := state == NetClient.State.RETRYING
	screens.reconnecting(retrying and net.token != "" and (screens.is_open() or not _started) and not screens.current in ["title", "gone"])
	if retrying and net.token != "" and screens.current == "title":
		screens.set_status("Can't find the last game yet. Still trying. You can join another.")
	hud.connection = "Connection lost. Rejoining…" if retrying and _started else ""
	if not retrying:
		_lost_for = -1.0
		if screens.current == "gone":
			screens.close()
	elif _lost_for < 0.0:
		_lost_for = 0.0
	match state:
		NetClient.State.JOINED:
			_remember_seat()
		NetClient.State.RETRYING:
			if net.token == "" and _host == null:
				net.leave()
				_title(ERRORS.unreachable)
			else:
				input.enabled = false
				touch.visible = false
		NetClient.State.FAILED:
			net.token = ""
			_forget_seat()
			_clear_room()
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
		"conflicts":
			screens.compare(m.pairs)
		"found":
			if int(m.player) != me:
				hud.toast(tr("%s found something") % _name_of(int(m.player)))
		"chapter":
			opening.chapters.append(m)
		"opening":
			_release_for_ui()
			opening.begin(m, screens.current == "lobby" and get_viewport().gui_get_focus_owner() is LineEdit)
		"stories":
			_restoring = true
			screens.stories(m)
		"lobby":
			_on_lobby(m)
		"said":
			_on_said(int(m.from), int(m.to), m.text)
		"dlg":
			_talking = m.npc
			_release_for_ui()
			screens.dialogue(m)
			if suspects.has(m.npc):
				suspects[m.npc].play_state("talk", 2.5)
		"lure":
			if m.has("x"):
				stalker.call_from(Vector3(m.x, m.y, m.z), m.s)
				var friend := _farthest_friend()
				stalker.pretend("" if friend < 0 else String(roster[friend][1]), "" if friend < 0 else _name_of(friend), player.view_position)
			else:
				stalker._put_out()
		"signs":
			stalker.order = m.order
		"find":
			_release_for_ui()
			screens.find(m)
		"read":
			if m.get("passing", false):  # come upon on the way: nobody who runs or flies is stopped by it
				hud.caption(m.text, clampf(String(m.text).length() * 0.075, 6.0, 12.0), m.title)
				screens.overheard(m.title, m.text)
			else:
				_release_for_ui()
				screens.read(m.title, m.text)
			sound.ui("bell", -10.0)
		"lock":
			_release_for_ui()
			screens.lock(m)
		"hint":
			hud.caption(m.text, 9.0, m.name)
			screens.overheard(m.name, m.text)
		"board":
			_release_for_ui()
			screens.board(m)
		"vote":
			_on_vote(m)
		"goal":
			_restoring = false
			_goal = m
			hud.goal = ""
		"end":
			_release_for_ui()
			screens.ending(m, me)
			for a: Avatar in avatars.values():
				a.play_state("victory", 4.0)
		"res":
			hud.answered(int(m.req), m.ok)
			if not m.ok:
				_on_refused(m.code)


## One of the seven went out, or was lit again; the words say what did it.
func _on_flame(now: int, why: String, who: int) -> void:
	flames.show_lit(now)
	var mine := who == me
	var words := ""
	match why:
		"snow":
			words = tr("The cold took you. A flame goes out") if mine else tr("The cold took %s. A flame goes out") % _name_of(who)
		"ice":
			words = tr("You were left in the ice. A flame goes out") if mine else tr("%s was left in the ice. A flame goes out") % _name_of(who)
		"chest":
			words = tr("A chest is open. A flame is lit again")
		"signs":
			words = tr("The signs are read. A flame is lit again")
	hud.flame(now, "%s\n%s" % [words, tr("%d of 7 lives left") % now])


## Said once, when they first stand in the valley: what the seven lights at the lodge are to them.
func _tell_of_flames() -> void:
	await get_tree().create_timer(9.0).timeout
	if _started and hud.visible and hud.flames == Flames.ALL and not hud.in_danger:
		hud.flame(hud.flames, tr(Hud.FLAMES))


## The host is still gathering people, or has just set out.
func _on_lobby(m: Dictionary) -> void:
	var before: bool = _company.get("open", false)
	_company = m
	if m.open:
		_started = false
		hud.visible = false
		touch.visible = false
		_release_for_ui()
		if not screens.current in ["menu", "ending"]:
			screens.lobby(m, net.room if hosting or _host == null else "", hosting)
		else:
			screens.company = m
	elif before:
		screens.close()
		_arrive()


func _on_said(from: int, to: int, text: String) -> void:
	if _muted.get(from, false):
		return
	var who := _name_of(from) if to < 0 or from != me else tr("You to %s") % _name_of(to)
	screens.said.append([who, text, to >= 0])
	if screens.said.size() > 100:
		screens.said.pop_front()
	screens.refresh_said()
	chatter.heard(who, text, to >= 0 and from != me)
	if avatars.has(from):
		avatars[from].speaking = 0.8 + minf(text.length() * 0.055, 5.0)
	if from != me and not Prefs.on("chat"):
		return
	if from != me:
		sound.ui("ui", -6.0, 1.3)
		if _started and screens.is_open() and screens.current != "dialogue":
			hud.unread += 1


func _say(to: int, text: String) -> void:
	net.send("say", {"to": to, "text": text})


func _on_welcome(m: Dictionary) -> void:
	var keep_map: bool = m.get("resumed", false) and me == int(m.id) and world.wilds != null and world.wilds.seed_ == int(m.wilds)
	opening.cancel()
	opening.chapters.clear()
	me = int(m.id)
	screens.me = me
	hud._pending_tip.clear()
	hud.unshared = 0
	_company = m.get("lobby", {"open": false})
	roster.clear()
	for r: Array in m.roster:
		roster[int(r[0])] = [r[1], r[2]]
	if (hosting or _host == null) and not screens.web:
		Avatar.expect(Kit.PEOPLE.map(func(one: Dictionary) -> String: return one.model))
	for id: int in avatars.keys():
		avatars[id].queue_free()
	avatars.clear()
	tending.forget()
	tracks.clear()
	states.clear()
	for id: int in roster:
		_ensure_avatar(id)
	creatures.reset(m.hostiles, m.fauna)
	kinship.reset(me, m.get("friends", []))
	WorldBuilder.grow(world, int(m.get("wilds", 1)), DisplayServer.get_name() != "headless" or options.has("visual"))
	rig.past = world.fold
	magic.rebuild_air()
	hearths.rebuild()
	procession.rebuild(world.wilds.sites)
	effigies.rebuild(world.effigies)
	magic.reset()
	battle.me = me
	battle.reset(m.get("loose", []))
	for event: Array in m.get("wind", []):
		_on_event(event)
	var wall: Array = m.get("squall", [])
	if not wall.is_empty():
		sky.squall(Vector2(wall[0], wall[1]), (float(m.tick) - float(wall[2])) * Config.DT)
	for key: String in m.get("seals", []):
		magic.open_seal(key, true)
	cavern.reset(m.get("deep", {}), "sanctuary" in m.get("seals", []))
	trove.me = me
	trove.reset(m.get("chests", []))
	jump_rings.reset(m.get("skipping", []))
	stalker.me = me
	stalker.reset(m.get("snare", {}))
	flames.show_lit(int(m.get("flames", Flames.ALL)), true)
	hud.lost = int(m.get("lost", 0)) == 1
	ritual.reset(m.get("first", {}))
	if ritual.body() != null:
		ritual.body().stepped.connect(_on_giant_step)
	hud.flames = flames.lit
	_bleeds.clear()
	for id: float in m.get("bleeding", []):
		_bleeds[int(id)] = true
	hud.bound = 0 if _bleeds.has(me) else -1
	hud._flame_left = 0.0
	_carry(m.get("relics", []))
	for b: Array in m.get("blooms", []):
		magic.bloom(int(b[0]), Vector3(b[1], b[2], b[3]), b[4], false)
	_residents.clear()
	_orm_heard = -100000.0
	_was_mounted = 0
	player.begin(int(m.seq))
	screens.clear_evidence()
	input.yaw = m.yaw
	input.pitch = -0.06
	_have_tick = false
	_ways.clear()
	for w: Array in m.get("ways", []):
		_ways[int(w[0])] = Vector3(w[1], w[2], w[3])
	_story = m.get("story", "")
	if not keep_map:
		map.forget()
		_recall_night(m)
	# Somebody else began again: whoever is still on the last page may finish it.
	if screens.current != "ending" or not _company.open:
		screens.close()
	if _company.open:
		screens.history.clear()
		_on_lobby(_company)
	else:
		_arrive()


## Out of the dark and into the valley. The map's picture is taken behind it.
func _arrive() -> void:
	rig.snap()
	_started = true
	hud.visible = true
	hud.downed_for = -1.0
	_resume()
	if DisplayServer.get_name() == "headless":
		return
	_unveiling = false
	veil.color = Look.INK
	quality.loading = true
	await get_tree().process_frame
	trail.sample(rig.camera.global_position - rig.camera.global_basis.z * 2.0)
	await Warmup.run(rig.camera, fx, hosting or _host == null)
	await map.paint(sky, not screens.web and quality.level < 4)
	await get_tree().create_timer(0.15).timeout
	quality.loading = false
	create_tween().tween_property(veil, "color:a", 0.0, 1.1).set_trans(Tween.TRANS_SINE)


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
			hud.full = Kit.of(player.motor.who, "hp")
			continue
		if not tracks.has(id):
			tracks[id] = Track.new()
		_ensure_avatar(id)
		var before: Array = tracks[id].samples.back() if not tracks[id].samples.is_empty() else []
		var mounts := not before.is_empty() and Beasts.from_flags(before[3][2]) == 0 and Beasts.from_flags(int(row[9])) != 0
		tracks[id].push(tick, Vector3(row[1], row[2], row[3]), row[7], [Vector3(row[4], row[5], row[6]), float(row[8]), int(row[9]), int(row[11]), float(row[12]), float(row[13])], mounts)
	player.downed = not living
	player.reconcile(int(m.a), m.me, m.wp)
	hud.team_hint(magic.team_hint(m.get("team", ""), int(m.k)))
	creatures.snapshot(tick, m.n, m.get("f"))
	if m.has("f"):
		kinship.courting = m.get("court", [])
	stalker.snapshot(tick, m.get("c", []))
	battle.helpers(tick, m.get("h", []))
	battle.roll(m.get("b", []))
	for r: Array in m.get("r", []):
		var who := String(r[0]).trim_prefix("npc_")
		if who == "orm":
			if tick - _orm_heard > 60:
				_residents.erase(who)  # he has been away; he doesn't glide from there to here
			_orm_heard = tick
		if not _residents.has(who):
			_residents[who] = {"track": Track.new(), "act": 0}
		_residents[who].track.push(tick, Vector3(r[1], r[2], r[3]), r[4], [])
		if int(r[5]) != _residents[who].act:
			_residents[who].act = int(r[5])
			if int(r[5]) == Resident.Act.FLINCH and suspects.has(who):
				suspects[who].shot("hit")
	hud.downed_for = float(m.get("dn", -1.0))
	hud.helper = _name_of(int(m.by)) if m.has("by") else ""
	hud.hold = float(m.get("hold", 0.0))
	hud.gate = float(m.get("gate", -1.0))
	hud.through = states.has(me) and int(states[me][9]) & 4096 != 0
	if m.has("sr"):
		hud.sight_wait = m.sr / 60.0
	if m.has("st") and not _goal.is_empty():
		hud.goal = _goal.text + ("  " + tr("Done.") if m.st >= _goal.goal else ("  " + tr("%d of %d") % [m.st, _goal.goal] if _goal.goal > 1 else ""))


func _on_event(e: Array) -> void:
	if kinship.heard(e):
		return
	match e[0]:
		"windows":
			opening.windows(self)
		"forced":
			sound.play("thunk", _spot(e[1]), 3.0, 0.8)
		"join":
			roster[int(e[1])] = [e[2], e[3]]
			_ensure_avatar(int(e[1]))
			if int(e[1]) != me:
				hud.toast(tr("%s is here") % e[2])
		"leave":
			hud.toast(tr("%s has left") % _name_of(int(e[1])) if e.size() > 2 and int(e[2]) == 1 else tr("%s lost connection. Keeping their place.") % _name_of(int(e[1])))
		"gone":
			var id := int(e[1])
			if avatars.has(id):
				avatars[id].queue_free()
				avatars.erase(id)
			tracks.erase(id)
			states.erase(id)
			roster.erase(id)
			_muted.erase(id)
			_ways.erase(id)
		"fx":
			if int(e[1]) != me and avatars.has(int(e[1])):
				_show_fx(avatars[int(e[1])], int(e[2]), avatars[int(e[1])].position, false)
		"shot":
			_on_shot(int(e[1]), Vector3(e[2], e[3], e[4]), int(e[5]), int(e[6]))
		"hit":
			var from := Vector3(e[4], _where(int(e[1])).y, e[5])
			if int(e[1]) == me:
				hud.hurt(from if e[4] != 0.0 or e[5] != 0.0 else Vector3.INF, int(e[3]), String(e[6]) if e.size() > 6 else "")
				_buzz(45)
				rig.kick(0.5)
				sound.ui("hurt", -2.0)
			if avatars.has(int(e[1])):
				avatars[int(e[1])].shot("hit")
			var away := _where(int(e[1])) - from if e[4] != 0.0 or e[5] != 0.0 else Vector3.ZERO
			battle.bleed(_where(int(e[1])) + Vector3.UP * 1.15, int(e[3]), Vector3(away.x, 0, away.z).normalized())
		"block":
			var who := int(e[1])
			if avatars.has(who):
				avatars[who].turned(e[2] == 1)
				battle.turned(avatars[who], e[2] == 1)
			if who == me:
				rig.kick(0.3)
				_buzz(25)
		"down":
			sound.play("down", _where(int(e[1])), 2.0)
			if int(e[1]) == me and screens.current in Screens.PUT_AWAY:
				screens.later = []
				screens.close()
			if int(e[1]) != me:
				hud.toast(tr("%s is down") % _name_of(int(e[1])))
		"revive":
			if int(e[2]) == me:
				Hud.remember("help")
			hud.toast(tr("%s is back up") % _name_of(int(e[1])))
		"splash":
			var wet := _where(int(e[1]))
			fx.puff(wet, 14, 2.4, 0.2, Color(0.72, 0.88, 0.95), 0.4, 0.3, 0.7)
			sound.play("land", wet, -2.0, 1.5)
			if int(e[1]) == me:
				hud.toast(tr("The water is killing you. Get out"), 2.5)
		"bleed":
			_bleed(int(e[1]), int(e[2]) == 1, int(e[3]))
		"bind":
			if int(e[1]) == me:
				hud.bound = int(e[2])
			_bind_sound(int(e[1]))
		"respawn":
			if int(e[1]) == me:
				rig.snap()
		"npc_down":
			if int(e[2]) == me:
				_confirm(false, true)
			var h: Variant = creatures.hostiles.get(int(e[1]))
			if h != null and int(e[2]) == me:
				hud.dealt(int(e[1]), h.avatar.position + Vector3.UP * 1.7, 0, true)
			if h != null:
				var at: Vector3 = h.avatar.position
				if e.size() > 6 and int(e[6]) >= 0:
					_blade_hit(int(e[6]), at)
					if int(e[6]) == me:
						_felt(h, true)
				var away := Vector3(e[3], e[4], e[5]) if e.size() > 5 else Vector3.ZERO
				battle.felled(at, away, e.size() > 6 and int(e[6]) >= 0)
				if h.kind == "drifter":  # nothing in it to break: it comes apart into cloth and cold
					fx.puff(at + Vector3.UP * 1.4, 40, 5.0, 0.5, Color(0.22, 0.23, 0.32), 0.5, 0.9, 1.4)
					battle.break_up(at + Vector3.UP * 1.4, [Battle.CLOTH, Battle.CLOTH, Battle.ICE], 14, 5.0, 0.14, away)
					sound.play("shatter", at, 0.0, 1.5)
					sound.play("gasp", at, 8.0, 0.6)
					return
				battle.fall_apart({"warden": "shards_warden", "first": "shards_first"}.get(h.kind, "shards_still"), h.avatar.global_transform, away.limit_length(6.0))
				battle.shatter(at, away.limit_length(6.0), not h.kind in ["sentinel", "frostling"])
				sound.play("shatter", at, 4.0, 0.7)
				sound.play("down", at, 0.0)
			if int(e[2]) == me:
				rig.kick(0.25)
		"npc_hit":
			var h: Variant = creatures.hostiles.get(int(e[1]))
			if h != null and e.size() > 6:
				var at := Vector3(e[3], e[4], e[5])
				var blade := int(e[7]) if e.size() > 7 else -1
				if e.size() > 8 and int(e[8]) == me:
					hud.dealt(int(e[1]), at, int(e[2]), int(e[6]) == 1)
					_fought = true
				battle.wounded(at, blade, _where(blade) if blade >= 0 else Vector3.ZERO, int(e[2]), int(e[6]) == 1)
				h.avatar.shot("hit")
				if blade >= 0:
					_blade_hit(blade, at)
					if blade == me:
						_confirm(int(e[6]) == 1)
						_felt(h, int(e[6]) == 1)
				elif battle.passes(at):
					_confirm(false)
		"swing":
			battle.swung(int(e[1]), int(e[2]))
			if int(e[1]) != me and avatars.has(int(e[1])):
				avatars[int(e[1])].swing(int(e[2]))
				trail.follow(avatars[int(e[1])])
				var arm := _armed(int(e[1]))
				_weapon_sound(arm if Weapon.KINDS[arm].how == "melee" else 5, _where(int(e[1])), 0.0, -3.0, int(e[2]))  # they may have changed over since
		"plunged":
			var at := _where(int(e[1]))
			battle.crash(at, e[2])
			if int(e[1]) == me:
				rig.kick(0.55)
				_buzz(60)
			elif at.distance_to(player.view_position) < 14.0:
				rig.kick(0.2)
		"chip":
			battle.scraped(Vector3(e[1], e[2], e[3]), avatars)
		"loose":
			battle.loosed(e)
			if int(e[1]) != me and avatars.has(int(e[1])) and int(e[3]) >= 0:
				avatars[int(e[1])].attack(int(e[3]), 0, e[10])
				fx.muzzle(int(e[3]), avatars[int(e[1])].muzzle_position(), Vector3(e[7], e[8], e[9]).normalized(), e[10])
				_weapon_sound(int(e[3]), Vector3(e[4], e[5], e[6]), e[10], -3.0)
		"bolt_end":
			if battle.ended(e) and int(e[2]) == 2 and int(e[6]) >= 0:
				_confirm(false)
		"ring":
			battle.wave(Vector3(e[1], e[2], e[3]))
			if Vector3(e[1], e[2], e[3]).distance_to(player.view_position) < 25.0:
				rig.kick(0.35)
				_buzz(35)
		"squall":
			sky.squall(Vector2(e[1], e[2]), (_server_tick - float(e[3])) * Config.DT)
			sound.play("horn", player.view_position - Vector3(e[1], 0, e[2]) * 90.0, 14.0, 0.45)
		"snuffed":
			var hand := _where(int(e[1]))
			fx.puff(hand + Vector3.UP, 26, 2.0, 0.3, Color(0.30, 0.30, 0.42), 0.6, 1.2, 1.5)
			sound.play("veil", hand, 4.0, 0.6)
			hud.toast(tr("It has put out your light") if int(e[1]) == me else tr("%s's light has gone out") % _name_of(int(e[1])))
			if int(e[1]) == me:
				rig.kick(0.7)
				_buzz(140)
		"horn":
			var h: Variant = creatures.hostiles.get(int(e[1]))
			if h != null:
				sound.play("horn", h.avatar.position + Vector3.UP * 2.0, 12.0)
				fx.ring(h.avatar.position, 40.0, Color(0.6, 0.35, 0.4, 0.6), 1.6)
		"lens":
			battle.lens(int(e[2]), Vector3(e[3], e[4], e[5]), e[6])
		"lens_end":
			battle.lens_end(int(e[1]))
		"double":
			fx.puff(_where(int(e[1])) + Vector3.UP, 26, 3.0, 0.4, Color(0.7, 0.95, 1.0), 0.4, 0.4, 0.9)
			sound.play("echo", _where(int(e[1])), 2.0, 1.5)
		"thunder":
			battle.thunder(Vector3(e[2], e[3], e[4]))
			if Vector3(e[2], e[3], e[4]).distance_to(player.view_position) < 18.0:
				rig.kick(0.6)
				_buzz(60)
		"hearth":
			battle.hearth(Vector3(e[2], e[3], e[4]), e[5], e[6])
		"bell":
			battle.bell(Vector3(e[2], e[3], e[4]), e[5])
			if Vector3(e[2], e[3], e[4]).distance_to(player.view_position) < e[5]:
				_buzz(40)
		"wolf":
			fx.puff(_where(int(e[1])) + Vector3.UP, 40, 5.0, 0.5, Color(0.9, 0.97, 1.0), 0.5, 1.2, 1.4)
		"air":
			battle.air(Vector3(e[2], e[3], e[4]), e[5], e[6], e[7], magic)
		"snowcloak":
			magic.snowcloak(Vector3(e[1], e[2], e[3]), e[4], e[5], e[6])
		"tailwind":
			if avatars.has(int(e[1])) and avatars.has(int(e[2])):
				magic.tailwind(avatars[int(e[1])], avatars[int(e[2])])
		"helper_end":
			battle.helper_end(e)
		"lance":
			fx.lance(int(e[1]), Vector3(e[2], e[3], e[4]), Vector3(e[5], e[6], e[7]))
			sound.play("throw", Vector3(e[2], e[3], e[4]), 3.0)
		"lance_end":
			fx.lance_end(int(e[1]), Vector3(e[2], e[3], e[4]))
			sound.play("shatter", Vector3(e[2], e[3], e[4]), 2.0)
		"sight":
			_on_sight(int(e[1]), e[2], e[3])
			for id: String in e[4]:
				if trove.chests.has(id):
					fx.beacon(trove.chests[id].pos, Color(1.0, 0.74, 0.36))
					hud.clue_marks.append([trove.chests[id].pos, 14.0])
		"skipping":
			jump_rings.hear(e[1], self)
		"chest_rise":
			trove.place([e[1]])
		"chests":
			trove.reset(e[1])
		"comes":
			var at := Vector3(e[2], e[3], e[4])
			stalker.comes(at, int(e[1]))
			if int(e[1]) == me:
				hud.toast("It has found you. Run, or get to the others" if roster.size() > 1 else "It has found you. Run", 6.0)
				rig.kick(0.4)
				_buzz(80)
			else:
				hud.toast(tr("Something has found %s") % _name_of(int(e[1])), 6.0)
				hud.pings.append({"who": int(e[1]), "at": _where(int(e[1])), "kind": &"danger", "name": _name_of(int(e[1])), "left": 9.0})
		"lost":
			_set_lost(int(e[1]))
			if e.size() > 2 and int(e[2]):
				var missing := e.size() > 3 and int(e[3])
				hud.toast("Three of you are together, and the night begins. The compass shows the others" if missing else "You have all found each other. The night can begin", 6.0)
				sound.ui("bell", -4.0)
				_buzz(60)
		"hands":
			hud.toast("Both dials are right. Now one of you at each dial", 6.0)
			sound.ui("clue", -8.0, 0.9)
		"met":
			if me in [int(e[1]), int(e[2])]:
				hud.toast(tr("You found %s") % _name_of(int(e[2]) if int(e[1]) == me else int(e[1])), 4.0)
				sound.ui("clue", -8.0, 1.2)
				_buzz(30)
		"pack":
			var where := Vector3(e[1], e[2], e[3])
			if where.distance_to(player.view_position) < 70.0:
				hud.toast("They are coming for you. Stay close together" if roster.size() > 1 else "They are coming for you", 5.0)
				hud.pings.append({"who": -1, "at": where + Vector3.UP, "kind": &"danger", "name": tr("Enemies"), "left": 8.0})
				sound.play("howl", where, 14.0, 0.7)
				_buzz(40)
		"pack_over":
			if int(e[1]) and _fought:
				hud.toast("That was the last of them", 4.0)
				sound.ui("clue", -8.0, 0.8)
			_fought = false
		"stirs":
			if stalker.stirs(Vector3(e[1], e[2], e[3]), player.view_position):
				hud.toast("Something blind is near. Stand still. It hunts by sound", 7.0)
				_buzz(40)
		"hears":
			var where := Vector3(e[1], e[2], e[3])
			stalker.hears(where)
			if where.distance_to(player.view_position) < 40.0:
				hud.toast("It heard something", 2.2)
				rig.kick(0.25)
				_buzz(60)
		"goes":
			stalker.goes(Vector3(e[1], e[2], e[3]), e[4])
		"first":
			var word := ritual.heard(e, me, _name_of)
			if word != "":
				hud.toast(word, 5.0)
			if e[1] in ["wake", "kneel", "end"] and player.view_position.distance_to(world.landmarks.lake) < 90.0:
				rig.kick(0.6)
				_buzz(120)
		"flame":
			_on_flame(int(e[1]), e[2], int(e[3]))
		"held":
			stalker.close(int(e[1]), e.slice(2))
			if int(e[1]) == me:
				rig.snap()
				veil.color = Color(Look.INK, 1.0)
				create_tween().tween_property(veil, "color:a", 0.0, 1.4)
				hud.toast(tr("You're trapped. Read the signs to the others"), 9.0)
			else:
				hud.toast(tr("%s is trapped in a ring of ice. Find it") % _name_of(int(e[1])), 8.0)
				_buzz(60)
		"sign":
			stalker.sign(int(e[1]), int(e[2]), int(e[3]) == 1)
			if int(e[3]) == 0:
				hud.toast(tr("Wrong stone. Start again"), 4.0)
		"cracks":
			stalker.cracks(e[1])
		"freed":
			stalker.open()
			hud.toast(tr("You are free") if int(e[1]) == me else tr("%s is free") % _name_of(int(e[1])), 5.0)
		"chest_at":
			trove.at(e[1], int(e[2]), e[3], e[4], int(e[5]))
		"chest_open":
			trove.opened(e[1], int(e[2]) == 1)
		"relic":
			trove.emptied(e[4], int(e[5]) == 1)
			if avatars.has(int(e[1])) and trove.chests.has(e[4]):
				_pack("res://assets/models/relics/%s.glb" % e[2], trove.chests[e[4]].pos + Vector3.UP * 0.45, int(e[1]))
			var found: String = tr(Kit.RELICS[e[2]].name)
			if int(e[1]) == me:
				var now := hud.relics.duplicate()
				now.erase(e[3])
				now.append(e[2])
				_carry(now)
				hud.toast("%s. %s" % [found, tr(Kit.RELICS[e[2]].text)], 6.0)
				sound.ui("seal", -8.0, 1.3)
			else:
				hud.toast(tr("%s now has the %s") % [_name_of(int(e[1])), found])
		"bloom":
			magic.bloom(int(e[2]), Vector3(e[3], e[4], e[5]), e[6], true)
		"bloom_end":
			magic.bloom_end(int(e[1]))
		"veil":
			magic.veil(Vector3(e[2], e[3], e[4]), e[5])
		"thread":
			magic.thread(int(e[1]), e[2])
		"seal":
			if magic.threading(me) == e[1] or world.seals.has(e[1]) and player.view_position.distance_to(world.seals[e[1]].pos) < 20.0:
				hud.seal_progress(e[2])
		"opened":
			magic.open_seal(e[1])
			if e[1] == "sanctuary":
				cavern.unlock()
			hud.toast("The seal gives way")
			rig.kick(0.3)
		"pass":
			_on_pass(int(e[1]), e[2] == 1, float(e[3]))
		"din":
			cavern.din = e[1]
			if cavern.here and cavern.din > 0.12:
				hud.seal_progress(cavern.din)
		"ear":
			var word := cavern.listen(int(e[1]))
			if word != "":
				hud.toast(word, 3.5)
			if cavern.here and cavern.ear == Cavern.Ear.AWAKE:
				rig.kick(0.6)
				_buzz(120)
		"kindle":
			cavern.kindled(int(e[2]))
			if cavern.here:
				hud.toast(tr("%d of %d") % [e[3], Grotto.BOWLS.size()])
		"snuff":
			cavern.snuffed(int(e[1]))
		"hollow":
			cavern.hollow()
			if cavern.here:
				hud.toast("The door is opening. It's still asleep")
				rig.kick(0.25)
		"hushed":
			if int(e[1]) == me:
				hud.toast("From now on, the Still Ones take longer to notice you", 7.0)
		"ride":
			var a: Variant = creatures.animals.get(int(e[2]))
			if a != null:
				creatures.release(int(e[1]))
				a.rider = int(e[1])
				fx.puff(a.node.position + Vector3.UP, 14, 2.5, 0.3)
				kinship._voice(a)
				if int(e[1]) == me:
					var winged: bool = Beasts.TABLE[a.kind].has("flies")
					if input.pad_mode:
						hud.toast(tr("%s to take off, %s to get off") % [PadNames.word("A"), PadNames.word("B")] if winged else tr("%s to get off") % PadNames.word("B"))
					else:
						hud.toast(("Space to take off, C to get off" if winged else "C to get off") if not input.touch_mode else ("Jump to take off" if winged else "Press Slide to get off"))
					kinship.climbed(a.kind, input.touch_mode, input.pad_mode)
		"unride":
			creatures.release(int(e[1]))
		"echo":
			var line := WorldBuilder.points(world.memories.get(e[1], []))
			if not line.is_empty() and line[0].distance_to(player.view_position) < 60.0:
				magic.echo(e[1], e[2])
				hud.caption(e[3], 11.0)
				screens.overheard("An echo", e[3])
		"mark":
			_on_mark(int(e[1]), StringName(e[2]), Vector3(e[3], e[4], e[5]))
		"way":
			if e.size() > 4:
				_ways[int(e[1])] = Vector3(e[2], e[3], e[4])
			else:
				_ways.erase(int(e[1]))
			sound.ui("ui", -10.0, 1.2)
		"secret":
			var found := tr("%d of %d") % [e[2], e[3]]
			hud.toast(tr("%s found something left behind. %s") % [tr("You") if int(e[1]) == me else _name_of(int(e[1])), found])
			sound.ui("clue", -8.0, 0.8)
		"rise":
			_creature_sound(int(e[1]), "stone", 8.0, 30.0)
		"breach":
			_creature_sound(int(e[1]), "breach", 14.0, 160.0)
		"howl":
			_creature_sound(int(e[1]), "howl", 6.0, 20.0)
		"befriend":
			if int(e[1]) == me:
				if not hud.in_danger:
					hud.toast("It isn't afraid of you")
				sound.ui("clue", -8.0, 1.2)
		"escaped":
			hud.toast(tr("%s made it through") % _name_of(int(e[1])))


## Somebody went down into the cave, came up, or was blown back to where they came in.
func _on_pass(who: int, down: bool, yaw: float) -> void:
	if who != me:
		if avatars.has(who):
			fx.puff(avatars[who].position + Vector3.UP, 24, 3.0, 0.5, Color(0.93, 0.96, 1.0), 0.4, 0.5, 1.2)
		return
	input.yaw = yaw
	input.pitch = -0.04
	rig.snap()
	var blown := down and cavern.here
	veil.color = Color(0.88, 0.95, 1.0, 1.0) if blown else Color(Look.INK, 1.0)
	create_tween().tween_property(veil, "color:a", 0.0, 1.5).set_trans(Tween.TRANS_SINE).set_delay(0.25)
	if blown:
		rig.kick(0.6)
		sound.ui("veil", 0.0, 0.6)
	elif down:
		sound.ui("bell", -8.0, 0.5)
		hud.arrive("The Serpent's Sanctuary")
		get_tree().create_timer(2.5).timeout.connect(func() -> void: hud.toast("Walk softly. Something is asleep", 6.0))


## Changes the air when the player is somewhere else than a moment ago, and leaves out the valley while nobody can see it.
func _go_under() -> void:
	var under := _started and Grotto.below(player.view_position) and cavern.ready_to_enter()
	if under == sky.under:
		return
	if under:
		sky.underground(Grotto.data().air.merged(Cavern.AIR, true), Grotto.data().shaft.merged({"energy": 0.55}, true), Grotto.AT.y)
	else:
		sky.underground({}, {}, 0.0)
	for n: Node3D in [world.root, creatures, whale, vapour, procession, effigies]:
		n.visible = not under
	_mark_goal()


## Where the goal is, and how near somebody has to be before the mark on it goes out. What has to be found is marked itself, until its own
## glimmer is bright, or until they stand beside him if it is somebody: the house he lies by only leads people to the house.
static func goal_at(marker: String, sought: String, landmarks: Dictionary, spots: Dictionary) -> Array:
	if not landmarks.has(marker):
		return [Vector3.INF, 18.0]
	var at: Vector3 = landmarks[marker]
	if spots.has(sought):
		var lies := Vector3(spots[sought][0], spots[sought][1], spots[sought][2])
		if lies.distance_to(at) < 40.0:
			return [lies, 10.0 if sought.begins_with("clue") else 4.0]  # a clue has a glimmer of its own
	return [at, 18.0]


func _mark_goal() -> void:
	var goal := goal_at(case_state.get("marker", ""), case_state.get("sought", ""), world.landmarks, world.spots)
	map.goal = goal[0]
	_goal_close = goal[1]
	_lead()


## The mark on the goal. With a wall in between it is on the door: somebody who doesn't know the house runs into the wall.
func _lead() -> void:
	hud.marker = Vector3.INF
	hud.marker_door = false
	if map.goal == Vector3.INF or hud.lost or sky.under:
		return
	var door := Lamps.door(world.rooms, player.view_position + Vector3.UP, map.goal + Vector3.UP * 0.4)
	hud.marker_door = door != Vector3.INF
	hud.marker = door + Vector3.UP * 1.5 if hud.marker_door else map.goal + Vector3.UP * (5.0 if _goal_close > 10.0 else 2.2)
	hud.marker_close = 0.5 if hud.marker_door else _goal_close


var _goal_close := 18.0

const LOST := "Find the others. They’re out here somewhere"


## Scattered over the valley (1), still so after a long time and therefore shown on the compass (2), or together (0).
func _set_lost(how: int) -> void:
	hud.lost = how == 1
	if how == 1:
		hud.toast("Hold the eye and choose Gather here to show the others where you are" if input.touch_mode else "Point with Gather here to show the others where you are", 9.0)
	elif how == 2:
		hud.toast("The compass now shows where the others are", 6.0)
	if case_state.has("text"):
		_on_objective(case_state)
	if how == 2:
		hud.set_objective(tr(LOST))


func _on_objective(m: Dictionary) -> void:
	var before: String = case_state.get("stage", "")
	if before != "" and (m.relay and not case_state.get("relay", false) or m.stage == "pass" and before != "pass"):
		creatures.heed(world.landmarks.relay + Vector3.UP * 8.0, 60.0)  # they all turned their heads at once
	case_state = m
	_ice_scene.visible = m.get("body", true)
	if world.spots.has("body"):
		vapour.signal_at(_spot("body") + Vector3(1.1, 0.0, 0.7), m.get("sought", "") == "body")
	for key: String in m.get("traces", {}):
		world.spots[key] = m.traces[key]
		if not spot_nodes.has(key) and PROPS.has(key):
			_place_prop(key)
	open_spots = m.open
	hud.set_objective(tr(LOST) if hud.lost else m.text)
	_mark_goal()
	magic.light_trail(m.marker)
	map.objective = m.text
	sky.change(options.get("sky", "night" if ritual.state != Ritual.QUIET else m.weather), before == "")
	_refresh_props()
	if before != "" and before != m.stage:
		sound.ui("bell", -6.0)
	if screens.current == "console" and m.relay:
		screens.close()


## What somebody finds goes into their rucksack, and everybody sees it go. Without a model it is a folded paper.
func _pack(model: String, from: Vector3, who: int) -> void:
	var thing := Node3D.new()
	if model != "":
		var inside: Node3D = (load(model) as PackedScene).instantiate()
		thing.add_child(inside)
		WorldBuilder.paint(inside, model.get_file().get_basename())
	else:
		var paper := MeshInstance3D.new()
		var sheet := BoxMesh.new()
		sheet.size = Vector3(0.17, 0.012, 0.23)
		paper.mesh = sheet
		var ink := StandardMaterial3D.new()
		ink.albedo_color = Color("e9dcc0")
		ink.roughness = 1.0
		paper.material_override = ink
		thing.add_child(paper)
	add_child(thing)
	thing.global_position = from
	thing.rotation = Vector3(0.7, avatars[who].rotation.y, 0)
	avatars[who].put_away(thing)


func _on_fact(m: Dictionary) -> void:
	var known: bool = screens.facts.has(m.id) and not screens.facts[m.id].shared
	var fresh := screens.add_fact(m)
	hud.unshared = screens.unshared()
	_refresh_props()
	if _restoring or not _started or m.category == "orm":  # earned by everyone, the rings announce it
		return
	if fresh and avatars.has(int(m.finder)):
		_pack("", avatars[int(m.finder)].global_position + Basis(Vector3.UP, avatars[int(m.finder)].rotation.y) * Vector3(0, 0.75, 0.55), int(m.finder))
	if fresh and (int(m.finder) == me or not m.shared) and Time.get_ticks_msec() - _boot_ms > 0 and _recent_act("examine", "ask"):
		_release_for_ui()
		var page := [m.title, m.text, m.category, "" if m.shared else m.id]
		if screens.current == "dialogue":
			screens.later = page
		else:
			screens.read.callv(page)
		sound.ui("echo" if m.category == "corroboration" else "clue", -4.0)
	elif fresh and m.shared:
		hud.toast(tr("%s showed you: %s") % [_name_of(int(m.finder)), m.title])
		sound.ui("clue", -8.0)
	elif known and m.shared:
		hud.toast(tr("Shared with everyone: %s") % m.title)


func _on_vote(m: Dictionary) -> void:
	if m.open:
		screens.vote(m, int(m.by) == me, _name_of(int(m.by)))
		if screens.current == "vote":
			_release_for_ui()
		elif m.need > 1:
			hud.toast(tr("%d of %d agree") % [m.yes, m.need], 8.0)
		return
	screens.vote_over()
	match m.result:
		"rejected":
			hud.toast("The party isn't convinced")
		"wrong":
			_release_for_ui()
			screens.read("That doesn't hold up", m.text + ("\n\n" + tr("You can try once more.") if m.left == 1 else ""))
		_:
			_release_for_ui()
			screens.read(m.title, m.text)
			sound.ui("wake", 0.0)


var _asked := ["", ""]  # the last thing tried: on what, and what


func _on_refused(code: String) -> void:
	var text: String = {"locked": "It won't work until the relay is running", "range": "Too far away", "too_early": "Not yet", "cooldown": "Wait a moment", "resting": "It is still ringing. Try another", "taken": "Somebody else got there first",
		"not_yours": "You don't have that", "wary": "It doesn't trust you yet. Come closer slowly", "mounted": "Get off first", "lamp": "Light your lantern first"}.get(code, "")
	if code == "locked" and _asked[0] in Grotto.spots(world):
		text = "It won't open"
	elif code == "taken" and _asked[1] == "propose":
		text = "There is already an accusation to vote on"
	if text != "":
		hud.toast(text, 2.0)


func _on_shot(who: int, end: Vector3, hit: int, id: int) -> void:
	var from := _where(who) + Vector3.UP * 1.3
	if avatars.has(who):
		from = Aim.muzzle(get_world_3d().direct_space_state, from, avatars[who].muzzle_position())
		if who != me:
			avatars[who].attack(id)
			_weapon_sound(id, from, 1.0, 0.0)
			fx.tracer(from, end, id == 1)
			fx.muzzle(id, from, from.direction_to(end), 1.0)
	battle.shot_landed(from, end, hit, id)
	if hit >= 2:
		sound.play("hit_stone", end, 2.0, 1.25 if hit == 3 else 1.0)
		if who == me:
			_confirm(hit == 3)


## What one's own hits look and sound like at the edge of sight: a mark and a tick, lower for one that fell.
func _confirm(head: bool, kill := false) -> void:
	hud.hit_marker(head, kill)
	sound.ui("tick_kill" if kill else "tick_hit", -7.0 if kill else -11.0, randf_range(0.96, 1.04) * (1.3 if head else 1.0))


## Which weapon somebody has in the hand.
func _armed(id: int) -> int:
	return player.weapon.id() if id == me else (int(states[id][11]) if states.has(id) else 5)


func _blade_hit(who: int, at: Vector3) -> void:
	var bash: bool = battle._moves.get(who, 0) == Weapon.BASH
	sound.play("bash" if bash else "hit_stone", at, 3.0, 1.0 if bash else [0.8, 0.66, 0.98][clampi(_armed(who) - 5, 0, 2)])


## Your own blade went in: both stand still for a moment, and the hand feels it.
func _felt(h: Dictionary, hard: bool) -> void:
	rig.kick(0.3 if hard else 0.2)
	_buzz(30 if hard else 18)
	if Prefs.on("steady"):
		return
	var pause := 0.10 if hard else 0.06
	if avatars.has(me):
		avatars[me].catch_for(pause)
	if h.avatar is Avatar and h.avatar.visible:
		h.avatar.catch_for(pause)


func _weapon_sound(id: int, at: Vector3, power: float, volume: float, move := 0) -> void:
	if Weapon.KINDS[id].how == "melee":
		sound.play(["swing_axe", "swing_mace", "swing_sword"][clampi(id - 5, 0, 2)] + ("_heavy" if move in [Weapon.OVERHEAD, Weapon.PLUNGE] else ""), at, volume - 1.0, 1.15 if move == Weapon.THRUST else (0.85 if move == Weapon.BASH else 1.0))
		return
	var clip: String = ["shot_burst", "shot_rifle", "bow", "crossbow", "staff"][id]
	sound.play(clip, at, volume + (6.0 if id == 1 else 0.0), lerpf(1.25, 0.9, power) if id in [2, 4] else 1.0)


func _on_sight(who: int, spots: Array, still: Array) -> void:
	var at := _where(who)
	fx.ring(at, 60.0, Color(Look.GLACIER, 0.9), 1.6)
	sound.play("sight", at, 4.0)
	for key: String in spots:
		if world.spots.has(key) and not _known_spot(key):
			fx.beacon(_spot(key), Color(1.0, 0.86, 0.66))
			hud.clue_marks.append([_spot(key), 12.0])
	for id: float in still:
		var h: Variant = creatures.hostiles.get(int(id))
		if h != null:
			fx.beacon(h.avatar.position, Color(0.80, 0.36, 0.30), h.avatar)
	hud.remind()


## Somebody points. It is drawn where they pointed, on the compass and on the map, and it can be heard.
func _on_mark(who: int, kind: StringName, at: Vector3) -> void:
	if _muted.get(who, false) or not Hud.PINGS.has(kind):
		return
	for p in hud.pings.duplicate():
		if p.who == who:
			hud.pings.erase(p)
	hud.pings.append({"who": who, "at": at, "kind": kind, "name": _name_of(who), "left": 30.0 if hud.lost else 9.0})
	fx.beacon(at, Color(0.85, 0.3, 0.3) if kind == &"danger" else Color(Look.GLACIER), null, 30.0 if hud.lost else 8.0)
	sound.ui("clue" if kind != &"danger" else "notice", -10.0, 1.5 if kind == &"look" else 1.0)


func _on_hostile_state(_id: int, kind: String, state: int, at: Vector3) -> void:
	var near := at.distance_to(player.view_position)
	if kind == "drifter":
		if state == Hostile.State.WAKE:
			sound.play("gasp", at, 10.0, 0.45)
			if near < 40.0 and not _drifter_met:
				_drifter_met = true
				hud.toast("Something is after your light. Put it out, or shoot", 6.0)
		elif state == Hostile.State.CROUCH:
			sound.play("howl", at, 12.0, 1.7)
		elif state == Hostile.State.LEAP:
			sound.play("rush", at, 10.0, 1.3)
		return
	match state:
		Hostile.State.STALK:
			if near < 45.0 and _notice_wait <= 0.0:
				_notice_wait = 14.0
				sound.play("notice", at, 6.0)
		Hostile.State.WAKE:
			fx.puff(at + Vector3.UP * 1.3, 14, 1.6, 0.16, Color(0.9, 0.95, 1.0), 0.3, 0.5, 1.0)
			sound.play("ice_creak", at, 6.0, 1.2)
			if near < 50.0 and _notice_wait <= 6.0:
				_notice_wait = 12.0
				sound.play("wake", at, 6.0, 0.8 if kind == "warden" else 1.0)
		Hostile.State.WINDUP, Hostile.State.CROUCH:
			sound.play("throw", at, 4.0, 0.55)
		Hostile.State.SECOND, Hostile.State.THROW:
			sound.play("throw", at, 4.0, 0.7)
		Hostile.State.SLAM:
			sound.play("stone", at, 4.0, 1.7)
		Hostile.State.FAN:
			sound.play("throw", at, 4.0, 0.8)
		Hostile.State.STAGGER, Hostile.State.FLOORED:
			sound.play("ice_creak", at, 2.0, 1.4)


# --- local player -------------------------------------------------------------------------------------------------

func _on_local_fx(bits: int) -> void:
	if bits & PlayerMotor.FX_JUMP:
		Hud.remember("jump")
	if bits & PlayerMotor.FX_WINGS:
		Hud.remember("fly")
	if avatars.has(me):
		_show_fx(avatars[me], bits, player.motor.pos, true)


func _show_fx(a: Avatar, bits: int, at: Vector3, mine: bool) -> void:
	a.effect(bits)
	var v := 0.0 if mine else -4.0
	var bare := bits & (PlayerMotor.FX_JUMP | PlayerMotor.FX_LAND | PlayerMotor.FX_LAND_HARD | PlayerMotor.FX_SLIDE) and WorldBuilder.on_boards(world, at)
	if bits & PlayerMotor.FX_JUMP:
		if not bare:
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
		if bare:
			sound.play("step_wood_0", at, v - 4.0, 0.8)
		else:
			fx.puff(at, 10, 2.0, 0.24, Color(0.95, 0.94, 0.99), 0.5, 0.2)
			sound.play("land", at, v - 6.0)
	if bits & PlayerMotor.FX_LAND_HARD:
		if bare:
			sound.play("step_wood_1", at, v, 0.6)
		else:
			fx.puff(at, 26, 4.0, 0.42, Color(0.95, 0.94, 0.99), 0.45, 0.35, 0.9)
		sound.play("land", at, v + (-4.0 if bare else 2.0), 0.8)
		if mine:
			rig.kick(0.35)
	if bits & PlayerMotor.FX_SLIDE and not bare:
		fx.puff(at, 14, 3.0, 0.26, Color(0.95, 0.94, 0.99), 0.4, 0.2)


func _buzz(ms: int) -> void:
	if Prefs.on("buzz") and input.pad_mode:
		for pad in Input.get_connected_joypads():
			Input.start_joy_vibration(pad, 0.35, clampf(ms / 120.0, 0.2, 0.8), ms / 1000.0 + 0.06)
		return
	if Prefs.on("buzz") and OS.has_feature("mobile"):
		Input.vibrate_handheld(ms)


func _on_local_shot(from: Vector3, dir: Vector3, id: int, power: float) -> void:
	var kind: Dictionary = Weapon.KINDS[id]
	hud.fired()
	rig.kick(kind.kick * lerpf(0.5, 1.0, power))
	if kind.kick > 0.3:
		_buzz(25)
	_weapon_sound(id, player.view_position + Vector3.UP, power, 0.0, player.weapon.move)
	if kind.climb > 0.0:
		recoil.kick(kind.climb, kind.climb * 0.35 * (1.0 if player.weapon.shots * 5 % 7 > 2 else -1.0))
	if not avatars.has(me):
		return
	var a: Avatar = avatars[me]
	if kind.how == "melee" and player.weapon.move > Weapon.OVERHEAD:
		Hud.remember("dive" if player.weapon.move == Weapon.PLUNGE else "counter")
	a.attack(id, player.weapon.move, power)
	var muzzle := a.muzzle_position()
	match kind.how:
		"hit":
			var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + dir * kind.range, Config.LAYER_WORLD))
			var far: float = minf(from.distance_to(hit.position) if not hit.is_empty() else kind.range, creatures.first_on(from, dir))
			muzzle = Aim.muzzle(get_world_3d().direct_space_state, from, muzzle)
			fx.tracer(muzzle, from + dir * far, id == 1)
			fx.muzzle(id, muzzle, dir, 1.0)
		"melee":
			trail.follow(a)
		_:
			battle.shoot(from, muzzle, dir, id, power)
			fx.muzzle(id, muzzle, dir, power)


func _physics_process(_delta: float) -> void:
	if _started and net.state == NetClient.State.JOINED:
		_server_tick += 1.0
		PlayerMotor.moving_air = _air_now()
		player.tick(input, net, _render_tick())


func _render_tick() -> float:
	return maxf(_server_tick - Config.INTERP_TICKS, 0.0)


func _process(delta: float) -> void:
	_clock += delta
	_frames += 1
	if _frames == 3 and OS.has_feature("web"):
		JavaScriptBridge.eval("window.whiteoutReady&&window.whiteoutReady()", true)
	_notice_wait = maxf(_notice_wait - delta, 0.0)
	if _lost_for >= 0.0:
		_lost_for += delta
	if _lost_for > PATIENCE and _host == null and not screens.current in ["title", "gone"]:
		screens.reconnecting(false)
		_release_for_ui()
		screens.gone(func() -> void: _lost_for = 0.0)
	input.mouse_speed = 0.0024 * Prefs.num("sensitivity")
	input.touch_speed = 0.0052 * Prefs.num("sensitivity")
	input.invert_y = Prefs.on("invert_y")
	rig.steady = Prefs.on("steady")
	rig.blade = player.weapon.kind().how == "melee"
	rig.shake = Prefs.num("shake")
	sound.music_volume = Prefs.num("music")
	sound.ambience_volume = Prefs.num("ambience")
	touch.visible = _started and input.touch_mode and not input.pad_mode and not opening.visible and input.enabled and not player.downed and not screens.is_open() and not chatter.writing
	hud.set_process_input(not chatter.writing and (input.enabled or hud.connection != ""))
	hud.touch = input.touch_mode and not input.pad_mode
	hud.pad = input.pad_mode
	hud.on_glass = input.touch_mode
	input.at_hand = hud.prompt != ""
	map.touch = input.touch_mode
	chatter.touch = input.touch_mode
	opening.touch = input.touch_mode
	hud.visible = _started and not opening.visible and not screens.is_open()
	if hud.visible and not _shared_out and case_state.get("split", false):
		_shared_out = true
		hud.toast("You each have your own task. Show each other what you find", 7.0)
	hud.roof = chatter.foot() / hud.scale.y
	chatter.ceiling = hud.words_end()
	chatter.beside = 262.0 if input.touch_mode and not player.downed else 34.0
	chatter.caption = Rect2(hud.caption_box.position * hud.scale, hud.caption_box.size * hud.scale) if hud.visible else screens.talking()
	round_map.stand(hud)
	chatter.visible = _started and not opening.visible and (not screens.is_open() or screens.current == "dialogue")
	screens.touch = input.touch_mode
	if _started and input.enabled and not player.downed and not opening.visible and not screens.later.is_empty():
		screens.hand_over()
		if screens.is_open():
			_release_for_ui()
	_update_safe_area()
	_keep_in -= delta
	if _keep_in <= 0.0:
		_keep_in = KEEP_EVERY
		if net.state == NetClient.State.JOINED:
			_remember_seat()
			_keep_night()

	sky.update(delta)
	fx.weather(delta, sky.wind, sky.snow)
	fx.night = sky.darkness()
	fx.shelter(world.rooms, rig.camera.global_position)
	fx.update(delta)
	if _started and player.ready_to_play:
		player.update_view(delta)
		_lead()
		_aim_assist(delta)
		_look_on(delta)
		if opening.visible:
			opening.frame(delta, self)
		_update_avatars(delta)
		if not opening.visible:
			jump_rings.update(self)
			_update_hud()
			opening.tell_chapter(self)
			opening.step_windows(delta, self)
		if input.bot != null:
			input.bot.at = player.motor.pos
			input.bot.flying = player.motor.flying
	elif _company.get("open", false):
		_gather(delta)
	else:
		var from: Vector3 = world.spawns[0].origin + Vector3(4, 6, 10)
		rig.orbit(delta, world.landmarks.lake + Vector3(-12, 16, -60), from, _clock)
	creatures.update(delta, _render_tick(), rig.camera.global_position, player.view_position + Vector3.UP * 1.5 if _started else Vector3.INF)
	Footing.eye = rig.camera.global_position
	Footing.ahead = -rig.camera.global_basis.z
	Footing.wind = sky.wind
	magic.moving_air(PlayerMotor.moving_air.filter(func(c: Array) -> bool: return c[1] == 13.0))
	whale.update(_render_tick() / Config.TICK_RATE, sky.now)
	vapour.attend(whale)
	vapour.update(sky.wind, sky.now, delta)
	battle.update(delta, _render_tick())
	if _started:
		procession.update(rig.camera, player.view_position)
		effigies.update(delta, rig.camera, player.view_position)
		_mind_the_edge()
	_go_under()
	cavern.update(delta, player.view_position if _started else rig.camera.global_position)
	trove.update(delta, rig.camera)
	ritual.update(delta)
	hud.busy = trove.busy() + ritual.busy()
	var doing := ritual.line()
	if doing != "":
		hud.objective = doing  # counts down, so it doesn't announce itself afresh every second
	elif _was_doing:
		hud.set_objective(case_state.get("text", ""))
	if (doing != "") != _was_doing:
		_was_doing = doing != ""
		if doing != "" and case_state.has("weather"):
			sky.change(options.get("sky", "night"))  # the storm holds its breath while the First is up
		elif ritual.state == Ritual.QUIET and case_state.has("weather"):
			sky.change(options.get("sky", case_state.weather))
		hud.remind()
	if ritual.state == Ritual.KNEELING:  # the choice is theirs, so what it is stays there to be read
		if not _was_kneeling:
			hud.remind()
		hud.hold_objective()
	_was_kneeling = ritual.state == Ritual.KNEELING
	stalker.steady = rig.steady
	var voice := stalker.update(delta, _render_tick(), rig.camera)
	if voice != "" and not hud.mates.is_empty():
		hud.caption(tr(voice), 3.5, stalker.double_of if stalker.double_of != "" else String(hud.mates[0].name))  # in the voice of somebody you know
	sky.fear = move_toward(sky.fear, 0.0 if screens.current == "ending" else stalker.fear(), delta * 0.45)
	sky.fear_at = stalker.whereabouts()
	hud.held_at = stalker.middle if stalker.held >= 0 and stalker.held != me else Vector3.INF
	hud.held_name = _name_of(stalker.held) if stalker.held >= 0 else ""
	hud.signs = stalker.order
	hud.signs_got = stalker.got
	hud.needle = trove.closest_shut(player.view_position) if hud.relics.has("compass") else Vector3.INF
	magic.update(delta, _hand_of, _started and player.motor.flying)
	_update_suspects(delta)
	_update_glints()
	_update_sound(delta)
	_report(delta)


var _company := {"open": false}
var _ways := {}  # player -> their waypoint
var _muted := {}  # player -> true
var _watching := -1
var _seen_in := 0.0
var _height := 0.0
var _last_cast := 0
var _clicked := false


## Broad shoulders or a shield between the lens and the face of whoever you are talking to.
func _in_the_way(feet: Vector3) -> bool:
	if _talking == "" or not suspects.has(_talking) or Prefs.on("steady"):
		return false
	var from := rig.camera.global_position
	var near := Geometry2D.get_closest_point_to_segment(Vector2(feet.x, feet.z), Vector2(from.x, from.z), Vector2(suspects[_talking].position.x, suspects[_talking].position.z))
	return near.distance_to(Vector2(feet.x, feet.z)) < (0.5 if avatars[me].character == "courier" else 0.3)


## The camera: over your shoulder, over it at whoever you are talking to, or on somebody still standing while you are not.
func _look_on(delta: float) -> void:
	if player.downed and avatars.has(_watching) and int(states[_watching][9]) & 16 == 0:
		var m := PlayerMotor.MotorState.new()
		m.vel = Vector3.ZERO
		rig.follow(delta, avatars[_watching].position, input, m)
		return
	_watching = -1
	if _talking != "" and suspects.has(_talking) and not Prefs.on("steady"):
		rig.converse(delta, player.view_position, suspects[_talking].position)
		return
	rig.follow(delta, player.view_position, input, player.motor)


func _to_watch() -> Array:
	return tracks.keys().filter(func(id: int) -> bool: return avatars.has(id) and states.has(id) and int(states[id][9]) & 16 == 0)


func _watch_next() -> void:
	var up := _to_watch()
	_watching = up[(up.find(_watching) + 1) % up.size()] if not up.is_empty() else -1


## The lobby: everybody who has come, side by side, looking out over the valley.
func _gather(delta: float) -> void:
	var here: Array = _company.people.map(func(p: Array) -> int: return int(p[0])).filter(func(id: int) -> bool: return avatars.has(id))
	var at := world.spawns[0]
	var ahead := -at.basis.z
	var side := at.basis.x
	for i in here.size():
		var a: Avatar = avatars[here[i]]
		var place := at.origin + side * (i - (here.size() - 1) * 0.5) * 1.25 + ahead * (0.25 if i % 2 == 0 else -0.15)
		a.visible = true
		a.position = Vector3(place.x, at.origin.y, place.z)
		var facing := atan2(ahead.x, ahead.z) - (i - (here.size() - 1) * 0.5) * 0.16
		a.drive(delta, Avatar.motion(Vector3.ZERO, facing))
		a.footing.gaze = rig.camera.global_position
		a.lantern(delta, i == 0, 1.0)
	var window := get_viewport().get_visible_rect().size
	# The stories lie on the left and the chat on the right, so a full party stands further off and between them.
	var crowd := clampf(here.size() - 2.0, 0.0, 3.0) / 3.0
	var aside := lerpf(0.9, -0.12, crowd)
	rig.regard(at.origin + ahead * lerpf(5.6, 9.9, crowd) * maxf(1.0, 1.85 * window.y / window.x) - side * (aside + sin(_clock * 0.17) * 0.3) + Vector3.UP * 1.5, at.origin + Vector3.UP * lerpf(0.62, 0.8, crowd) - side * aside, 42.0)


func _on_setting(key: String) -> void:
	match key:
		"quality":
			var q := int(options.get("quality", -1)) if options.has("quality") else int(Prefs.values.quality) - 1
			quality.fixed = q >= 0
			if q >= 0:
				quality.set_level(q)
		"blood":
			battle.blood = int(Prefs.values.blood)
		"sounds":
			AudioServer.set_bus_volume_linear(0, 1.0)
			sound.effects_volume = Prefs.num("sounds")
		"language":
			_act("self", "lang", Prefs.language())


var _drawing := false
var _drip := {}


var _bleeds := {}


## A deep wound has opened, or been bound; `by` is the friend who helped, or -1.
func _bleed(id: int, on: bool, by: int) -> void:
	if on:
		_bleeds[id] = true
		if id == me:
			hud.bound = 0
			hud.toast(tr("You're bleeding, and they can follow the trail. Stand still to bandage it"), 7.0)
			sound.play("hurt", player.motor.pos, 0.0, 0.7)
			_buzz(90)
		else:
			hud.toast(tr("%s is bleeding. Stand beside them to help") % _name_of(id), 5.0)
	elif _bleeds.erase(id):
		if id == me:
			hud.bound = -1
			if by > -2:
				hud.toast(tr("%s bandaged your wound") % _name_of(by) if by >= 0 else tr("Your wound is bandaged"))
		elif by == me:
			hud.toast(tr("You bandaged the wound"))


func _bind_sound(id: int) -> void:
	if id == me or _where(id).distance_to(player.motor.pos) < 6.0:
		sound.play("draw", _where(id), -8.0, 0.7)


## Someone badly hurt leaves a trail as they go, and it is theirs to be followed by.
func _bleeding(id: int, at: Vector3, hp: float, who: int) -> void:
	avatars[id].wounded = clampf(1.0 - hp / (float(Kit.of(who, "hp")) * 0.45), 0.0, 1.0) if hp > 0.0 else 0.0
	if hp <= 0.0 or not _bleeds.has(id):
		return
	var last: Vector3 = _drip.get(id, Vector3.INF)
	if last == Vector3.INF or last.distance_to(at) > 1.1 + hp * 0.03:
		_drip[id] = at
		battle.drip(at)


## The friend `id` is helping up, or null: the nearest one who is down, as long as the helper stands still.
func _tended(id: int, at: Vector3, vel: Vector3) -> Avatar:
	if not states.has(id) or int(states[id][9]) & 2048 == 0 or Vector2(vel.x, vel.z).length() > 0.6:
		return null
	var best: Avatar = null
	for other: int in avatars:
		if other != id and states.has(other) and int(states[other][9]) & 16 and avatars[other].visible:
			if best == null or avatars[other].position.distance_to(at) < best.position.distance_to(at):
				best = avatars[other]
	return best if best != null and best.position.distance_to(at) < 4.0 else null


func _update_avatars(delta: float) -> void:
	var m := player.motor
	if avatars.has(me):
		var a: Avatar = avatars[me]
		a.position = player.view_position
		var tends := tending.place(me, a.position, player.view_facing, m.vel, _tended(me, a.position, m.vel), delta)
		a.position = tends[0]
		_seat(a, me, m.mount, delta, a.position - player.lag(), m.vel, player.view_facing, m.grounded, m.flying)
		magic.skim(me, a.position, m.vel, m.skim, sky.darkness())
		a.drive(delta, {"vel": tends[2], "facing": tends[1], "helps": tends[3], "turn": m.turn, "grounded": m.grounded or m.coyote > 3, "sliding": m.sliding, "flying": m.flying,
			"windrun": m.windrun, "dash": m.dash > 0, "aiming": input.aiming(), "downed": player.downed, "pitch": input.pitch, "flaring": m.flaring,
			"weapon": player.weapon.id(), "spare": player.weapon.ids[1 - player.weapon.slot], "drawn": player.weapon.drawn(), "guard": player.weapon.blocking(), "reload": player.weapon.reload > 0, "mount": m.mount, "thread": magic.threading(me) != "", "talking": _talking != "", "angel": m.angel > 0})
		if player.weapon.drawn() > 0.0 and not _drawing:
			sound.play("draw" if player.weapon.id() == 2 else "thread", a.position + Vector3.UP, -8.0, 1.0 if player.weapon.id() == 2 else 1.8)
		_drawing = player.weapon.drawn() > 0.0
		if _drawing and player.weapon.id() == 4:
			battle.charge(me, a.muzzle_position(), player.weapon.drawn())
		_bleeding(me, a.position, hud.hp, m.who)
		a.lantern(delta, states.has(me) and int(states[me][9]) >> 18 & 1 != 0, sky.darkness())
		_lie(a, delta, m.angel > 0)
		_press(a, me, m.vel, player.view_facing, m.grounded, m.sliding, m.flying, m.mount != 0)
		_breathe(a, delta, m.vel.length())
		# Too close to a wall the camera would sit inside the player's own head.
		var head := a.mouth() if m.mount else a.position + Vector3.UP * 1.4
		a.visible = rig.camera.global_position.distance_to(head) > (1.15 if a.character == "courier" else 0.75) and not _in_the_way(a.position)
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
		var tends := tending.place(id, a.position, now[1], now[2][0], _tended(id, a.position, now[2][0]), delta)
		a.position = tends[0]
		_seat(a, id, Beasts.from_flags(bits), delta, a.position, now[2][0], now[1], bits & 1 != 0, bits & 128 != 0)
		if a.position.distance_squared_to(rig.camera.global_position) < 60.0 * 60.0:
			magic.skim(id, a.position, now[2][0], bits >> 19 & 15, sky.darkness())
		a.drive(delta, {"vel": tends[2], "facing": tends[1], "helps": tends[3], "grounded": bits & 1 != 0, "sliding": bits & 4 != 0, "flying": bits & 128 != 0,
			"windrun": bits & 256 != 0, "dash": bits & 512 != 0, "aiming": bits & 8 != 0, "downed": bits & 16 != 0, "pitch": now[2][1],
			"weapon": now[2][3], "drawn": now[2][4], "turn": now[2][5], "guard": bits >> 17 & 1 != 0, "reload": bits & 64 != 0, "mount": Beasts.from_flags(bits),
			"thread": bits >> 16 & 1 != 0, "flaring": bits >> 23 & 1 != 0, "angel": bits >> 24 & 1 != 0})
		if now[2][4] > 0.0 and now[2][3] == 4 and a.visible:
			battle.charge(id, a.muzzle_position(), now[2][4])
		a.lantern(delta, bits >> 18 & 1 != 0, sky.darkness())
		_lie(a, delta, bits >> 24 & 1 != 0)
		_press(a, id, now[2][0], now[1], bits & 1 != 0, bits & 4 != 0, bits & 128 != 0, Beasts.from_flags(bits) != 0)
		_breathe(a, delta, now[2][0].length())
		if bits & 1:
			_bleeding(id, a.position, float(states[id][10]), Kit.by_model(a.character))




## What a body does to the snow besides walking on it: a furrow where it slides, two fine lines where wing tips brush it, a hollow where it comes down.
func _press(a: Avatar, id: int, vel: Vector3, facing: float, grounded: bool, sliding: bool, flying: bool, riding: bool) -> void:
	var fell: float = a.get_meta(&"fell", 0.0)
	a.set_meta(&"fell", minf(vel.y, fell) if not grounded else 0.0)
	var landed := grounded and fell < -7.0 and not riding
	var low := flying and not riding and vel.length() > 5.0
	if not (landed or low or (sliding and grounded and not riding)) or a.position.distance_to(rig.camera.global_position) > 45.0:
		for part: String in ["body", "left", "right"]:
			fx.lift([id, part])
		return
	var hit := get_world_3d().direct_space_state.intersect_ray(
		PhysicsRayQueryParameters3D.create(a.position + Vector3.UP * 0.4, a.position + Vector3.DOWN * (WING_REACH if low else 0.6), Config.LAYER_WORLD))
	if hit.is_empty() or WorldBuilder.wet(world, hit.position) or WorldBuilder.on_boards(world, hit.position):
		for part: String in ["body", "left", "right"]:
			fx.lift([id, part])
		return
	var ice := (hit.collider as Node).is_in_group(&"ice")
	if landed and not ice:
		fx.hollow(hit.position, hit.normal, clampf(0.30 - fell * 0.012, 0.34, 0.62), clampf(-fell * 0.010, 0.08, 0.20))
	if low:
		var right := Vector3(cos(facing), 0, -sin(facing))
		right = (right - hit.normal * right.dot(hit.normal)).normalized() * WING_SPAN
		fx.furrow([id, "left"], hit.position - right, hit.normal, 0.035, 0.05, 0.3 if ice else 1.0)
		fx.furrow([id, "right"], hit.position + right, hit.normal, 0.035, 0.05, 0.3 if ice else 1.0)
	elif sliding and grounded:
		fx.furrow([id, "body"], hit.position, hit.normal, 0.05 if ice else 0.19, 0.03 if ice else 0.11, 0.35 if ice else 1.0)


## Lying in the snow, arms and legs going, and what that leaves.
func _lie(a: Avatar, delta: float, lies: bool) -> void:
	var it: SnowAngel = a.get_meta(&"angel") if a.has_meta(&"angel") else null
	if it == null:
		if not lies:
			return
		it = SnowAngel.upon(a.skeleton)
		a.set_meta(&"angel", it)
	it.advance(delta, lies)
	if not lies or it.age < 0.35 or a.position.distance_to(rig.camera.global_position) > 45.0:
		return
	var hips := a.skeleton.global_transform * a.skeleton.get_bone_global_pose(a.skeleton.find_bone("hips")).origin
	var neck := a.skeleton.global_transform * a.skeleton.get_bone_global_pose(a.skeleton.find_bone("neck")).origin
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(hips + Vector3.UP * 0.6, hips + Vector3.DOWN * 0.8, Config.LAYER_WORLD))
	if hit.is_empty() or WorldBuilder.wet(world, hit.position) or WorldBuilder.on_boards(world, hit.position):
		return
	fx.angel(hit.position, hit.normal, atan2(neck.x - hips.x, neck.z - hips.z), it.most)
	if randf() < delta * 7.0:
		for bone: String in ["hand_l", "hand_r"]:
			fx.puff(a.skeleton.global_transform * a.skeleton.get_bone_global_pose(a.skeleton.find_bone(bone)).origin, 3, 0.7, 0.07, Color(0.95, 0.94, 0.99), 0.5, 0.1, 0.5)


## Warm breath in the cold: slow when standing, quick after a run.
func _breathe(a: Avatar, delta: float, speed: float) -> void:
	var left: float = a.get_meta(&"breath", 1.0) - delta * (1.0 + speed * 0.22)
	if left <= 0.0:
		left = 3.4
		if a.visible and a.position.distance_to(rig.camera.global_position) < 14.0:
			fx.puff(a.mouth(), 4, 0.35, 0.07, Color(1, 1, 1, 0.32), 0.4, 0.02, 1.1)
	a.set_meta(&"breath", left)


## Puts the animal under its rider, or takes it away again.
func _seat(a: Avatar, id: int, mount: int, delta: float, at: Vector3, vel: Vector3, facing: float, grounded: bool, flying: bool) -> void:
	if mount == 0:
		if a.steed != null:
			a.steed = null
			creatures.release(id)
		return
	var steed := creatures.steed_of(id, mount, at)
	if steed.is_empty():
		a.steed = null
		return
	a.steed = steed.node
	creatures.carry(steed, delta, at, vel, facing, grounded, flying)
	var pace := Vector2(vel.x, vel.z).length()
	if grounded and not flying and pace > 5.0 and at.distance_to(rig.camera.global_position) < 60.0:
		var gone: float = a.get_meta(&"gone", 0.0) + pace * delta
		if gone > 1.5 and not WorldBuilder.on_boards(world, at):
			gone = 0.0
			var ahead := Vector3(sin(facing), 0, cos(facing))
			var side := ahead.cross(Vector3.UP) * randf_range(-0.35, 0.35)
			fx.spray(at + ahead * (0.8 if randf() < 0.5 else -0.8) + side, (side * 2.0 - ahead).normalized(), clampf(pace / 5.5, 1.0, 2.8), sky.darkness())
		a.set_meta(&"gone", gone)


var _edge_told := false
var _shared_out := false  # they have been told that each has a part of the search


func _mind_the_edge() -> void:
	var out := maxf(absf(player.view_position.x), absf(player.view_position.z))
	if out > PlayerMotor.reach and not _edge_told:
		_edge_told = true
		hud.toast("The wind turns you back")
	elif out < PlayerMotor.reach - 40.0:
		_edge_told = false


func _hand_of(id: int) -> Vector3:
	return avatars[id].hand_position() if avatars.has(id) else Vector3.ZERO


## Where air rises under the mantas right now, as the host will see it when this command arrives.
func _air_now() -> Array[Array]:
	var out: Array[Array] = []
	for a in creatures.by_kind("manta"):
		var track: Track = a.track
		if track.samples.is_empty() or a.rider >= 0 or a.get("friend", -1) >= 0:
			continue
		var now := track.at(_server_tick)
		out.append([now[0] + Vector3.DOWN * 34.0, 13.0, 32.0])
	out.append_array(battle.columns())
	return out


func _creature_sound(id: int, clip: String, volume: float, reach: float) -> void:
	var a: Variant = creatures.animals.get(id)
	if a != null and not a.track.samples.is_empty():
		var at: Vector3 = a.track.samples[-1][1]
		sound.play(clip, at, volume)
		if clip in ["stone", "breach"]:
			fx.puff(at + Vector3.UP, 60, 7.0, 1.1, Color(0.95, 0.96, 1.0), 0.6, 1.8, 2.0)
			if at.distance_to(player.view_position) < reach:
				rig.kick(0.5)
				_buzz(60)


## Where the arrow on the string would strike if it were let go now, or INF: the further something is, the further the string has to come back.
func _lands() -> Vector3:
	var kind := player.weapon.kind()
	if player.weapon.draw == 0 or kind.get("drop", 0.0) == 0.0:
		return Vector3.INF
	var dir := Aim.direction(input.yaw, input.pitch)
	var from := rig.camera.global_position
	from += dir * maxf((player.view_position + Vector3.UP * Aim.pivot_height(player.motor.mount) - from).dot(dir), 0.0)
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + dir * kind.range, Config.LAYER_WORLD))
	var far := minf(from.distance_to(hit.position) if not hit.is_empty() else INF, creatures.first_on(from, dir))
	return from + dir * far + Vector3.DOWN * Weapon.falls(kind, player.weapon.drawn(), far) if far < kind.range else Vector3.INF


func _aim_assist(delta: float) -> void:
	hud.on_target = false
	input.drag = 1.0
	player.at_blade = INF
	var by := recoil.step(delta, input.yaw, input.pitch)
	input.yaw = wrapf(input.yaw + by.x, -PI, PI)
	input.pitch = clampf(input.pitch + by.y, Config.PITCH_MIN, Config.PITCH_MAX)
	if not input.enabled or player.motor.sliding:
		return
	var thumbs := Prefs.on("aim_help") and (input.touch_mode or not Input.get_connected_joypads().is_empty())
	if player.weapon.kind().how == "melee" and not player.motor.flying:
		_square_up(delta, thumbs)
		return
	var from := rig.camera.global_position
	var dir := Aim.direction(input.yaw, input.pitch)
	var target := creatures.nearest_hostile(from, dir, 0.13, 70.0)
	if target.is_empty():
		return
	hud.on_target = target.angle < 0.02 + 0.5 / maxf(target.to.length(), 1.0)
	if thumbs and hud.on_target:
		input.drag = 0.6
	if not thumbs or not input.aiming():
		return
	# Whoever is on their way off it is let go.
	if -input.look_delta.x * angle_difference(input.yaw, atan2(-target.to.x, -target.to.z)) < 0.0 and absf(input.look_delta.x) > 0.6 * delta:
		return
	# Thumbs get a gentle pull toward the target. A mouse never does.
	var goal_yaw := atan2(-target.to.x, -target.to.z)
	var goal_pitch := asin(clampf(target.to.normalized().y, -1.0, 1.0))
	var pull := 1.0 - exp(-4.5 * delta)
	input.yaw = lerp_angle(input.yaw, goal_yaw, pull)
	input.pitch = lerpf(input.pitch, goal_pitch, pull)


## With a blade in hand: who it would meet, and, for thumbs, a turn towards them as it comes round.
func _square_up(delta: float, thumbs: bool) -> void:
	var near := creatures.beside(player.view_position, input.yaw, 4.2, 1.05)
	if near.is_empty():
		return
	player.at_blade = near.away
	hud.on_target = near.away < player.weapon.kind().range + 0.4
	if thumbs and player.weapon.since < 14 and player.weapon.cooldown > 0:
		input.yaw = lerp_angle(input.yaw, near.yaw, 1.0 - exp(-11.0 * delta))


func _update_hud() -> void:
	var m := player.motor
	hud.breath = m.breath
	hud.weapon = player.weapon
	hud.lands = _lands()
	hud.aiming = input.aiming()
	hud.who = m.who
	if m.cast > _last_cast:
		hud.cast_of = m.cast
	_last_cast = m.cast
	hud.cast = m.cast
	hud.yaw = input.yaw
	hud.eye = player.view_position
	hud.flying = m.flying
	hud.wheel = input.pointed() if input.pointing >= InputHub.POINT_HOLD else &"closed"
	for key: String in ["who", "cast", "cast_of", "breath", "sight_wait"]:
		touch.set(key, hud.get(key))
	hud.sight_wait = maxf(hud.sight_wait - get_process_delta_time(), 0.0)
	hud.watching = _name_of(_watching) if _watching >= 0 else ""
	if player.downed:
		hud.watchable = _to_watch().size()
	if player.downed and (input.pad_mode or not input.touch_mode) and input.firing() and not _clicked:
		_watch_next()
	_clicked = input.firing()
	_seen_in -= get_process_delta_time()
	if _seen_in <= 0.0:
		_seen_in = 0.3
		if m.flying:
			var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(player.view_position + Vector3.UP * 0.3, player.view_position + Vector3.DOWN * 500.0, Config.LAYER_WORLD))
			_height = player.view_position.y - hit.position.y if not hit.is_empty() else player.view_position.y
			hud.air.assign(magic.rising())
		map.see(player.view_position, m.flying)
		for id: int in tracks:
			if avatars.has(id):
				map.see(avatars[id].position, states.has(id) and int(states[id][9]) & 128 != 0)
		var place := map.arrive(player.view_position)
		if place != "":
			hud.arrive(place)
			sound.ui("bell", -14.0, 0.7)
	hud.height = lerpf(hud.height, _height, 0.12)
	map.me = player.view_position
	map.yaw = input.yaw
	map.pings = hud.pings
	hud.waypoints.clear()
	for id: int in _ways:
		if roster.has(id):
			hud.waypoints.append({"at": _ways[id], "name": _name_of(id), "mine": id == me})
	map.waypoints = hud.waypoints
	_still = _still + get_process_delta_time() if m.grounded and not m.on_ice and m.vel.length_squared() < 0.05 and m.angel == 0 and m.mount == 0 and not player.downed and not input.aiming() else 0.0
	touch.can_angel = _still > 0.3
	touch.aloft = not m.grounded
	touch.flying = m.flying
	touch.arm = hud.weapon.kind()
	input.aloft = touch.aloft
	input.flying = m.flying
	input.mounted = m.mount != 0
	input.draws = touch.arm.how == "draw"
	touch.can_slide = m.sliding or (m.grounded and Vector2(m.vel.x, m.vel.z).length() > PlayerMotor.SLIDE_MIN_SPEED)
	hud.threats.clear()
	hud.foes.clear()
	for id: int in hud.struck:  # those they are fighting: whose life it is and how much is left
		var foe: Variant = creatures.hostiles.get(id)
		if foe != null and foe.avatar.visible and foe.state != Hostile.State.DOWN:
			hud.foes.append([foe.avatar.position + Vector3.UP * (float(Hostile.SPECS[foe.kind].height) + 0.45), float(foe.hp) / 100.0, Hud.HARM.get(foe.kind, ""), hud.struck[id], Hud.DANGER.get(foe.kind, 0)])
	for h: Dictionary in creatures.hostiles.values():
		var at: Vector3 = h.avatar.position + Vector3.UP * 1.3
		var far: bool = h.state in [Hostile.State.THROW, Hostile.State.FAN]
		var reach := 55.0 if far else (20.0 if h.kind == "drifter" else 10.0)  # that one comes from above and further out
		var facing := Vector3(sin(h.avatar.rotation.y), 0, cos(h.avatar.rotation.y))
		var behind := (at - player.view_position).dot(Aim.direction(input.yaw, 0.0)) < -0.3
		if h.avatar.visible and (far or h.state in [Hostile.State.WINDUP, Hostile.State.CROUCH, Hostile.State.LEAP, Hostile.State.SLAM, Hostile.State.SECOND]) \
				and at.distance_to(player.view_position) < reach and facing.dot(Hostile._flat(player.view_position - at).normalized()) > 0.5 \
				and (behind or not rig.camera.is_position_in_frustum(at)):
			hud.threats.append(at)
	hud.in_danger = false
	for h: Dictionary in creatures.hostiles.values():
		if h.avatar.visible and not h.state in [Hostile.State.STILL, Hostile.State.DOWN, Hostile.State.KNEEL, Hostile.State.HUSHED] and h.avatar.position.distance_to(player.view_position) < 32.0:
			hud.in_danger = true
	hud.mates.clear()
	_friend_down = -1
	for id: int in tracks:
		if not avatars.has(id) or not states.has(id):
			continue
		var down: bool = int(states[id][9]) & 16 != 0
		hud.mates.append({"id": id, "name": _name_of(id), "at": avatars[id].position + Vector3.UP * 2.1, "down": down, "face": avatars[id].character, "talking": false, "bleeds": _bleeds.has(id), "away": int(states[id][9]) & (1 << 25 | 32) != 0,
			"hp": float(states[id][10]) / float(Kit.of(Kit.by_model(avatars[id].character), "hp"))})
		if down and avatars[id].position.distance_to(player.motor.pos) < 2.8:
			_friend_down = id
	map.mates = hud.mates.filter(hud.found)
	touch.in_party = not hud.mates.is_empty()
	var near := _nearest_spot()
	_seal_near = _nearest_seal()
	_deep_near = cavern.nearest(player.motor.pos) if player.motor.mount == 0 else ""
	_chest_near = trove.nearest(player.motor.pos) if player.motor.mount == 0 else ""
	_sign_near = stalker.nearest(player.motor.pos) if player.motor.mount == 0 else -1
	_stone_near = ritual.nearest(player.motor.pos) if player.motor.mount == 0 and case_state.get("stage", "") in ["pass", "hold", "leave"] else -1
	_beside_it = player.motor.mount == 0 and ritual.beside(player.motor.pos)
	_steed_near = kinship.near(player.motor.pos) if player.motor.mount == 0 else {}
	touch.mounted = player.motor.mount != 0
	touch.guarded = kinship.waits() if touch.mounted and Beasts.TABLE[Beasts.carrier(player.motor.mount)].has("protects") else -1.0
	hud.fond = -1.0
	hud.guide(input, _friend_down >= 0 and _helping == 0.0, touch.mounted)
	hud.prompt = ""
	hud.prompt_at = Vector3.INF
	if screens.is_open():
		return
	var helping := states.has(me) and int(states[me][9]) & 2048 != 0
	_helping = _helping + get_process_delta_time() if helping else 0.0
	if helping:
		hud.seal_progress(minf(_helping / (Config.REVIVE_TICKS * float(Kit.of(m.who, "revive")) / Config.TICK_RATE), 1.0))
	elif _friend_down >= 0:
		hud.prompt = tr("Help %s up") % _name_of(_friend_down)
		hud.prompt_at = avatars[_friend_down].position + Vector3.UP * 0.7
	elif player.motor.mount != 0:
		pass
	elif _sign_near >= 0:
		hud.prompt = "Touch the stone"
		hud.prompt_at = Snare.stone_at(stalker.middle, _sign_near) + Vector3.UP * 1.4
	elif _stone_near >= 0:
		hud.prompt = "Strike the stone"
		hud.prompt_at = Rite.stone_at(world, _stone_near) + Vector3.UP * 1.6
	elif _beside_it and ritual.holder in [-1, me]:
		hud.prompt = "Let go" if ritual.holder == me else "Take its place"
		hud.prompt_at = ritual.body().position + Vector3.UP * 1.5
	elif _deep_near != "":
		hud.prompt = cavern.prompt_for(_deep_near)
		hud.prompt_at = Grotto.spots(world)[_deep_near] + Vector3.UP * 0.8
	elif _chest_near != "":
		hud.prompt = trove.prompt_for(_chest_near, int(Kit.of(player.motor.who, "opens")))
		hud.prompt_at = trove.chests[_chest_near].pos + Vector3.UP * 0.9
	elif near != "":
		hud.prompt = _prompt_for(near)
		var who := near.trim_prefix("npc_")
		hud.prompt_at = suspects[who].position + Vector3.UP * 1.45 if near.begins_with("npc_") and suspects.has(who) else _spot(near) + Vector3.UP * 0.6
	elif _seal_near != "":
		hud.prompt = "Let go of the seal" if magic.threading(me) != "" else "Break the seal"
		hud.prompt_at = world.seals[_seal_near].pos + Vector3.UP * 1.8
	elif not _steed_near.is_empty():
		hud.prompt = kinship.prompt(_steed_near)
		hud.prompt_at = _steed_near.node.position + Vector3.UP * 1.6
	if player.motor.mount == 0:
		kinship.show(hud.prompt != "")


func _prompt_for(key: String) -> String:
	if key.begins_with("npc_"):
		return tr("Talk to %s") % tr(key.trim_prefix("npc_").capitalize())
	return {"body": "Look at him", "board": "Accuse someone", "console_a": "Set the channel", "console_b": "Set the bearing", "lift": "Start the winch"}.get(key, "Examine")


## The sealed door the player is looking at from within a thread's reach.
func _nearest_seal() -> String:
	var head := player.motor.pos + Vector3.UP * Config.PIVOT_HEIGHT
	for key: String in world.seals:
		var seal: Dictionary = world.seals[key]
		var to: Vector3 = seal.pos + Vector3.UP * 1.6 - head
		if seal.open == 0.0 and to.length() < Config.THREAD_RANGE - 0.5 and Aim.direction(input.yaw, input.pitch).angle_to(to) < 0.8:
			return key
	return ""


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
		var at := _spot(key)
		if key.begins_with("npc_") and suspects.has(key.trim_prefix("npc_")):
			at = suspects[key.trim_prefix("npc_")].position
		var d := player.motor.pos.distance_to(at)
		if d < reach and WorldBuilder.can_reach(get_world_3d().direct_space_state, player.motor.pos, at, reach, key.begins_with("npc_")):
			reach = d
			best = key
	return best


func _on_ui(action: StringName) -> void:
	if screens.current == "menu" and action in [&"menu", &"back"]:  # also over the title and the lobby
		screens.back()
		return
	if not _started or opening.visible:
		return
	if action == &"pages":  # one button of a controller for both: the map, then the notebook, then away
		action = &"notebook" if screens.current == "map" else &"map"
		if screens.current == "map":
			screens.back()
	if screens.is_open():
		if action in [&"menu", &"notebook", &"map", &"back"] and not screens.current in ["ending", "vote", "lobby"]:
			screens.back()
		return
	if chatter.writing:
		if action == &"back":
			chatter.close()
		return
	if action.begins_with("ping_"):
		_act("self", "mark", action.trim_prefix("ping_"))
		return
	match action:
		&"map":
			_release_for_ui()
			screens.show_map()
			sound.ui("ui", -8.0, 0.8)
		&"chat":
			if Prefs.on("chat"):
				hud.unread = 0
				chatter.people = {}
				for id: int in roster:
					if id != me:
						chatter.people[id] = _name_of(id)
				chatter.open()
		&"interact":
			if _friend_down >= 0:
				if _helping > 0.0:
					return
				_act(str(_friend_down), "revive", "")
				hud.toast("Stay close…", 2.5)
				return
			if player.motor.mount != 0:
				return
			var stone := stalker.nearest(player.motor.pos)
			if stone >= 0:
				avatars[me].shot("interact")
				_act("sign_%d" % stone, "touch", "")
				return
			if _stone_near >= 0:
				avatars[me].shot("interact")
				_act(Rite.target(_stone_near), "strike", "")
				return
			if _beside_it:
				avatars[me].shot("interact")
				_act("first", "listen", "")
				return
			var deep := cavern.nearest(player.motor.pos)
			if deep != "":
				avatars[me].shot("interact")
				_act(deep, cavern.action_for(deep), "")
				return
			var chest := trove.nearest(player.motor.pos)
			if chest != "":
				avatars[me].shot("interact")
				_act(chest, "open", "")
				return
			var key := _nearest_spot()
			if key == "":
				if _seal_near != "":
					_act(_seal_near, "thread", "off" if magic.threading(me) != "" else "")
				elif not _steed_near.is_empty():
					_act(str(_steed_near.id), "ride", "")
				return
			avatars[me].shot("interact")
			if key.begins_with("npc_"):
				_act(key, "talk", "")
			elif key.begins_with("console"):
				_release_for_ui()
				Hud.remember("interact")
				screens.console(key, int(case_state.consoles["channel" if key == "console_a" else "bearing"]))
			elif key == "board":
				_act(key, "board", "")
			elif key == "lift":
				_act(key, "winch", "")
			else:
				_act(key, "examine", "")
		&"sight":
			_act("self", "sight", "")
		&"flames":
			hud.flame(hud.flames, tr(Hud.FLAMES))
		&"notebook":
			_release_for_ui()
			screens.weapons = player.weapon.ids
			screens.look = player.motor.who
			screens.notebook()
			sound.ui("draw", -14.0, 0.7)
		&"menu":
			_release_for_ui()
			screens.others = {}
			for id: int in roster:
				if id != me:
					screens.others[id] = [_name_of(id), _muted.get(id, false)]
			screens.menu(net.room if hosting or _host == null else "", hosting)


var _last_act := ""
var _last_act_at := -10000


func _carry(relics: Array) -> void:
	hud.relics = relics
	hud.relics_seen = 8.0 if not relics.is_empty() else 0.0
	screens.relics = relics


func _act(target: String, action: String, arg: String) -> void:
	_asked = [target, action]
	if action == "again" and _company.get("open", false):  # the others are in the lobby already
		_on_lobby(_company)
		return
	_req += 1
	hud.tried(_req, action)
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
	if not _started or net.state != NetClient.State.JOINED or opening.visible or screens.is_open() or chatter.writing:
		return
	input.enabled = true
	input.capture_mouse(true)
	touch.visible = input.touch_mode and not input.pad_mode


func _farthest_friend() -> int:
	var best := -1
	var far := 0.0
	for id: int in avatars:
		var d: float = avatars[id].position.distance_to(player.view_position)
		if id != me and roster.has(id) and d > far:
			far = d
			best = id
	return best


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
	if ResourceLoader.exists(Avatar.RIG % "orm"):
		var orm := Avatar.create("orm", false)
		add_child(orm)
		orm.position = Vector3(0, -500, 0)
		suspects["orm"] = orm
		world.spots["npc_orm"] = [0.0, -500.0, 0.0, 0.0]
		_beacon = Beacon.new(orm)
		add_child(_beacon)
	add_child(_ice_scene)
	if ResourceLoader.exists(Avatar.RIG % "aksel"):
		var body := Avatar.create("aksel", false)
		_ice_scene.add_child(body)
		body.position = _spot("body")
		body.rotation.y = world.spots["body"][3]
		body.play_state("dead")
		get_tree().physics_frame.connect(_frozen_prints, CONNECT_ONE_SHOT)
	for key: String in PROPS:
		if world.spots.has(key):
			_place_prop(key)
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


## These prints must survive the party walking all over the ice. Reuse the footprint mesh outside the moving pool.
func _frozen_prints() -> void:
	var ring := MultiMeshInstance3D.new()
	ring.multimesh = MultiMesh.new()
	ring.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	ring.multimesh.mesh = fx._prints.mesh
	ring.multimesh.instance_count = 12
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var space := get_world_3d().direct_space_state
	var count := 0
	for i in 6:
		var turn := Basis(Vector3.UP, i * TAU / 6.0)
		for side in [-0.15, 0.15]:
			var top := _spot("body") + turn * Vector3(side, 2, 2.2)
			var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(top, top + Vector3.DOWN * 5, Config.LAYER_WORLD))
			if not hit.is_empty():
				var slope := Basis(Quaternion(Vector3.UP, hit.normal))
				ring.multimesh.set_instance_transform(count, Transform3D(slope * turn, hit.position + hit.normal * 0.025))
				count += 1
	ring.multimesh.visible_instance_count = count
	_ice_scene.add_child(ring)


func _place_prop(key: String) -> void:
	var path: String = WorldBuilder.MODELS % PROPS[key]
	if ResourceLoader.exists(path):
		var prop: Node3D = (load(path) as PackedScene).instantiate()
		WorldBuilder.paint(prop, PROPS[key])
		add_child(prop)
		prop.position = _spot(key)
		prop.rotation.y = world.spots[key][3]
		if key in case_state.get("traces", {}):
			var ray := PhysicsRayQueryParameters3D.create(prop.position + Vector3.UP, prop.position + Vector3.DOWN, Config.LAYER_WORLD)
			var floor_ := get_world_3d().direct_space_state.intersect_ray(ray)
			if not floor_.is_empty():
				prop.basis = Basis(Quaternion(Vector3.UP, floor_.normal)) * prop.basis
				prop.position += floor_.normal * 0.012
		spot_nodes[key] = prop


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
		if who == "orm":
			var here := _server_tick - _orm_heard < 30
			if here and _residents.has(who):
				a.position = _residents[who].track.at(_render_tick() - 8.0)[0]
			elif _beacon.visible == false:
				a.position = Vector3(0, -500, 0)
			a.visible = here and a.position.distance_to(rig.camera.global_position) < 110.0
			_beacon.update(delta, a, here, rig.camera)
		a.process_mode = Node.PROCESS_MODE_INHERIT if a.visible else Node.PROCESS_MODE_DISABLED
		if not a.visible:
			continue
		var facing: float = world.spots["npc_" + who][3]
		var velocity := Vector3.ZERO
		if _residents.has(who):
			var now: Array = _residents[who].track.at(_render_tick() - 8.0)
			if not now.is_empty():
				a.position = now[0]
				facing = now[1]
				velocity = now[3]
		if _talking == who:
			facing = atan2(player.view_position.x - a.position.x, player.view_position.z - a.position.z)
		var turned := lerp_angle(a.rotation.y, facing, 1.0 - exp(-7.0 * delta))
		a.drive(delta, Avatar.motion(velocity, turned))
		var close := _started and player.view_position.distance_to(a.position) < 9.0
		a.footing.gaze = player.view_position + Vector3.UP * 1.55 if close else Vector3.INF
		if who == "orm" and _talking != who:
			# He leans on the staff until somebody comes, then he lifts the lamp to see who it is.
			var met := player.view_position.distance_to(a.position) < 14.0
			if met and not _orm_met:
				_orm_lifts = 1.4
			_orm_met = met
			_orm_lifts -= delta
			a.play_state("lift_lamp" if _orm_lifts > 0.0 else ("idle" if met else "lean"))
		if _talking == who:
			a.play_state("talk")
			a.footing.gaze = player.view_position + Vector3.UP * 1.5


func _ensure_avatar(id: int) -> void:
	if not roster.has(id):
		return
	if avatars.has(id):
		if avatars[id].character == roster[id][1]:
			return
		avatars[id].queue_free()
	var a := Avatar.create(roster[id][1], true)
	add_child(a)
	a.footstep.connect(_on_footstep.bind(a, id == me))
	a.snapped.connect(_on_snapped.bind(id == me))
	a.worked.connect(func(at: Vector3) -> void: sound.play("snap", at, -7.0 if id == me else -4.0, 1.7))
	avatars[id] = a
	if id != me and not tracks.has(id):
		tracks[id] = Track.new()


## Steel finds steel. One's own is heard close by, the others' only by whoever stands next to them.
func _on_snapped(at: Vector3, on_back: bool, mine: bool) -> void:
	if _boot_ms > 0 and at.distance_to(rig.camera.global_position) < 18.0:
		sound.play("snap", at, (-5.0 if on_back else -9.0) - (0.0 if mine else 4.0), 1.0 if on_back else 1.35)


func _on_footstep(at: Vector3, running: bool, a: Avatar, mine: bool) -> void:
	if at.distance_to(rig.camera.global_position) > 45.0:
		return
	var hit := get_world_3d().direct_space_state.intersect_ray(
		PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.4, at + Vector3.DOWN * 0.5, Config.LAYER_WORLD))
	if hit.is_empty():
		return
	if WorldBuilder.wet(world, hit.position):
		fx.puff(hit.position, 6, 1.4, 0.16, Color(0.72, 0.88, 0.95), 0.4, 0.25, 0.6)
		return
	if WorldBuilder.on_boards(world, hit.position):
		sound.play("step_wood_%d" % (randi() % 3), at, (-9.0 if running else -13.0) - (0.0 if mine else 3.0))
		return
	var ice := (hit.collider as Node).is_in_group(&"ice")
	fx.print_at(hit.position, hit.normal, a.rotation.y, ice, a.wounded if battle.blood > 0 else 0.0)
	sound.play(("step_ice_%d" % (randi() % 3)) if ice else ("step_snow_%d" % (randi() % 4)), at, (-9.0 if running else -14.0) - (0.0 if mine else 3.0))
	if running:
		var back := -Vector3(sin(a.rotation.y), 0, cos(a.rotation.y))
		if ice:
			fx.puff(hit.position, 4, 1.1, 0.13, Color(0.95, 0.94, 0.99), 0.6, 0.08, 0.5)
		else:
			fx.spray(hit.position + back * 0.12, back, 1.0, sky.darkness())


## A Still One makes no sound. What it leaves is this.
func _on_tread(at: Vector3, facing: float, side: float) -> void:
	if at.distance_to(rig.camera.global_position) > 45.0:
		return
	var hit := get_world_3d().direct_space_state.intersect_ray(
		PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.4, at + Vector3.DOWN * 0.5, Config.LAYER_WORLD))
	if not hit.is_empty() and not WorldBuilder.wet(world, hit.position) and not WorldBuilder.on_boards(world, hit.position):
		Fx.foot = side
		fx.print_at(hit.position, hit.normal, facing, (hit.collider as Node).is_in_group(&"ice"))


func _update_sound(delta: float) -> void:
	var m := player.motor
	var speed := m.vel.length()
	var stage: String = case_state.get("stage", "")
	var dread := stage in ["observatory", "accuse", "pass", "hold"]
	var danger := stalker.near
	var fight := 0.0
	for h: Dictionary in creatures.hostiles.values():
		if h.avatar.visible and not h.state in [Hostile.State.STILL, Hostile.State.DOWN, Hostile.State.SEARCH, Hostile.State.KNEEL, Hostile.State.HUSHED]:
			var away: float = h.avatar.position.distance_to(player.view_position)
			danger = maxf(danger, 1.0 - away / 50.0)
			if h.state != Hostile.State.STALK:
				fight = maxf(fight, clampf(1.6 - away / 22.0, 0.0, 1.0))
	var rite := ritual.state in [Ritual.UP, Ritual.KNEELING]
	var dawn: bool = stage == "leave" or screens.current == "ending"
	var tense := dread or danger > 0.2
	var weak := clampf(1.0 - hud.hp / (hud.full * 0.4), 0.0, 1.0) if hud.hp > 0 else 0.0
	var alone := true
	for id: int in avatars:
		if id != me and avatars[id].position.distance_to(player.view_position) < 22.0:
			alone = false
	var stands := "room" if sky.roof > 0.5 and tense else ("alone" if alone and sky.darkness() > 0.4 and not sky.under else ("dread" if tense else "calm"))
	if fight > 0.3 or dawn or rite:
		stands = "dread" if not dawn else "calm"
	var relay := 0.0
	if case_state.get("relay", false):
		relay = clampf(1.0 - player.view_position.distance_to(world.landmarks.relay) / 190.0, 0.06, 0.6)
	sound.update(delta, {
		"wind": 0.10 if sky.under else (0.28 if sky.wind.length() < 6.0 else 0.12), "storm": clampf((sky.wind.length() - 5.0) / 9.0, 0.0, 0.55),
		"rush": clampf((speed - 10.0) / 18.0, 0.0, 0.6) if m.flying or m.windrun else 0.0,
		"slide": clampf(speed / 14.0, 0.0, 0.4) if m.sliding and m.grounded else 0.0, "relay_tone": relay,
		"music_calm": 0.0 if tense or rite or dawn else 0.34, "music_dread": 0.0 if rite or dawn or not tense else 0.42 - 0.22 * fight,
		"music_fight": 0.0 if rite or dawn else 0.5 * fight, "music_rite": 0.5 if rite and not dawn else 0.0, "music_dawn": 0.42 if dawn else 0.0,
		"heart": maxf(weak * 0.75, 0.6 * smoothstep(0.35, 1.0, stalker.near)) if not dawn else 0.0,
	}, rig.camera.global_position, stands, rig.camera.global_position + rig.camera.global_basis.z * 1.8 + Vector3.DOWN * 0.8)


## It is heavy, and the ice carries it.
func _on_giant_step(at: Vector3) -> void:
	var near := 1.0 - at.distance_to(player.view_position) / 45.0
	fx.puff(at, 10, 1.6, 0.2, Color(0.93, 0.95, 1.0), 0.3, 0.2, 0.8)
	sound.play("land", at, 12.0, 0.45)
	if near > 0.0:
		rig.kick(0.3 * near)


## `level` moves from one whole step to the next in small ones.
func _on_quality(level: float) -> void:
	var at := func(steps: Array) -> float: return lerpf(steps[floori(level)], steps[ceili(level)], fposmod(level, 1.0))
	fx.detail = at.call([1.0, 0.8, 0.6, 0.5, 0.4, 0.3])
	rig.contour.visible = level < 2.5
	Footing.reach = at.call([34.0, 26.0, 18.0, 12.0, 8.0, 5.0])
	WorldBuilder.set_detail(world, at.call([1.0, 0.85, 0.72, 0.62, 0.55, 0.5]))
	get_viewport().mesh_lod_threshold = at.call([2.0, 3.0, 4.0, 5.0, 6.0, 8.0])
	whale.thin = level
	sky.lamps_lit = roundi(at.call([7, 6, 5, 4, 3, 2]))
	sky.sun.directional_shadow_max_distance = at.call([90.0, 60.0, 45.0, 36.0, 28.0, 22.0])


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
	s["others"] = avatars.keys().filter(func(id: int) -> bool: return id != me).map(func(id: int) -> Array: return [id, avatars[id].character, str(avatars[id].position.round())])
	if options.has("print-perf"):
		print("perf ", JSON.stringify(s))
	if options.has("keep-perf") or OS.has_feature("mobile"):  # one short line every ten seconds, of this game only, and it stays on the phone
		_keep(s)
	if options.has("trial"):
		_next_trial()


## Leaves one thing out for ten seconds at a time, so a phone's own numbers say what each of them costs.
func _next_trial() -> void:
	_trial += 1
	var out: String = ["nothing", "interface", "shadows", "people", "scenery", "valley"][_trial % 6]
	for c: Control in [hud, round_map, touch, chatter]:
		c.visible = out != "interface"
	sky.sun.shadow_enabled = out != "shadows"
	for id: int in avatars:
		avatars[id].visible = out != "people"
		avatars[id].process_mode = PROCESS_MODE_DISABLED if out == "people" else PROCESS_MODE_INHERIT
	for node in world.near_nodes + world.grass_nodes:
		node.visible = out != "scenery"
	world.root.visible = out != "valley"
	options["trial"] = out


## For test runs on phones, whose release builds keep print() to themselves: numbers and a picture in the app's own folder.
func _keep(s: Dictionary) -> void:
	_kept += 1
	s.merge({"t": Time.get_ticks_msec() / 1000.0, "window": str(DisplayServer.window_get_size()), "safe": str(DisplayServer.get_display_safe_area()),
		"inset": str(hud.inset), "memory": roundi(OS.get_static_memory_usage() / 1e6), "video": roundi(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1e6),
		"hz": roundi(DisplayServer.screen_get_refresh_rate()), "party": roster.size(), "at": str(player.view_position.round()), "without": options.get("trial", ""), "goal": case_state.get("stage", ""),
		"step": case_state.get("sought", ""), "off": -1 if map.goal == Vector3.INF else roundi(map.goal.distance_to(player.view_position))})
	var file := FileAccess.open("user://perf.jsonl", FileAccess.WRITE if _kept == 1 else FileAccess.READ_WRITE)
	file.seek_end()
	file.store_line(JSON.stringify(s))
	file.close()
	if options.has("keep-perf"):
		get_viewport().get_texture().get_image().save_jpg("user://shot_%02d.jpg" % (_kept % 60), 0.85)


func _update_safe_area() -> void:
	if OS.has_feature("ios") or OS.has_feature("android"):
		if _frames == 1 or Engine.get_process_frames() % 60 == 0:
			var window := Vector2(DisplayServer.window_get_size())
			var safe := DisplayServer.get_display_safe_area()
			var scale_ := get_viewport().get_visible_rect().size.x / maxf(window.x, 1.0)
			hud.inset = Vector4(safe.position.x, safe.position.y, window.x - safe.end.x, window.y - safe.end.y).max(Vector4.ZERO) * scale_
			for c: Control in [touch, map, chatter, screens, opening]:
				c.set("inset", hud.inset)
		return
	if not OS.has_feature("web") or Engine.get_process_frames() % 60 != 0:
		return
	var raw: Variant = JavaScriptBridge.eval("window.whiteoutInsets?window.whiteoutInsets():''", true)
	if raw is String and raw != "":
		var p: PackedStringArray = raw.split(",")
		var k := get_viewport().get_visible_rect().size.x / maxf(float(p[4]), 1.0)
		hud.inset = Vector4(float(p[0]), float(p[1]), float(p[2]), float(p[3])) * k
		for c: Control in [touch, map, chatter, screens, opening]:
			c.set("inset", hud.inset)


func _spot(key: String) -> Vector3:
	var s: Array = world.spots[key]
	return Vector3(s[0], s[1], s[2])


func _where(id: int) -> Vector3:
	if id == me:
		return player.view_position
	return avatars[id].position if avatars.has(id) else Vector3.ZERO


func _name_of(id: int) -> String:
	return roster[id][0] if roster.has(id) else tr("Someone")
