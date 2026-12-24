extends SceneTree
## Plays the whole case against the real room server logic, on foot, in the real valley:
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/playthrough.gd [-- --party=1..5 --case=borrowed_light]
##
## A walkable grid is flooded from the spawn with the player's own capsule. Everything the case needs has to be in it,
## then scripted rangers walk there, fight what gets in the way and finish the story through the public actions only.

const CELL := 0.5
const LIMIT := 60 * 60 * 25  # ticks

var failures := 0
var room: Room
var nav := AStar3D.new()
var cells := {}  # Vector3i(x, z, storey) -> point id
var seats: Array[Room.Seat] = []
var got := {}  # seat id -> {type: newest fields}
var notes := {}  # only the evidence each bot actually received
var ended := {}
var ticks := 0
var walked := 0.0
var _stands := {}  # spot -> a place on foot from which it can be touched
var _seq := {}
var _paths := {}
var _leap := {}  # until when they hold the jump button
var _stuck := {}
var _held := {}  # seat id -> [where they last had to leap, how often in a row]
var _duels := {}  # [seat id, hostile] -> [its health when last hurt, since when, leave it alone until]
var _last := {}
var _aiding := {}  # seat id -> whom they are on their way to help up, or -1
var _taken := {}  # seat id -> when the ring closed on them
var _longest := 0  # ticks anybody sat in it
var _capsule := CapsuleShape3D.new()


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	print("  ok   " if ok else " FAIL  ", what)
	if not ok:
		failures += 1


func _run() -> void:
	var party := clampi(int(Args.parse().get("party", "1")), 1, 5)
	var story: String = Args.parse().get("case", "silent_relay")
	if story not in CaseEngine.STORIES:
		print("FAIL unknown case")
		quit(1)
		return
	room = Room.new()
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	room.company.lobby = story != "silent_relay"
	room.send.connect(_on_send)
	root.add_child(room)
	if room.case == null:
		print("FAIL no world or no case")
		quit(1)
		return
	for i in party:
		seats.append(room.join("Bot %d" % i, "", (int(Args.parse().get("look", "0")) + i) % Kit.PEOPLE.size()).seat)
		_seq[i] = 0
		room.baseline(seats[i])
	if room.company.lobby:
		room.act(seats[0], 1, "self", "story", story)
		for seat in seats:
			check(got[seat.id].stories.selected == story, seat.name + " sees the selected story")
			room.act(seat, 2, "self", "ready", "1")
		room.act(seats[0], 3, "self", "begin", "")
		for seat in seats:
			room.act(seat, 4, "self", "skip", "")
	while room.tick < 3:  # the room puts its animals down on its second tick
		await physics_frame
	var astray := room.animals.filter(func(a: Animal) -> bool:
		if a.kind == "manta":  # flies its round, well clear of the snow
			var under := room._ground(a.pos)
			return under != Vector3.INF and a.pos.y - under.y < 10.0
		if a.kind == "serpent":  # keeps under the ice of the lake
			return a.pos.y > -1.0
		return a.kind != "eagle" and absf(a.pos.y - room._ground(a.pos + Vector3.UP * 0.5).y) > 0.3)
	for a: Animal in astray:
		print("  astray: %s at %.1v, ground %.2f" % [a.kind, a.pos, room._ground(a.pos + Vector3.UP * 0.5).y])
	check(astray.is_empty(), "every animal starts on the ground (%d of %d don't)" % [astray.size(), room.animals.size()])
	var began := Time.get_ticks_msec()
	_flood(room.world.spawns[0].origin)
	print("walkable cells: %d (%.0f m2) in %.1f s" % [cells.size(), cells.size() * CELL * CELL, (Time.get_ticks_msec() - began) / 1000.0])
	var cut_off := []
	var far := room.world.landmarks.duplicate()
	for i in room.world.starts.size():
		far["start %d" % i] = room.world.starts[i].origin
	for key: String in far:
		var at := _key(far[key])
		var near := false
		for i in 11 * 11 * 3:
			near = near or cells.has(at + Vector3i(i % 11 - 5, i / 11 % 11 - 5, i / 121 - 1))
		if not near:
			cut_off.append(key)
	check(cut_off.is_empty(), "every landmark and every place somebody lost can wake at can be walked to %s" % [cut_off])
	for key: String in room.world.spots:
		_stands[key] = _stand_for(_spot(key))
		check(_stands[key] != Vector3.INF, "%s can be reached on foot" % key)
	if failures == 0:
		if story == "borrowed_light":
			await _lights()
		else:
			await _story()
		await _leave()
	print("%s party of %d: %d failures" % ["PASS" if failures == 0 else "FAIL", party, failures])
	quit(1 if failures else 0)


func _story() -> void:
	var s := seats[0]
	var other := seats[seats.size() - 1]
	await _do(s, "body", "examine")
	check(room.case.stage_id() == "his_last_day", "finding Aksel opens the case")
	await _do(s, "clue_satchel", "examine")
	await _do(other, "npc_ivar", "talk")
	await _do(other, "npc_ivar", "ask", "bearing")
	check(got[other.id].dlg.text.contains("bearing 6"), "Ivar gives the bearing")
	await _do(s, "clue_cabin", "examine")
	await _do(s, "npc_runa", "talk")
	await _do(s, "npc_runa", "ask", "channel")
	check(got[s.id].dlg.text.contains("channel 4") and notes[s.id].e01.text.contains("channel 4"), "the journal and Runa agree on the channel")
	await _do(s, "console_a", "set", "4")
	await _do(other, "console_b", "set", "6")
	check(room.case.stage_id() == "station_records", "the relay speaks")
	await _do(other, "clue_relay_a", "examine")
	await _do(s, "clue_relay_b", "examine")
	check(got[s.id].lock.spot == "clue_relay_b" and not notes[s.id].has("e03"), "the drawer is still shut")
	check(notes[s.id].e01.text.contains("lot number between") and notes[s.id].e12.text.contains("LOT 7")
		and notes[other.id].e02.text.contains("Forty drums"), "read the lot to the person with the tally")
	await _do(s, "clue_relay_b", "examine", "470")
	_share_all()
	check(room.case.stage_id() == "observatory", "the station's records are not enough")
	await _do(other, "clue_archive_a", "examine")
	await _do(other, "clue_archive_b", "examine")
	check(got[other.id].lock.clock and not notes[other.id].has("e10"), "the tape needs a time")
	check(notes[other.id].e03.text.begins_with("21:14") and notes[other.id].e03.text.contains("eleven minutes")
		and notes[other.id].e08.text.contains("seven minutes slow"), "the end of the tone on a slow clock")
	await _do(other, "clue_archive_b", "examine", "21%02d" % (14 + 11 - 7))
	_share_all()
	check(room.case.stage_id() == "accuse", "the tape is")
	var pair: Dictionary = got[s.id].conflicts.pairs[0]
	check(pair.left == "e02" and pair.right == "e08", "the two manifests disagree")
	room.act(s, 1, "board", "pin", pair.id)
	check(got[other.id].conflicts.pairs[0].pinned, "the party sees the comparison on the board")
	for seat in seats:
		await _go(seat, _at("board"))
	await _do(s, "board", "board")
	await _do(s, "board", "propose", "mira|diversion|e01,e02,e03,e10")
	for seat in seats.slice(1):
		room.act(seat, 1, "x", "vote", "yes")
	check(room.case.outcome == "solved", "the right answer is accepted")


func _lights() -> void:
	var bridge := seats[0]
	var wood := seats[1 % seats.size()]
	var store := seats[2 % seats.size()]
	var ridge := seats[3 % seats.size()]
	var gate := seats[4 % seats.size()]
	await _do(bridge, "clue_bag", "examine")
	check(got[bridge.id].read.text.contains("red glass") and got[bridge.id].obj.stage == "flags", "the lamp bag opens the search")
	await _do(bridge, "clue_flags", "examine")
	await _do(wood, "clue_woods", "examine")
	await _do(store, "clue_storage", "examine")
	check(got[store.id].lock.digits == 4 and not notes.get(store.id, {}).has("b03"), "the book needs four flags")
	var hoist: String = notes[bridge.id].b01.text
	var chart: String = notes[wood.id].b02.text.to_lower()
	check(hoist.contains("loose end") and chart.contains("fish 8"), "read from the loose end against the forester’s key")
	var flags := hoist.get_slice("down: ", 1).get_slice(".", 0).split(", ")
	flags.reverse()
	var code := ""
	for flag in flags:
		code += chart.get_slice(flag + " ", 1).left(1)
	await _do(store, "clue_storage", "examine", code)
	check(notes[store.id].b03.text.contains("channel 7"), "the ledger has the watch channel")
	_share_all()
	check(got[gate.id].obj.stage == "windows", "the party can read the stencil")
	await _do(ridge, "clue_ridge", "examine")
	await _do(gate, "clue_pass", "examine")
	check(got[gate.id].lock.digits == 3 and not notes.get(gate.id, {}).has("b05"), "the letter box needs three holes")
	var strip: String = notes[ridge.id].b04.text
	var stencil: String = notes[store.id].b03.text
	check(strip.contains("notch is on the right") and stencil.contains("notch on the left") and stencil.contains("1, 4 and 6"),
		"turn the strip so both notches face left")
	var brass := strip.get_slice(". ", 1).split(" · ")
	brass.reverse()
	await _do(gate, "clue_pass", "examine", brass[0] + brass[3] + brass[5])
	check(notes[gate.id].b05.text.contains("bearing 2"), "the letter gives the other dial")
	_share_all()
	await _do(bridge, "console_a", "set", "7")
	await _do(wood, "console_b", "set", "2")
	check(got[bridge.id].obj.stage == "station_records", "the watch comes through")
	await _do(bridge, "clue_relay_b", "examine")
	_share_all()
	check(got[store.id].obj.stage == "laundry", "one light is still missing")
	await _do(bridge, "npc_mira", "talk")
	await _do(bridge, "npc_mira", "ask", "knock")
	await _do(wood, "npc_ivar", "talk")
	await _do(wood, "npc_ivar", "ask", "windows")
	await _do(store, "clue_refuge", "examine")
	check(got[store.id].lock.digits == 3 and not notes[store.id].has("b07"), "the pulley is locked")
	check(notes[bridge.id].b16.text.contains("An echo never echoes") and notes[wood.id].b12.text.contains("3, 5, 8"),
		"one witness heard the knocks and one knows how to remove the echoes")
	var heard: String = notes[wood.id].b12.text.get_slice("counted ", 1).trim_suffix(".")
	var knocks := ""
	var last := 0
	for count in heard.split(", "):
		last = int(count) - last
		knocks += str(last)
	await _do(store, "clue_refuge", "examine", knocks)
	_share_all()
	check(got[store.id].obj.stage == "accuse", "the party has both lamps")
	var pair: Dictionary = got[store.id].conflicts.pairs[0]
	check(pair.left == "b06" and pair.right == "b07", "the witness and the line disagree")
	room.act(store, 1, "board", "pin", pair.id)
	check(got[bridge.id].conflicts.pairs[0].pinned, "the lights are side by side")
	for seat in seats:
		await _go(seat, _at("board"))
	await _do(store, "board", "board")
	check(got[store.id].board.question.contains("Edda"), "the board asks about Edda")
	await _do(store, "board", "propose", "runa|exchange|b03,b05,b06,b07")
	for seat in seats:
		if seat != store:
			room.act(seat, 1, "x", "vote", "yes")
	check(room.case.outcome == "solved", "the party accounts for both red lights")


func _leave() -> void:
	var s := seats[0]
	for seat in seats:
		await _go(seat, _at("lift"))
	await _do(s, "lift", "winch")
	check(room.case.stage_id() == "hold", "the winch starts the last stand")
	while room.case.stage_id() == "hold" and ticks < LIMIT:
		for seat in seats:
			_defend(seat)
		await _tick()
	check(room.case.stage_id() == "leave", "the gate opens")
	for seat in seats:
		await _go(seat, _at("extract"), 4.0)
	for i in 120:
		await _tick()
	check(not ended.is_empty() and ended.outcome == "solved", "and the party leaves with the truth (%s; flames %d, put out by %s; the First %d; through the gate %s)" % [
			ended.get("outcome", "still there"), room.seven.lit, room.seven.out, room.first.state, seats.map(func(s: Room.Seat) -> bool: return s.escaped)])
	check(_taken.is_empty() and _longest < 60 * 90, "whoever was shut in got out within a minute and a half (longest %d s)" % (_longest / 60))
	print("played %d:%02d, walked %.0f m; flames left %d; knocked out %s, fell %s" % [ticks / 3600, ticks / 60 % 60, walked, room.seven.lit,
		seats.map(func(x: Room.Seat) -> int: return x.stats.downs), seats.map(func(x: Room.Seat) -> int: return x.stats.falls)])


func _share_all() -> void:
	for seat in seats:
		for id: String in notes.get(seat.id, {}):
			if not notes[seat.id][id].shared:
				room.act(seat, 1, "x", "share", id)


func _do(seat: Room.Seat, target: String, action: String, arg := "") -> void:
	for attempt in 6:
		await _go(seat, _at(target))
		got[seat.id].erase("res")
		room.act(seat, 1, target, action, arg)
		if got[seat.id].res.ok:
			return
		await _tick()
	check(false, "%s %s %s: %s" % [action, target, arg, got[seat.id].res.code])


func _go(seat: Room.Seat, to: Vector3, reach := 0.6) -> void:
	_paths.erase(seat.id)
	var limit := ticks + 60 * 240
	while ticks < limit:
		if seat.alive() and seat.motor.pos.distance_to(to) < reach:
			return
		for x in seats:
			if x == seat:
				_walk(x, to)
			else:
				_defend(x)
		await _tick()
	check(false, "%s never got to %s (at %s)" % [seat.name, to, seat.motor.pos])


func _walk(seat: Room.Seat, to: Vector3) -> void:
	var pos := seat.motor.pos
	if not seat.alive():
		_paths.erase(seat.id)
		_send(seat, Vector2.ZERO, seat.yaw, 0.0, 0)
		return
	if _break_out(seat) or _fight(seat, 16.0):
		return
	var friend := _fallen(seat)
	if _aiding.get(seat.id, -1) != (friend.id if friend != null else -1):
		_aiding[seat.id] = friend.id if friend != null else -1
		_paths.erase(seat.id)
	if friend != null:
		to = friend.motor.pos
		if pos.distance_to(to) < 1.6:
			_send(seat, Vector2.ZERO, seat.yaw, 0.0, 0)
			room.act(seat, 1, str(friend.id), "revive", "")
			return
	var path: PackedVector3Array = _paths.get(seat.id, PackedVector3Array())
	if path.is_empty() or path[0].distance_to(pos) > 6.0:
		path = nav.get_point_path(nav.get_closest_point(pos), nav.get_closest_point(to))
	while path.size() > 1 and Vector2(path[0].x - pos.x, path[0].z - pos.z).length() < 0.7:
		path.remove_at(0)
	_paths[seat.id] = path
	if path.is_empty():
		return
	var d := path[0] - pos
	var yaw := atan2(-d.x, -d.z)
	var moved := pos.distance_to(_last.get(seat.id, pos))
	_last[seat.id] = pos
	walked += moved
	_stuck[seat.id] = _stuck.get(seat.id, 0) + 1 if moved < 0.02 else 0
	var buttons := Config.B_SPRINT
	if _stuck[seat.id] > 40:
		_leap[seat.id] = ticks + 24
		_stuck[seat.id] = 0
		var held: Array = _held.get(seat.id, [pos, 0])
		_held[seat.id] = [pos, held[1] + 1 if pos.distance_to(held[0]) < 1.0 else 0]
		_paths.erase(seat.id)
	if ticks < _leap.get(seat.id, 0):  # held, as a person would: letting go at once makes a hop that clears nothing
		buttons |= Config.B_JUMP
		if _held.has(seat.id) and _held[seat.id][1] > 2:  # and nobody goes on leaping at the same rock: they try every other way
			yaw += TAU * 3.0 / 8.0 * _held[seat.id][1]
	_send(seat, Vector2(0, -1), yaw, 0.0, buttons)


## A friend on the ground whom this one is the nearest to help, or null: a family doesn't walk on.
func _fallen(seat: Room.Seat) -> Room.Seat:
	for other in seats:
		if other.alive() or room.caller.holds(other):
			continue
		var far := seat.motor.pos.distance_to(other.motor.pos)
		if far < 45.0 and not seats.any(func(s: Room.Seat) -> bool: return s != seat and s.alive() and not room.caller.holds(s) and s.motor.pos.distance_to(other.motor.pos) < far):
			return other
	return null


func _defend(seat: Room.Seat) -> void:
	if _fallen(seat) != null:
		_walk(seat, seat.motor.pos)
	elif not _break_out(seat) and not _fight(seat, 40.0):
		_send(seat, Vector2.ZERO, seat.yaw + 0.03, 0.0, 0)


## Shoots the nearest moving enemy in view while backing away from it.
## One may see somebody past a corner that the shot over the shoulder would strike. Nobody stands there shooting the wall.
func _can_hit(seat: Room.Seat, h: Hostile) -> bool:
	var chest := h.global_position + Vector3.UP * 1.2
	var flat := chest - seat.motor.pos
	var space := room.get_world_3d().direct_space_state
	var from := Aim.shoulder_point(space, seat.motor.pos, atan2(-flat.x, -flat.z), seat.buttons & Config.B_LEFT_SHOULDER != 0)
	return space.intersect_ray(PhysicsRayQueryParameters3D.create(from, chest, Config.LAYER_WORLD)).is_empty()


## Shut into the ring of ice, and nobody comes: strike it until it breaks. The case has to go on for whoever is taken.
func _break_out(seat: Room.Seat) -> bool:
	if not seat.alive() or not room.caller.holds(seat):
		return false
	if not _taken.has(seat.id):
		_taken[seat.id] = ticks
	var buttons := 0
	match seat.weapon.kind().how:
		"draw":
			buttons = Config.B_AIM | (Config.B_FIRE if seat.weapon.drawn() < 0.98 else 0)
		"melee":
			buttons = Config.B_FIRE if ticks % 40 < 4 else 0
		_:
			buttons = Config.B_RELOAD if seat.weapon.ammo[seat.weapon.slot] == 0 else (Config.B_FIRE if ticks % 3 else 0)
	_send(seat, Vector2(0, -1), seat.yaw, 0.0, buttons)
	return true


func _fight(seat: Room.Seat, reach: float) -> bool:
	var best: Hostile = null
	for h in room.hostiles:
		if h.state in [Hostile.State.STILL, Hostile.State.DOWN] or not h._sees(seat.motor.pos):
			continue
		if ticks < int(_duels.get([seat.id, h], [0, 0, 0])[2]):
			continue
		var d := h.global_position.distance_to(seat.motor.pos)
		if d < reach and seat.weapon.kind().how != "melee" and not _can_hit(seat, h):
			continue
		if d < reach:
			reach = d
			best = h
	if best == null or not seat.alive():
		return false
	# Something can be in sight and out of reach: a Still One outside a window stands as long as it is watched. Then walk on.
	var duel: Array = _duels.get([seat.id, best], [-1, 0, 0])
	if duel[0] != best.hp or ticks > duel[2] + 60 * 60:
		duel = [best.hp, ticks, ticks]
	if ticks - duel[1] > 60 * 8:
		duel = [-1, 0, ticks + 60 * 12]
	_duels[[seat.id, best]] = duel
	var kind: Dictionary = seat.weapon.kind()
	var chest := best.global_position + Vector3.UP * 1.2
	if kind.has("speed"):
		var flight: float = reach / kind.speed
		chest.y += 0.5 * kind.drop * flight * flight
		chest += best.velocity * flight * 0.7
	var flat := chest - seat.motor.pos
	var yaw := atan2(-flat.x, -flat.z)
	var left := seat.buttons & Config.B_LEFT_SHOULDER != 0
	var to := (chest - Aim.shoulder_point(room.get_world_3d().direct_space_state, seat.motor.pos, yaw, left)).normalized()
	var buttons := 0
	match kind.how:
		"draw":
			buttons = Config.B_AIM | (Config.B_FIRE if seat.weapon.drawn() < 0.98 else 0)
		"melee":
			# Shield up while they wind up, cut when they have struck.
			buttons = Config.B_AIM if best.attacking() or reach > 3.0 else Config.B_FIRE
			_send(seat, Vector2(0, -1) if reach > 1.8 else Vector2.ZERO, yaw, 0.0, buttons)
			return true
		_:
			buttons = Config.B_FIRE | Config.B_AIM if ticks % 3 else 0
			if seat.weapon.ammo[seat.weapon.slot] == 0:
				buttons = Config.B_RELOAD
	_send(seat, Vector2(0.4, 1.0) if reach < 6.0 else Vector2.ZERO, atan2(-to.x, -to.z), asin(to.y), buttons)
	return true


func _send(seat: Room.Seat, move: Vector2, yaw: float, pitch: float, buttons: int) -> void:
	_seq[seat.id] += 1
	room.commands(seat, [[_seq[seat.id], move, wrapf(yaw, -PI, PI), pitch, buttons]], room.tick)


func _tick() -> void:
	ticks += 1
	for id: int in _taken.keys():
		if not room.caller.holds(seats[id]):
			_longest = maxi(_longest, ticks - _taken[id])
			_taken.erase(id)
	await physics_frame


func _on_send(seat: Room.Seat, text: String) -> void:
	var m := Protocol.parse_server(text)
	if not got.has(seat.id):
		got[seat.id] = {}
	got[seat.id][m.t] = m
	if m.t == "fact":
		notes.get_or_add(seat.id, {})[m.id] = m
	if m.t == "end":
		ended = m


## The nearest walkable place that satisfies the server's own reach rule, or INF.
func _stand_for(place: Vector3) -> Vector3:
	var best := Vector3.INF
	var space := room.get_world_3d().direct_space_state
	for c: Vector3i in cells:
		var p := nav.get_point_position(cells[c])
		if p.distance_to(place) < minf(best.distance_to(place), Room.INTERACT_RANGE - 0.5) \
				and WorldBuilder.can_reach(space, p, place, Room.INTERACT_RANGE):
			best = p
	return best


## People stroll a few steps from their post, and stand still there while a hunter is about: go to where they are.
func _at(key: String) -> Vector3:
	for r in room.residents:
		if r.key == key and r.pos.distance_to(r.post) > 0.5:
			var beside := _stand_for(r.pos)
			if beside != Vector3.INF:
				return beside
	return _stands[key]


func _spot(key: String) -> Vector3:
	var s: Array = room.world.spots[key]
	return Vector3(s[0], s[1], s[2])


func _flood(from: Vector3) -> void:
	_capsule.radius = Config.CAPSULE_RADIUS + 0.02
	_capsule.height = Config.CAPSULE_HEIGHT - STEP_CLEAR
	var space := room.get_world_3d().direct_space_state
	var start := _stand(space, roundi(from.x / CELL), roundi(from.z / CELL), from.y)
	if start == Vector3.INF:
		check(false, "the spawn is standable")
		return
	var frontier: Array[Vector3i] = [_add(start)]
	while not frontier.is_empty():
		var next: Array[Vector3i] = []
		for c in frontier:
			var here := nav.get_point_position(cells[c])
			for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1),
					Vector2i(1, 1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(-1, -1)]:
				var there := _stand(space, c.x + d.x, c.y + d.y, here.y)
				if there == Vector3.INF:
					continue
				var run := Vector2(d).length() * CELL
				var rise := there.y - here.y
				if rise > maxf(run * 0.95, PlayerMotor.STEP_HEIGHT) or rise < -run * 1.2:
					continue
				if rise > PlayerMotor.STEP_HEIGHT:  # a slope has ground halfway up; the edge of a table doesn't
					var walkable := true
					for part: float in [0.25, 0.5, 0.75]:  # nor is there a strip across it that is too steep to climb
						var half := here.lerp(there, part)
						var under := space.intersect_ray(PhysicsRayQueryParameters3D.create(half + Vector3.UP, half + Vector3.DOWN, Config.LAYER_WORLD))
						if under.is_empty() or part == 0.5 and absf(under.position.y - half.y) > 0.25 or under.normal.y < cos(PlayerMotor.FLOOR_ANGLE):
							walkable = false
					if not walkable:
						continue
				var up := Vector3.UP * 0.75
				if not space.intersect_ray(PhysicsRayQueryParameters3D.create(here + up, there + up, Config.LAYER_WORLD)).is_empty():
					continue
				if not _fits(space, (here + there) * 0.5):  # two free cells with a post between them are not a way through
					continue
				var key := _key(there)
				if not cells.has(key):
					next.append(_add(there))
				nav.connect_points(cells[c], cells[key], false)
		frontier = next


const STEP_CLEAR := 0.4


func _stand(space: PhysicsDirectSpaceState3D, x: int, z: int, y: float) -> Vector3:
	var top := Vector3(x * CELL, y + 1.3, z * CELL)
	if absf(top.x) > room.world.bounds or absf(top.z) > room.world.bounds:
		return Vector3.INF
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(top, top + Vector3.DOWN * 2.8, Config.LAYER_WORLD))
	if hit.is_empty() or hit.normal.y < cos(PlayerMotor.FLOOR_ANGLE):
		return Vector3.INF
	return hit.position if _fits(space, hit.position) else Vector3.INF


func _fits(space: PhysicsDirectSpaceState3D, at: Vector3) -> bool:
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = _capsule
	q.collision_mask = Config.LAYER_WORLD
	q.transform.origin = at + Vector3.UP * (STEP_CLEAR + _capsule.height * 0.5)
	return space.intersect_shape(q, 1).is_empty()


func _key(at: Vector3) -> Vector3i:
	return Vector3i(roundi(at.x / CELL), roundi(at.z / CELL), roundi(at.y / 1.5))


func _add(at: Vector3) -> Vector3i:
	var key := _key(at)
	var id := cells.size()
	cells[key] = id
	nav.add_point(id, at)
	return key
