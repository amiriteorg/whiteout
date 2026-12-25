extends SceneTree
## The ancient wilds on the host: minds, mounts, spells, seals, memories, secrets, and how the Still Ones hunt.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/wilds.gd
## Runs in the real valley. What a layout doesn't have (seals before version 3) is stood in for beside the spawn.

var failures := 0
var checks := 0
var room: Room
var seat: Room.Seat
var other: Room.Seat
var heard := {}  # event name -> Array of events
var texts: Array[Dictionary] = []
var _seq := {}
var _first: Array[Animal] = []  # everything that lived there before the tests began
var _open := Vector3.ZERO  # flat open ground


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	room = _room(77)
	if room.case == null:
		print("FAIL no world or no case")
		quit(1)
		return
	_same_seed()
	seat = room.join("One", "", 0).seat
	other = room.join("Two", "", 1).seat
	room.send.connect(_on_send)
	await _ticks(5)
	_beyond()
	_first = room.animals.duplicate()
	_open = _find_open()
	check(_open != Vector3.INF, "there is open ground to test on")
	for h in room.hostiles:
		h.queue_free()
	room.hostiles.clear()
	await _herd()
	await _birds_and_cats()
	await _elk()
	await _bloom_and_veil()
	await _seal()
	await _memory_and_secret()
	await _residents()
	await _protectors()
	await _hunt()
	await _the_edge()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _room(with_seed: int) -> Room:
	var r := Room.new()
	r.valley_seed = with_seed
	r.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(r)
	return r


## The same seed is the same valley, another seed is another one, and none of it touches the story.
func _same_seed() -> void:
	var shape := func(r: Room) -> String: return str(r.animals.map(func(a: Animal) -> Array: return [a.kind, a.pos.snappedf(0.1)]))
	var first: String = shape.call(room)
	var goal := JSON.stringify(room.case.objective())
	room.valley_seed = 78
	room._populate()
	var second: String = shape.call(room)
	check(JSON.stringify(room.case.objective()) == goal, "the story is the same in every valley")
	room.valley_seed = 77
	room._populate()
	check(shape.call(room) == first, "a seed always makes the same valley")
	check(first != second, "and another seed makes another")


## The country past the rim: the same for everybody, standing on real ground, and telling nobody anything.
func _beyond() -> void:
	var told := room.welcome(seat)
	var known: int = int(JSON.parse_string(told).wilds)
	check(known == room.tonight, "whoever joins is told tonight's seed")
	var mine := Wilds.grow(known, room.world.ground)
	var w := room.world.wilds
	check(mine.trees == w.trees and mine.rocks == w.rocks and mine.sites == w.sites and mine.lifts == w.lifts, "and grows the same wilds from it")
	check(Wilds.grow(known + 1, room.world.ground).trees != w.trees, "another seed grows others")
	check(room.rng.seed != known and room.rng.seed != hash(known), "that seed isn't the one that deals private objectives")
	var loose: Array = room.case.data.wilds.filter(func(n: Dictionary) -> bool: return told.contains(n.text) or told.contains(n.title))
	check(loose.is_empty(), "nothing hidden out there is in the welcome")
	check(w.sites.size() == Wilds.SITES.size() and w.secrets.size() == 8 and w.lifts.size() == Wilds.LIFTS, "every place found room (%d sites, %d secrets, %d lifts)" % [w.sites.size(), w.secrets.size(), w.lifts.size()])
	var space := room.get_world_3d().direct_space_state
	var worst := 0.0
	for at: Vector3 in w.sites.map(func(s: Dictionary) -> Vector3: return s.pos):
		var math: Array = room.world.ground.at(at.x, at.z)
		var q := PhysicsRayQueryParameters3D.create(Vector3(at.x + 0.01, at.y + 40.0, at.z), Vector3(at.x + 0.01, at.y - 5.0, at.z), Config.LAYER_WORLD)
		var hit := space.intersect_ray(q)
		if not hit.is_empty() and hit.position.y - math[0] < 1.0:  # above that it's the roof or the arch
			worst = maxf(worst, absf(hit.position.y - math[0]))
		elif hit.is_empty():
			worst = INF
	check(worst < 0.1, "the ground they were placed on is the ground you stand on (%.3f m off)" % worst)
	var count := 0
	var inside := 0
	var crowding := 0
	var solid := 0
	var tried := 0
	for model: String in w.trees:
		for t: Array in w.trees[model]:
			count += 1
			inside += int(maxf(absf(t[0]), absf(t[2])) < Wilds.INNER)
			crowding += int(not w._clear(Vector3(t[0], t[1], t[2]), 14.9))
			if count % 40 == 0:
				tried += 1
				var trunk := Vector3(t[0], t[1] + 1.5, t[2])
				solid += int(not space.intersect_ray(PhysicsRayQueryParameters3D.create(trunk + Vector3(1.2, 0, 0), trunk, Config.LAYER_WORLD)).is_empty())
	check(count > 1200 and inside == 0 and crowding == 0, "%d trees, none in the valley or on top of a site" % count)
	check(solid == tried, "and you can't walk through them (%d of %d)" % [solid, tried])
	var afloat := room.animals.filter(func(a: Animal) -> bool:
		return not a is Spirit and maxf(absf(a.pos.x), absf(a.pos.z)) > Wilds.INNER and absf(a.pos.y - room.world.ground.at(a.pos.x, a.pos.z)[0]) > 0.6)
	check(afloat.is_empty(), "its herds stand on it (%s)" % [afloat.map(func(a: Animal) -> Array: return [a.kind, a.pos])])


## Fly straight out and the wind brings you back; nobody is snatched to the lodge for it.
func _the_edge() -> void:
	room.animals.clear()
	_put(seat, Vector3(Wilds.REACH - 40.0, 110.0, 0.0), -PI / 2.0)
	seat.motor.flying = true
	seat.motor.vel = Vector3(20, 0, 0)
	heard.clear()
	var far := 0.0
	for i in 60 * 20:
		await _ticks(1, Vector2(0, -1))
		far = maxf(far, seat.motor.pos.x)
	check(far > Wilds.REACH and far < Wilds.REACH + 80.0, "the wind stops you at the edge (%.0f m out)" % far)
	check(not heard.has("respawn"), "without a respawn")


func _find_open() -> Vector3:
	var space := room.get_world_3d().direct_space_state
	for ring in range(1, 14):
		for k in 16:
			var at: Vector3 = room.world.landmarks.lake + Vector3.FORWARD.rotated(Vector3.UP, k * TAU / 16.0) * ring * 6.0
			var ground := room._ground(at + Vector3.UP * 20.0, 60.0)
			if ground == Vector3.INF:
				continue
			var ok := true
			for j in 12:
				for reach: float in [6.0, 14.0, 22.0]:
					var side := ground + Vector3.FORWARD.rotated(Vector3.UP, j * TAU / 12.0) * reach
					var g := room._ground(side + Vector3.UP * 5.0, 12.0)
					ok = ok and g != Vector3.INF and absf(g.y - ground.y) < 0.8
				ok = ok and space.intersect_ray(PhysicsRayQueryParameters3D.create(ground + Vector3.UP, ground + Vector3.UP
					+ Vector3.FORWARD.rotated(Vector3.UP, j * TAU / 12.0) * 22.0, Config.LAYER_WORLD)).is_empty()
			if ok:
				return ground
	return Vector3.INF


func _put(s: Room.Seat, at: Vector3, yaw := 0.0) -> void:
	s.motor = PlayerMotor.MotorState.new()
	s.motor.pos = at + Vector3.UP * 0.05
	s.yaw = yaw
	s.motor.facing = yaw + PI
	s.hp = Config.MAX_HP
	s.downed_until = 0


func _ticks(n: int, move := Vector2.ZERO, buttons := 0, who: Room.Seat = null) -> void:
	for i in n:
		if who == null:
			who = seat
		if who != null:
			_seq[who.id] = _seq.get(who.id, 0) + 1
			room.commands(who, [[_seq[who.id], move, who.yaw, who.pitch, buttons]], room.tick)
		await physics_frame


func _on_send(s: Room.Seat, text: String) -> void:
	var m := Protocol.parse_server(text)
	m["to"] = s.id
	texts.append(m)
	if m.t == "ev" and s == seat:
		for e: Array in m.e:
			heard.get_or_add(e[0], []).append(e)


func _act(s: Room.Seat, target: String, action: String, arg := "") -> String:
	texts.clear()
	room.act(s, 1, target, action, arg)
	for m in texts:
		if m.t == "res":
			return m.code
	return "?"


func _add_spirit(kind: String, at: Vector3, yaw := 0.0) -> Spirit:
	var spirit := Spirit.new(900 + room.animals.size(), kind, [at.x, at.y, at.z, 0.0, yaw], room.rng)
	spirit.pos = at
	spirit.home = at
	room.animals.append(spirit)
	return spirit


func _forward(yaw: float) -> Vector3:
	return Vector3.FORWARD.rotated(Vector3.UP, yaw)


# --- wildlife -----------------------------------------------------------------------------------------------------

func _herd() -> void:
	room.animals.clear()
	for k in 5:
		var a := Animal.new(500 + k, "reindeer", [_open.x, _open.y, _open.z, 5.0], room.rng)
		a.pos = room._ground(_open + Vector3(k * 1.6 - 3.0, 4, -2), 10.0)
		a.home = _open
		room.animals.append(a)
	_put(seat, _open + _forward(0) * -34.0)
	_put(other, _open + Vector3.UP * 0.1 + _forward(0) * -36.0)
	await _ticks(120)
	var before: Vector3 = _middle()
	room.noise.append([seat.motor.pos, room.tick + 30])
	await _ticks(180)
	var fled := _middle().distance_to(before)
	check(fled > 8.0, "a shot sends the herd running, together (%.0f m)" % fled)
	check(room.animals.all(func(a: Animal) -> bool: return a.pos.distance_to(_middle()) < 26.0), "and it stays a herd")
	check(room.animals.all(func(a: Animal) -> bool: return absf(a.pos.y - room._ground(a.pos + Vector3.UP * 1.5, 6.0).y) < 0.5), "with its hooves on the ground")


func _birds_and_cats() -> void:
	for kind: String in ["raven", "ptarmigan", "snowy_owl"]:
		room.animals.clear()
		var bird := Animal.new(520, kind, [_open.x, _open.y, _open.z, 8.0], room.rng)
		bird.pos = room._ground(_open + Vector3.UP * 4.0, 10.0)
		room.animals.append(bird)
		_put(seat, _open + _forward(0) * -30.0)
		_put(other, _open + _forward(0) * -32.0)
		await _ticks(20)
		room.noise.append([seat.motor.pos, room.tick + 30])
		var highest := 0.0
		var ran := 0
		for n in 240:
			await physics_frame
			highest = maxf(highest, bird.pos.y - room._ground(bird.pos + Vector3.UP * 0.5, 60.0).y)
			ran += int(bird.state == Animal.State.RUN)
		check(highest > 2.0 and ran == 0, "a frightened %s flies, it doesn't run (%.1f m up, %d ticks on foot)" % [kind, highest, ran])
	room.animals.clear()
	var cat := Animal.new(530, "snow_leopard", [_open.x, _open.y, _open.z, 5.0], room.rng)
	cat.pos = room._ground(_open + Vector3.UP * 4.0, 10.0)
	cat.hunger = 1.0
	var hare := Animal.new(531, "hare", [_open.x, _open.y, _open.z, 2.0], room.rng)
	hare.pos = room._ground(_open + Vector3(0, 4, 24), 10.0)
	hare.hunger = 0.0
	room.animals.append(cat)
	room.animals.append(hare)
	var stalked := 0
	var rushed := 0
	for n in 60 * 45:
		await physics_frame
		stalked += int(cat.state == Animal.State.PROWL)
		rushed += int(cat.state == Animal.State.RUN and cat.doing == &"hunt")
	check(stalked > 200 and rushed > 5, "a hungry snow leopard creeps up and only then runs (%d ticks low, %d fast)" % [stalked, rushed])
	check(hare in room.animals, "and the hare gets away: nobody has to watch it die")
	for kind: String in Animal.RESIDENTS:
		check(_lives_here(kind) == Animal.RESIDENTS[kind].size(), "every %s of the valley found ground to live on (%d)" % [kind, _lives_here(kind)])


## How many of a kind a fresh room has inside the valley. The first room's own were cleared by the tests.
func _lives_here(kind: String) -> int:
	return _first.filter(func(a: Animal) -> bool: return a.kind == kind and maxf(absf(a.pos.x), absf(a.pos.z)) < Wilds.INNER).size()


func _middle() -> Vector3:
	var sum := Vector3.ZERO
	for a in room.animals:
		sum += a.pos
	return sum / room.animals.size()


func _elk() -> void:
	room.animals.clear()
	_put(other, _open + _forward(0) * -60.0)
	var elk := _add_spirit("elk", _open + _forward(0) * 6.0)
	_put(seat, _open)
	check(_act(seat, str(elk.id), "ride") == "range", "an elk can't be mounted from afar")
	_put(seat, elk.pos + Vector3(2.0, 0, 0))
	check(_act(seat, str(elk.id), "ride") == "wary", "nor before it knows you")
	await _ticks(240)
	elk.pos = _open + _forward(0) * 11.0
	elk.fear = 0.0
	_put(seat, _open)
	while seat.motor.pos.distance_to(elk.pos) > 3.0 and room.tick < 5000 and elk.pos.distance_to(_open) < 25.0:
		var to := elk.pos - seat.motor.pos
		seat.yaw = atan2(-to.x, -to.z)
		await _ticks(1, Vector2(0, -1), Config.B_WALK)
	await _ticks(30)
	check(elk.state == Animal.State.BOW, "walk up slowly and it bows (%s, trust %.2f)" % [Animal.State.keys()[elk.state], elk._trust(seat.id)])
	check(_act(seat, str(elk.id), "ride") == "" and seat.motor.mount == PlayerMotor.ELK, "then it carries you")
	check(_act(other, str(elk.id), "ride") != "", "one rider at a time")
	seat.yaw = 0.0
	var from := seat.motor.pos
	await _ticks(130, Vector2(0, -1), Config.B_SPRINT)
	check(from.distance_to(seat.motor.pos) > 8.0 and elk.pos.distance_to(seat.motor.pos) < 1.0, "and it goes where you go (%.0f m)" % from.distance_to(seat.motor.pos))
	await _ticks(1, Vector2.ZERO, Config.B_SLIDE)
	await _ticks(2)
	check(seat.motor.mount == 0 and elk.rider < 0 and elk.state != Animal.State.RIDDEN, "getting off frees it")
	elk.mount_by(seat.id)
	seat.steed = elk
	seat.motor.mount = PlayerMotor.ELK
	room._hurt(seat, 9999)
	check(elk.rider < 0 and seat.motor.mount == 0, "being struck down frees it too")
	_put(seat, _open)


# --- spells -------------------------------------------------------------------------------------------------------

## Which spells the buttons cast depends on who you are.
func _become(s: Room.Seat, who: String) -> void:
	for i in Kit.PEOPLE.size():
		if Kit.PEOPLE[i].name == who:
			s.look = i
	s.motor.who = s.look
	s.motor.breath = PlayerMotor.BREATH_MAX


func _bloom_and_veil() -> void:
	room.animals.clear()
	_become(seat, "Boden")
	_put(seat, _open)
	await _ticks(5)
	heard.clear()
	await _ticks(1, Vector2.ZERO, Config.B_SPELL_A)
	await _ticks(3)
	check(room.blooms.size() == 1 and heard.has("bloom"), "Ice Bloom grows a wall")
	var eye := seat.motor.pos + Vector3.UP
	var ray := PhysicsRayQueryParameters3D.create(eye, eye + _forward(0) * 8.0, Config.LAYER_WORLD)
	check(not room.get_world_3d().direct_space_state.intersect_ray(ray).is_empty(), "that stops what comes at you")
	check(JSON.parse_string(room.welcome(seat)).blooms.size() == 1, "someone who joins now sees it")
	await _ticks(Room.BLOOM_TIME)
	check(room.blooms.is_empty() and room.get_world_3d().direct_space_state.intersect_ray(ray).is_empty(), "and it melts")
	_become(seat, "Kira")
	_put(seat, _open)
	await _ticks(5)
	await _ticks(1, Vector2.ZERO, Config.B_SPELL_B)
	await _ticks(2)
	check(seat.hidden, "White Veil hides you")
	await _ticks(110, Vector2(0, -1), Config.B_SPRINT)
	check(not seat.hidden, "only while you stay in it")
	await _ticks(Room.VEIL_TIME)
	check(room.veils.is_empty(), "and it blows away")


# --- seals, memories, secrets ----------------------------------------------------------------------------------------

func _seal() -> void:
	room.animals.clear()
	var at := _open + _forward(0) * 8.0
	var made_up := not room.world.seals.has("sanctuary")
	var kept: Dictionary = room.world.seals.get("sanctuary", {})
	room.world.seals["sanctuary"] = {"pos": at, "yaw": 0.0, "node": Node3D.new(), "open": 0.0}
	_put(seat, _open, PI)
	check(_act(seat, "sanctuary", "thread") == "range", "a thread needs you to look at the seal")
	seat.yaw = 0.0
	check(_act(seat, "nowhere", "thread") == "range", "an invented seal can't be threaded")
	var guardian := _add_spirit("guardian", at + Vector3(3, 0, 0))
	guardian.awake = true
	guardian.angry = 1000.0
	guardian.post = guardian.pos
	check(_act(seat, "sanctuary", "thread") == "", "Aurora Thread takes hold")
	await _ticks(60)
	check(room.threads.get("sanctuary", 0.0) == 0.0, "but not while the guardian stands before it")
	room.animals.clear()
	heard.clear()
	await _ticks(60)
	var alone: float = room.threads.get("sanctuary", 0.0)
	_put(other, _open + Vector3(1.5, 0, 0))
	check(_act(other, "sanctuary", "thread") == "", "a second person can join in")
	await _ticks(60)
	var both: float = room.threads.get("sanctuary", 0.0) - alone
	check(both > alone * 1.7, "and two are twice as fast (%.2f, then %.2f a second)" % [alone, both])
	await _ticks(200)
	check(room.opened.has("sanctuary") and heard.has("opened") and seat.thread == "", "the seal opens")
	check("sanctuary" in JSON.parse_string(room.welcome(seat)).seals, "and stays open for those who come later")
	(room.world.seals.sanctuary.node as Node).free()
	room.opened.clear()
	if made_up:
		room.world.seals.erase("sanctuary")
	else:
		room.world.seals["sanctuary"] = kept
	_put(other, _open + _forward(0) * -60.0)


func _memory_and_secret() -> void:
	var memories: Dictionary = room.world.memories
	room.world.memories = {"woods": [[_open.x, _open.y, _open.z], [_open.x + 12.0, _open.y, _open.z]]}
	_put(seat, _open)
	seat.sight_ready = 0
	heard.clear()
	check(_act(seat, "", "sight") == "", "Echo Sight can be used")
	await _ticks(3)
	check(heard.has("echo") and heard.echo[0][1] == "woods" and not heard.echo[0][2].is_empty(), "where something happened, it shows")
	var shown := JSON.stringify(heard.get("echo", [])).to_lower()
	var named := ["mira", "ivar", "runa", "soren", "killer", "murder"].filter(func(w: String) -> bool: return shown.contains(w))
	check(named.is_empty(), "without naming anybody (%s)" % [named])
	room.world.memories = memories

	room.secrets.assign([{"pos": _open + _forward(0) * 40.0, "title": "T", "text": "only for the finder", "found": false}])
	var fox := _add_spirit("ribbon_fox", _open)
	fox.wait = 0.0
	await _ticks(60)
	check(fox.shown() and fox.secret == 0, "a Ribbon Fox turns up near something nobody has found")
	var start := fox.pos.distance_to(room.secrets[0].pos)
	texts.clear()
	for i in 14:
		var to := fox.pos - seat.motor.pos
		seat.yaw = atan2(-to.x, -to.z)
		await _ticks(30, Vector2(0, -1))
	check(fox.pos.distance_to(room.secrets[0].pos) < start - 12.0 or not fox.shown(), "and leads whoever follows it there")
	_put(seat, room.secrets[0].pos)
	await _ticks(15)
	check(room.secrets[0].found, "standing on it finds it")
	var got := texts.filter(func(m: Dictionary) -> bool: return m.t == "read")
	check(got.size() == 1 and got[0].to == seat.id and got[0].passing, "and only the finder reads it, in passing")
	room.animals.clear()
	room.secrets.clear()


# --- people -------------------------------------------------------------------------------------------------------

func _residents() -> void:
	check(room.residents.size() == 5, "five people live here")
	var r: Resident = room.residents[0]
	_put(seat, r.post + Vector3(40, 0, 0))
	_put(other, r.post + Vector3(42, 0, 0))
	var far := 0.0
	var strolled := false
	for i in 90:
		await _ticks(30)
		far = maxf(far, r.pos.distance_to(r.post))
		strolled = strolled or r.act == Resident.Act.STROLL
	check(strolled and far > 0.6, "left alone, they move about (%.1f m)" % far)
	check(far < Resident.TETHER + 0.8, "but keep near their post")
	var stand := WorldBuilder.points([room.world.spots[r.key]])[0]
	for x in room.residents:
		x.pos = x.post
	for i in 24:
		var at := stand + Vector3.FORWARD.rotated(Vector3.UP, i * TAU / 24.0) * 1.6
		var ground := room._ground(at + Vector3.UP * 1.5, 3.0)
		if ground != Vector3.INF and WorldBuilder.can_reach(room.get_world_3d().direct_space_state, ground, stand, Room.INTERACT_RANGE):
			_put(seat, ground)
			break
	check(_act(seat, r.key, "talk") == "" and r.act == Resident.Act.TALK, "spoken to, they turn to you")
	room.noise.append([r.pos + Vector3(10, 0, 0), room.tick + 30])
	await _ticks(12)
	check(r.act == Resident.Act.FLINCH, "and a shot makes them flinch")


# --- those on your side, and those that aren't --------------------------------------------------------------------

func _still_one(kind: String, at: Vector3) -> Hostile:
	var h := Hostile.create(700 + room.hostiles.size(), kind, room._ground(at + Vector3.UP * 3.0, 9.0), 0.0)
	room.add_child(h)
	room.hostiles.append(h)
	return h


func _protectors() -> void:
	room.animals.clear()
	_put(seat, _open)
	_put(other, _open + _forward(0) * -80.0)
	var h := _still_one("sentinel", _open + _forward(0) * 16.0)
	h.state = Hostile.State.AWAKE
	h.target_id = seat.id
	var wolf := _add_spirit("spirit_wolf", _open)
	wolf.wait = 0.0
	heard.clear()
	await _ticks(20)
	check(wolf.shown() and heard.has("howl"), "a Wolf Spirit comes when a Still One hunts you")
	room.animals.clear()
	var guardian := _add_spirit("guardian", _open + _forward(0) * 9.0)
	guardian.awake = true
	guardian.angry = 20.0
	h.global_position = room._ground(guardian.pos + Vector3(3, 3, 0), 9.0)
	h.state = Hostile.State.AWAKE
	await _ticks(12)
	check(h.state == Hostile.State.DOWN, "the Stone Guardian strikes a Still One down")
	h.queue_free()
	room.hostiles.clear()
	room.animals.clear()


func _hunt() -> void:
	_put(seat, _open)
	_put(other, _open + _forward(0) * -80.0)
	var pack: Array[Hostile] = []
	for k in 4:
		var h := _still_one("sentinel", _open + _forward(0.5 * k - 0.75) * 13.0)
		h.state = Hostile.State.AWAKE
		h.target_id = seat.id
		pack.append(h)
	var most := 0
	var struck := false
	for i in 600:
		await _ticks(1)
		seat.hp = Config.MAX_HP
		var busy := pack.filter(func(h: Hostile) -> bool: return h.attacking()).size()
		most = maxi(most, busy)
		struck = struck or busy > 0
	check(struck and most <= Hostile.PACK, "they take turns: at most %d of 4 strike at once (%d)" % [Hostile.PACK, most])
	# Out of sight they go and look where they last saw you, instead of knowing.
	for h in pack.slice(1):
		h.queue_free()
	room.hostiles.assign([pack[0]])
	var one := pack[0]
	one.global_position = room._ground(_open + _forward(0) * 14.0 + Vector3.UP * 3.0, 9.0)
	one.state = Hostile.State.AWAKE
	one.target_id = seat.id
	_put(seat, _open)
	await _ticks(20)
	room.veils.append({"pos": _open, "until": room.tick + 1200})
	var searched := false
	for i in 500:
		await _ticks(1)
		searched = searched or one.state == Hostile.State.SEARCH
	check(searched, "hidden, you are searched for (%s)" % Hostile.State.keys()[one.state])
	check(seat.hp == Config.MAX_HP, "and not found")
