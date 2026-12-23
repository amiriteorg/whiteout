extends SceneTree
## What a guest sees when the host goes: a goodbye, or after a while a way out. And what one room leaves behind for the next.
##   HOME=$(mktemp -d) tools/godot.sh --headless --path game -s ../tests/integration/goodbye.gd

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


func _words(under: Node) -> String:
	var out := ""
	for n in under.find_children("*", "", true, false):
		if n is Label or n is Button:
			out += n.text + "\n"
	return out


func _host() -> String:
	host = preload("res://scripts/server/server_main.gd").new()
	host.options = {"room": "BYE", "port": "0", "bind": "127.0.0.1"}
	root.add_child(host)
	return "ws://127.0.0.1:%d" % host._listener.get_local_port()


func _playing() -> bool:
	return client._started and client.player.ready_to_play


func _run() -> void:
	if FileAccess.file_exists("user://seat.json"):
		print("run it with an empty HOME")
		quit(2)
		return
	var url := _host()
	client = load("res://scripts/core/client_main.gd").new()
	root.add_child(client)
	client._join("", 1, host.code, url)
	_check(await _until(_playing), "a guest is in the valley")
	_check(client._name_of(client.me) == "Eli", "without a name, by the hero's")
	client._orm_heard = 1e9
	client.case_state["stage"] = "relay"

	host.free()
	_check(await _until(func() -> bool: return client.screens.current == "title"), "the host ends the game: back at the title")
	_check(_words(client.screens).contains("The host has ended the game."), "which says why")
	_check(client.avatars.is_empty() and client.roster.is_empty() and client.case_state.is_empty() and client.me == -1, "nothing of the room is left behind it")

	url = _host()
	client._join("", 1, host.code, url)
	await _until(_playing)
	_check(client._orm_heard < 0.0, "nobody from the last game stands in this one")
	host._clients.clear()  # gone without a word, as when the battery dies
	host.free()
	_check(await _until(func() -> bool: return client.net.state == NetClient.State.RETRYING), "the host vanishes: it knocks")
	for i in 10:
		await process_frame
	_check(client.screens.current != "gone", "and says no more than that at first")
	client._lost_for += client.PATIENCE
	_check(await _until(func() -> bool: return client.screens.current == "gone"), "after twenty seconds there is a way out")
	_check(_words(client.screens).contains("Back to title") and _words(client.screens).contains("Keep waiting"), "or one can wait")
	client.screens.leave.emit()
	_check(client.screens.current == "title" and client.net.token == "", "and it leads to the title")
	print("PASS" if failures == 0 else "FAIL %d" % failures)
	quit(1 if failures else 0)
