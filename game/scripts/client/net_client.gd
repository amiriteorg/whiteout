class_name NetClient
extends Node
## One WebSocket to one room: joins, keeps the seat token, reconnects with back-off, measures round-trip time.

signal message(msg: Dictionary)
signal status(state: State, detail: String)

enum State { OFFLINE, CONNECTING, JOINED, RETRYING, FAILED }

const SILENCE := 6.0
const FATAL := ["bad_room", "room_full", "version", "replaced", "host_left"]

var state := State.OFFLINE
var url := ""
var room := ""
var player_name := ""
var look := 0
var token := ""
var rtt := 0.0
var bytes_in := 0
var bytes_out := 0
var unreadable := 0
var lag := 0.0  # seconds of artificial one-way delay, for testing
var _ws: WebSocketPeer
var _leaving: WebSocketPeer
var _leave_until := 0.0
var _retry_in := 0.0
var _tries := 0
var _joined_sent := false
var _heard := 0.0
var _ping_at := 0.0
var _send_after := 0.0
var _out: Array[Array] = []
var _in: Array[Array] = []


func open(to: String, room_code: String, who: String, appearance: int) -> void:
	url = to
	room = room_code
	player_name = who
	look = appearance
	_tries = 0
	_connect()


func leave() -> void:
	token = ""
	if _ws != null and _ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
		_ws.close(Protocol.LEFT)
		# Discarding the socket during a host write can reset the connection
		# before the host reads LEFT. Finish the handshake off the play path.
		_leaving = _ws
		_leave_until = _now() + SILENCE
		_ws = null
	_close()
	_set_state(State.OFFLINE)


func send(type: String, fields: Dictionary = {}) -> void:
	if state == State.JOINED:
		_queue(Protocol.encode(type, fields))


func _connect() -> void:
	_close()
	_ws = WebSocketPeer.new()
	_ws.inbound_buffer_size = 512 * 1024
	_ws.max_queued_packets = 4096
	_joined_sent = false
	_send_after = 0.0
	_heard = _now()
	_set_state(State.CONNECTING if _tries == 0 else State.RETRYING)
	if _ws.connect_to_url(url) != OK:
		_fail_soft("unreachable")


func _close() -> void:
	if _ws != null:
		_ws.close()
		_ws = null
	_out.clear()
	_in.clear()


func _process(delta: float) -> void:
	if _leaving != null:
		_leaving.poll()
		if _leaving.get_ready_state() == WebSocketPeer.STATE_CLOSED or _now() >= _leave_until:
			_leaving = null
	if state == State.OFFLINE or state == State.FAILED:
		return
	if _ws == null:
		_retry_in -= delta
		if _retry_in <= 0.0:
			_connect()
		return
	_ws.poll()
	var now := _now()
	match _ws.get_ready_state():
		WebSocketPeer.STATE_OPEN:
			if not _joined_sent:
				_joined_sent = true
				if not OS.has_feature("web"):
					_ws.set_no_delay(true)
				_queue(Protocol.encode("join", {"room": room, "name": player_name, "build": Config.build(), "token": token, "look": look, "lang": Prefs.language()}))
			while _ws != null and _ws.get_available_packet_count() > 0:
				var packet := _ws.get_packet()
				bytes_in += packet.size()
				_heard = now
				_in.append([now + lag, packet.get_string_from_utf8()])
			if state == State.JOINED and now > _ping_at:
				# After a suspended tab or a long draw we missed our own pings.
				# Give the still-open socket time to answer the first one back.
				if now - _ping_at >= SILENCE - 1.0:
					_heard = now
					if OS.has_feature("web") and _ping_at > 0.0:
						# Let the browser deliver a pending close before any queued input
						# can be written to a connection the host has already retired.
						_send_after = now + 0.15
				_ping_at = now + 1.0
				_queue(Protocol.encode("ping", {"n": Time.get_ticks_msec()}))
		WebSocketPeer.STATE_CLOSED:
			# The browser can receive the rejection and the close between two frames.
			# The host puts the same short reason on both, even for an incompatible build.
			var reason := _ws.get_close_reason()
			_deliver(now + 10.0)  # a reason may still be waiting in the queue
			if state == State.FAILED:
				return
			if reason in FATAL:
				_close()
				_set_state(State.FAILED, reason)
			else:
				_fail_soft("closed")
			return
	while not _out.is_empty() and now >= _send_after and _out[0][0] <= now and _ws != null and _ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
		var text: String = _out.pop_front()[1]
		bytes_out += text.length()
		_ws.send_text(text)
	_deliver(now)
	if _ws != null and now - _heard > SILENCE:
		_fail_soft("silent")


func _deliver(now: float) -> void:
	while not _in.is_empty() and _in[0][0] <= now:
		var msg := Protocol.parse_server(_in.pop_front()[1])
		if msg.is_empty():
			unreadable += 1
			continue
		match msg.t:
			"welcome":
				token = msg.token
				_tries = 0
				_set_state(State.JOINED)
			"pong":
				var sample := (Time.get_ticks_msec() - float(msg.n)) / 1000.0
				rtt = sample if rtt == 0.0 else lerpf(rtt, sample, 0.2)
			"err":
				if msg.code in FATAL:
					_close()
					_set_state(State.FAILED, msg.code)
					return
		message.emit(msg)


func _fail_soft(why: String) -> void:
	_close()
	_tries += 1
	if token == "" and _tries > 4:
		_set_state(State.FAILED, "unreachable")
		return
	_retry_in = minf(0.4 * pow(1.7, _tries), 5.0)
	_set_state(State.RETRYING, why)


func _queue(text: String) -> void:
	_out.append([_now() + lag, text])


func _set_state(next: State, detail := "") -> void:
	state = next
	status.emit(next, detail)


static func _now() -> float:
	return Time.get_ticks_msec() / 1000.0
