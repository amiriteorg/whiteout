extends SceneTree
## The catches on the back and at the hip: what hangs there touches the body, one weapon each and no more, and whoever shoots has the weapon in the hand.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/holster.gd

var bad := 0


func check(what: String, ok: bool) -> void:
	print("PASS " if ok else "FAIL ", what)
	bad += 0 if ok else 1


func _initialize() -> void:
	for who: Dictionary in Kit.PEOPLE.slice(0, 4):
		var a := Avatar.create(who.model, true)
		root.add_child(a)
		var heard: Array[bool] = []
		a.snapped.connect(func(_at: Vector3, on_back: bool) -> void: heard.append(on_back))
		var facts := Avatar.motion(Vector3.ZERO, 0.0)
		facts.weapon = who.weapons[0]
		facts.spare = who.weapons[1]
		await _go(a, facts, 60)
		var both := true
		for id: int in who.weapons:
			for part: Variant in a.weapons[id]:
				if part != null:
					both = both and part.visible and part.get_parent() == (a._back if id == who.weapons[0] else a.hip.back)
		check("%s: one weapon on the back, a small one at the hip" % who.name, both and heard.is_empty())
		var drawn: float = a.weapons[who.weapons[1]][0].scale.x
		check("%s: the sidearm is small (%.2f) and touches the hip (%.3f m)" % [who.name, drawn, _gap(a.hip, a.hip._order[0])], drawn < 0.75 and absf(_gap(a.hip, a.hip._order[0])) < 0.03)
		check("%s: the innermost touches the pack (%.3f m)" % [who.name, _gap(a.holster, a.holster._order[0])], absf(_gap(a.holster, a.holster._order[0])) < 0.03)
		facts.aiming = true
		await _go(a, facts, 20)
		var used: Array = a.weapons[who.weapons[0]].filter(func(p: Variant) -> bool: return p != null)
		var in_hand := used.all(func(p: Node3D) -> bool: return p.get_parent() == p.get_meta("hand") and p.transform.is_equal_approx(Transform3D.IDENTITY))
		check("%s: aiming draws it, and it is heard once a piece" % who.name, in_hand and heard.size() == used.size() and not true in heard)
		check("%s: the other one stays where it was" % who.name, a.weapons[who.weapons[1]][0].get_parent() == a.hip.back)
		facts.aiming = false
		await _go(a, facts, int(60 * (Avatar.KEEP_OUT + 1.5)))
		check("%s: unused, it goes back by itself" % who.name, used.all(func(p: Node3D) -> bool: return p.get_parent() == a._back) and heard.count(true) == used.size())
		a._at_hand()
		check("%s: a shot has it in the hand at once" % who.name, used.all(func(p: Node3D) -> bool: return p.get_parent() == p.get_meta("hand") and p.transform.is_equal_approx(Transform3D.IDENTITY)))
		facts.weapon = who.weapons[1]
		facts.spare = who.weapons[0]
		await _go(a, facts, 40)
		check("%s: changing weapons swaps hand and back" % who.name, used.all(func(p: Node3D) -> bool: return p.get_parent() == a._back) and a.weapons[who.weapons[1]][0].get_parent() == a.weapons[who.weapons[1]][0].get_meta("hand"))
		var running := Avatar.motion(Vector3(0, 0, 6.5), 0.0)
		running.weapon = who.weapons[0]
		running.spare = who.weapons[1]
		await _go(a, running, 90)
		var hips := a.skeleton.get_bone_global_pose(a._hips).origin
		var neck := a.skeleton.get_bone_global_pose(a.skeleton.find_bone("neck")).origin
		var to := a._pivot.basis * (neck - hips)
		var lean := rad_to_deg(atan2(to.z, to.y))
		check("%s leans into a sprint (%.0f degrees)" % [who.name, lean], lean > 14.0 and lean < 45.0)
		var paper := Node3D.new()
		root.add_child(paper)
		paper.position = Vector3(0, 0.8, 0.6)
		a.put_away(paper)
		await _go(a, facts, 50)
		check("%s: what is found ends in the rucksack" % who.name, not is_instance_valid(paper) and heard[-1])
		a.queue_free()
	print("holster: ", "FAIL" if bad else "PASS")
	quit(1 if bad else 0)


func _go(a: Avatar, facts: Dictionary, ticks: int) -> void:
	for i in ticks:
		await process_frame
		a.drive(1.0 / 60.0, facts)


## Air between a weapon and what is under it, at the nearest point; negative is how deep it sinks in.
func _gap(on: Holster, part: Node3D) -> float:
	var gap := INF
	for v in on._points(part):
		var w: Vector3 = on._pieces[part].rest * v
		var cell := Vector2i(roundi(w.x / Holster.CELL), roundi(w.y / Holster.CELL))
		if on.shape.has(cell):
			gap = minf(gap, on.shape[cell] - w.z)
	return gap
