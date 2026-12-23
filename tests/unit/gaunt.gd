extends SceneTree
## The Gaunt's body is worked out, not animated, so what must always be true of it is checked: bones keep their length, hands and feet
## that hold the ground stay where they are, and no number runs away, on a slope, at a run, at ten frames a second and with less motion.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/gaunt.gd

var failures := 0
var checks := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	for pose: String in Gaunt.POSES:
		check(Gaunt.POSES[pose].size() == Gaunt.SIZE, "%s says everything a pose has to (%d of %d)" % [pose, Gaunt.POSES[pose].size(), Gaunt.SIZE])
	_poses()
	_through("standing", Gaunt.Mood.STANDS, 0.0, 1.0 / 60.0, false)
	_through("dropping", Gaunt.Mood.DROPS, 0.0, 1.0 / 60.0, false)
	_through("running", Gaunt.Mood.RUNS, Caller.SPEED, 1.0 / 60.0, false)
	_through("running at ten frames a second", Gaunt.Mood.RUNS, Caller.SPEED, 0.1, false)
	_through("running with less motion", Gaunt.Mood.RUNS, Caller.SPEED, 1.0 / 60.0, true)
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures > 0 else 0)


func _slope(at: Vector3) -> float:
	return at.x * 0.18 + 0.3 * sin(at.z * 0.7)


func _made() -> Gaunt:
	var g := Gaunt.create()
	root.add_child(g)
	g.ground = _slope
	return g


## In every pose, at rest: hands and feet that are meant to hold the ground do.
func _poses() -> void:
	for pose: String in Gaunt.POSES:
		var g := _made()
		g.set_mood(Gaunt.Mood.HANGS)
		g.calm = true
		g.take(pose, true)
		g.put(Vector3.ZERO, 0.0)
		for n in 60:
			g.drive(1.0 / 60.0, Vector3.ZERO, 0.0)
		var worst := 0.0
		for k in 4:
			if k < 2 and Gaunt.POSES[pose][[Gaunt.AL_GRIP, Gaunt.AR_GRIP][k]] < 0.5:
				continue
			worst = maxf(worst, _gap(g, k))
		check(worst < 0.05, "%s: what holds the ground reaches it (%.3f m off)" % [pose, worst])
		g.free()


## How far a wrist or an ankle is from where its hold puts it.
func _gap(g: Gaunt, k: int) -> float:
	var bone: String = ["hand_l", "hand_r", "foot_l", "foot_r"][k]
	var at := g._at + g._bones.get_bone_global_pose(g._bones.find_bone(bone)).origin
	return at.distance_to(g._held[k] + Vector3.UP * (0.075 if k < 2 else 0.15))


func _through(what: String, mood: Gaunt.Mood, speed: float, dt: float, calm: bool) -> void:
	var g := _made()
	g.calm = calm
	g.set_mood(mood)
	var at := Vector3(0, _slope(Vector3.ZERO), 0)
	var sane := true
	var stretched := 0.0
	var slid := 0.0
	var before: Array[Vector3] = []
	var lowest := INF
	var poses := {}
	for n in roundi(20.0 / dt):
		at.z += speed * dt
		at.y = _slope(at)
		g.prey = at + Vector3(2, 1.5, 9)
		g.drive(dt, at, 0.0)
		poses[g._pose] = true
		for v in g._now:
			sane = sane and is_finite(v) and absf(v) < 2000.0
		for b in g._bones.get_bone_count():
			var pose := g._bones.get_bone_global_pose(b)
			sane = sane and pose.is_finite()
			var parent := g._bones.get_bone_parent(b)
			if parent >= 0:
				var long := pose.origin.distance_to(g._bones.get_bone_global_pose(parent).origin)
				stretched = maxf(stretched, absf(long - g._rest[b].origin.distance_to(g._rest[parent].origin)))
		for k in range(2, 4):
			if before.size() == 4 and g._step[k] >= 1.0 and g._step[k] == g.get_meta(&"s%d" % k, 0.0):
				slid = maxf(slid, before[k].distance_to(g._held[k]))
			g.set_meta(&"s%d" % k, g._step[k])
		before = g._held.duplicate()
		lowest = minf(lowest, g._bones.get_bone_global_pose(0).origin.y)
	check(sane, "%s: every number stays a number" % what)
	check(stretched < 0.002, "%s: no bone changes its length (%.4f m)" % [what, stretched])
	check(slid < 0.001, "%s: a foot that is down doesn't slide (%.4f m)" % [what, slid])
	check(lowest > 0.4, "%s: the pelvis stays off the ground (%.2f m)" % [what, lowest])
	check(poses.size() >= 2, "%s: it doesn't settle into one shape (%s)" % [what, ", ".join(poses.keys())])
	g.free()
