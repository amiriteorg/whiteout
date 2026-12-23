extends SceneTree
## A guest's app is thrown away and opened again: its map and its journal come back with its seat, and only for the same night.
##   HOME=$(mktemp -d) tools/godot.sh --headless --path game -s ../tests/integration/reopen.gd

const FILES := ["user://night.json", "user://seat.json", "user://settings.cfg"]
var host: Node
var client: Node
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _until(test: Callable) -> bool:
	var end := Time.get_ticks_msec() + 15000
	while not test.call() and Time.get_ticks_msec() < end:
		await process_frame
	return test.call()


func _open_app() -> void:
	if client != null:
		client.free()
	client = load("res://scripts/core/client_main.gd").new()
	root.add_child(client)


func _playing() -> bool:
	return client._started and client.player.ready_to_play


func _run() -> void:
	if FILES.any(func(f: String) -> bool: return FileAccess.file_exists(f)):
		print("run it with an empty HOME")
		quit(2)
		return
	host = preload("res://scripts/server/server_main.gd").new()
	host.options = {"room": "REOPEN", "port": "0", "bind": "127.0.0.1"}
	root.add_child(host)
	var url := "ws://127.0.0.1:%d" % host._listener.get_local_port()
	_open_app()
	client._join("Ada", 0, host.code, url)
	_check(await _until(_playing), "a guest is in the valley")
	var id: int = client.me
	var far: Vector3 = client.world.landmarks.relay
	client.map.see(far, true)
	client.map.found["relay"] = true
	client.screens.overheard("Runa, healer", "I put it over him anyway.")
	_check(client.map._known(far), "they have seen the relay")
	client.notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	# An evening later than the first quarter of an hour: the seat was in use a moment ago all the same.
	var seat: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("user://seat.json"))
	client.set("_keep_in", 0.0)
	seat.at -= 3600.0
	var file := FileAccess.open("user://seat.json", FileAccess.WRITE)
	file.store_string(JSON.stringify(seat))
	file.close()
	for i in 5:
		await process_frame
	seat = JSON.parse_string(FileAccess.get_file_as_string("user://seat.json"))
	_check(Time.get_unix_time_from_system() - seat.at < 60.0, "the seat is noted while it is in use, not only on arrival")
	seat.at = Time.get_unix_time_from_system()
	file = FileAccess.open("user://seat.json", FileAccess.WRITE)
	file.store_string(JSON.stringify(seat))
	file.close()

	_open_app()
	_check(await _until(_playing) and client.me == id, "the reopened app takes its own seat")
	_check(client.map._known(far) and client.map.found.has("relay"), "the map is as far uncovered as it was")
	_check(["Runa, healer", "I put it over him anyway."] in client.screens.history, "the journal holds what was said")
	_check(not client.map._known(client.world.landmarks.archive), "nothing they hadn't seen")
	client.notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	var kept := FileAccess.get_file_as_string("user://night.json") if FileAccess.file_exists("user://night.json") else ""
	_check(kept != "" and not client.net.token in kept, "the note names no secret of the seat")

	# The host begins another night while they are away.
	var before: int = client.world.wilds.seed_
	client.free()
	client = null
	host.room.valley_seed = before + 1
	host.room._restart()
	_open_app()
	_check(await _until(_playing), "back again")
	_check(not client.map._known(far) and not client.map.found.has("relay") and client.screens.history.is_empty(), "a new night starts in the fog, with an empty journal")
	client.map.see(far, true)
	client.screens.overheard("Runa, healer", "I put it over him anyway.")
	client._on_status(NetClient.State.FAILED, "")
	_check(client.screens.history.is_empty(), "a lost room's journal doesn't follow them into the next")
	client._join("Ada", 0, host.code, url)
	await _until(_playing)
	client.notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	client._leave()
	_check(not FileAccess.file_exists("user://night.json") and not FileAccess.file_exists("user://seat.json"), "leaving takes the note away")
	print("PASS" if failures == 0 else "FAIL %d" % failures)
	quit(1 if failures else 0)
