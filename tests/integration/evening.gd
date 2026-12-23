extends SceneTree
## What a guest sees when things go wrong around them. A real client against a real room, over loopback:
##   tools/godot.sh --headless --path game -s ../tests/integration/evening.gd -- --touch --out=/tmp

const PORT := 23917
const CODE := "TESTROOM"

var client: Node
var host: Node
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _until(test: Callable, ms := 12000) -> bool:
	var end := Time.get_ticks_msec() + ms
	while not test.call() and Time.get_ticks_msec() < end:
		await process_frame
	return test.call()


func _tap(at: Vector2) -> void:
	for down: bool in [true, false]:
		var event := InputEventScreenTouch.new()
		event.position = at
		event.pressed = down
		root.push_input(event, true)


func _open_host() -> void:
	host = (load("res://scripts/server/server_main.gd") as GDScript).new()
	host.options = {"port": str(PORT), "bind": "127.0.0.1", "room": CODE, "case": ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")}
	root.add_child(host)


func _new_client() -> void:
	client = load("res://scripts/core/client_main.gd").new()
	root.add_child(client)


func _run() -> void:
	if not Args.parse().has_all(["touch", "out"]):
		quit(2)
		return
	if FileAccess.file_exists("user://seat.json"):
		DirAccess.remove_absolute("user://seat.json")
	_open_host()
	_new_client()
	_check(client.screens.current == "title", "the game opens on the title")
	client._join("Ada", 1, CODE, "ws://127.0.0.1:%d" % PORT)
	_check(await _until(func() -> bool: return client._started and client.player.ready_to_play), "a guest is in the valley")
	var room: Room = host.room
	for i in range(1, 5):
		room.join("Friend %d" % i, "", i)
	await _until(func() -> bool: return client.hud.mates.size() == 4)
	await _votes(room)
	await _last_page(room)
	await _out_and_in(room)
	await _host_gone()
	client.queue_free()
	await create_timer(0.35).timeout
	print("PASS" if failures == 0 else "FAIL")
	quit(1 if failures else 0)


func _votes(room: Room) -> void:
	var me: int = client.me
	var asks := func() -> bool: return client.screens.current == "vote"
	for id in ["e01", "e02", "e03", "e10"]:
		room.case._grant((me + 1) % 5, id)
		room.case.share((me + 1) % 5, id)
	room.case.tokens["seen:body"] = true
	room.case.tokens["relay_on"] = true
	room.case._advance()
	room.case._advance()
	_check(room.case.stage_id() == "accuse", "the board is open (%s)" % room.case.stage_id())
	await _until(func() -> bool: return false, 300)
	client.screens.close()
	room.case.propose((me + 1) % 5, "ivar", "grudge", ["e01"])
	_check(await _until(asks, 2000), "somebody accuses, and the guest is asked")
	# an answer the host gave a moment earlier lands on top of the question
	client.screens.read("Something else", "A page that was already on its way.")
	client.screens.close()
	_check(await _until(asks, 1500), "the question is still there when that page is closed")
	if client.screens.current == "vote":
		client.screens.close()
	client.screens._answered = ""
	room.case.propose((me + 1) % 5, "ivar", "grudge", ["e01"])
	await _until(asks, 2000)
	for b: Button in client.screens._root.find_children("*", "Button", true, false):
		if b.text == "Disagree":
			b.pressed.emit()
			break
	await _until(func() -> bool: return room.case.proposal.no.has(me), 2000)
	room.case.propose((me + 1) % 5, "ivar", "grudge", ["e01"])
	_check(await _until(asks, 2000), "the same accusation put again asks everybody again")
	client.screens.vote_over()
	room.case.proposal = {}
	# down in the snow while the others vote
	var seat: Room.Seat = room.seats[me]
	room._hurt(seat, 500)
	room.case.propose((me + 1) % 5, "ivar", "grudge", ["e02"])
	await _until(asks, 2000)
	for b: Button in client.screens._root.find_children("*", "Button", true, false):
		if b.text == "Agree":
			b.pressed.emit()
			break
	_check(await _until(func() -> bool: return room.case.proposal.yes.has(me), 2000), "somebody lying in the snow still has a vote")
	client.screens.vote_over()
	room.case.proposal = {}
	seat.downed_until = 0
	seat.hp = 100
	await _until(func() -> bool: return not client.player.downed, 2000)


func _last_page(room: Room) -> void:
	room.case.tokens["solved"] = true
	room.case.tokens["winch"] = true
	room.case.tokens["gate_open"] = true
	room.case.outcome = "solved"
	room.case._advance()
	room._finish()
	_check(await _until(func() -> bool: return client.screens.current == "ending", 3000), "the last page")
	host._close(host._clients[0], 4001, "test")
	await _until(func() -> bool: return client.net.state == NetClient.State.RETRYING)
	await _until(func() -> bool: return client.net.state == NetClient.State.JOINED)
	_check(await _until(func() -> bool: return client.screens.current == "ending", 3000), "whoever drops out on the last page gets it back")
	# Somebody else is quicker with Play again. The page stays until its reader has finished with it.
	var other: Room.Seat = room.seats.filter(func(s: Room.Seat) -> bool: return s != null and s.id != client.me)[0]
	room._act(other, "self", "again", "lobby")
	await _until(func() -> bool: return client._company.get("open", false), 3000)
	await _until(func() -> bool: return false, 300)
	_check(client.screens.current == "ending", "someone else's Play again doesn't take the page away (%s)" % client.screens.current)
	for b: Button in client.screens._root.find_children("*", "Button", true, false):
		if b.text == "Play again":
			b.pressed.emit()
			break
	_check(client.screens.current == "lobby", "and then the reader joins the others in the lobby (%s)" % client.screens.current)
	room.company.lobby = false
	client.screens.close()
	room._restart()
	await _until(func() -> bool: return client.case_state.stage == "find_aksel", 3000)


## Leave is one tap in the menu. Whoever meant to do something else comes straight back with the same code.
func _out_and_in(room: Room) -> void:
	client._leave()
	_check(client.screens.current == "title", "leaving goes to the title")
	await _until(func() -> bool: return false, 400)
	client._join("Ada", 1, CODE, "ws://127.0.0.1:%d" % PORT)
	_check(await _until(func() -> bool: return client._started and client.player.ready_to_play, 4000), "and the place at the table is free to come back to (%s)" % client.screens.current)
	_check(room.seats.any(func(s: Room.Seat) -> bool: return s != null and s.connected and s.name == "Ada" and s.look == 1), "as the same hero")


func _host_gone() -> void:
	host._clients.clear()  # without a word, as when a battery dies. A host that says goodbye is in goodbye.gd
	host.free()
	_check(await _until(func() -> bool: return client.net.state == NetClient.State.RETRYING), "the host is gone")
	await _until(func() -> bool: return false, 300)
	var hud: Hud = client.hud
	_tap(hud.get_global_transform() * hud.corner(0))
	_check(await _until(func() -> bool: return client.screens.current == "menu", 1500), "the menu, and so the way out, still opens on a phone")
	client.queue_free()
	await process_frame
	await process_frame
	_new_client()
	_check(await _until(func() -> bool: return client.screens.current == "title", 8000), "started again with the host gone, the title can still be reached")
