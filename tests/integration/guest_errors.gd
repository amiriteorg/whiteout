extends SceneTree
## tools/godot.sh --headless --path game -s ../tests/integration/guest_errors.gd -- --bot
## A browser can receive the rejection and the close frame between two renders.

var client: Node
var url: String
var failed := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var host := preload("res://scripts/server/server_main.gd").new()
	host.options = {"room": "INVITE", "port": "0"}
	root.add_child(host)
	url = "ws://127.0.0.1:%d" % host._listener.get_local_port()
	client = preload("res://scripts/core/client_main.gd").new()
	root.add_child(client)
	client.net.set_process(false)
	await _refusal("GONE", Config.BUILD, "bad_room")
	await _refusal("INVITE", "old", "version")
	for i in Config.MAX_PLAYERS:
		host.room.join("Friend", "")
	await _refusal("INVITE", Config.BUILD, "room_full")
	print("PASS" if failed == 0 else "FAIL", " refused guests see the reason")
	quit(0 if failed == 0 else 1)


func _refusal(code: String, build: String, reason: String) -> void:
	client._join("Ranger", 0, code, url)
	var socket: WebSocketPeer = client.net._ws
	while socket.get_ready_state() == WebSocketPeer.STATE_CONNECTING:
		await process_frame
		socket.poll()
	socket.send_text(Protocol.encode("join", {"name": "Ranger", "room": code, "build": build}))
	while socket.get_ready_state() != WebSocketPeer.STATE_CLOSED:
		await process_frame
		socket.poll()
	client.net._process(0.0)
	var actual: String = client.screens._status.text
	var ok: bool = client.screens.current == "title" and client.screens._code == code and actual == client.ERRORS[reason]
	print("  ok  " if ok else " FAIL ", reason, " -> ", actual)
	failed += int(not ok)
