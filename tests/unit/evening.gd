extends SceneTree
## Things five people do in the wrong order, against the real room:
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/evening.gd

var failures := 0
var checks := 0
var room: Room
var party: Array[Room.Seat] = []
var inbox := {}  # seat id -> type -> newest


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _last(seat: Room.Seat, kind: String) -> Dictionary:
	return inbox.get(seat.id, {}).get(kind, {})


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame


func _at(seat: Room.Seat, spot: String) -> void:
	seat.motor.pos = room._spot(spot) + Vector3.BACK


func _new_room() -> void:
	if room != null:
		room.free()
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	inbox.clear()
	party.clear()
	room.send.connect(func(s: Room.Seat, text: String) -> void:
		var m := Protocol.parse_server(text)
		inbox.get_or_add(s.id, {})[m.t] = m)
	for i in 5:
		party.append(room.join("P%d" % i, "", i).seat)
	await _ticks(5)


func _run() -> void:
	await _new_room()
	_dials()
	await _new_room()
	await _choice_with_nobody_there()
	await _new_room()
	_only_there()
	await _new_room()
	await _listener_leaves()
	await _new_room()
	await _helped_and_gone()
	await _new_room()
	await _too_slow()
	await _new_room()
	await _left_alone()
	await _new_room()
	await _wakes()
	await _new_room()
	await _again()
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


## Two of the five go straight to the relay and guess, or read the journal first; the others find Aksel afterwards.
func _dials() -> void:
	_at(party[0], "console_a")
	check(room._act(party[0], "console_a", "set", "4") == "", "the channel is set before anybody has seen Aksel")
	_at(party[1], "console_b")
	check(room._act(party[1], "console_b", "set", "6") == "", "and somebody else the bearing")
	check(room.case.stage_id() == "find_aksel", "nothing gives the way on away yet")
	_at(party[1], "body")
	room._act(party[1], "body", "examine", "")
	check(room.case.tokens.has("relay_on") and room.case.stage_id() == "station_records", "once he is found, consoles that already stand right bring the relay up (%s)" % room.case.stage_id())


## The choice at the First is made, and in the seven seconds before the last page every connection drops for a moment.
func _choice_with_nobody_there() -> void:
	room.case.outcome = "solved"
	for t in ["seen:body", "relay_on", "solved"]:
		room.case.tokens[t] = true
	room.case.stage = 6
	room.first.state = First.KNEELING
	room.first._end("sleep", -1)
	while room.tick < room.first._until - 5:
		await physics_frame
	for s in party:
		room.drop(s)
	await _ticks(12)
	for s in party:
		room.join(s.name, s.token, s.look)
	await _ticks(30)
	check(room.ended, "the last page still comes when they are back")


## The lift is started at the lift and the accusation made at the board, wherever else somebody stands.
func _only_there() -> void:
	room.case.stage = room.case.data.stages.find_custom(func(s: Dictionary) -> bool: return s.id == "pass")
	_at(party[0], "clue_cabin")
	check(room._act(party[0], "clue_cabin", "winch", "") == "unknown" and room.case.stage_id() == "pass", "the lift doesn't start from the lodge")
	for action: String in ["board", "propose"]:
		check(room._act(party[0], "clue_cabin", action, "mira|diversion|e01") == "unknown", "no %s away from the board" % action)
	_at(party[0], "lift")
	check(room._act(party[0], "lift", "winch", "") == "" and room.case.stage_id() == "hold", "it does at the lift")


## Whoever stayed to listen closes the game before the last page. The page still says who it was.
func _listener_leaves() -> void:
	room.case.outcome = "solved"
	room.first.state = First.KNEELING
	room.first._end("listen", 1)
	room.drop(party[1], true)
	while not room.ended:
		await physics_frame
	check(room.seats[1] == null and _last(party[0], "end").who == "P1", "the last page names the one who stayed (%s)" % _last(party[0], "end").get("who"))
	check(str(_last(party[0], "end").night).contains("P1"), "and so does the night")


## Somebody is helped up in the very tick their seat is given away. Nobody else may stop hearing what happens.
func _helped_and_gone() -> void:
	room._hurt(party[1], 1000)
	party[0].motor.pos = party[1].motor.pos
	party[0].reviving = 1
	party[0].revive_at = room.tick + 1
	room.drop(party[1], true)
	await _ticks(3)
	inbox.clear()
	room.events.append(["fx", 0, 1])
	await _ticks(2)
	check(room.seats[1] == null and _last(party[2], "ev").get("e", []).has(["fx", 0.0, 1.0]) and room.events.is_empty(), "the evening goes on for the others")


## A connection too slow to be told something is dropped in the middle of telling it. The others hear that too.
func _too_slow() -> void:
	var heard := []
	room.send.connect(func(s: Room.Seat, text: String) -> void:
		if s.id == 1 and s.connected and text.contains('"t":"ev"'):
			room.drop(s)
		elif s.id == 2 and text.contains('"t":"ev"'):
			heard.append_array(Protocol.parse_server(text).e))
	room.events.append(["fx", 0, 1])
	await _ticks(4)
	check(not party[1].connected and heard.has(["leave", 1.0, 0.0]), "whoever is dropped halfway is missed by the others")


## The last of the party has nobody to show a find to, so nothing may be waiting to be shown.
func _left_alone() -> void:
	var c := room.case
	c.examine(0, "body")
	for id: String in ["e01", "e02"]:
		c.tokens["relay_on"] = true
		c.examine(0, c.data.facts[id].spot, "force")
	check(not c.facts.e01.shared and not c.facts.e02.shared, "a find is private in company")
	for i in range(1, 5):
		room.drop(party[i], true)
	await _ticks(3)
	check(c.facts.e01.shared and c.facts.e02.shared and c.objective(0).text != c.data.sharing.text, "alone, everything found is on the table")


## Wherever you last were, you wake on the ground there and can walk away.
func _wakes() -> void:
	for key: String in room.world.landmarks:
		if key == "refuge":
			continue
		var from: Vector3 = room.world.landmarks[key]
		var bad := []
		for s in party:
			s.checkpoint = key
			room._spawn(s)
			var at := s.motor.pos
			if absf(at.y - from.y) > 2.5 or WorldBuilder.wet(room.world, at):
				bad.append("%d at %s" % [s.id, at])
			elif s.body.test_move(Transform3D(Basis.IDENTITY, at + Vector3.UP * 0.25), Vector3.ZERO, null, 0.001, true):
				bad.append("%d inside something at %s" % [s.id, at])
		check(bad.is_empty(), "all five wake on their feet at the %s %s" % [key, bad])


func _again() -> void:
	room.case.outcome = "solved"
	room.case.stage = 8
	party[2].darkened = room.tick + 1000
	party[3].reviving = 1
	party[4].watching_until = 0
	room._finish()
	await _ticks(2)
	check(room._act(party[0], "self", "again", "") == "" and not room.ended, "somebody begins it again")
	await _ticks(5)
	check(room.case.stage_id() == "find_aksel" and party.all(func(s: Room.Seat) -> bool: return s.alive() and not s.escaped and s.hp == s.full()), "everybody stands at the lodge, whole")
	check(party[2].darkened <= room.tick, "and no lantern is still dead from the last night")
