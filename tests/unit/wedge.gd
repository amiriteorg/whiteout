extends SceneTree
## Nobody ever gets stuck in the valley: people run, slide and jump into everything, and can always walk away again.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/wedge.gd [-- --runs=400 --seed=1]

const SPREAD := 60.0
const HEROES := 5


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var o := Args.parse()
	var room := Room.new()
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	await physics_frame
	var body := PlayerMotor.make_body()
	room.add_child(body)
	await physics_frame
	var failures := 0
	if not _free(body, Vector3(31.7414, 9.0753, 100.688095), 0):
		failures += 1
		print(" FAIL  trapped under a stone outside the refuge")
	if not _free(body, Vector3(32.0044, 8.9506, 100.1799), 0):
		failures += 1
		print(" FAIL  trapped at the lower end of the refuge stone")
	# Where a bot stood for eight minutes with every direction refused: touching the ice and the side of a floe at once.
	if not _free(body, Vector3(68.3529, 0.0009, 9.5566), 0):
		failures += 1
		print(" FAIL  stuck between the ice and a floe")
	if not _free(body, Vector3(-37.443897, 0.01, 13.1088), 4):
		failures += 1
		print(" FAIL  trapped against the vertical side of the west floe")
	# Half a centimetre inside a steep facet, which the short push of a retry didn't clear.
	if not _free(body, Vector3(-11.7776, 0.01, 42.0273), 3):
		failures += 1
		print(" FAIL  caught on the side of a floe below the lodge")
	# Seed 77 at the observatory. A wall and the hillside squeezed Eli from both sides.
	var seat: Room.Seat = room.join("Eli", "", 1).seat
	var trapped := Vector3(62.3206, 44.5079, -151.9088)
	if not _free(body, trapped, seat.look):
		failures += 1
		print(" FAIL  no escape in any direction by the observatory")
	if not _free(body, Vector3(62.2955, 44.4724, -151.9138), seat.look):
		failures += 1
		print(" FAIL  no escape from the lower contact on the hill")
	if not _free(body, Vector3(62.2953, 44.5429, -151.9384), seat.look):
		failures += 1
		print(" FAIL  no escape from the high contact on the hill")
	seat.motor.pos = trapped
	seat.motor.grounded = true
	for i in 120:
		room.commands(seat, [[i + 1, Vector2.UP, 0.9, 0.0, Config.B_SPRINT]], room.tick)
		room._step_seat(seat)
	if (seat.motor.pos - trapped).dot(Vector3.FORWARD.rotated(Vector3.UP, 0.9)) < 1.0:
		failures += 1
		print(" FAIL  stuck between the observatory and the hill at ", seat.motor.pos)
	# Bots walked on one spot until time ran out: lifted onto a stone's edge too steep to stand on, they slid back every other tick.
	for at: Vector3 in [Vector3(142.7981, 8.6988, -58.2782), Vector3(142.7276, 8.5676, -58.2557), Vector3(142.7583, 8.6335, -58.2654)]:
		for d: int in [0, 13]:
			var far := _goes(body, at, TAU * d / 16.0)
			if far < 8.0:
				failures += 1
				print(" FAIL  sprinting on from the stones at %s toward %d/16 gets %.1f m in 2 s" % [at, d, far])
	# There was a way out, but half of all directions went nowhere: inside the bare edge of a cliff, where a bot stood until its game was over,
	# and between a trunk and the rock behind it. Along a plain wall it is five of sixteen at most, in a corner of two things seven.
	for q: Array in [[Vector3(77.66, 37.62, -120.57), 5], [Vector3(93.94, 41.43, -175.45), 5], [Vector3(149.71, 3.96, 59.09), 5], [Vector3(-79.95, 6.07, 45.62), 5],
			[Vector3(-158.68, 10.48, -68.61), 5], [Vector3(-152.17, 17.64, 108.36), 5], [Vector3(344.93, 38.57, -31.66), 5], [Vector3(-85.65, 3.79, -16.67), 7],
			[Vector3(-11.7822, 0.2079, 42.0296), 5]]:  # the last: between two floes on the way over the lake, where one bot in nine was caught
		var shut := 0
		for d in 16:
			shut += int(_goes(body, q[0], TAU * d / 16.0) < 0.4)
		if shut > q[1]:
			failures += 1
			print(" FAIL  %d of 16 directions go nowhere at %s" % [shut, q[0]])
	# The clefts that once held people: run at each from all round, and leave again.
	for at in WorldBuilder.PINCHES:
		var held := 0
		for d in 24:
			var from := room._ground(at + Vector3(sin(TAU * d / 24.0) * 3.0, 2.5, cos(TAU * d / 24.0) * 3.0), 8.0)
			if from == Vector3.INF or not room._ground(from + Vector3.UP * 40.0, 39.0) == Vector3.INF:
				continue
			var s := PlayerMotor.MotorState.new()
			s.who = d % HEROES
			s.pos = from + Vector3.UP * 0.05
			for i in 120:
				var yaw := atan2(s.pos.x - at.x, s.pos.z - at.z)
				PlayerMotor.step(body, s, Vector2(0, -1), yaw, 0.0, Config.B_SPRINT | (Config.B_JUMP if d % 2 and i % 40 < 10 else 0))
			held += int(s.grounded and not _free(body, s.pos, s.who))
		if held:
			failures += 1
			print(" FAIL  the cleft at %s held %d of those who ran into it" % [at, held])
	var rng := RandomNumberGenerator.new()
	rng.seed = int(o.get("seed", 1))
	var marks: Array = room.world.landmarks.values()
	var runs := int(o.get("runs", 400))
	var done := 0
	while done < runs:
		var near: Vector3 = marks[done % marks.size()]
		var from := room._ground(near + Vector3(rng.randf_range(-SPREAD, SPREAD), 40.0, rng.randf_range(-SPREAD, SPREAD)), 90.0)
		done += 1
		if from == Vector3.INF:
			continue
		var s := PlayerMotor.MotorState.new()
		s.who = done % HEROES
		s.pos = from + Vector3.UP * 0.05
		var yaw := rng.randf() * TAU
		var buttons := 0
		for i in 240:
			if i % 40 == 0:
				yaw += rng.randf_range(-0.9, 0.9)
				buttons = [Config.B_SPRINT, Config.B_SPRINT | Config.B_JUMP, Config.B_SPRINT | Config.B_SLIDE, 0, Config.B_DASH][rng.randi() % 5]
			PlayerMotor.step(body, s, Vector2(0, -1), yaw, 0.0, buttons)
		if not s.pos.is_finite():
			failures += 1
			print(" FAIL  nowhere at all, from %s" % from)
		elif s.grounded and s.pos.y > -20.0 and not _free(body, s.pos, s.who):
			failures += 1
			print(" FAIL  stuck at %s as %d" % [var_to_str(s.pos), s.who])
	print("%s: %d runs, %d stuck" % ["PASS" if failures == 0 else "FAIL", done, failures])
	quit(1 if failures else 0)


## Whether somebody standing at `at` can walk a metre away in any direction, jumping if it takes that.
func _free(body: CharacterBody3D, at: Vector3, who: int) -> bool:
	for jump: int in [0, Config.B_JUMP]:
		for d in 12:
			var s := PlayerMotor.MotorState.new()
			s.who = who
			s.pos = at
			for i in 60:
				PlayerMotor.step(body, s, Vector2(0, -1), TAU * d / 12.0, 0.0, jump if i % 20 < 10 else 0)
			if Vector2(s.pos.x - at.x, s.pos.z - at.z).length() > 1.0:
				return true
	return false


## How far 2 s of holding the stick one way takes somebody.
func _goes(body: CharacterBody3D, at: Vector3, yaw: float) -> float:
	var s := PlayerMotor.MotorState.new()
	s.pos = at
	s.grounded = true
	for i in 120:
		PlayerMotor.step(body, s, Vector2(0, -1), yaw, 0.0, Config.B_SPRINT)
	return Vector2(s.pos.x - at.x, s.pos.z - at.z).length()
