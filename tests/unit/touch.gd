extends SceneTree
## tools/godot.sh --headless --path game -s ../tests/unit/touch.gd

var pad := TouchPad.new()
var hub := InputHub.new()
var hud := Hud.new()
var actions: Array[StringName] = []
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _at(key: StringName) -> Vector2:
	for b: Array in TouchPad.BUTTONS:
		if b[0] == key:
			return pad.centre(b)
	return Vector2.ZERO


func _finger(i: int, p: Vector2, down := true, cancel := false) -> void:
	var event := InputEventScreenTouch.new()
	event.index = i
	event.position = pad.get_global_transform() * p
	event.pressed = down
	event.canceled = cancel
	root.push_input(event, true)


func _key(code: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.pressed = down
	Input.parse_input_event(event)
	Input.flush_buffered_events()


func _drag(i: int, p: Vector2) -> void:
	var event := InputEventScreenDrag.new()
	event.index = i
	event.position = pad.get_global_transform() * p
	root.push_input(event, true)


func _layout(window: Vector2, safe: Vector4, height_pt: float) -> void:
	var shape := Rect2(Vector2(safe.x, safe.y), window - Vector2(safe.x + safe.z, safe.y + safe.w))
	var minimum := 44.0 * window.y / height_pt
	var ok := true
	for left: bool in [true, false]:
		Prefs.choose("left_handed", left)
		for factor: float in [0.8, 1.0, 1.3]:
			Prefs.choose("hud_scale", factor)
			var k := Look.touch_scale(window)
			pad.size = window / k
			pad.scale = Vector2.ONE * k
			pad.inset = safe
			hud.size = pad.size
			hud.scale = pad.scale
			hud.inset = safe
			for b: Array in TouchPad.BUTTONS:
				var at := pad.centre(b) * k
				var radius: float = k * (b[2] + TouchPad.HIT_MARGIN)
				ok = ok and 2.0 * radius >= minimum and shape.grow(-radius).has_point(at)
				for other: Array in TouchPad.BUTTONS:
					if b != other:
						ok = ok and at.distance_to(pad.centre(other) * k) >= radius + k * (other[2] + TouchPad.HIT_MARGIN)
			for choice: Array in TouchPad.CHOICES:
				var center: Vector2 = _at(&"tools") + pad._flip(choice[1])
				ok = ok and shape.grow(-34 * k).has_point(center * k)
				for i in 4:
					ok = ok and center.distance_to(hud.corner(i)) >= 75.0
	_check(ok, "safe 44 pt targets and no competing hit areas at " + str(window))


func _run() -> void:
	root.add_child(hub)
	root.add_child(hud)
	root.add_child(pad)
	hub.touch = pad
	pad.in_party = true
	hub.touch_mode = true
	hub.enabled = true
	hud.touch = true
	pad.ui_action.connect(func(action: StringName) -> void: actions.append(action))
	hud.ui_action.connect(func(action: StringName) -> void: actions.append(action))
	await process_frame
	await process_frame
	_check(TouchPad.BUTTONS.size() <= 9, "no more than nine buttons, and never all at once")
	for kind: Dictionary in Weapon.KINDS:
		pad.arm = kind
		_check(pad._available(&"aim") == (kind.how != "draw" and kind.name != "Gust launcher"), "%s: aim is there only if there is something to aim or raise" % kind.name)
	pad.arm = Weapon.KINDS[2]
	_finger(1, _at(&"fire"))
	_check(hub.take_buttons() & (Config.B_FIRE | Config.B_AIM) == Config.B_FIRE | Config.B_AIM, "drawing a bow aims it")
	hub.release_all()
	pad.arm = Weapon.KINDS[1]
	_finger(1, _at(&"aim"))
	_finger(1, _at(&"aim"), false)
	pad.arm = Weapon.KINDS[0]
	pad._process(0.01)
	_check(hub.take_buttons() & Config.B_AIM == 0, "with another weapon in hand nothing stays aimed")
	pad.arm = {}
	hub.release_all()
	var fire := _at(&"fire")
	var jump := _at(&"jump")
	var stick := Vector2(150, pad.size.y - 150)
	var world := pad.size * 0.5
	_finger(0, stick)
	_drag(0, stick + Vector2.DOWN * TouchPad.STICK_RADIUS)
	hub._process(Config.DT)
	_check(hub.move.y > 0.99, "pulling the stick back reaches a full flare")
	hub.release_all()
	_key(KEY_S, true)
	hub._process(Config.DT)
	_check(hub.move.y > 0.99, "S reaches the same full flare")
	_key(KEY_S, false)
	hub.release_all()
	_finger(1, _at(&"dash"))
	_finger(1, _at(&"dash"), false)
	_check(hub.take_buttons() == Config.B_DASH, "a leader can send a short Dash tap between ticks")
	_key(KEY_Q, true)
	_check(hub.take_buttons() == Config.B_DASH, "Q sends the same wing dash")
	_key(KEY_Q, false)
	hub.release_all()
	_finger(0, stick)
	_drag(0, stick + Vector2.UP * 95)
	_finger(1, jump)
	_drag(1, fire)
	_check(hub.take_buttons() == (Config.B_JUMP | Config.B_SPRINT) and pad.take_look() == Vector2.ZERO, "sliding off jump keeps the stick and never fires or looks")
	_finger(1, fire, false)
	_finger(2, world)
	_drag(2, fire)
	_check(hub.take_buttons() == Config.B_SPRINT and pad.take_look().length() > 0, "looking across fire never fires")
	_finger(2, fire, false)
	_finger(3, fire)
	_drag(3, fire + Vector2.LEFT * 25)
	_check(hub.take_buttons() & Config.B_FIRE and pad.take_look().x < 0, "dragging fire deliberately tracks")
	hub.release_all()
	_check(hub.take_buttons() == 0 and pad.stick == Vector2.ZERO, "interruption clears every finger")
	_drag(7, stick)
	_drag(7, stick + Vector2.UP * TouchPad.STICK_RADIUS)
	await process_frame
	_check(pad.stick.y < -0.9, "a thumb that never left the glass has the stick again")
	_drag(8, _at(&"fire"))
	_check(pad.buttons & Config.B_FIRE == 0, "but no button goes off by itself")
	_finger(7, stick, false)
	_check(pad.stick == Vector2.ZERO, "and lets go of it as usual")
	_finger(0, _at(&"aim"))
	_finger(1, _at(&"aim"))
	_check(hub.take_buttons() & Config.B_AIM != 0, "a second finger cannot steal a toggle")
	hub.release_all()
	pad.in_party = true
	pad.can_angel = true
	var ping := _at(&"tools")
	_finger(2, ping)
	_finger(2, ping, false, true)
	_check(actions.is_empty(), "a cancelled touch sends nothing")
	actions.clear()
	_finger(2, ping)
	_finger(2, ping, false)
	for left: bool in [false, true]:
		Prefs.choose("left_handed", left)
		ping = _at(&"tools")
		for c: Array in TouchPad.CHOICES:
			_finger(2, ping)
			pad._process(0.35)
			var to := ping + pad._flip(c[1])
			_drag(2, to)
			_finger(2, to, false)
	_check(actions == [&"sight", &"ping_danger", &"ping_look", &"ping_gather", &"ping_danger", &"ping_look", &"ping_gather"], "a tap is Echo Sight, and every mark is under it, with either hand")
	_check(hub.take_buttons() == (Config.B_LANTERN | Config.B_ANGEL), "and the lantern and the snow angel")
	pad.in_party = false
	pad.can_angel = false
	for c: Array in TouchPad.CHOICES:
		_finger(2, ping)
		pad._process(0.35)
		_drag(2, ping + pad._flip(c[1]))
		_finger(2, ping + pad._flip(c[1]), false)
	_check(actions.size() == 7 and hub.take_buttons() == Config.B_LANTERN, "alone, only the lantern is left")
	actions.clear()
	Prefs.choose("left_handed", false)
	hud.prompt = "Touch the stone"
	hud._prompt_box = Rect2(world - Vector2(80, 31), Vector2(160, 62))
	_finger(3, world)
	_drag(3, fire)
	_finger(3, fire, false)
	_check(actions == [&"interact"] and pad.take_look() == Vector2.ZERO and hub.take_buttons() == 0, "a HUD tap belongs only to the HUD")
	_finger(0, fire)
	pad.hide()
	_check(hub.take_buttons() == 0, "hidden controls release held and latched fire")
	pad.show()
	_finger(1, _at(&"jump"))
	pad._process(0.5)
	_check(hub.take_buttons() == Config.B_JUMP, "holding jump on the ground opens nothing")
	pad.aloft = true
	pad._process(0.2)
	_check(hub.take_buttons() == Config.B_JUMP, "nor does a high jump")
	pad._process(0.2)
	_check(hub.take_buttons() == Config.B_JUMP | Config.B_WINGS, "held on in the air it opens the wings")
	pad.flying = true
	pad._process(2.0)
	_check(hub.take_buttons() == Config.B_JUMP, "once, however long it is held")
	_finger(1, _at(&"jump"), false)
	_finger(1, _at(&"jump"))
	_finger(1, _at(&"jump"), false)
	_check(hub.take_buttons() == Config.B_JUMP, "a tap in flight beats them")
	_finger(1, _at(&"jump"))
	hub.take_buttons()
	pad._process(0.6)
	_check(hub.take_buttons() & Config.B_WINGS != 0, "and holding it puts them away")
	hub.release_all()
	pad.aloft = false
	pad.flying = false
	pad.mounted = true
	_check(not pad._available(&"dash") and pad._available(&"slide"), "riding keeps dismount and hides unavailable movement")
	pad.mounted = false
	hud.prompt = ""
	hub.yaw = 0.0
	_finger(3, world)
	for i in 20:
		_drag(3, world + Vector2(5 * (i + 1), 0))
		hub._process(0.016)
	_check(absf(hub.yaw + 0.52) < 0.001, "100 units of thumb travel turns about thirty degrees")
	hub.release_all()
	hub.yaw = 0.0
	_finger(3, world)
	for i in 4:
		_drag(3, world + Vector2(25 * (i + 1), 0))
		hub._process(0.016)
	_check(hub.yaw < -0.70 and hub.yaw > -1.0, "the same in a flick turns further")
	hub.release_all()
	_finger(1, _at(&"jump") + Vector2(0, 52 + 9))
	_check(hub.take_buttons() == Config.B_JUMP, "a thumb that just misses a button still meant it")
	hub.release_all()
	_finger(0, stick)
	_drag(0, stick + Vector2(0, -TouchPad.STICK_RADIUS * 0.12))
	_check(pad.stick.length() > 0.0 and pad.stick.length() < 0.05, "the stick begins from nothing, without a jump")
	_drag(0, stick + Vector2(0, -TouchPad.STICK_RADIUS))
	_drag(0, stick + Vector2(0, -TouchPad.STICK_RADIUS * 0.9))
	_check(hub.take_buttons() == Config.B_SPRINT, "a sprint holds while the thumb is near the rim")
	_drag(0, stick + Vector2(0, -TouchPad.STICK_RADIUS * 0.7))
	_check(hub.take_buttons() == 0, "and ends when it comes back")
	hub.release_all()
	_layout(Vector2(1303.333, 600), Vector4(85, 0, 85, 29), 440)
	_layout(Vector2(1280, 960), Vector4(0, 23, 0, 19), 1032)
	print("PASS" if failures == 0 else "FAIL")
	quit(1 if failures else 0)
