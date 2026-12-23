extends SceneTree
## Every page on the phones and tablets it is read on: what can be pressed is big enough for a finger, clear of the notch and the home bar,
## and never under something else. A page is 600 units high on every phone, so the same button is 44 points on the largest and 37 on the smallest.
## Then the ways in and out of a page with keys and a controller.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/pages.gd

const WINDOWS := [["a large phone", Vector2i(2868, 1320), 440.0, Vector4(62, 0, 62, 21), 44.0], ["a small phone", Vector2i(1334, 750), 375.0, Vector4.ZERO, 37.0],
	["a small tablet", Vector2i(2266, 1488), 744.0, Vector4(0, 24, 0, 20), 44.0], ["a large tablet", Vector2i(2752, 2064), 1032.0, Vector4(0, 24, 0, 20), 44.0]]  # points high, what the notch and the home bar take, and the least a button may measure
var hub := InputHub.new()
var ui := Screens.new()
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _fact(i: int) -> Dictionary:
	return {"id": "f%d" % i, "title": "A long title for evidence number %d" % i, "text": "Forty drums went missing. Somebody signed for all of them.", "category": "signal", "shared": i % 2 == 0, "spot": ""}


func _pages() -> Dictionary:
	var topics := []
	for i in 9:
		topics.append(["t%d" % i, "Where were you on the night of the 14th?", i == 0])
	var talk := {"npc": "runa", "name": "Runa, healer", "text": "The quiet ones. They were here before the railway. They don't move while you look at them, so don't look away. Nobody knows more.", "topics": topics}
	var party := []
	for i in 5:
		party.append({"id": i, "name": "W".repeat(14), "title": "the steady hand", "stats": {"found": 3, "downs": 2, "flown": 1200, "hits": 20, "shots": 40}})
	var people := []
	for i in 5:
		people.append([i, "W".repeat(14), i, 0])
	var pages := {
		"title": func() -> void: ui.title("Margrethe", "", "", 0),
		"lobby": func() -> void: ui.lobby({"seats": 5, "people": people, "lead": 0}, RoomCode.make("192.168.10.13", 332), true),
		"evidence": func() -> void: ui.read("Torn freight tag", "Forty drums went missing. ".repeat(8), "signal", "f1"),
		"conversation": func() -> void: ui.dialogue(talk),
		"what was said": func() -> void: ui._show_history("dialogue"),
		"rucksack": func() -> void: ui.notebook(),
		"console": func() -> void: ui.console("console_a", 4),
		"lock": func() -> void: ui.lock({"spot": "s", "title": "The strongbox", "text": "Four wheels, and a plate worn smooth. Somebody expected us to come looking for it.", "digits": 4, "clock": true, "reply": "wrong", "talent": "Listen to it"}),
		"board": func() -> void: ui.board({"suspects": {"a": "Mira, relay keeper", "b": "Ivar, guide", "c": "Runa, healer", "d": "Soren, storekeeper"}, "motives": {"a": "To hide supplies sold behind the expedition's back", "b": "An old quarrel over the route", "c": "To keep a promise", "d": "Fear of the ice"}}),
		"chest": func() -> void: ui.find({"chest": "c", "offer": ["owl_feather", "stone_eye", "moth_lantern"], "have": []}),
		"vote": func() -> void: ui.vote({"by": 1, "suspect": "Mira, relay keeper", "motive": "To hide supplies", "evidence": ["f0", "f1"], "n": 1}, false, "Lyra"),
		"ending": func() -> void: ui.ending({"title": "The valley sleeps", "text": "It was Mira.", "outcome": "won", "chain": ["One thing led to another."], "party": party}, 0)}
	for page: String in ["Controls", "Graphics", "Audio", "Accessibility", "Help"]:
		pages["settings, " + page.to_lower()] = func() -> void:
			ui.menu("", false, true)
			ui._pane.show_page(page)
	return pages


func _within(c: Control) -> ScrollContainer:
	var p := c.get_parent()
	while p != null and p != ui:
		if p is ScrollContainer:
			return p
		p = p.get_parent()
	return null


func _faults(safe: Rect2, least: float) -> Array[String]:
	var out: Array[String] = []
	var standing: Array[Control] = []
	for c: Control in ui.find_children("*", "Control", true, false):
		if not (c is BaseButton or c is LineEdit) or not c.is_visible_in_tree() or (c is BaseButton and c.disabled):
			continue
		var said := "%s '%s'" % [c.get_class(), c.text if "text" in c else ""]
		var rect := c.get_global_rect()
		if minf(rect.size.x, rect.size.y) < least:
			out.append("%s is %d by %d" % [said, rect.size.x, rect.size.y])
		if _within(c) != null:
			rect = _within(c).get_global_rect()
		else:
			for other in standing:
				if other.get_global_rect().grow(-1).intersects(rect):
					out.append("%s lies on '%s'" % [said, other.text if "text" in other else ""])
			standing.append(c)
		if not safe.grow(1).encloses(rect):
			out.append("%s at %s leaves %s" % [said, rect, safe])
	return out


func _press(event: InputEvent) -> void:
	event.pressed = true
	root.push_input(event, true)


func _key(code: Key) -> InputEventKey:
	var e := InputEventKey.new()
	e.keycode = code
	e.physical_keycode = code
	return e


func _tap_key(code: Key) -> void:
	_press(_key(code))
	root.push_input(_key(code), true)


func _pad(button: JoyButton) -> InputEventJoypadButton:
	var e := InputEventJoypadButton.new()
	e.button_index = button
	return e


func _lift(button: JoyButton) -> void:
	root.push_input(_pad(button), true)


## The same few jobs as on glass, on a controller.
func _controller(actions: Array[StringName]) -> void:
	hub.release_all()
	_check(hub.pad_mode, "words name the controller's buttons once one was pressed")
	hub.mounted = true
	_press(_pad(JOY_BUTTON_B))
	_check(hub.take_buttons() == Config.B_SLIDE, "in the saddle the same button gets off")
	hub.mounted = false
	_lift(JOY_BUTTON_B)
	_check(hub.take_buttons() == 0, "and nothing stays down")
	_press(_pad(JOY_BUTTON_LEFT_SHOULDER))
	_press(_pad(JOY_BUTTON_RIGHT_SHOULDER))
	_check(hub.take_buttons() == Config.B_SPELL_A | Config.B_SPELL_B, "the two spells are at the shoulders")
	hub.release_all()
	hub.at_hand = false
	_press(_pad(JOY_BUTTON_X))
	_check(hub.take_buttons() == Config.B_RELOAD and actions.is_empty(), "with nothing to do here X reloads")
	hub.at_hand = true
	_press(_pad(JOY_BUTTON_X))
	_check(hub.take_buttons() == 0 and actions == [&"interact"], "otherwise it does what the words say")
	hub.aloft = true
	_press(_pad(JOY_BUTTON_A))
	hub.take_buttons()
	hub._process(0.4)
	_check(hub.take_buttons() == Config.B_JUMP | Config.B_WINGS, "jump held in the air opens the wings")
	hub._process(0.4)
	_check(hub.take_buttons() == Config.B_JUMP, "once")
	hub.release_all()
	hub.aloft = false
	_press(_pad(JOY_BUTTON_DPAD_DOWN))
	_lift(JOY_BUTTON_DPAD_DOWN)
	_check(hub.take_buttons() == Config.B_LANTERN, "a tap down lights the lantern")
	_press(_pad(JOY_BUTTON_DPAD_DOWN))
	hub._process(0.6)
	_lift(JOY_BUTTON_DPAD_DOWN)
	_check(hub.take_buttons() == Config.B_ANGEL, "held, one lies down in the snow, and it stays dark")
	_press(_key(KEY_W))
	_check(not hub.pad_mode, "and a key brings the keyboard's words back")
	PadNames.look_at("DualSense Wireless Controller")
	_check(PadNames.word("A") == "Cross" and PadNames.word("LB") == "L1", "Sony's have names of their own")
	PadNames.look_at("Xbox Wireless Controller")
	_check(PadNames.word("A") == "A", "the others have letters")
	hub.release_all()


func _run() -> void:
	Prefs.ephemeral = true
	Prefs.choose("language", "en")
	Prefs.choose("steady", true)
	ui.can_host = true
	ui.catalogue = {"cards": [], "selected": ""}
	ui.me = 0
	root.add_child(hub)
	root.add_child(ui)
	for i in 6:
		ui.facts["f%d" % i] = _fact(i)
		ui.fact_order.append("f%d" % i)
	ui.overheard("Runa, healer", "I put it over him anyway.")
	for w: Array in WINDOWS:
		root.size = w[1]
		hub.touch_mode = true
		ui.touch = true
		await process_frame
		var window := root.get_visible_rect().size
		var points: float = window.y / w[2]
		ui.inset = w[3] * points
		var safe := Rect2(ui.inset.x, ui.inset.y, window.x - ui.inset.x - ui.inset.z, window.y - ui.inset.y - ui.inset.w)
		var pages := _pages()
		for which: String in pages:
			pages[which].call()
			for i in 4:
				await process_frame
			var wrong := _faults(safe, floorf(w[4] * points))
			_check(wrong.is_empty(), "%s on %s%s" % [which, w[0], "" if wrong.is_empty() else ": " + "; ".join(wrong.slice(0, 4))])
		ui.title("Margrethe", "", "", 0)
		await process_frame
		ui.find_children("*", "LineEdit", true, false).back().grab_focus()
		for i in 3:
			await process_frame
		var wrong := _faults(safe, floorf(w[4] * points))
		_check(wrong.is_empty(), "the code keys on %s%s" % [w[0], "" if wrong.is_empty() else ": " + "; ".join(wrong.slice(0, 4))])
		ui.close()

	hub.touch_mode = false
	ui.touch = false
	ui.close()
	var actions: Array[StringName] = []
	hub.ui_action.connect(func(a: StringName) -> void: actions.append(a))
	hub.enabled = false
	ui.notebook()
	await process_frame
	ui.find_children("*", "Button", true, false)[0].grab_focus()
	_press(_key(KEY_TAB))
	_check(ui.current == "", "the key that opens the rucksack closes it")
	_press(_pad(JOY_BUTTON_B))
	_check(&"back" in actions, "B goes back while a page is open")
	hub.enabled = true
	actions.clear()
	_press(_pad(JOY_BUTTON_B))
	_check(actions.is_empty() and hub.take_buttons() & Config.B_DASH != 0, "and dashes while none is")
	_controller(actions)
	ui.read("Torn freight tag", "Forty drums.", "signal", "f1")
	_tap_key(KEY_SPACE)
	_check(ui.current == "read", "a jump already under way doesn't put away a page that has only just come")
	var soon := Time.get_ticks_msec() + 450
	while Time.get_ticks_msec() < soon:
		await process_frame
	_tap_key(KEY_SPACE)
	_check(ui.current == "", "a moment later it does")
	hub._mouse_fire = Config.B_FIRE
	hub._process(0.016)
	_check(hub._buttons_now() & Config.B_FIRE == 0, "a controller that is gone holds no trigger")
	Hud.remember("jump")
	Hud.remember("enabled", false)
	Hud.remember("enabled", true)
	_check(not Hud._guide.has_section_key("tips", "jump"), "first steps switched on again begin again")
	hub.touch_mode = true
	root.size = Vector2i(1280, 592)
	root.add_child(Camera3D.new())
	var hud := Hud.new()
	hud.touch = true
	root.add_child(hud)
	await process_frame
	hud.arrive("Observatory")
	hud.prompt = "Thread the seal"
	hud.prompt_at = Vector3(0, 9, -20)
	for i in 80:
		await process_frame
	var name_ := Rect2(hud.size.x * 0.5 - 150, minf(140.0, hud.size.y * 0.21) - 40, 300, 60)
	_check(hud._banner_age < 5.0 and not hud._prompt_box.intersects(name_), "what can be done here stands clear of the name of the place")
	hud.free()
	var map := MapView.new()
	map.size = Vector2(1280, 720)
	var at := Vector2(900, 200)
	var under := (at - map._screen(Vector2.ZERO)) / map._span()
	var pinch := InputEventMagnifyGesture.new()
	pinch.position = at
	pinch.factor = 1.5
	map._gui_input(pinch)
	_check(map._zoom > 3.0 and map._screen(under).distance_to(at) < 0.5, "a pinch on a trackpad brings the ground under it closer")
	var slide := InputEventPanGesture.new()
	slide.delta = Vector2(2, 0)
	map._gui_input(slide)
	_check(map._screen(under).x < at.x - 20.0, "two fingers move the map")
	map.free()
	print("PASS" if failures == 0 else "FAIL %d" % failures)
	quit(1 if failures else 0)
