class_name TouchPad
extends Control
## Multitouch controls. Each finger belongs to whatever it first touched until it lifts, so nothing sticks or swaps.

signal ui_action(action: StringName)
signal pressed  # a finger has found a button

const STICK_RADIUS := 76.0
const HIT_MARGIN := 4.0
const NEAR_MISS := 13.0  # a thumb this far past the rim still meant the nearest button
const DEAD := 0.10  # of the stick's radius
const SPRINT_FROM := 0.96  # pushed this far it is a sprint
const SPRINT_TO := 0.82  # until it comes back to here, so that a thumb at the rim doesn't stutter

# name, offset from the bottom-right corner, radius, button bit (0 = interface action)
const BUTTONS := [
	[&"fire", Vector2(-105, -140), 64.0, Config.B_FIRE],
	[&"jump", Vector2(-223, -72), 52.0, Config.B_JUMP],
	[&"dash", Vector2(-237, -184), 44.0, Config.B_DASH],
	[&"aim", Vector2(-133, -262), 42.0, Config.B_AIM],
	[&"slide", Vector2(-334, -60), 35.0, Config.B_SLIDE],
	[&"swap", Vector2(-43, -256), 37.0, Config.B_SWAP],
	[&"spell_a", Vector2(-338, -150), 42.0, Config.B_SPELL_A],
	[&"spell_b", Vector2(-334, -246), 42.0, Config.B_SPELL_B],
	[&"tools", Vector2(-232, -288), 40.0, 0],
]
## One button for what isn't a matter of a split second: a tap is Echo Sight, holding it opens the rest around it.
const HOLD := 0.28  # seconds
const CHOICES := [[&"danger", Vector2(-100, -36)], [&"look", Vector2(0, -100)], [&"gather", Vector2(100, -36)], [&"lantern", Vector2(-64, 74)], [&"angel", Vector2(64, 74)]]
const NAMES := {&"lantern": ["lantern", "Lantern"], &"angel": ["angel", "Snow angel"]}
const OPEN := 0.30  # seconds of holding jump in the air until the wings are out
const FOLD := 0.55  # and in flight until they are put away

var stick := Vector2.ZERO:
	set(v):
		stick = v
		sprinting = v.length() > (SPRINT_TO if sprinting else SPRINT_FROM)
var sprinting := false
var buttons := 0
var inset := Vector4.ZERO:
	get: return inset / scale.x
var aim_toggle := true
var can_slide := false
var can_angel := false
var aloft := false  # off the ground
var flying := false
var arm := {}  # the weapon in hand, one of Weapon.KINDS
var in_party := false
var mounted := false
var guarded := -1.0  # in the saddle, dash asks the animal to protect them: how much of the wait for it is left, or -1 for one that can't
var who := -1
var cast := 0
var cast_of := 1
var breath := 100.0
var sight_wait := 0.0
var _taps := 0
var _look := Vector2.ZERO
var _fingers := {}  # index -> {"kind", "origin", "last", "bit", "name"}
var _aim_on := false
var _pen := Brush.new()


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	hidden.connect(release_all)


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


## Left-handed play puts everything on the other side.
func _side(at: Vector2) -> Vector2:
	return Vector2(size.x - at.x, at.y) if Prefs.on("left_handed") else at


func centre(b: Array) -> Vector2:
	return _side(size + b[1] - Vector2(inset.x if Prefs.on("left_handed") else inset.z, inset.w))


func _available(key: StringName) -> bool:
	match key:
		&"dash":
			return not mounted or guarded >= 0.0
		&"aim":
			return wants_aim()
		&"slide":
			return mounted or can_slide
		&"spell_a":
			return not mounted or Kit.spell_id(who, false) != "frostline"
	return true


## A rifle, a crossbow, or something to raise in front of oneself. A gust launcher is fired from the hip; a bow or a staff aims while it is drawn.
func wants_aim() -> bool:
	return arm.is_empty() or arm.how in ["melee", "bolt"] or arm.how == "hit" and not arm.auto


func _open_to(choice: StringName) -> bool:
	match choice:
		&"danger", &"look", &"gather":
			return in_party
		&"angel":
			return can_angel and not mounted
	return true


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventScreenTouch:
		var at: Vector2 = get_global_transform_with_canvas().affine_inverse() * event.position
		if event.pressed and not event.canceled:
			_begin(event.index, at)
		else:
			_end(event.index, event.canceled)
		get_viewport().set_input_as_handled()
	elif event is InputEventScreenDrag and not _fingers.has(event.index):
		# A page has closed, or they are on their feet again, and the thumb never left the glass: it holds the stick from here.
		var at: Vector2 = get_global_transform_with_canvas().affine_inverse() * event.position
		if _side(at).x < size.x * 0.42 and not _on_button(at):
			_begin(event.index, at)
			get_viewport().set_input_as_handled()
	elif event is InputEventScreenDrag:
		var f: Dictionary = _fingers[event.index]
		var at: Vector2 = get_global_transform_with_canvas().affine_inverse() * event.position
		if f.kind == "stick":
			var off: Vector2 = at - f.origin
			if off.length() > STICK_RADIUS * 1.25:  # the base follows a thumb that wanders
				f.origin = at - off.normalized() * STICK_RADIUS * 1.25
				off = at - f.origin
			var far := minf(off.length() / STICK_RADIUS, 1.0)
			stick = off.normalized() * maxf(far - DEAD, 0.0) / (1.0 - DEAD)  # from nothing, without a jump
		elif f.kind == "look" or (f.name == &"fire" and not _looking()):
			_look += (at - f.last) * scale.x  # only fire doubles as look, to keep tracking a target
		f.last = at
		get_viewport().set_input_as_handled()


func _on_button(at: Vector2) -> bool:
	return not _meant(at).is_empty()


## The button under a finger, or the nearest one it only just missed.
func _meant(at: Vector2) -> Array:
	var best := []
	var least := NEAR_MISS
	for b: Array in BUTTONS:
		var past: float = at.distance_to(centre(b)) - b[2]
		if _available(b[0]) and past < least:
			least = past
			best = b
	return best


func _looking() -> bool:
	for f: Dictionary in _fingers.values():
		if f.kind == "look":
			return true
	return false


func _begin(index: int, at: Vector2) -> void:
	for f: Dictionary in _fingers.values():
		if f.kind == "tools" and f.held >= HOLD and _side(at).x > size.x * 0.42:
			return
	var b := _meant(at)
	if not b.is_empty():
		for f: Dictionary in _fingers.values():
			if f.name == b[0]:
				return
		if b[0] == &"tools":
			pressed.emit()
			_fingers[index] = {"kind": "tools", "origin": centre(b), "last": at, "bit": 0, "name": b[0], "held": 0.0}
			return
		if b[0] == &"aim" and aim_toggle:
			_aim_on = not _aim_on
		pressed.emit()
		_fingers[index] = {"kind": "button", "origin": at, "last": at, "bit": b[3], "name": b[0], "held": 0.0, "flew": flying, "done": false}
		_taps |= b[3] if b[0] != &"aim" else 0
		_refresh()
		return
	if _side(at).x < size.x * 0.42:
		for f: Dictionary in _fingers.values():
			if f.kind == "stick":
				return
		_fingers[index] = {"kind": "stick", "origin": at, "last": at, "bit": 0, "name": &""}
	else:
		for f: Dictionary in _fingers.values():
			if f.kind == "look" or f.name == &"fire":
				return
		_fingers[index] = {"kind": "look", "origin": at, "last": at, "bit": 0, "name": &""}


func _end(index: int, canceled := false) -> void:
	if _fingers.has(index):
		var f: Dictionary = _fingers[index]
		if f.kind == "stick":
			stick = Vector2.ZERO
		elif f.kind == "tools" and not canceled:
			match _chosen(f):
				&"":
					pass
				&"sight":
					if sight_wait <= 0.0:
						ui_action.emit(&"sight")
				&"lantern":
					_taps |= Config.B_LANTERN
				&"angel":
					_taps |= Config.B_ANGEL
				var mark:
					ui_action.emit(StringName("ping_" + mark))
		_fingers.erase(index)
		_refresh()


## Which of them a held finger is on. Sliding off all of them cancels.
func _chosen(f: Dictionary) -> StringName:
	if f.held < HOLD:
		return &"sight"
	for c: Array in CHOICES:
		if _open_to(c[0]) and f.last.distance_to(f.origin + _flip(c[1])) < 44.0:
			return c[0]
	return &""


func _flip(v: Vector2) -> Vector2:
	return Vector2(-v.x, v.y) if Prefs.on("left_handed") else v


func _process(delta: float) -> void:
	if not visible:
		return
	Look.fit(self, Look.touch_scale(get_viewport_rect().size))
	modulate.a = maxf(Prefs.num("hud_opacity"), 0.35)
	for f: Dictionary in _fingers.values():
		if f.kind == "tools":
			f.held += delta
		elif f.name == &"jump":
			_wings(f, delta)
	if _aim_on and not wants_aim():
		_aim_on = false
		_refresh()
	queue_redraw()


## Everything that goes up is on one button: tap to jump, hold on in the air and the wings open, tap to beat them, hold to put them away.
func _wings(f: Dictionary, delta: float) -> void:
	if not mounted and InputHub.wings_by_jump(f, delta, aloft, flying):
		_taps |= Config.B_WINGS


func _refresh() -> void:
	buttons = 0
	for f: Dictionary in _fingers.values():
		if not (f.name == &"aim" and aim_toggle):
			buttons |= f.bit
	if _aim_on or arm.get("how") == "draw" and buttons & Config.B_FIRE:
		buttons |= Config.B_AIM


func _draw() -> void:
	_pen.begin(self)
	var held := {}
	var choosing := false
	for f: Dictionary in _fingers.values():
		if f.kind == "stick":
			held = f
		elif f.kind == "tools" and f.held >= HOLD:
			choosing = true
	var base: Vector2 = held.origin if not held.is_empty() else _side(Vector2(150 + (inset.z if Prefs.on("left_handed") else inset.x), size.y - 150 - inset.w))
	var a := 1.0 if not held.is_empty() else 0.6
	_pen.draw_circle(base, STICK_RADIUS, Color(Look.INK, 0.5 * a))
	_pen.draw_arc(base, STICK_RADIUS, 0, TAU, 64, Color(Look.IVORY, 0.55 * a), 1.5, true)
	for i in 4:
		var d := Vector2.UP.rotated(i * PI * 0.5)
		var tip := base + d * (STICK_RADIUS - 11.0)
		_pen.draw_colored_polygon(PackedVector2Array([tip + d * 5.0, tip + d.orthogonal() * 5.0 - d * 2.0, tip - d.orthogonal() * 5.0 - d * 2.0]), Color(Look.IVORY, 0.55 * a))
	_pen.draw_circle(base + stick * STICK_RADIUS, 29.0, Color(Look.IVORY, 0.8 * a))
	if stick.length() > 0.96:
		_pen.draw_arc(base, STICK_RADIUS + 5.0, stick.angle() - 0.5, stick.angle() + 0.5, 20, Look.AMBER, 3.0, true)
	for b: Array in BUTTONS:
		if not _available(b[0]) or (choosing and not b[0] in [&"tools", &"fire", &"jump"]):
			continue
		var down: bool = b[3] != 0 and buttons & b[3] != 0
		var at := centre(b)
		var r: float = b[2] * (0.94 if down else 1.0)
		if b[0] in [&"spell_a", &"spell_b"]:
			Hud.spell(_pen, at, r, who, b[0] == &"spell_b", cast, cast_of, breath, 1.0, down)
			continue
		if b[0] == &"fire":
			_pen.draw_circle(at, r, Color(Look.BLOOD if down else Look.CRIMSON, 0.72 if down else Look.solid(0.52)))
			_pen.draw_arc(at, r, 0, TAU, 64, Color(Look.IVORY, 0.7), 2.0, true)
			_pen.draw_arc(at, r - 5.0, 0, TAU, 64, Color(Look.BLOOD, 0.8), 1.5, true)
		else:
			_pen.draw_circle(at, r, Color(Look.SLATE.lerp(Look.GLACIER, 0.5), 0.75) if down else Color(Look.INK, Look.solid(0.5)))
			_pen.draw_arc(at, r, 0, TAU, 48, Look.AMBER if down else Color(Look.IVORY, 0.5), 1.5, true)
		var icon: StringName = b[0]
		var ink := Look.IVORY
		if icon == &"slide" and mounted:
			icon = &"dismount"
		elif icon == &"dash" and mounted:
			icon = &"ward"
			if guarded > 0.0:
				ink = Color(Look.IVORY, 0.45)
				_pen.draw_arc(at, r, -PI * 0.5, -PI * 0.5 + TAU * (1.0 - guarded), 48, Look.AMBER, 3.0, true)
		elif icon == &"jump" and aloft and not mounted:
			icon = &"wings"
		elif icon == &"tools":
			icon = &"sight"
			if sight_wait > 0.0:
				ink = Color(Look.IVORY, 0.45)
				_pen.draw_arc(at, r, -PI * 0.5, -PI * 0.5 + TAU * (1.0 - clampf(sight_wait / 12.0, 0.0, 1.0)), 48, Look.AMBER, 3.0, true)
			for i in 3:  # there is more under it
				_pen.draw_circle(at + Vector2((i - 1) * 8.0, r * 0.66), 2.0, Color(Look.IVORY, 0.7))
		Icons.draw(_pen, icon, at, r * 0.48, ink)
	for f: Dictionary in _fingers.values():
		if f.kind == "tools" and f.held >= HOLD:
			var kind := _chosen(f)
			for c: Array in CHOICES:
				if not _open_to(c[0]):
					continue
				var named: Array = NAMES[c[0]] if NAMES.has(c[0]) else Hud.PINGS[c[0]]
				var at: Vector2 = f.origin + _flip(c[1])
				_pen.draw_circle(at, 34.0, Color(Look.SLATE, 0.9))
				_pen.draw_arc(at, 34.0, 0, TAU, 48, Look.AMBER if c[0] == kind else Color(Look.IVORY, 0.5), 3.0 if c[0] == kind else 1.5, true)
				Icons.draw(_pen, StringName(named[0]), at, 15.0, Look.BLOOD.lightened(0.25) if c[0] == &"danger" else Look.IVORY)
				var words := tr(named[1])
				var w := Look.sans_bold.get_string_size(words, 0, -1, 14).x
				_pen.draw_string_outline(Look.sans_bold, at + Vector2(-w * 0.5, 50), words, 0, -1, 14, 5, Color(Look.INK, 0.8))
				_pen.draw_string(Look.sans_bold, at + Vector2(-w * 0.5, 50), words, 0, -1, 14, Look.IVORY)
	_pen.flush()
