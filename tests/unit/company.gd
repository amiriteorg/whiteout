extends SceneTree
## The lobby, written lines, marks, waypoints and languages, as rules of the host.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/company.gd

var failures := 0
var checks := 0
var room: Room
var inbox := {}  # seat -> [messages]


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame


func _last(id: int, type: String) -> Dictionary:
	var all: Array = inbox.get(id, []).filter(func(m: Dictionary) -> bool: return m.t == type)
	return all[-1] if not all.is_empty() else {}


func _event(id: int, kind: String) -> Array:
	for m: Dictionary in inbox.get(id, []):
		if m.t == "ev":
			for e: Array in m.e:
				if e[0] == kind:
					return e
	return []


func _run() -> void:
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	room.company.lobby = true
	room.send.connect(func(s: Room.Seat, text: String) -> void: inbox.get_or_add(s.id, []).append(JSON.parse_string(text)))
	root.add_child(room)
	var a: Room.Seat = room.join("Ada", "", 0).seat
	var b: Room.Seat = room.join("Bo", "", 1, "da").seat
	var c: Room.Seat = room.join("Cy", "", 2).seat
	await _ticks(3)

	print("the lobby")
	var l := _last(0, "lobby")
	check(l.open and l.people.size() == 3 and int(l.lead) == 0, "tells everybody who is here and who leads")
	check(l.people[1] == [1.0, "Bo", 1.0, 0.0] and l.keys().all(func(k: String) -> bool: return k in ["v", "t", "open", "lead", "seats", "people"]), "a name, a character and ready or not: nothing else")
	var before := a.motor.pos
	room.commands(a, [[1, Vector2(0, -1), 0.0, 0.0, Config.B_SPRINT]], 0.0)
	await _ticks(20)
	check(a.motor.pos.distance_to(before) < 0.01 and _last(0, "s").is_empty(), "nothing moves while people get dressed")
	check(room._act(a, "self", "look", "1") == "taken" and a.look == 0, "a character somebody has is taken")
	room.act(a, 1, "self", "look", "3")
	check(a.look == 3 and a.weapon.ids == Weapon.WeaponState.of(3).ids and a.hp == a.full(), "a free one can be chosen, with everything that goes with it")
	check(room._act(b, "self", "begin", "") == "not_yours", "only the one who leads sets out")
	check(room._act(a, "self", "begin", "") == "not_ready", "and not before the others are ready")
	check(room._act(a, "body", "examine", "") == "too_early", "the case doesn't start in the lobby")
	room._act(b, "self", "ready", "1")
	room._act(c, "self", "ready", "1")
	var d: Room.Seat = room.join("Di", "", 0).seat
	var e: Room.Seat = room.join("Ed", "", 4).seat
	var five := _last(4, "lobby")
	check(five.seats == 5 and five.people.size() == 5 and five.people[4] == [4.0, "Ed", float(e.look), 0.0], "the fifth seat sees all five, including their own card")
	check(five.people.all(func(p: Array) -> bool: return p.size() == 4) and _last(0, "lobby") == five, "the whole lobby sees the same four public fields")
	check(room.join("Six", "").is_empty(), "a sixth cannot join")
	room._act(d, "self", "ready", "1")
	check(room._act(a, "self", "begin", "") == "not_ready", "the fifth person must be ready too")
	room._act(e, "self", "ready", "1")
	check(_last(0, "lobby").people[4][3] == 1, "the leader sees the fifth ready")
	check(room.company.say(d, 4, "for Ed") == "" and _last(4, "said").text == "for Ed" and _last(0, "said").is_empty(), "the fifth can be addressed privately")
	room.drop(e)
	room.drop(d)
	room.drop(c)
	await _ticks(2)
	check(room.seats[2] == null and _last(0, "lobby").people.size() == 2, "whoever leaves the lobby leaves no empty body behind")
	check(room._act(a, "self", "begin", "") == "" and not room.company.lobby, "then they go")
	await _ticks(8)
	check(not _last(0, "lobby").open and not _last(0, "s").is_empty(), "and everybody is told, and the valley moves")
	c = room.join("Cy", "", 2).seat
	check(JSON.parse_string(room.welcome(c)).lobby.open == false, "somebody late walks straight in")

	print("written lines")
	inbox.clear()
	check(room.company.say(a, 1, "just us") == "" and _last(1, "said").text == "just us" and _last(0, "said").text == "just us" and _last(2, "said").is_empty(), "a private line goes to two people")
	check(room.company.say(a, 0, "me") == "unknown" and room.company.say(a, 3, "nobody") == "unknown", "not to oneself, nor to an empty seat")
	check(room.company.say(a, -1, "  \u200b\u202e ") == "bad_msg", "nothing isn't a message")
	check(Company.clean("x".repeat(500)).length() == Company.LINE, "long ones are cut")
	var through := 0
	for i in 20:
		through += int(room.company.say(b, -1, "again %d" % i) == "")
	check(through == int(Company.BURST), "five at once, then wait (%d)" % through)
	await _ticks(100)
	check(room.company.say(b, -1, "later") == "", "and later there is room again")

	print("pointing")
	inbox.clear()
	a.yaw = 0.0
	a.pitch = -0.3
	check(room._act(a, "self", "mark", "danger") == "" and room._act(a, "self", "mark", "danger") == "cooldown", "one mark at a time")
	await _ticks(2)
	var m := _event(1, "mark")
	var at := Vector3(m[3], m[4], m[5])
	var from := a.motor.pos + Vector3.UP * Config.PIVOT_HEIGHT
	check(at.distance_to(from) < Company.MARK_REACH and Aim.direction(a.yaw, a.pitch).angle_to(at - from) < 0.02, "it lies where they look, %.0f m away" % at.distance_to(from))
	check(room._act(a, "self", "mark", "murderer") == "unknown", "only the three that exist")
	check(room._act(a, "self", "way", "nan,0") != "" and room._act(a, "self", "way", "5000,0") == "range" and room._act(a, "self", "way", "30,-40") == "", "a waypoint is a place in the valley")
	check(room.company.ways().size() == 1 and JSON.parse_string(room.welcome(c)).ways.size() == 1, "and whoever joins later sees it")
	room._act(a, "self", "way", "")
	check(room.company.ways().is_empty(), "it can be taken away")

	print("languages")
	inbox.clear()
	room.case._mark("seen:body")
	room.case.public.emit("obj", room.case.objective())
	check(_last(0, "obj").text.begins_with("Aksel is dead") and _last(1, "obj").text.begins_with("Aksel er død"), "each reads the same thing in their own words")
	room.case.talk(1, "ivar")
	check(_last(1, "dlg").name == "Ivar, vejviser" and _last(1, "dlg").topics[0][1] == "Hvor var du den 14.?", "people answer in it too")
	room.events.append(["echo", "woods", [], room.case.data.echoes.woods.text])
	await _ticks(2)
	check(_event(1, "echo")[3].begins_with("En mand") and _event(0, "echo")[3].begins_with("A man"), "and the echoes")
	room._act(b, "self", "lang", "en")
	check(b.lang == "en" and _last(1, "obj").text.begins_with("Aksel is dead"), "changing it says everything known again")
	check(room._act(b, "self", "lang", "xx") == "unknown", "an unknown one is refused")
	print("the last player leaves")
	room.hold_ticks = 12
	var previous := room.case
	for seat in [a, b, c]:
		room.drop(seat)
	await _ticks(4)
	check(room.case == previous and not room.company.lobby, "a party with no connection still owns its game during the grace period")
	check(room.join("Bo", b.token).resumed, "the last player can still get back")
	await _ticks(12)
	check(room.case == previous and room.player_count() == 1, "other reservations expiring leave that game alone")
	room.drop(b)
	await _ticks(14)
	check(room.case != previous and room.case.facts.is_empty() and room.case.tokens.is_empty(), "the last reservation expiring clears the case")
	check(room.company.lobby and room.join("New", "").seat.id == 0, "a new group starts back in the lobby")
	await _story_cards()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _story_cards() -> void:
	room.free()
	inbox.clear()
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	room.company.lobby = true
	room.send.connect(func(s: Room.Seat, raw: String) -> void: inbox.get_or_add(s.id, []).append(Protocol.parse_server(raw)))
	root.add_child(room)
	var host: Room.Seat = room.join("Al", "", 0).seat
	var guest: Room.Seat = room.join("Bo", "", 1, "da").seat
	await _ticks(3)
	room.baseline(host)
	room.baseline(guest)
	var jackets := _last(host.id, "stories")
	check(jackets.selected == "silent_relay" and jackets.cards.size() == 2, "the first story remains the default")
	check(jackets.size() == 4 and jackets.cards.all(func(card: Dictionary) -> bool:
		return card.size() == 3 and card.has_all(["id", "title", "text"])), "each jacket has just an id, title and one line")
	check(_last(guest.id, "stories").cards[0].title == "Det tavse relæ" and _last(guest.id, "stories").cards[1].title == "Det lånte lys", "both titles arrive in Danish before choosing")
	check(room._act(guest, "self", "story", "borrowed_light") == "not_yours", "a guest cannot choose")
	check(room._act(host, "self", "story", "../borrowed_light") == "unknown" and room.case.data.id == "silent_relay", "the request cannot contain a path")
	room._act(guest, "self", "ready", "1")
	check(room._act(host, "self", "story", "borrowed_light") == "" and not guest.ready, "a real change asks for fresh readiness")
	await _ticks(3)
	check(room.case.data.id == "borrowed_light" and room.world.spots.has("clue_bag") and not room.world.spots.has("clue_satchel"), "the host has only this case’s props")
	check(_last(host.id, "stories").selected == "borrowed_light" and _last(guest.id, "stories").selected == "borrowed_light", "both seats see the same choice")
	check(_last(guest.id, "obj").text.begins_with("Edda skulle") and not _last(host.id, "obj").body, "the private objective is in the new language and the old body is gone")
	var lines: Array = room.case.data.secrets + room.case.data.wilds + room.case.data.far
	check(not room.secrets.is_empty() and room.secrets.all(func(s: Dictionary) -> bool:
		return lines.any(func(p: Dictionary) -> bool: return p.text == s.text)), "even the fox leads only to this story’s scraps")
	var public := str(inbox)
	check(not public.contains(room.case.data.chain[0]) and not public.contains(room.case.data.resolution.solved)
		and not public.contains(room.case.data.facts.b03.text) and not public.contains(room.company.said_in("da", room.case.data.facts.b03.text)), "neither language leaks the solution or an unearned page")
	room._act(guest, "self", "lang", "en")
	check(_last(guest.id, "stories").cards[1].text == room.case.data.card.text, "language changes include both jackets")
	room._act(guest, "self", "ready", "1")
	room._act(host, "self", "story", "borrowed_light")
	check(guest.ready, "selecting the same card keeps readiness")
	room._act(host, "self", "begin", "")
	check(_last(host.id, "opening").lines == room.case.data.opening and room._act(host, "self", "story", "silent_relay") == "too_early", "the selected story opens and the choice locks")
	var late: Room.Seat = room.join("Cy", "", 3).seat
	room.baseline(late)
	check(Protocol.parse_server(room.welcome(late)).story == "borrowed_light" and _last(late.id, "stories").selected == "borrowed_light" and _last(late.id, "opening").is_empty(), "a late arrival gets the choice without a film")
	room.drop(guest)
	var again := room.join("Bo", guest.token, 1, "da")
	room.baseline(guest)
	check(again.resumed and _last(guest.id, "stories").selected == "borrowed_light" and _last(guest.id, "stories").cards[1].title == "Det lånte lys", "a rejoin gets the same case in its own language")
	for i in Seven.ALL:
		room.seven.lose("snow", host)
	check(room._act(guest, "self", "again", "lobby") == "" and room.company.lobby, "play again returns everyone to the lobby")
	await _ticks(3)
	check(_last(host.id, "stories").selected == "silent_relay" and _last(late.id, "welcome").story == "silent_relay"
		and not room.world.spots.has("clue_bag") and room.world.spots.has("clue_satchel"), "the other story is offered with clean evidence")
	check(room._act(host, "self", "story", "borrowed_light") == "", "the leader can still repeat the previous case")
