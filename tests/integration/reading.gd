extends "chaos.gd"
## node tests/integration/chaos.mjs --reading 77
## Real case messages, native Godot text shaping. Raw phone and 4:3 tablet sizes,
## plus logical canvas sizes after the project's expand mode and touch scale.

const SIZES := [Vector2i(1660, 764), Vector2i(1024, 768), Vector2i(1303, 600), Vector2i(1280, 960), Vector2i(1366, 1024)]
var issues := {}
var checked := 0
var seen := {}
var danish := false
var ui_words: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/words/da.json"))


func _evening() -> String:
	for language in ["da", "en"]:
		await _read_in(language)
		print("checked ", checked, " labels and buttons in ", language, " on ", seen.keys())
		checked = 0
		seen.clear()
	if not issues.is_empty():
		_fail("%d layout or language problems" % issues.size())
	return "reading both stories in Danish and English"


func _read_in(language: String) -> void:
	danish = false
	Prefs.choose("language", language)
	for a in apps:
		a.input.touch_mode = true
		a.get_viewport().size = SIZES[a.me]
		a.screens.close()
		a._on_lobby(a._company)
		await _act(a, "self", "lang", language)
	danish = language == "da"
	for story in ["borrowed_light", "silent_relay"]:
		await _act(apps.front(), "self", "story", story)
		await _inspect("lobby")
		await _begin(story)
		await _notice()
		for stage: Dictionary in room.case.data.stages:
			phase = story + "/" + stage.id
			await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.case_state.get("stage") == stage.id), "stage on all five clients")
			if stage.id in ["crossing", "find_aksel", "accuse"]:
				for resident in room.residents:
					await _visit(apps[0], resident.key, "talk")
			if stage.id == "relay":
				for a in apps:
					a._release_for_ui()
					a.screens.console("console_a", 1)
				await _inspect("console")
				for a in apps:
					_close(a)
			if stage.id == "accuse":
				for action in [&"notebook", &"map", &"menu"]:
					for a in apps:
						a._on_ui(action)
					await _inspect(action)
					if action == &"notebook":
						for a in apps:
							a.screens._show_history("notebook")
						await _inspect("history")
					for a in apps:
						_close(a)
			await _finish_stage(stage.id, story == "borrowed_light")
		await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a.screens.current == "ending"), "last pages")
		await _inspect("ending")
		await _replay()


func _message(m: Dictionary, a: App) -> void:
	super(m, a)
	if danish and m.t in ["stories", "opening", "obj", "chapter", "hint", "dlg", "goal", "read", "fact", "lock", "conflicts", "vote", "board", "end"]:
		_translated(m)


func _translated(v: Variant) -> void:
	if v is String and room.company.words.da.get(v, v) != v:
		_problem("English on wire " + v)
	elif v is Dictionary:
		for value: Variant in v.values():
			_translated(value)
	elif v is Array:
		for value: Variant in v:
			_translated(value)


func _visit(a: App, key: String, verb: String, arg := "") -> void:
	if verb not in ["examine", "board", "talk", "ask"]:
		await super(a, key, verb, arg)
		return
	var at := room._spot(key)
	for r in room.residents:
		if r.key == key:
			at = r.pos
	for user in apps:
		_near(user, at)
		user._act(key, verb, arg)
	for user in apps:
		var req := user._req
		await _until(func() -> bool: return user.replies.has(req), "reader answer")
		if user.replies.get(req) != "":
			_fail("reading %s refused %s" % [key, user.replies.get(req)])
	if verb == "board":
		for user in apps:
			_press(user, "Put it to the others")
	await _inspect(a.screens.current)
	for user in apps:
		_close(user)


func _act(a: App, target: String, verb: String, arg := "") -> void:
	await super(a, target, verb, arg)
	if verb == "propose":
		await _inspect("vote", a)


func _inspect(which: String, except: App = null) -> void:
	for i in 5:
		await process_frame
	for a in apps:
		if a == except:
			continue
		var ui := a.screens
		if ui.current != which or which == "":
			_fail("expected %s, saw %s" % [which, ui.current])
			return
		seen[which] = true
		if Vector2i(ui.size) != SIZES[a.me]:
			_fail("unexpected canvas size " + str(ui.size))
		var bounds := Rect2(Vector2.ZERO, ui.size).grow(1)
		for node: Control in ui._root.find_children("*", "Control", true, false):
			if not node.is_visible_in_tree() or not (node is Label or node is Button) or node.text == "":
				continue
			checked += 1
			var words: String = node.tr(node.text) if node.can_auto_translate() else node.text
			if danish and which == "notebook" and Kit.SPELLS.values().any(func(spell: Dictionary) -> bool: return spell.name == words):
				_problem("English spell " + words)
			if danish and ui_words.get(words, words) != words:
				_problem("English control " + words)
			var description := "%s %s %s" % [ui.size, which, words.left(55)]
			var box := node.get_global_rect()
			var parent := node.get_parent()
			var scroll := false
			while parent != ui._root:
				if parent is ScrollContainer:
					scroll = true
					var view: Rect2 = parent.get_global_rect()
					if parent.horizontal_scroll_mode == ScrollContainer.SCROLL_MODE_DISABLED and (box.position.x < view.position.x - 1 or box.end.x > view.end.x + 1):
						_problem("scroll clipped " + description)
				parent = parent.get_parent()
			if not scroll and not bounds.encloses(box):
				_problem("off screen %s %s" % [description, box])
			if node.autowrap_mode == TextServer.AUTOWRAP_OFF and not words.contains("\n"):
				var font := node.get_theme_font("font")
				var width := font.get_string_size(words.to_upper() if node is Label and node.uppercase else words, HORIZONTAL_ALIGNMENT_LEFT, -1, node.get_theme_font_size("font_size")).x
				if node is Button:
					width += node.get_theme_stylebox("normal").get_minimum_size().x
				if width > box.size.x + 1:
					_problem("too wide %s %.0f in %.0f" % [description, width, box.size.x])


func _problem(what: String) -> void:
	if not issues.has(what):
		print("problem ", phase, " ", what)
		issues[what] = true


func _notice() -> void:
	var a := apps[1]
	a.hud._toasts.clear()
	_near(a, room._spot("board"))
	a._act("board", "board", "")
	var req := a._req
	await _until(func() -> bool: return a.replies.has(req), "early board reply")
	if a.replies.get(req) != "too_early" or not a.hud._toasts.any(func(t: Array) -> bool: return t[0] == ("Ikke endnu" if danish else "Not yet")):
		_fail("wrong language for the early board notice " + str(a.hud._toasts))
