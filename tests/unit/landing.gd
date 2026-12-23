extends SceneTree
## A short sequence of slow frames on a hard landing must not turn a hero inside out.

func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var hero := Avatar.create("scout", true)
	root.add_child(hero)
	var motion := Avatar.motion(Vector3.ZERO, 0.0)
	var failed := false
	for fx in [PlayerMotor.FX_LAND_HARD, PlayerMotor.FX_JUMP, PlayerMotor.FX_FLAP]:
		hero.effect(fx)
		for frame in 15:
			hero.drive(0.1, motion)
			var body := hero._pivot.basis
			if not body.is_finite() or body.determinant() <= 0.0 or absf(body.y.length() - 1.0) > 0.25:
				print("FAIL effect %d frame %d distorted the body %s" % [fx, frame, body])
				failed = true
				break
		if failed:
			break
		if absf(hero._squash) > 0.001:
			print("FAIL did not settle after effect ", fx)
			failed = true
	hero.free()
	print("FAIL" if failed else "PASS landing at 10 fps")
	quit(int(failed))
