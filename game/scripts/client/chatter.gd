class_name Chatter
extends Control
## Written words between players while the game goes on: the last few lines in the corner, and a line to write on when it is asked for.

signal say(to: int, text: String)
signal opened
signal closed

const LINE := 160
const QUICK := ["Meet me here", "Something isn't right", "Stay together", "I need help"]
const LINGER := 9.0

var lines: Array[Array] = []  # [name, words, private, seconds left]
var people := {}  # id -> name of everybody else
var writing := false
var inset := Vector4.ZERO
var touch := false
var caption := Rect2()  # the spoken line at the foot of the screen; ours stand above it
var beside := 34.0  # room for the stick, while there is one
var ceiling := 0.0  # and below what is written at the top
var _box: PanelContainer
var _edit: LineEdit
var _to := -1
var _whom: Button


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE


func heard(who: String, words: String, private: bool) -> void:
	lines.append([who, words, private, LINGER])
	if lines.size() > 60:
		lines.pop_front()


func open() -> void:
	if writing:
		return
	writing = true
	_box = Look.sheet(Vector2(14, 12))
	add_child(_box)
	_box.set_anchors_and_offsets_preset(PRESET_CENTER_TOP if touch else PRESET_BOTTOM_LEFT)
	_box.grow_vertical = GROW_DIRECTION_END if touch else GROW_DIRECTION_BEGIN
	_box.grow_horizontal = GROW_DIRECTION_BOTH if touch else GROW_DIRECTION_END
	if touch:  # above the keyboard that is about to come up
		_box.offset_top = 14 + inset.y
	else:
		_box.offset_left = 26
		_box.offset_bottom = -76
	var col := Look.column(8)
	_box.add_child(col)
	var quick := Look.row(6)
	col.add_child(quick)
	for q: String in QUICK:
		var b := Look.button(q, func() -> void: _send(tr(q)))
		Look.dress(b, false, Vector2(12, 3))
		b.custom_minimum_size.y = maxf(38, Look.finger)
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_font_override("font", Look.sans)
		b.add_theme_font_size_override("font_size", 14)
		quick.add_child(b)
	var r := Look.row(8)
	col.add_child(r)
	_whom = Look.button("", _next_person)
	Look.dress(_whom, false, Vector2(12, 4))
	_whom.custom_minimum_size = Vector2(118, maxf(44, Look.finger))
	_whom.focus_mode = Control.FOCUS_NONE
	_whom.add_theme_font_override("font", Look.sans_bold)
	_whom.add_theme_font_size_override("font_size", 14)
	r.add_child(_whom)
	if not people.has(_to):
		_to = -1
	_name_person()
	_edit = LineEdit.new()
	_edit.max_length = LINE
	_edit.placeholder_text = "Message…"
	_edit.custom_minimum_size = Vector2(390, 44)
	_edit.add_theme_font_override("font", Look.sans)
	_edit.add_theme_font_size_override("font_size", 17)
	_edit.add_theme_color_override("font_color", Look.IVORY)
	_edit.add_theme_stylebox_override("normal", Look.box(Color(Look.INK, 0.6), 6, Vector2(14, 6), Color(Look.IVORY, 0.28)))
	_edit.add_theme_stylebox_override("focus", Look.box(Color.TRANSPARENT, 6, Vector2(14, 6), Look.AMBER, 2))
	_edit.text_submitted.connect(func(t: String) -> void: _send(t))
	r.add_child(_edit)
	var shut := Look.button("", close)
	Look.dress(shut, false, Vector2(4, 4))
	shut.custom_minimum_size = Vector2.ONE * maxf(44, Look.finger)
	shut.draw.connect(func() -> void: Icons.draw(shut, &"cross", shut.size * 0.5, 8, Look.IVORY))
	r.add_child(shut)
	_edit.grab_focus()
	opened.emit()


## How far down the line to write on reaches from the top, where a finger types.
func foot() -> float:
	return _box.position.y + _box.size.y if writing and touch else 0.0


func close() -> void:
	if not writing:
		return
	writing = false
	_box.queue_free()
	DisplayServer.virtual_keyboard_hide()
	closed.emit()


func _input(event: InputEvent) -> void:
	if writing and event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		close()


## Everybody, then each of the others in turn.
func _next_person() -> void:
	var ids: Array = [-1] + people.keys()
	_to = ids[(ids.find(_to) + 1) % ids.size()]
	_name_person()
	_edit.grab_focus()


func _name_person() -> void:
	_whom.text = tr("Everyone") if _to < 0 else tr("Only %s") % people[_to]


func _send(text: String) -> void:
	if text.strip_edges() != "":
		say.emit(_to, text)
	close()


func _process(delta: float) -> void:
	for l in lines:
		l[3] = maxf(l[3] - delta, 0.0)
	if writing and not touch:
		_box.offset_bottom = -76.0 if not caption.has_area() else minf(-76.0, caption.position.y - 16.0 - size.y)
		_box.offset_top = _box.offset_bottom
	queue_redraw()


func _draw() -> void:
	if not Prefs.on("chat"):
		return
	var shown := lines.filter(func(l: Array) -> bool: return l[3] > 0.0 or writing)
	var left := beside + inset.x
	if touch and Prefs.on("left_handed"):
		left = size.x - inset.z - beside - 330.0
	var y := size.y - (96.0 if touch else 190.0) - inset.w
	if writing and not touch:
		y = _box.position.y - 20.0
	elif caption.has_area() and caption.position.x < left + 342.0 and caption.end.x > left - 12.0:
		y = minf(y, caption.position.y - 16.0)
	for i in range(shown.size() - 1, maxi(shown.size() - 6, -1), -1):
		var l: Array = shown[i]
		var a := 1.0 if writing else clampf(l[3], 0.0, 1.0)
		var by: String = l[0] + (" (" + tr("only you") + ")" if l[2] else "") + ":  "
		var wide := 330.0
		var tall := Look.sans.get_multiline_string_size(by + l[1], 0, wide, 15).y
		var at := Vector2(left, y - tall)
		if i < shown.size() - 1 and at.y - 6.0 < ceiling:
			break
		var w := minf(Look.sans.get_string_size(by + l[1], 0, -1, 15).x, wide)
		draw_style_box(Look.plate(Color(Look.INK, 0.66 * a), 12), Rect2(at - Vector2(12, 6), Vector2(w + 24, tall + 12)))
		draw_multiline_string(Look.sans, at + Vector2(0, Look.sans.get_ascent(15)), by + l[1], 0, wide, 15, -1, Color(Look.IVORY, a))
		draw_string(Look.sans, at + Vector2(0, Look.sans.get_ascent(15)), by, 0, -1, 15, Color(Look.GLACIER if not l[2] else Look.AMBER, a))
		y -= tall + 18.0
