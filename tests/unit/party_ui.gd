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
	var portraits := {}
	var folder := "res://assets/ui/portraits/"
	var shown := Array(DirAccess.get_files_at(folder)).filter(func(f: String) -> bool: return f.ends_with(".png"))
	for f: String in shown:
		portraits[FileAccess.get_md5(folder + f)] = f
	_check(shown.size() >= 12 and portraits.size() == shown.size(), "everybody has a face of their own (%d of %d)" % [portraits.size(), shown.size()])
	var ui := Screens.new()
	ui.touch = true
	root.add_child(ui)
	ui.inset = Vector4(85, 0, 85, 29)
	# Verify the fifth button even before all five assets are present in this checkout.
	var cast: Array[Dictionary] = Kit.PEOPLE.duplicate()
	if cast.size() < 5:
		cast.append({"name": "Freya", "model": "keeper"})
	var picked := [0]
	var faces := ui._faces(cast, func(i: int) -> void: picked[0] = i, func() -> int: return picked[0], func(_i: int) -> bool: return true)
	faces.size = Vector2(470, 160)
	ui.add_child(faces)
	for frame in 4:
		await process_frame
	var picks := faces.get_child(0)
	var fifth := picks.get_child(4) as Button
	fifth.pressed.emit()
	_check(picks.get_child_count() == 5 and fifth.size.x >= 60 and fifth.get_global_rect().end.x <= 470, "five portrait choices fit in the title column")
	_check(picked[0] == 4 and faces.get_child(1).text == Screens.ABOUT[cast[4].name], "the fifth portrait selects its own character and description")
	faces.queue_free()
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
	var sent := []
	ui.act.connect(func(target: String, action: String, arg: String) -> void: sent.append([target, action, arg]))
	ui.stories({"selected": "a", "cards": [{"id": "a", "title": "North", "text": "The lake is frozen."}, {"id": "b", "title": "South", "text": "Somewhere in the valley, a bell rings."}]})
	for i in 4:
		await process_frame
	var jackets := ui._stories.get_children()
	_check(jackets.size() == 2 and bounds.encloses(ui._stories.get_global_rect()) and not ui._stories.get_global_rect().intersects(ui._cards.get_global_rect()), "two stories fit above the five player cards")
	jackets[1].pressed.emit()
	_check(sent == [["self", "story", "b"]] and ui.catalogue.selected == "a", "the host requests a change and waits for the server")
	ui.me = 1
	ui.lobby(ui.company, "", true)
	_check(ui._stories.get_children().all(func(b: Button) -> bool: return b.disabled), "both jacket controls are read-only for a guest")
	ui.stories({"selected": "b", "cards": ui.catalogue.cards})
	ui.notebook()
	var labels := ui._root.find_children("*", "Label", true, false)
	_check(labels.any(func(l: Label) -> bool: return l.text == "South") and not labels.any(func(l: Label) -> bool: return l.text == "North"), "a late arrival sees the active story in the journal")
	ui.ending({"title": "Over", "text": "The end.", "chain": [], "party": [], "outcome": "solved"}, ui.me)
	for button: Button in ui._root.find_children("*", "Button", true, false):
		if button.text == "Play again":
			button.pressed.emit()
	_check(sent.back() == ["self", "again", "lobby"], "play again asks for the story choice")
	ui.me = 0
	ui.lobby({"seats": 5, "people": [people[0]], "lead": 0}, "", false)
	for i in 4:
		await process_frame
	_check(ui._cards.get_child_count() == 1 and ui._cards.size.x <= ui._stories.size.x + 1 and ui._ready_button.get_global_rect().end.x <= bounds.end.x, "solo has one small player card and keeps Set out at the right")
	ui.free()
	print("PASS" if failures == 0 else "FAIL")
	quit(1 if failures else 0)
