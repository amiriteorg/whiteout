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
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


## Two of the five go straight to the relay and guess, or read the journal first; the others find Aksel afterwards.
func _dials() -> void:
	_at(party[0], "console_a")
	check(room._act(party[0], "console_a", "set", "4") == "", "the channel is set before anybody has seen Aksel")
	_at(party[0], "console_b")
	check(room._act(party[0], "console_b", "set", "6") == "", "and the bearing")
	check(room.case.stage_id() == "find_aksel", "nothing gives the way on away yet")
	_at(party[1], "body")
	room._act(party[1], "body", "examine", "")
	check(room.case.tokens.has("relay_on") and room.case.stage_id() == "station_records", "once he is found, consoles that already stand right bring the relay up (%s)" % room.case.stage_id())
