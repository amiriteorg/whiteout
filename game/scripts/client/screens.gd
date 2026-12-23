class_name Screens
extends Control
## Everything the player reads or chooses. Opening one releases the controls; the world keeps going behind it.

signal play_alone(who: String, look: int)
signal host(who: String, look: int)
signal join(who: String, look: int, code: String)
signal act(target: String, action: String, arg: String)
signal say(to: int, text: String)
signal closed
signal leave
signal setting(key: String)

const ABOUT := {
	"Kira": "Scout. Runs fastest, jumps three times, shoots a short bow.", "Eli": "Cartographer. Has the most stamina, a frost staff and eyes that see through walls.",
	"Boden": "Mechanic. Can't be pushed back. Carries an axe, a shield and a crossbow.", "Silva": "Guide. Glides farthest, tames wild animals, carries the long rifle.",
	"Freya": "Keeper. Heals everyone by the fire, and rings a bell that stops enemies.",
}
const CATEGORY := {"orm": "A page from Orm’s book", "signal": "Signals", "keepsake": "A personal note",
	"identity": "Who he was meeting", "motive": "Why", "contradiction": "A story that doesn't fit", "corroboration": "Proof",
	"cleared": "Clears a suspect", "trace": "On the ice", "memory": "In Aksel’s own words"}
const READING := ["read", "notebook", "console", "lock", "board", "menu", "map", "history"]  # a tap outside closes these
const PUT_AWAY := ["read", "notebook", "console", "lock", "board", "map", "history", "dialogue", "find"]  # by somebody who falls

const UNASKED := ["read", "dialogue", "find", "vote", "ending", "gone"]  # these can open under a thumb that is still busy
const FRAMED := ["title", "lobby", "menu", "ending"]  # these keep clear of the notch as a whole

var inset := Vector4.ZERO:
	set(value):
		inset = value
		_fit_safe_area()
var can_host := false
var web := false
var touch := false:
	set(value):
		touch = value
		Look.finger = 60.0 if value else 0.0
var facts := {}  # id -> fact fields
var fact_order: Array[String] = []
var history: Array[Array] = []  # [who, words], oldest first
var current := ""
var company := {}  # the last lobby message
var me := -1
var others := {}  # id -> [name, muted], for the menu
var mute: Callable
var map: MapView
var _root: Control
var _shade: Control
var _look_index := 0
var _name := ""
var _code := ""
var _status: Label
var _joining: Button
var _offline: Label
var _choice := {"suspect": "", "motive": "", "evidence": {}}
var _answered := ""  # the proposal this player has already voted on
var _question := []  # what `vote` was last asked with, while it waits for an answer
var _talk: Dictionary = {}
var _more_of := ""  # whose whole list of questions they have asked to see
var _cards: HBoxContainer
var _stories: VBoxContainer
var catalogue := {}
var _alone := false
var _ready_button: Button
var _said: VBoxContainer
var _draft := ""
var _pane: SettingsPane
var _spoken: Control
var _held_in: Control  # what is centred between the notch and the home bar
var _settles := 0  # when a page that came by itself starts to listen
var later := []  # evidence somebody handed over while they were still speaking
var _put_away_at := 0


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE


func _input(event: InputEvent) -> void:
	if current == "":
		return
	if Time.get_ticks_msec() < _settles and event.is_pressed() and (event is InputEventScreenTouch or event is InputEventMouseButton or event.is_action("ui_accept")):
		get_viewport().set_input_as_handled()
	elif current == "notebook" and event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_TAB:
		get_viewport().set_input_as_handled()  # or it would only move the frame to the next button
		close()


func reconnecting(on: bool) -> void:
	if not on:
		if is_instance_valid(_offline):
			_offline.queue_free()
		return
	if is_instance_valid(_offline):
		return
	_offline = Look.label("Connection lost. Rejoining…", Look.sans_bold, 18, Look.IVORY)
	_offline.add_theme_stylebox_override("normal", Look.box(Color(Look.INK, 0.94), 8, Vector2(18, 12), Look.AMBER))
	_offline.set_anchors_and_offsets_preset(PRESET_CENTER)
	_offline.grow_horizontal = GROW_DIRECTION_BOTH
	_offline.grow_vertical = GROW_DIRECTION_BOTH
	_offline.z_index = 1
	add_child(_offline)


## Nobody has answered for a while. The game keeps knocking; whoever has had enough can go.
func gone(wait: Callable) -> void:
	_open("gone", 0.5)
	var sheet := Look.sheet()
	var col := Look.column(14)
	sheet.add_child(col)
	col.add_child(Look.heading("The host isn't answering", 25))
	col.add_child(Look.paragraph("They may have closed the game or gone out of reach. This device is still trying, and your place is kept for a minute and a half.", Look.sans, 18, Look.IVORY, 520))
	var buttons := Look.row()
	buttons.add_child(Look.button("Keep waiting", func() -> void:
		wait.call()
		close(), true))
	buttons.add_child(Look.button("Back to title", leave.emit))
	col.add_child(buttons)
	_centre(sheet)


func is_open() -> bool:
	return current != ""


func close() -> void:
	var was := current
	if _root != null:
		if map != null and map.get_parent() == _root:
			_root.remove_child(map)
		_root.queue_free()
		_root = null
	if was == "":
		return
	_put_down("")
	current = ""
	if not _question.is_empty():  # something else lay on top of a question nobody has answered yet
		vote.callv(_question)
	_put_away_at = Time.get_ticks_msec()
	if current == "":
		closed.emit()


## What was handed over comes a breath after the conversation is closed, so that one press always gives the valley back.
func hand_over() -> void:
	if later.is_empty() or is_open() or Time.get_ticks_msec() - _put_away_at < 250:
		return
	var page := later
	later = []
	read.callv(page)


## Back one page: Escape, or B on a controller. The settings lead back to where they were opened.
func back() -> void:
	if current == "menu":
		_pane.back.emit()
	else:
		close()


## However the settings are left, what was chosen is kept.
func _put_down(next: String) -> void:
	if current == "menu" and next != "menu":
		Prefs.write()


func _fit_safe_area() -> void:
	if is_instance_valid(_held_in):
		_between(_held_in)
	if _root == null or current not in FRAMED:
		return
	_root.offset_left = inset.x
	_root.offset_top = inset.y
	_root.offset_right = -inset.z
	_root.offset_bottom = -inset.w
	if is_instance_valid(_shade):
		_shade.offset_left = -inset.x
		_shade.offset_top = -inset.y
		_shade.offset_right = inset.z
		_shade.offset_bottom = inset.w


func _open(which: String, scrim := 0.0) -> Control:
	if _root != null:
		if map != null and map.get_parent() == _root:
			_root.remove_child(map)
		_root.queue_free()
	var was := current
	var again := was == which
	_put_down(which)
	current = which
	_root = Control.new()
	_root.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	_root.mouse_filter = MOUSE_FILTER_STOP
	add_child(_root)
	_shade = null
	if scrim > 0.0:
		var shade := ColorRect.new()
		shade.color = Color(0.05, 0.08, 0.13, scrim)
		shade.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		shade.mouse_filter = MOUSE_FILTER_IGNORE
		_root.add_child(shade)
		_shade = shade
	_fit_safe_area()
	if which in READING:
		_root.gui_input.connect(_dismiss)
	if not again:
		if was == "" and which in UNASKED:
			_settles = Time.get_ticks_msec() + 350
		_root.modulate.a = 0.0
		create_tween().tween_property(_root, "modulate:a", 1.0, 0.16)
	return _root


func _centre(child: Control) -> void:
	var c := CenterContainer.new()
	c.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	c.mouse_filter = MOUSE_FILTER_IGNORE
	_root.add_child(c)
	c.add_child(child)
	if current not in FRAMED:
		_held_in = c
		_between(c)


func _between(c: Control) -> void:
	c.offset_left = inset.x
	c.offset_top = inset.y
	c.offset_right = -inset.z
	c.offset_bottom = -inset.w


## What is left between the notch and the home bar.
func _tall() -> float:
	return size.y - inset.y - inset.w


func _gap(height: float) -> Control:
	var c := Control.new()
	c.custom_minimum_size.y = height
	c.mouse_filter = MOUSE_FILTER_IGNORE
	return c


func _field(value: String, hint: String, limit: int) -> LineEdit:
	var e := LineEdit.new()
	e.text = value
	e.placeholder_text = hint
	e.max_length = limit
	e.custom_minimum_size.y = 62 if touch else 48
	e.virtual_keyboard_enabled = true
	e.add_theme_font_override("font", Look.sans)
	e.add_theme_font_size_override("font_size", 18)
	e.add_theme_color_override("font_color", Look.IVORY)
	e.add_theme_color_override("font_placeholder_color", Color(Look.IVORY, 0.6))
	e.add_theme_color_override("caret_color", Look.AMBER)
	e.add_theme_stylebox_override("normal", Look.box(Color(Look.INK, Look.solid(0.6)), 6, Vector2(16, 8), Color(Look.IVORY, 0.28)))
	e.add_theme_stylebox_override("focus", Look.box(Color.TRANSPARENT, 6, Vector2(16, 8), Look.AMBER, 2))
	return e


## Closes in the corner of every sheet that is only read.
func _head(text: String) -> HBoxContainer:
	var r := Look.row(16)
	var h := Look.heading(text)
	h.size_flags_horizontal = SIZE_EXPAND_FILL
	r.add_child(h)
	r.add_child(_round(&"cross", close))
	return r


func _round(icon: StringName, action: Callable, size_ := 44.0) -> Button:
	var b := Button.new()
	b.custom_minimum_size = Vector2.ONE * (maxf(size_, 62.0) if touch else size_)
	b.size_flags_vertical = SIZE_SHRINK_BEGIN
	for state: Array in [["normal", Color(Look.INK, 0.55), Color(Look.IVORY, 0.35)], ["hover", Color(Look.SLATE, 0.9), Look.AMBER], ["pressed", Color(Look.AMBER, 0.4), Look.AMBER]]:
		b.add_theme_stylebox_override(state[0], Look.box(state[1], int(b.custom_minimum_size.x * 0.5), Vector2.ZERO, state[2]))
	b.add_theme_stylebox_override("focus", Look.box(Color.TRANSPARENT, int(b.custom_minimum_size.x * 0.5), Vector2.ZERO, Look.AMBER, 2))
	b.draw.connect(func() -> void: Icons.draw(b, icon, b.size * 0.5, size_ * 0.2, Look.IVORY))
	b.pressed.connect(action)
	return b


func _shade_left(root: Control, to: float) -> void:
	var shade := TextureRect.new()
	var texture := GradientTexture2D.new()
	texture.gradient = Gradient.new()
	texture.gradient.offsets = [0.0, 0.55, 1.0]
	texture.gradient.colors = [Color(Look.INK, 0.86), Color(Look.INK, 0.6), Color(Look.INK, 0.0)]
	texture.width = 64
	texture.height = 4
	shade.texture = texture
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.stretch_mode = TextureRect.STRETCH_SCALE
	shade.set_anchors_and_offsets_preset(PRESET_LEFT_WIDE)
	shade.set_anchor(SIDE_RIGHT, to, true)
	shade.mouse_filter = MOUSE_FILTER_IGNORE
	root.add_child(shade)
	_shade = shade
	_fit_safe_area()


# --- title --------------------------------------------------------------------------------------------------------

func title(who: String, code: String, message := "", look := -1) -> void:
	_name = who
	_code = code
	if look >= 0:
		_look_index = clampi(look, 0, Kit.PEOPLE.size() - 1)
	var root := _open("title")
	root.gui_input.connect(_put_keyboard_away)
	_shade_left(root, 0.66)
	var compact := size.y <= 640
	var col := Look.column(7 if compact else 12)
	col.set_anchors_and_offsets_preset(PRESET_CENTER_LEFT)
	col.grow_vertical = GROW_DIRECTION_BOTH
	col.offset_left = 32 if touch else 72
	col.custom_minimum_size.x = 470
	root.add_child(col)
	var mark := Look.label("WHITEOUT", Look.spaced(), 52 if compact else 74, Look.IVORY)
	mark.add_theme_constant_override("line_spacing", 0)
	var name_ := Look.column(-6 if compact else -8)
	name_.add_child(mark)
	name_.add_child(Look.label("ZEROES JOURNEY", Look.spaced(), 20 if compact else 27, Look.AMBER))
	col.add_child(name_)
	col.add_child(Look.paragraph("Somebody went out into the snow and didn't come home. One of four people knows why.", Look.serif_italic, 21 if compact else 25, Look.IVORY, 470))
	var who_edit := _field(_name, "Your name", 14)
	who_edit.text_changed.connect(func(t: String) -> void: _name = t)
	col.add_child(who_edit)
	col.add_child(_faces(Kit.PEOPLE, func(i: int) -> void: _look_index = i, func() -> int: return _look_index, func(_i: int) -> bool: return true))
	if can_host:
		var hosting := Look.row(10)
		var alone := Look.button("Play alone", func() -> void: play_alone.emit(_clean(), _look_index))
		alone.custom_minimum_size.y = 62 if touch else 52
		alone.size_flags_horizontal = SIZE_EXPAND_FILL
		hosting.add_child(alone)
		var party := Look.button("Host for friends", func() -> void: host.emit(_clean(), _look_index), true)
		party.size_flags_horizontal = SIZE_EXPAND_FILL
		hosting.add_child(party)
		col.add_child(hosting)
	var join_row := Look.row(10)
	var code_edit := _field(_code, "Room code", 80)
	code_edit.add_theme_font_override("font", Look.sans_bold)
	code_edit.add_theme_font_size_override("font_size", 22)
	code_edit.size_flags_horizontal = SIZE_EXPAND_FILL
	code_edit.caret_column = _code.length()
	code_edit.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_URL
	code_edit.text_changed.connect(func(t: String) -> void:
		var caret := code_edit.caret_column
		_code = _normalize(t)
		if _code != t:
			code_edit.text = _code
			code_edit.caret_column = _normalize(t.left(caret)).length())
	var submit := func() -> void:
		_code = _normalize(code_edit.text)
		if _code.is_empty():
			set_status("Enter the code shown in your friend's lobby.")
			code_edit.grab_focus()
			return
		code_edit.release_focus()
		join.emit(_clean(), _look_index, _code)
	code_edit.text_submitted.connect(func(_t: String) -> void: submit.call())
	join_row.add_child(code_edit)
	_joining = Look.button("Try again" if message != "" and _code != "" else "Join", submit, true)
	join_row.add_child(_joining)
	if touch and not web:
		_code_keys(root, code_edit)
	col.add_child(join_row)
	_status = Look.paragraph(message, Look.sans, 16, Color("ffc3b3"), 470)
	_status.custom_minimum_size.y = 44
	col.add_child(_status)
	var gear := _round(&"gear", func() -> void: menu("", false, false), 48)
	gear.set_anchors_and_offsets_preset(PRESET_TOP_RIGHT)
	gear.offset_left = -94
	gear.offset_right = -32
	gear.offset_top = 32
	gear.offset_bottom = 80
	root.add_child(gear)


## Keep CODE@host:port and dedicated web room names intact. LAN codes are often read in pairs of four.
func _normalize(text: String) -> String:
	var raw := text.strip_edges()
	if "@" in raw:
		return raw.get_slice("@", 0).to_upper() + raw.substr(raw.find("@"))
	var code := raw.to_upper()
	for gap in [" ", "\t", "\u00a0", "-", "‑", "–", "—"]:
		code = code.replace(gap, "")
	return raw.to_upper() if web and RoomCode.address(code) == "" else code


## A phone keyboard would hide Join in landscape. Only show keys the host can actually give out.
func _code_keys(root: Control, edit: LineEdit) -> void:
	edit.virtual_keyboard_enabled = false
	var sheet := Look.sheet(Vector2(10, 10))
	sheet.set_anchors_and_offsets_preset(PRESET_CENTER_RIGHT)
	sheet.offset_right = -6
	sheet.grow_horizontal = GROW_DIRECTION_BEGIN
	sheet.grow_vertical = GROW_DIRECTION_BOTH
	root.add_child(sheet)
	sheet.hide()
	var grid := GridContainer.new()
	grid.columns = 8
	grid.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	grid.add_theme_constant_override("h_separation", 4)
	grid.add_theme_constant_override("v_separation", 4)
	sheet.add_child(grid)
	for key in RoomCode.LETTERS + "⌫":
		var b := Look.button(key, func() -> void:
			if key == "⌫":
				if edit.has_selection():
					edit.delete_text(edit.get_selection_from_column(), edit.get_selection_to_column())
				else:
					if edit.caret_column == 0:
						edit.caret_column = edit.text.length()
					edit.delete_char_at_caret()
			elif edit.text.length() < RoomCode.LENGTH or edit.has_selection():
				edit.insert_text_at_caret(key)
			edit.grab_focus())
		b.custom_minimum_size = Vector2(62, 64)
		Look.dress(b, false, Vector2(4, 4))
		b.add_theme_font_override("font", Look.sans_bold)
		b.focus_mode = FOCUS_NONE
		grid.add_child(b)
	edit.focus_entered.connect(sheet.show)
	edit.focus_exited.connect(sheet.hide)


## The travellers as portraits, with a line about the one chosen.
func _faces(people: Array[Dictionary], pick: Callable, now: Callable, free: Callable) -> Control:
	var v := Look.column(8)
	var picks := Look.row(6)
	var line := Look.paragraph(ABOUT[people[now.call()].name], Look.sans, 15, Color(Look.IVORY, 0.9), 460)
	line.custom_minimum_size.y = 40
	var all: Array[Button] = []
	for i in people.size():
		var person: Dictionary = people[i]
		var b := Button.new()
		b.custom_minimum_size = Vector2(88, 112)
		b.size_flags_horizontal = SIZE_EXPAND_FILL
		b.disabled = not free.call(i)
		for state in ["normal", "hover", "pressed", "disabled", "focus"]:
			b.add_theme_stylebox_override(state, StyleBoxEmpty.new())
		b.draw.connect(func() -> void:
			var c := Vector2(b.size.x * 0.5, 42)
			var chosen: bool = now.call() == i
			b.draw_circle(c, 40, Look.SLATE)
			var face := Look.portrait(person.model)
			if face != null:
				b.draw_texture_rect(face, Rect2(c - Vector2.ONE * 40, Vector2.ONE * 80), false, Color(1, 1, 1, 0.35 if b.disabled else (1.0 if chosen else 0.75)))
			b.draw_arc(c, 40, 0, TAU, 64, Look.AMBER if chosen or b.has_focus() else Color(Look.IVORY, 0.4), 3.0 if chosen else 1.5, true)
			var w := Look.serif.get_string_size(person.name, 0, -1, 21).x
			b.draw_string(Look.serif, Vector2(c.x - w * 0.5, 106), person.name, 0, -1, 21, Look.IVORY if chosen else Color(Look.IVORY, 0.75)))
		b.pressed.connect(func() -> void:
			pick.call(i)
			line.text = ABOUT[person.name]
			for other in all:
				other.queue_redraw())
		all.append(b)
		picks.add_child(b)
	v.add_child(picks)
	v.add_child(line)
	return v


func set_status(text: String) -> void:
	if is_instance_valid(_status):
		_status.text = text
		_joining.text = "Try again" if text != "Joining…" else "Join"


func _clean() -> String:
	return _name.strip_edges()  # without one the host calls them by the hero they get, which may not be the one they asked for


# --- the lobby ----------------------------------------------------------------------------------------------------

## The host sends only the jackets. A guest sees the same check mark in their own language.
func stories(choices: Dictionary) -> void:
	catalogue = choices
	if current == "lobby":
		_story_cards()
	elif current == "notebook":
		notebook()


func _story_cards() -> void:
	for child in _stories.get_children():
		_stories.remove_child(child)
		child.queue_free()
	for card: Dictionary in catalogue.get("cards", []):
		var chosen: bool = card.id == catalogue.selected
		var button := Look.button("", func() -> void: act.emit("self", "story", card.id), chosen)
		button.custom_minimum_size = Vector2(322, 104)
		button.disabled = int(company.lead) != me
		var edge := Look.AMBER if chosen else Color(Look.IVORY, 0.4)
		var jacket := Look.box(Color(Look.INK, Look.solid(0.9)), 6, Vector2.ZERO, edge, 2 if chosen else 1)
		button.add_theme_stylebox_override("normal", jacket)
		button.add_theme_stylebox_override("disabled", jacket)
		button.add_theme_stylebox_override("hover", Look.box(Color(Look.SLATE, 0.96), 6, Vector2.ZERO, Look.AMBER, 2))
		_stories.add_child(button)
		var words := Look.column(2)
		words.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 12)
		words.alignment = BoxContainer.ALIGNMENT_CENTER
		words.mouse_filter = MOUSE_FILTER_IGNORE
		button.add_child(words)
		var row := Look.row(10)
		row.mouse_filter = MOUSE_FILTER_IGNORE
		words.add_child(row)
		row.add_child(Look.icon(&"check" if chosen else &"diamond", 14, Look.AMBER if chosen else Look.GLACIER))
		row.add_child(Look.label(card.title, Look.serif, 25, Look.AMBER if chosen else Look.IVORY))
		words.add_child(Look.paragraph(card.text, Look.sans, 15, Look.IVORY))


## Who is coming along. Shows what the host tells everybody: names, who they play, whether they are ready.
func lobby(state: Dictionary, room: String, hosting: bool) -> void:
	company = state
	if current == "lobby":
		_fill_cards()
		return
	_alone = not hosting and room == ""
	var root := _open("lobby")
	var top := Look.row(18)
	top.set_anchors_and_offsets_preset(PRESET_TOP_LEFT)
	top.position = Vector2(24, 20)
	root.add_child(top)
	var title_mark := Look.label("WHITEOUT", Look.spaced(), 35, Look.IVORY)
	title_mark.add_theme_constant_override("outline_size", 5)
	title_mark.add_theme_color_override("font_outline_color", Color(Look.INK, 0.7))
	top.add_child(title_mark)
	if room != "":
		var code := PanelContainer.new()
		code.add_theme_stylebox_override("panel", Look.box(Color(Look.INK, 0.7), 8, Vector2(18, 6), Color(Look.IVORY, 0.35)))
		code.add_child(Look.label(Look.room_code(room), Look.sans_bold, 34, Look.AMBER))
		code.size_flags_vertical = SIZE_SHRINK_CENTER
		top.add_child(code)
		if hosting:
			var tip := Look.paragraph("Friends on the same Wi-Fi join with this code", Look.sans, 16, Look.IVORY, 240)
			var plate := PanelContainer.new()
			plate.add_theme_stylebox_override("panel", Look.box(Color(Look.INK, 0.7), 8, Vector2(14, 6)))
			plate.size_flags_vertical = SIZE_SHRINK_CENTER
			plate.add_child(tip)
			top.add_child(plate)
			if OS.has_feature("macos"):
				GuestLink.watch(tip, room)
	var gear := _round(&"gear", func() -> void: menu(room, hosting, true), 48)
	gear.set_anchors_and_offsets_preset(PRESET_TOP_RIGHT)
	gear.offset_left = -84
	gear.offset_right = -22
	gear.offset_top = 16
	gear.offset_bottom = 74
	root.add_child(gear)

	_stories = Look.column(8)
	_stories.position = Vector2(24, 92)
	root.add_child(_stories)
	var talk := Look.sheet(Vector2(18, 14))
	talk.visible = not _alone
	talk.set_anchors_and_offsets_preset(PRESET_TOP_RIGHT)
	talk.offset_left = -316
	talk.offset_right = -22
	talk.offset_top = 92
	talk.offset_bottom = clampf(size.y - 230.0, 330.0, 480.0)
	root.add_child(talk)
	var lines := Look.column(8)
	talk.add_child(lines)
	lines.add_child(Look.heading("Chat", 19))
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	lines.add_child(scroll)
	_said = Look.column(6)
	_said.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.add_child(_said)
	var write := Look.row(8)
	lines.add_child(write)
	var edit := _field("", "Message…", Chatter.LINE)
	edit.size_flags_horizontal = SIZE_EXPAND_FILL
	var send := func() -> void:
		if edit.text.strip_edges() != "":
			say.emit(-1, edit.text)
		edit.text = ""
	edit.text_submitted.connect(func(_t: String) -> void:
		send.call()
		edit.grab_focus())
	write.add_child(edit)
	if touch:  # the keyboard takes the lower half, and the line being written with it
		var low := talk.offset_bottom
		edit.focus_entered.connect(func() -> void:
			talk.offset_top = 8.0
			talk.offset_bottom = size.y * 0.45)
		edit.focus_exited.connect(func() -> void:
			talk.offset_top = 92.0
			talk.offset_bottom = low)
		root.gui_input.connect(_put_keyboard_away)
	write.add_child(_round(&"send", send, 48))
	refresh_said()

	var foot := Look.row(10)
	foot.set_anchors_and_offsets_preset(PRESET_BOTTOM_WIDE)
	foot.grow_vertical = GROW_DIRECTION_BEGIN
	foot.offset_left = 22
	foot.offset_right = -22
	foot.offset_bottom = -26
	root.add_child(foot)
	_cards = Look.row(8)
	_cards.size_flags_horizontal = SIZE_EXPAND_FILL
	foot.add_child(_cards)
	if _alone:
		_cards.size_flags_horizontal = SIZE_SHRINK_BEGIN
		_cards.custom_minimum_size.x = 322
		foot.add_spacer(false)
	_ready_button = Look.button("", func() -> void: _step_up())
	_ready_button.custom_minimum_size = Vector2(174, 76)
	_ready_button.add_theme_color_override("font_disabled_color", Look.IVORY)
	_ready_button.add_theme_stylebox_override("disabled", Look.box(Color(Look.INK, 0.75), 38, Vector2(14, 8), Color(Look.IVORY, 0.55)))
	_ready_button.add_theme_stylebox_override("focus", Look.box(Color.TRANSPARENT, 38, Vector2(14, 8), Look.AMBER, 2))
	_ready_button.size_flags_vertical = SIZE_SHRINK_END
	_ready_button.add_theme_font_size_override("font_size", 26)
	for s: Array in [["normal", 0.85], ["hover", 1.0], ["pressed", 0.7]]:
		_ready_button.add_theme_stylebox_override(s[0], Look.box(Color(Look.CRIMSON, s[1]), 38, Vector2(14, 8), Look.AMBER if s[0] == "hover" else Color("d98a7a")))
	foot.add_child(_ready_button)
	_fill_cards()
	_ready_button.grab_focus()


func _mine() -> Array:
	for p: Array in company.get("people", []):
		if int(p[0]) == me:
			return p
	return []


func _all_ready() -> bool:
	return company.people.all(func(p: Array) -> bool: return int(p[3]) == 1 or int(p[0]) == int(company.lead))


func _step_up() -> void:
	if int(company.get("lead", -1)) == me:
		act.emit("self", "begin", "")
	elif not _mine().is_empty():
		act.emit("self", "ready", "0" if int(_mine()[3]) == 1 else "1")


func _fill_cards() -> void:
	_story_cards()
	for c in _cards.get_children():
		c.queue_free()
	var mine := _mine()
	for i in (1 if _alone else int(company.get("seats", Config.MAX_PLAYERS))):
		var p: Array = company.people[i] if i < company.people.size() else []
		var card := PanelContainer.new()
		card.size_flags_horizontal = SIZE_EXPAND_FILL
		card.custom_minimum_size.y = 112
		card.add_theme_stylebox_override("panel", Look.box(Color(Look.INK.lerp(Look.SLATE, 0.4), Look.solid(0.84 if not p.is_empty() else 0.7)), 8, Vector2(8, 8), Look.AMBER if not p.is_empty() and p == mine else Color(Look.IVORY, 0.22)))
		_cards.add_child(card)
		if p.is_empty():
			var empty := Look.label("An empty place", Look.serif_italic, 19, Look.IVORY)
			empty.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			empty.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			card.add_child(empty)
			continue
		var person: Dictionary = Kit.PEOPLE[int(p[2])]
		var v := Look.column(5)
		v.size_flags_vertical = SIZE_SHRINK_CENTER
		card.add_child(v)
		var name_line := Look.row(3)
		v.add_child(name_line)
		var name_label := Look.paragraph(p[1], Look.serif, 21, Look.IVORY)
		name_label.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		name_label.size_flags_horizontal = SIZE_EXPAND_FILL
		name_line.add_child(name_label)
		var r := Look.row(8)
		v.add_child(r)
		r.add_child(_face(person.model, 23))
		var details := Look.column(2)
		r.add_child(details)
		details.add_child(Look.label(person.name, Look.sans, 15, Color(Look.IVORY, 0.9)))
		var state := Look.row(4)
		var host_here := int(p[0]) == int(company.lead)
		var yes := int(p[3]) == 1 or host_here
		state.add_child(Look.icon(&"check" if yes else &"minus", 13, Color("9fd6a4") if yes else Color(Look.IVORY, 0.6)))
		state.add_child(Look.label("Host" if host_here else ("Ready" if yes else "Not ready"), Look.sans, 14, Color("b9e3bc") if yes else Color(Look.IVORY, 0.85)))
		if not _alone:
			details.add_child(state)
		if p == mine and company.people.size() < Kit.PEOPLE.size():
			card.gui_input.connect(func(e: InputEvent) -> void:
				if e is InputEventMouseButton and e.pressed:
					_next_look())
			card.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
			card.tooltip_text = "Tap to change character" if touch else "Click to change character"
			var turn := Look.icon(&"swap", 16, Look.AMBER)
			turn.size_flags_vertical = SIZE_SHRINK_BEGIN
			name_line.add_child(turn)
	if mine.is_empty():
		return
	if int(company.lead) == me:
		_ready_button.text = "Set out" if _all_ready() else "Waiting…"
		_ready_button.disabled = not _all_ready()
	else:
		_ready_button.text = "Ready" if int(mine[3]) == 0 else "Wait for me"


func _next_look() -> void:
	var taken: Array = company.people.map(func(p: Array) -> int: return int(p[2]))
	var i := int(_mine()[2])
	for step in Kit.PEOPLE.size():
		i = (i + 1) % Kit.PEOPLE.size()
		if not i in taken:
			act.emit("self", "look", str(i))
			return


func _face(model: String, r: float) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2.ONE * r * 2.0
	c.size_flags_vertical = SIZE_SHRINK_CENTER
	c.mouse_filter = MOUSE_FILTER_IGNORE
	c.draw.connect(func() -> void:
		var at := Vector2.ONE * r
		c.draw_circle(at, r, Look.SLATE)
		var face := Look.portrait(model)
		if face != null:
			c.draw_texture_rect(face, Rect2(Vector2.ZERO, Vector2.ONE * r * 2.0), false)
		c.draw_arc(at, r, 0, TAU, 48, Color(Look.IVORY, 0.7), 1.5, true))
	return c


## `said` is shared with the line of chat during play: [name, words, private].
var said: Array[Array] = []
var relics: Array = []
var weapons: Array = [2, 0]
var look := 0  # which of Kit.PEOPLE


func refresh_said() -> void:
	if current != "lobby" or not is_instance_valid(_said):
		return
	for c in _said.get_children():
		c.queue_free()
	for s in said.slice(-30):
		var l := Look.paragraph("", Look.sans, 15, Look.IVORY, 270)
		l.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
		l.text = "%s: %s" % [s[0] + (" (" + tr("only you") + ")" if s[2] else ""), s[1]]
		_said.add_child(l)
	var scroll: ScrollContainer = _said.get_parent()
	await get_tree().process_frame
	if is_instance_valid(scroll):
		scroll.scroll_vertical = 100000


# --- reading and talking ------------------------------------------------------------------------------------------

func _remember(who: String, words: String) -> void:
	if history.is_empty() or history[-1] != [who, words]:
		history.append([who, words])
	if history.size() > 200:
		history.pop_front()


func read(heading: String, body: String, category := "", share_id := "") -> void:
	_remember(heading, body)
	_open("read", 0.35)
	var sheet := Look.sheet()
	var col := Look.column(14)
	sheet.add_child(col)
	if category != "":
		col.add_child(Look.label(CATEGORY.get(category, ""), Look.sans, 15, Look.AMBER))
	col.add_child(Look.heading(heading, 25))
	col.add_child(Look.paragraph(body, Look.sans, 19, Look.IVORY, 580))
	col.add_child(_gap(2))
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


## What lies in a chest. Three can be carried, so the fourth costs one.
func find(d: Dictionary, chosen := "") -> void:
	_open("find", 0.35)
	var sheet := Look.sheet()
	var col := Look.column(16)
	sheet.add_child(col)
	var swap := chosen != ""
	col.add_child(Look.heading("You can only carry three. Which one do you leave?" if swap else ("Take one" if d.offer.size() > 1 else "In the chest"), 25))
	var row := Look.row(14)
	col.add_child(row)
	for id: String in (d.have if swap else d.offer):
		row.add_child(_relic_card(id, func() -> void:
			if swap:
				act.emit(d.chest, "take", "%s|%s" % [chosen, id])
				close()
			elif d.have.size() >= Kit.CARRIED:
				find(d, id)
			else:
				act.emit(d.chest, "take", id)
				close()))
	col.add_child(Look.button("Back" if swap else "Leave it", func() -> void:
		if swap:
			find(d)
		else:
			close()))
	_centre(sheet)
	(row.get_child(0) as Button).grab_focus()


func _relic_card(id: String, pick: Callable) -> Button:
	var b := Look.button("", pick)
	b.custom_minimum_size = Vector2(212, 262)
	var col := Look.column(8)
	col.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 16)
	col.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(col)
	var face := TextureRect.new()
	face.texture = Look.relic(id)
	face.custom_minimum_size = Vector2(112, 112)
	face.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	face.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	face.mouse_filter = MOUSE_FILTER_IGNORE
	col.add_child(face)
	var name_ := Look.label(Kit.RELICS[id].name, Look.serif, 23, Look.IVORY)
	name_.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(name_)
	var text := Look.paragraph(Kit.RELICS[id].text, Look.sans, 15, Color(Look.IVORY, 0.9), 176)
	text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(text)
	return b


## What you carry, at the top of the rucksack: a weapon on the back, a small one at the hip, two spells in the hands. The rest is in here.
func _worn() -> Control:
	var row := Look.row(14)
	for i in 4:
		var one := Look.column(4)
		one.custom_minimum_size.x = 186
		one.size_flags_horizontal = SIZE_EXPAND_FILL
		var word := ""
		if i < 2:
			var kind: Dictionary = Weapon.KINDS[weapons[i]]
			var face := TextureRect.new()
			face.texture = Look.gear(kind.model)
			face.custom_minimum_size = Vector2(96, 96)
			face.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			face.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			one.add_child(face)
			word = kind.name
		else:
			var spell := Kit.spell_id(look, i == 3)
			var ring := Look.icon(StringName(spell), 44, Color("bfe6ff"))
			ring.custom_minimum_size = Vector2(96, 96)
			one.add_child(ring)
			word = Kit.SPELLS[spell].name
		var place := Look.label(["On your back", "At your hip", "Magic", "Magic"][i], Look.sans, 13, Look.AMBER)
		place.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		one.add_child(place)
		var name_ := Look.label(word, Look.serif, 20, Look.IVORY)
		name_.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		one.add_child(name_)
		row.add_child(one)
	return row


## Three pockets for what the chests give up. An empty one shows that there is room.
func _carried() -> Control:
	var row := Look.row(22)
	for i in maxi(Kit.CARRIED - relics.size(), 0):
		var pocket := Panel.new()
		pocket.custom_minimum_size = Vector2(52, 52)
		pocket.size_flags_vertical = SIZE_SHRINK_BEGIN
		pocket.add_theme_stylebox_override("panel", Look.box(Color(Look.INK, 0.25), 10, Vector2.ZERO, Color(Look.IVORY, 0.18)))
		row.add_child(pocket)
	for id: String in relics:
		var one := Look.row(10)
		var face := TextureRect.new()
		face.texture = Look.relic(id)
		face.custom_minimum_size = Vector2(52, 52)
		face.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		one.add_child(face)
		var text := Look.column(1)
		text.add_child(Look.label(Kit.RELICS[id].name, Look.serif, 19, Look.IVORY))
		text.add_child(Look.paragraph(Kit.RELICS[id].text, Look.sans, 13, Color(Look.IVORY, 0.85), 180))
		one.add_child(text)
		row.add_child(one)
		row.move_child(one, relics.find(id))
	return row


func dialogue(d: Dictionary) -> void:
	var again := current == "dialogue"
	if not again:
		_more_of = ""
	_talk = d
	_remember(d.name, d.text)
	var root := _open("dialogue")
	var panel := Look.sheet(Vector2(34, 18))
	panel.set_anchors_and_offsets_preset(PRESET_CENTER_BOTTOM)
	panel.grow_vertical = GROW_DIRECTION_BEGIN
	panel.grow_horizontal = GROW_DIRECTION_BOTH
	panel.offset_bottom = -maxf(22.0, inset.w + 6.0)
	panel.custom_minimum_size.x = minf(size.x - inset.x - inset.z - 60.0, 860.0)
	root.add_child(panel)
	_spoken = panel
	var col := Look.column(10)
	panel.add_child(col)
	var head := Look.row(14)
	head.add_child(Look.icon(&"flake", 24, Color("ecd9b0")))
	var who := Look.heading(String(d.name).get_slice(",", 0), 23)
	who.size_flags_horizontal = SIZE_EXPAND_FILL
	head.add_child(who)
	var past := _answer("History", func() -> void: _show_history("dialogue"), &"book")
	past.size_flags_horizontal = SIZE_SHRINK_END
	past.autowrap_mode = TextServer.AUTOWRAP_OFF
	head.add_child(past)
	col.add_child(head)
	var words := Look.paragraph(d.text, Look.sans, roundi(21 * Prefs.num("subtitles")), Look.IVORY, 640)
	words.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED
	col.add_child(words)
	var time := 0.0 if Prefs.on("steady") else clampf(d.text.length() * 0.014, 0.3, 2.4)
	if time > 0.0:
		words.visible_ratio = 0.0
		var tween := create_tween()
		tween.tween_property(words, "visible_ratio", 1.0, time)
		root.gui_input.connect(func(e: InputEvent) -> void:  # a tap anywhere says the rest at once
			if (e is InputEventMouseButton or e is InputEventScreenTouch) and e.pressed and is_instance_valid(words):
				tween.kill()
				words.visible_ratio = 1.0)
	var options := GridContainer.new()
	options.columns = 2
	options.add_theme_constant_override("h_separation", 10)
	options.add_theme_constant_override("v_separation", 8)
	options.size_flags_horizontal = SIZE_EXPAND_FILL
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	scroll.add_child(options)
	col.add_child(scroll)
	var fit := func() -> void:  # as tall as the choices, or as the room above them allows
		scroll.custom_minimum_size.y = minf(options.get_combined_minimum_size().y,
			maxf(_tall() - 104.0 - head.get_combined_minimum_size().y - words.get_combined_minimum_size().y, 132.0))
	options.minimum_size_changed.connect(fit)
	words.minimum_size_changed.connect(fit)
	var topics: Array = d.topics.duplicate()
	var asked := func(t: Array) -> bool: return t[2]
	topics = topics.filter(func(t: Array) -> bool: return not t[2]) + topics.filter(asked)
	# On a phone a long list stands in front of the one who is talking.
	var few: bool = topics.size() > 5 and _tall() < 640.0 and _more_of != d.npc
	if topics.size() > 5 and not few:
		_more_of = d.npc
	for t: Array in topics.slice(0, 4 if few else topics.size()):
		var b := _answer(t[1], func() -> void: act.emit("npc_" + d.npc, "ask", t[0]), &"check" if t[2] else &"chat")
		if t[2]:
			b.modulate.a = 0.7
		options.add_child(b)
	if few:
		options.add_child(_answer(tr("%d more") % (topics.size() - 4), func() -> void:
			_more_of = d.npc
			dialogue(d), &"chat"))
	options.add_child(_answer("Leave", close, &"back"))
	fit.call()
	(options.get_child(0) as Button).grab_focus()
	if again:
		_root.modulate.a = 1.0


## Where somebody's words stand, for whatever else is on the screen beside them.
func talking() -> Rect2:
	return Rect2(_spoken.position, _spoken.size) if current == "dialogue" and is_instance_valid(_spoken) else Rect2()


func _answer(text: String, action: Callable, icon: StringName) -> Button:
	var b := Look.button(text, action)
	Look.dress(b, false, Vector2(18, 7))
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.size_flags_horizontal = SIZE_EXPAND_FILL
	b.custom_minimum_size.y = maxf(46, Look.finger)
	b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	b.add_theme_font_override("font", Look.sans)
	b.add_theme_font_size_override("font_size", 17)
	for state in ["normal", "hover", "pressed", "focus", "hover_pressed"]:
		(b.get_theme_stylebox(state) as StyleBoxFlat).content_margin_left = 50
	b.add_theme_stylebox_override("focus", Look.box(Color(Look.AMBER, 0.28), 6, Vector2(18, 7), Look.AMBER, 2))
	b.draw.connect(func() -> void: Icons.draw(b, icon, Vector2(26, b.size.y * 0.5), 9, Look.IVORY))
	return b


func _show_history(back_to: String) -> void:
	_open("history", 0.35)
	var sheet := Look.sheet()
	var col := Look.column(14)
	sheet.add_child(col)
	col.add_child(_head("What has been said"))
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(700, minf(_tall() - (236.0 if back_to == "dialogue" else 190.0), 440.0))
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	col.add_child(scroll)
	var list := Look.column(14)
	list.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.add_child(list)
	if history.is_empty():
		list.add_child(Look.paragraph("Nobody has told you anything yet.", Look.sans, 17, Look.IVORY, 640))
	for h in history:
		var v := Look.column(2)
		v.add_child(Look.label(h[0], Look.serif, 20, Look.AMBER))
		v.add_child(Look.paragraph(h[1], Look.sans, 16, Look.IVORY, 640))
		list.add_child(v)
	if back_to == "dialogue":
		col.add_child(Look.button("Back", func() -> void: dialogue(_talk)))
	_centre(sheet)
	await get_tree().process_frame
	if is_instance_valid(scroll):
		scroll.scroll_vertical = 1000000


## A line that was only heard, for looking up later.
func overheard(who: String, words: String) -> void:
	_remember(who, words)


# --- evidence -----------------------------------------------------------------------------------------------------

var _pairs := []
var _board := {}
var _journal_scroll: ScrollContainer


func clear_evidence() -> void:
	facts.clear()
	fact_order.clear()
	later = []
	_pairs.clear()
	_board = {}
	_choice = {"suspect": "", "motive": "", "evidence": {}}
	_answered = ""
	_question = []


func compare(pairs: Array) -> void:
	_pairs = pairs
	if current == "notebook":
		notebook()
	elif current == "board":
		board(_board)


func add_fact(f: Dictionary) -> bool:
	var fresh := not facts.has(f.id)
	facts[f.id] = f
	if fresh:
		fact_order.append(f.id)
	if current == "notebook":
		notebook()
	elif current == "board":
		board(_board)
	elif current == "lock" and f.spot == _lock_spot and f.shared:
		close()
	return fresh


func unshared() -> int:
	return facts.values().filter(func(f: Dictionary) -> bool: return not f.shared).size()


func notebook() -> void:
	var offset := _journal_scroll.scroll_vertical if current == "notebook" else 0
	_open("notebook", 0.35)
	var sheet := Look.sheet(Vector2(34, 26))
	var col := Look.column(14)
	sheet.add_child(col)
	var head := _head("Rucksack")
	if unshared() > 0:
		var count := Look.label(tr("Not shared yet (%d)") % unshared(), Look.sans_bold, 17, Look.AMBER)
		head.add_child(count)
		head.move_child(count, 1)
	var past := _round(&"chat", func() -> void: _show_history("notebook"))
	past.tooltip_text = "What has been said"
	head.add_child(past)
	head.move_child(past, 1)
	for card: Dictionary in catalogue.get("cards", []):
		if card.id == catalogue.selected:
			var title := Look.label(card.title, Look.serif_italic, 23, Look.IVORY)
			title.size_flags_vertical = SIZE_SHRINK_CENTER
			head.add_child(title)
			head.move_child(title, 1)
	col.add_child(head)
	var scroll := ScrollContainer.new()
	_journal_scroll = scroll
	scroll.custom_minimum_size = Vector2(820, minf(_tall() - 180.0, 440.0 if facts.is_empty() else 700.0))
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	col.add_child(scroll)
	var list := Look.column(18)
	list.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.add_child(list)
	list.add_child(_worn())
	list.add_child(_carried())
	list.add_child(Look.rule(Color(Look.IVORY, 0.12)))
	if not _pairs.is_empty():
		list.add_child(Look.label("These clues disagree", Look.serif, 25, Look.AMBER))
		for pair: Dictionary in _pairs:
			list.add_child(_comparison(pair, false))
	list.add_child(Look.label("What we know", Look.serif, 25, Look.IVORY))
	if facts.is_empty():
		list.add_child(Look.paragraph("Nothing yet. Evidence you find is kept here. Only you can see it until you show the others.", Look.sans, 18, Look.IVORY, 760))
	var newest := fact_order.duplicate()
	newest.reverse()
	var ordered := newest.filter(func(id: String) -> bool: return not facts[id].shared)
	ordered.append_array(newest.filter(func(id: String) -> bool: return facts[id].shared))
	for id: String in ordered:
		var f: Dictionary = facts[id]
		var item := Look.row(24)
		var mark := Look.icon(&"diamond", 14, Look.AMBER)
		mark.size_flags_vertical = SIZE_SHRINK_BEGIN
		item.add_child(mark)
		var text := Look.column(3)
		text.size_flags_horizontal = SIZE_EXPAND_FILL
		text.add_child(Look.label(CATEGORY.get(f.category, ""), Look.sans, 14, Look.AMBER))
		text.add_child(Look.paragraph(f.title, Look.serif, 25, Look.IVORY))
		text.add_child(Look.paragraph(f.text, Look.sans, 16, Color(Look.IVORY, 0.92), 500))
		item.add_child(text)
		if f.shared:
			var shown := Look.label("Everyone knows", Look.sans, 14, Color(Look.IVORY, 0.7))
			shown.size_flags_vertical = SIZE_SHRINK_BEGIN
			item.add_child(shown)
		else:
			var actions := Look.column(6)
			actions.add_child(Look.label("Not shared", Look.sans_bold, 15, Look.AMBER))
			actions.add_child(Look.button("Show the others", func() -> void: act.emit("fact", "share", f.id), true))
			item.add_child(actions)
		list.add_child(item)
		if id != ordered.back():
			list.add_child(Look.rule(Color(Look.IVORY, 0.12)))
	_centre(sheet)
	scroll.set_deferred("scroll_vertical", offset)


func _comparison(pair: Dictionary, full: bool) -> Control:
	var col := Look.column(8)
	var row := Look.row(18)
	for id: String in [pair.left, pair.right]:
		var card := Look.column(4)
		card.size_flags_horizontal = SIZE_EXPAND_FILL
		card.add_child(Look.paragraph(facts[id].title, Look.serif, 21, Look.IVORY))
		if full:
			card.add_child(Look.paragraph(facts[id].text, Look.sans, 15, Look.GLACIER))
		row.add_child(card)
	col.add_child(row)
	var why := Look.row(12)
	var words := Look.paragraph(pair.text, Look.sans_bold, 16, Look.AMBER)
	words.size_flags_horizontal = SIZE_EXPAND_FILL
	why.add_child(words)
	if not full:
		var caption := "Unpin from board" if pair.pinned else "Pin together"
		why.add_child(Look.button(caption, func() -> void:
			act.emit("board", "unpin" if pair.pinned else "pin", pair.id), not pair.pinned))
	col.add_child(why)
	col.add_child(Look.rule())
	return col


func console(which: String, value: int) -> void:
	var label := "Relay channel" if which == "console_a" else "Relay bearing"
	_open("console", 0.2)
	var sheet := Look.sheet()
	var col := Look.column(16)
	sheet.add_child(col)
	col.add_child(_head(label))
	var dial := Look.row(6)
	for i in range(1, 10):
		var b := Look.button(str(i), func() -> void:
			act.emit(which, "set", str(i))
			console(which, i), i == value)
		b.custom_minimum_size = Vector2(maxf(56, Look.finger), 60)
		dial.add_child(b)
	col.add_child(dial)
	col.add_child(Look.paragraph("Both consoles have to be set right at the same time. The numbers are somewhere in the valley. What you have found is in the book.", Look.sans, 17, Look.IVORY, 540))
	_centre(sheet)
	(dial.get_child(value - 1) as Button).grab_focus()


## Keep the wheels where the player left them after a wrong answer.
var _wheels: Array[Label] = []
var _lock_spot := ""


func lock(d: Dictionary) -> void:
	var keep: bool = current == "lock" and d.spot == _lock_spot and d.reply != "" and _wheels.size() == int(d.digits)
	_lock_spot = d.spot
	var previous := _wheels.duplicate() if keep else []
	_wheels.clear()
	_open("lock", 0.3)
	var sheet := Look.sheet(Vector2(30, 22))
	var col := Look.column(12)
	sheet.add_child(col)
	col.add_child(_head(d.title))
	col.add_child(Look.paragraph(d.text, Look.sans, 18, Look.IVORY, 600))
	var row := Look.row(18)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	col.add_child(row)
	for i in int(d.digits):
		if d.clock and i == 2:
			row.add_child(Look.label(":", Look.sans, 32, Look.AMBER))
		var wheel := Look.column(4)
		var digit := Look.label(previous[i].text if keep else "0", Look.sans_bold, 34, Look.IVORY)
		digit.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_wheels.append(digit)
		wheel.add_child(_round(&"plus", func() -> void: digit.text = str((digit.text.to_int() + 1) % 10), 52))
		wheel.add_child(digit)
		wheel.add_child(_round(&"minus", func() -> void: digit.text = str((digit.text.to_int() + 9) % 10), 52))
		row.add_child(wheel)
	if d.reply == "missing":
		col.add_child(Look.label("A piece is missing. Check the clues first.", Look.sans, 17, Look.AMBER))
	elif d.reply == "wrong":
		col.add_child(Look.label("A click. Then nothing. Try again.", Look.sans, 17, Look.AMBER))
	var actions := Look.row(10)
	var submit := Look.button("Try it", func() -> void:
		var entry := ""
		for wheel in _wheels:
			entry += wheel.text
		act.emit(d.spot, "examine", entry), true)
	actions.add_child(submit)
	if d.talent != "":
		actions.add_child(Look.button(d.talent, func() -> void: act.emit(d.spot, "examine", "talent")))
	actions.add_child(Look.button("Force it (loud)", func() -> void: act.emit(d.spot, "examine", "force")))
	col.add_child(actions)
	_centre(sheet)
	submit.grab_focus()


func board(b: Dictionary) -> void:
	_board = b
	_open("board", 0.4)
	var sheet := Look.sheet(Vector2(34, 24))
	var col := Look.column(12)
	sheet.add_child(col)
	col.add_child(_head(b.question) if b.has("question") else _head("Who killed Aksel?"))
	var across := Look.row(36)
	col.add_child(across)
	var left := Look.column(8)
	left.custom_minimum_size.x = 440
	left.size_flags_horizontal = SIZE_EXPAND_FILL
	var people := GridContainer.new()
	people.columns = 2
	people.add_theme_constant_override("h_separation", 8)
	people.add_theme_constant_override("v_separation", 8)
	_options(people, b.suspects, "suspect")
	left.add_child(people)
	left.add_child(_gap(2))
	left.add_child(Look.label("Why?", Look.serif, 24, Look.IVORY))
	_options(left, b.motives, "motive")
	var room := _tall() - (292.0 if touch else 250.0)
	var side := ScrollContainer.new()
	side.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	side.follow_focus = true
	side.add_child(left)
	across.add_child(side)
	var fit := func() -> void: side.custom_minimum_size.y = minf(left.get_combined_minimum_size().y, room)
	left.minimum_size_changed.connect(fit)
	var right := Look.column(6)
	right.add_child(Look.label("What proves it?", Look.serif, 24, Look.IVORY))
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(minf(size.x - inset.x - inset.z - 580.0, 510.0), clampf(room - 36.0, 200.0, 340.0))
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var list := Look.column(6)
	list.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.add_child(list)
	for pair: Dictionary in _pairs:
		if pair.pinned:
			list.add_child(_comparison(pair, true))
	for id in fact_order:
		if facts[id].category in ["memory", "keepsake", "orm"]:
			continue
		var title: String = facts[id].title
		if not facts[id].shared:
			title += "  ·  " + tr("Not shared")
		var pick := _toggle(title, _choice.evidence.has(id))
		pick.toggled.connect(func(on: bool) -> void:
			if on:
				_choice.evidence[id] = true
			else:
				_choice.evidence.erase(id))
		list.add_child(pick)
	right.add_child(scroll)
	across.add_child(right)
	var foot := Look.row()
	var missing := Look.label("", Look.sans, 16, Color("ffc3b3"))
	missing.size_flags_vertical = SIZE_SHRINK_CENTER
	foot.add_child(Look.button("Make your accusation" if _alone else "Put it to the others", func() -> void:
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
	_question = []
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
	Look.dress(b, false, Vector2(14, 6))
	b.toggle_mode = true
	b.button_pressed = on
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.custom_minimum_size.y = maxf(42, Look.finger)
	b.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	b.add_theme_font_override("font", Look.sans)
	b.add_theme_font_size_override("font_size", 16)
	return b


func vote(v: Dictionary, mine: bool, by: String) -> void:
	var target := "board:%d" % int(v.n) if v.has("n") else "board"
	var which := "%s|%s|%s|%s|%s" % [v.get("n", 0), v.by, v.suspect, v.motive, ",".join(v.evidence)]
	_question = []
	if mine or which == _answered:
		if current == "vote":  # an older question, and this one is not for them
			close()
		return
	_question = [v, mine, by]
	_open("vote", 0.3)
	var sheet := Look.sheet()
	var col := Look.column(12)
	sheet.add_child(col)
	col.add_child(Look.label(tr("%s says it was %s") % [by, String(v.suspect).get_slice(",", 0)], Look.serif, 32, Look.IVORY))
	col.add_child(Look.paragraph(v.motive, Look.sans, 18, Look.IVORY, 540))
	var names: Array = v.evidence.map(func(id: String) -> String: return facts[id].title if facts.has(id) else "?")
	col.add_child(Look.paragraph(tr("Evidence: ") + ", ".join(names), Look.sans, 16, Color(Look.IVORY, 0.9), 540))
	col.add_child(Look.paragraph("Voting ends after a minute and a half. Only the votes cast count.", Look.sans, 15, Color(Look.IVORY, 0.75), 540))
	var buttons := Look.row()
	buttons.add_child(Look.button("Agree", func() -> void:
		_answered = which
		_question = []
		act.emit(target, "vote", "yes")
		close(), true))
	buttons.add_child(Look.button("Disagree", func() -> void:
		_answered = which
		_question = []
		act.emit(target, "vote", "no")
		close()))
	col.add_child(buttons)
	_centre(sheet)


# --- map, menu and ending -----------------------------------------------------------------------------------------

func show_map() -> void:
	if map == null:
		return
	var root := _open("map", 0.5)
	root.gui_input.disconnect(_dismiss)
	root.add_child(map)
	map.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	map.inset = inset
	map.opened(facts, fact_order)
	var x := _round(&"cross", close, 48)
	x.set_anchors_and_offsets_preset(PRESET_TOP_RIGHT)
	x.offset_left = -80 - inset.z
	x.offset_right = -18 - inset.z
	x.offset_top = 26 + inset.y
	x.offset_bottom = 74 + inset.y
	root.add_child(x)


func menu(room: String, hosting := false, playing := true) -> void:
	var from := current
	_open("menu", 0.5)
	_root.gui_input.disconnect(_dismiss)
	var pane := SettingsPane.new()
	_pane = pane
	pane.touch = touch
	pane.room = room
	pane.hosting = hosting
	pane.playing = playing
	pane.others = others
	pane.mute = mute
	var out := func() -> void:
		if from == "title":
			title(_name, _code)
		elif from == "lobby":
			lobby(company, room, hosting)
		else:
			close()
	pane.back.connect(out)
	pane.leave.connect(leave.emit)
	pane.changed.connect(func(key: String) -> void: setting.emit(key))
	_root.add_child(pane)


static func night(narrative: Array) -> String:
	var sentences := PackedStringArray()
	for line: Dictionary in narrative:
		sentences.append(line.text if line.args.is_empty() else line.text % line.args)
	return " ".join(sentences)


func ending(e: Dictionary, mine: int) -> void:
	_question = []
	_open("ending", 0.5)
	var sheet := Look.sheet(Vector2(28, 18))
	var across := Look.row(32)
	sheet.add_child(across)
	var tall := minf(_root.size.y - 72, 612)
	var story := ScrollContainer.new()
	story.custom_minimum_size = Vector2(520, tall)
	story.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	across.add_child(story)
	var left := Look.column(10)
	story.add_child(left)
	left.add_child(Look.paragraph(e.title, Look.serif, 40, Look.IVORY, 490))
	left.add_child(Look.paragraph(tr(e.text) % e.who if e.get("who", "") != "" else e.text, Look.sans, 17, Look.IVORY, 490))
	if e.has("after"):
		left.add_child(Look.paragraph(e.after, Look.sans, 17, Color(Look.IVORY, 0.92), 490))
	var lost: bool = e.outcome == "lost"
	left.add_child(Look.label("How the flames went out" if lost else ("What happened" if e.get("solved", true) else "What you missed"), Look.serif, 25, Look.AMBER))
	if e.has("accused"):
		var named: Array = e.accused.map(func(who: String) -> String: return who.get_slice(",", 0))
		left.add_child(Look.paragraph(tr("You accused %s, but it didn't hold up.") % (named[0] if named.size() == 1 else tr("%s and %s") % [", ".join(named.slice(0, -1)), named.back()]), Look.sans_bold, 16, Look.IVORY, 490))
	var account := night(e.get("night", []))
	if account != "":
		left.add_child(Look.paragraph(account, Look.sans_bold, 16, Look.IVORY, 490))
	for line: String in e.chain:
		left.add_child(Look.paragraph(line, Look.sans, 15, Color(Look.IVORY, 0.92), 490))
	if lost:
		var cost := {}  # the same thing twice is one line
		for f: Array in e.out:
			var said := (tr("The cold took %s") if f[0] == "snow" else tr("%s was left in the ice")) % f[2]
			cost[said] = cost.get(said, 0) + 1
		for said: String in cost:
			left.add_child(Look.paragraph(said + (" × %d" % cost[said] if cost[said] > 1 else ""), Look.sans, 15, Color(Look.IVORY, 0.92), 490))
		left.add_child(Look.paragraph("Help up anyone who falls, and leave nobody in the ice. Open a sealed chest or free a friend with the signs to light a flame again.", Look.sans, 15, Color(Look.IVORY, 0.75), 490))
	var right := Look.column(12)
	right.custom_minimum_size.x = 390
	across.add_child(right)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_vertical = SIZE_EXPAND_FILL
	right.add_child(scroll)
	var results := Look.column(10)
	results.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.add_child(results)
	for p: Dictionary in e.party:
		var c := Look.column(2)
		c.add_child(Look.paragraph(p.name + (", " + p.title if p.title != "" else ""), Look.serif, 23, Look.AMBER if int(p.id) == mine else Look.IVORY))
		c.add_child(Look.paragraph(tr("Found %d clues. Brought down %d. Flew %d m. Hit %d of %d shots.") % [p.stats.found, p.stats.downs, p.stats.flown,
			p.stats.hits, p.stats.shots], Look.sans, 15, Color(Look.IVORY, 0.9), 320))
		results.add_child(c)
	var actions := Look.row()
	right.add_child(actions)
	var again := Look.button("Play again", func() -> void:
		close()
		act.emit("self", "again", "lobby"), true)
	again.size_flags_horizontal = SIZE_EXPAND_FILL
	again.custom_minimum_size.y = 62 if touch else 52
	actions.add_child(again)
	if not touch:
		again.grab_focus.call_deferred()
	actions.add_child(Look.button("Leave", func() -> void: leave.emit()))
	_centre(sheet)


## A tap beside a field is done with it.
func _put_keyboard_away(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and get_viewport().gui_get_focus_owner() is LineEdit:
		get_viewport().gui_release_focus()


func _dismiss(event: InputEvent) -> void:
	if (event is InputEventMouseButton or event is InputEventScreenTouch) and event.pressed:
		close()
