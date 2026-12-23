extends SceneTree
## Resume from wire snapshots against the lodge fences and ice floes. The next steps must
## match a player who never had to rewind, even when grazing two surfaces at once.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/replay.gd

const STARTS := [Vector3(41.437, 10.7508, 113.5281), Vector3(64.4175, 9.5797, 110.2829), Vector3(72.4163, 0.0008, 25.7985)]
const HEADINGS := [3.075, 2.574, -0.5426]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var world := WorldBuilder.build(root, false)
	WorldBuilder.grow(world, 77, false)
	var client := PlayerMotor.make_body()
	var server := PlayerMotor.make_body()
	root.add_child(client)
	root.add_child(server)
	await physics_frame
	var rng := RandomNumberGenerator.new()
	rng.seed = 1234
	var failed := 0
	var ticks := 0
	for k in 300:
		var site := k % STARTS.size()
		var truth := PlayerMotor.MotorState.new()
		truth.who = 0
		truth.pos = STARTS[site]
		truth.grounded = true
		truth.windrun = true
		truth.on_ice = site == 2
		if truth.on_ice:
			truth.vel = Vector3(7.0484, 0, -11.6894)
		truth.settle()
		var yaw := snappedf(wrapf(HEADINGS[site] + rng.randf_range(-0.8, 0.8), -PI, PI), 0.0001)
		var replay: PlayerMotor.MotorState
		for i in 60:
			if i % Config.SNAPSHOT_EVERY == 0:
				var snapshot := Protocol.parse_server(Protocol.encode("snap", {"me": truth.pack()}))
				replay = PlayerMotor.MotorState.unpack(snapshot.me)
			var cmd := [i + 1, 0.0, -1.0, yaw, -0.08, 0]
			var received: Array = Protocol.parse_client(Protocol.encode("in", {"c": [cmd], "rt": 0})).c[0]
			PlayerMotor.step(client, replay, Vector2.UP, yaw, -0.08, 0)
			PlayerMotor.step(server, truth, received[1], received[2], received[3], received[4])
			ticks += 1
			if truth.pack() != replay.pack():
				if failed == 0:
					print("First mismatch at ", STARTS[site], " yaw ", yaw, " tick ", i, " server ", truth.pack(), " replay ", replay.pack())
				failed += 1
				break
	print("PASS" if failed == 0 else "FAIL", " ", ticks, " ticks, ", failed, " of 300 paths diverged")
	quit(0 if failed == 0 else 1)
