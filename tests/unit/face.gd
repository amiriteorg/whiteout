extends SceneTree
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/face.gd
## The five heroes and Orm blink, close their eyes when they are down and move their lips while they speak.

const PEOPLE := ["scout", "tracker", "courier", "ranger", "freya", "orm"]
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	print("  ok   " if ok else " FAIL  ", what)
	failures += int(not ok)


func _run() -> void:
	for who: String in PEOPLE:
		var a := Avatar.create(who, false)
		root.add_child(a)
		var faces := a.find_children("Face", "Face", false, false)
		check(faces.size() == 1, "%s has a face that moves" % who)
		if faces.is_empty():
			continue
		var face: Face = faces[0]
		var mesh := face._mesh
		var most := 0.0
		var shut := 0
		var lips := 0.0
		for i in 60 * 30:
			face._process(1.0 / 60)
			var lids := mesh.get_blend_shape_value(face._blink)
			most = maxf(most, lids)
			shut += int(lids > 0.5)
			lips = maxf(lips, mesh.get_blend_shape_value(face._talk))
		check(most > 0.95 and shut > 20 and shut < 260, "%s blinks, and mostly doesn't (%d of 1800 frames shut)" % [who, shut])
		check(lips < 0.01, "%s keeps quiet when there is nothing to say" % who)
		a.speaking = 2.0
		var moved := 0.0
		for i in 110:
			face._process(1.0 / 60)
			moved = maxf(moved, mesh.get_blend_shape_value(face._talk))
		check(moved > 0.4, "%s's lips move with the words" % who)
		for i in 90:
			face._process(1.0 / 60)
		check(mesh.get_blend_shape_value(face._talk) < 0.02, "%s stops when the words do" % who)
		a.state = "downed"
		for i in 60:
			face._process(1.0 / 60)
		check(mesh.get_blend_shape_value(face._blink) > 0.99, "%s's eyes are shut when down" % who)
		var shade: MeshInstance3D = mesh.get_parent().get_node("Shade")
		check(shade.get_blend_shape_count() == 0 and shade.mesh.get_surface_count() == mesh.mesh.get_surface_count(), "%s's shadow is cast without lids" % who)
		a.free()
	print("%s face: %d failures" % ["PASS" if failures == 0 else "FAIL", failures])
	quit(mini(failures, 1))
