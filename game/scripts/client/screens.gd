class_name Screens
extends Control
## Everything the player reads or chooses. Opening one releases the controls; the world keeps going behind it.

signal play_alone(who: String, look: int)
signal host(who: String, look: int)
signal join(who: String, look: int, code: String)
signal act(target: String, action: String, arg: String)
signal closed
signal leave

const CHARACTERS := [
	["scout", "Kira", "Scout. Red coat, never still"], ["tracker", "Eli", "Cartographer. Draws what others miss"],
	["courier", "Boden", "Mechanic. Big hands, careful work"], ["ranger", "Silva", "Guide. Knows when to turn back"],
]
const CATEGORY := {"identity": "Who he was meeting", "motive": "Why", "contradiction": "A story that doesn't fit", "corroboration": "Proof",
	"cleared": "Explains someone's night"}

var can_host := false
var web := false
var touch := false
var facts := {}  # id -> fact fields
var fact_order: Array[String] = []
var settings := {"invert_y": false, "steady": false, "sensitivity": 1.0, "music": 0.8, "quality": 0}
var current := ""
var _root: Control
var _look_index := 0
var _name := ""
var _code := ""
var _status: Label
var _choice := {"suspect": "", "motive": "", "evidence": {}}
var _board := {}
var _console := ""
var _answered := ""  # the proposal this player has already voted on


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE


func is_open() -> bool:
	return current != ""


func close() -> void:
	if _root != null:
		_root.queue_free()
		_root = null
	if current != "":
		current = ""
		closed.emit()


func _open(which: String, scrim := 0.0) -> Control:
	if _root != null:
		_root.queue_free()
	current = which
	_root = Control.new()
	_root.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	_root.mouse_filter = MOUSE_FILTER_STOP
	add_child(_root)
	if scrim > 0.0:
		var shade := ColorRect.new()
		shade.color = Color(0.10, 0.13, 0.22, scrim)
		shade.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		shade.mouse_filter = MOUSE_FILTER_IGNORE
		_root.add_child(shade)
	_root.modulate.a = 0.0
	create_tween().tween_property(_root, "modulate:a", 1.0, 0.16)
	return _root


func _centre(child: Control) -> void:
	var c := CenterContainer.new()
	c.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	c.mouse_filter = MOUSE_FILTER_IGNORE
	_root.add_child(c)
	c.add_child(child)


# --- title --------------------------------------------------------------------------------------------------------

func title(who: String, code: String, message := "") -> void:
	_name = who
	_code = code
	var root := _open("title")
	var shade := TextureRect.new()
	var gradient := Gradient.new()
	gradient.set_color(0, Color(0.13, 0.17, 0.29, 0.78))
	gradient.set_color(1, Color(0.13, 0.17, 0.29, 0.0))
	var texture := GradientTexture2D.new()
	texture.gradient = gradient
	texture.width = 64
	texture.height = 4
	shade.texture = texture
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.stretch_mode = TextureRect.STRETCH_SCALE
	shade.set_anchors_and_offsets_preset(PRESET_LEFT_WIDE)
	shade.set_anchor(SIDE_RIGHT, 0.62, true)
	shade.mouse_filter = MOUSE_FILTER_IGNORE
	root.add_child(shade)
	var col := Look.column(14)
	col.set_anchors_and_offsets_preset(PRESET_CENTER_LEFT)
	col.grow_vertical = GROW_DIRECTION_BOTH
	col.offset_left = 72
	col.custom_minimum_size.x = 430
	root.add_child(col)
	var name_label := Look.label("Whiteout", Look.serif, 84, Look.SUN)
	col.add_child(name_label)
	col.add_child(Look.paragraph("Aksel went out on the ice and didn't come back. One of four people knows why.", Look.serif_italic, 23, Look.PORCELAIN, 430))
	col.add_child(_gap(8))

	var who_edit := _field(_name, "Your name", 14)
	who_edit.text_changed.connect(func(t: String) -> void: _name = t)
	col.add_child(who_edit)

	var picks := Look.row(8)
	var caption := Look.label(CHARACTERS[_look_index][2], Look.sans, 17, Color(Look.PORCELAIN, 0.85))
	var buttons: Array[Button] = []
	for i in CHARACTERS.size():
		var b := Look.button(CHARACTERS[i][1], func() -> void: pass, false, false)
		b.toggle_mode = true
		b.size_flags_horizontal = SIZE_EXPAND_FILL
		b.add_theme_font_size_override("font_size", 17)
		b.add_theme_stylebox_override("pressed", Look.box(Color(Look.SUN, 0.92), 3, Vector2(12, 10)))
		b.add_theme_stylebox_override("normal", Look.box(Color(Color("475673"), 0.66), 3, Vector2(12, 10)))
		b.add_theme_stylebox_override("hover", Look.box(Color(Color("475673"), 0.82), 3, Vector2(12, 10)))
		b.add_theme_color_override("font_pressed_color", Look.CHARCOAL)
		b.add_theme_color_override("font_hover_pressed_color", Look.CHARCOAL)
		buttons.append(b)
		picks.add_child(b)
	for i in buttons.size():
		buttons[i].button_pressed = i == _look_index
		buttons[i].pressed.connect(func() -> void:
			_look_index = i
			caption.text = CHARACTERS[i][2]
			for k in buttons.size():
				buttons[k].set_pressed_no_signal(k == i))
	col.add_child(picks)
	col.add_child(caption)
	col.add_child(_gap(4))

	if can_host:
		var hosting := Look.row(10)
		var alone := Look.button("Play alone", func() -> void: play_alone.emit(_clean(), _look_index), true)
		alone.size_flags_horizontal = SIZE_EXPAND_FILL
		hosting.add_child(alone)
		var party := Look.button("Host for friends", func() -> void: host.emit(_clean(), _look_index), false, false)
		party.size_flags_horizontal = SIZE_EXPAND_FILL
		hosting.add_child(party)
		col.add_child(hosting)
	var join_row := Look.row(10)
	var code_edit := _field(_code, "Room code", 80)
	code_edit.text_changed.connect(func(t: String) -> void: _code = t)
	code_edit.size_flags_horizontal = SIZE_EXPAND_FILL
	join_row.add_child(code_edit)
	join_row.add_child(Look.button("Join", func() -> void: join.emit(_clean(), _look_index, _code.strip_edges()),
		not can_host, false))
	col.add_child(join_row)
	_status = Look.paragraph(message, Look.sans, 17, Color("ffc9b3"), 430)
	col.add_child(_status)


func set_status(text: String) -> void:
	if is_instance_valid(_status):
		_status.text = text


func _clean() -> String:
	return _name.strip_edges() if _name.strip_edges() != "" else CHARACTERS[_look_index][1]


func _gap(height: float) -> Control:
	var c := Control.new()
	c.custom_minimum_size.y = height
	return c


func _field(value: String, hint: String, limit: int) -> LineEdit:
	var e := LineEdit.new()
	e.text = value
	e.placeholder_text = hint
	e.max_length = limit
	e.custom_minimum_size.y = 50
	e.virtual_keyboard_enabled = true
	e.add_theme_font_override("font", Look.sans)
	e.add_theme_font_size_override("font_size", 20)
	e.add_theme_color_override("font_color", Look.CHARCOAL)
	e.add_theme_color_override("font_placeholder_color", Color(Look.CHARCOAL, 0.6))
	e.add_theme_color_override("caret_color", Look.EMBER)
	e.add_theme_stylebox_override("normal", Look.box(Color(Look.SUN, 0.92), 3))
	var focus := Look.box(Color.TRANSPARENT, 3, Vector2(16, 10), Look.EMBER)
	focus.set_border_width_all(2)
	e.add_theme_stylebox_override("focus", focus)
	return e


# --- reading and talking ------------------------------------------------------------------------------------------

func read(heading: String, body: String, category := "", share_id := "") -> void:
	var root := _open("read", 0.35)
	root.gui_input.connect(_dismiss)
	var sheet := Look.sheet()
	var col := Look.column(12)
	sheet.add_child(col)
	if category != "":
		col.add_child(Look.label(CATEGORY.get(category, ""), Look.sans, 16, Look.EMBER))
	col.add_child(Look.label(heading, Look.serif_medium, 32, Look.CHARCOAL))
	col.add_child(Look.paragraph(body, Look.serif, 22, Look.CHARCOAL, 560))
	col.add_child(_gap(4))
	var buttons := Look.row()
	var done := Look.button("Keep it to yourself" if share_id != "" else "Close", close)
	if share_id != "":
		buttons.add_child(Look.button("Show the others", func() -> void:
			act.emit("fact", "share", share_id)
			close(), true))
	buttons.add_child(done)
	col.add_child(buttons)
	_centre(sheet)
	done.grab_focus()


func dialogue(d: Dictionary) -> void:
	var root := _open("dialogue")
	var panel := PanelContainer.new()
	var style := Look.box(Color(0.12, 0.15, 0.24, 0.86), 0, Vector2(72, 24))
	panel.add_theme_stylebox_override("panel", style)
	panel.set_anchors_and_offsets_preset(PRESET_BOTTOM_WIDE)
	panel.grow_vertical = GROW_DIRECTION_BEGIN
	root.add_child(panel)
	var across := Look.row(48)
	panel.add_child(across)
	var said := Look.column(6)
	said.size_flags_horizontal = SIZE_EXPAND_FILL
	said.add_child(Look.label(d.name, Look.sans_bold, 18, Color("e9a58c")))
	var words := Look.paragraph(d.text, Look.serif, 25, Look.SUN, 460)
	words.visible_ratio = 0.0
	said.add_child(words)
	across.add_child(said)
	create_tween().tween_property(words, "visible_ratio", 1.0, clampf(d.text.length() * 0.014, 0.3, 2.4))
	var options := Look.column(8)
	options.custom_minimum_size.x = 430
	for t: Array in d.topics:
		var b := Look.button(t[1], func() -> void: act.emit("npc_" + d.npc, "ask", t[0]), false, false)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.custom_minimum_size.y = 44
		b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		if t[2]:
			b.modulate.a = 0.6
		options.add_child(b)
	var bye := Look.button("Leave", close, false, false)
	bye.alignment = HORIZONTAL_ALIGNMENT_LEFT
	bye.custom_minimum_size.y = 44
	options.add_child(bye)
	across.add_child(options)
	(options.get_child(0) as Button).grab_focus()


# --- evidence -----------------------------------------------------------------------------------------------------

func add_fact(f: Dictionary) -> bool:
	var fresh := not facts.has(f.id)
	facts[f.id] = f
	if fresh:
		fact_order.append(f.id)
	if current == "notebook":
		notebook()
	return fresh


func unshared() -> int:
	return facts.values().filter(func(f: Dictionary) -> bool: return not f.shared).size()


func notebook() -> void:
	var root := _open("notebook", 0.35)
	root.gui_input.connect(_dismiss)
	var sheet := Look.sheet(Vector2(38, 30))
	var col := Look.column(14)
	sheet.add_child(col)
	var head := Look.row()
	var heading := Look.label("What we know", Look.serif_medium, 34, Look.CHARCOAL)
	heading.size_flags_horizontal = SIZE_EXPAND_FILL
	head.add_child(heading)
	var done := Look.button("Close", close)
	head.add_child(done)
	col.add_child(head)
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(820, 430)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	col.add_child(scroll)
	var list := Look.column(22)
	list.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.add_child(list)
	if facts.is_empty():
		list.add_child(Look.paragraph("Nothing yet. Evidence you find is kept here. Only you can see it until you show the others.", Look.serif, 22, Look.CHARCOAL, 760))
	for i in range(fact_order.size() - 1, -1, -1):
		var f: Dictionary = facts[fact_order[i]]
		var item := Look.row(24)
		var text := Look.column(4)
		text.size_flags_horizontal = SIZE_EXPAND_FILL
		text.add_child(Look.label(CATEGORY.get(f.category, ""), Look.sans, 15, Look.EMBER))
		text.add_child(Look.label(f.title, Look.serif_medium, 24, Look.CHARCOAL))
		text.add_child(Look.paragraph(f.text, Look.serif, 19, Color(Look.CHARCOAL, 0.9), 520))
		item.add_child(text)
		if f.shared:
			var shown := Look.label("Everyone knows", Look.sans, 16, Color(Look.CHARCOAL, 0.65))
			shown.size_flags_vertical = SIZE_SHRINK_BEGIN
			item.add_child(shown)
		else:
			var b := Look.button("Show the others", func() -> void: act.emit("fact", "share", f.id), true)
			b.size_flags_vertical = SIZE_SHRINK_BEGIN
			item.add_child(b)
		list.add_child(item)
	_centre(sheet)
	done.grab_focus()


func console(which: String, value: int) -> void:
	_console = which
	var label := "Channel" if which == "console_a" else "Bearing"
	_open("console", 0.2).gui_input.connect(_dismiss)
	var sheet := Look.sheet()
	var col := Look.column(16)
	sheet.add_child(col)
	col.add_child(Look.label("Relay " + label.to_lower(), Look.serif_medium, 30, Look.CHARCOAL))
	var dial := Look.row(6)
	for i in range(1, 10):
		var b := Look.button(str(i), func() -> void:
			act.emit(which, "set", str(i))
			console(which, i), i == value)
		b.custom_minimum_size = Vector2(56, 60)
		dial.add_child(b)
	col.add_child(dial)
	col.add_child(Look.paragraph("Both consoles have to be right at the same time. Someone in the valley will know the numbers.", Look.serif, 19, Look.CHARCOAL, 520))
	col.add_child(Look.button("Step away", close))
	_centre(sheet)
	(dial.get_child(value - 1) as Button).grab_focus()


func board(b: Dictionary) -> void:
	_board = b
	var root := _open("board", 0.4)
	root.gui_input.connect(_dismiss)
	var sheet := Look.sheet(Vector2(38, 28))
	var col := Look.column(12)
	sheet.add_child(col)
	col.add_child(Look.label("Who killed Aksel?", Look.serif_medium, 34, Look.CHARCOAL))
	var across := Look.row(36)
	col.add_child(across)
	var left := Look.column(8)
	left.custom_minimum_size.x = 440
	var people := GridContainer.new()
	people.columns = 2
	people.add_theme_constant_override("h_separation", 8)
	people.add_theme_constant_override("v_separation", 8)
	_options(people, b.suspects, "suspect")
	left.add_child(people)
	left.add_child(_gap(4))
	left.add_child(Look.label("Why?", Look.serif_medium, 22, Look.CHARCOAL))
	_options(left, b.motives, "motive")
	across.add_child(left)
	var right := Look.column(6)
	right.custom_minimum_size.x = 420
	right.add_child(Look.label("What proves it?", Look.serif_medium, 22, Look.CHARCOAL))
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(420, clampf(size.y - 330.0, 200.0, 340.0))
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var list := Look.column(6)
	list.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.add_child(list)
	for id in fact_order:
		var pick := _toggle(facts[id].title, _choice.evidence.has(id))
		pick.toggled.connect(func(on: bool) -> void:
			if on:
				_choice.evidence[id] = true
			else:
				_choice.evidence.erase(id))
		list.add_child(pick)
	right.add_child(scroll)
	across.add_child(right)
	var foot := Look.row()
	var missing := Look.label("", Look.sans, 17, Look.EMBER)
	foot.add_child(Look.button("Put it to the others", func() -> void:
		if _choice.suspect == "" or _choice.motive == "" or _choice.evidence.is_empty():
			missing.text = "Choose who, why, and at least one piece of evidence."
			return
		act.emit("board", "propose", "%s|%s|%s" % [_choice.suspect, _choice.motive, ",".join(_choice.evidence.keys())])
		close(), true))
	foot.add_child(Look.button("Not yet", close))
	foot.add_child(missing)
	col.add_child(foot)
	_centre(sheet)


## A finished vote is forgotten, so the same accusation can be put again later.
func vote_over() -> void:
	_answered = ""
	if current == "vote":
		close()


func _options(into: Control, choices: Dictionary, key: String) -> void:
	var all: Array[Button] = []
	for id: String in choices:
		var b := _toggle(choices[id], _choice[key] == id)
		b.size_flags_horizontal = SIZE_EXPAND_FILL
		b.pressed.connect(func() -> void:
			_choice[key] = id
			for other in all:
				other.set_pressed_no_signal(other == b))
		all.append(b)
		into.add_child(b)


func _toggle(text: String, on: bool) -> Button:
	var b := Look.button(text, func() -> void: pass)
	b.toggle_mode = true
	b.button_pressed = on
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.custom_minimum_size.y = 40
	b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	b.add_theme_font_size_override("font_size", 17)
	b.add_theme_stylebox_override("pressed", Look.box(Look.SPRUCE, 3, Vector2(14, 7)))
	b.add_theme_stylebox_override("normal", Look.box(Color(Look.CHARCOAL, 0.07), 3, Vector2(14, 7)))
	b.add_theme_stylebox_override("hover", Look.box(Color(Look.CHARCOAL, 0.14), 3, Vector2(14, 7)))
	b.add_theme_color_override("font_pressed_color", Look.SUN)
	b.add_theme_color_override("font_hover_pressed_color", Look.SUN)
	return b


func vote(v: Dictionary, mine: bool, by: String) -> void:
	var which := "%s|%s|%s|%s" % [v.by, v.suspect, v.motive, ",".join(v.evidence)]
	if mine or which == _answered:
		return
	_open("vote", 0.3)
	var sheet := Look.sheet()
	var col := Look.column(12)
	sheet.add_child(col)
	col.add_child(Look.label("%s says it was %s" % [by, String(v.suspect).get_slice(",", 0)], Look.serif_medium, 30, Look.CHARCOAL))
	col.add_child(Look.paragraph(v.motive, Look.serif, 21, Look.CHARCOAL, 520))
	var names: Array = v.evidence.map(func(id: String) -> String: return facts[id].title if facts.has(id) else "?")
	col.add_child(Look.paragraph("Evidence: " + ", ".join(names), Look.serif, 19, Look.CHARCOAL, 520))
	var buttons := Look.row()
	buttons.add_child(Look.button("Agree", func() -> void:
		_answered = which
		act.emit("board", "vote", "yes")
		close(), true))
	buttons.add_child(Look.button("Disagree", func() -> void:
		_answered = which
		act.emit("board", "vote", "no")
		close()))
	col.add_child(buttons)
	_centre(sheet)


# --- menu and ending ----------------------------------------------------------------------------------------------

func menu(room: String, hosting := false) -> void:
	var root := _open("menu", 0.45)
	root.gui_input.connect(_dismiss)
	var sheet := Look.sheet()
	var across := Look.row(44)
	sheet.add_child(across)
	var col := Look.column(12)
	col.custom_minimum_size.x = 330
	across.add_child(col)
	col.add_child(Look.label("Paused for you", Look.serif_medium, 30, Look.CHARCOAL))
	if room != "":
		col.add_child(Look.label(room, Look.sans_bold, 34 if hosting else 22, Look.EMBER))
		col.add_child(Look.paragraph("Friends on the same Wi-Fi join with this code. Keep this device awake: the valley lives on it." if hosting
			else "Room code", Look.sans, 16, Look.CHARCOAL, 330))
	col.add_child(_slider("Look speed", 0.3, 2.5, settings.sensitivity, func(v: float) -> void: settings.sensitivity = v))
	col.add_child(_slider("Music", 0.0, 1.0, settings.music, func(v: float) -> void: settings.music = v))
	col.add_child(_switch("Invert vertical look", "invert_y"))
	col.add_child(_switch("Steady camera", "steady"))
	col.add_child(Look.button("Back to the valley", close, true))
	col.add_child(Look.button("Leave the game", func() -> void: leave.emit()))
	var keys := Look.column(5)
	across.add_child(keys)
	keys.add_child(Look.label("Controls", Look.serif_medium, 30, Look.CHARCOAL))
	var lines := [["Move, look", "WASD, mouse"], ["Fire, aim", "Left, right button"], ["Jump, again in the air, then wings", "Space"], ["Beat wings", "Space in flight"],
		["Dash, hold on to wind-run", "Q"], ["Slide", "C"], ["Sprint", "Shift"], ["Echo Sight", "V"], ["Ice Bloom, a wall you can climb", "1"], ["White Veil, hide", "2"], ["Swap weapon, reload", "X, R"], ["Examine, talk, ride, open", "E"], ["Get off", "C"],
		["Evidence", "Tab"], ["Swap shoulder", "T"]]
	if touch:
		lines = [["Move", "Left thumb, push far to sprint"], ["Look", "Drag on the right"], ["Fly", "Jump three times, then beat"], ["Dash", "Hold on to wind-run"],
			["Fire and track", "Hold fire and drag"], ["Echo Sight", "Eye button"], ["Ice Bloom, White Veil", "Tap or hold the snowflake"], ["Get off a mount", "The slide button"], ["Evidence", "Book button"]]
	for l: Array in lines:
		var r := Look.row(20)
		var what := Look.label(l[0], Look.sans, 18, Look.CHARCOAL)
		what.custom_minimum_size.x = 270
		r.add_child(what)
		r.add_child(Look.label(l[1], Look.sans_bold, 18, Look.CHARCOAL))
		keys.add_child(r)
	_centre(sheet)


func _slider(text: String, low: float, high: float, value: float, changed: Callable) -> Control:
	var r := Look.row(14)
	var l := Look.label(text, Look.sans, 18, Look.CHARCOAL)
	l.custom_minimum_size.x = 110
	r.add_child(l)
	var s := HSlider.new()
	s.min_value = low
	s.max_value = high
	s.step = 0.05
	s.value = value
	s.custom_minimum_size = Vector2(200, 40)
	s.size_flags_vertical = SIZE_SHRINK_CENTER
	s.value_changed.connect(changed)
	r.add_child(s)
	return r


func _switch(text: String, key: String) -> Button:
	var b := _toggle(text, settings[key])
	b.toggled.connect(func(on: bool) -> void: settings[key] = on)
	return b


func ending(e: Dictionary, me: int) -> void:
	_open("ending", 0.5)
	var sheet := Look.sheet(Vector2(44, 32))
	var across := Look.row(48)
	sheet.add_child(across)
	var left := Look.column(12)
	left.custom_minimum_size.x = 470
	across.add_child(left)
	left.add_child(Look.paragraph(e.title, Look.serif_medium, 38, Look.CHARCOAL, 470))
	left.add_child(Look.paragraph(e.text, Look.serif, 20, Look.CHARCOAL, 470))
	left.add_child(Look.label("What happened", Look.serif_medium, 23, Look.EMBER))
	for line: String in e.chain:
		left.add_child(Look.paragraph(line, Look.serif, 18, Look.CHARCOAL, 470))
	var right := Look.column(16)
	right.custom_minimum_size.x = 300
	across.add_child(right)
	for p: Dictionary in e.party:
		var c := Look.column(2)
		c.add_child(Look.label(p.name + (", " + p.title if p.title != "" else ""), Look.serif_medium, 23, Look.EMBER if int(p.id) == me else Look.CHARCOAL))
		c.add_child(Look.paragraph("Found %d clues. Brought down %d. Flew %d m. Hit %d of %d shots." % [p.stats.found, p.stats.downs, p.stats.flown,
			p.stats.hits, p.stats.shots], Look.sans, 16, Look.CHARCOAL, 300))
		right.add_child(c)
	right.add_child(_gap(6))
	right.add_child(Look.button("Play again", func() -> void:
		act.emit("self", "again", "")
		close(), true))
	right.add_child(Look.button("Leave", func() -> void: leave.emit()))
	_centre(sheet)


func _dismiss(event: InputEvent) -> void:
	if (event is InputEventMouseButton or event is InputEventScreenTouch) and event.pressed:
		close()
