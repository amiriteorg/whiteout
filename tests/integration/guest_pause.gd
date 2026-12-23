extends SceneTree
## tools/godot.sh --headless --path game -s ../tests/integration/guest_pause.gd
## A suspended browser draws no frames and therefore sends no pings. The host can still be there.

var retries := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var host := preload("res://scripts/server/server_main.gd").new()
	host.options = {"room": "INVITE", "port": "0", "lobby": ""}
	root.add_child(host)
	var guest := NetClient.new()
	root.add_child(guest)
	guest.status.connect(func(state: NetClient.State, _detail: String) -> void:
		retries += int(state == NetClient.State.RETRYING))
	guest.open("ws://127.0.0.1:%d" % host._listener.get_local_port(), "INVITE", "Guest", 0)
	while guest.rtt == 0.0:
		await process_frame
	host.room.seats[0].ready = true
	await create_timer(0.1).timeout
	guest.set_process(false)
	var until := Time.get_ticks_msec() + int((NetClient.SILENCE + 0.2) * 1000)
	while Time.get_ticks_msec() < until:
		await process_frame
	guest.set_process(true)
	await create_timer(0.5).timeout
	var ok: bool = guest.state == NetClient.State.JOINED and retries == 0 and host.room.seats[0].ready
	print("PASS" if ok else "FAIL", " a guest returning to a live lobby stays ready, retries=", retries)
	quit(0 if ok else 1)
