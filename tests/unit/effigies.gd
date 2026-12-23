extends SceneTree
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/effigies.gd
## A straw figure keeps still while it is in the picture, turns to you once it isn't, and stays where it stands.

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	print("  ok   " if ok else " FAIL  ", what)
	failures += int(not ok)


func _run() -> void:
	var world := WorldBuilder.build(root, false)
	var figures := Effigies.new()
	root.add_child(figures)
	var camera := Camera3D.new()
	root.add_child(camera)
	await physics_frame
	await physics_frame
	var places: Array = world.effigies
	var here: Vector3 = world.landmarks.refuge + Vector3(-25, 0, -30)
	figures.rebuild([[here.x, here.z, 2.0, "crate"]] if places.is_empty() else places)
	check(figures._figures.size() == maxi(places.size(), 1), "every figure in the layout stands (%d)" % figures._figures.size())
	var node: Node3D = figures._figures[0].node
	var at := node.position
	var facing := node.rotation.y
	var me := at + Vector3(0, 0, 8)
	camera.look_at_from_position(me + Vector3.UP * 1.6, at + Vector3.UP)
	for i in 300:
		figures.update(1.0 / 60, camera, me)
	check(is_equal_approx(node.rotation.y, facing), "it keeps still while you look")
	camera.look_at_from_position(me + Vector3.UP * 1.6, me + Vector3(0, 1.6, 9))
	for i in 60:
		figures.update(1.0 / 60, camera, me)
	check(is_equal_approx(node.rotation.y, facing), "a glance away is not enough")
	for i in 60:
		figures.update(1.0 / 60, camera, me)
	check(absf(angle_difference(node.rotation.y, 0.0)) < 0.01, "look away for longer and it faces you")
	check(node.position == at, "it never leaves its pole")
	for p: Array in places:
		for key: String in world.spots:
			var spot: Array = world.spots[key]
			if Vector2(p[0], p[1]).distance_to(Vector2(spot[0], spot[2])) < 5.0:
				check(false, "%s stands on top of %s" % [p[3], key])
	print("%s effigies: %d failures" % ["PASS" if failures == 0 else "FAIL", failures])
	quit(mini(failures, 1))
