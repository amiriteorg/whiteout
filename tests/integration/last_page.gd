extends "chaos.gd"
## node tests/integration/chaos.mjs --last-page 77
## Try a different route, then let the seventh flame go out with two votes in flight.

var after_loss := false
var late_votes := []


func _evening() -> String:
	for story in ["borrowed_light", "silent_relay"]:
		after_loss = false
		await _begin(story)
		phase = story + "/inside"
		await _inside()
		phase = story + "/preset"
		var second: bool = story == "borrowed_light"
		var lead := apps[0]
		await _visit(lead, "console_a", "set", "7" if second else "4")
		await _visit(apps[2], "console_b", "set", "2" if second else "6")
		if room.case.tokens.has("relay_on"):
			_fail("relay woke too soon")
		await _visit(apps[1], "clue_bag" if second else "body", "examine")
		if second:
			await _break_open(apps[2], "b03")
			await _break_open(apps[3], "b05")
		await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.case_state.stage == "station_records" and a.case_state.relay), "preset dials")
		if second:
			await _find(apps[4], "b06")
			await _break_open(lead, "b07")
		else:
			# The archive copy and the outside log can replace both relay papers.
			await _find(apps[4], "e09")
			await _find(apps[3], "e08")
			await _find(apps[2], "e10")
			await _find(apps[1], "e07")
		await _until(func() -> bool: return room.case.stage_id() == "accuse", "alternate route")
		phase = story + "/last flame"
		var proposal := "runa|exchange|b03,b05,b06,b07" if second else "mira|diversion|e07,e08,e09,e10"
		await _visit(lead, "board", "propose", proposal)
		for a in [apps[1], apps[2]]:
			await _until(func() -> bool: return a.screens.current == "vote", "vote before the loss")
			a.net._send_after = INF
			_press(a, "Agree")
		for count in [5, 2]:
			for i in count:
				var seat := room.seats[i]
				room._hurt(seat, 10000)
				seat.downed_until = room.tick + 1
			await _wait(3)
		await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.screens.current == "ending"), "all lost")
		if room._last_page.outcome != "lost" or not room._last_page.chain.is_empty():
			_fail("loss gave away the story")
		after_loss = true
		for a in [apps[1], apps[2]]:
			a.net._send_after = 0.0
		await _until(func() -> bool: return apps[1].replies.has(apps[1]._req) and apps[2].replies.has(apps[2]._req), "late replies")
		if room.case.outcome != "" or not room.case.proposal.is_empty() or apps.any(func(a: App) -> bool: return a.screens.current != "ending"):
			_fail("a late ballot replaced the last page: %s %s" % [room.case.outcome, late_votes])
		if not late_votes.is_empty():
			_fail("the host sent votes after losing " + str(late_votes))
		_near(lead, room._spot("board"))
		lead._act("board", "propose", proposal)
		await _until(func() -> bool: return lead.replies.has(lead._req), "proposal after loss")
		if lead.replies[lead._req] != "too_early":
			_fail("the board reopened after loss")
		await _resume_socket(apps[3])
		await _until(func() -> bool: return apps[3].screens.current == "ending", "lost ending restored")
		if not late_votes.is_empty():
			_fail("reconnecting received an expired vote")
		await _replay()
	return "both cases, no verdict after loss"


func _break_open(a: App, id: String) -> void:
	await _visit(a, room.case.data.facts[id].spot, "examine", "force")
	await _act(a, "fact", "share", id)


func _message(m: Dictionary, a: App) -> void:
	super(m, a)
	if after_loss and m.t == "vote":
		late_votes.append([a.me, m.get("result", "question")])

func _inside() -> void:
	# One ring can surround several travellers. Put the others around the captive
	# with no helper outside. Freya must be able to thaw it from within.
	_place(apps[0], room.world.landmarks.lake)
	if not room.caller._shut_in(room.seats[0]):
		_fail("could not form the ring")
		return
	var middle: Vector3 = room.caller.ring.pos
	for i in range(1, 5):
		var at := middle + Vector3.RIGHT.rotated(Vector3.UP, i * PI / 2)
		_place(apps[i], room._ground(at + Vector3.UP, 4))
	await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.stalker.held == 0 and a.player.motor.pos.distance_to(middle) < Snare.INNER), "all inside the ring")
	apps[4].driver.bits = Config.B_SPELL_A
	await _until(func() -> bool: return room.spells.warms(middle), "Hearth inside the ring")
	apps[4].driver.stop()
	await _until(func() -> bool: return room.caller.ring.is_empty() and apps.all(func(a: App) -> bool: return a.stalker.held == -1), "thaw from inside", Caller.THAW + 2 * HZ)
	for a in apps:
		a.driver.stick = Vector2.UP
	await _until(func() -> bool: return room.seats.all(func(s: Room.Seat) -> bool: return s.motor.pos.distance_to(middle) > Snare.INNER + 1.0), "five free to walk out")
	for a in apps:
		a.driver.stop()
