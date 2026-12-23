extends "chaos.gd"
## node tests/integration/chaos.mjs --wrong-order 77
## Real clients and sockets. Send competing actions before either client can see the result.


func _evening() -> String:
	Prefs.choose("language", "en")  # Orm's words are compared with the authored ones, whatever this machine speaks
	for a in apps:
		await _act(a, "self", "lang", "en")
	for story in ["borrowed_light", "silent_relay"]:
		var second: bool = story == "borrowed_light"
		await _begin(story)
		await _ask_orm()
		await _early(second)
		await _down_and_ice()
		for stage: Dictionary in room.case.data.stages:
			phase = story + "/" + stage.id
			await _stage(stage.id)
			if stage.id not in ["crossing", "find_aksel"]:
				await _late()
			if stage.id == "flags":
				await _guess("b03")
			if stage.id == "station_records" and not second:
				await _guess("e03")
			if stage.id == "hold":
				await _refused(apps[2], "board", "vote", "yes", "no_vote")
				await _refused(apps[2], "board", "propose", "ivar|debt|x", "too_early")
			if stage.id == "accuse":
				await _slow_vote(second)
				await _race_board(second)
				await _lost_votes(second)
			await _finish_stage(stage.id, second)
		await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.screens.current == "ending"), "all five endings")
		if room._last_page.outcome != "solved":
			_fail("wrong outcome")
		await _replay()
		for a in apps:
			if a.screens.catalogue.selected != ("silent_relay" if second else "borrowed_light"):
				_fail("wrong replay selection")
			if not a._ways.is_empty() or not a.hud.relics.is_empty() or not a.screens.facts.is_empty() or not a.screens.history.is_empty():
				_fail("old game carried over ways=%d relics=%d notes=%d history=%d" % [a._ways.size(), a.hud.relics.size(), a.screens.facts.size(), a.screens.history.size()])
		# Change the suggested story, then let the next _begin pick the other one.
		await _act(apps[0], "self", "story", story)
		await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.screens.catalogue.selected == story), "host switched story")
		if apps[1].map.found.has("pass") or apps[1].map._known(room.world.landmarks["pass"]):
			_fail("exploration carried into the next game")
	return "wrong order, both cases solved"


func _stage(id: String) -> void:
	await _until(func() -> bool: return room.case.stage_id() == id and apps.all(func(a: App) -> bool: return a.case_state.get("stage") == id), "stage on all clients " + id)
	print("stage ", phase, " tick=", room.tick)


func _race_board(second: bool) -> void:
	var a := apps[0]
	var b := apps[1]
	await _visit(a, "board", "board")
	await _visit(b, "board", "board")
	var motive := "debt"
	var id := "b03" if second else "e01"
	a._act("board", "propose", "ivar|" + motive + "|" + id)
	b._act("board", "propose", "soren|" + motive + "|" + id)
	await _until(func() -> bool: return a.replies.has(a._req) and b.replies.has(b._req), "competing proposals")
	var results := [a.replies[a._req], b.replies[b._req]]
	if results.count("") != 1 or results.count("taken") != 1 or room.case.proposal.by != results.find(""):
		_fail("two proposals replaced each other " + str(results))
		return
	for i in [2, 3]:
		await _act(apps[i], "board", "vote", "yes")
	await _until(func() -> bool: return room.case.wrong == 1, "wrong suspect")
	for voter in apps:
		await _until(func() -> bool: return voter.screens.current == "read", "wrong verdict")
		_close(voter)


func _lost_votes(second: bool) -> void:
	var a := apps[0]
	await _visit(a, "board", "propose", "ivar|debt|" + ("b03" if second else "e01"))
	await _act(apps[2], "board", "vote", "yes")
	# One yes and one undecided lose signal together. Only one of the three left agreed.
	for i in [2, 4]:
		apps[i].net._ws.close(-1)
	await _until(func() -> bool: return room.player_count() == 3, "lost connections")
	if room.case.wrong != 1 or room.case.proposal.is_empty() or room.case.proposal.yes.keys() != [a.me]:
		_fail("disconnected votes carried a verdict")
		return
	await _until(func() -> bool: return room.player_count() == 5 and apps[2].screens.current == "vote" and apps[4].screens.current == "vote", "return to ballot")
	for i in [2, 3]:
		await _act(apps[i], "board", "vote", "yes")
	await _until(func() -> bool: return room.case.wrong == 2, "second wrong suspect")
	for voter in apps:
		await _until(func() -> bool: return voter.screens.current == "read", "second wrong verdict")
		_close(voter)
	# If the proposer vanishes, a new occupant of that seat must not inherit their yes.
	await _visit(a, "board", "propose", "ivar|debt|" + ("b03" if second else "e01"))
	await _resume_socket(a)
	if not room.case.proposal.is_empty() or room.case.wrong != 2:
		_fail("unattended ballot after the proposer left")


func _treasure() -> void:
	await super()
	var a := apps[1]
	# A chapter queued behind the previous reading writes a legitimate history
	# entry. Take the before snapshot only after those pages have been told.
	await _until(func() -> bool: return a.opening.chapters.is_empty(), "previous chapter in history", 30 * HZ)
	var id := "b14" if room.case.data.id == "borrowed_light" else "m01"
	await _act(a, "self", "way", "90,90")
	await _visit(a, room.case.data.facts[id].spot, "examine")
	await _until(func() -> bool: return not a.hud.relics.is_empty() and a._ways.has(a.me), "carrying a relic and waypoint")
	var notes := a.screens.facts.duplicate(true)
	var goal := a._goal.duplicate()
	var relics := a.hud.relics.duplicate()
	var way: Vector3 = a._ways[a.me]
	var history := a.screens.history.duplicate(true)
	if notes.size() < 3 or notes[id].shared or goal.is_empty():
		_fail("missing mixed journal or personal goal")
	# Discover somewhere far away, then disconnect elsewhere. The marker alone
	# cannot tell us whether exploration survived the socket break.
	var pass_at: Vector3 = a.world.landmarks["pass"]
	a.map.see(pass_at, false)
	a.map.arrive(pass_at)
	if not a.map.found.has("pass") or not a.map._known(pass_at):
		_fail("missing explored pass before disconnect")
	a.hud._toasts.clear()
	await _resume_socket(a)
	await _until(func() -> bool: return a.hud.goal != "" and a.screens.facts == notes, "restored notes and goal")
	if goal != a._goal or relics != a.hud.relics or relics != a.screens.relics or a._ways.get(a.me) != way or a.screens.history != history:
		_fail("reconnect changed goal=%s relics=%s journal=%s waypoint=%s history=%s" % [goal != a._goal, relics != a.hud.relics, relics != a.screens.relics, a._ways.get(a.me) != way, a.screens.history != history] + " notices=" + str(a.hud._toasts))
	for other in apps:
		if other != a and other.screens.facts.has(id):
			_fail("reserved clue leaked on a socket drop")
	if not a.map.found.has("pass") or not a.map._known(pass_at):
		_fail("reconnect erased discovered landmarks or map fog")
	if a.screens.current == "read" or a.hud._toasts.any(func(t: Array) -> bool: return t[0].contains("showed you")):
		_fail("restored facts played as new discoveries " + str(a.hud._toasts) + " screen=" + a.screens.current)
		return
	await _act(a, "fact", "share", id)
	await _until(func() -> bool: return apps[0].hud._toasts.any(func(t: Array) -> bool: return t[0].contains("showed you") and t[0].contains(notes[id].title)), "live share still announces")


func _act(a: App, target: String, verb: String, arg := "") -> void:
	if verb != "begin":
		await super(a, target, verb, arg)
		return
	var guest := apps[3]
	var view := guest.get_viewport()
	var edit: LineEdit = guest.screens._root.find_children("*", "LineEdit", true, false)[0]
	edit.grab_focus()
	edit.text = "Wait for m"
	if view.gui_get_focus_owner() != edit:
		_fail("lobby chat is not focused")
	await super(a, target, verb, arg)
	await _until(func() -> bool: return guest.opening.visible, "opening during chat")
	var key := InputEventKey.new()
	key.pressed = true
	key.keycode = KEY_E
	key.unicode = "e".unicode_at(0)
	view.push_input(key, true)
	var enter := InputEventKey.new()
	enter.pressed = true
	enter.keycode = KEY_ENTER
	view.push_input(enter, true)
	await _wait(5)
	if not guest.opening.visible or room.seats[guest.me].watching_until <= room.tick:
		_fail("finishing lobby chat skipped the guest's opening")
		return
	await _until(func() -> bool: return guest.opening.elapsed > 0.8, "chat transition")


func _ask_orm() -> void:
	var orm := room.guide
	var guide: Dictionary = room.case.data.guide
	var stage := room.case.stage_id()
	var words: Dictionary = guide.stages[stage]
	orm.step()
	orm.pos = orm._post(words)
	orm.here = true
	orm._spoken = false
	for i in [1, 2]:
		var a := apps[i]
		_near(a, orm.pos)
		await _act(a, Wayfarer.KEY, "talk")
		if a.screens.history.back()[1] != words.text:
			_fail("Orm skipped the first greeting for seat %d in %s" % [i, stage])
			return
		for j in (3 if i == 1 else 1):
			await _act(a, Wayfarer.KEY, "ask", "help")
			if a.screens.history.back()[1] != words.help[j].text:
				_fail("Orm skipped a hint for seat %d in %s" % [i, stage])
				return
		_close(a)


func _refused(a: App, key: String, verb: String, arg: String, code: String) -> void:
	_near(a, room._spot(key))
	a._act(key, verb, arg)
	var req := a._req
	await _until(func() -> bool: return a.replies.has(req), "answer to " + verb)
	if a.replies.get(req) != code:
		_fail("expected %s on %s, got %s" % [code, verb, a.replies.get(req)])


func _together(key: String, verb: String, arg := "") -> void:
	for i in [0, 1]:
		_near(apps[i], room._spot(key))
		apps[i]._act(key, verb, arg)
	for i in [0, 1]:
		var a := apps[i]
		var req := a._req
		await _until(func() -> bool: return a.replies.has(req), "shared " + verb)
		if a.replies.get(req) != "":
			_fail("simultaneous %s failed %s" % [verb, a.replies.get(req)])
		_close(a)


func _early(second: bool) -> void:
	var puzzle: Dictionary = room.case.data.puzzle
	await _refused(apps[2], "board", "board", "", "too_early")
	await _refused(apps[2], "board", "propose", "ivar|debt|x", "too_early")
	await _together("console_a", "set", str(int(puzzle.channel)))
	await _visit(apps[2], "console_b", "set", str(int(puzzle.bearing)))
	if room.case.tokens.has("relay_on") or apps.any(func(a: App) -> bool: return a.case_state.relay):
		_fail("early dials bypassed story conditions")
	# Turn one dial away so the first run still visits every stage.
	await _visit(apps[3], "console_b", "set", "1")
	var id := "b04" if second else "e12"
	var holder := apps[4]
	await _visit(holder, room.case.data.facts[id].spot, "examine")
	await _resume_socket(holder)
	if not holder.screens.facts.has(id) or apps.any(func(a: App) -> bool: return a != holder and a.screens.facts.has(id)):
		_fail("early private find was lost or leaked")
	await _late()
	await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.screens.facts.get(id, {}).get("shared", false)), "departing holder passed on the clue")


func _late() -> void:
	var guest := apps[4]
	var stage := room.case.stage_id()
	guest._leave()
	await _until(func() -> bool: return guest.screens.current == "title" and room.seats[4] == null, "free guest seat")
	guest._join("Bot 4", 4, host.code, url)
	await _until(func() -> bool: return guest.me == 4 and guest._started and guest.player.ready_to_play and guest.case_state.get("stage") == stage, "join during " + stage)
	if guest.opening.visible or guest.screens.catalogue.selected != room.case.data.id or guest._goal.text != room.seats[4].personal.text:
		_fail("late join with stale baseline at " + stage)
	_close(guest)


func _guess(id: String) -> void:
	var key: String = room.case.data.facts[id].spot
	await _together(key, "examine", room.case.data.locks[id].answer)
	if room.case.facts.has(id) or apps.any(func(a: App) -> bool: return a.screens.facts.has(id)):
		_fail("guessed a lock before finding its pieces")


func _find(a: App, id: String) -> void:
	if not room.case.data.locks.has(id):
		await super(a, id)
		return
	var spot: String = room.case.data.facts[id].spot
	await _together(spot, "examine", room.case.data.locks[id].answer)
	for other in apps:
		if other.screens.facts.has(id) != (other.me < 2):
			_fail("wrong reader for simultaneous lock " + id)
		if other.me < 2:
			if other.map.goal != Vector3.INF or other.hud.marker != Vector3.INF or not other.hud.objective.contains("rucksack"):
				_fail("reader sent back to an opened lock " + id)
		elif other.map.goal == Vector3.INF or other.hud.objective.contains("rucksack"):
			_fail("other players lost their goal before the find was shared")
	await _act(apps[1], "fact", "share", id)
	await _until(func() -> bool: return apps.all(func(other: App) -> bool: return other.screens.facts.get(id, {}).get("shared", false)), "two readers sharing " + id)


func _down_and_ice() -> void:
	for s in room.seats:
		room._hurt(s, 10000)
	await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.player.downed), "all down")
	for s in room.seats:
		s.downed_until = room.tick + 1
	await _until(func() -> bool: return apps.all(func(a: App) -> bool: return not a.player.downed and a.hud.flames == 2), "five returns")
	# The Gaunt has one ring. Give every player a turn inside, with a different rescuer.
	for prisoner in apps:
		# From the lake all eight possible ring sites are in range, whichever
		# five sites tonight's chests took. At a remote checkpoint none may be.
		_place(prisoner, room.world.landmarks.lake)
		if not room.caller._shut_in(room.seats[prisoner.me]):
			_fail("no room for ice at " + str(room.seats[prisoner.me].motor.pos))
			return
		await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.stalker.held == prisoner.me), "ice on all clients")
		var helper := apps[(prisoner.me + 1) % apps.size()]
		for a in apps:
			if a.stalker.order.size() != (Caller.SIGNS if a == prisoner else 0):
				_fail("wrong recipient for signs")
		for sign_value: float in prisoner.stalker.order.duplicate():
			var index := helper.stalker.stones.find(sign_value)
			var stone := Snare.stone_at(helper.stalker.middle, index)
			_place(helper, room._ground(stone + Vector3.UP * 4.0, 9.0))
			await _act(helper, "sign_%d" % index, "touch")
		await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.stalker.held < 0 and a.stalker.order.is_empty()), "released from ice")
	await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.hud.flames == 7), "flames restored")


func _slow_vote(second: bool) -> void:
	var id := "b03" if second else "e01"
	var lead := apps[0]
	var delayed := apps[4]
	await _visit(lead, "board", "propose", "ivar|debt|" + id)
	await _until(func() -> bool: return delayed.screens.current == "vote", "vote before lag")
	# Hold one outgoing message until after the next proposal reaches this client.
	delayed.net._send_after = INF
	_press(delayed, "Agree")
	var old := delayed._req
	for i in [1, 2, 3]:
		await _act(apps[i], "board", "vote", "no")
	await _act(lead, "board", "propose", "soren|debt|" + id)
	await _until(func() -> bool: return delayed.screens.current == "vote", "next vote during lag")
	delayed.net._send_after = 0.0
	await _until(func() -> bool: return delayed.replies.has(old), "delayed response")
	if delayed.replies[old] != "no_vote" or room.case.proposal.yes.has(delayed.me):
		_fail("a delayed Agree counted against a different suspect")
		return
	for i in [1, 2, 3]:
		await _act(apps[i], "board", "vote", "no")
	await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.screens.current != "vote"), "rejected vote closed")
