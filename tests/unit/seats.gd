extends SceneTree
## Who sits where, what they are called, and what gets them back in.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/seats.gd

var failures := 0
var checks := 0
var room: Room
var inbox := {}


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame


func _said(id: int, type: String) -> Array:
	return inbox.get(id, []).filter(func(m: Dictionary) -> bool: return m.t == type)


func _run() -> void:
	room = Room.new()
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	room.company.lobby = true
	room.send.connect(func(s: Room.Seat, raw: String) -> void: inbox.get_or_add(s.id, []).append(Protocol.parse_server(raw)))
	root.add_child(room)

	print("names")
	var a: Room.Seat = room.join("Ann", "", 0).seat
	var b: Room.Seat = room.join("", "", 0).seat
	var c: Room.Seat = room.join("", "", 0).seat
	_check(b.name == Kit.PEOPLE[b.look].name and c.name == Kit.PEOPLE[c.look].name and b.name != c.name, "without a name they go by the hero they got: %s, %s" % [b.name, c.name])
	room._act(c, "self", "look", "4")
	_check(c.name == Kit.PEOPLE[4].name, "and by another when they change into one")
	room._act(a, "self", "look", "3")
	_check(a.name == "Ann", "a name of one's own stays")
	_check(Protocol.parse_client(Protocol.encode("join", {"room": "ABCD", "name": " ", "build": "x", "token": "", "look": 0})).get("name", "?") == "", "an empty name may be sent")

	print("a phone asleep in the lobby")
	var token := c.token
	room.drop(c)
	await _ticks(3)
	_check(room.seats[2] == null, "its seat is free for others to see")
	var stranger: Room.Seat = room.join("Cy", "0123456789abcdef0123456789abcdef", 1).seat
	room.drop(stranger, true)
	await _ticks(3)
	var back: Dictionary = room.join("", token, 0)
	_check(back.seat.id == 2 and back.seat.look == 4, "it finds its place and its hero again")
	_check(room._places.is_empty(), "once")
	token = back.seat.token
	room.drop(back.seat)
	await _ticks(Room.LOBBY_HOLD + 5)
	_check(room.join("", token, 0).seat.look != 4, "after a minute it is a new face")

	print("a welcome that never arrived")
	room._act(room.seats[1], "self", "ready", "1")
	room._act(room.seats[2], "self", "ready", "1")
	room._act(a, "self", "begin", "")
	await _ticks(3)
	var first := b.token
	room.drop(b)
	room.join("", first)
	_check(b.token != first, "a new token every time")
	_check(room.join("Thief", first).seat != b, "the old one doesn't work while somebody has only just come back")
	room.drop(b)
	_check(room.join("", first).seat == b, "with nobody behind the new one, the one before it does")
	b.previous = ""  # what the host does at the first word from them
	room.drop(b)
	_check(room.join("", first).seat != b, "and never again once the new one has been used")

	print("alone")
	for s in room.seats.duplicate():
		if s != null and s != a:
			room.drop(s, true)
	await _ticks(3)
	inbox.clear()
	room.case._grant(a.id, "e01")
	var facts := _said(a.id, "fact")
	_check(not facts.is_empty() and facts.all(func(m: Dictionary) -> bool: return m.shared), "what somebody finds alone is never offered to others")

	print("the last page")
	room.case.stage = room.case.data.stages.find_custom(func(s: Dictionary) -> bool: return s.id == "accuse")
	for i in 3:
		room.case.propose(a.id, "ivar" if i else "runa", "grudge", ["e01"])
	_check(room.case.outcome == "unsolved", "three wrong answers")
	room._close({"outcome": "unsolved", "title": "", "text": "", "chain": []})
	var last: Dictionary = _said(a.id, "end").back()
	_check(last.solved == false and last.accused.size() == 2, "says it was not solved, and whom they named")
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)
