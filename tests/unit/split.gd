extends SceneTree
## Two or three share a search: each has a part of their own, they meet again to show each other, and nobody's part is lost with them.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/split.gd

var checks := 0
var failures := 0
var room: Room
var seats: Array[Room.Seat] = []
var last := {}


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	failures += int(not ok)
	print("  ok   " if ok else " FAIL  ", what)


func _night(story: String, many: int) -> void:
	if room != null:
		room.queue_free()
		await process_frame
	seats.clear()
	last.clear()
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/%s.json" % story)
	root.add_child(room)
	room.send.connect(func(s: Room.Seat, raw: String) -> void:
		var message := Protocol.parse_server(raw)
		if message.t == "obj":
			last[s.id] = message)
	for i in many:
		seats.append(room.join("P%d" % i, "", i).seat)
	await _ticks(40)


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame


func _to() -> Array:
	return seats.map(func(s: Room.Seat) -> String: return last.get(s.id, {}).get("sought", "?"))


func _run() -> void:
	await _night("silent_relay", 1)
	room.case.examine(0, "body")
	var order := []
	for i in 3:
		order.append_array(_to())
		room.case.examine(0, order[-1])
	check(order == ["clue_satchel", "clue_cabin", "clue_woods"] and last[0].stage == "relay", "somebody alone does one after the other %s" % [order])
	check(not last[0].get("split", false), "and nobody tells them to divide the work")

	await _night("silent_relay", 3)
	room.case.examine(0, "body")
	check(_to() == ["clue_satchel", "clue_cabin", "clue_woods"], "three have an errand each %s" % [_to()])

	await _night("silent_relay", 2)
	check(_to() == ["body", "body"], "they look for Aksel together %s" % [_to()])
	room.case.examine(0, "body")
	check(_to() == ["clue_satchel", "clue_cabin"], "then one takes the tag and one goes to read the journal %s" % [_to()])
	check(last[0].text != last[1].text and last[1].marker == "cabin" and last[1].split, "each is told their own part")
	room.case.examine(0, "clue_satchel")
	check(_to() == ["clue_woods", "clue_cabin"], "whoever is done first takes the next one, and nobody is turned round on the way %s" % [_to()])
	room.case.examine(1, "clue_cabin")
	check(_to() == ["clue_woods", "clue_woods"], "and with nothing else left they help each other %s" % [_to()])
	room.case.examine(1, "clue_woods")
	check(last[0].stage == "relay" and last[1].marker == "relay", "and both go on")
	check(_to() == ["console_a", "console_b"], "a dial each %s" % [_to()])
	room.case.console("console_b", 6, 1)
	check(_to() == ["console_a", "console_b"], "whoever has turned one stays at it %s" % [_to()])
	room.case.console("console_a", 4, 0)
	check(_to() == ["clue_relay_a", "clue_relay_b"] and last[0].text != last[1].text, "one reads the manifest, one is at the drawer that needs it %s" % [_to()])
	room.case.examine(0, "clue_relay_a")
	room.case.examine(1, "clue_relay_b", "force")
	check(range(2).all(func(i: int) -> bool: return last[i].marker == "" and last[i].text == room.case.data.sharing.text), "a record each, so they are told to show each other")
	room.case.share(0, "e02")
	room.case.share(1, "e03")
	check(last[0].stage == "observatory" and last[1].marker == "archive", "then on to the observatory")

	await _night("silent_relay", 2)
	room.case.stage = 3
	room.case.tokens.relay_on = true
	check(room.case.sought(0) == "clue_satchel" and room.case.sought(1) == "clue_relay_a", "whoever left without the tag is sent back for it")
	room.case.examine(0, "clue_relay_b", "force")
	check(range(2).all(func(i: int) -> bool: return room.case.sought(i) != "clue_satchel"), "but not once the drawer has been broken open")

	await _night("silent_relay", 2)
	room.case.stage = 3
	room.case.tokens.relay_on = true
	room.case._grant(1, "e12")
	room.case.examine(0, "clue_archive_a")
	check(range(2).all(func(i: int) -> bool: return room.case.sought(i) == "clue_relay_b"), "the archive copy will do for the manifest")

	await _night("silent_relay", 2)
	room.case.examine(0, "body")
	room.case.ask(1, "ivar", "bearing")
	check(_to() == ["clue_satchel", "clue_cabin"], "nobody is sent for a number that somebody has told them %s" % [_to()])

	for story: String in CaseEngine.STORIES:
		await _night(story, 1)
		await _ticks(20)
		var c := room.case
		for i in c.data.stages.size():
			c.stage = i
			if c.stage_id() == "station_records":
				c.tokens.relay_on = true
			var at: String = c.sought(0)
			var where: Array = room.world.spots.get(at, [])
			check(not where.is_empty(), "%s/%s: the mark is on a thing, not on a neighbourhood (%s)" % [story, c.stage_id(), at])
			if where.is_empty():
				continue
			var lies := Vector3(where[0], where[1], where[2])
			var shown: Array = load("res://scripts/core/client_main.gd").goal_at(c.marker(0), at, room.world.landmarks, room.world.spots)
			check(shown[0].distance_to(lies) < 0.1 and shown[1] <= 10.0, "and stays until they are at it")

	await _night("silent_relay", 1)
	room.case.stage = 2
	room.case.console("console_a", 3, 0)
	check(room.case.sought(0) == "console_b", "somebody alone turns one dial, then the other")
	for story: String in CaseEngine.STORIES:
		await _night(story, 2)
		for i in room.case.data.stages.size():
			room.case.stage = i
			room.drop(seats[1], true)
			await _ticks(40)
			var words := str(last[0].text)
			check(not (words.contains("others") or words.contains("each") or words.contains("Two or three") or words.contains("everyone")), "%s/%s, alone: %s" % [story, room.case.stage_id(), words])
			seats[1] = room.join("P1", "", 1).seat
			await _ticks(40)
			check(last[0].text == room.case.objective(0).text and (not room.case.data.stages[i].has("alone") or last[0].text != room.case.data.stages[i].alone), "and with company in the words for a party")
	await _night("borrowed_light", 2)
	room.case.stage = 5
	room.case.regroup([])
	room.case.regroup([0, 1])
	check(room.case.sought(0) == "npc_mira" and room.case.sought(1) == "npc_ivar", "one asks the keeper, the other the guide, and the mark is on them")

	await _night("borrowed_light", 3)
	room.case.examine(0, "clue_bag")
	check(_to() == ["clue_flags", "clue_woods", "clue_storage"], "three share two parts, and one goes ahead to the book %s" % [_to()])
	room.case.examine(1, "clue_woods")
	check(_to() == ["clue_flags", "clue_storage", "clue_storage"], "what is found is not looked for again %s" % [_to()])
	room.case.examine(0, "clue_flags")
	check(last[0].marker == "" and last[1].marker == "" and last[0].text == room.case.data.sharing.text, "with half each they are told to show each other")
	room.case.share(0, "b01")
	check(last[1].marker == "hamlet" and last[1].text == room.case.data.stages[1].ahead.bring and last[0].marker == "hamlet", "whoever has both is told that the others wait, and nobody goes back for what is found")
	room.case.share(1, "b02")
	check(range(3).all(func(i: int) -> bool: return last[i].marker == "hamlet"), "all of them, once everything is on the table")

	await _night("borrowed_light", 3)
	room.case.examine(0, "clue_bag")
	room.case.examine(0, "clue_flags")
	room.case.examine(1, "clue_woods")
	check(last[1].marker == "", "half each, before the book is open")
	room.case._grant(2, "b03")
	check(last[1].marker != "" and last[2].marker == "", "once somebody has the page, only that one is told to show something")

	await _night("borrowed_light", 5)
	room.case.tokens["seen:clue_bag"] = true
	for id: String in ["b01", "b02", "b03"]:
		room.case._grant(0, id)
		room.case.share(0, id)
	room.case.stage = 2
	room.case.public.emit("obj", room.case.objective())
	var stage: Dictionary = room.case.data.stages[2]
	check(_to() == ["clue_pass", "clue_ridge", "clue_pass", "clue_pass", "clue_pass"], "five: one who has found nothing yet fetches the strip, the rest go ahead to the box %s" % [_to()])
	check(last[0].split and last[1].split, "they are told that each has a part")
	check(last[2].text == stage.ahead.text and last[2].marker == "pass", "whoever goes ahead is told so, and who brings the rest")
	room.case.examine(2, "clue_pass", "594")
	check(not room.case.facts.has("b05"), "the box stays shut without the strip")
	room.case.examine(1, "clue_ridge")
	check(last[1].text == stage.ahead.bring and last[1].sought == "clue_pass", "whoever has it hears that somebody is waiting, and where")
	check(last[2].text == stage.ahead.text and last[2].sought == "clue_pass", "who is waiting is not sent back for it")
	room.case.share(1, "b04")
	check(range(5).all(func(i: int) -> bool: return last[i].text == stage.objective and last[i].sought == "clue_pass"), "once it is shown they are all wanted at the box")
	room.case.examine(2, "clue_pass", "594")
	check(room.case.facts.has("b05") and room.case.facts.b05.finder == 2, "and whoever waited can open it")

	await _night("borrowed_light", 3)
	room.case._grant(2, "b03")
	room.case.share(2, "b03")
	room.case.stage = 2
	room.case.regroup([])
	room.case.regroup([0, 1, 2])
	room.case._grant(0, "b04")
	check(room.case.sought(1) == "clue_pass" and room.case.objective(0).text == stage.ahead.bring, "one brings it, one waits %s" % [range(3).map(room.case.sought)])
	room.case.regroup([1])
	check(room.case.sought(1) == "clue_ridge", "whoever is left alone waits for nobody")

	await _night("silent_relay", 4)
	room.case.examine(0, "body")
	check(_to() == ["clue_satchel", "clue_cabin", "clue_woods", "console_b"], "a fourth goes ahead to the relay %s" % [_to()])
	await _night("silent_relay", 3)
	room.case.stage = 3
	room.case.tokens.relay_on = true
	room.case._grant(0, "e12")
	room.case.share(0, "e12")
	check(_to() == ["clue_archive_a", "clue_relay_a", "clue_relay_b"], "a third reads the archive copy while the drawer is opened %s" % [_to()])
	room.case.examine(0, "clue_archive_a")
	check(_to() == ["clue_archive_b", "clue_relay_b", "clue_relay_b"] and last[0].marker == "archive", "whoever has read it stays up there, and the other two open the drawer %s" % [_to()])

	await _night("borrowed_light", 4)
	room.case._grant(0, "b03")
	room.case.share(0, "b03")
	room.case.stage = 2
	room.case.public.emit("obj", room.case.objective())
	check(_to().count("clue_ridge") == 1, "one fetches the strip %s" % [_to()])
	room.case.tick_errands(1.0)
	room.case.tick_errands(CaseEngine.PATIENCE - 1.0)
	check(_to().count("clue_ridge") == 1, "they give them time")
	room.case.tick_errands(1.0)
	check(_to().count("clue_ridge") == 2 and _to().count("clue_pass") == 2, "then one of those who wait goes to help %s" % [_to()])
	room.case.tick_errands(CaseEngine.PATIENCE)
	check(_to().count("clue_ridge") == 3, "and later one more %s" % [_to()])
	room.case._grant(2, "b04")
	room.case.tick_errands(CaseEngine.PATIENCE)
	check(_to() == ["clue_pass", "clue_pass", "clue_pass", "clue_pass"], "nobody is sent to help once it is found %s" % [_to()])

	await _night("borrowed_light", 2)
	room.case.examine(0, "clue_bag")
	room.case.examine(0, "clue_flags")
	room.case.examine(1, "clue_woods")
	for s in seats:
		s.motor.pos = room._ground(room.world.landmarks.refuge + Vector3(s.id * 1.2, 3, 3))
	await _ticks(Room.SHOWING * 2 + 60)
	check(room.case.facts.b01.shared and room.case.facts.b02.shared, "standing together is enough to show it")

	await _night("borrowed_light", 2)
	room.case.examine(0, "clue_bag")
	check(_to() == ["clue_flags", "clue_woods"], "two and two %s" % [_to()])
	seats[1].still = Room.AWAY + 10
	await _ticks(40)
	room.case.examine(0, "clue_flags")
	check(last[0].sought == "clue_woods", "whoever stays does both")
	await _night("borrowed_light", 2)
	room.case.examine(0, "clue_bag")
	room.drop(seats[0], true)
	await _ticks(40)
	check(last[1].sought == "clue_woods", "when one leaves, the other goes on with what they were doing")
	room.case.examine(1, "clue_woods")
	check(last[1].sought == "clue_flags", "and then does the part that was left: %s" % last[1].sought)
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)
