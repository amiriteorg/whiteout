extends SceneTree
## Whoever has put the phone down is left alone until they touch it again. One of them stood on the bridge for a quarter of an hour
## and was knocked over once a minute.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/away.gd

const LONG := 45 * Config.TICK_RATE

var room := Room.new()
var seat: Room.Seat
var friend: Room.Seat
var seq := 0
var failed := 0
var seen := 0  # what the friend last heard about this one


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/borrowed_light.json")
	root.add_child(room)
	seat = room.join("Kira", "", 0).seat
	friend = room.join("Eli", "", 1).seat
	room.company.lobby = false
	for i in 5:
		await physics_frame
	room.pace._next = 1 << 40
	room.caller.state = Caller.AWAY
	room._spawn(seat)
	room.send.connect(func(s: Room.Seat, raw: String) -> void:
		if s == friend and raw.contains("\"me\""):
			seen = Protocol.parse_server(raw).p[seat.id][9])
	seat.watching_until = 0
	friend.watching_until = 0
	for h in room.hostiles:
		h.park(Vector3.UP * 500.0)
	var foe: Hostile = room.hostiles.filter(func(h: Hostile) -> bool: return h.kind == "frostling")[0]

	await _wait(LONG - 120)
	room._hurt(seat, 10)
	_check("a short rest protects nobody", seat.hp == seat.full() - 10)
	foe.set_out(seat.motor.pos + Vector3(2.5, 0, 0), seat.id, seat.motor.pos)
	await _wait(60)
	_check("and they are found", foe.target_id == seat.id)

	await _wait(120)
	var hp := seat.hp
	room._hurt(seat, 10)
	_check("after %d seconds without a touch nothing hurts them" % (LONG / Config.TICK_RATE), seat.hp >= hp)
	var downs: int = seat.stats.downs
	await _wait(60 * Config.TICK_RATE)
	_check("nor does the one that was at them, for a whole minute", seat.alive() and seat.stats.downs == downs and seat.hp == seat.full())
	_check("nobody is after them", foe.target_id != seat.id and not room.caller._fit(seat) and not room.pace._fit(seat))
	_check("their friend is still fair game", room.caller._fit(friend))

	foe.park(Vector3.UP * 500.0)  # they can be found again from here on, and lying in the snow would look the same as being away
	await _wait(3, Vector2.ZERO, 0, 1.3)
	_check("a view that turns by itself is no touch", not room.caller._fit(seat))
	await _wait(3, Vector2(0, -1))
	_check("a step ends it", room.caller._fit(seat))
	hp = seat.hp
	room._hurt(seat, 10)
	_check("and blows count again", seat.hp == hp - 10)

	await _wait(LONG + 5)
	_check("it comes back", seat.alive() and not room.caller._fit(seat))
	_check("and the others are told", await _shown_away())
	await _wait(3, Vector2.ZERO, Config.B_JUMP)
	_check("a button ends it", room.caller._fit(seat))
	_check("and that too", not await _shown_away())
	await _wait(LONG + 5, Vector2.ZERO, Config.B_SPRINT)
	_check("a button that has stuck does not count for ever", seat.alive() and not room.caller._fit(seat))
	room.act(seat, 1, "self", "mark", "here")
	_check("something done ends it", room.caller._fit(seat))
	await _wait(LONG + 5, Vector2.ZERO, Config.B_FIRE)
	_check("whoever keeps firing is not away", room.caller._fit(seat))

	print("PASS" if failed == 0 else "FAIL %d" % failed)
	quit(1 if failed else 0)


func _check(what: String, ok: bool) -> void:
	print("  ok   " if ok else "  FAIL ", what)
	failed += 0 if ok else 1


func _wait(ticks: int, stick := Vector2.ZERO, buttons := 0, yaw := 0.0) -> void:
	for i in ticks:
		seq += 1
		room.commands(seat, [[seq, stick, yaw, 0.0, buttons]], room.tick)
		await physics_frame


func _shown_away() -> bool:
	for i in Config.SNAPSHOT_EVERY * 2:
		await physics_frame
	return seen >> 25 & 1 == 1
