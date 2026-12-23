extends SceneTree
## What a shot meets is worked out by whoever sees it, from the ray alone. Here it is asked of known places in the valley.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/struck.gd

var failures := 0
var checks := 0
var room: Room
var battle := Battle.new()


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	for i in 5:
		await physics_frame
	battle.world = room.world
	check(_down(Vector3(78, 0, 40)) == Battle.Stuff.SNOW, "the shore of the lake is snow")
	check(_down(Vector3(30, 0, 30)) == Battle.Stuff.ICE, "the lake is ice")
	for part: Array in [["CabinWalls", Battle.Stuff.WOOD, "the cabin's walls are wood"], ["LodgeWalls", Battle.Stuff.WOOD, "the lodge's walls are wood"],
			["RelayMast", Battle.Stuff.IRON, "the mast is iron"], ["StonesArchive", Battle.Stuff.ROCK, "a boulder is stone"]]:
		_side(part[0], part[1], part[2])
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	battle.free()
	quit(1 if failures else 0)


func _ray(from: Vector3, to: Vector3) -> Dictionary:
	return room.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, Config.LAYER_WORLD))


func _down(at: Vector3) -> int:
	var hit := _ray(at + Vector3.UP * 6.0, at + Vector3.DOWN * 10.0)
	return battle.stuff_of(hit) if not hit.is_empty() else -1


## Every upright face that can be hit from six metres off, all round every body of that name.
func _side(start: String, what: int, says: String) -> void:
	var met := 0
	var wrong := 0
	for body: Node in room.find_children("*", "StaticBody3D", true, false):
		if not String(body.name).begins_with(start):
			continue
		for shape: CollisionShape3D in body.find_children("*", "CollisionShape3D", true, false):
			var mid := shape.global_transform * shape.shape.get_debug_mesh().get_aabb().get_center()
			for k in 12:
				var hit := _ray(mid + Vector3(sin(k * TAU / 12.0) * 6.0, 0.4, cos(k * TAU / 12.0) * 6.0), mid)
				if hit.is_empty() or hit.collider != body or absf(hit.normal.y) > 0.5:
					continue
				met += 1
				wrong += int(battle.stuff_of(hit) != what)
	check(met > 0 and wrong == 0, "%s (%d of %d)" % [says, met - wrong, met])
