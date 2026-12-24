extends SceneTree
## Whoever gets up again has a moment before anything finds or hurts them, and loses it by striking first.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/grace.gd

var room := Room.new()
var seat: Room.Seat
var seq := 0
var failed := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/borrowed_light.json")
	root.add_child(room)
	seat = room.join("Kira", "", 0).seat
	var friend: Room.Seat = room.join("Eli", "", 1).seat
	room.company.lobby = false
	for i in 5:
		await physics_frame
	for h in room.hostiles:
		h.damage(9999, -1)

	await _wake()
	room._hurt(seat, 20)
	_check("a blow on waking does nothing", seat.hp == seat.full())
	await _wait(Room.GRACE + 2)
	room._hurt(seat, 20)
	_check("four seconds later it counts", seat.hp == seat.full() - 20)

	await _wake()
	for i in 90:
		await _wait(1, Config.B_FIRE if i % 45 < 40 else 0)  # some weapons strike on release
	room._hurt(seat, 20)
	_check("striking first gives it up", seat.hp == seat.full() - 20)

	for spell: String in ["bloom", "veil", "hearth", "double"]:
		await _wake()
		room.spells.cast(seat, spell)
		_check("%s keeps it" % spell, room.tick < seat.grace_until)
	await _wake()
	room.spells.cast(seat, "thunder")
	_check("Thunderhead is a strike", seat.grace_until <= room.tick)
	var near: Hostile = room.hostiles[0]
	for something: bool in [false, true]:
		await _wake()
		near.state = Hostile.State.STILL if something else Hostile.State.DOWN
		near.hp = near.full
		near.active = true
		near.global_position = seat.motor.pos + Vector3.RIGHT
		seat.motor.dash = 5
		seat.line = {}
		room.spells._cut_line(seat)
		_check("Frostline ends it by cutting something" if something else "not by dashing past nothing", (seat.grace_until <= room.tick) == something)
	near.state = Hostile.State.DOWN
	near.global_position = Vector3.UP * 500.0

	seat.grace_until = 0
	room._hurt(seat, 999)
	friend.motor.pos = seat.motor.pos + Vector3(0.8, 0, 0)
	friend.reviving = seat.id
	friend.revive_at = room.tick + 1
	await _wait(4)
	var hp := seat.hp
	room._hurt(seat, 20)
	_check("a friend's hand gives a moment too", seat.alive() and hp > 0 and seat.hp == hp)
	await _wait(Room.GRACE / 2 + 2)
	room._hurt(seat, 5)
	_check("a shorter one", seat.hp < hp + 60 and room.tick >= seat.grace_until and seat.hurt_at == room.tick)

	print("PASS" if failed == 0 else "FAIL %d" % failed)
	quit(1 if failed else 0)


func _check(what: String, ok: bool) -> void:
	print("  ok   " if ok else "  FAIL ", what)
	failed += 0 if ok else 1


func _wait(ticks: int, buttons := 0) -> void:
	for i in ticks:
		seq += 1
		room.commands(seat, [[seq, Vector2.ZERO, 0.0, 0.0, buttons]], room.tick)
		await physics_frame


func _wake() -> void:
	seat.grace_until = 0
	room._hurt(seat, 999)
	seat.downed_until = room.tick + 1
	while not seat.alive():
		await physics_frame
	seat.woke = 0  # being hurt less for a while after it is another matter: see wounds.gd
