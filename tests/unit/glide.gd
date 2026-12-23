extends SceneTree
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/glide.gd

var failures := 0
var checks := 0
var body: CharacterBody3D


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print("FAIL ", what)


func _run() -> void:
	for ice: bool in [false, true]:
		var surface := StaticBody3D.new()
		var shape := CollisionShape3D.new()
		shape.shape = BoxShape3D.new()
		shape.shape.size = Vector3(80, 1, 500)
		surface.add_child(shape)
		surface.position = Vector3(100 if ice else 0, -0.5, 0)
		if ice:
			surface.add_to_group(&"ice")
		root.add_child(surface)
	body = PlayerMotor.make_body()
	root.add_child(body)
	await physics_frame
	await physics_frame
	_skim()
	_flare()
	_low_and_slow()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _start(height: float, speed: float, down := 0.0) -> PlayerMotor.MotorState:
	var s := PlayerMotor.MotorState.new()
	s.flying = true
	s.pos.y = height
	s.vel = Vector3(0, -down - PlayerMotor._sink(s), -speed)
	return s


func _skim() -> void:
	var low := _start(1.3, 24)
	var lake := low.copy()
	lake.pos.x = 100
	var slow := _start(1.3, 13)
	var high := _start(12, 24)
	for i in 60:
		for s: PlayerMotor.MotorState in [low, lake, slow, high]:
			PlayerMotor.step(body, s, Vector2.ZERO, 0, -0.12, 0)
	print("Level at 24 m/s from 1.30 m, after 60 ticks: snow %.3f m, lake %.3f m, speed %.3f m/s. At cruise %.3f m." % [
		low.pos.y, lake.pos.y, -low.vel.z, slow.pos.y])
	check(low.pos.y > 0.8 and low.pos.y < 1.3 and low.vel.y < 0, "a fast pass saves height but still sinks")
	check(absf(lake.pos.y - low.pos.y) < 0.001 and lake.vel == low.vel, "ground effect works over ice and snow")
	check(slow.pos.y < 0.66 and high.pos.y < 10.51 and is_equal_approx(high.vel.z, low.vel.z), "no extra lift at cruise or up high, no free speed")
	check(low.skim > 0 and lake.skim == low.skim and slow.skim == 0 and high.skim == 0, "only fast low gliders throw spray")
	var copy := low.copy()
	for i in 240:
		PlayerMotor.step(body, low, Vector2.ZERO, 0, -0.12, 0)
		PlayerMotor.step(body, copy, Vector2.ZERO, 0, -0.12, 0)
	check(low.pack() == copy.pack(), "a snapshot in the wake replays through landing")
	check(low.grounded and not low.flying, "a skim runs out as the wing slows")


func _flare() -> void:
	var dive := _start(3.0, 24, 10)
	var before := dive.vel
	var ticks := 0
	var fx := 0
	while dive.flying and ticks < 180:
		before = dive.vel
		fx = PlayerMotor.step(body, dive, Vector2.DOWN, 0, -0.55, 0)
		ticks += 1
	print("Flare from 3 m at 24 m/s forward, 11.5 m/s down: %d ticks, %.3f m travel, %.3f m/s forward, %.3f m/s down." % [
		ticks, -dive.pos.z, -before.z, -before.y])
	check(ticks >= 50 and ticks < 150 and -before.y < 2.0, "pulling back levels a dive before touchdown")
	check(dive.grounded and fx & PlayerMotor.FX_LAND and -before.z < 12.0, "the flare trades speed for a soft landing")
	var falling := _start(3.0, 24, 10)
	for i in 20:
		PlayerMotor.step(body, falling, Vector2.UP, 0, -0.55, 0)
	check(falling.grounded and falling.sliding, "leaving the nose down still runs out into a slide")


## A wing too slow to fly comes down, wherever its rider looks: near the ground it used to hang there for as long as they liked.
func _low_and_slow() -> void:
	for pitch: float in [-0.12, 0.0, 0.3, 0.7]:
		for circling: bool in [false, true]:
			var s := _start(1.5, 5)
			var worst := 0.0
			var ticks := 0
			while s.flying and ticks < 900:
				worst = maxf(worst, -s.vel.y)
				PlayerMotor.step(body, s, Vector2.UP, ticks * 0.022 if circling else 0.0, pitch, Config.B_SPRINT)
				ticks += 1
			print("Looking %.2f at 5 m/s, %s: down after %d ticks, at most %.2f m/s" % [pitch, "circling" if circling else "straight", ticks, worst])
			check(ticks < 420 and worst < 5.0, "a slow wing settles (looking %.2f, circling %s)" % [pitch, circling])
