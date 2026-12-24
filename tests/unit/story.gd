extends SceneTree
## The start, changes of chapter, private memories and last page of a night.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/story.gd

var checks := 0
var failures := 0
var room: Room
var one: Room.Seat
var two: Room.Seat
var inbox := {}
var voices := {}


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	failures += int(not ok)
	print("  ok   " if ok else " FAIL  ", what)


func _messages(s: Room.Seat, kind: String) -> Array:
	return inbox.get(s.id, []).filter(func(m: Dictionary) -> bool: return m.t == kind)


func _run() -> void:
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	room.send.connect(func(s: Room.Seat, raw: String) -> void: inbox.get_or_add(s.id, []).append(Protocol.parse_server(raw)))
	room.company.lobby = true
	one = room.join("Al", "", 0).seat
	two = room.join("Bo", "", 1, "da").seat
	for i in 4:
		await physics_frame
	_opening()
	_memories()
	_chapters()
	_camera()
	_voices()
	_last_page()
	await _borrowed_light()
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _opening() -> void:
	check(_messages(one, "opening").is_empty(), "the lodge waits until the party sets out")
	room._act(two, "self", "ready", "1")
	room._act(one, "self", "begin", "")
	check(_messages(one, "opening").size() == 1 and _messages(two, "opening").size() == 1, "one opening per person")
	var intro: Dictionary = _messages(one, "opening").front()
	check(intro.lines == room.case.data.opening and intro.lines.size() == 4 and intro.size() == 5, "only the four opening lines, speaker and deadline")
	check(_messages(two, "opening")[0].lines[0].text.begins_with("Aksel havde"), "Orm speaks Danish to the second viewer")
	room.commands(one, [[1, Vector2.UP, 0, 0, Config.B_FIRE]], room.tick)
	check(one.last_seq == 1 and one.queue.is_empty() and room._act(one, "body", "examine", "") == "too_early", "no moves, shots or searches during the opening")
	room._hurt(one, 10, Vector3.ZERO, Vector3.UP * 5)
	room._hurt(two, 10)
	check(one.hp == one.full() and two.hp == two.full() and one.motor.vel == Vector3.ZERO, "neither viewer can be hurt or thrown")
	check(room._act(one, "self", "skip", "") == "", "a tap skips one opening")
	room._hurt(one, 10)
	room._hurt(two, 10)
	check(one.hp == one.full() - 10 and two.hp == two.full(), "only the one who skipped is playing")
	room.drop(two)
	var resumed := room.join("Bo", two.token, 1, "da")
	room.baseline(two)
	check(resumed.resumed and _messages(two, "opening").size() == 1, "no second opening on reconnect")
	room._hurt(two, 10)
	check(two.hp == two.full() - 10, "rejoining ends protection")

	room._act(one, "self", "begin", "")
	check(_messages(one, "opening").size() == 1 and one.watching_until == 0, "another begin does not restore protection")
	check(room._act(one, "self", "skip", "") != "", "a second skip has no effect")
	one.watching_until = room.tick + 1
	room.tick += 1
	room._hurt(one, 10)
	check(one.hp == one.full() - 20, "even a silent client is vulnerable at the deadline")


class Heard extends Sound:
	var clips := []

	func _ready() -> void:
		pass

	func play(clip: String, _at: Vector3, _volume := 0.0, _pitch := 1.0) -> void:
		ui(clip)

	func ui(clip: String, _volume := 0.0, _pitch := 1.0) -> void:
		if ResourceLoader.exists("res://assets/audio/" + clip + ".wav"):
			clips.append(clip)


class View extends Node:
	var rig := CameraRig.new()
	var fx := Fx.new()
	var flames := Node3D.new()
	var world: WorldBuilder.World
	var _server_tick := 0
	var screens := self
	var sky := self
	var sound := Heard.new()
	var hud := Hud.new()
	var player := self
	var view_position := Vector3.ZERO
	var history := []
	var mood := ""

	func overheard(_name: String, line: String) -> void:
		history.append(line)

	func change(to: String, _instant: bool) -> void:
		mood = to


func _camera() -> void:
	var view := View.new()
	root.add_child(view)
	view.world = room.world
	var opening := Opening.new()
	for node: Node in [view.rig, view.fx, view.flames, view.sound, view.hud, opening]:
		view.add_child(node)
	var intro: Dictionary = _messages(one, "opening").front()
	var endings := []
	opening.finished.connect(func() -> void: endings.append(true))
	for event: InputEvent in [InputEventKey.new(), InputEventScreenTouch.new(), InputEventMouseButton.new(), InputEventJoypadButton.new()]:
		opening.begin(intro)
		var before := endings.size()
		opening._input(event)
		check(opening.visible, "a release cannot skip the opening")
		event.pressed = true
		opening._input(event)
		opening._input(event)
		check(not opening.visible and endings.size() == before + 1, "%s skips once" % event.get_class())
	view.rig.steady = true
	opening.begin(intro)
	opening.frame(2, view)
	var first := view.rig.camera.global_transform
	opening.frame(3, view)
	check(first == view.rig.camera.global_transform and view.mood == "dusk" and opening._flare.visible, "Less Motion holds a still shot as the flare rises at dusk")
	for i in 3:
		opening.frame(8, view)
	check(view.history.size() == 4 and view.history[3] == intro.lines[3].text, "all four captions are kept")
	var shoulder := Transform3D(Basis.IDENTITY, Vector3(4, 5, 6))
	view.rig.camera.global_transform = shoulder
	opening.frame(2.9, view)
	check(view.rig.camera.global_transform.is_equal_approx(shoulder), "the final view is the player's own camera")
	opening.frame(0.2, view)
	check(not opening.visible and endings.size() == 5 and opening.elapsed >= 25 and opening.elapsed <= 40, "the story finishes once in 25 to 40 seconds")
	opening.chapters.assign(_messages(one, "chapter"))
	view.hud.hide()
	opening.tell_chapter(view)
	check(opening.chapters.size() == 8, "wait for the player to put the page down")
	view.hud.show()
	for chapter: Dictionary in _messages(one, "chapter"):
		view.hud._caption_left = 0.0
		opening.tell_chapter(view)
		check(view.hud._banner == chapter.title and view.hud._caption == chapter.text, "a title and line for " + chapter.id)
	check(view.fx._rings.size() == 2 and view.fx._beacons.size() == 1, "the relay and last call have light as well as words")
	check(view.sound.clips == ["shot_burst", "ice_creak", "bell", "wake", "echo", "ice_creak"], "the flare, lake, lodge, relay, tape and verdict each have a sound")
	view.free()


func _chapters() -> void:
	var c := room.case
	check(_messages(one, "chapter").is_empty(), "the opening and baseline contain no later chapters")
	_greet("arrival")
	c.examine(one.id, "body")
	_greet("body")
	c.examine(one.id, "clue_cabin")
	c.examine(two.id, "clue_woods")
	c.console("console_a", 4)
	c.console("console_b", 6)
	_greet("relay")
	check(room.residents.size() == 4 and room.residents.all(func(r: Resident) -> bool: return r.act == Resident.Act.STARE and r.goal == room.world.landmarks.relay), "all four turn to the relay")
	c.examine(one.id, "clue_relay_a")
	c.share(one.id, "e02")
	c.examine(two.id, "clue_ridge")
	c.share(two.id, "e09")
	c.examine(one.id, "clue_archive_b", "force")
	check(c.stage_id() == "observatory" and _messages(two, "chapter").size() == 4, "finding the recording alone doesn't announce it")
	check(not str(inbox[two.id]).contains(c.data.facts.e10.text) and not str(inbox[two.id]).contains(room.company.said_in("da", c.data.facts.e10.text)), "the other player has not heard the recording")
	for npc: String in c.data.npcs:
		c.talk(two.id, npc)
		check(_messages(two, "dlg").back().text == room.company.said_in("da", voices[npc].relay), npc + " does not mention a tape held by somebody else")
	_greet("recording")
	c.share(one.id, "e10")
	for npc: String in c.data.npcs:
		c.talk(two.id, npc)
		check(_messages(two, "dlg").back().text == room.company.said_in("da", voices[npc].recording), npc + " reacts to the shared tape in Danish")
	check(_messages(two, "chapter").back().title == "Det sidste opkald", "the shared tape brings the next chapter in Danish")
	c.propose(one.id, "mira", "diversion", ["e01", "e02", "e09", "e10"])
	check(_messages(one, "chapter").size() == 5, "a proposal alone reveals nothing")
	c.vote(two.id, true)
	_greet("verdict")
	check(room.residents.all(func(r: Resident) -> bool: return r.goal == room.world.landmarks.lake), "at the verdict everybody looks towards the ice")
	c.winch()
	c.tick_hold(CaseEngine.HOLD_SECONDS)
	room.baseline(one)
	var seen := _messages(one, "chapter").map(func(m: Dictionary) -> String: return m.id)
	check(seen == ["his_last_day", "relay", "station_records", "observatory", "accuse", "pass", "hold", "leave"], "every chapter once, no replay on reconnect")


func _greet(moment: String) -> void:
	for npc: String in room.case.data.npcs:
		room.case.talk(one.id, npc)
		var line: String = _messages(one, "dlg").back().text
		var earlier: Dictionary = voices.get_or_add(npc, {})
		check(line != "" and line not in earlier.values(), npc + " has new words at " + moment)
		earlier[moment] = line


## Nobody makes a speech, in either story or language. Only what gives a clue away may be a little longer.
func _brevity() -> void:
	for id: String in ["silent_relay", "borrowed_light"]:
		var base := ProjectSettings.globalize_path("res://").path_join("../server_content/cases/")
		var story: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(base + id + ".json"))
		var danish: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(base + id + ".da.json"))
		var long: Array[String] = []
		for npc: String in story.npcs:
			for line: Dictionary in story.npcs[npc].greeting + story.npcs[npc].topics:
				for text: String in [line.text, danish[line.text]]:
					if text.split(" ").size() > (24 if line.has("gives") else 18):
						long.append(text)
		check(long.is_empty(), "short answers in %s %s" % [id, long])


func _voices() -> void:
	var c := room.case
	c.talk(one.id, "mira")
	var topics: Array = _messages(one, "dlg").back().topics
	check(not topics.any(func(t: Array) -> bool: return t[0] == "alibi") and c.ask(one.id, "mira", "alibi") != "", "Mira cannot repeat her alibi after confessing")
	for npc: String in c.data.npcs:
		c.talk(one.id, npc)
		var offered: Array = _messages(one, "dlg").back().topics
		check(not offered.is_empty() and offered.size() <= CaseEngine.CHOICES, "%s offers a few questions (%d)" % [npc, offered.size()])
		for t: Array in offered:
			check(c.ask(one.id, npc, t[0]) == "" and _messages(one, "dlg").back().text != "", npc + " answers about " + t[0])
		var left: Array = _messages(one, "dlg").back().topics
		for t: Array in offered:
			var again: bool = c.data.npcs[npc].topics.any(func(d: Dictionary) -> bool: return d.id == t[0] and (d.has("gives") or d.has("sets")))
			check(again or not left.any(func(l: Array) -> bool: return l[0] == t[0]), "%s isn't asked about %s twice" % [npc, t[0]])
	_brevity()
	one.motor.pos = room.first.stones[0].pos
	check(room._act(one, "stone_0", "strike", "") == "" and room.first.state == First.UP, "the party wakes the First")
	for r in room.residents:
		one.motor.pos = r.pos
		var npc := r.key.trim_prefix("npc_")
		check(room._act(one, r.key, "talk", "") == "" and _messages(one, "dlg").back().text not in voices[npc].values(), npc + " sees it get up")
	var other := CaseEngine.from_file(room.case_path)
	var answers := []
	other.private.connect(func(_id: int, kind: String, fields: Dictionary) -> void:
		if kind == "dlg":
			answers.append(fields.text))
	other._mark("unsolved")
	for npc: String in c.data.npcs:
		other.talk(0, npc)
		check(answers.back() not in voices[npc].values() and not answers.back().contains("Mira"), npc + " gives nothing away after a failed accusation")


func _memories() -> void:
	var c := room.case
	var layout: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(WorldBuilder.LAYOUT))
	var notes := 0
	var start := one.motor.pos
	for id: String in c.data.facts:
		var note: Dictionary = c.data.facts[id]
		if note.category != "memory":
			continue
		notes += 1
		check(c.traces.has(note.spot) and note.spot in c.open_spots(), id + " is there from the start")
		var at := room._spot(note.spot)
		var near := INF
		for road: Array in layout.routes.values():
			for i in range(1, road.size()):
				var a := Vector2(road[i - 1][0], road[i - 1][2])
				var b := Vector2(road[i][0], road[i][2])
				var p := Vector2(at.x, at.z)
				near = minf(near, p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b)))
		check(near > 10.0, "%s is %.1f metres off the road" % [id, near])
		check(not note.has("group") and not note.has("gives") and room._act(one, note.spot, "examine", "") == "range", id + " is optional and cannot be read from afar")
		one.motor.pos = at
		check(room._act(one, note.spot, "examine", "") == "" and _messages(one, "fact").back().text == note.text, id + " can be read on the spot")
		room.baseline(two)
		check(not str(inbox[two.id]).contains(room.company.said_in("da", note.text)) and not str(c.objective()).contains(note.title), id + " stays private on reconnect")
		c.share(one.id, id)
		check(_messages(two, "fact").back().text == room.company.said_in("da", note.text), id + " can be shared in Danish")
		one.motor.pos = start
	check(notes == 4 and c.tokens.is_empty() and c.stage_id() == "find_aksel", "all four memories leave the investigation untouched")


func _last_page() -> void:
	one.motor.pos = two.motor.pos
	room._hurt(one, 1000)
	check(room._act(two, str(one.id), "revive", "") == "", "a friend reaches the fallen traveller")
	room.tick = two.revive_at
	room._step_revive(two)
	room._tell_events()
	room._finish()
	var end: Dictionary = _messages(one, "end").back()
	check(end.chain == room.case.data.chain and Screens.night(end.night) == "Bo pulled Al out of the snow. You took the pass. You kept all four things Aksel left behind.", "the rescue, pass and complete collection belong to this party")
	check(Screens.night(_messages(two, "end").back().night).begins_with("Bo trak Al op af sneen."), "the same rescue in Danish")
	room.caller._build(two, Vector3.ZERO)
	room.caller.ring.hits = Caller.ICE
	room.caller.struck(room.caller.ring.body, Caller.ICE)
	room._tell_events()
	for way: String in ["sleep", "listen", "broken"]:
		room.first._end(way, one.id if way == "listen" else -1)
		room.first._last_page()
		end = _messages(one, "end").back()
		var account := Screens.night(end.night)
		check(account.begins_with("Bo came back out of the ice.") and account.contains({"sleep": "let the First sleep", "listen": "Al stayed to listen", "broken": "broke the First"}[way]), "the rescue from the ice and the choice to " + way)
	room._restart()
	var c := room.case
	check(c.last_return.is_empty() and c.facts.is_empty(), "a new night carries no rescue or memories across")
	for id: String in ["m01", "m02", "m03"]:
		c.examine(one.id, c.data.facts[id].spot)
	check(Screens.night(c.night({"outcome": "unsolved"})).ends_with("One of Aksel’s things still lies in the snow."), "one overlooked keepsake")
	room.seven.lose("snow", one)
	room._tell_events()
	check(Screens.night(c.night({"outcome": "unsolved"})).begins_with("It cost a flame to bring Al back."), "the cost of returning alone")
	room._restart()
	for i in Seven.ALL:
		room.seven.lose("snow", two)
	end = _messages(one, "end").back()
	check(Screens.night(end.night) == "The last flame went out for Bo. All four things Aksel left behind are still in the snow.", "the last name and the number of things never found")
	check(end.chain.is_empty() and not end.has("culprit") and not str(end).contains(room.case.data.facts.m04.title), "no solution or unread keepsake on a lost night")
	check(Screens.night([]) == "", "an older host needs no recap")


func _borrowed_light() -> void:
	room.case_path = room.case_path.get_base_dir().path_join("borrowed_light.json")
	room.company.lobby = true
	room._restart()
	for i in 3:
		await physics_frame
	var c := room.case
	inbox.clear()
	room.baseline(one)
	room.baseline(two)
	room._act(two, "self", "ready", "1")
	room._act(one, "self", "begin", "")
	var intro: Dictionary = _messages(one, "opening").front()
	check(intro.lines == c.data.opening and intro.lines.size() == 4 and _messages(two, "opening")[0].lines[0].text.begins_with("Edda passede"), "the second opening belongs to Edda, also in Danish")
	check(not str(inbox).contains(c.data.resolution.solved) and not str(inbox).contains(c.data.chain[0]) and not str(inbox).contains(c.data.facts.b03.text), "no verdict, motive or private entry before departure")
	room._hurt(two, 40)
	check(two.hp == two.full() and room._act(one, "self", "skip", "") == "" and two.watching_until > room.tick, "each viewer can finish safely")
	room.drop(two)
	room.join("Bo", two.token, 1, "da")
	room.baseline(two)
	check(_messages(two, "opening").size() == 1 and two.watching_until == 0, "return to play without replaying the opening")
	_lamp_camera(intro)
	for stage: Dictionary in c.data.guide.stages.values():
		var at := room.guide._post(stage)
		check(at != Vector3.INF and at.distance_to(Vector3(stage.at[0], at.y, stage.at[1])) < 7 and stage.help.size() == 3, "a place to stand and three hints at " + stage.text)
	for id: String in ["b13", "b14", "b15"]:
		c.examine(one.id, c.data.facts[id].spot)
		check(not str(inbox[two.id]).contains(room.company.said_in("da", c.data.facts[id].text)), id + " stays in one pocket")
	check(c.stage_id() == "crossing" and c.tokens.is_empty(), "the optional notes cost no progress")
	_greet("Edda overdue")
	c.examine(one.id, "clue_bag")
	_greet("bridge")
	c.examine(one.id, "clue_storage", "force")
	c.share(one.id, "b03")
	c.examine(two.id, "clue_pass", "force")
	c.share(two.id, "b05")
	c.console("console_a", 7)
	c.console("console_b", 2)
	_greet("watch")
	c.examine(two.id, "clue_relay_b")
	check(c.stage_id() == "station_records" and not str(inbox[one.id]).contains(c.data.facts.b06.text), "the far bank report waits for its reader to share")
	c.share(two.id, "b06")
	_greet("fall")
	c.ask(one.id, "mira", "knock")
	c.ask(two.id, "ivar", "windows")
	check(_messages(one, "fact").back().id == "b16" and _messages(two, "fact").back().id == "b12", "the two interviewers have different answers")
	c.examine(one.id, "clue_refuge", "326")
	check(c.waiting_cue == "", "the line in one pocket cannot start the crossing")
	c.share(one.id, "b07")
	check(room.residents.all(func(r: Resident) -> bool: return r.goal == room.world.landmarks.refuge), "the pulley sends every pair of eyes towards the lodge")
	one.motor.pos = room.world.landmarks.lake
	two.motor.pos = one.motor.pos
	room._step_case()
	check(c.waiting_cue == "windows" and ["windows"] not in room.events, "the lamp waits for witnesses")
	one.motor.pos = room._spot("board")
	room._step_case()
	room._tell_events()
	var s := Senses.new()
	for r in room.residents:
		var at := r.pos
		s.noise.append(at)
		for i in 70:
			r.think(s)
		check(r.act == Resident.Act.STARE and r.goal == one.motor.pos and r.pos == at and r.speed == 0, "even a shot cannot move " + r.key + " from the window")
	for i in 5:
		room._step_case()
	room._tell_events()
	room.baseline(two)
	for who in [one, two]:
		var seen_cue := 0
		for message: Dictionary in _messages(who, "ev"):
			seen_cue += message.e.count(["windows"])
		check(seen_cue == 1 and c.waiting_cue == "", "one empty cue per viewer, including after a new baseline")
	for echo: Dictionary in c.data.echoes.values():
		var seen_actors := []
		for actor: Dictionary in echo.actors:
			check(actor not in seen_actors, "the tracks in each echo are distinct")
			if actor.look == "dog":
				check(actor.has("back"), "the dog doubles back on its own tracks")
			seen_actors.append(actor)
		check(echo.actors.filter(func(a: Dictionary) -> bool: return a.look == "dog").size() <= 1, "one dog can turn around without a second copy")
	c.propose(one.id, "runa", "exchange", ["b03", "b05", "b06", "b07"])
	c.vote(two.id, true)
	check(c.outcome == "solved" and c.ask(one.id, "runa", "red") == "unknown", "the old account stops at the verdict")
	_greet("Edda verdict")
	for npc: String in c.data.npcs:
		c.talk(one.id, npc, true)
		check(_messages(one, "dlg").back().text not in voices[npc].values(), npc + " reacts to the First")
	var seen := _messages(one, "chapter").map(func(m: Dictionary) -> String: return m.id)
	check(seen == ["flags", "windows", "relay", "station_records", "laundry", "accuse", "pass"], "the whole investigation reaches the party in order")
	for how: String in ["sleep", "listen", "broken"]:
		room.first._end(how, two.id if how == "listen" else -1)
		room.first._last_page()
		var end: Dictionary = _messages(one, "end").back()
		check(end.chain == c.data.chain and end.after == c.data.endings[how].solved and Screens.night(end.night).ends_with("You found all three of Edda’s notes."), "the second case has its own " + how + " page")
		check(end.who == ("Bo" if how == "listen" else ""), "and names only whoever stayed")
		check(_messages(two, "end").back().after == room.company.said_in("da", end.after), "the coda for " + how + " is translated")
	room._restart()
	for i in Seven.ALL:
		room.seven.lose("snow", one)
	var lost: Dictionary = _messages(one, "end").back()
	check(lost.chain.is_empty() and not lost.has("culprit") and Screens.night(lost.night).ends_with("You passed all three of Edda’s notes by."), "losing all seven preserves the second mystery")


func _lamp_camera(intro: Dictionary) -> void:
	var view := View.new()
	root.add_child(view)
	view.world = room.world
	var opening := Opening.new()
	for node: Node in [view.rig, view.fx, view.flames, view.sound, view.hud, opening]:
		view.add_child(node)
	view.rig.steady = true
	opening.begin(intro)
	opening.frame(3, view)
	var first := view.rig.camera.global_transform
	opening.frame(2, view)
	check(view.rig.camera.global_transform == first and opening._flare == null and first.origin.distance_to(room.world.landmarks.bridge) < 35, "a still view over the bridge, with no flare")
	opening.frame(8, view)
	check(view.rig.camera.position.distance_to(room.world.landmarks.hamlet) < 45, "then the hamlet")
	opening.frame(6, view)
	var lamp := opening._lamp.position
	opening.frame(2, view)
	check(opening._lamp.position.y == lamp.y and opening._lamp.position.distance_to(lamp) > 1, "a light passes the windows without bobbing")
	opening.frame(5, view)
	check(not opening._lamp.visible and view.history.size() == 4, "the lamp is gone by the last shot")
	opening.frame(6, view)
	check(not opening.visible and opening._lamp == null, "the thirty-two second opening clears its light")
	view.sound.clips.clear()
	view.view_position = Vector3.RIGHT * 45.0
	opening.windows(view)
	opening.step_windows(0.5, view)
	check(opening._lamp == null, "a distant player sees no lamp")
	view.view_position = Vector3.ZERO
	view.hud.hide()
	opening.windows(view)
	opening.step_windows(0.5, view)
	check(opening._lamp == null, "the scene waits for the page to close")
	view.hud.show()
	var shoulder := view.rig.camera.global_transform
	var panes := []
	for i in 71:
		opening.step_windows(0.1, view)
		if opening._pane.visible and opening._pane.position not in panes:
			panes.append(opening._pane.position)
	check(opening._cord.size() == 6 and opening._cord.back().global_position.y < opening._lamp.global_position.y, "a loose end follows the iron cage")
	check(panes == Opening.PANES and not opening.visible and shoulder == view.rig.camera.global_transform, "six panes in order without taking over")
	check(view.sound.clips == ["ice_creak", "hit_stone", "hit_stone", "hit_stone"], "one creak, three rattles at the table")
	opening.step_windows(0.2, view)
	check(opening._lamp == null and opening._pane == null, "the last pane is dark after seven seconds")
	opening.windows(view)
	opening.step_windows(0.5, view)
	opening.cancel()
	check(opening._lamp == null and opening._crossing < 0, "a fresh welcome clears a crossing in progress")
	view.free()
