extends SceneTree
## Orm on the host: he waits near what comes next, is never seen to come or go, helps in three steps, and never says who did it.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/guide.gd

var failures := 0
var checks := 0
var room: Room
var one: Room.Seat
var said: Array[Dictionary] = []


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	one = room.join("One", "", 0).seat
	room.send.connect(_on_send)
	await _ticks(5)
	for h in room.hostiles:
		h.queue_free()
	room.hostiles.clear()
	var orm := room.guide
	var data: Dictionary = room.case.data
	var stages: Dictionary = data.guide.stages

	# Everything he can say, against the truth of the case.
	var lines: Array[String] = [data.guide.again.text]
	for id: String in stages:
		lines.append(stages[id].text)
		for h: Dictionary in stages[id].help:
			lines.append(h.text)
	for t: Dictionary in data.guide.tales:
		lines.append(t.text)
	var named := lines.filter(func(l: String) -> bool:
		for who: String in data.suspects:
			if l.containsn(who):
				return true
		return false)
	check(named.is_empty(), "none of his %d lines names a suspect %s" % [lines.size(), named])
	var numbers := ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
	var plain: String = stages.relay.help[-1].text.to_lower()
	check(plain.contains("channel " + numbers[int(data.puzzle.channel)]) and plain.contains("bearing " + numbers[int(data.puzzle.bearing)]), "his plainest answer about the dials is the right one")

	# Somewhere to stand for every stage, on solid ground and off the others' toes.
	var posts := {}
	for id: String in stages:
		var at := orm._post(stages[id])
		posts[id] = at
		var meant := Vector2(stages[id].at[0], stages[id].at[1])
		check(at != Vector3.INF and Vector2(at.x, at.z).distance_to(meant) < 7.0, "he has a place for %s (%s)" % [id, at.snapped(Vector3.ONE * 0.1)])
		for key: String in room.world.spots:
			var s: Array = room.world.spots[key]
			if at.distance_to(Vector3(s[0], s[1], s[2])) < 2.4:
				check(false, "he stands on top of %s in %s" % [key, id])

	# He doesn't appear in front of anybody.
	var post: Vector3 = posts.find_aksel
	_stand(post + Vector3(0, 0, 20))
	orm.step()  # he learns where the case has got to
	orm.here = false
	orm._arrives = 0
	one.yaw = 0.0  # looking along -z, at the place
	for k in 60:
		one.yaw = 0.0
		orm.step()
	check(orm._watched(post) and not orm.here, "he doesn't turn up while the place is being looked at")
	one.yaw = PI
	orm.step()
	check(orm.here and orm.pos.distance_to(post) < 0.1, "he does behind one's back")
	check(orm.row(one)[0] == "npc_orm", "and his whereabouts are sent")
	check(_ask("talk", "") == "range", "one has to walk up to him")

	_stand(room._ground(post + Vector3(1.6, 1.0, 0)))
	check(_ask("talk", "") == "", "then he talks")
	check(said[-1].text == stages.find_aksel.text and said[-1].name == data.guide.name.title, "about what lies ahead")
	check(_topic("help") == data.guide.asks[0].label, "and can be asked for help")
	for k in 4:
		_ask("ask", "help")
		check(said[-1].text == stages.find_aksel.help[mini(k, 2)].text, "help %d says more than the one before" % (k + 1))
	check(_topic("help") == data.guide.asks[2].label, "the question gets shorter in the temper")
	check(_topic("still") != "" and _topic("tone") == "", "he tells what the Still Ones are, not yet why they come")
	check(_topic("serpent") == "", "nor what sleeps where nobody has been")
	check(_ask("ask", "serpent") == "unknown" and _ask("ask", "tone") == "unknown", "asking for it anyway doesn't help")
	_ask("talk", "")
	check(said[-1].text == data.guide.again.text, "he doesn't say the same piece twice")
	room.opened["sanctuary"] = true
	room.case._mark("relay_on")
	_ask("talk", "")
	check(_topic("serpent") != "" and _topic("tone") != "" and _topic("still") == "", "what happens in the valley changes what he can be asked")

	# He goes when nobody would notice, and not before.
	orm.step()
	check(orm.here, "he stays while somebody stands by him")
	_stand(post + Vector3(0, 0, 20))
	one.yaw = 0.0
	var stayed := true
	for k in 100:
		one.yaw = 0.0
		orm.step()
		stayed = stayed and orm.here
	check(stayed, "and while he is being watched")
	one.yaw = PI
	orm.step()
	check(not orm.here and orm.row(one).is_empty(), "turn around and he is gone")
	check(_ask("talk", "") == "range", "and can't be spoken to")
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures > 0 else 0)


func _ask(action: String, arg: String) -> String:
	return room._act(one, "npc_orm", action, arg)


func _topic(id: String) -> String:
	for t: Array in said[-1].topics:
		if t[0] == id:
			return t[1]
	return ""


func _stand(at: Vector3) -> void:
	var ground := room._ground(at + Vector3.UP * 8.0)
	one.motor.pos = (at if ground == Vector3.INF else ground) + Vector3.UP * 0.03
	one.motor.vel = Vector3.ZERO
	one.motor.grounded = true
	one.queue.clear()


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame


func _on_send(_seat: Room.Seat, text: String) -> void:
	var m: Dictionary = JSON.parse_string(text)
	if m.t == "dlg":
		said.append(m)
