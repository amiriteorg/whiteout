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
	await _pauses()
	await _sheds()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	battle.free()
	quit(1 if failures else 0)


## A blow that lands stops whoever it lands on for a moment, whatever they are and however they are moved.
func _pauses() -> void:
	var creatures := Creatures.new()
	root.add_child(creatures)
	for kind: String in Hostile.SPECS:
		creatures.reset([[5, kind]], [])
		var body: Avatar = creatures.hostiles[5].avatar
		body.visible = true
		var state: int = Hostile.State.AWAKE
		var apart := func(frames: int) -> float:
			var most := 0.0
			var before := _bones(body)
			for i in frames:
				if body is Titan:
					(body as Titan).act(0.0, state, 4.0)
				else:
					body.pose(1.0 / 60.0, 0.0, "chase")
				await process_frame
				var now := _bones(body)
				for b in now.size():
					most = maxf(most, now[b].distance_to(before[b]))
			return most
		await apart.call(30)
		var runs: float = await apart.call(5)
		body.catch_for(0.2)
		await apart.call(1)
		var held: float = await apart.call(8)
		await apart.call(12)
		var again: float = await apart.call(5)
		check(runs > 0.01 and held < runs * 0.2 and again > 0.01, "%s stops when a blow lands and goes on after (%.0f, %.0f, %.0f mm)" % [kind, runs * 1000.0, held * 1000.0, again * 1000.0])
	creatures.free()


## The snow bursts off a Still One as it wakes. It does not grow back between two blows, only when it stands there whole again.
func _sheds() -> void:
	const S := Hostile.State
	var creatures := Creatures.new()
	root.add_child(creatures)
	for kind: String in Hostile.SPECS:
		creatures.reset([[5, kind]], [])
		var body: Avatar = creatures.hostiles[5].avatar
		if body is Titan:  # nothing lies on those, and nothing may go wrong for it
			for i in Hostile.State.size():
				creatures.snapshot(i + 1.0, [[5, 0.0, 0.0, 0.0, 0.0, i, 60, 0]], null)
				creatures.update(1.0 / 60.0, i + 1.0, Vector3(0, 1, 4), Vector3(0, 1, 4))
				await process_frame
			check(creatures.hostiles[5].state == Hostile.State.size() - 1, "%s goes through all its states" % kind)
			continue
		var seen := {"most": 0.0, "least": 9.0}
		body.skeleton.skeleton_updated.connect(func() -> void:
			for bone: String in ["rime_hood", "rime_l", "rime_r"]:
				var wide := body.skeleton.get_bone_pose_scale(body.skeleton.find_bone(bone)).x
				seen.most = maxf(seen.most, wide)
				seen.least = minf(seen.least, wide))
		var tick := 0.0
		var said := {}
		for part: Array in [["before", S.STILL, 40], ["", S.WAKE, 54], ["", S.AWAKE, 20], ["recover", S.RECOVER, 50], ["", S.WINDUP, 20], ["search", S.SEARCH, 50], ["", S.DOWN, 60], ["", S.STILL, 40], ["whole", S.STILL, 10]]:
			seen.most = 0.0
			seen.least = 9.0
			for i in part[2]:
				tick += 1.0
				creatures.snapshot(tick, [[5, 0.0, 0.0, 0.0, 0.0, part[1], 60, 0]], null)
				creatures.update(1.0 / 60.0, tick, Vector3(0, 1, 4), Vector3(0, 1, 4))
				await process_frame
			said[part[0]] = [seen.least, seen.most]
		check(said.before[0] > 0.95, "%s has snow on it while it stands still (%.2f)" % [kind, said.before[0]])
		check(said.recover[1] < 0.05 and said.search[1] < 0.05, "%s grows none back between two blows (%.2f, %.2f)" % [kind, said.recover[1], said.search[1]])
		check(said.whole[0] > 0.95, "%s has it again when it is whole again (%.2f)" % [kind, said.whole[0]])
	creatures.free()


func _bones(body: Avatar) -> PackedVector3Array:
	var out := PackedVector3Array()
	for b in body.skeleton.get_bone_count():
		if body.skeleton.get_bone_name(b) in ["hand_l", "hand_r", "hips", "chest", "head"]:
			out.append(body.skeleton.get_bone_global_pose(b).origin)
	return out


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
