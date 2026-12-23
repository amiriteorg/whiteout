extends SceneTree
## Inverse kinematics measured: how far soles hang above or sink into a slope and a step, with and without `Footing`.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/feet.gd

const SLOPE := deg_to_rad(20.0)

var failures := 0
var _worst := 0.0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var ramp := _slab(Vector3(0, 0, 0), Vector3(40, 1, 40))
	ramp.rotation.x = SLOPE
	_slab(Vector3(100, -0.5, 0), Vector3(40, 1, 40))
	await physics_frame
	await physics_frame
	for who: String in ["scout", "elk", "reindeer", "wolf"]:
		for facing: float in [0.0, PI * 0.5]:
			var flat: Array = await _soles(who, Vector3(100, 0, 0), facing, true)
			var off: Array = await _soles(who, Vector3.ZERO, facing, false)
			var on: Array = await _soles(who, Vector3.ZERO, facing, true)
			var before := _error(off, flat)
			var after := _error(on, flat)
			var ok := after < 0.05 * maxf(_size(who), 1.0) and after < before
			failures += int(not ok)
			print("%s %s %s: worst sole error %.3f m without, %.3f m with" % ["  ok  " if ok else " FAIL ", who, "up the slope" if facing == 0.0 else "across it", before, after])
	print("%s %d failures" % ["PASS" if failures == 0 else "FAIL", failures])
	quit(1 if failures else 0)


func _size(who: String) -> float:
	return Spirit.KINDS.get(who, Animal.SPECS.get(who, {"size": 1.0})).size


func _error(slope: Array, flat: Array) -> float:
	var worst := 0.0
	for i in slope.size():
		worst = maxf(worst, absf(slope[i] - flat[i]))
	return worst


func _slab(at: Vector3, size: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.collision_layer = Config.LAYER_WORLD
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)
	body.position = at
	root.add_child(body)
	return body


func _ground(at: Vector3) -> float:
	var hit := root.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * 6.0, at + Vector3.DOWN * 12.0, Config.LAYER_WORLD))
	return hit.position.y if not hit.is_empty() else -INF


## Height of every ankle above the ground right below it, standing still.
func _soles(who: String, at: Vector3, facing: float, ik: bool) -> Array:
	var node: Node3D
	var footing: Footing
	at.y = _ground(at)
	if who == "scout":
		var a := Avatar.create(who, false)
		node = a
		root.add_child(a)
		a.position = at
		footing = a.footing
		for i in 60:
			a.drive(1.0 / 60.0, Avatar.motion(Vector3.ZERO, facing))
			footing.weight = 1.0 if ik else 0.0
			await process_frame
	else:
		var path := Creatures.CREATURE % who if ResourceLoader.exists(Creatures.CREATURE % who) else Creatures.WILDLIFE % who
		node = (load(path) as PackedScene).instantiate()
		root.add_child(node)
		node.position = at
		node.rotation.y = facing
		var anim: AnimationPlayer = node.find_children("*", "AnimationPlayer", true, false)[0]
		anim.play("idle")
		footing = Footing.attach(node.find_children("*", "Skeleton3D", true, false)[0], node, _size(who))
		footing.weight = 1.0 if ik else 0.0
		for i in 60:
			await process_frame
	var out := []
	var s := footing.get_skeleton()
	# Read after every modifier has run.
	await s.skeleton_updated
	for leg in footing._legs:
		var p: Vector3 = (s.global_transform * s.get_bone_global_pose(leg[2])).origin
		out.append(p.y - _ground(p))
	node.queue_free()
	return out
