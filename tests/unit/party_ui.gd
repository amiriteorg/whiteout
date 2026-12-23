extends SceneTree
## tools/godot.sh --headless --path game -s ../tests/unit/party_ui.gd

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	var area := Rect2(332, 8, 705, 500)
	for above: bool in [true, false]:
		var used: Array[Rect2] = []
		var clear := true
		for i in 4:
			var box := Look.tag_rect(area.get_center(), Vector2(158, 25), area, used, above)
			clear = clear and box.has_area() and area.encloses(box)
			for other in used.slice(0, -1):
				clear = clear and not other.intersects(box)
		_check(clear, "four readable names at one point " + ("in the world" if above else "on the map"))
	var ui := Screens.new()
	ui.touch = true
	root.add_child(ui)
	ui.inset = Vector4(85, 0, 85, 29)
	ui.me = 0
	var people := []
	for i in 5:
		people.append([i, "W".repeat(14), i % Kit.PEOPLE.size(), 0])
	ui.lobby({"seats": 5, "people": people, "lead": 0}, RoomCode.make("192.168.10.13", 332), true)
	for frame in 5:
		await process_frame
	var bounds := ui._root.get_global_rect()
	var clear := ui._cards.get_child_count() == 5
	var last := 0.0
	for card: Control in ui._cards.get_children():
		var rect := card.get_global_rect()
		clear = clear and bounds.encloses(rect) and rect.position.x >= last
		last = rect.end.x
	var start := ui._ready_button.get_global_rect()
	_check(clear and bounds.encloses(start) and start.position.x >= last, "five maximum length names keep Set out inside the safe area")
	_check(ui._ready_button.disabled, "host waits for the others")
	for p: Array in people:
		p[3] = 1
	ui.lobby(ui.company, "", true)
	_check(not ui._ready_button.disabled, "ready fifth unlocks Set out")
	ui.free()
	print("PASS" if failures == 0 else "FAIL")
	quit(1 if failures else 0)
