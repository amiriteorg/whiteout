extends SceneTree
## Leave while the host is sending a baseline. A voluntary exit must not reserve a place for 90 s.


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var host := preload("res://scripts/server/server_main.gd").new()
	host.options = {"room": "LEAVE", "port": "0", "bind": "127.0.0.1"}
	root.add_child(host)
	var player := NetClient.new()
	root.add_child(player)
	var url := "ws://127.0.0.1:%d" % host._listener.get_local_port()
	for i in 12:
		player.open(url, host.code, "Test", 0)
		for frame in 180:
			if player.state == NetClient.State.JOINED:
				break
			await process_frame
		if player.state != NetClient.State.JOINED:
			print("FAIL join ", i)
			quit(1)
			return
		var seat := host.room.seats[0]
		# The host sends an update before it polls for the close frame.
		var peer := host._clients[0].ws
		player.leave()
		host.room.baseline(seat)
		for frame in 120:
			if host.room.seats[0] == null:
				break
			await physics_frame
		var code := peer.get_close_code() if peer.get_ready_state() == WebSocketPeer.STATE_CLOSED else -1
		if host.room.seats[0] != null or code != Protocol.LEFT:
			print("FAIL leave ", i, " code=", code, " connected=", seat.connected, " reserved ticks=", seat.held_until - host.room.tick)
			quit(1)
			return
	print("PASS 12 voluntary departures with a baseline in flight")
	quit()
