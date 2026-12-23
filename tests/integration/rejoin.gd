extends SceneTree
## tools/godot.sh --headless --path game -s ../tests/integration/rejoin.gd -- --solo --touch --out=/tmp

var client: Node
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _until(test: Callable) -> bool:
	var end := Time.get_ticks_msec() + 12000
	while not test.call() and Time.get_ticks_msec() < end:
		await process_frame
	return test.call()


func _run() -> void:
	if not Args.parse().has_all(["solo", "touch", "out"]):
		quit(2)
		return
	client = load("res://scripts/core/client_main.gd").new()
	root.add_child(client)
	var joined := await _until(func() -> bool: return client._started and client.player.ready_to_play)
	_check(joined, "the real client starts a private loopback game")
	if not joined:
		quit(1)
		return
	var host: Node = client._host
	var seat: Room.Seat = host.room.seats[client.me]
	for i in range(1, 5):
		host.room.join("Friend %d" % i, "", i)
	_check(await _until(func() -> bool: return client.hud.mates.size() == 4), "four friends appear")
	var before := seat.token
	var where := seat.motor.pos
	client.input.press(Config.B_JUMP)
	host._close(host._clients[0], 4001, "test")
	_check(await _until(func() -> bool: return client.net.state == NetClient.State.RETRYING), "disconnect detected")
	_check(client.hud.connection != "" and not client.input.enabled and not client.touch.visible, "recovery message replaces live controls")
	_check(await _until(func() -> bool: return client.net.state == NetClient.State.JOINED and client.player.ready_to_play), "client rejoins without input")
	_check(client.me == seat.id and seat.connected and client.net.token != before and seat.token == client.net.token, "same seat with a fresh token")
	_check(client.player.motor.pos.distance_to(where) < 1.0 and client.hud.mates.size() == 4, "same position and party")
	_check(client.input.enabled and client.touch.visible and client.hud.connection == "" and client.input.take_buttons() == 0, "controls return with no stale action")
	client.input.press(Config.B_JUMP)
	_check(await _until(func() -> bool: return seat.motor.pos.y > where.y + 0.3), "host sees a new jump")
	var url: String = client.net.url
	client.net.leave()
	client._stop_host()
	var typed := "TEST@" + url.trim_prefix("ws://")
	client._join("Ada", 1, typed)
	_check(await _until(func() -> bool: return client.screens.current == "title"), "unreachable host returns to the join form")
	_check(client.screens._code == typed and client.screens._status.text == client.ERRORS.unreachable, "retry keeps the code and explains Wi-Fi and local network access")
	client.queue_free()
	await create_timer(0.35).timeout
	await process_frame
	await process_frame
	print("PASS" if failures == 0 else "FAIL")
	quit(1 if failures else 0)
