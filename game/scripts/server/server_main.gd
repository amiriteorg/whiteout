extends Node
## Headless WebSocket front end for one Room. Binds to loopback by default: TLS, static files and the Origin check
## belong to the reverse proxy in front of it.
##
## Options after `--`: --server --port=9080 --bind=127.0.0.1 --room=CODE --hold=90 --perf-log=PATH --case=PATH --lobby

const CODE_ALPHABET := "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
const JOIN_TIMEOUT := 5.0
const SILENCE_TIMEOUT := 12.0
const MAX_PENDING := 16
const MAX_FRAMES_PER_SECOND := 90
const MAX_VIOLATIONS := 20
const MAX_BUFFERED := 256 * 1024


class Client:
	var ws := WebSocketPeer.new()
	var seat: Room.Seat
	var opened := 0.0
	var last_heard := 0.0
	var window := 0.0
	var frames := 0
	var violations := 0
	var closing := false


var room: Room
var options := {}  # set by a hosting client instead of the command line
var code := ""
var failed := false
var port := 0
var perf_log := ""
var _listener := TCPServer.new()
var _clients: Array[Client] = []
var _bytes_out := 0
var _stats_at := 0.0
var _step_us := PackedInt64Array()
const LAN_ROOM := "user://lan-room"
var _announcement := ""


func _ready() -> void:
	var o := Args.parse()
	o.merge(options, true)
	code = String(o.get("room", _make_code())).to_upper()
	perf_log = o.get("perf-log", "")
	if room == null:
		room = Room.new()
	room.name = "Room"
	room.case_path = o.get("case", ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json"))
	room.hold_ticks = int(float(o.get("hold", "90")) * Config.TICK_RATE)
	room.company.lobby = o.has("lobby")
	room.send.connect(_on_room_send)
	# Its own physics world, so a hosting client's copy of the valley never collides with the server's.
	var space := SubViewport.new()
	space.own_world_3d = true
	space.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(space)
	space.add_child(room)
	if room.case == null:
		push_error("no world, or no case at %s" % room.case_path)
		_give_up()
		return
	port = int(o.get("port", "9080"))
	var bind: String = o.get("bind", "127.0.0.1")
	var err := _listener.listen(port, bind)
	if err != OK:
		push_error("cannot listen on %s:%d (%s)" % [bind, port, error_string(err)])
		_give_up()
		return
	port = _listener.get_local_port()  # 0 asks the system for one that is free
	if OS.has_feature("macos") and not options.is_empty() and bind == "*" and port == 9080:
		# Only a host on this Mac can advertise a room. No seats, tokens or case data in the marker.
		var file := FileAccess.open(LAN_ROOM, FileAccess.WRITE)
		if file:
			_announcement = "%d %s %s" % [OS.get_process_id(), code, RoomCode.address(code)]
			file.store_line(_announcement)
			file.close()
	print("READY ", JSON.stringify({"port": port, "room": code, "build": Config.build()}))


## The host is closing the game: say so, instead of leaving everybody to knock on a shut door.
func farewell() -> void:
	for client: Client in _clients:
		if client.ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
			client.ws.poll()
			while client.ws.get_available_packet_count() > 0:  # anything left unread would turn the goodbye into a reset
				client.ws.get_packet()
			_reject(client, "host_left", 4006)
			client.ws.poll()


## A phone that slept may have taken the door with it. Whoever is inside keeps their connection.
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_RESUMED and _listener.is_listening():
		var port := _listener.get_local_port()
		_listener.stop()
		if _listener.listen(port, options.get("bind", "127.0.0.1")) != OK:
			push_warning("could not open port %d again" % port)


func _exit_tree() -> void:
	farewell()
	if _announcement != "" and FileAccess.file_exists(LAN_ROOM) and FileAccess.get_file_as_string(LAN_ROOM).strip_edges() == _announcement:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(LAN_ROOM))


func _give_up() -> void:
	failed = true
	if options.is_empty():
		get_tree().quit(1)


func _process(_delta: float) -> void:
	var now := _now()
	while _listener.is_connection_available():
		var stream := _listener.take_connection()
		if _clients.filter(func(c: Client) -> bool: return c.seat == null).size() >= MAX_PENDING:
			stream.disconnect_from_host()
			continue
		var client := Client.new()
		client.opened = now
		client.last_heard = now
		client.ws.inbound_buffer_size = 32 * 1024
		client.ws.outbound_buffer_size = MAX_BUFFERED
		if client.ws.accept_stream(stream) == OK:
			_clients.append(client)
	for client: Client in _clients.duplicate():
		_poll(client, now)
	if now - _stats_at > 10.0:
		_log_stats(now)


func _poll(client: Client, now: float) -> void:
	client.ws.poll()
	match client.ws.get_ready_state():
		WebSocketPeer.STATE_CLOSED:
			_forget(client)
			return
		WebSocketPeer.STATE_OPEN:
			while client.ws.get_available_packet_count() > 0 and not client.closing:
				var packet := client.ws.get_packet()
				client.last_heard = now
				_receive(client, packet, now)
	if client.closing:
		if now - client.last_heard > 3.0:
			client.ws.close(-1)
			_forget(client)
	elif client.seat == null and now - client.opened > JOIN_TIMEOUT:
		_reject(client, "bad_join", 4001)
	elif client.seat != null and now - client.last_heard > SILENCE_TIMEOUT:
		_close(client, 4002, "silent")


func _receive(client: Client, packet: PackedByteArray, now: float) -> void:
	if now - client.window >= 1.0:
		client.window = now
		client.frames = 0
	client.frames += 1
	if client.frames > MAX_FRAMES_PER_SECOND:
		_violation(client, "rate")
		return
	var msg := {}
	if packet.size() <= Protocol.MAX_CLIENT_FRAME and client.ws.was_string_packet():
		msg = Protocol.parse_client(packet.get_string_from_utf8())
	if msg.is_empty():
		if client.seat == null:
			_reject(client, "bad_join", 4001)
		else:
			_violation(client, "bad_msg")
		return
	if msg.t == "version":
		_reject(client, "version", 4000)
		return
	if client.seat == null:
		if msg.t == "join":
			_join(client, msg)
		else:
			_reject(client, "bad_join", 4001)
		return
	client.seat.previous = ""  # they have the new token: the one before it is worth nothing now
	match msg.t:
		"in":
			room.commands(client.seat, msg.c, msg.rt)
		"act":
			room.act(client.seat, msg.req, msg.target, msg.action, msg.arg)
		"say":
			var code_ := room.company.say(client.seat, msg.to, msg.text)
			if code_ != "":
				_send(client, Protocol.encode("err", {"code": code_}))
		"ping":
			_send(client, Protocol.encode("pong", {"n": msg.n, "k": room.tick}))
		"perf":
			_log_perf(client, msg)
		_:
			_violation(client, "bad_msg")


func _join(client: Client, msg: Dictionary) -> void:
	if msg.build != Config.build():
		_reject(client, "version", 4000)
		return
	if msg.room != code:
		_reject(client, "bad_room", 4003)
		return
	var result := room.join(msg.name, msg.token, msg.look, msg.lang)
	if result.is_empty():
		_reject(client, "room_full", 4004)
		return
	for other in _clients:
		if other != client and other.seat == result.seat:
			other.seat = null
			_reject(other, "replaced", 4005)
	client.seat = result.seat
	_send(client, room.welcome(client.seat, result.resumed))
	room.baseline(client.seat)
	print("join seat=%d resumed=%s players=%d" % [client.seat.id, result.resumed, room.player_count()])


func _violation(client: Client, reason: String) -> void:
	client.violations += 1
	if client.violations == 1 or client.violations % 10 == 0:
		_send(client, Protocol.encode("err", {"code": reason}))
	if client.violations >= MAX_VIOLATIONS:
		_close(client, 4008, reason)


func _reject(client: Client, reason: String, close_code: int) -> void:
	_send(client, Protocol.encode("err", {"code": reason}))
	_close(client, close_code, reason)


func _close(client: Client, close_code: int, reason: String) -> void:
	if client.seat != null:
		room.drop(client.seat)
		client.seat = null
	client.closing = true
	client.last_heard = _now()
	client.ws.close(close_code, reason)


func _forget(client: Client) -> void:
	_clients.erase(client)
	if client.seat != null:
		print("drop seat=%d" % client.seat.id)
		room.drop(client.seat, client.ws.get_close_code() == Protocol.LEFT)
		client.seat = null


func _on_room_send(seat: Room.Seat, text: String) -> void:
	for client in _clients:
		if client.seat == seat:
			_send(client, text)


func _send(client: Client, text: String) -> void:
	if client.ws.get_ready_state() != WebSocketPeer.STATE_OPEN:
		return
	# A client that stopped reading must not grow our memory; it will reconnect and get a fresh baseline.
	if client.ws.get_current_outbound_buffered_amount() > MAX_BUFFERED / 2:
		_close(client, 4002, "slow")
		return
	_bytes_out += text.length()
	client.ws.send_text(text)


func _log_perf(client: Client, msg: Dictionary) -> void:
	if perf_log == "":
		return
	var f := FileAccess.open(perf_log, FileAccess.READ_WRITE if FileAccess.file_exists(perf_log) else FileAccess.WRITE)
	if f == null:
		return
	f.seek_end()
	var row := msg.duplicate()
	row.erase("t")
	row["seat"] = client.seat.id
	row["at"] = Time.get_datetime_string_from_system(true)
	f.store_line(JSON.stringify(row))


func _physics_process(_delta: float) -> void:
	_step_us.append(int(Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1e6))


func _log_stats(now: float) -> void:
	if room.player_count() > 0 and _stats_at > 0.0 and not _step_us.is_empty():
		_step_us.sort()
		print("stats players=%d out_kbps=%.1f step_p95_us=%d mem_mb=%.0f" % [room.player_count(),
			_bytes_out * 8.0 / 1000.0 / (now - _stats_at), _step_us[int(_step_us.size() * 0.95)],
			OS.get_static_memory_usage() / 1048576.0])
	_bytes_out = 0
	_step_us.clear()
	_stats_at = now


static func _make_code() -> String:
	var bytes := Crypto.new().generate_random_bytes(6)
	var out := ""
	for b in bytes:
		out += CODE_ALPHABET[b % CODE_ALPHABET.length()]
	return out


static func _now() -> float:
	return Time.get_ticks_msec() / 1000.0
