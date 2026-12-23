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
	# Where a bot stood for eight minutes with every direction refused: touching the ice and the side of a floe at once.
	if not _free(body, Vector3(68.3529, 0.0009, 9.5566), 0):
		failures += 1
		print(" FAIL  stuck between the ice and a floe")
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
