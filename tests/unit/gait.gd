extends SceneTree
## How people carry their feet: planted ones stay where they are, at a stroll as much as at a run.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/gait.gd

const PEOPLE := ["scout", "tracker", "courier", "ranger", "freya", "orm", "mira"]

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	await process_frame
	for who: String in PEOPLE:
		var worst := 0.0
		var said := ""
		for way: Array in [[Vector3(0, 0, 0.6), false], [Vector3(0, 0, 1.5), false], [Vector3(0, 0, 2.8), false], [Vector3(0, 0, -2.6), true], [Vector3(2.6, 0, 0), true], [Vector3(3.2, 0, 3.2), true]]:
			if way[1] and who == "orm":
				continue  # he never raises a weapon
			var slip := await _slip(who, way[0], way[1])
			said += " %.2f" % slip
			worst = maxf(worst, slip)
		_check(worst < 0.6, "%s: planted feet drift at%s m/s" % [who, said])
	print("%s %d failures" % ["PASS" if failures == 0 else "FAIL", failures])
	quit(1 if failures else 0)


func _check(ok: bool, what: String) -> void:
	failures += int(not ok)
	print(("  ok   " if ok else " FAIL  ") + what)


## The usual speed, in m/s, of a foot that is on the ground while its owner goes `vel`.
func _slip(who: String, vel: Vector3, aiming: bool) -> float:
	var a := Avatar.create(who, false)
	root.add_child(a)
	var m := Avatar.motion(vel, 0.0)
	m.aiming = aiming
	var feet := [a.skeleton.find_bone("foot_l"), a.skeleton.find_bone("foot_r")]
	var rows := [PackedVector3Array(), PackedVector3Array()]
	for i in 150:
		a.position += vel / 60.0
		a.drive(1.0 / 60.0, m)
		await process_frame
		if i > 40:
			for k in 2:
				rows[k].append((a.skeleton.global_transform * a.skeleton.get_bone_global_pose(feet[k])).origin)
	var slips := PackedFloat32Array()
	for row: PackedVector3Array in rows:
		var low := INF
		for p in row:
			low = minf(low, p.y)
		for i in range(1, row.size()):
			if maxf(row[i].y, row[i - 1].y) < low + 0.02:
				slips.append(absf((row[i] - row[i - 1]).dot(vel.normalized())) * 60.0)
	slips.sort()
	a.queue_free()
	return slips[slips.size() / 2] if not slips.is_empty() else INF
