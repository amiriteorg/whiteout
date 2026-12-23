extends SceneTree
## tools/godot.sh --headless --path game -s ../tests/unit/join.gd

var failures := 0
var sent: Array[String] = []


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _tap(button: Button) -> void:
	for down: bool in [true, false]:
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.pressed = down
		click.position = button.get_global_rect().get_center()
		root.push_input(click, true)


func _run() -> void:
	Prefs.ephemeral = true
	Prefs.choose("language", "da")
	var ui := Screens.new()
	ui.touch = true
	ui.can_host = true
	root.add_child(ui)
	ui.join.connect(func(_who: String, _look: int, code: String) -> void: sent.append(code))
	var code := RoomCode.make("192.168.10.13", 332)
	ui.title("Ada", "")
	await process_frame
	var field := ui.find_children("*", "LineEdit", true, false).back() as LineEdit
	_check(not field.virtual_keyboard_enabled, "LAN codes have no predictive keyboard")
	field.grab_focus()
	var pasted := " " + code.left(4).to_lower() + " – " + code.right(4).to_lower() + " "
	field.text = pasted
	field.text_changed.emit(pasted)
	field.text_submitted.emit(field.text)
	_check(field.text == code and sent == [code], "paste with spaces, lowercase and a dash, then Return")
	ui.title("Ada", code, "Error")
	await process_frame
	field = ui.find_children("*", "LineEdit", true, false).back()
	_check(field.text == code, "retry keeps the entire code")
	field.grab_focus()
	await process_frame
	var keys := ui.find_children("*", "GridContainer", true, false)
	_check(keys.size() == 1 and keys[0].visible and keys[0].get_child_count() == RoomCode.LETTERS.length() + 1, "touch keypad has every symbol and delete")
	if not keys.is_empty():
		var grid: GridContainer = keys[0]
		var exact := true
		for i in RoomCode.LETTERS.length():
			var key := grid.get_child(i) as Button
			exact = exact and key.atr(key.text) == RoomCode.LETTERS[i]
		_check(exact, "Danish compass directions never translate room-code letters")
		for i in 8:
			_tap(grid.get_child(-1))
		_check(field.text == "", "delete clears every character on retry")
		for letter in code:
			_tap(grid.get_child(RoomCode.LETTERS.find(letter)))
		_check(field.text == code, "correcting a code by touch")
	ui.title("Ada", "")
	await process_frame
	field = ui.find_children("*", "LineEdit", true, false).back()
	field.text = "test42@my-host:9080"
	field.text_changed.emit(field.text)
	field.text_submitted.emit(field.text)
	_check(not sent.is_empty() and sent.back() == "TEST42@my-host:9080", "explicit server names retain their hyphens and case")
	ui.free()
	print("PASS" if failures == 0 else "FAIL")
	quit(1 if failures else 0)
