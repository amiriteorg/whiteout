class_name TouchPad
extends Control
## Multitouch controls. Each finger belongs to whatever it first touched until it lifts, so nothing sticks or swaps.

signal ui_action(action: StringName)

const STICK_RADIUS := 82.0

# name, offset from the bottom-right corner, radius, button bit (0 = interface action)
const BUTTONS := [
	[&"fire", Vector2(-128, -150), 62.0, Config.B_FIRE],
	[&"jump", Vector2(-262, -92), 50.0, Config.B_JUMP],
	[&"dash", Vector2(-272, -212), 40.0, Config.B_DASH],
	[&"aim", Vector2(-168, -286), 40.0, Config.B_AIM],
	[&"slide", Vector2(-374, -70), 36.0, Config.B_SLIDE],
	[&"swap", Vector2(-62, -296), 34.0, Config.B_SWAP],
	[&"sight", Vector2(-62, -384), 34.0, 0],
	[&"magic", Vector2(-158, -384), 36.0, 0],
	[&"lantern", Vector2(-254, -384), 30.0, Config.B_LANTERN],
]
const HOLD := 0.32  # seconds: a tap on the magic button is Ice Bloom, holding it is White Veil

var stick := Vector2.ZERO
var buttons := 0
var inset := Vector4.ZERO  # left, top, right, bottom safe area
var aim_toggle := true
var wings_out := false
var mounted := false
var _taps := 0
var _look := Vector2.ZERO
var _fingers := {}  # index -> {"kind", "origin", "last", "bit", "name"}
var _aim_on := false


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE


func release_all() -> void:
	_fingers.clear()
	stick = Vector2.ZERO
	buttons = 0
	_taps = 0
	_aim_on = false
	_look = Vector2.ZERO
	queue_redraw()


func take_taps() -> int:
	var t := _taps
	_taps = 0
	return t


func take_look() -> Vector2:
	var l := _look
	_look = Vector2.ZERO
	return l


func centre(b: Array) -> Vector2:
	return size + b[1] - Vector2(inset.z, inset.w)


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventScreenTouch:
		var at: Vector2 = get_global_transform_with_canvas().affine_inverse() * event.position
		if event.pressed:
			_begin(event.index, at)
		else:
			_end(event.index)
		get_viewport().set_input_as_handled()
	elif event is InputEventScreenDrag and _fingers.has(event.index):
		var f: Dictionary = _fingers[event.index]
		var at: Vector2 = get_global_transform_with_canvas().affine_inverse() * event.position
		if f.kind == "stick":
			var off: Vector2 = at - f.origin
			if off.length() > STICK_RADIUS * 1.25:  # the base follows a thumb that wanders
				f.origin = at - off.normalized() * STICK_RADIUS * 1.25
				off = at - f.origin
			stick = (off / STICK_RADIUS).limit_length()
			if stick.length() < 0.14:
				stick = Vector2.ZERO
		else:
			_look += at - f.last  # dragging from a button also turns the view, so you can fire and track at once
		f.last = at
		queue_redraw()


func _begin(index: int, at: Vector2) -> void:
	for b: Array in BUTTONS:
		if at.distance_to(centre(b)) < b[2] + 12.0:
			if b[0] == &"magic":
				_fingers[index] = {"kind": "magic", "origin": at, "last": at, "bit": 0, "name": b[0], "held": 0.0}
				queue_redraw()
				return
			if b[3] == 0:
				ui_action.emit(b[0])
				return
			if b[0] == &"aim" and aim_toggle:
				_aim_on = not _aim_on
			_fingers[index] = {"kind": "button", "origin": at, "last": at, "bit": b[3], "name": b[0]}
			_taps |= b[3] if b[0] != &"aim" else 0
			_refresh()
			return
	if at.x < size.x * 0.42:
		for f: Dictionary in _fingers.values():
			if f.kind == "stick":
				return
		_fingers[index] = {"kind": "stick", "origin": at, "last": at, "bit": 0, "name": &""}
	else:
		_fingers[index] = {"kind": "look", "origin": at, "last": at, "bit": 0, "name": &""}
	queue_redraw()


func _end(index: int) -> void:
	if _fingers.has(index):
		if _fingers[index].kind == "stick":
			stick = Vector2.ZERO
		elif _fingers[index].kind == "magic" and _fingers[index].held < HOLD:
			_taps |= Config.B_SPELL_A
		_fingers.erase(index)
		_refresh()


func _process(delta: float) -> void:
	for f: Dictionary in _fingers.values():
		if f.kind == "magic" and f.held < HOLD:
			f.held += delta
			if f.held >= HOLD:
				_taps |= Config.B_SPELL_B
			queue_redraw()


func _refresh() -> void:
	buttons = 0
	for f: Dictionary in _fingers.values():
		if not (f.name == &"aim" and aim_toggle):
			buttons |= f.bit
	if _aim_on:
		buttons |= Config.B_AIM
	queue_redraw()


func _draw() -> void:
	var line := Color(Look.PORCELAIN, 0.75)
	for f: Dictionary in _fingers.values():
		if f.kind == "stick":
			draw_circle(f.origin, STICK_RADIUS, Color(Look.CHARCOAL, 0.18))
			draw_arc(f.origin, STICK_RADIUS, 0, TAU, 48, line, 2.0, true)
			draw_circle(f.origin + stick * STICK_RADIUS, 30.0, Color(Look.PORCELAIN, 0.5))
	if stick == Vector2.ZERO:
		var rest := Vector2(150 + inset.x, size.y - 150 - inset.w)
		draw_arc(rest, STICK_RADIUS, 0, TAU, 48, Color(Look.PORCELAIN, 0.3), 2.0, true)
		draw_circle(rest, 24.0, Color(Look.PORCELAIN, 0.18))
	for b: Array in BUTTONS:
		var down: bool = b[3] != 0 and buttons & b[3] != 0
		var at := centre(b)
		draw_circle(at, b[2], Color(Look.PORCELAIN, 0.42) if down else Color(Look.CHARCOAL, 0.26))
		draw_arc(at, b[2], 0, TAU, 48, line, 2.0, true)
		for f: Dictionary in _fingers.values():
			if f.kind == "magic" and b[0] == &"magic":
				draw_arc(at, b[2] + 5.0, -PI * 0.5, -PI * 0.5 + TAU * minf(f.held / HOLD, 1.0), 40, Look.SUN, 4.0, true)
		var icon: StringName = b[0]
		if icon == &"jump" and wings_out:
			icon = &"wings"
		elif icon == &"slide" and mounted:
			icon = &"dismount"
		Icons.draw(self, icon, at, b[2] * 0.5, Look.PORCELAIN)
