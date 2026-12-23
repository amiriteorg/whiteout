extends SceneTree
## Things are held and worked, not only waved about: the string is in the fingers all the way back, the arrow lies on the bow, the crossbow is
## spanned by the hand that spans it, a sidearm fills the hand, and the mark under the crosshair is where the arrow goes.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/workings.gd

const DT := 1.0 / 60.0

var checks := 0
var failures := 0


func check(ok: bool, what: String) -> void:
	checks += 1
	failures += int(not ok)
	print("  ok   " if ok else " FAIL  ", what)


func _initialize() -> void:
	_run.call_deferred()


func _go(a: Avatar, facts: Dictionary, frames: int) -> void:
	for i in frames:
		a.drive(DT, facts)
		await process_frame


func _finger(a: Avatar, side: String) -> Vector3:
	return a.skeleton.global_transform * a.skeleton.get_bone_global_pose(a.skeleton.find_bone("finger_%s_1" % side)).origin


func _string(w: Workings) -> Vector3:
	return w._string.global_position


func _run() -> void:
	await _bow()
	await _crossbow()
	await _sidearms()
	_falls()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _bow() -> void:
	var a := Avatar.create("scout", true)
	root.add_child(a)
	var facts := Avatar.motion(Vector3.ZERO, 0.0)
	facts.weapon = 2
	facts.spare = 7
	await _go(a, facts, 30)
	var w: Workings = a.works[2]
	check(not w._shaft.visible and w.pull == 0.0, "a bow on the back has no arrow on it, and its string is straight")
	facts.aiming = true
	await _go(a, facts, 90)
	var bow: Node3D = a.weapons[2][0]
	var rest := (bow.global_transform.affine_inverse() * _string(w)).z
	check(w._shaft.visible and absf(w.pull - Workings.READY) < 0.01, "aiming puts an arrow on the string and takes up the slack (%.2f)" % w.pull)
	var backs: Array[float] = []
	var worst := 0.0
	var off := 0.0
	var kind: Dictionary = Weapon.KINDS[2]
	for i in kind.charge:
		facts.drawn = float(i + 1) / kind.charge
		await _go(a, facts, 1)
		backs.append((bow.global_transform.affine_inverse() * _string(w)).z)
		if i > 4:
			worst = maxf(worst, _finger(a, "r").distance_to(_string(w)))
			off = maxf(off, w._shaft.global_position.distance_to(_string(w)))
	await _go(a, facts, 20)
	var full := (bow.global_transform.affine_inverse() * _string(w)).z
	var steady := range(1, backs.size()).all(func(i: int) -> bool: return backs[i] <= backs[i - 1] + 0.0005)
	check(steady and rest - full > 0.18, "the string comes back with the hold, %.0f cm further than when only aiming" % ((rest - full) * 100.0))
	check(worst < 0.10, "and the fingers are on it all the way (at most %.1f cm from the knuckle)" % (worst * 100.0))
	check(off < 0.01, "the arrow's nock stays on the string (%.1f cm)" % (off * 100.0))
	var grip := bow.global_transform * (Workings.REST.arrow as Vector3)
	var along := w._shaft.global_basis.z.normalized()
	var beside := (grip - w._shaft.global_position).cross(along).length()
	check(beside < 0.01, "and the shaft lies beside the grip (%.1f cm)" % (beside * 100.0))
	facts.drawn = 0.0
	a.attack(2, 0, 1.0)
	await _go(a, facts, 2)
	check(not w._shaft.visible and w.pull == 0.0, "let go, the string is home at once and the arrow gone")
	await _go(a, facts, 40)
	check(w._shaft.visible, "and the next one is on it")
	a.queue_free()


func _crossbow() -> void:
	var a := Avatar.create("courier", true)
	root.add_child(a)
	var facts := Avatar.motion(Vector3.ZERO, 0.0)
	facts.weapon = 3
	facts.spare = 5
	facts.aiming = true
	await _go(a, facts, 40)
	var w: Workings = a.works[3]
	var bow: Node3D = a.weapons[3][0]
	var back := func() -> float: return (bow.global_transform.affine_inverse() * _string(w)).z
	var caught: float = back.call()
	check(w._shaft.visible, "a loaded crossbow has a bolt on it")
	a.attack(3)
	await _go(a, facts, 30)
	check(not w._shaft.visible and back.call() - caught > 0.15, "shot, the bolt is gone and the string has jumped forward (%.0f cm)" % ((back.call() - caught) * 100.0))
	facts.reload = true  # nothing else is called: this is all that is known of somebody else's
	var near := INF
	var far := 0.0
	for i in int(Weapon.KINDS[3].reload):
		await _go(a, facts, 1)
		if i > 32 and i < 52:
			var gap := _finger(a, "l").distance_to(_string(w))
			near = minf(near, gap)
			far = maxf(far, gap)
	check(far < 0.11, "the left hand has the string while it comes back (%.1f to %.1f cm from the knuckle)" % [near * 100.0, far * 100.0])
	facts.reload = false
	await _go(a, facts, 10)
	check(w._shaft.visible and absf(back.call() - caught) < 0.01 and not w.spent, "and it is loaded again")
	a.attack(3)
	await _go(a, facts, 30)
	facts.reload = true
	await _go(a, facts, 40)
	facts.reload = false
	await _go(a, facts, 10)
	check(w.spent and not w._shaft.visible, "a reload that was broken off leaves nothing on the rail")
	a.queue_free()


func _sidearms() -> void:
	for p: Array in [["courier", 5, 3], ["tracker", 4, 0], ["scout", 2, 7]]:
		var a := Avatar.create(p[0], true)
		root.add_child(a)
		var facts := Avatar.motion(Vector3.ZERO, 0.0)
		facts.weapon = p[1]
		facts.spare = p[2]
		await _go(a, facts, 30)
		var node: Node3D = a.weapons[p[2]][0]
		var worn := node.global_basis.get_scale().x
		facts.weapon = p[2]
		facts.spare = p[1]
		facts.aiming = true
		await _go(a, facts, 30)
		var held := node.global_basis.get_scale().x
		check(worn < 0.75 and held > worn + 0.05 and absf(held - Weapon.KINDS[p[2]].get("held", 1.0)) < 0.01, "%s: %.2f at the hip, %.2f in the hand" % [Weapon.KINDS[p[2]].name, worn, held])
		a.queue_free()


## The mark is reckoned at once, the flight in steps (Arms): they have to agree.
func _falls() -> void:
	var kind: Dictionary = Weapon.KINDS[2]
	var worst := 0.0
	for drawn: float in [0.3, 0.6, 1.0]:
		for far: float in [15.0, 40.0]:
			var at := Vector3.ZERO
			var vel := Vector3(0, 0, Weapon.speed(kind, Weapon.strength(drawn)))
			while at.z < far:
				vel.y -= kind.drop * DT
				at += vel * DT
			worst = maxf(worst, absf(-at.y - Weapon.falls(kind, drawn, far)) / far)
	check(worst < 0.012, "the mark is where the arrow goes (%.1f cm off in ten metres)" % (worst * 1000.0))
	check(Weapon.falls(kind, 0.3, 40.0) > Weapon.falls(kind, 1.0, 40.0) * 1.8, "and the further the string, the flatter the flight (%.1f m or %.1f m at 40 m)" % [Weapon.falls(kind, 0.3, 40.0), Weapon.falls(kind, 1.0, 40.0)])
