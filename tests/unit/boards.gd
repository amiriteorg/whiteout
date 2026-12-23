extends SceneTree
## Nobody leaves prints in snow, or hears it, where the floor is planks: every deck and room is known, and only those.
##   tools/godot.sh --headless --path game -s ../tests/unit/boards.gd

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var place := Node3D.new()
	root.add_child(place)
	var world := WorldBuilder.build(place, true)
	await physics_frame
	await physics_frame
	for spot: Array in [
			["lodge", Vector3(-3, 1.4, 4.6)], ["lodge", Vector3(3, 1.4, 4.6)], ["cabin", Vector3(-2, 1.4, 4.0)], ["cabin", Vector3(-1, 1.4, 0)],
			["storage_office", Vector3(-1, 1.4, 1)], ["relay_station", Vector3(3, 1.4, 1)], ["observatory", Vector3(0, 1.4, 3)],
			["pier", Vector3(0.3, 2.4, 2)], ["pier", Vector3(-0.3, 2.4, 13)], ["trestle", Vector3(0, 1.4, 20)], ["trestle", Vector3(0, 1.4, -20)],
			["pass_gate", Vector3(-9.5, 1.4, 1.5)]]:
		var floor_ := _under(place, _at(world, spot))
		_check(floor_ != Vector3.INF and WorldBuilder.on_boards(world, floor_), "planks at %s %s" % spot)
	for spot: Array in [
			["lodge", Vector3(3, 4, 11)], ["lodge", Vector3(-9, 4, 0)], ["cabin", Vector3(-2, 4, 12)], ["cabin", Vector3(6, 4, 0)],
			["relay_station", Vector3(0, 4, 9)], ["observatory", Vector3(0, 4, 12)], ["pier", Vector3(4, 4, 6)], ["pass_gate", Vector3(0, 4, 6)]]:
		var floor_ := _under(place, _at(world, spot))
		_check(floor_ != Vector3.INF and not WorldBuilder.on_boards(world, floor_), "no planks at %s %s" % spot)
	for model: String in ["cabin", "storage_office", "relay_station"]:  # and the hill does not come up through any of them
		var half := Vector2(Lamps.ROOMS[model][0] - 0.3, Lamps.ROOMS[model][1] - 0.3)
		var through := 0
		for i in 400:
			var at := _at(world, [model, Vector3(lerpf(-half.x, half.x, (i % 20) / 19.0), 0.8, lerpf(-half.y, half.y, floorf(i / 20.0) / 19.0))])
			var hit := place.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at, at + Vector3.DOWN * 3.0, Config.LAYER_WORLD))
			through += int(not hit.is_empty() and "errain" in str(hit.collider.get_path()))
		_check(through == 0, "snow comes through the floor of the %s in %d of 400 places" % [model, through])
	print("PASS" if failures == 0 else "FAIL: %d" % failures)
	quit(1 if failures else 0)


func _at(world: WorldBuilder.World, spot: Array) -> Vector3:
	return (world.root.get_node(spot[0]) as Node3D).transform * (spot[1] as Vector3)


func _under(place: Node3D, from: Vector3) -> Vector3:
	var hit := place.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * 12.0, Config.LAYER_WORLD))
	return hit.position if not hit.is_empty() else Vector3.INF


func _check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
		print(" FAIL  ", what)
