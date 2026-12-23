# Run with Godot --headless --script tools/art/collection/check.gd -- /absolute/path/to/assets/people
extends SceneTree

# Dressed bind height and distance between upper arm pivots in metres.
const FIT := {
	"kira": Vector2(1.48, 0.256),
	"eli": Vector2(1.74, 0.343),
	"boden": Vector2(2.05, 0.549),
	"silva": Vector2(1.89, 0.273),
}

var failures := 0
var completed := 0

func check(ok: bool, context: String) -> void:
	if not ok:
		push_error(context)
		failures += 1

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	for id in ["kira", "eli", "boden", "silva"]:
		test(folder.path_join(id))
	check(completed == 4, "incomplete run")
	print("Party checks failed ", failures)
	quit(1 if failures else 0)

func test(base: String) -> void:
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(base + ".json"))
	var file := base + ".glb"
	check(FileAccess.get_sha256(file) == info.sha256, file + " checksum")
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(file, state) != OK:
		check(false, file + " import")
		return
	var model := doc.generate_scene(state, 60)
	root.add_child(model)
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
	var sk: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	var mesh: ImporterMesh = state.get_meshes()[0].mesh
	check(sk.get_bone_count() == 42 and sk.get_bone_count() == info.bones, file + " rig")
	for bone in ["back_socket", "hand_socket_l", "hand_socket_r", "head", "hips"]:
		check(sk.find_bone(bone) >= 0, file + " " + bone)
	check(mesh.get_surface_count() == 1, file + " surfaces")
	var arrays := mesh.get_surface_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var joints: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	check(arrays[Mesh.ARRAY_INDEX].size() == 3 * int(info.triangles) and info.triangles <= 16000, file + " triangles")
	check(weights.size() == vertices.size() * 4, file + " influences")
	var feet := [sk.find_bone("foot_l"), sk.find_bone("foot_r")]
	var skin: Skin = state.get_skins()[0].godot_skin
	var leg_side := {}
	for side in ["l", "r"]:
		for part in ["upper_leg_", "lower_leg_", "foot_"]:
			leg_side[sk.find_bone(part + side)] = 1 if side == "l" else -1
	var crossed := 0
	var soles := [[], []]
	var top := -INF
	var bottom := INF
	for i in vertices.size():
		top = maxf(top, vertices[i].y)
		bottom = minf(bottom, vertices[i].y)
		var total := 0.0
		for j in range(4*i, 4*i+4):
			total += weights[j]
			check(joints[j] >= 0 and joints[j] < sk.get_bone_count(), file + " bad joint")
			var bone := skin.get_bind_bone(joints[j])
			if weights[j] > 0.01 and vertices[i].x * leg_side.get(bone, 0) < -0.001:
				crossed += 1
			var side := feet.find(bone)
			if side >= 0 and weights[j] > 0.99 and vertices[i].y < 0.03:
				soles[side].append(skin.get_bind_pose(joints[j]) * vertices[i])
		check(vertices[i].is_finite() and absf(total - 1) < 0.001, file + " skin")
	check(crossed == 0, file + " opposite leg influences %d" % crossed)
	var span := sk.get_bone_global_rest(sk.find_bone("upper_arm_l")).origin.distance_to(
		sk.get_bone_global_rest(sk.find_bone("upper_arm_r")).origin)
	var expected: Vector2 = FIT[info.id]
	print(info.id, " dressed height %.3f m, shoulder span %.3f m" % [top-bottom, span])
	check(absf(top-bottom-expected.x) < 0.005 and absf(bottom) < 0.001, file + " dressed height")
	check(absf(span-expected.y) < 0.005, file + " shoulder span")
	var required := "idle idle_look walk run sprint walk_back strafe_l strafe_r turn_l turn_r jump fall land land_hard interact cast".split(" ")
	for clip in required:
		check(player.has_animation(clip) and info.clips.has(clip), file + " missing " + clip)
	for clip: String in info.clips:
		if not player.has_animation(clip):
			continue
		var anim := player.get_animation(clip)
		var loop: bool = info.clips[clip].loop
		var duration := anim.length
		check(absf(info.clips[clip].duration - duration) < 0.001, file + " duration " + clip)
		player.play(clip)
		var first := []
		var frames := roundi(duration * 60)
		var low := INF
		var previous := [[], []]
		var count := [0, 0]
		var worst := 0.0
		var reach := [Vector2(INF,-INF),Vector2(INF,-INF)]
		var speed := float(info.speeds.get(clip, 0.0))
		var direction: Vector3 = {"walk_back": Vector3.FORWARD, "strafe_l": Vector3.RIGHT, "strafe_r": Vector3.LEFT}.get(clip, Vector3.BACK)
		for f in frames+1:
			player.seek(duration * f / frames, true)
			sk.force_update_all_bone_transforms()
			for i in sk.get_bone_count():
				var p := sk.get_bone_global_pose(i)
				check(p.is_finite(), file + " invalid pose " + clip)
				if f == 0:
					first.append(p)
				elif loop and f == frames:
					check(p.origin.distance_to(first[i].origin) < 0.001 and p.basis.get_rotation_quaternion().angle_to(first[i].basis.get_rotation_quaternion()) < 0.01, file + " loop " + clip)
			if speed <= 0:
				continue
			for side in 2:
				var hand := sk.find_bone("hand_l" if side == 0 else "hand_r")
				var z := sk.get_bone_global_pose(hand).origin.z - sk.get_bone_global_pose(sk.find_bone("hips")).origin.z
				reach[side] = Vector2(minf(z, reach[side].x), maxf(z, reach[side].y))
				var foot := sk.get_bone_global_pose(feet[side])
				var height := INF
				var velocity := Vector3.ZERO
				var current := []
				for j in soles[side].size():
					var point: Vector3 = foot * soles[side][j]
					low = minf(low, point.y)
					current.append(point)
					if f > 0 and maxf(point.y, previous[side][j].y) < height:
						height = maxf(point.y, previous[side][j].y)
						velocity = (point - previous[side][j]) * 60.0
				previous[side] = current
				if height < 0.004:
					velocity.y = 0.0
					worst = maxf(worst, (velocity / speed + direction).length())
					count[side] += 1
		if speed > 0:
			print(info.id, " ", clip, " slide %.2f%% minimum %.2f mm" % [100*worst,1000*low])
			check(count.min() > 0 and low >= -0.002 and worst <= 0.03, file + " contact " + clip)
		if clip in ["run", "sprint"]:
			for r: Vector2 in reach:
				check(r.y - r.x > 0.3, file + " restricted arm swing in " + clip)
			print("arm travel %.2f / %.2f m" % [reach[0].y-reach[0].x, reach[1].y-reach[1].x])
	print(info.id, " ", info.triangles, " triangles, ", sk.get_bone_count(), " bones, ", player.get_animation_list().size(), " clips")
	model.free()
	completed += 1
