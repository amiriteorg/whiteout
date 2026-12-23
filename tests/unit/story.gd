extends SceneTree
## The start, changes of chapter, private memories and last page of a night.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/story.gd

var checks := 0
var failures := 0
var room: Room
var one: Room.Seat
var two: Room.Seat
var inbox := {}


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
	_camera()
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


class View extends Node:
	var rig := CameraRig.new()
	var fx := Fx.new()
	var flames := Node3D.new()
	var world: WorldBuilder.World
	var _server_tick := 0
	var screens := self
	var sky := self
	var sound := Sound.new()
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
	for node: Node in [view.rig, view.fx, view.flames, view.sound, opening]:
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
	view.free()
