extends "chaos.gd"
## node tests/integration/chaos.mjs --wrong-order 77
## Real clients and sockets. Send competing actions before either client can see the result.


func _evening() -> String:
	for story in ["borrowed_light", "silent_relay"]:
		var second: bool = story == "borrowed_light"
		await _begin(story)
		for stage: Dictionary in room.case.data.stages:
			phase = story + "/" + stage.id
			await _stage(stage.id)
			if stage.id == "accuse":
				await _race_board(second)
				await _lost_votes(second)
			await _finish_stage(stage.id, second)
		await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.screens.current == "ending"), "all five endings")
		if room._last_page.outcome != "solved":
			_fail("wrong outcome")
		await _replay()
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
