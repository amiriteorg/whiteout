class_name SettingsPane
extends Control
## The menu: where to go on the left, one page of choices on the right. Everything takes effect as it is touched.

signal back
signal leave
signal changed(key: String)

const PAGES := [["Controls", &"pad"], ["Graphics", &"screen"], ["Audio", &"voice"], ["Accessibility", &"reach"], ["Help", &"book"]]

var touch := false
var room := ""  # to read out to friends
var hosting := false
var playing := true
var others := {}  # id -> [name, muted]
var mute: Callable
var _page := "Controls"
var _right: VBoxContainer
var _tabs: Array[Button] = []


class Switch:
	extends Button

	func _init(on: bool) -> void:
		toggle_mode = true
		button_pressed = on
		custom_minimum_size = Vector2(66, maxf(44, Look.finger))
		for state in ["normal", "hover", "pressed", "hover_pressed", "focus"]:
			add_theme_stylebox_override(state, StyleBoxEmpty.new())
		toggled.connect(func(_on: bool) -> void: queue_redraw())

	func _draw() -> void:
		var box := Rect2(3, size.y * 0.5 - 15, 60, 30)
		draw_style_box(Look.plate(Color(Look.AMBER, 0.65) if button_pressed else Color(Look.INK, 0.6), 15, Look.AMBER if button_pressed else Color(Look.IVORY, 0.5)), box)
		draw_circle(Vector2(box.end.x - 15 if button_pressed else box.position.x + 15, size.y * 0.5), 10.5, Look.IVORY if button_pressed else Color(Look.IVORY, 0.75))
		if has_focus():
			draw_style_box(Look.plate(Color.TRANSPARENT, 18, Look.AMBER, 2), box.grow(4))


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	centre.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(centre)
	var sheet := Look.sheet(Vector2.ZERO)
	centre.add_child(sheet)
	var across := Look.row(0)
	sheet.add_child(across)
	var tall := minf(size.y - 32.0, 640.0)

	var side := MarginContainer.new()
	for m in ["left", "right"]:
		side.add_theme_constant_override("margin_" + m, 18)
	side.add_theme_constant_override("margin_top", 20)
	side.add_theme_constant_override("margin_bottom", 16)
	side.custom_minimum_size = Vector2(250, tall)
	across.add_child(side)
	var nav := Look.column(4)
	side.add_child(nav)
	nav.add_child(_wordmark())
	nav.add_child(Look.rule())
	nav.add_child(_tab("Resume" if playing else "Back", &"play" if playing else &"back", func() -> void: back.emit()))
	for p: Array in PAGES:
		var b := _tab(p[0], p[1], func() -> void: show_page(p[0]))
		b.toggle_mode = true
		b.set_meta(&"page", p[0])
		_tabs.append(b)
		nav.add_child(b)
	var gap := Control.new()
	gap.size_flags_vertical = SIZE_EXPAND_FILL
	nav.add_child(gap)
	if playing:
		nav.add_child(Look.rule())
		var out := _tab("Leave game", &"leave", func() -> void: leave.emit())
		out.modulate = Color("ff9a8d")
		nav.add_child(out)

	var line := Look.rule()
	line.custom_minimum_size = Vector2(1, 0)
	across.add_child(line)
	var body := MarginContainer.new()
	for m in ["left", "right"]:
		body.add_theme_constant_override("margin_" + m, 26)
	body.add_theme_constant_override("margin_top", 18)
	body.add_theme_constant_override("margin_bottom", 16)
	body.custom_minimum_size = Vector2(minf(size.x - 330.0, 680.0), tall)
	across.add_child(body)
	_right = Look.column(10)
	body.add_child(_right)
	show_page(_page)
	(_tabs[0] as Button).grab_focus()


func _wordmark() -> Control:
	var v := Look.column(0)
	var mark := Look.icon(&"peaks", 22, Look.IVORY)
	mark.size_flags_horizontal = SIZE_SHRINK_CENTER
	v.add_child(mark)
	var l := Look.label("WHITEOUT", Look.spaced(), 25, Look.IVORY)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(l)
	return v


func _tab(text: String, icon: StringName, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.custom_minimum_size.y = 60 if touch else 50
	b.add_theme_font_override("font", Look.serif)
	b.add_theme_font_size_override("font_size", 22)
	var margin := Vector2(52, 6)
	b.add_theme_stylebox_override("normal", Look.box(Color.TRANSPARENT, 4, margin))
	b.add_theme_stylebox_override("hover", Look.box(Color(Look.IVORY, 0.07), 4, margin))
	var lit := Look.box(Color(Look.AMBER, 0.3), 2, margin, Look.AMBER)
	lit.set_border_width_all(0)
	lit.border_width_left = 4
	b.add_theme_stylebox_override("pressed", lit)
	b.add_theme_stylebox_override("hover_pressed", lit)
	b.add_theme_stylebox_override("focus", Look.box(Color.TRANSPARENT, 4, margin, Color(Look.AMBER, 0.8)))
	for c in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(c, Look.IVORY)
	b.draw.connect(func() -> void: Icons.draw(b, icon, Vector2(26, b.size.y * 0.5), 10, Look.IVORY))
	b.pressed.connect(action)
	return b


func show_page(which: String) -> void:
	_page = which
	for b in _tabs:
		b.set_pressed_no_signal(b.get_meta(&"page") == which)
	for c in _right.get_children():
		c.queue_free()
	var head := Look.column(0)
	var small := Look.label("Settings", Look.spaced(), 16, Look.AMBER)
	small.uppercase = true
	head.add_child(small)
	head.add_child(Look.label(which, Look.serif, 36, Look.IVORY))
	_right.add_child(head)
	_right.add_child(Look.rule())
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_vertical = SIZE_EXPAND_FILL
	scroll.follow_focus = true
	_right.add_child(scroll)
	var list := Look.column(8)
	list.size_flags_horizontal = SIZE_EXPAND_FILL
	var beside := MarginContainer.new()  # room for the bar
	beside.size_flags_horizontal = SIZE_EXPAND_FILL
	beside.add_theme_constant_override("margin_right", 14)
	beside.add_child(list)
	scroll.add_child(beside)
	var phone := touch and size.y <= 640.0
	match which:
		"Controls":
			_slider(list, "Look speed", &"aim", "sensitivity", 0.3, 2.5)
			var tips := Switch.new(Hud.tips_on())
			tips.toggled.connect(func(on: bool) -> void: Hud.remember("enabled", on))
			_row(list, "First steps", &"book").add_child(tips)
			_switch(list, "Invert vertical look", &"swap", "invert_y")
			_switch(list, "Aim assist for touch and controller", &"fire", "aim_help")
			if touch:
				_switch(list, "Left-handed layout", &"hand", "left_handed")
			if phone and not OS.has_feature("web"):  # nothing else shakes
				_switch(list, "Vibration", &"bolt", "buzz")
			_choice(list, "Language", &"globe", "language", [["en", "English"], ["da", "Dansk"]], Prefs.language())
		"Graphics":
			_choice(list, "Detail", &"screen", "quality", [[0, "Automatic"], [1, "Best"], [2, "Medium"], [4, "Light"]])
			if not phone:  # on a phone everything is as small as a finger allows already
				_slider(list, "HUD size", &"letters", "hud_scale", 0.8, 1.1 if touch else 1.3)
			_slider(list, "HUD opacity", &"half", "hud_opacity", 0.4, 1.0)
			_switch(list, "Round map in the corner", &"map", "round_map")
		"Audio":
			_slider(list, "Music", &"note", "music", 0.0, 1.0)
			_slider(list, "Sounds", &"voice", "sounds", 0.0, 1.0)
			_slider(list, "Wind and forest", &"tree", "ambience", 0.0, 1.0)
			if not others.is_empty():
				_say(list, "Switch somebody off to hide what they write and point at.")
			_people(list)
		"Accessibility":
			_slider(list, "Subtitle size", &"letters", "subtitles", 0.8, 1.5)
			_switch(list, "Speaker names", &"person", "speakers")
			_switch(list, "High contrast HUD", &"half", "contrast")
			_switch(list, "Reduce motion", &"motion", "steady")
			_slider(list, "Camera shake", &"camera", "shake", 0.0, 1.0)
			_choice(list, "Blood effects", &"drop", "blood", [[0, "None"], [1, "Reduced"], [2, "Full"]])
			_switch(list, "Text chat", &"chat", "chat")
		"Help":
			_help(list)


func _row(list: Control, text: String, icon: StringName) -> HBoxContainer:
	var plate := PanelContainer.new()
	plate.add_theme_stylebox_override("panel", Look.box(Color(Look.INK, 0.35), 6, Vector2(16, 1), Color(Look.IVORY, 0.12)))
	plate.custom_minimum_size.y = 62 if touch else 48
	list.add_child(plate)
	var r := Look.row(14)
	plate.add_child(r)
	var mark := Look.icon(icon, 19)
	mark.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(mark)
	var l := Look.label(text, Look.sans, 17, Look.IVORY)
	l.size_flags_horizontal = SIZE_EXPAND_FILL
	l.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(l)
	return r


func _keep(key: String, value: Variant) -> void:
	Prefs.choose(key, value)
	changed.emit(key)


func _slider(list: Control, text: String, icon: StringName, key: String, low: float, high: float) -> void:
	var r := _row(list, text, icon)
	var s := HSlider.new()
	s.min_value = low
	s.max_value = high
	s.step = 0.05
	s.value = Prefs.num(key)
	s.custom_minimum_size = Vector2(230, 60 if touch else 40)
	s.size_flags_vertical = SIZE_SHRINK_CENTER
	var track := Look.box(Color(Look.IVORY, 0.3), 2, Vector2.ZERO)
	track.content_margin_top = 2
	track.content_margin_bottom = 2
	s.add_theme_stylebox_override("slider", track)
	s.add_theme_stylebox_override("grabber_area", Look.box(Look.AMBER, 2, Vector2.ZERO))
	s.add_theme_stylebox_override("grabber_area_highlight", Look.box(Look.AMBER.lightened(0.2), 2, Vector2.ZERO))
	for n in ["grabber", "grabber_highlight", "grabber_disabled"]:
		s.add_theme_icon_override(n, _knob())
	r.add_child(s)
	var shown := Look.label("%d%%" % roundi(s.value * 100), Look.sans, 15, Look.IVORY)
	shown.custom_minimum_size.x = 52
	shown.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	shown.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(shown)
	s.value_changed.connect(func(v: float) -> void:
		shown.text = "%d%%" % roundi(v * 100)
		_keep(key, v))


static var _knob_image: Texture2D


static func _knob() -> Texture2D:
	if _knob_image == null:
		var image := Image.create_empty(24, 24, false, Image.FORMAT_RGBA8)
		for x in 24:
			for y in 24:
				image.set_pixel(x, y, Color(Look.IVORY, clampf(10.5 - Vector2(x - 11.5, y - 11.5).length(), 0.0, 1.0)))
		_knob_image = ImageTexture.create_from_image(image)
	return _knob_image


func _switch(list: Control, text: String, icon: StringName, key: String) -> void:
	var s := Switch.new(Prefs.on(key))
	_row(list, text, icon).add_child(s)
	s.toggled.connect(func(on: bool) -> void: _keep(key, on))


func _choice(list: Control, text: String, icon: StringName, key: String, choices: Array, now: Variant = null) -> void:
	var r := _row(list, text, icon)
	var group := ButtonGroup.new()
	var strip := Look.row(4)
	strip.size_flags_vertical = SIZE_SHRINK_CENTER
	r.add_child(strip)
	for c: Array in choices:
		var b := Look.button(c[1], func() -> void:
			_keep(key, c[0])
			if key == "language":
				show_page.call_deferred(_page))
		Look.dress(b, false, Vector2(14, 4))
		b.add_theme_font_override("font", Look.sans)
		b.add_theme_font_size_override("font_size", 15)
		b.custom_minimum_size = Vector2(Look.finger, 60 if touch else 40)
		b.toggle_mode = true
		b.button_group = group
		b.button_pressed = c[0] == (now if now != null else Prefs.values[key])
		strip.add_child(b)


func _say(list: Control, text: String) -> void:
	list.add_child(Look.paragraph(text, Look.sans, 14, Color(Look.IVORY, 0.8), 380))


## Everyone else, each with a switch: one tap and they are quiet for you.
func _people(list: Control) -> void:
	for id: int in others:
		var s := Switch.new(not others[id][1])
		_row(list, others[id][0], &"person").add_child(s)
		s.toggled.connect(func(on: bool) -> void:
			others[id][1] = not on
			mute.call(id, not on))


func _help(list: Control) -> void:
	if room != "":
		var r := _row(list, "Room code", &"house")
		r.add_child(Look.label(Look.room_code(room), Look.sans_bold, 30, Look.AMBER))
		if hosting:
			_say(list, "Friends on the same Wi-Fi join with this code. Keep this device awake: the game runs on it.")
	var lines := [["Move, look", "WASD, mouse"], ["Fire, aim or guard", "Left, right button"], ["Counterattack", "Fire while guarding"], ["Dive with a blade", "Fire high in the air"], ["Jump, again in the air, then fly", "Space"], ["Fly", "F"], ["Dash, hold to wind-run", "Q"],
		["Slide, get off", "C"], ["Riding: be protected", "Q"], ["Sprint", "Shift"], ["Your two spells", "1, 2"], ["Lantern", "L"], ["Swap weapon, reload", "X, R"], ["Echo Sight", "V"], ["Examine, talk, ride, open", "E"],
		["Evidence", "Tab"], ["Map", "M"], ["Point at something, hold to choose", "G"], ["Write to the others", "Enter"], ["Swap shoulder", "T"], ["Lie down, make a snow angel", "B"]]
	if touch:
		lines = [["Move", "Push the stick far to sprint"], ["Look", "Swipe on the other side"], ["Fly", "Hold jump, then tap to flap"], ["Dash", "Hold to wind-run"], ["Fire and aim", "Hold fire and drag"], ["Counterattack", "Fire while guarding"], ["Dive with a blade", "Fire high in the air"],
			["Echo Sight", "Tap the eye"], ["Point, lantern, snow angel", "Hold the eye"], ["Get off a mount", "The slide button"], ["Riding: be protected", "The shield button"], ["Map, evidence, chat", "Top left" if Prefs.on("left_handed") else "Top right"]]
	if not Input.get_connected_joypads().is_empty():
		lines = [["Move", "Left stick, all the way to sprint"], ["Jump, fly", "%s, hold it in the air", "A"], ["Flap, fold your wings", "%s, hold it", "A"], ["Dash, get off a mount", "%s", "B"], ["Slide", "Press the left stick"], ["Riding: be protected", "Press the left stick"],
			["Fire, aim or guard", "%s, %s", "RT", "LT"], ["Your two spells", "%s, %s", "LB", "RB"], ["Examine, talk, ride, or reload", "%s", "X"], ["Swap weapon", "%s", "Y"],
			["Echo Sight", "D-pad up"], ["Lantern, snow angel", "D-pad down, hold it"], ["Danger, gather here", "D-pad left, right"], ["Point at something", "Press the right stick"], ["Map, evidence", "View button"]]
		for l: Array in lines:
			l[1] = tr(l[1]) % l.slice(2).map(func(b: String) -> String: return PadNames.word(b)) if l.size() > 2 else l[1]
	for l: Array in lines:
		var r := Look.row(20)
		var what := Look.label(l[0], Look.sans, 16, Color(Look.IVORY, 0.85))
		what.size_flags_horizontal = SIZE_EXPAND_FILL
		r.add_child(what)
		var binding := Look.label(l[1], Look.sans_bold, 16, Look.IVORY)
		if not touch and l[1].length() == 1:
			binding.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		r.add_child(binding)
		list.add_child(r)
		list.add_child(Look.rule(Color(Look.IVORY, 0.1)))
