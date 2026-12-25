class_name Hud
extends Control
## In-play overlay. Drawn in one pass and kept to what the moment needs: what isn't in use fades away. Plan: docs/04d-interface.md.

signal ui_action(action: StringName)
signal watch  # while down: look at the next of the others

const PORTRAIT := 23.0
const HINT_FOR := 8.0  # seconds, and then again after
const HINT_EVERY := 26.0
const NOTICE := 370.0  # how wide words in the middle may run, clear of the objective on one side and the buttons on the other
## What did the harm, in words.
const DANGER := {"frostling": 1, "sentinel": 2, "drifter": 2, "warden": 3, "first": 5}  # shown beside the name
const HARM := {"frostling": "Frostling", "sentinel": "Still One", "warden": "Warden", "drifter": "Drifter", "first": "The First", "lance": "Ice lance", "ring": "Frost ring", "water": "Freezing water",
	"gaunt": "The Gaunt", "blind": "The blind one", "stone": "Wrong stone", "serpent": "The serpent"}
const FLAMES := "Seven flames burn at the lodge. They are lives, and you share them. When the last one goes out, you all lose"
const PINGS := {&"danger": ["warning", "Danger"], &"look": ["sight", "Look here"], &"gather": ["flag", "Gather here"]}

var hp := 100
var bound := -1  # while a wound is open: how far it has been bound, in fifths
var full := 100
var breath := 100.0
var weapon := Weapon.WeaponState.new()
var lands := Vector3.INF  # where the arrow on the string would strike
var who := -1
var cast := 0  # ticks until the next spell
var cast_of := 1  # ticks the last one costs
var sight_wait := 0.0
var aiming := false
var in_danger := false
var flying := false
var height := 0.0
var yaw := 0.0
var eye := Vector3.ZERO
var downed_for := -1.0
var watching := ""
var watchable := 0  # how many there are to choose between
var gate := -1.0  # seconds until the gate closes behind whoever has gone through
var through := false
var helper := ""  # who is helping you up
var hold := 0.0
var objective := ""
var goal := ""
var prompt := ""
var prompt_at := Vector3.INF
var fond := -1.0  # how far an animal has come to trust them, or -1
var fond_at := Vector3.INF
var marker := Vector3.INF
var marker_close := 18.0  # nearer than this the mark goes out
var marker_door := false  # it is on the door they have to go through first
var marker_name := ""
var waypoints: Array[Dictionary] = []  # {"at", "name", "mine"}
var pings: Array[Dictionary] = []  # {"at", "kind", "name", "left"}
var clue_marks: Array[Array] = []  # [where, seconds left]
var air: Array[Vector3] = []  # where the wind goes up
var connection := ""
var lost := false  # nobody knows where the others are; whoever isn't near isn't shown
var mates: Array[Dictionary] = []  # {"id", "name", "at", "hp" 0..1, "down", "face", "talking", "away"}
var touch := false
var pad := false  # a controller is in use
var on_glass := false  # a phone or a tablet, whatever it is played with: its words are larger
var inset := Vector4.ZERO:
	get: return inset / scale.x
var on_target := false
var unshared := 0
var unread := 0
var wheel := &"closed"  # the choice of marks, and which one the hand is on
var threats: Array[Vector3] = []  # what is about to strike and can't be seen from here
var relics: Array = []  # carried
var relics_seen := 0.0  # seconds they are still shown after one was found
var held_at := Vector3.INF  # the ring of ice a friend is shut into
var held_name := ""
var signs: Array = []  # what glows inside it, for whoever is in there
var signs_got := 0
var busy: Array = []  # what is being opened: [where, words, 0..1]
var needle := Vector3.INF  # what an Old Compass points at
var _banner := ""
var _banner_age := 9.0
var _name_wide := 0.0
var _caption := ""
var _caption_by := ""
var _caption_left := 0.0
var caption_box := Rect2()  # where the spoken line stands now, empty while nobody speaks
var _progress := -1.0  # a seal giving way
var _progress_seen := 0.0
var _hit := 0.0
var _hit_heavy := false
var _hurt := 0.0
const FLAME_FOR := 7.0
const LOSS_FOR := 2.6
const DEALT_FOR := 0.95
var _objective_age := 0.0
var flames := Flames.ALL
var foes: Array[Array] = []  # those they are fighting: [over its head, how much is left, what it is, seconds to show it]
var struck := {}  # hostile id -> seconds since which that is shown
var _losses: Array[Array] = []  # [amount, what did it, seconds left]
var _dealt: Array[Array] = []  # [where, amount, heavy, seconds gone, aside]
var _hp_was := 1.0  # the share of life the bar still shows as just lost
var _last_harm := ""
var _flame_was := Flames.ALL
var _flame_words := ""
var _flame_left := 0.0
var _fight := 0.0
var _breath_seen := 0.0
var _hp_seen := 0.0
var _flight := 0.0
var _toasts: Array[Array] = []
var _pen := Brush.new()
var _shown := 3  # how many of them there was room for; the others wait their turn
var roof := 0.0  # nothing in the middle stands higher than this while a line is being written
var _heard := Rect2()  # where the notices stood a moment ago, so that a prompt goes under them
var _told := Rect2()  # where the objective stands now, so that a tag or a line of chat keeps clear of it
var _last_team_hint := ""
var _blows: Array[Array] = []  # [where it came from, seconds left]
var _spread := 0.0
var _hit_last := false
var _hit_long := 0.22
var _prompt_box := Rect2()
var _red: GradientTexture2D


## Only local teaching progress lives here. No names, case data or room identifiers.
const GUIDE_FILE := "user://first_steps.cfg"
static var _guide: ConfigFile
var _help_near := false
var _riding := false
var _pending_tip := {}
var _hint := ""
var _hint_age := 0.0


static func tips_on() -> bool:
	if _guide == null:
		_guide = ConfigFile.new()
		if not Prefs.ephemeral and FileAccess.file_exists(GUIDE_FILE):
			_guide.load(GUIDE_FILE)
	return _guide.get_value("tips", "enabled", true)


static func remember(key: String, value := true) -> void:
	if not tips_on() and key != "enabled":
		return
	if _guide.get_value("tips", key, key == "enabled") == value:
		return
	if key == "enabled" and value:  # switched on again: from the first one
		_guide.clear()
	_guide.set_value("tips", key, value)
	if not Prefs.ephemeral:
		_guide.save(GUIDE_FILE)


func guide(input: InputHub, help_near: bool, riding: bool) -> void:
	_help_near = help_near
	_riding = riding
	if not input.enabled or downed_for >= 0.0:
		return
	if input.move.length() > 0.25:
		remember("move")
	if input.look_travel > 0.15:
		remember("look")
	if flying and not riding and input.move.y > 0.5:
		remember("land")


func tried(req: int, action: String) -> void:
	if not tips_on():
		return
	if action == "share":
		_pending_tip[req] = "share"
	elif action in ["examine", "talk", "open", "touch", "pass", "kindle", "take", "ride", "thread", "board", "winch"]:
		_pending_tip[req] = "interact"


func answered(req: int, ok: bool) -> void:
	if _pending_tip.has(req):
		if ok:
			remember(_pending_tip[req])
		_pending_tip.erase(req)


func tip() -> String:
	if not tips_on() or downed_for >= 0.0 or connection != "" or _caption_left > 0.0 or not signs.is_empty():
		return ""
	if _help_near and not _guide.has_section_key("tips", "help"):
		return pressing("Press %s to help, then stay close", "X") if pad else "Tap Help, then stay close" if touch else "Press E to help, then stay close"
	var blade: bool = weapon.kind().how == "melee"
	if blade and weapon.blocking() and not _guide.has_section_key("tips", "counter"):
		return pressing("Press %s to counterattack", "RT") if pad else "Tap fire to counterattack" if touch else "Click to counterattack"
	if in_danger or aiming:
		return ""
	if prompt != "" and not _guide.has_section_key("tips", "interact"):
		return pressing("Press %s to interact", "X") if pad else "Tap the hand to interact" if touch else "Press E to interact"
	if unshared > 0 and not mates.is_empty() and not _guide.has_section_key("tips", "share"):
		return "Open the book to share a clue" if touch or pad else "Press Tab to share a clue"
	if not _guide.has_section_key("tips", "move"):
		return "Move with the left stick" if pad else "Drag the stick to move" if touch else "Move with W A S D"
	if not _guide.has_section_key("tips", "look"):
		if pad:
			return "Look with the right stick"
		if not touch:
			return "Move the mouse to look around"
		return "Swipe on the left to look" if Prefs.on("left_handed") else "Swipe on the right to look"
	if flying and not _riding and marker != Vector3.INF and eye.distance_to(marker) < 70.0 and _guide.has_section_key("tips", "fly") and not _guide.has_section_key("tips", "land"):
		return "Pull the stick back to slow down and land" if pad or touch else "Hold S to slow down and land"
	if blade and flying and not _riding and height > 6.0 and _guide.has_section_key("tips", "fly") and not _guide.has_section_key("tips", "dive"):
		return pressing("Press %s to dive at the ground", "RT") if pad else "Tap fire to dive at the ground" if touch else "Click to dive at the ground"
	if _riding or flying or prompt != "":
		return ""
	if not _guide.has_section_key("tips", "jump"):
		return pressing("Press %s to jump", "A") if pad else "Tap the double arrow to jump" if touch else "Press Space to jump"
	if not _guide.has_section_key("tips", "fly"):
		return pressing("Hold %s in the air to fly", "A") if pad else "Hold jump to fly" if touch else "Press F to fly"
	return ""


## A line that names a button of the controller in their hands.
func pressing(words: String, button: String) -> String:
	return tr(words) % PadNames.word(button)


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	auto_translate_mode = Node.AUTO_TRANSLATE_MODE_ALWAYS
	_red = GradientTexture2D.new()
	_red.gradient = Gradient.new()
	_red.gradient.offsets = [0.0, 0.62, 1.0]
	_red.gradient.colors = [Color(Look.CRIMSON, 0.0), Color(Look.CRIMSON, 0.0), Color("6d1a1f")]
	_red.fill = GradientTexture2D.FILL_RADIAL
	_red.fill_from = Vector2(0.5, 0.5)
	_red.fill_to = Vector2(1.0, 0.98)
	_red.width = 128
	_red.height = 128


## `heavy`: a head, or a blow after a parry. `last`: it went down.
func hit_marker(heavy: bool, last := false) -> void:
	if _hit_last and _hit > 0.0 and not last:
		return
	_hit = 0.4 if last else 0.22
	_hit_long = _hit
	_hit_heavy = heavy
	_hit_last = last


func hurt(from := Vector3.INF, amount := 0, why := "") -> void:
	if amount > 0:
		var what: String = HARM.get(why, "")
		_last_harm = what
		if not _losses.is_empty() and _losses[-1][1] == what and _losses[-1][2] > LOSS_FOR - 0.6:
			_losses[-1][0] += amount
			_losses[-1][2] = LOSS_FOR
		else:
			_losses.append([amount, what, LOSS_FOR])
			if _losses.size() > 3:
				_losses.pop_front()
	_hurt = 1.0
	_hp_seen = 6.0
	_fight = maxf(_fight, 5.0)
	if from != Vector3.INF:
		_blows.append([from, 1.4])


## What a blow or a shot of theirs did, over the one it hit. 0: that was its end.
func dealt(id: int, at: Vector3, amount: int, heavy: bool) -> void:
	struck[id] = 4.0
	_dealt.append([at, amount, heavy, 0.0, [0.0, 26.0, -26.0][_dealt.size() % 3]])
	if _dealt.size() > 12:
		_dealt.pop_front()


func fired() -> void:
	_spread = 1.0
	_fight = 6.0


func set_objective(text: String) -> void:
	if text != objective:
		objective = text
		_objective_age = 0.0


## Marks and words of a room that has been left.
func forget() -> void:
	lost = false
	for shown: Array in [pings, waypoints, clue_marks, _toasts, _blows, threats, foes, _losses, _dealt]:
		shown.clear()
	struck.clear()
	_last_harm = ""
	_caption_left = 0.0
	caption_box = Rect2()
	_flame_left = 0.0
	_banner_age = 9.0
	unread = 0


func remind() -> void:
	_objective_age = 0.0


## Keeps it up for as long as this is asked.
func hold_objective() -> void:
	_objective_age = minf(_objective_age, 4.0)


## Words spoken or remembered, held long enough to read and never in the way of play.
func caption(text: String, seconds: float, by := "") -> void:
	_caption = text
	_caption_by = by
	_caption_left = seconds


## The name of a place, the first time somebody gets there.
func arrive(place: String) -> void:
	if in_danger:
		return  # nobody reads that in a fight
	_banner = place
	_banner_age = 0.0


func seal_progress(amount: float) -> void:
	_progress = amount
	_progress_seen = 1.2


func team_hint(text: String) -> void:
	if not text.is_empty():
		_toasts = _toasts.filter(func(t: Array) -> bool: return t[0] != _last_team_hint)
		_last_team_hint = text
		toast(text, 3.5)


func toast(text: String, seconds := 4.0) -> void:
	text = tr(text)  # drawn directly, without a Label to translate it
	for t in _toasts:
		if t[0] == text:
			t[1] = seconds
			return
	_toasts.append([text, seconds, 0.0])
	if _toasts.size() > 3:
		_toasts.pop_front()


## How many of the seven burn now, and what changed it.
func flame(now: int, words: String) -> void:
	_flame_was = flames
	flames = now
	_flame_words = words
	_flame_left = FLAME_FOR


func corner(i: int) -> Vector2:
	if touch and Prefs.on("left_handed"):
		return Vector2(inset.x + 46 + i * 66, 44 + inset.y)
	return Vector2(size.x - 46 - i * 66 - inset.z, 44 + inset.y)


func _gui_action(at: Vector2) -> StringName:
	for i in (4 if Prefs.on("chat") and not mates.is_empty() else 3):
		if at.distance_to(corner(i)) < 31.0:
			return [&"menu", &"map", &"notebook", &"chat"][i]
	if at.distance_to(lives_at()) < 31.0:
		return &"flames"
	if downed_for < 0 and prompt != "" and _prompt_box.has_point(at):
		return &"interact"
	return &""


func _input(event: InputEvent) -> void:
	if touch and visible and event is InputEventScreenTouch and event.pressed and not event.canceled:
		var action := _gui_action(get_global_transform_with_canvas().affine_inverse() * event.position)
		if connection != "" and action != &"menu":
			return  # nothing would answer, but there is still a way out
		if action != &"":
			get_viewport().set_input_as_handled()
			ui_action.emit(action)
		elif downed_for >= 0.0:
			get_viewport().set_input_as_handled()
			watch.emit()


func _process(delta: float) -> void:
	Look.fit(self, Look.touch_scale(get_viewport_rect().size) if on_glass else Prefs.num("hud_scale"))
	modulate.a = Prefs.num("hud_opacity")
	_hit = maxf(_hit - delta, 0.0)
	_hurt = maxf(_hurt - delta * 0.9, 0.0)
	for b in _blows.duplicate():
		b[1] -= delta
		if b[1] <= 0.0:
			_blows.erase(b)
	for p in pings.duplicate():
		p.left -= delta
		if p.left <= 0.0:
			pings.erase(p)
	for c in clue_marks.duplicate():
		c[1] -= delta
		if c[1] <= 0.0:
			clue_marks.erase(c)
	for shown: Array in [_losses]:
		for l: Array in shown.duplicate():
			l[2] -= delta
			if l[2] <= 0.0:
				shown.erase(l)
	for d in _dealt.duplicate():
		d[3] += delta
		if d[3] > DEALT_FOR:
			_dealt.erase(d)
	for id: int in struck.keys():
		struck[id] -= delta
		if struck[id] <= 0.0:
			struck.erase(id)
	var share := float(hp) / maxf(full, 1.0)
	_hp_was = share if share >= _hp_was else move_toward(_hp_was, share, delta * (0.0 if not _losses.is_empty() and _losses[-1][2] > LOSS_FOR - 0.5 else 0.5))
	_spread = maxf(_spread - delta * 5.0, 0.0)
	_objective_age += delta
	_hint_age += delta
	_flame_left = maxf(_flame_left - delta, 0.0)
	_banner_age += delta
	relics_seen = maxf(relics_seen - delta, 0.0)
	_caption_left = maxf(_caption_left - delta, 0.0)
	_progress_seen = maxf(_progress_seen - delta, 0.0)
	_breath_seen = 2.0 if breath < 99.5 or flying else maxf(_breath_seen - delta, 0.0)
	_fight = maxf(_fight, 4.0) if aiming or in_danger or weapon.reload > 0 else maxf(_fight - delta, 0.0)
	_hp_seen = 4.0 if hp < full or in_danger else maxf(_hp_seen - delta, 0.0)
	_flight = move_toward(_flight, float(flying), delta * 3.0)
	for t: Array in _toasts.slice(0, _shown):
		t[1] -= delta
		t[2] = minf(t[2] + delta * 5.0, 1.0)
		if t[1] <= 0.0:
			_toasts.erase(t)
	queue_redraw()


func _draw() -> void:
	_pen.begin(self)
	var middle := size * 0.5
	var weak := hp * 100 < full * 35
	if _hurt > 0.0 or weak or downed_for >= 0.0:
		var a := maxf(_hurt * 0.75, 0.85 - 1.7 * hp / full if weak else 0.0)
		if weak and not Prefs.on("steady"):
			a *= 0.88 + 0.12 * sin(Time.get_ticks_msec() * 0.005)
		draw_texture_rect(_red, Rect2(Vector2.ZERO, size), false, Color(1, 1, 1, clampf(a, 0.0, 0.9)))
	if downed_for < 0.0:
		_reticle(middle)
		_directions(middle)
	_places(middle)
	_pen.flush()  # what is going on lies over the names
	_blows_dealt()
	_working()
	if held_at != Vector3.INF and eye.distance_to(held_at) > 14.0:
		_pin(held_at + Vector3.UP * 7.0, &"needle", held_name, Look.BLOOD.lightened(0.25), 0.95, middle)
	_pen.flush()
	if not signs.is_empty():
		_signs()
	if wheel != &"closed":
		_pen.flush()
		for c: Array in [[&"danger", Vector2(-96, 10)], [&"look", Vector2(0, -84)], [&"gather", Vector2(96, 10)]]:
			var at: Vector2 = middle + c[1]
			_pen.draw_circle(at, 32.0, Color(Look.SLATE, 0.9))
			_pen.draw_arc(at, 32.0, 0, TAU, 48, Look.AMBER if c[0] == wheel else Color(Look.IVORY, 0.5), 3.0 if c[0] == wheel else 1.5, true)
			Icons.draw(_pen, StringName(PINGS[c[0]][0]), at, 14.0, Look.BLOOD.lightened(0.25) if c[0] == &"danger" else Look.IVORY)
			_centred(at + Vector2(0, 50), tr(PINGS[c[0]][1]), Look.sans_bold, 14, Look.IVORY)
	_pen.flush()  # what belongs to the view lies under what belongs to the glass
	_strip()
	_party()
	_vitals()
	_corner_buttons()
	_pen.flush()
	if prompt != "" and downed_for < 0.0:
		_prompt()
	if fond > 0.0 and downed_for < 0.0 and Rect2(Vector2.ZERO, size).grow(20.0).has_point(_see(fond_at)):  # at the edge of the view it can be a million pixels away
		Kinship.heart(_pen, _see(fond_at), 13.0, fond)
	if downed_for >= 0.0:
		_down(middle)
	_pen.flush()
	if gate >= 0.0 and hold <= 0.0:
		var at := Vector2(middle.x, 128 + inset.y)
		_band(at + Vector2(0, -6), 460, 46, 1.0)
		_centred(at, tr("Waiting for the others, %d" if through else "The gate closes in %d") % ceili(gate), Look.serif, 27, Look.IVORY if gate > 15.0 or through else Look.AMBER)
	if hold > 0.0:
		var w := 320.0
		var at := Vector2(middle.x, 128 + inset.y)
		_band(at + Vector2(0, -6), 460, 46, 1.0)
		_centred(at, tr("Gate opens in %d") % ceili(hold), Look.serif, 27, Look.IVORY)
		_pen.draw_rect(Rect2(at.x - w * 0.5, at.y + 12, w, 3), Color(Look.IVORY, 0.25))
		_pen.draw_rect(Rect2(at.x - w * 0.5, at.y + 12, w * (1.0 - hold / 70.0), 3), Look.AMBER)
	if _progress_seen > 0.0:
		var c := middle + Vector2(0, 74)
		_pen.draw_circle(c, 24.0, Color(Look.INK, 0.45))
		_pen.draw_arc(c, 22, -PI * 0.5, -PI * 0.5 + TAU * _progress, 48, Look.GLACIER, 4.0, true)
	_words()
	_pen.flush()
	var hint := tip()
	if hint != _hint:
		_hint = hint
		_hint_age = 0.0
	if hint != "" and fmod(_hint_age, HINT_EVERY) < HINT_FOR:  # it stands in front of whoever they are playing
		caption_box = _pill(_base() - Vector2(0, maxf(76.0, _lift() + 27.0)), tr(hint), Look.IVORY, Look.AMBER)  # never at the same time as a spoken line
	if connection != "":
		_pen.flush()
		_pill(Vector2(middle.x, middle.y - 90), tr(connection), Look.IVORY, Look.AMBER)
	_pen.flush()


## Whether somebody's whereabouts are known.
func found(mate: Dictionary) -> bool:
	return not lost or eye.distance_to(mate.at) < 45.0


# --- top of the view ----------------------------------------------------------------------------------------------

func _strip() -> void:
	var marks: Array[Dictionary] = []
	if flying:
		var near := air.filter(func(a: Vector3) -> bool: return a.distance_to(eye) < 260.0)
		near.sort_custom(func(a: Vector3, b: Vector3) -> bool: return a.distance_squared_to(eye) < b.distance_squared_to(eye))
		for a: Vector3 in near.slice(0, 8):  # the next few: the wide land has thirty
			marks.append({"at": Compass.bearing(eye, a), "kind": &"air", "colour": Color(Look.IVORY, 0.9), "icon": &"rising"})
	for c in clue_marks:
		marks.append({"at": Compass.bearing(eye, c[0]), "kind": &"clue", "colour": Color(Look.IVORY, minf(c[1], 1.0)), "icon": &"sight"})
	for m in mates.filter(found):
		marks.append({"at": Compass.bearing(eye, m.at), "kind": &"mate", "colour": Look.BLOOD if m.down else Look.GLACIER})
	for w in waypoints:
		marks.append({"at": Compass.bearing(eye, w.at), "kind": &"ping", "colour": Look.IVORY if w.mine else Look.GLACIER, "icon": &"flag"})
	for p in pings:
		marks.append({"at": Compass.bearing(eye, p.at), "kind": &"ping", "colour": Look.BLOOD if p.kind == &"danger" else Look.GLACIER, "icon": StringName(PINGS[p.kind][0])})
	if needle != Vector3.INF:
		marks.append({"at": Compass.bearing(eye, needle), "kind": &"clue", "colour": Color(Look.AMBER.lerp(Look.IVORY, 0.4), 0.9), "icon": &"needle"})
	if marker != Vector3.INF:
		marks.append({"at": Compass.bearing(eye, marker), "kind": &"goal", "colour": Look.AMBER})
	var width := clampf(size.x - 2.0 * maxf(260.0 + inset.x, (366.0 if touch else 300.0) + inset.z), 220.0, 480.0)
	if mates.is_empty():  # the objective stands beside it then
		width = minf(width, NOTICE + 20.0)
	Compass.draw(_pen, Vector2(size.x * 0.5, 34 + inset.y), width, -rad_to_deg(yaw), marks, 0.95)
	if _flight > 0.0:
		var at := Vector2(size.x * 0.5, 90 + inset.y)
		var words := tr("%d m up") % maxi(roundi(height), 0)
		var w := Look.sans_bold.get_string_size(words, 0, -1, 17).x
		_band(at, w + 120, 28, _flight)
		Icons.draw(_pen, &"height", at + Vector2(-w * 0.5 - 8, 0), 10, Color(Look.GLACIER, _flight))
		_text(at + Vector2(-w * 0.5 + 10, 6), words, Look.sans_bold, 17, Color(Look.IVORY, _flight), 0.0, false)


func _party() -> void:
	var flipped := touch and Prefs.on("left_handed")
	var at := Vector2(size.x - inset.z - 290 if flipped else 28 + inset.x, 40 + inset.y)
	for m in mates:
		var c := at + Vector2(PORTRAIT, 0)
		_band(at + Vector2(105, 0), 360, 48, 0.95)
		var ring: Color = Look.BLOOD if m.down else Color(Look.IVORY, 0.85)
		_pen.draw_circle(c, PORTRAIT, Look.SLATE)
		var face := Look.portrait(m.face)
		if face != null:
			_pen.draw_texture_rect(face, Rect2(c - Vector2.ONE * PORTRAIT, Vector2.ONE * PORTRAIT * 2.0), false, Color(1, 0.6, 0.6) if m.down else Color(0.5, 0.55, 0.65) if m.get("away", false) else Color.WHITE)
		else:
			_centred(c + Vector2(0, 8), String(m.name).left(1).to_upper(), Look.serif, 24, Look.IVORY)
		_pen.over = true
		_pen.draw_arc(c, PORTRAIT, 0, TAU, 48, ring, 2.0, true)
		_pen.over = false
		var x := c.x + PORTRAIT + 12
		_text(Vector2(x, c.y - 2), m.name, Look.sans_bold, 15, Look.IVORY)
		if m.talking:
			Icons.draw(_pen, &"voice", Vector2(x + Look.sans_bold.get_string_size(m.name, 0, -1, 15).x + 16, c.y - 7), 7, Look.GLACIER)
		if m.down:
			# Bearing relative to the camera. This stays visible even when the friend is behind us.
			var feet: Vector3 = m.at - Vector3.UP * 2.1
			var turn := deg_to_rad(Compass.bearing(eye, feet)) + yaw
			var distance := "%d m" % roundi(eye.distance_to(feet))
			MapView.arrow(_pen, Vector2(x + 9, c.y + 11), -turn, 8)
			_text(Vector2(x + 26, c.y + 16), distance + "  " + tr("needs help"), Look.sans_bold, 14, Look.IVORY)
		else:
			_segments(Vector2(x, c.y + 7), 92, 4, 4.0, m.hp, Look.BLOOD if m.hp < 0.35 else Look.IVORY, 1.0)
			if m.get("bleeds", false):
				_text(Vector2(x + 100, c.y + 13), tr("bleeding"), Look.sans_bold, 13, Look.BLOOD.lightened(0.35))
			elif m.get("away", false):  # they have put it down, or lost the connection
				_text(Vector2(x + 100, c.y + 13), tr("away"), Look.sans_bold, 13, Look.IVORY)
		at.y += PORTRAIT * 2.0 + 10
	# The objective: full strength when it changes, then it steps back to a small line. It never goes: somebody who had lost sight
	# of it flew about for ten minutes and passed the place at sixteen metres.
	var a := clampf(10.0 - _objective_age, 0.0, 1.0)
	_told = Rect2()
	if objective == "" or downed_for >= 0.0:  # whoever is down has one thing to read
		return
	at.y += 6.0 if not mates.is_empty() else -8.0
	var words := tr(objective)
	var wide := clampf(size.x * 0.5 - NOTICE * 0.5 - 30.0 - (inset.z if flipped else inset.x) - 62.0, 230.0, 380.0)  # the notices stand in the middle
	if flipped:
		at.x = size.x - inset.z - 62.0 - wide
	if a <= 0.0:  # one after the other: two sizes of the same words on top of each other can't be read
		_remind(at, words, minf(wide, 270.0), clampf((_objective_age - 10.0) * 2.0, 0.0, 1.0))
		return
	var tall := Look.serif.get_multiline_string_size(words, 0, wide, 23).y
	var aside := "" if lost else goal  # one thing at a time: first they have to find each other
	_told = Rect2(at.x, at.y - 12, wide + 34, tall + (28 if aside != "" else 8))
	_band(at + Vector2(210, tall * 0.5 - 2 + (11 if aside != "" else 0)), 680, tall + 20 + (24 if aside != "" else 0), a)
	Icons.diamond(_pen, at + Vector2(12, 8), 9.0, Color(Look.AMBER, a), true)
	_text(at + Vector2(34, 15), words, Look.serif, 23, Color(Look.IVORY, a), wide)
	if aside != "":
		_text(at + Vector2(34, 15 + tall - 4), aside, Look.sans, 14, Color(Look.IVORY, a * 0.85))


func _remind(at: Vector2, words: String, wide: float, a: float) -> void:
	var tall := Look.sans_bold.get_multiline_string_size(words, 0, wide, 15).y
	_told = Rect2(at.x, at.y - 12, wide + 34, tall + 8)
	_band(at + Vector2(140, tall * 0.5 - 6), 360, tall + 14, a * 0.75)
	Icons.diamond(_pen, at + Vector2(12, 5), 6.0, Color(Look.AMBER, a), true)
	_text(at + Vector2(28, 10), words, Look.sans_bold, 15, Color(Look.IVORY, a * 0.9), wide)


## The lives the whole party has left: always there, and a tap says what they are.
func _lives() -> void:
	var c := lives_at()
	var fresh := _flame_left > 0.0 and flames != _flame_was
	_pen.draw_circle(c, 24, Color(Look.INK, Look.solid(0.52)))
	if fresh:
		_pen.draw_arc(c, 26, 0, TAU, 40, Look.AMBER, 3.0, true)
	Icons.flame(_pen, c + Vector2(-8, 0), 11, 1.0, flames > 0)
	_text(c + Vector2(4, 7), str(flames), Look.sans_bold, 19, Look.BLOOD.lightened(0.35) if flames <= 2 else Look.IVORY, 0.0, false)


func lives_at() -> Vector2:
	return corner((4 if Prefs.on("chat") and not mates.is_empty() else 3) if touch else (1 if unread > 0 else 0))


func _corner_buttons() -> void:
	_lives()
	if not touch:
		if unread > 0:
			Icons.draw(_pen, &"chat", corner(0), 11, Look.GLACIER)
			_text(corner(0) + Vector2(-54, 5), tr("Enter"), Look.sans, 13, Look.IVORY)
		return
	for i in (4 if Prefs.on("chat") and not mates.is_empty() else 3):
		var c := corner(i)
		_pen.draw_circle(c, 24, Color(Look.INK, Look.solid(0.52)))
		_pen.draw_arc(c, 24, 0, TAU, 40, Color(Look.IVORY, 0.45), 1.5, true)
		Icons.draw(_pen, [&"gear", &"map", &"book", &"chat"][i], c, 11, Look.IVORY)
		if (i == 2 and unshared > 0) or (i == 3 and unread > 0):
			Icons.diamond(_pen, c + Vector2(18, -18), 7, Look.AMBER, true)


# --- bottom of the view -------------------------------------------------------------------------------------------

## Middle of the free space along the bottom edge: between the stick and the buttons on glass, the centre otherwise.
func _base() -> Vector2:
	var x := size.x * 0.5
	if touch:
		x += (inset.x - inset.z) * 0.5 + (76.0 if Prefs.on("left_handed") else -76.0)
	return Vector2(x, size.y - 30 - inset.w)


## How far above that edge words have to stand: over what hangs above the bars when somebody is hurt or carries something.
func _lift() -> float:
	var over := 34.0 if touch else 48.0
	if bound >= 0:
		over = maxf(over, 42.0)
	if not relics.is_empty() and maxf(relics_seen, _fight) > 0.0:
		over = maxf(over, _pockets() + 22.0)
	return over


## Their own blows, in numbers where they landed, and what is left of whoever took them.
func _blows_dealt() -> void:
	for f in foes:
		var at := _see(f[0])
		if at == Vector2.INF or eye.distance_to(f[0]) > 90.0 or not get_rect().grow(60.0).has_point(at):
			continue
		var a := clampf(f[3], 0.0, 1.0)
		_pen.draw_rect(Rect2(at - Vector2(47, 5), Vector2(94, 10)), Color(Look.INK, 0.7 * a))
		_pen.draw_rect(Rect2(at - Vector2(45, 3), Vector2(90 * clampf(f[1], 0.0, 1.0), 6)), Color(Look.BLOOD.lightened(0.12), a))
		_centred(at + Vector2(0, 21), tr(f[2]), Look.sans_bold, 14, Color(Look.IVORY, a))  # the numbers rise above it
		for i: int in f[4]:
			var mark := at + Vector2(-42.0 + i * 11.0, -12.0)  # over the bar, where its body can't hide them
			_pen.draw_colored_polygon(PackedVector2Array([mark + Vector2(0, -4), mark + Vector2(4, 0), mark + Vector2(0, 4), mark + Vector2(-4, 0)]), Color(Look.AMBER, a))
	for d in _dealt:
		var at := _see(d[0])
		if at == Vector2.INF:
			continue
		var t: float = d[3] / DEALT_FOR
		var a := clampf((1.0 - t) * 2.5, 0.0, 1.0)
		var said: String = str(d[1]) if d[1] > 0 else tr("Defeated")
		_centred(at + Vector2(d[4], -14.0 - (0.0 if Prefs.on("steady") else 46.0 * (1.0 - pow(1.0 - t, 2.0)))), said, Look.sans_bold, 30 if d[2] else 23, Color(Look.AMBER.lightened(0.15) if d[2] else Look.IVORY, a))


func _pockets() -> float:
	return 58.0 if bound >= 0 else 46.0 if hp * 100 < full * 35 else 30.0


func _vitals() -> void:
	var at := _base()
	var life := clampf(maxf(_hp_seen, _fight), 0.0, 1.0)
	var wind := clampf(maxf(_breath_seen, _fight), 0.0, 1.0)
	var arms := clampf(_fight, 0.0, 1.0)
	var kind := weapon.kind()
	var counted: bool = kind.mag > 0
	var small := touch and size.x < 1400.0
	var heart_w := 150.0 if small else 196.0
	var breath_w := 112.0 if small else 150.0
	var ammo_w := 106.0
	var slots := 0.0 if touch else 118.0
	var total := 26 + heart_w + 34 + breath_w + (18 + slots if slots > 0.0 else 0.0) + 16 + ammo_w
	var x := at.x - total * 0.5
	var y := at.y
	var weak := hp * 100 < full * 35
	if life > 0.0 or wind > 0.0:
		for bar: Array in [[x + 13 + heart_w * 0.5, heart_w, life], [x + 43 + heart_w + breath_w * 0.5, breath_w, wind]]:
			_band(Vector2(bar[0], y), bar[1] + 110, 26, bar[2] * 0.62)
	if life > 0.0:
		Icons.heart(_pen, Vector2(x + 9, y), 9, Color(Look.BLOOD, life))
		if _hp_was > float(hp) / full + 0.005:  # what the last blow took, before it fades
			_segments(Vector2(x + 26, y - 4), heart_w, 5, 9.0, _hp_was, Look.AMBER, life)
		_segments(Vector2(x + 26, y - 4), heart_w, 5, 9.0, float(hp) / full, Color(Look.BLOOD.lightened(0.12) if weak else Look.BLOOD, 1), life)
		if bound >= 0:
			_text(Vector2(x + 26, y - 12), tr("Bleeding. Stand still"), Look.sans_bold, 13, Color(Look.IVORY, life))
			for i in 5:
				_pen.draw_rect(Rect2(x + 26 + i * 12, y - 34, 9, 4), Look.AMBER if i < bound else Color(Look.IVORY, 0.3))
		elif weak:
			_text(Vector2(x + 26, y - 12), tr("Badly hurt"), Look.sans_bold, 13, Color(Look.IVORY, life))
	var up := y - _pockets() - (30.0 if not relics.is_empty() else -6.0)
	for i in _losses.size():
		var l: Array = _losses[_losses.size() - 1 - i]
		var a := clampf(l[2], 0.0, 1.0)
		var fresh: float = clampf((l[2] - LOSS_FOR + 0.25) * 4.0, 0.0, 1.0) * (0.0 if Prefs.on("steady") else 1.0)
		var said := "-%d" % l[0]
		var big := 26 + roundi(8.0 * fresh)
		_text(Vector2(x + 4, up - i * 28.0), said, Look.sans_bold, big, Color(Look.BLOOD.lightened(0.3), a))
		if l[1] != "":
			_text(Vector2(x + 14 + Look.sans_bold.get_string_size(said, 0, -1, big).x, up - i * 28.0), tr(l[1]), Look.sans_bold, 17, Color(Look.IVORY, a))
	var kept := clampf(maxf(relics_seen, _fight), 0.0, 1.0)
	for i in relics.size() if kept > 0.0 else 0:
		var c := Vector2(x + 14 + i * 36, y - _pockets())
		_pen.draw_circle(c, 16, Color(Look.INK, 0.55 * kept))
		_pen.draw_arc(c, 16, 0, TAU, 40, Color(Look.AMBER, 0.55 * kept), 1.5, true)
		_pen.draw_texture_rect(Look.relic(relics[i]), Rect2(c - Vector2.ONE * 14, Vector2.ONE * 28), false, Color(1, 1, 1, kept))
	x += 26 + heart_w + 34
	if wind > 0.0:
		Icons.draw(_pen, &"bolt", Vector2(x - 12, y), 10, Color(Look.IVORY, wind))
		_segments(Vector2(x, y - 3), breath_w, 4, 7.0, breath / PlayerMotor.BREATH_MAX, Look.IVORY, wind)
	x += breath_w + 18
	if not touch:
		for i in 2:
			spell(_pen, Vector2(x + 25 + i * 58, y - 6), 25, who, i == 1, cast, cast_of, breath, maxf(arms, 0.0 if wind < 1.0 else 0.6))
		if arms > 0.0:
			_pen.flush()  # the keys lie over the rings
			for i in 2:
				if pad:
					PadNames.key(_pen, Vector2(x + 25 + i * 58, y + 20), "RB" if i == 1 else "LB", arms)
				else:
					_key(Vector2(x + 25 + i * 58, y + 20), str(i + 1), arms)
		x += slots
	x += 16
	if arms > 0.0:
		var box := Rect2(x, y - 17, ammo_w, 34)
		_pen.draw_style_box(Look.plate(Color(Look.INK, 0.62 * arms), 17, Color(Look.IVORY, 0.3 * arms)), box)
		var icon: StringName = [&"bullets", &"bullets", &"arrow", &"arrow", &"orb", &"axe", &"mace", &"sword"][weapon.id()]
		Icons.draw(_pen, icon, Vector2(x + 22, y), 9, Color(Look.IVORY, arms))
		if weapon.reload > 0:
			_pen.draw_arc(Vector2(x + 66, y), 9, -PI * 0.5, -PI * 0.5 + TAU * (1.0 - float(weapon.reload) / maxf(kind.reload, 1.0)), 32, Color(Look.AMBER, arms), 3.0, true)
		elif counted:
			var n := str(weapon.ammo[weapon.slot])
			var w := Look.sans_bold.get_string_size(n, 0, -1, 20).x
			_text(Vector2(x + 42, y + 7), n, Look.sans_bold, 20, Color(Look.BLOOD.lightened(0.3) if weapon.ammo[weapon.slot] == 0 else Look.IVORY, arms), 0.0, false)
			_text(Vector2(x + 45 + w, y + 7), "/%d" % kind.mag, Look.sans, 14, Color(Look.IVORY, arms * 0.8), 0.0, false)
		else:
			_text(Vector2(x + 42, y + 5), tr("ready"), Look.sans, 14, Color(Look.IVORY, arms), 0.0, false)


## A spell in its ring. The ring empties and fills again while the hands recover; it dims when there isn't breath for it.
static func spell(on: Variant, c: Vector2, r: float, whom: int, second: bool, wait: int, of: int, wind: float, alpha: float, down := false) -> void:
	if alpha <= 0.0:
		return
	var id := Kit.spell_id(whom, second)
	var able: bool = wind >= Kit.SPELLS[id].cost and wait == 0
	on.draw_circle(c, r, Color(Look.SLATE.lerp(Look.GLACIER, 0.5) if down else Look.INK, Look.solid(0.58) * alpha))
	on.draw_arc(c, r, 0, TAU, 48, Color(Look.IVORY, 0.35 * alpha), 1.5, true)
	if wait > 0:
		on.draw_arc(c, r, -PI * 0.5, -PI * 0.5 + TAU * (1.0 - float(wait) / maxf(of, 1.0)), 48, Color(Look.AMBER, alpha), 3.0, true)
	elif able:
		on.draw_arc(c, r, 0, TAU, 48, Color(Look.GLACIER, 0.85 * alpha), 2.0, true)
	Icons.draw(on, StringName(id), c, r * 0.52, Color(Look.GLACIER.lightened(0.35) if able else Look.IVORY, alpha * (1.0 if able else 0.45)))


# --- in the world -------------------------------------------------------------------------------------------------

func _see(at: Vector3) -> Vector2:
	var camera := get_viewport().get_camera_3d()
	return camera.unproject_position(at) / scale.x if camera != null and not camera.is_position_behind(at) else Vector2.INF


## What you can do, said at the thing itself. It slides along the edge rather than leave the screen or hide under a thumb.
func _prompt() -> void:
	var words := tr(prompt)
	var w := Look.serif_italic.get_string_size(words, 0, -1, 24).x
	var wide := w + (74.0 if touch else 104.0)
	var at := _see(prompt_at) if prompt_at != Vector3.INF else Vector2.INF
	var pointing := at != Vector2.INF
	if not pointing:
		at = Vector2(size.x * 0.5, size.y * 0.66)
	var c := at + Vector2(0, -38)
	var low := Vector2(wide * 0.5 + 30 + inset.x, 130 + inset.y)
	var high := Vector2(size.x - wide * 0.5 - 30 - inset.z, size.y - 152 - inset.w)
	if touch:
		low.x += 360 if Prefs.on("left_handed") else 220
		high.x -= 220 if Prefs.on("left_handed") else 360
	c = c.clamp(low, high.max(low))
	# Never over the middle, where the aim is.
	var gap := Rect2(size * 0.5 - Vector2(wide * 0.5 + 26, 58), Vector2(wide + 52, 116))
	if gap.has_point(c):
		c.y = gap.end.y
	if _heard.has_area() and _heard.intersects(Rect2(c - Vector2(wide * 0.5, 26), Vector2(wide, 52))):
		c.y = maxf(_heard.end.y + 30.0, gap.end.y if gap.has_point(Vector2(c.x, _heard.end.y + 30.0)) else 0.0)
	pointing = pointing and absf(at.x - c.x) < wide * 0.4 and at.y > c.y
	var half := Vector2(wide * 0.5, 31 if touch else 23)
	var box := Rect2(c - half, half * 2)
	_prompt_box = box
	_pen.draw_style_box(Look.plate(Color(Look.INK, 0.8), 23, Look.AMBER, 2), box)
	if pointing:
		_pen.draw_polyline(PackedVector2Array([c + Vector2(-9, half.y + 4), c + Vector2(0, half.y + 12), c + Vector2(9, half.y + 4)]), Look.AMBER, 2.5, true)
	var x := box.position.x + 28
	Icons.draw(_pen, &"hand", Vector2(x, c.y), 12, Look.IVORY)
	x += 22
	if not touch:
		if pad:
			PadNames.key(_pen, Vector2(x + 13, c.y), "X", 1.0)
		else:
			_key(Vector2(x + 13, c.y), "E", 1.0)
		x += 32
	_text(Vector2(x, c.y + 7), words, Look.serif_italic, 24, Look.IVORY, 0.0, false)


func _places(middle: Vector2) -> void:
	var bounds := Rect2(inset.x + 16, inset.y + 80, size.x - inset.x - inset.z - 32, size.y - inset.y - inset.w - 170)
	var occupied: Array[Rect2] = [Rect2(middle - Vector2.ONE * 24, Vector2.ONE * 48)]
	var flipped := touch and Prefs.on("left_handed")
	var party_x := size.x - inset.z - 300 if flipped else inset.x
	occupied.append(Rect2(party_x, inset.y, 300, 30 + mates.size() * 56))
	if objective != "":
		var wide := 430.0 if _objective_age < 10 else 330.0
		occupied.append(Rect2(size.x - inset.z - wide if flipped else inset.x, inset.y + 26 + mates.size() * 56, wide, 105 if _objective_age < 10 else 60))
	if touch:
		occupied.append(Rect2(inset.x if flipped else size.x - inset.z - 380, size.y - inset.w - 390, 380, 390))
	if _banner_age < 5.0 and _toasts.is_empty():
		occupied.append(Rect2(middle.x - 250, _banner_at() - 42, 500, 70))
	if not _toasts.is_empty():
		var y := 110 + inset.y
		occupied.append(Rect2(middle.x - 210, y, 420, maxf(_heard.end.y - y, _toasts.size() * 44)))
	for m in mates.filter(found):
		var at := _see(m.at)
		if not bounds.has_point(at):
			continue
		var w := Look.sans_bold.get_string_size(m.name, 0, -1, 15).x
		var box := Look.tag_rect(at, Vector2(w + 30, 24), bounds, occupied, true)
		if not box.has_area():
			continue
		var colour := Look.BLOOD.lightened(0.25) if m.down else Look.GLACIER
		if box.get_center().distance_to(at) > 34:
			_pen.draw_line(at, at.clamp(box.position, box.end), Color(Look.INK, 0.65), 1.5, true)
		_pen.draw_style_box(Look.plate(Color(Look.INK, 0.72), 10), box)
		Icons.diamond(_pen, box.position + Vector2(12, 12), 6, colour, true)
		_text(box.position + Vector2(21, 17), m.name, Look.sans_bold, 15, Look.IVORY, 0.0, false)
	for w in waypoints:
		_pin(w.at + Vector3.UP * 3.0, &"flag", w.name, Look.IVORY if w.mine else Look.GLACIER, 0.9, middle)
	for p in pings:
		_pin(p.at + Vector3.UP * 1.2, StringName(PINGS[p.kind][0]), p.name, Look.BLOOD.lightened(0.15) if p.kind == &"danger" else Look.GLACIER, minf(p.left, 1.0), middle)
	if marker == Vector3.INF or eye.distance_to(marker) < marker_close:
		return
	var a := 0.95 if _objective_age < 14.0 else 0.85  # pale gold on snow: any fainter and nobody sees it
	var at := _see(marker)
	if at == Vector2.INF or not Rect2(60, 90, size.x - 120, size.y - 200).has_point(at):
		return  # the compass has it
	_pen.draw_circle(at, 18.0, Color(Look.INK, 0.45 * a))
	Icons.diamond(_pen, at, 11.0, Color(Look.AMBER, a), true)
	_centred(at + Vector2(0, 29), tr("Door") if marker_door and eye.distance_to(marker) < 12.0 else "%d m" % int(eye.distance_to(marker)), Look.sans_bold, 14, Color(Look.IVORY, a))


## A mark somebody made. It stays at the edge of the view when the thing itself is outside it.
func _pin(where: Vector3, icon: StringName, name_: String, colour: Color, a: float, _middle: Vector2) -> void:
	var at := _see(where)
	if at == Vector2.INF:
		return
	at = at.clamp(Vector2(60 + inset.x, 120), Vector2(size.x - 60 - inset.z, size.y - 130))
	if touch:  # not under a thumb: above the buttons on one side and above the stick on the other
		var left := Vector2(240, 275)
		var right := Vector2(385, 375)
		if Prefs.on("left_handed"):
			var other := left
			left = right
			right = other
		if at.x < inset.x + left.x:
			at.y = minf(at.y, size.y - inset.w - left.y)
		elif at.x > size.x - inset.z - right.x:
			at.y = minf(at.y, size.y - inset.w - right.y)
	_pen.draw_circle(at, 15.0, Color(Look.INK, 0.6 * a))
	_pen.draw_arc(at, 15.0, 0, TAU, 32, Color(colour, a), 2.0, true)
	Icons.draw(_pen, icon, at, 8.0, Color(colour, a))
	_centred(at + Vector2(0, 31), "%s  %d m" % [name_, int(eye.distance_to(where))], Look.sans_bold, 13, Color(Look.IVORY, a))


## Exploring leaves only a dot. The cross comes with a weapon in use or something close.
func _reticle(c: Vector2) -> void:
	var armed := clampf(_fight, 0.0, 1.0)
	var colour := Color("ffb09c") if on_target else Look.IVORY
	_pen.draw_circle(c, 3.4, Color(Look.INK, 0.55))
	_pen.draw_circle(c, 1.9, Color(colour, 0.95))
	if armed > 0.0:
		var a := armed * (1.0 if aiming else 0.6)
		# As wide as the next shot may stray, and a jump for the one that just went.
		var camera := get_viewport().get_camera_3d()
		var stray := tan(weapon.wander(aiming)) / tan(deg_to_rad(camera.fov * 0.5)) * size.y * 0.5 if camera != null else 0.0
		var gap := 7.0 + _spread * 5.0 + maxf(stray - 5.0, 0.0) + (0.0 if aiming else 4.0)
		for d: Vector2 in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
			_pen.draw_line(c + d * gap, c + d * (gap + 8.0), Color(Look.INK, a * 0.7), 5.0, true)
			_pen.draw_line(c + d * gap, c + d * (gap + 8.0), Color(colour, a), 2.0, true)
	var drawn := weapon.drawn()
	if drawn > 0.0:
		_pen.draw_arc(c, 21.0, -PI * 0.5, -PI * 0.5 + TAU * drawn, 40, Color(Look.INK, 0.6), 6.0, true)
		_pen.draw_arc(c, 21.0, -PI * 0.5, -PI * 0.5 + TAU * drawn, 40, Look.AMBER if drawn >= 1.0 else Look.IVORY, 3.0, true)
		var low := _see(lands) if lands != Vector3.INF else Vector2.INF
		if low != Vector2.INF and low.y - c.y > 6.0:
			# Not enough yet for what is under the cross: this is as far up as it would come.
			for wide: Array in [[5.0, Color(Look.INK, 0.6)], [2.5, Look.AMBER]]:
				_pen.draw_line(low + Vector2(-7, 0), low + Vector2(7, 0), wide[1], wide[0], true)
			_pen.draw_line(c + Vector2(0, 26), low, Color(Look.AMBER, 0.35), 1.5, true)
	if _hit > 0.0:
		var h := Color("ff8a70") if _hit_last else (Look.AMBER.lightened(0.2) if _hit_heavy else Look.IVORY)
		var out := 5.0 * (1.0 - _hit / _hit_long) if _hit_last else 0.0
		for d: Vector2 in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
			_pen.draw_line(c + d * (9.0 + out), c + d * ((20.0 if _hit_heavy or _hit_last else 16.0) + out), Color(h, _hit / _hit_long), 3.5 if _hit_last else 2.5, true)


## Round the crosshair: a solid crimson arc for where a blow came from, an amber arrowhead for one that is on its way.
func _directions(c: Vector2) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	for b in _blows:
		var a := _turn(camera, b[0])
		var fade := clampf(b[1], 0.0, 1.0)
		_pen.draw_arc(c, 88.0, a - 0.26, a + 0.26, 14, Color(Look.INK, fade * 0.6), 11.0, true)
		_pen.draw_arc(c, 88.0, a - 0.24, a + 0.24, 14, Color(Look.BLOOD, fade), 6.0, true)
	for t in threats:
		var a := _turn(camera, t)
		var d := Vector2.from_angle(a)
		var side := d.orthogonal() * 11.0
		_pen.draw_colored_polygon(PackedVector2Array([c + d * 108.0, c + d * 90.0 + side, c + d * 95.0, c + d * 90.0 - side]), Look.AMBER)
		_pen.draw_arc(c, 84.0, a - 0.2, a + 0.2, 12, Color(Look.AMBER, 0.85), 3.0, true)


func _turn(camera: Camera3D, to: Vector3) -> float:
	var local: Vector3 = camera.global_basis.inverse() * (to - camera.global_position)
	return atan2(local.x, -local.z) - PI * 0.5


# --- words --------------------------------------------------------------------------------------------------------

func _down(middle: Vector2) -> void:
	_band(middle + Vector2(0, -52), 760, 176, 1.0)
	if _flame_left <= 0.0:
		_row_of_flames(middle + Vector2(0, -112), 11.0, 1.0)
	_centred(middle + Vector2(0, -48), tr("You're down") + (": " + tr(_last_harm) if _last_harm != "" else ""), Look.serif, 44 if _last_harm == "" else 36, Look.IVORY)
	var near := {}
	for m in mates:
		if not m.down and (near.is_empty() or eye.distance_to(m.at) < eye.distance_to(near.at)):
			near = m
	var words := tr("The cold takes you in %d s, and a flame goes out.") % ceili(downed_for)
	if not near.is_empty():
		words = tr("%s is %d m away. Without help the cold takes you in %d s, and a flame goes out.") % [near.name, int(eye.distance_to(near.at)), ceili(downed_for)]
	if helper != "":
		words = tr("%s is helping you up") % helper
	_centred(middle + Vector2(0, -12), words, Look.sans, 17, Look.IVORY)
	if not near.is_empty():
		_centred(middle + Vector2(0, 16), (tr("Watching %s. ") % watching if watching != "" else "") + (tr("Tap to watch someone else" if touch else "Fire to watch someone else") if watchable > 1 else ""), Look.sans, 14, Color(Look.IVORY, 0.85))


## All seven in a row, the burning ones first. One that has just changed swells and settles.
func _row_of_flames(c: Vector2, r: float, a: float) -> void:
	for i in Flames.ALL:
		var burns := i < flames
		var fresh := i >= mini(flames, _flame_was) and i < maxi(flames, _flame_was) and _flame_left > 0.0
		var k := 1.0 + (0.5 * exp(-(FLAME_FOR - _flame_left) * 2.2) if fresh and not Prefs.on("steady") else 0.0)
		Icons.flame(_pen, c + Vector2((i - (Flames.ALL - 1) * 0.5) * r * 2.6, 0), r * k, a, burns)


## What glows inside the ring. Only the one in there sees it, and it is no use to them alone.
func _signs() -> void:
	var c := Vector2(size.x * 0.5, 176 + inset.y)
	_band(c + Vector2(0, 6), 420, 118, 0.85)
	for i in signs.size():
		var at := c + Vector2((i - (signs.size() - 1) * 0.5) * 92, -6)
		var tint: Color = Look.AMBER if i < signs_got else Look.IVORY
		for line: Array in Snare.SIGNS[int(signs[i])]:
			var out := PackedVector2Array()
			for k in line.size() / 2:
				out.append(at + Vector2(line[k * 2], line[k * 2 + 1]) * 25.0)
			_pen.draw_polyline(out, Color(Look.INK, 0.6), 9.0, true)
			_pen.draw_polyline(out, tint, 5.0, true)
		if i > 0:
			_text(at + Vector2(-50, 6), "›", Look.sans_bold, 20, Color(Look.IVORY, 0.6))
	_centred(c + Vector2(0, 50), tr("Tell the others: these stones, in this order"), Look.serif_italic, 19, Look.IVORY)


## Over whatever is being opened: what is going on, and how far along it is, the same for everybody standing there.
func _working() -> void:
	for b: Array in busy:
		var far := eye.distance_to(b[0])
		var at := _see(b[0])
		if at == Vector2.INF or far > 25.0:
			continue
		var a := clampf((25.0 - far) / 6.0, 0.0, 1.0)
		var said := tr(b[1])
		var w := maxf(Look.serif_italic.get_string_size(said, 0, -1, 20).x, 150.0)
		at.y -= 46.0  # clear of the prompt
		_band(at + Vector2(0, -4), w + 90, 44, a * 0.75)
		_centred(at, said, Look.serif_italic, 20, Color(Look.IVORY, a))
		_pen.draw_line(at + Vector2(-75, 13), at + Vector2(75, 13), Color(Look.IVORY, a * 0.28), 2.0, true)
		if b[2] > 0.005:
			_pen.draw_line(at + Vector2(-75, 13), at + Vector2(-75 + 150.0 * b[2], 13), Color(Look.AMBER, a), 2.5, true)


## How far down the name of a place stands: below the height, for whoever is in the air.
func _banner_at() -> float:
	var y := minf(140.0, size.y * 0.21)
	return lerpf(y, maxf(y, 146.0 + inset.y), minf(_flight, 1.0))


func _words() -> void:
	var named := _banner_age < 5.0 and _toasts.is_empty() and signs.is_empty() and hold <= 0.0  # the captive's signs stand where a place gives its name
	if named:
		var a := minf(_banner_age / 0.9, 1.0) * clampf(5.0 - _banner_age, 0.0, 1.0)
		var at := Vector2(size.x * 0.5, _banner_at())
		var said := tr(_banner).to_upper()
		var points := 40
		while points > 24 and Look.spaced().get_string_size(said, 0, -1, points).x > NOTICE + 40.0:
			points -= 2
		var w := Look.spaced().get_string_size(said, 0, -1, points).x
		_name_wide = w
		_band(at + Vector2(0, -12), w + 260, 66, a * 0.45)
		_centred(at, said, Look.spaced(), points, Color(Look.IVORY, a))
		var line := (w * 0.5 + 40) * minf(_banner_age / 1.2, 1.0)
		_pen.draw_line(at + Vector2(-line, 16), at + Vector2(line, 16), Color(Look.AMBER, a * 0.8), 1.2, true)
		Icons.diamond(_pen, at + Vector2(0, 16), 6, Color(Look.AMBER, a), true)
	var y := 132.0 + inset.y + (22.0 if _flight > 0.0 else 0.0) + (44.0 if hold > 0.0 or gate >= 0.0 else 0.0)
	if named:
		y = maxf(y, _banner_at() + 58.0)
	if not signs.is_empty():
		y = maxf(y, 176.0 + inset.y + 98.0)
	if roof > 0.0:
		y = maxf(y, roof + 26.0)
	if downed_for > 0.0:  # never across the words that say how long it takes
		y = maxf(y, size.y * 0.5 + 60.0)
	if _flame_left > 0.0:
		var a := minf(clampf(_flame_left, 0.0, 1.0), (FLAME_FOR - _flame_left) * 4.0)
		var tall := Look.serif.get_multiline_string_size(_flame_words, HORIZONTAL_ALIGNMENT_CENTER, NOTICE, 23).y
		_band(Vector2(size.x * 0.5, y + tall * 0.5), 560, 68 + tall, a)
		_row_of_flames(Vector2(size.x * 0.5, y - 4), 13.0, a)
		_notice(y + 38, _flame_words, a)
		y += 60.0 + tall
	_heard = Rect2(size.x * 0.5 - _name_wide * 0.5 - 40, _banner_at() - 44, _name_wide + 80, 66) if named else Rect2()
	_shown = 0
	var floor_ := (caption_box.position.y - 6.0 if caption_box.has_area() else _base().y - _lift()) if downed_for >= 0.0 else size.y * 0.5 - 24.0
	for t in _toasts:
		var a := minf(clampf(t[1], 0.0, 1.0), t[2])
		var extent := Look.serif.get_multiline_string_size(t[0], HORIZONTAL_ALIGNMENT_CENTER, NOTICE, 23)
		var w := extent.x
		var more := extent.y - Look.serif.get_height(23)  # the lines after the first
		if (_shown > 0 or downed_for >= 0.0) and y + 19 + more > floor_:
			break  # the aim stays free: this one comes when there is room
		_shown += 1
		_band(Vector2(size.x * 0.5, y + more * 0.5), w + 190, 38 + more, a)
		_pen.draw_line(Vector2(size.x * 0.5 - w * 0.5 - 30, y + 19 + more), Vector2(size.x * 0.5 + w * 0.5 + 30, y + 19 + more), Color(Look.AMBER, a * 0.6), 1.0, true)
		Icons.diamond(_pen, Vector2(size.x * 0.5 - w * 0.5 - 16, y), 8, Color(Look.AMBER, a), true)
		_notice(y + 7, t[0], a)
		var line := Rect2(size.x * 0.5 - w * 0.5 - 30, y - 18, w + 60, 38 + more)
		_heard = _heard.merge(line) if _heard.has_area() else line
		y += 44.0 + more
	caption_box = Rect2()
	if _caption_left > 0.0:
		var k := Prefs.num("subtitles")
		var points := roundi(18 * k)
		var by := tr(_caption_by) + ":  " if _caption_by != "" and Prefs.on("speakers") else ""
		var free := size.x - (700.0 + inset.x + inset.z if touch else 480.0)
		caption_box = subtitle(_pen, Vector2(_base().x, _base().y - _lift()), by, tr(_caption), points, clampf(free, 360.0, 760.0), clampf(_caption_left, 0.0, 1.0))


## One spoken line on its own dark ground, bottom edge at `at`.
static func subtitle(on: Variant, at: Vector2, by: String, words: String, points: int, width: float, a: float) -> Rect2:
	var said := by + words
	var extent := Look.sans.get_multiline_string_size(said, HORIZONTAL_ALIGNMENT_CENTER, width, points)
	var box := Rect2(at.x - extent.x * 0.5 - 18, at.y - extent.y - 20, extent.x + 36, extent.y + 20)
	on.draw_style_box(Look.plate(Color(Look.INK, 0.78 * a), 6), box)
	var first := Vector2(at.x - width * 0.5, box.position.y + 10 + Look.sans.get_ascent(points))
	on.draw_multiline_string(Look.sans, first, said, HORIZONTAL_ALIGNMENT_CENTER, width, points, -1, Color(Look.IVORY, a))
	if by != "":
		var line := said if extent.y < points * 2.0 else ""
		if line != "":  # the name in amber over the same letters; on two lines it stays ivory, still named
			on.draw_string(Look.sans, Vector2(at.x - Look.sans.get_string_size(said, 0, -1, points).x * 0.5, first.y), by, 0, -1, points, Color(Look.AMBER, a))
	return box


# --- shapes -------------------------------------------------------------------------------------------------------

## The lowest point of what is written across the top, on the window itself. Chat stops there.
func words_end() -> float:
	return maxf(_told.end.y, _heard.end.y) * scale.y if visible else 0.0


## Shade in the middle, gone all round.
func _band(c: Vector2, width: float, tall: float, a: float) -> void:
	var area := Vector2(width * 1.1, tall * 2.1)
	Look.smoke(_pen, Rect2(c - area * 0.5, area), Look.solid(0.62) * a)


func _segments(at: Vector2, width: float, n: int, tall: float, amount: float, colour: Color, a: float) -> void:
	var each := (width - (n - 1) * 3.0) / n
	for i in n:
		var r := Rect2(at + Vector2(i * (each + 3.0), 0), Vector2(each, tall))
		_pen.draw_rect(r, Color(Look.IVORY, 0.2 * a))
		var filled := clampf(amount * n - i, 0.0, 1.0)
		if filled > 0.0:
			_pen.draw_rect(Rect2(r.position, Vector2(each * filled, tall)), Color(colour, a))


func _key(c: Vector2, name_: String, a: float) -> void:
	var w := maxf(Look.sans_bold.get_string_size(name_, 0, -1, 13).x + 10, 20)
	_pen.draw_style_box(Look.plate(Color(Look.IVORY, 0.9 * a), 4), Rect2(c - Vector2(w * 0.5, 10), Vector2(w, 20)))
	_pen.draw_string(Look.sans_bold, c + Vector2(-Look.sans_bold.get_string_size(name_, 0, -1, 13).x * 0.5, 5), name_, 0, -1, 13, Color(Look.INK, a))


func _pill(c: Vector2, words: String, colour: Color, line: Color) -> Rect2:
	var w := Look.sans_bold.get_string_size(words, 0, -1, 17).x + 48
	var box := Rect2(c - Vector2(w * 0.5, 21), Vector2(w, 42))
	_pen.draw_style_box(Look.plate(Color(Look.INK, 0.85), 21, line), box)
	_text(c + Vector2(-w * 0.5 + 24, 6), words, Look.sans_bold, 17, colour, 0.0, false)
	return box


func _text(at: Vector2, words: String, font: Font, points: int, colour: Color, width := 0.0, shade := true) -> void:
	var w := width if width > 0.0 else -1.0
	if shade:
		_pen.draw_multiline_string_outline(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, w, points, -1, 8 if Prefs.on("contrast") else 5, Color(Look.INK, colour.a * 0.75))
	_pen.draw_multiline_string(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, w, points, -1, colour)


## Words in the middle of the view, on as many lines as they need.
func _notice(y: float, words: String, a: float) -> void:
	var at := Vector2((size.x - NOTICE) * 0.5, y)
	_pen.draw_multiline_string_outline(Look.serif, at, words, HORIZONTAL_ALIGNMENT_CENTER, NOTICE, 23, -1, 8 if Prefs.on("contrast") else 5, Color(Look.INK, a * 0.75))
	_pen.draw_multiline_string(Look.serif, at, words, HORIZONTAL_ALIGNMENT_CENTER, NOTICE, 23, -1, Color(Look.IVORY, a))


func _centred(at: Vector2, words: String, font: Font, points: int, colour: Color) -> void:
	_text(at - Vector2(font.get_string_size(words, 0, -1, points).x * 0.5, 0), words, font, points, colour)
