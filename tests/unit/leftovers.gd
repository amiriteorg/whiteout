extends SceneTree
## What stays behind and whose it is: blood when it is switched off, marks after a new game, arrows in a body, doubles, ghosts, a mount just left.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/leftovers.gd

var failures := 0
var battle := Battle.new()
var fx := Fx.new()
var creatures := Creatures.new()
var magic := Magic.new()
var world := WorldBuilder.World.new()


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	failures += int(not ok)
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	var sound := Sound.new()
	var camera := Camera3D.new()
	var ground := StaticBody3D.new()
	ground.collision_layer = Config.LAYER_WORLD
	var shape := CollisionShape3D.new()
	shape.shape = WorldBoundaryShape3D.new()
	ground.add_child(shape)
	for n: Node in [fx, sound, creatures, battle, magic, camera, ground]:
		root.add_child(n)
	camera.position = Vector3(0, 2, 6)
	camera.make_current()
	battle.setup(world, fx, sound, creatures)
	battle.look_of = func(id: int) -> String: return Kit.PEOPLE[id].model
	magic.setup(world, fx, sound)
	await physics_frame
	await physics_frame
	check(Battle.rebound(Vector3(3, -4, 0), Vector3.UP).is_equal_approx(Vector3(3, 4, 0)), "a splinter comes off a floor")
	check(Battle.rebound(Vector3(3, -4, 0), Vector3.ZERO).is_equal_approx(Vector3(-3, 4, 0)), "one that begins inside a wall goes back, without an error")
	await _blood()
	await _new_game()
	await _feet()
	await _double()
	await _ghost()
	await _company()
	await _thread()
	await _arrow()
	await _mount()
	print("%s %d failures" % ["PASS" if failures == 0 else "FAIL", failures])
	quit(1 if failures else 0)


func _mess() -> void:
	battle.blood = 2
	battle.bleed(Vector3(0, 1, 0), 40, Vector3.FORWARD)
	battle.fall_apart("shards_still", Transform3D.IDENTITY, Vector3.FORWARD)
	battle.mark(Vector3.ZERO, 1.0, 2)
	fx.print_at(Vector3.ZERO, Vector3.UP, 0.0, false, 0.5)
	fx.print_at(Vector3.ZERO, Vector3.UP, 0.0, false)


func _flying() -> int:
	return battle._live.filter(func(s: Dictionary) -> bool: return s.on).size()


func _blood() -> void:
	_mess()
	await process_frame
	check(battle._bloody.count(1) > 0 and fx._red.count(1) == 1 and not battle._chunks.is_empty() and _flying() > 0, "a fight leaves blood (%d), red footprints (%d) and pieces (%d, %d)" % [battle._bloody.count(1), fx._red.count(1), battle._chunks.size(), _flying()])
	battle.blood = 0
	check(battle._bloody.count(1) == 0 and fx._red.count(1) == 0 and battle._chunks.is_empty() and _flying() == 0, "switched off in the middle of a game, all of it goes")
	battle.bleed(Vector3(0, 1, 0), 40, Vector3.FORWARD)
	battle.drip(Vector3.ZERO)
	battle.shatter(Vector3.ZERO, Vector3.FORWARD, false)
	check(battle._bloody.count(1) == 0, "and no more comes")
	creatures.reset([[1, "sentinel"], [2, "warden"], [3, "first"]], [[4, "wolf"]])
	var red := 0
	var painted := 0
	for who: Node in [creatures.hostiles[1].avatar, creatures.hostiles[2].avatar, creatures.hostiles[3].avatar, creatures.animals[4].node]:
		for mesh: MeshInstance3D in who.find_children("*", "MeshInstance3D", true, false):
			if mesh.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				painted += 1
				red += int((mesh.material_override as ShaderMaterial).get_shader_parameter("drained") != 1.0)
	check(painted > 3 and red == 0, "nor is there any painted on those one fights (%d of %d parts still red)" % [red, painted])
	battle.blood = 2
	check(Creatures.hide_of().get_shader_parameter("drained") == 0.0, "switched on again, it is back on them")
	battle.blood = 0


func _new_game() -> void:
	_mess()
	fx.beacon(Vector3.ZERO, Color.WHITE)
	fx.ring(Vector3.ZERO, 3.0, Color.WHITE)
	fx.lance(3, Vector3.ZERO, Vector3.FORWARD)
	var before := fx.get_child_count()
	battle.reset([])
	await process_frame
	check(battle._bloody.count(1) == 0 and fx._red.count(1) == 0 and battle._chunks.is_empty() and _flying() == 0, "a new game starts without the last one's blood and pieces")
	check(fx._beacons.is_empty() and fx._rings.is_empty() and fx._lances.is_empty() and fx.get_child_count() == before - 3, "and without its marks in the air")


## Two people side by side, step for step.
func _feet() -> void:
	var sides := {}
	for i in 2:
		var a := Avatar.create(["scout", "courier"][i], false)
		root.add_child(a)
		sides[a] = []
		a.footstep.connect(func(_at: Vector3, _running: bool) -> void: sides[a].append(Fx.foot))
	for i in 120:
		for a: Avatar in sides:
			a.drive(1.0 / 60.0, Avatar.motion(Vector3(0, 0, 4.7), 0.0))
		await process_frame
	for a: Avatar in sides:
		var swaps := 0
		for i in range(1, sides[a].size()):
			swaps += int(sides[a][i] != sides[a][i - 1])
		check(sides[a].size() > 4 and swaps == sides[a].size() - 1, "%s puts down left and right in turn beside somebody else (%s)" % [a.character, sides[a]])
		a.queue_free()


func _shown(node: Node, but: Material) -> Array:
	return node.find_children("*", "MeshInstance3D", true, false).filter(func(m: MeshInstance3D) -> bool:
		return m.is_visible_in_tree() and m.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY and m.material_override != but)


func _double() -> void:
	for who: int in [1, 2]:
		var row := [who, "double", 0.0, 0.0, 0.0, 0.0, Spells.Act.RUN, who]
		battle.helpers(0.0, [row])
		battle.helpers(12.0, [row])
		var it: Avatar = battle._helpers[who].node
		var worn: Material = (it.find_children("Body", "MeshInstance3D", true, false)[0] as MeshInstance3D).material_override
		for i in 6:
			battle.update(1.0 / 60.0, 6.0)
			await process_frame
		check(it._held == Kit.PEOPLE[who].weapons[0] and it._spare == Kit.PEOPLE[who].weapons[1], "%s's double carries what %s carries" % [Kit.PEOPLE[who].name, Kit.PEOPLE[who].name])
		var odd := _shown(it, worn)
		check(odd.is_empty(), "and all of it is made of the same frost (%d parts are not)" % odd.size())


func _ghost() -> void:
	world.memories["here"] = [[0, 0, 0], [0, 0, 10]]
	magic.echo("here", [{"look": "person", "from": 0.0, "to": 1.0, "start": 0.0, "pace": 1.5}])
	await process_frame
	var bodies: Array = magic._ghosts[0].node.find_children("*", "MeshInstance3D", true, false).filter(func(m: MeshInstance3D) -> bool: return m.visible and m.skin != null)
	check(bodies.size() == 1, "a memory is drawn once, not over its own shadow figure (%d bodies)" % bodies.size())


## Whoever leaves for good while they hold a thread takes it with them.
## The man and the dog of the memory in the woods, as the case tells it.
func _company() -> void:
	world.memories["walk"] = [[0.0, 0.0, 0.0], [0.0, 0.0, 10.0], [9.0, 0.0, 10.0]]
	magic.echo("walk", [{"from": 0.0, "to": 1.0, "start": 0.0, "pace": 1.0, "look": "person"}, {"from": 0.03, "to": 1.0, "start": 0.6, "pace": 1.0, "look": "dog"}])
	var pair: Array = magic._ghosts.slice(-2).map(func(g: Dictionary) -> Node3D: return g.node)
	var near := INF
	var step := 0.0
	for i in 60 * 22:
		var was: Vector3 = pair[1].position
		await physics_frame
		magic.update(1.0 / 60.0, func(_id: int) -> Vector3: return Vector3.ONE, false)
		if pair.any(func(n: Node3D) -> bool: return not is_instance_valid(n) or n.is_queued_for_deletion()):
			break
		near = minf(near, pair[0].position.distance_to(pair[1].position))
		step = maxf(step, was.distance_to(pair[1].position))
	check(near > 0.6 and step < 0.1, "a dog in a memory walks beside its man, not inside them (never nearer than %.2f m, no step over %.2f m)" % [near, step])


func _thread() -> void:
	world.seals["door"] = {"pos": Vector3(0, 2, -9), "open": 0.0}
	magic.thread(2, "door")
	var here := {2: Vector3(1, 1, 0)}
	var hands := func(id: int) -> Vector3: return here.get(id, Vector3.ZERO)
	magic.update(1.0 / 60.0, hands, false)
	var held := magic.threading(2)
	here.clear()
	magic.update(1.0 / 60.0, hands, false)
	await process_frame
	check(held == "door" and magic.threading(2) == "", "a thread goes when its hand is gone")


func _arrow() -> void:
	creatures.reset([[5, "sentinel"]], [])
	var body: Avatar = creatures.hostiles[5].avatar
	body.visible = true
	for i in 4:
		body.pose(1.0 / 60.0, 0.0, "idle")
		await process_frame
	var bone := body.skeleton.find_bone("hand_r")
	var hand := func() -> Vector3: return (body.skeleton.global_transform * body.skeleton.get_bone_global_pose(bone)).origin
	var arrow := Node3D.new()
	var trail := battle.fx.lend(Color.WHITE)
	battle.add_child(arrow)
	battle._bolts[9] = {"node": arrow, "trail": trail, "vel": Vector3(0, 0, 30), "shaft": "arrow", "power": 1.0, "mine": false}
	var at: Vector3 = hand.call()
	battle.ended(["bolt_end", 9, 2, at.x, at.y, at.z, 5])
	var gap := arrow.global_position.distance_to(at)
	var far := 0.0
	var moved := 0.0
	for i in 90:
		body.pose(1.0 / 60.0, 0.0, "axe_a" if body.has.has("axe_a") else "strike")
		await process_frame
		far = maxf(far, arrow.global_position.distance_to(hand.call()))
		moved = maxf(moved, at.distance_to(hand.call()))
	check(moved > 0.3 and far < gap + 0.06, "an arrow in a hand goes with the hand, which moved %.2f m (never more than %.2f m off)" % [moved, far])
	creatures.snapshot(0.0, [[5, 0, 0, 0, 0.0, Hostile.State.AWAKE, 100, 0]], [])
	creatures.update(1.0 / 60.0, 1.0, Vector3.ZERO)
	creatures.snapshot(3.0, [[5, 0, 0, 0, 0.0, Hostile.State.DOWN, 0, 0]], [])
	creatures.update(1.0 / 60.0, 4.0, Vector3.ZERO)
	await process_frame
	check(not is_instance_valid(arrow), "when the body breaks up the arrow is gone")
	var mine := 0
	for i in Battle.STUCK + 4:
		var next := Node3D.new()
		battle.add_child(next)
		battle._bolts[10] = {"node": next, "trail": battle.fx.lend(Color.WHITE), "vel": Vector3(0, 0, 30), "shaft": "arrow", "power": 1.0, "mine": true}
		mine += int(battle.ended(["bolt_end", 10, 1, 0.0, 0.0, 0.0, -1]))
	check(mine == Battle.STUCK + 4 and battle._stuck.size() == Battle.STUCK, "and those shot after it find their place (%d of %d, %d stay)" % [mine, Battle.STUCK + 4, battle._stuck.size()])


func _mount() -> void:
	creatures.reset([], [[7, "elk"]])
	var elk: Dictionary = creatures.animals[7]
	creatures.snapshot(100.0, [], [[7, 0, 0, 0, 0.0, Animal.State.IDLE]])
	creatures.update(1.0 / 60.0, 109.0, Vector3.ZERO)
	elk.rider = 1
	for i in 60:
		creatures.update(1.0 / 60.0, 109.0 + i, Vector3.ZERO)
		creatures.carry(elk, 1.0 / 60.0, Vector3(0, 0, i * 0.1), Vector3(0, 0, 6), 0.0, i < 50, false)
	creatures.release(1)
	var gone := 0
	for i in 20:
		if i == 11:
			creatures.snapshot(180.0, [], [[7, 0, 0, 5.9, 0.0, Animal.State.IDLE]])
		creatures.update(1.0 / 60.0, 169.0 + i, Vector3.ZERO)
		gone += int(not elk.node.visible or elk.node.position.distance_to(Vector3(0, 0, 5.9)) > 0.5)
	check(gone == 0, "the elk stays where one got off it (away for %d of 20 frames)" % gone)
	check(elk.footing.grounded, "and stands on its feet again, even if one got off in the middle of a jump")
