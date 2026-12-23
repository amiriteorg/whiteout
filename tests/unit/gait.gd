extends SceneTree
## How people carry their feet: planted ones stay where they are, at a stroll as much as at a run, and no leg spins about its own bone.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/gait.gd

const PEOPLE := ["scout", "tracker", "courier", "ranger", "freya", "orm", "mira"]
const LEGS := ["upper_leg_l", "upper_leg_r", "lower_leg_l", "lower_leg_r"]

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
	var rise := await _rise()
	_check(rise > 0.3, "whoever is brought back takes %.2f s to stand up" % rise)
	for who: String in PEOPLE + ["tor", "edda", "ivar", "runa", "soren", "aksel"]:
		var spin := _spin(who)
		_check(spin[0] < 45.0, "%s: a leg turns about its own bone by at most %.0f degrees in a thirtieth of a second (%s)" % [who, spin[0], spin[1]])
	for kind: String in ["hare", "stoat", "fox", "wolf", "snow_leopard"]:
		var slip := await _paws(kind)
		_check(slip < 1.0, "%s: at a run the hind feet drift at %.2f m/s while they are down" % [kind, slip])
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


## The usual speed of a running animal's hind feet along the ground, in m/s, while they are on it. Watched in slow motion:
## a hare's whole stride is 18 frames at the normal pace, and always the same 18, so which of them touch the ground would be luck.
func _paws(kind: String) -> float:
	var herd := Creatures.new()
	root.add_child(herd)
	herd.reset([], [[1, kind]])
	var skeleton: Skeleton3D = herd.animals[1].node.find_children("*", "Skeleton3D", true, false)[0]
	var rows := [PackedVector3Array(), PackedVector3Array()]
	skeleton.skeleton_updated.connect(func() -> void:
		for k in 2:
			rows[k].append((skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone(["hind_foot_l", "hind_foot_r"][k]))).origin))
	const FINE := 4
	Engine.time_scale = 1.0 / FINE
	for i in range(1, 240 * FINE + 1):
		var z: float = Animal.SPECS[kind].run * i / 60.0 / FINE
		if i % (12 * FINE) == 1:
			herd.snapshot(i / FINE, [], [[1, 0.0, 0.0, z, 0.0, Animal.State.RUN]])
		herd.update(1.0 / 60.0 / FINE, float(i) / FINE, Vector3(6, 1, z), Vector3.INF)
		await process_frame
	Engine.time_scale = 1.0
	var slips := PackedFloat32Array()
	for row: PackedVector3Array in rows:
		row = row.slice(90 * FINE)
		var low := INF
		for p in row:
			low = minf(low, p.y)
		for i in range(1, row.size()):
			if maxf(row[i].y, row[i - 1].y) < low + 0.012:
				slips.append(absf(row[i].z - row[i - 1].z) * 60.0 * FINE)
	herd.queue_free()
	slips.sort()
	_check(slips.size() > 20, "%s: seen on the ground %d times" % [kind, slips.size()])
	return slips[slips.size() / 2] if not slips.is_empty() else INF


## Seconds the hips need from nearly down to nearly up.
func _rise() -> float:
	var a := Avatar.create("scout", false)
	root.add_child(a)
	var m := Avatar.motion(Vector3.ZERO, 0.0)
	var heights := PackedFloat32Array()
	for i in 200:
		m.downed = i >= 40 and i < 120
		a.drive(1.0 / 60.0, m)
		await process_frame
		heights.append(a.skeleton.get_bone_global_pose(a.skeleton.find_bone("hips")).origin.y)
	a.queue_free()
	var low := heights[118]
	var high := heights[199]
	var out := 0
	for i in range(120, 200):
		out += int(heights[i] > lerpf(low, high, 0.1) and heights[i] < lerpf(low, high, 0.9))
	return out / 60.0


## [the largest turn of a leg bone about its own length from one key to the next, in degrees, where].
func _spin(who: String) -> Array:
	var node: Node3D = (load("res://assets/models/characters/%s.glb" % who) as PackedScene).instantiate()
	var player: AnimationPlayer = node.find_children("*", "AnimationPlayer", true, false)[0]
	var worst := [0.0, "-"]
	for clip in player.get_animation_list():
		var anim := player.get_animation(clip)
		for t in anim.get_track_count():
			var bone := String(anim.track_get_path(t).get_concatenated_subnames())
			if anim.track_get_type(t) != Animation.TYPE_ROTATION_3D or not bone in LEGS:
				continue
			for k in range(1, int(anim.length * 30.0) + 1):
				var turn := anim.rotation_track_interpolate(t, (k - 1) / 30.0).inverse() * anim.rotation_track_interpolate(t, k / 30.0)
				var about := rad_to_deg(absf(2.0 * atan2(turn.y, turn.w)))
				about = minf(about, 360.0 - about)
				if about > worst[0]:
					worst = [about, "%s %s at %.2f s" % [clip, bone, k / 30.0]]
	node.free()
	return worst
