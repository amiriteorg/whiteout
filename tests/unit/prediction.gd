extends SceneTree
## Real client, real room, artificial lag: how often is the player's own prediction wrong, and by how much?
##   tools/godot.sh --headless --path game -s ../tests/unit/prediction.gd -- --solo --bot --lag=60 [--seconds=60] [--trace]
## Runs in real time. On an undisturbed connection a deterministic motor needs next to no corrections.


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var o := Args.parse()
	var client: Node = (load("res://scripts/core/client_main.gd") as GDScript).new()
	root.add_child(client)
	while not client._started or not client.player.ready_to_play:
		await process_frame
	var seconds := float(o.get("seconds", "60"))
	var room: Room = client._host.room
	# Being hit or falling over is the server's news, not a wrong guess.
	for h in room.hostiles:
		h.queue_free()
	room.hostiles.clear()
	await create_timer(1.0).timeout
	client.player.corrections = 0
	client.player.worst_correction = 0.0
	client.player.trace = o.has("trace")
	var start: Vector3 = client.player.motor.pos
	var far := 0.0
	var until := Time.get_ticks_msec() + seconds * 1000.0
	while Time.get_ticks_msec() < until:
		await process_frame
		far = maxf(far, start.distance_to(client.player.motor.pos))
	var per_minute: float = client.player.corrections * 60.0 / seconds
	var ok: bool = per_minute < 6.0 and client.player.worst_correction < 1.0 and far > 40.0
	print("%s lag %s ms: %.1f corrections a minute, worst %.3f m, wandered %.0f m" % ["PASS" if ok else "FAIL", o.get("lag", "0"), per_minute,
		client.player.worst_correction, far])
	quit(0 if ok else 1)
