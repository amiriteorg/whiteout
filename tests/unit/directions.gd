extends SceneTree
## Orm has something useful to say on every leg, in both languages.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/directions.gd

var checks := 0
var failures := 0
var room: Room
var one: Room.Seat
var two: Room.Seat
var messages := {}


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	failures += int(not ok)
	print("  ok   " if ok else " FAIL  ", what)


func _last(seat: Room.Seat, kind := "obj") -> Dictionary:
	return messages.get(seat.id, {}).get(kind, {})


func _run() -> void:
	room = Room.new()
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	one = room.join("Al", "", 0).seat
	two = room.join("Bo", "", 1, "da").seat
	room.send.connect(func(s: Room.Seat, raw: String) -> void:
		var message := Protocol.parse_server(raw)
		messages.get_or_add(s.id, {})[message.t] = message)
	for i in 4:
		await physics_frame
	for story in CaseEngine.STORIES:
		room.case_path = room.case_path.get_base_dir().path_join(story + ".json")
		room._restart()
		for i in 3:
			await physics_frame
		_stages()
		room._restart()
		room.case.regroup([one.id, two.id])
		if story == "silent_relay":
			_cabin()
		else:
			_bridge()
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)


func _stages() -> void:
	var c := room.case
	for index in c.data.stages.size():
		c.stage = index
		var stage := c.stage_id()
		var words: Dictionary = c.data.guide.stages.get(stage, {})
		var nudge: String = words.get("nudge", {}).get("text", "")
		check(room.world.landmarks.has(c.objective().marker), stage + " points to a real place")
		check(not nudge.is_empty() and words.get("help", []).size() == 3, stage + " has three replies and a timed hint")
		var ahead := []
		for which: String in ["text", "bring"]:
			if c.data.stages[index].get("ahead", {}).has(which):
				ahead.append({"text": c.data.stages[index].ahead[which]})
		for goal: Dictionary in [{"text": c.data.stages[index].objective}, {"text": c.data.stages[index].get("alone", c.data.stages[index].objective)}] + c.data.stages[index].get("via", []) + ahead:
			var danish := str(room.company.said_in("da", goal.text))
			check(maxi(goal.text.length(), danish.length()) <= 82 and danish != goal.text, stage + " is said in a line or two: " + goal.text)
		if nudge.is_empty():
			continue
		var at := room.guide._post(words)
		var dry := not WorldBuilder.wet(room.world, at)
		for j in 12:
			var side := TAU * j / 12
			var approach := room._ground(at + Vector3(sin(side) * 2.5, 1.8, cos(side) * 2.5), 4.0)
			dry = dry and not WorldBuilder.wet(room.world, approach)
		check(at != Vector3.INF and dry, stage + " has dry ground to talk to Orm")
		messages.clear()
		room.guide.step()
		room.tick += Wayfarer.STUCK - 1
		room.guide.step()
		check(_last(one, "hint").is_empty(), stage + " gives the party time")
		room.tick += 1
		room.guide.step()
		check(_last(one, "hint").get("text") == nudge and _last(two, "hint").get("text") == room.company.said_in("da", nudge) and _last(two, "hint").get("text") != nudge, stage + " hears Orm in both languages")
		messages.clear()
		room.tick += Wayfarer.STUCK
		room.guide.step()
		check(_last(one, "hint").is_empty(), stage + " has no repeated nag")


## The place a player's own mark is on: a thing to find, or nothing but the landmark.
func _seen(seat: Room.Seat) -> String:
	return _last(seat).get("sought", "?")


func _cabin() -> void:
	var c := room.case
	check(c.objective(one.id).get("sought", "?") == "body", "the first mark is on Aksel himself")
	c.examine(one.id, "body")
	check(_seen(one) == "clue_satchel" and _last(one).text.contains("tag") and _seen(two) == "clue_cabin", "one takes the tag beside him, the other goes to the cabin")
	c.examine(one.id, "clue_satchel")
	check(_last(two).marker == "cabin" and _seen(two) == "clue_cabin" and _last(two).text.contains("dagbog") and not _last(two).text.contains("tørklæde"), "the first search starts back at the cabin, at the journal")
	check(_last(one).marker == "woods" and _seen(one) == "clue_woods" and _last(one).text.contains("scarf") and not _last(one).text.contains("journal"), "while the other looks for the scarf")
	room.guide.step()
	room.tick += Wayfarer.STUCK - 1
	c.examine(one.id, "clue_kindling")
	room.guide.step()
	room.tick += 1
	room.guide.step()
	check(_last(one, "hint").get("text") == c.data.guide.stages.his_last_day.nudge.text, "optional reading cannot postpone help with the search")
	c.examine(one.id, "clue_cabin")
	check(_last(one).marker == "woods" and _last(two).marker == "woods", "nobody is sent for a journal that has been read")
	check(_seen(one) == "clue_woods" and _seen(two) == "clue_woods", "and each of them is shown the very place")
	check(_last(one).text.contains("scarf") and not _last(one).text.contains("journal") and not _last(two).text.contains("dagbog"), "and told only that one thing")
	messages.clear()
	room.baseline(one)
	room.baseline(two)
	check(_last(one).get("marker") == "woods" and _last(two).get("marker") == "woods", "both directions survive a reconnect")
	c.share(one.id, "e01")
	check(_last(two).marker == "woods", "a shared journal points both to the birches")
	c.examine(two.id, "clue_woods")
	check(_last(one).marker == "relay", "both numbers lead to the relay")
	c.console("console_a", 4)
	c.console("console_b", 6)
	check(_seen(two) == "clue_relay_a" and _seen(one) == "clue_relay_b" and _last(one).text.contains("radio drawer"), "whoever has found least chooses first: one reads the manifest while the other is at the drawer")
	c.examine(one.id, "clue_relay_a")
	check(_last(one).marker == "relay", "one record alone still needs the other")
	check(_seen(one) == "clue_relay_b" and _seen(two) == "clue_relay_b", "both are shown the record that is missing")
	c.examine(one.id, "clue_relay_b", "force")
	check(_last(one).marker == "" and _last(one).text.contains("rucksack"), "both private records call for sharing")
	check(_seen(one) == "", "and nothing is left to be shown")
	c.share(one.id, "e02")
	check(_last(one).marker == "" and _last(two).marker == "relay", "only one holder has both records")
	c.share(one.id, "e03")
	check(_last(one).marker == "archive" and _last(two).marker == "archive", "the archive marker returns for both")


func _bridge() -> void:
	var c := room.case
	c.examine(one.id, "clue_bag")
	check(_last(one).marker == "bridge", "the first stop is still the bridge")
	check(_seen(one) == "clue_flags", "the flags themselves are shown, they hang 29 m from the bridge")
	room.guide.step()
	room.tick += Wayfarer.STUCK
	room.guide.step()
	check(_last(one, "hint").get("text") == c.data.guide.stages.flags.nudge.text, "the first reminder reaches the flag reader")
	messages.clear()
	c.examine(one.id, "clue_flags")
	c.examine(two.id, "clue_woods")
	c.share(two.id, "b02")
	check(_last(one).get("marker") == "hamlet" and _last(two).get("marker") == "bridge", "sharing the key moves only the flag reader on to the store")
	c.examine(one.id, "clue_storage", "8382")
	check(_last(one).marker == "" and _last(one).text.contains("rucksack"), "once the book is open the holder should share it, not search the store again")
	check(_last(two).marker == "bridge" and not _last(two).text.contains("rygsæk"), "another player's paper does not move my marker")
	room.baseline(one)
	check(_last(one).marker == "" and _last(one).text.contains("rucksack"), "the private sharing prompt survives a reconnect")
	room.guide.step()
	room.tick += Wayfarer.STUCK
	room.guide.step()
	check(_last(one, "hint").get("text") == c.data.guide.share.text, "after a first hint, real progress earns a fresh private reminder")
	c.share(one.id, "b03")
	check(_last(two).marker == "archive", "the ridge radio comes before the pass")
	c.examine(two.id, "clue_ridge")
	check(_last(two).marker == "pass" and _last(one).marker == "archive", "only the holder of the strip goes on to the pass")
	c.examine(two.id, "clue_pass", "594")
	check(_last(two).marker == "" and _last(two).text.contains("rygsæk"), "the letter holder has a Danish sharing prompt")
	c.console("console_a", 1)
	check(_last(two).marker == "" and _last(two).text.contains("rygsæk"), "a public update keeps the holder's private prompt")
	c.share(two.id, "b05")
	c.console("console_a", 7)
	c.console("console_b", 2)
	c.examine(two.id, "clue_relay_b")
	c.share(two.id, "b06")
	check(_last(one).marker == "relay" and _last(two).marker == "woods", "one asks the keeper, the other the guide")
	c.ask(two.id, "mira", "knock")
	check(_last(one).marker == "woods" and _last(two).marker == "woods", "the guide has the other half of the knock")
	c.ask(one.id, "ivar", "windows")
	c.share(one.id, "b12")
	check(_last(two).marker == "refuge" and _last(one).marker == "relay", "the pulley is next for the reader with both accounts")
