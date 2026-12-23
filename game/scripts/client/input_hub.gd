class_name InputHub
extends Node
## Turns keyboard, mouse, gamepad, touch or the test bot into one stick, one view direction and a button mask.

signal ui_action(action: StringName)

const KEYS := {
	KEY_SPACE: Config.B_JUMP, KEY_C: Config.B_SLIDE, KEY_CTRL: Config.B_SLIDE, KEY_SHIFT: Config.B_SPRINT, KEY_ALT: Config.B_WALK,
	KEY_Q: Config.B_DASH, KEY_F: Config.B_WINGS, KEY_R: Config.B_RELOAD, KEY_X: Config.B_SWAP,
	KEY_1: Config.B_SPELL_A, KEY_2: Config.B_SPELL_B, KEY_L: Config.B_LANTERN, KEY_B: Config.B_ANGEL,
}
const UI_KEYS := {KEY_E: &"interact", KEY_V: &"sight", KEY_TAB: &"notebook", KEY_ESCAPE: &"menu", KEY_J: &"notebook", KEY_M: &"map", KEY_ENTER: &"chat"}
## The same few jobs as on glass. A goes up (held in the air: the wings), B gets out of the way, the two at the top are the spells.
const PAD := {
	JOY_BUTTON_A: Config.B_JUMP, JOY_BUTTON_B: Config.B_DASH, JOY_BUTTON_Y: Config.B_SWAP, JOY_BUTTON_LEFT_STICK: Config.B_SLIDE,
	JOY_BUTTON_LEFT_SHOULDER: Config.B_SPELL_A, JOY_BUTTON_RIGHT_SHOULDER: Config.B_SPELL_B,
}
const PAD_UI := {JOY_BUTTON_DPAD_UP: &"sight", JOY_BUTTON_DPAD_LEFT: &"ping_danger", JOY_BUTTON_DPAD_RIGHT: &"ping_gather", JOY_BUTTON_RIGHT_STICK: &"ping_look",
	JOY_BUTTON_BACK: &"pages", JOY_BUTTON_START: &"menu"}
const FLICK := 0.9  # how much further a quick swipe turns than a slow one of the same length
const LIE_DOWN := 0.5  # seconds of holding what lights the lantern
const DEAD_ZONE := 0.18
const POINT_HOLD := 0.28

var move := Vector2.ZERO
var yaw := 0.0
var pitch := -0.08
var enabled := false:
	set(v):
		enabled = v
		release_all()
var touch_mode := false:
	set(v):
		touch_mode = v
		# Phones are held close but small: a fifth larger keeps body text near 11 pt and every button above 44 pt.
		if is_inside_tree():
			var window := get_window().size
			var tablet := float(maxi(window.x, window.y)) / maxf(mini(window.x, window.y), 1.0) < 1.6
			get_window().content_scale_factor = 1.2 if v and not tablet else 1.0
var pad_mode := false  # a controller was used last: the glass shows no buttons, and words name those of the controller
var at_hand := false  # there is something to do here; otherwise the same button reloads
var aloft := false
var flying := false
var mounted := false
var draws := false  # a bow or a staff is in hand: drawing it aims it
var left_shoulder := false
var invert_y := false
var mouse_speed := 0.0024
var touch_speed := 0.0052
var bot: Bot
var touch: TouchPad
var look_travel := 0.0  # manual motion only, independent of aim assist and camera shake
var look_delta := Vector2.ZERO  # this frame, for aim assist
var drag := 1.0  # thumbs move the view a little slower while it lies on something hostile
var pointing := -1.0  # seconds the pointing key has been down, or -1
var point_at := Vector2.ZERO  # where the mouse has gone since
var _held := 0
var _latched := 0  # presses shorter than a tick still count
var _mouse_fire := 0
var _jump := {}  # {held, flew, done} while a controller's jump is down
var _swipe := 0.0  # how fast the thumb goes, in units a second
var _lamp := -1.0  # seconds its lantern button has been down, or -1


func _ready() -> void:
	Input.joy_connection_changed.connect(func(_pad: int, here: bool) -> void:
		if not here:  # out of battery with the trigger down
			release_all()
			pad_mode = pad_mode and not Input.get_connected_joypads().is_empty())
	touch_mode = DisplayServer.is_touchscreen_available() and (OS.has_feature("web_ios") or OS.has_feature("web_android")
		or OS.has_feature("mobile"))


func _notification(what: int) -> void:
	# A phone call or a tab switch must never leave a stick or trigger held down.
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_WM_WINDOW_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED]:
		release_all()


func release_all() -> void:
	pointing = -1.0
	_held = 0
	_latched = 0
	_mouse_fire = 0
	_jump = {}
	_lamp = -1.0
	move = Vector2.ZERO
	if touch != null:
		touch.release_all()


func capture_mouse(on: bool) -> void:
	if touch_mode or bot != null or DisplayServer.get_name() == "headless":
		return
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if on else Input.MOUSE_MODE_VISIBLE


## Whatever was used last is what the words on screen speak of.
func _input(event: InputEvent) -> void:
	if event is InputEventJoypadButton and event.pressed:
		_took_pad(event.device)
	elif event is InputEventKey or event is InputEventScreenTouch or event is InputEventMouseButton:
		if event.pressed and not event is InputEventMouseButton or event is InputEventMouseButton and not touch_mode:
			pad_mode = false
	if event is InputEventJoypadButton and enabled:  # in the valley the cross is a set of buttons, not a way round a page that has just closed
		_joypad(event)
		get_viewport().set_input_as_handled()


func _joypad(event: InputEventJoypadButton) -> void:
	if event.pressed and PAD_UI.has(event.button_index):
		ui_action.emit(PAD_UI[event.button_index])
	elif event.pressed and event.button_index == JOY_BUTTON_B and not enabled:
		ui_action.emit(&"back")
	else:
		_on_pad(event.button_index, event.pressed)


func _took_pad(device: int) -> void:
	if not pad_mode:
		pad_mode = true
		PadNames.look_at(Input.get_joy_name(device))


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch and not touch_mode:
		touch_mode = true
	if event is InputEventKey and event.physical_keycode == KEY_G and not event.echo and (enabled or not event.pressed):
		if event.pressed:
			pointing = 0.0
			point_at = Vector2.ZERO
		elif pointing >= 0.0:
			var kind := pointed()
			pointing = -1.0
			if kind != &"":
				ui_action.emit(StringName("ping_" + kind))
		return
	if event is InputEventKey and not event.echo:
		if event.pressed and UI_KEYS.has(event.physical_keycode):
			ui_action.emit(UI_KEYS[event.physical_keycode])
			return
		if enabled and event.pressed and event.physical_keycode == KEY_T:
			left_shoulder = not left_shoulder
		_button(KEYS.get(event.physical_keycode, 0), event.pressed)
	elif event is InputEventJoypadButton:
		_joypad(event)
	if not enabled:
		return
	if event is InputEventMouseButton and not touch_mode:
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
			if event.pressed:
				capture_mouse(true)
			return
		if event.button_index == MOUSE_BUTTON_LEFT:
			_button(Config.B_FIRE, event.pressed)
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			_button(Config.B_AIM, event.pressed)
		elif event.button_index == MOUSE_BUTTON_XBUTTON1:
			_button(Config.B_SPELL_A, event.pressed)
		elif event.button_index == MOUSE_BUTTON_XBUTTON2:
			_button(Config.B_SPELL_B, event.pressed)
		elif event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			_latched |= Config.B_SWAP
	elif event is InputEventMouseMotion and pointing >= POINT_HOLD:
		point_at = (point_at + event.relative).limit_length(90.0)
	elif event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		look(event.relative * mouse_speed * (0.55 if _held & Config.B_AIM else 1.0))


func _on_pad(button: JoyButton, down: bool) -> void:
	if not enabled:
		return
	match button:
		JOY_BUTTON_X:
			if down and at_hand:
				ui_action.emit(&"interact")
			elif down:
				_latched |= Config.B_RELOAD
		JOY_BUTTON_B when mounted:
			_button(Config.B_SLIDE, down)
		JOY_BUTTON_LEFT_STICK when mounted:
			_button(Config.B_DASH, down)
		JOY_BUTTON_DPAD_DOWN:
			if down:
				_lamp = 0.0
			elif _lamp >= 0.0:
				_latched |= Config.B_LANTERN if _lamp < LIE_DOWN else 0
				_lamp = -1.0
		_:
			if button == JOY_BUTTON_A:
				_jump = {"held": 0.0, "flew": flying, "done": false} if down else {}
			_button(PAD.get(button, 0), down)
			if button == JOY_BUTTON_B and not down:
				_button(Config.B_SLIDE, false)  # they got off while it was held


## Held in the air, jump opens the wings; held in flight, it puts them away. True once each time it is held.
static func wings_by_jump(f: Dictionary, delta: float, in_air: bool, in_flight: bool) -> bool:
	f.held = f.held + delta if in_air else 0.0
	if f.done or bool(f.flew) != in_flight or f.held < (TouchPad.FOLD if f.flew else TouchPad.OPEN):
		return false
	f.done = true
	return true


## A tap says "look here". Held, the mouse leans towards one of the three.
func pointed() -> StringName:
	if pointing < POINT_HOLD:
		return &"look"
	if point_at.length() < 26.0:
		return &""
	return &"look" if point_at.y < -absf(point_at.x) * 0.6 else (&"danger" if point_at.x < 0.0 else &"gather")


func look(by: Vector2) -> void:
	look_travel = minf(look_travel + by.length(), 1.0)
	look_delta += by
	yaw = wrapf(yaw - by.x, -PI, PI)
	pitch = clampf(pitch - by.y * (-1.0 if invert_y else 1.0), Config.PITCH_MIN, Config.PITCH_MAX)


func press(button: int) -> void:
	_latched |= button


func firing() -> bool:
	return Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or _mouse_fire & Config.B_FIRE != 0


func aiming() -> bool:
	return _buttons_now() & (Config.B_AIM | Config.B_FIRE) != 0


func _button(bit: int, down: bool) -> void:
	if bit == 0 or not enabled:
		return
	if down:
		_held |= bit
		_latched |= bit
	else:
		_held &= ~bit


func _process(delta: float) -> void:
	look_delta = Vector2.ZERO
	if not enabled:
		move = Vector2.ZERO
		return
	if pointing >= 0.0:
		pointing += delta
	if bot != null:
		bot.drive(self, delta)
		return
	var stick := Vector2(
		float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)),
		float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W)))
	if touch != null and touch.stick != Vector2.ZERO:
		stick = touch.stick
	_mouse_fire = 0
	for pad in Input.get_connected_joypads():
		var left := Vector2(Input.get_joy_axis(pad, JOY_AXIS_LEFT_X), Input.get_joy_axis(pad, JOY_AXIS_LEFT_Y))
		if left.length() > DEAD_ZONE:
			stick = left
			if left.length() > 0.5:
				_took_pad(pad)
			if left.length() > 0.96:  # as on glass: all the way is a sprint
				_mouse_fire |= Config.B_SPRINT
		var right := Vector2(Input.get_joy_axis(pad, JOY_AXIS_RIGHT_X), Input.get_joy_axis(pad, JOY_AXIS_RIGHT_Y))
		if right.length() > DEAD_ZONE:
			look(right * right.length() * 3.2 * drag * (0.55 if _mouse_fire & Config.B_AIM or Input.get_joy_axis(pad, JOY_AXIS_TRIGGER_LEFT) > 0.4 else 1.0) * delta)
			if right.length() > 0.5:
				_took_pad(pad)
		_mouse_fire |= (Config.B_FIRE if Input.get_joy_axis(pad, JOY_AXIS_TRIGGER_RIGHT) > 0.4 else 0) \
			| (Config.B_AIM if Input.get_joy_axis(pad, JOY_AXIS_TRIGGER_LEFT) > 0.4 else 0)
		if draws and _mouse_fire & Config.B_FIRE:
			_mouse_fire |= Config.B_AIM
	if not _jump.is_empty() and not mounted and wings_by_jump(_jump, delta, aloft, flying):
		_latched |= Config.B_WINGS
	if _lamp >= 0.0:
		_lamp += delta
		if _lamp >= LIE_DOWN and _lamp - delta < LIE_DOWN:
			_latched |= Config.B_ANGEL
	if touch != null:
		var swiped := touch.take_look()
		_swipe = lerpf(_swipe, swiped.length() / maxf(delta, 0.001), 0.5)
		var flick := 1.0 + FLICK * smoothstep(450.0, 1500.0, _swipe) if touch.buttons & Config.B_AIM == 0 else 0.55
		look(swiped * touch_speed * drag * flick)
	move = stick.limit_length()


func _buttons_now() -> int:
	return _held | _mouse_fire | (touch.buttons if touch != null else 0)


func take_buttons() -> int:
	if not enabled:
		_latched = 0
		return Config.B_LEFT_SHOULDER if left_shoulder else 0
	var out := _buttons_now() | _latched
	if touch != null:
		out |= touch.take_taps()
		if touch.sprinting:
			out |= Config.B_SPRINT
	_latched = 0
	if left_shoulder:
		out |= Config.B_LEFT_SHOULDER
	return out & Config.B_MASK
