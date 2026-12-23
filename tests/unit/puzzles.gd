extends SceneTree
## The two locks in the valley. The only things a client can send are intents.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/puzzles.gd

var failures := 0
var checks := 0
var room: Room
var one: Room.Seat
var two: Room.Seat
var inbox := {}


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _last(seat: Room.Seat, kind: String) -> Dictionary:
	return inbox.get(seat.id, {}).get(kind, {})


func _visit(seat: Room.Seat, spot: String, arg := "") -> String:
	seat.motor.pos = room._spot(spot) + Vector3.BACK
	return room._act(seat, spot, "examine", arg)


func _relay() -> void:
	_visit(one, "body")
	room.case.console("console_a", 4)
	room.case.console("console_b", 6)


func _run() -> void:
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	one = room.join("One", "", 0).seat
	two = room.join("Two", "", 3, "da").seat
	room.send.connect(func(s: Room.Seat, text: String) -> void:
		var m := Protocol.parse_server(text)
		inbox.get_or_add(s.id, {})[m.t] = m)
	for i in 5:
		await physics_frame
	var c := room.case
	check(_visit(one, "clue_relay_b", "force") == "locked", "even force needs power")
	_relay()
	check(room._act(one, "clue_relay_b", "examine", "470") == "range", "answering from the ice fails")
	inbox.clear()
	_visit(two, "clue_relay_b")
	check(not c.facts.has("e03"), "looking at the wheels does not give the transcript")
	check(not _last(two, "lock").is_empty() and _last(one, "lock").is_empty(), "only the person looking sees the lock")
	check(room.world.spots.has("clue_satchel"), "the dropped bag is in the valley")
	if room.world.spots.has("clue_satchel"):
		_wheels(_last(two, "lock"))
		await _chain()
		_other_ways()
		_hints()
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _wheels(message: Dictionary) -> void:
	var ui := Screens.new()
	root.add_child(ui)
	var sent := []
	ui.act.connect(func(target: String, action: String, arg: String) -> void: sent.append([target, action, arg]))
	ui.lock(message)
	for i in 3:
		var plus: Button = ui._wheels[i].get_parent().get_child(0)
		for step in [4, 7, 0][i]:
			plus.pressed.emit()
	for button: Button in ui._root.find_children("*", "Button", true, false):
		if button.text == "Try it":
			button.pressed.emit()
	check(sent == [["clue_relay_b", "examine", "470"]], "the three wheels submit their digits in order")
	message.reply = "wrong"
	ui.lock(message)
	check(ui._wheels[1].text == "7", "a wrong answer leaves the wheels where they were")
	ui.queue_free()


func _chain() -> void:
	var c := room.case
	var at := room._spot("clue_satchel")
	check(at.distance_to(room._ground(at + Vector3.UP)) < 0.02 and at.distance_to(room._spot("body")) < 5.0, "on the ground beside Aksel")
	check(_last(two, "lock").get("talent", "") == "" and _last(two, "lock").get("title", "") == "Radioens skuffe", "Silva reads the drawer in Danish and cannot pick it")
	check(not JSON.stringify(inbox).contains("470") and not JSON.stringify(inbox).contains(c.data.facts.e03.text), "no answer or locked text on the wire")
	_visit(two, "clue_relay_b", "talent")
	_visit(two, "clue_relay_b", "470")
	check(not c.facts.has("e03"), "a forged talent or a guessed answer earns nothing")
	_visit(one, "clue_satchel")
	_visit(two, "clue_cabin")
	_visit(one, "clue_relay_a")
	_visit(two, "clue_relay_b", "407")
	check(not c.facts.has("e03") and _last(two, "lock").get("reply") == "wrong", "a wrong order can be tried again")
	_visit(two, "clue_relay_b", "470")
	check(c.facts.has("e03") and _last(two, "fact").id == "e03" and _last(one, "fact").id == "e02", "compare private finds by voice and only the opener gets the transcript")
	inbox.clear()
	room.baseline(one)
	check(not JSON.stringify(inbox).contains(c.data.facts.e03.text), "rejoining reveals no private transcript")
	_visit(one, "clue_archive_b", "2118")
	check(not c.facts.has("e10"), "the clock correction matters")
	_visit(two, "clue_archive_a")
	_visit(one, "clue_archive_b", "2125")
	check(not c.facts.has("e10"), "the actual end time is not the recorder time")
	_visit(one, "clue_archive_b", "2118")
	check(c.facts.has("e10") and _last(one, "fact").id == "e10", "rewinding to the corrected end of the tone gives the tape")
	for id: String in ["e12", "e02", "e10"]:
		c.share(one.id, id)
	check(room._act(one, "board", "pin", "p1") == "unknown", "a private half cannot be pinned")
	inbox.clear()
	room.baseline(one)
	check(_last(one, "conflicts").pairs.is_empty() and not JSON.stringify(inbox).contains("e08"), "no private comparison, even on reconnect")
	c.share(two.id, "e08")
	var pairs: Array = _last(one, "conflicts").pairs
	check(pairs.size() == 1 and pairs[0].left == "e02" and pairs[0].right == "e08" and not pairs[0].pinned, "only the two published manifests disagree")
	check(_last(two, "conflicts").pairs[0].text.begins_with("Ifølge stationen"), "the comparison reaches both players in their own language")
	check(room._act(two, "board", "pin", "p1") == "" and _last(one, "conflicts").pairs[0].pinned, "either player can pin the pair for everybody")
	inbox.clear()
	room.baseline(one)
	check(_last(one, "conflicts").pairs[0].pinned, "the pin is still there after rejoining")
	c.party_changed(1, two.id)
	check(c.stage_id() == "accuse", "the other holder can leave and the board still opens")
	check(_last(one, "conflicts").pairs.size() == 2, "the transcript now disagrees with the tape too")
	await _journal()
	check(room._act(one, "board", "unpin", "p1") == "" and not _last(two, "conflicts").pairs[0].pinned, "taking a pair down leaves the underlying comparison")


func _journal() -> void:
	var ui := Screens.new()
	root.add_child(ui)
	var sent := []
	ui.act.connect(func(target: String, action: String, arg: String) -> void: sent.append([target, action, arg]))
	for id: String in room.case.facts:
		ui.add_fact(room.case._fact_fields(id))
	room.case.party_changed(2)
	_visit(one, "clue_storage")
	ui.add_fact(_last(one, "fact"))
	ui.compare(_last(one, "conflicts").pairs)
	ui.notebook()
	var labels := ui._root.find_children("*", "Label", true, false)
	check(ui.unshared() == 1 and labels.any(func(l: Label) -> bool: return l.text == "Not shared"), "the journal marks the one clue still in this pocket")
	for button: Button in ui._root.find_children("*", "Button", true, false):
		if button.text == "Pin together":
			button.pressed.emit()
	check(sent == [["board", "pin", "p2"]], "the journal asks to pin only the chosen pair")
	room.case.board(one.id)
	ui.board(_last(one, "board"))
	for i in 4:
		await process_frame
	var sides := {}
	for label: Label in ui._root.find_children("*", "Label", true, false):
		for id: String in ["e02", "e08"]:
			if label.text == ui.facts[id].title:
				sides[id] = label.get_global_rect()
	check(sides.size() == 2 and sides.e02.end.x < sides.e08.position.x and sides.e02.position.y == sides.e08.position.y, "the pinned papers sit side by side")
	check(ui._choice.evidence.is_empty(), "pinning never votes for evidence")
	ui.clear_evidence()
	check(ui._pairs.is_empty() and ui.facts.is_empty(), "no pins carry into the next game")
	ui.queue_free()


func _other_ways() -> void:
	room._restart()
	_relay()
	var before := room.noise.size()
	_visit(one, "clue_relay_b", "talent")
	_visit(two, "clue_archive_b", "talent")
	check(room.case.facts.has("e03") and room.case.facts.has("e10") and room.noise.size() == before, "Kira picks the drawer and Silva hears the break in the tone")
	room._restart()
	_relay()
	before = room.noise.size()
	_visit(two, "clue_relay_b", "force")
	_visit(one, "clue_archive_b", "force")
	_visit(one, "clue_archive_b", "force")
	check(room.case.facts.has("e03") and room.case.facts.has("e10") and room.noise.size() == before + 2, "anyone can break either lock and each is heard just once")


func _hints() -> void:
	room._restart()
	_relay()
	var guide := room.guide
	var lines: Dictionary = room.case.data.guide
	inbox.clear()
	guide.step()
	room.tick += Wayfarer.STUCK - 1
	guide.step()
	check(_last(one, "hint").is_empty(), "Orm waits three minutes")
	_visit(one, "clue_relay_a")
	guide.step()
	room.tick += Wayfarer.STUCK - 1
	guide.step()
	check(_last(one, "hint").is_empty(), "a discovery buys another three minutes")
	room.tick += 1
	guide.step()
	check(_last(one, "hint").text == lines.share.text, "the holder is reminded to share")
	var other := _last(two, "hint")
	check(other.text.begins_with("Hans taske") and not JSON.stringify(other).contains("470"), "the others hear a nudge in their language without the code")
	inbox.clear()
	room.tick += Wayfarer.STUCK
	guide.step()
	check(_last(one, "hint").is_empty(), "no nagging on the same puzzle")
	room.case.share(one.id, "e02")
	_visit(two, "clue_ridge")
	room.case.share(two.id, "e09")
	guide.step()
	room.tick += Wayfarer.STUCK
	guide.step()
	check(_last(one, "hint").text == lines.stages.observatory.nudge.text, "the recorder has its own nudge")
	_visit(two, "clue_archive_a")
	_visit(one, "clue_archive_b", "2118")
	check(room.case.facts.has("e10"), "the mountain log works without the station transcript")
