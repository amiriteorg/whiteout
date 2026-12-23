extends SceneTree
## Waves: when they come, who comes, that they can be beaten one after the other, and that it's quiet afterwards.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/pace.gd

var room := Room.new()
var one: Room.Seat
var two: Room.Seat
var open := Vector3.ZERO
var checks := 0
var failures := 0
var told: Array[Array] = []


func check(ok: bool, what: String) -> void:
	checks += 1
	failures += int(not ok)
	print(" ok   " if ok else " FAIL ", what)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	room.send.connect(func(to: Room.Seat, text: String) -> void:
		var said := Protocol.parse_server(text)
		if said.t == "ev" and to == one:
			for e: Array in said.e:
				if e[0] in ["pack", "pack_over"]:
					told.append(e))
	one = room.join("Kira", "", 0).seat
	two = room.join("Boden", "", 2).seat
	await _ticks(30)
	room.caller._until = 1 << 40
	room.blind._until = 1 << 40
	open = room._ground(Vector3(8, 20, -240), 60.0)
	_place()
	_table()
	await _when()
	await _through()
	await _give_up()
	await _types()
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(0 if failures == 0 else 1)


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame


func _place(at := open) -> void:
	for s: Room.Seat in [one, two]:
		s.motor.pos = at + Vector3(2.0 * s.id, 0, 0)
		s.motor.vel = Vector3.ZERO
		s.hp = 100
		s.downed_until = 0
		s.hurt_at = 0
		s.grace_until = 0
		s.watching_until = 0


func _here() -> Array:
	return room.hostiles.filter(func(h: Hostile) -> bool: return h in room.pace._sent and h.state != Hostile.State.DOWN and not h.parked)


func _table() -> void:
	var least := INF
	var before := 0
	for depth in Pace.WAVES.size():
		var size := 0
		for beat: Array in Pace._party(depth, 3):
			size += beat[0] + 2 * beat[1] + 4 * beat[2]
			least = minf(least, beat[0] + beat[1] + beat[2])
		check(size > before, "stage %d is harder than the one before (%d after %d)" % [depth, size, before])
		before = size
	check(least >= 1, "nobody is never sent")
	check(Pace._party(5, 1).all(func(b: Array) -> bool: return b[2] == 0), "no warden for somebody alone")
	var solo := 0
	var six := 0
	for beat: Array in Pace._party(5, 1):
		solo += beat[0] + beat[1]
	for beat: Array in Pace._party(5, 6):
		six += beat[0] + beat[1]
	check(solo * 2 < six, "six meet more than twice as many as one does (%d, %d)" % [six, solo])
	var most := 0
	for beat: Array in Pace._party(5, 6):
		most = maxi(most, beat[0])
	check(most <= Pace.SMALL, "never more small ones than there are")


func _when() -> void:
	var p := room.pace
	check(p._next - room.tick > 160 * 60, "nobody comes in the first minutes")
	p._next = room.tick
	_place(room.world.landmarks.refuge)
	await _ticks(90)
	check(not p.busy(), "nor to the lodge")
	_place()
	two.downed_until = room.tick + 100000
	two.hp = 0
	p._next = room.tick
	await _ticks(90)
	check(not p.busy(), "nor while somebody lies fallen")
	_place()
	p._next = room.tick
	p._found = -1  # as if they had just found something
	await _ticks(90)
	check(not p.busy() and p._next - room.tick > 30 * 60, "finding something buys a moment's peace")
	p._next = room.tick
	await _ticks(60)
	check(p.state == Pace.WARNED and _here().is_empty(), "then a warning, and nobody yet")
	check(told.size() == 1 and told[0][0] == "pack", "that everybody hears once")
	check(not room.caller._may() and not room.blind._may(), "and nothing else comes meanwhile")
	var far := Vector3(told[0][1], told[0][2], told[0][3]).distance_to(one.motor.pos) if told.size() else 0.0
	check(far > 18.0 and far < 45.0, "from somewhere near (%.0f m)" % far)


func _through() -> void:
	var p := room.pace
	for i in 400:
		await physics_frame
		if p.state == Pace.WAVE:
			break
	check(_here().size() >= 1 and _here().all(func(h: Hostile) -> bool: return h.kind == "frostling" and h.awake), "small ones first, awake (%d)" % _here().size())
	var start: float = _here()[0].global_position.distance_to(one.motor.pos)
	await _ticks(150)
	check(not _here().is_empty() and _here()[0].global_position.distance_to(one.motor.pos) < start - 4.0, "they come straight on")
	var beats := 0
	var worst := 0
	for i in 100:
		if not p.busy():
			break
		if not _here().is_empty():
			beats += 1
		worst = maxi(worst, _here().size())
		for h: Hostile in _here():
			room.arms.strike(h, one.id, 500, false, Vector3.ZERO, 0.0, h.global_position)
		_place()
		await _ticks(60)
	check(not p.busy(), "beaten one after the other, it ends (%d arrivals after the first)" % beats)
	check(told.size() == 2 and told[1][0] == "pack_over" and int(told[1][1]) == 1, "and they are told so")
	check(p._next - room.tick > 60 * 60, "then at least a minute's quiet (%d s)" % ((p._next - room.tick) / 60))
	await _ticks(400)
	check(room.hostiles.all(func(h: Hostile) -> bool: return h.kind != "frostling" or h.parked), "the small ones are gone")


func _give_up() -> void:
	var p := room.pace
	var guards := {}
	for h in room.hostiles:
		guards[h.id] = h.home
	room.case.stage = 5
	p._found = room.case.facts.size() + 500
	told.clear()
	_place()
	check(p.come(one), "(later in the story)")
	var kinds := {}
	for i in 60 * 45:
		await physics_frame
		_place()
		for h: Hostile in _here():
			kinds[h.kind] = true
		if p._beats.is_empty() and p.busy():
			break
	check(kinds.has("frostling") and kinds.has("sentinel") and kinds.has("warden"), "later all kinds come %s" % [kinds.keys()])
	var away := room._ground(Vector3(-120, 60, 120), 90.0)
	for i in 60 * 12:
		_place(away)
		await physics_frame
		if not p.busy():
			break
	check(not p.busy(), "whoever gets away is let go")
	check(room.hostiles.all(func(h: Hostile) -> bool: return h.kind == "frostling" or h.home == guards[h.id]), "and the guards belong where they did")
	room.case.stage = 0


## What makes each kind a different fight.
func _types() -> void:
	var s: Dictionary = Hostile.SPECS
	check(s.frostling.hp < s.drifter.hp and s.drifter.hp < s.sentinel.hp and s.sentinel.hp < s.warden.hp and s.warden.hp < s.first.hp, "each kind takes more than the one below it")
	check(s.frostling.damage < s.drifter.damage and s.drifter.damage < s.sentinel.damage and s.sentinel.damage < s.warden.damage, "and hits harder")
	var h: Hostile = room.hostiles.filter(func(x: Hostile) -> bool: return x.kind == "frostling")[0]
	_place()
	h.set_out(room._ground(open + Vector3(0, 10, 3), 40.0), one.id, one.motor.pos)
	await _ticks(70)
	room.arms.strike(h, one.id, 10, false, Vector3.ZERO, 30.0, h.global_position)
	check(h.state in [Hostile.State.FLOORED, Hostile.State.STAGGER], "one good hit throws a small one off its feet")
	var hp := one.hp + two.hp
	for i in 400:
		await physics_frame
	check(one.hp + two.hp < hp and one.hp + two.hp > hp - 80, "left alone it hurts, but slowly (%d)" % (hp - one.hp - two.hp))
