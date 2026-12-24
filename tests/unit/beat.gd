extends SceneTree
## People far from the camera move their bones less often. They must still be where they would have been, and be back at once when somebody comes near.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/beat.gd

const POINT := 0.0009  # radians one point of a phone's screen covers, 1170 of them over sixty degrees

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
	Footing.eye = Vector3.ZERO
	Footing.ahead = Vector3.FORWARD
	_rates()
	await _walks()
	await _hidden()
	await _comes_back()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _rates() -> void:
	var last := 1
	var grows := true
	for away in range(0, 300, 5):
		var beat := Avatar.beat_at(away, false, true)
		grows = grows and beat >= last
		last = beat
	check(grows and last > 1 and last <= 6, "the further away, the less often, and never less than ten times a second")
	check(Avatar.beat_at(30.0, false, true) == 1, "nobody within thirty metres skips a frame")
	check(Avatar.beat_at(20.0, true, true) == 2, "behind the camera every other frame does")
	check(Avatar.beat_at(3.0, true, false) == 1, "whoever plays keeps moving while the camera hides them")
	check(Avatar.beat_at(250.0, false, false) == 0, "one that isn't drawn doesn't move")


func _someone(away: float) -> Avatar:
	var a := Avatar.create("scout", false)
	root.add_child(a)
	a.position = Vector3(0, 0, -away)
	return a


func _walk(a: Avatar, frames: int) -> int:
	var moved := 0
	var before := _legs(a)
	for i in frames:
		a.drive(1.0 / 60.0, Avatar.motion(Vector3(0, 0, 2.8), 0.0))
		await process_frame
		var now := _legs(a)
		moved += int(_apart(before, now) > 0.0001)
		before = now
	return moved


func _legs(a: Avatar) -> Array:
	return ["hand_l", "hand_r", "foot_l", "foot_r"].map(func(n: String) -> Vector3: return a.skeleton.get_bone_global_pose(a.skeleton.find_bone(n)).origin)


func _apart(one: Array, two: Array) -> float:
	var most := 0.0
	for i in one.size():
		most = maxf(most, one[i].distance_to(two[i]))
	return most


## The same walk near and far, started together: at the end both are in the same place of the same step.
func _walks() -> void:
	for away: float in [50.0, 90.0, 180.0]:
		var near := _someone(5.0)
		var far := _someone(away)
		var beat := Avatar.beat_at(away, false, true)
		var worst := 0.0
		var moved := 0
		var before := _legs(far)
		for i in 180:
			for a: Avatar in [near, far]:
				a.drive(1.0 / 60.0, Avatar.motion(Vector3(0, 0, 2.8), 0.0))
			await process_frame
			var now := _legs(far)
			if _apart(before, now) > 0.0001:
				moved += 1
				if i > 60:
					worst = maxf(worst, _apart(now, _legs(near)))
			before = now
		check(absi(moved - 180 / beat) <= 3, "at %d m the bones moved in %d of 180 frames" % [int(away), moved])
		check(worst / away < POINT * 1.5, "and were at most %.3f m from where they would have been, %.1f points on a phone" % [worst, worst / away / POINT])
		near.queue_free()
		far.queue_free()
		await process_frame


func _hidden() -> void:
	var a := _someone(250.0)
	await _walk(a, 20)
	a.visible = false
	await _walk(a, 2)
	check(await _walk(a, 30) == 0, "out of sight nothing moves")
	a.visible = true
	check(await _walk(a, 2) >= 1, "seen again it moves at once")
	a.queue_free()


## Stopped by a blow and turned to a statue far away, then near: neither may leave it stuck.
func _comes_back() -> void:
	var a := _someone(90.0)
	await _walk(a, 20)
	a.catch_for(0.3)
	await _walk(a, 3)
	check(await _walk(a, 10) == 0, "a blow stops it far away too")
	await _walk(a, 10)
	check(await _walk(a, 30) >= 8, "and it goes on")
	a.position.z = -5.0
	await _walk(a, 2)
	var n: int = await _walk(a, 30)
	check(n >= 29, "come near it moves every frame again (%d of 30)" % n)
	a.freeze(true)
	await _walk(a, 2)
	a.position.z = -90.0
	check(await _walk(a, 30) == 0, "a statue stays one when it is far")
	a.freeze(false)
	check(await _walk(a, 30) >= 8, "and wakes there")
	a.queue_free()
