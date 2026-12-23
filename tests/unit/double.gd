extends SceneTree
## The friend who isn't there: what one player alone sees beside the false light.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/double.gd

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	var fx := Fx.new()
	var sound := Sound.new()
	var stalker := Stalker.new()
	var camera := Camera3D.new()
	for n: Node in [fx, sound, stalker, camera]:
		root.add_child(n)
	camera.make_current()
	stalker.setup(fx, sound)
	stalker.me = 0
	await process_frame
	var lamp := Vector3(0, 0, -20)
	stalker.call_from(lamp, 30.0)
	stalker.pretend("", "", Vector3.ZERO)
	check(stalker._double == null and stalker.lure == lamp, "somebody who plays alone sees only the light")
	stalker.call_from(lamp, 30.0)
	stalker.pretend("courier", "Boden", Vector3.ZERO)
	var it := stalker._double
	check(it != null and stalker.double_of == "Boden", "with friends it wears one of them")
	var heard := []
	var least := 1.0
	for i in 420:  # a slow walk half round it, at twenty metres
		var a := i * PI / 420.0
		camera.position = lamp + Vector3(sin(a), 0.1, cos(a)) * 20.0
		var said := stalker.update(1.0 / 60.0, float(i), camera)
		if said != "":
			heard.append(said)
		await process_frame
		var to := (camera.position - it.position) * Vector3(1, 0, 1)
		if i > 60:
			least = minf(least, -Vector3(sin(it.rotation.y), 0, cos(it.rotation.y)).dot(to.normalized()))
	check(heard.size() >= 1, "it calls")
	check(least > 0.9, "and from every side one sees its back (%.2f)" % least)
	check(stalker._wring.turn == 0.0 and stalker.fear() < 0.5, "from afar it is only somebody standing there")
	for i in 260:
		camera.position = camera.position.move_toward(lamp + Vector3(0, 1.6, -6.5), 0.08)
		stalker.update(1.0 / 60.0, 420.0 + i, camera)
		await process_frame
	check(stalker._wring.turn > 0.95 and stalker.fear() > 0.6, "close to, the head has come all the way round (%.2f)" % stalker._wring.turn)
	stalker._put_out()
	await process_frame
	check(stalker._double == null and not is_instance_valid(it), "then there is nobody")
	print("PASS" if failures == 0 else "FAIL")
	quit(1 if failures else 0)
