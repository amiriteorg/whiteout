extends SceneTree
## The optional skipping game. Real feet and jump commands, including a missed beat and a dropped dancer.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/rings.gd

var checks := 0
var failures := 0
var room: Room
var seats: Array[Room.Seat] = []
var pages := {}
var rises := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	failures += int(not ok)
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	room.send.connect(_receive)
	check(IceDance.windup(1, 0) > IceDance.windup(2, 0), "alone, there is more time between jumps")
	for count in range(1, 6):
		seats.append(room.join("Dancer %d" % count, "", count - 1, "da" if count == 2 else "en").seat)
		if count == 3:
			room.case_path = room.case_path.get_base_dir().path_join("borrowed_light.json")
		room._restart()
		pages.clear()
		rises = 0
		await _wait(8)
		await _game(count)
	room._restart()
	check(room.skipping.score == 0 and not room.case.facts.has("ice_page") and room.hoard.find("chest_ice").is_empty(), "a fresh night clears the lake")
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _receive(s: Room.Seat, raw: String) -> void:
	var m := Protocol.parse_server(raw)
	if m.t == "fact" and m.id == "ice_page":
		pages[s.id] = m
	if m.t == "ev" and s.id == 0:
		for e: Array in m.e:
			if e[0] == "chest_rise":
				rises += 1
				check(e[1].size() == 7 and e[1][6] == 1, "the open lid tells nobody what is inside")


func _wait(n: int) -> void:
	for i in n:
		await physics_frame


func _stand(s: Room.Seat, at: Vector3) -> void:
	s.motor.pos = at + Vector3.UP * 0.03
	s.motor.vel = Vector3.ZERO
	s.motor.grounded = false


func _jump(s: Room.Seat) -> void:
	room.commands(s, [[s.last_queued + 1, Vector2.ZERO, 0.0, 0.0, Config.B_JUMP]], room.tick)


func _glide(s: Room.Seat, target: Vector3) -> void:
	await _wait(30)
	for i in 420:
		var to := target - s.motor.pos
		to.y = 0
		var speed := Vector2(s.motor.vel.x, s.motor.vel.z).length()
		if to.length() < IceDance.RADIUS and speed < 0.1:
			break
		var brake := speed * speed / (2.0 * PlayerMotor.ICE_BRAKE)
		var walk := Vector2.UP if to.length() > brake + 0.35 else Vector2.ZERO
		room.commands(s, [[s.last_queued + 1, walk, atan2(-to.x, -to.z), 0.0, 0]], room.tick)
		await physics_frame
	check(s.motor.pos.distance_to(target) < IceDance.RADIUS and s.motor.on_ice, "skated to the next ring on foot")


## However many have come, three circles at most: the others stand in the middle and may jump along without spoiling it.
func _game(people: int) -> void:
	var n := mini(people, Config.TEAM)
	var lead := seats[0]
	var game := room.skipping
	var stage := room.case.stage_id()
	var page: Dictionary = room.case.data.facts.ice_page
	room.baseline(lead)
	check(not room.welcome(lead).contains(page.text) and pages.is_empty() and not room.case.facts.has("ice_page"), "unearned page stays on the host")
	check(room._act(lead, "chest_ice", "take", "owl_feather") == "unknown" and room._act(lead, "fact", "share", "ice_page") == "not_yours", "no reward by guessing its name")
	if n > 1:
		for s in seats:
			_stand(s, IceDance.circle(n, 0, 0))
		await _wait(20)
		check(game.due == 0, "standing on the same spot cannot fill %d rings" % n)
	for i in n:
		var at := IceDance.circle(n, 0, i)
		check(room._ground(at + Vector3.UP * 2).distance_to(at) < 0.1 and not WorldBuilder.wet(room.world, at), "clear, solid ice under circle %d of %d" % [i + 1, n])
		_stand(seats[i], at)
	for i in range(n, people):
		_stand(seats[i], IceDance.MIDDLE + Vector3(i - 3.5, 0, 0))
	await _wait(22)
	if people == 3:
		var third := seats[2]
		room.drop(third)
		await _wait(2)
		check(game.count == 2 and game.due == 0, "an empty seat cancels the beat and removes a circle")
		var back := room.join(third.name, third.token, third.look)
		await _wait(2)
		check(back.resumed and game.count == 3 and game.due > room.tick, "a returning dancer gets a fresh count")
		check(Protocol.parse_server(room.welcome(third)).skipping == game.state().map(func(v: int) -> float: return float(v)), "the welcome carries the same bell time")
	if people == 2:
		_jump(seats[1])
		await _wait(game.due - room.tick)
		_jump(lead)
		await _wait(Skipping.LATE + 3)
		check(game.score == 0 and game.due > room.tick and pages.is_empty(), "a jump too early and one on time make no pair, the ice tries again")
	for beat in IceDance.ROUNDS:
		if n == 1 and beat > 0:
			check(game.due == 0, "the lone player must move")
			await _glide(lead, IceDance.circle(1, beat, 0))
		await _wait(50)
		check(game.due > room.tick and game.count == n, "armed for %d on beat %d" % [n, beat + 1])
		if game.due <= room.tick:
			return
		await _wait(game.due - room.tick - 8)
		for s in seats:
			_jump(s)
			await _wait(4)
		await _wait(15)
		check(game.score == beat + 1, "each jump counted once")
		if beat < 2:
			check(pages.is_empty() and room.hoard.find("chest_ice").is_empty(), "all three beats are needed")
	check(room.case.stage_id() == stage and room.case.tokens.is_empty() and room.case._comparisons().is_empty(), "no change to the investigation")
	check(pages.size() == people and pages[lead.id].text == page.text, "everyone gets the page")
	if n > 1:
		check(pages[1].text != page.text and pages[1].text == room.company.said_in("da", page.text), "the page arrives in Danish")
	pages.clear()
	room.baseline(lead)
	check(pages.has(0) and pages[0].shared, "the page returns with its reader")
	await _wait(40)
	check(rises == 1 and room.hoard.find("chest_ice").offer.size() == 2, "one chest, one choice, even with five people")
	check(room._act(lead, "chest_ice", "open", "") == "range", "walk to the centre to claim the relic")
	_stand(lead, IceDance.MIDDLE + Vector3.RIGHT * 1.6)
	lead.relics.assign(["compass", "wolf_tooth", "railway_spike"])
	check(room._act(lead, "chest_ice", "take", "owl_feather") == "full", "the prize cannot overwrite a full pack")
	check(room._act(lead, "chest_ice", "take", "owl_feather|compass") == "" and lead.motor.charms == Kit.charms(lead.relics), "an ordinary relic exchange")
