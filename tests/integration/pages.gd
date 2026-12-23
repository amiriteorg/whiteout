extends SceneTree
## Pages, settings and marks in the real client against its own room, with an empty home so nobody's own settings are touched:
##   HOME=$(mktemp -d) tools/godot.sh --headless --path game -s ../tests/integration/pages.gd -- --solo

var client: Node
var room: Room
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _until(test: Callable, seconds := 12.0) -> bool:
	var end := Time.get_ticks_msec() + int(seconds * 1000)
	while not test.call() and Time.get_ticks_msec() < end:
		await process_frame
	return test.call()


func _key(code: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.physical_keycode = code
		event.keycode = code
		event.pressed = down
		root.push_input(event, true)


func _saved(key: String) -> Variant:
	var file := ConfigFile.new()
	file.load(Prefs.FILE)
	return file.get_value("settings", key, null)


func _run() -> void:
	if FileAccess.file_exists(Prefs.FILE) or not Args.parse().has("solo"):
		print("run it with an empty HOME and --solo")
		quit(2)
		return
	client = load("res://scripts/core/client_main.gd").new()
	root.add_child(client)
	if not await _until(func() -> bool: return client._started and client.player.ready_to_play):
		print("FAIL never joined")
		quit(1)
		return
	room = client._host.room
	var screens: Screens = client.screens
	var hud: Hud = client.hud
	await _settings(screens)
	await _evidence(screens)
	await _round(hud)
	await _others(screens, hud)
	await _falling(screens)
	_leaving(hud)
	print("PASS" if failures == 0 else "FAIL %d" % failures)
	quit(1 if failures else 0)


func _settings(screens: Screens) -> void:
	client._on_ui(&"menu")
	Prefs.choose("subtitles", 1.35)
	_key(KEY_ESCAPE)
	_check(screens.current == "" and _saved("subtitles") == 1.35, "Escape closes the settings and keeps them")
	client._on_ui(&"menu")
	Prefs.choose("music", 0.25)
	screens.read("A page", "over the settings")
	_check(_saved("music") == 0.25, "a page that opens over the settings doesn't lose them")
	screens.close()
	client._started = false
	screens.title("Ada", "")
	screens.menu("", false, false)
	_key(KEY_ESCAPE)
	_check(screens.current == "title", "Escape leads from the settings back to the title")
	screens.close()
	client._started = true


## Runa's answer about the red cord also gives a clue. Both have to be read, one after the other.
func _evidence(screens: Screens) -> void:
	client._on_message({"t": "dlg", "npc": "runa", "name": "Runa, healer", "text": "That knot is mine.", "topics": []})
	client._last_act = "ask"
	client._last_act_at = Time.get_ticks_msec()
	client._on_message({"t": "fact", "id": "test", "title": "The red cord", "text": "Her knot.", "category": "identity", "shared": false, "finder": 0, "spot": "nowhere"})
	_check(screens.current == "dialogue", "a clue given in conversation doesn't cover the answer")
	_key(KEY_ESCAPE)
	_check(not screens.is_open(), "one press leaves the conversation")
	var soon := Time.get_ticks_msec() + 2000
	while not screens.is_open() and Time.get_ticks_msec() < soon:
		await process_frame
	var words: Array = screens._root.find_children("*", "Label", true, false).map(func(l: Label) -> String: return l.text) if screens._root != null else []
	_check(screens.current == "read" and "The red cord" in words, "and its page opens when the conversation is over")
	screens.close()
	_check(screens.current == "", "one time only")
	screens.clear_evidence()


func _round(hud: Hud) -> void:
	Prefs.choose("round_map", true)
	client.map.picture = ImageTexture.create_from_image(Image.create_empty(8, 8, false, Image.FORMAT_RGBA8))
	var clear := true
	for touch: bool in [false, true]:
		client.input.touch_mode = touch
		for left: bool in [false, true]:
			Prefs.choose("left_handed", left)
			for i in 3:
				await process_frame
			var box: Rect2 = client.round_map.get_global_rect()
			box.size = Vector2.ONE * MapView.Round.R * 2.0 * client.round_map.scale
			var party := Rect2(hud.size.x - 300 if touch and left else 0.0, 0, 300, 300)
			clear = clear and client.round_map.visible and root.get_visible_rect().encloses(box) and not box.intersects(party)
			for b: Array in TouchPad.BUTTONS if touch else []:
				clear = clear and not box.has_point(client.touch.get_global_transform() * client.touch.centre(b))
	_check(clear, "the round map stands clear of the party and the controls")
	client._on_ui(&"notebook")
	for i in 2:
		await process_frame
	_check(not client.round_map.visible, "the round map steps aside for a page")
	client.screens.close()
	client.input.touch_mode = false
	Prefs.choose("left_handed", false)
	Prefs.choose("round_map", false)


func _others(screens: Screens, hud: Hud) -> void:
	room.join("Bo", "", 1)
	await _until(func() -> bool: return hud.mates.size() == 1)
	client._on_said(1, -1, "Over here")
	_check(hud.unread == 0, "a line on screen isn't unread")
	client._on_ui(&"map")
	await process_frame
	client._on_said(1, -1, "Where are you?")
	_check(hud.unread == 1, "a line that came behind a page is marked")
	screens.close()
	client._on_ui(&"chat")
	_check(hud.unread == 0, "until the chat is opened")
	client.chatter.close()


func _falling(screens: Screens) -> void:
	client._on_ui(&"map")
	client._on_event(["down", client.me])
	_check(screens.current == "", "falling puts the map away")
	client._on_ui(&"menu")
	client._on_event(["down", client.me])
	_check(screens.current == "menu", "but not the settings")
	screens.close()


func _leaving(hud: Hud) -> void:
	client._muted[1] = true
	hud.pings.append({"who": 1, "at": Vector3.ZERO, "kind": &"look", "name": "Bo", "left": 9.0})
	client._on_ui(&"chat")
	client._leave()
	_check(client._muted.is_empty(), "nobody in the next room is muted for somebody in this one")
	_check(hud.pings.is_empty() and not client.chatter.writing, "nothing of this room is left on screen")
	client.chatter.open()
	client.net.token = "gone"
	client._on_status(NetClient.State.FAILED, "bad_room")
	_check(not client.chatter.writing, "a half written line doesn't lie in wait for the next game")
