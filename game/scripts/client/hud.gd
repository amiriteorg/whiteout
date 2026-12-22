class_name Hud
extends Control
## In-play overlay. Drawn in one pass and kept to what the moment needs: most of it fades out when nothing is happening.

signal ui_action(action: StringName)

var hp := 100
var full := 100
var breath := 100.0
var weapon := Weapon.WeaponState.new()
var aiming := false
var downed_for := -1.0
var hold := 0.0
var sight_wait := 0.0
var objective := ""
var prompt := ""
var prompt_key := "E"
var marker := Vector3.INF
var marker_name := ""
var speaker := ""
var connection := ""
var mates: Array[Dictionary] = []  # {"name", "at", "hp", "down", "colour"}
var touch := false
var inset := Vector4.ZERO
var goal := ""
var on_target := false
var unshared := 0
var progress := -1.0  # a seal giving way
var secrets := ""
var _caption := ""
var _caption_left := 0.0
var _progress_seen := 0.0
var _hit := 0.0
var _hit_heavy := false
var _hurt := 0.0
var _objective_age := 0.0
var _breath_seen := 0.0
var _weapon_seen := 0.0
var _hp_seen := 0.0
var _toasts: Array[Array] = []
var _blows: Array[Array] = []  # [where it came from, seconds left]
var threats: Array[Vector3] = []  # what is about to strike and can't be seen from here
var _spread := 0.0


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE


func hit_marker(heavy: bool) -> void:
	_hit = 0.22
	_hit_heavy = heavy


func hurt(from := Vector3.INF) -> void:
	_hurt = 1.0
	if from != Vector3.INF:
		_blows.append([from, 1.4])
	_hp_seen = 6.0


func fired() -> void:
	_spread = 1.0
	_weapon_seen = 5.0


func set_objective(text: String) -> void:
	if text != objective:
		objective = text
		_objective_age = 0.0


func remind() -> void:
	_objective_age = 0.0


## A line about what is being shown, held long enough to read and never in the way of play.
func caption(text: String, seconds: float) -> void:
	_caption = text
	_caption_left = seconds


func seal_progress(amount: float) -> void:
	progress = amount
	_progress_seen = 1.2


func toast(text: String, seconds := 4.0) -> void:
	for t in _toasts:
		if t[0] == text:
			t[1] = seconds
			return
	_toasts.append([text, seconds])
	if _toasts.size() > 3:
		_toasts.pop_front()


func _gui_action(at: Vector2) -> StringName:
	if at.distance_to(_book_at()) < 40.0:
		return &"notebook"
	if at.distance_to(_book_at() + Vector2(76, 0)) < 38.0:
		return &"menu"
	if prompt != "" and Rect2(size.x * 0.5 - 190, size.y * 0.62 - 34, 380, 68).has_point(at):
		return &"interact"
	return &""


func _book_at() -> Vector2:
	return Vector2(size.x - 138 - inset.z, 50 + inset.y)


func _input(event: InputEvent) -> void:
	if touch and visible and event is InputEventScreenTouch and event.pressed:
		var action := _gui_action(get_global_transform_with_canvas().affine_inverse() * event.position)
		if action != &"":
			get_viewport().set_input_as_handled()
			ui_action.emit(action)


func _process(delta: float) -> void:
	_hit = maxf(_hit - delta, 0.0)
	_hurt = maxf(_hurt - delta * 0.9, 0.0)
	for b in _blows.duplicate():
		b[1] -= delta
		if b[1] <= 0.0:
			_blows.erase(b)
	_spread = maxf(_spread - delta * 5.0, 0.0)
	_objective_age += delta
	_caption_left = maxf(_caption_left - delta, 0.0)
	_progress_seen = maxf(_progress_seen - delta, 0.0)
	_breath_seen = 2.0 if breath < 99.5 else maxf(_breath_seen - delta, 0.0)
	_weapon_seen = 4.0 if aiming or weapon.reload > 0 else maxf(_weapon_seen - delta, 0.0)
	_hp_seen = 4.0 if hp < full else maxf(_hp_seen - delta, 0.0)
	for t in _toasts.duplicate():
		t[1] -= delta
		if t[1] <= 0.0:
			_toasts.erase(t)
	queue_redraw()


func _draw() -> void:
	var middle := size * 0.5
	if _hurt > 0.0 or hp * 100 < full * 35:
		_vignette(maxf(_hurt, 0.58 - 1.66 * hp / full if hp * 100 < full * 35 else 0.0))
	if downed_for < 0.0:
		_reticle(middle)
		_directions(middle)
	_mates()
	_marker(middle)

	# Objective: full strength when it changes, then a quiet reminder.
	if objective != "":
		var a := 1.0 if _objective_age < 9.0 else lerpf(1.0, 0.0, clampf((_objective_age - 9.0) / 2.0, 0.0, 1.0))
		if a > 0.0:
			var at := Vector2(40 + inset.x, 52 + inset.y)
			_shade(Vector2.ZERO, Vector2(at.x + 860, at.y + 98), a)
			draw_rect(Rect2(at + Vector2(-14, -20), Vector2(3, 28)), Color(Look.EMBER, a))
			_text(at, objective, Look.serif_medium, 23, Color(Look.SUN, a), 620.0)
			if goal != "":
				_text(at + Vector2(0, 34 if Look.serif_medium.get_string_size(objective, 0, -1, 23).x < 620 else 64), goal, Look.sans, 16, Color(Look.PORCELAIN, a * 0.8))

	var base := Vector2(40 + inset.x, size.y - 40 - inset.w) if not touch else Vector2(middle.x - 130, size.y - 30 - inset.w)
	var vitals := clampf(maxf(_hp_seen, _breath_seen), 0.0, 1.0)
	if vitals > 0.0:
		draw_style_box(Look.box(Color(Look.CHARCOAL, 0.42 * vitals), 4), Rect2(base + Vector2(-10, -31), Vector2(284, 33)))
		for i in 5:
			var filled := clampf(hp * 5.0 / full - i, 0.0, 1.0)
			var r := Rect2(base + Vector2(i * 54, -22), Vector2(48, 6))
			draw_rect(r, Color(Look.CHARCOAL, 0.35 * vitals))
			draw_rect(Rect2(r.position, Vector2(48 * filled, 6)), Color(Look.EMBER.lightened(0.25) if hp * 5 < full * 2 else Look.PORCELAIN, vitals))
		draw_rect(Rect2(base + Vector2(0, -10), Vector2(264, 3)), Color(Look.CHARCOAL, 0.35 * vitals))
		draw_rect(Rect2(base + Vector2(0, -10), Vector2(264 * breath / PlayerMotor.BREATH_MAX, 3)), Color(Look.GLACIER, vitals))

	var ammo_a := clampf(_weapon_seen, 0.0, 1.0)
	if ammo_a > 0.0:
		var kind := weapon.kind()
		var right := Vector2(size.x - 40 - inset.z, size.y - 40 - inset.w) if not touch else Vector2(middle.x + 140, size.y - 84 - inset.w)
		var count := "reloading" if weapon.reload > 0 else "%d / %d" % [weapon.ammo[weapon.slot], kind.mag] if kind.mag > 0 else ""
		draw_style_box(Look.box(Color(Look.CHARCOAL, 0.42 * ammo_a), 4), Rect2(right + Vector2(-150, -50), Vector2(164, 62)))
		_text_right(right, count, Look.sans_bold, 24, Color(Look.PORCELAIN, ammo_a))
		_text_right(right + Vector2(0, -28), kind.name, Look.sans, 16, Color(Look.PORCELAIN, ammo_a * 0.8))

	if prompt != "" and downed_for < 0.0:
		var at := Vector2(middle.x, size.y * 0.62)
		var words := prompt if touch else prompt
		var width := Look.sans_bold.get_string_size(words, 0, -1, 20).x + (30 if touch else 66)
		draw_style_box(Look.box(Color(Look.CHARCOAL, 0.62), 4), Rect2(at - Vector2(width * 0.5, 22), Vector2(width, 44)))
		var x := at.x - width * 0.5 + 15
		if not touch:
			draw_style_box(Look.box(Look.SUN, 3), Rect2(x, at.y - 13, 26, 26))
			_text(Vector2(x + 13 - Look.sans_bold.get_string_size(prompt_key, 0, -1, 17).x * 0.5, at.y + 6), prompt_key, Look.sans_bold, 17, Look.CHARCOAL, 0.0, false)
			x += 38
		_text(Vector2(x, at.y + 7), words, Look.sans_bold, 20, Look.SUN, 0.0, false)

	if downed_for >= 0.0:
		_centred(Vector2(middle.x, middle.y - 40), "You're down", Look.serif_medium, 44, Look.SUN)
		_centred(Vector2(middle.x, middle.y + 2), "A friend can help you up. Otherwise you wake at the last shelter in %d." % ceili(downed_for), Look.sans, 19, Look.PORCELAIN)
	if hold > 0.0:
		var w := 360.0
		_centred(Vector2(middle.x, 52 + inset.y), "Gate opens in %d" % ceili(hold), Look.serif_medium, 28, Look.SUN)
		draw_rect(Rect2(middle.x - w * 0.5, 66 + inset.y, w, 4), Color(Look.CHARCOAL, 0.4))
		draw_rect(Rect2(middle.x - w * 0.5, 66 + inset.y, w * (1.0 - hold / 70.0), 4), Look.EMBER)
	if _progress_seen > 0.0:
		var c := Vector2(middle.x, middle.y + 74)
		draw_arc(c, 24, 0, TAU, 48, Color(Look.CHARCOAL, 0.5), 7.0, true)
		draw_arc(c, 24, -PI * 0.5, -PI * 0.5 + TAU * progress, 48, Color("8ff2dc"), 5.0, true)
	if _caption_left > 0.0:
		var a := clampf(_caption_left, 0.0, 1.0)
		var words := Look.serif_italic.get_multiline_string_size(_caption, HORIZONTAL_ALIGNMENT_CENTER, 620, 23)
		var box := Rect2(middle.x - words.x * 0.5 - 22, 104 + inset.y, words.x + 44, words.y + 24)
		draw_style_box(Look.box(Color(Look.CHARCOAL, 0.58 * a), 4), box)
		draw_multiline_string(Look.serif_italic, Vector2(middle.x - 310, box.position.y + 12 + Look.serif_italic.get_ascent(23)), _caption, HORIZONTAL_ALIGNMENT_CENTER, 620, 23, -1, Color(Look.SUN, a))
	var y := size.y * (0.76 if touch else 0.82)
	for t in _toasts:
		var a := clampf(t[1], 0.0, 1.0)
		var w := Look.serif_medium.get_string_size(t[0], 0, -1, 21).x
		draw_style_box(Look.box(Color(Look.CHARCOAL, 0.5 * a), 4), Rect2(middle.x - w * 0.5 - 16, y - 24, w + 32, 34))
		_text(Vector2(middle.x - w * 0.5, y), t[0], Look.serif_medium, 21, Color(Look.SUN, a), 0.0, false)
		y += 38.0
	if connection != "":
		_centred(Vector2(middle.x, 96 + inset.y), connection, Look.sans_bold, 19, Look.SUN)
	if touch:
		for pair: Array in [[&"book", _book_at()], [&"menu", _book_at() + Vector2(76, 0)]]:
			draw_circle(pair[1], 30, Color(Look.CHARCOAL, 0.26))
			draw_arc(pair[1], 30, 0, TAU, 32, Color(Look.PORCELAIN, 0.6), 2.0, true)
			Icons.draw(self, pair[0], pair[1], 14, Look.PORCELAIN)
		if unshared > 0:
			draw_circle(_book_at() + Vector2(22, -22), 9, Look.EMBER)
	if sight_wait > 0.0 and touch:
		pass


func _reticle(c: Vector2) -> void:
	var colour := Color("ffb59c") if on_target else Look.PORCELAIN
	var a := 0.95 if aiming else 0.5
	var gap := 7.0 + _spread * 9.0 + (0.0 if aiming else 4.0)
	draw_circle(c, 3.2, Color(Look.CHARCOAL, a * 0.7))
	draw_circle(c, 1.8, Color(colour, a))
	for d: Vector2 in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
		draw_line(c + d * gap, c + d * (gap + 8.0), Color(Look.CHARCOAL, a * 0.75), 5.0, true)
		draw_line(c + d * gap, c + d * (gap + 8.0), Color(colour, a), 2.0, true)
	var drawn := weapon.drawn()
	if drawn > 0.0:
		draw_arc(c, 21.0, -PI * 0.5, -PI * 0.5 + TAU * drawn, 40, Color(Look.CHARCOAL, 0.6), 6.0, true)
		draw_arc(c, 21.0, -PI * 0.5, -PI * 0.5 + TAU * drawn, 40, Color("d4a25c") if drawn >= 1.0 else Look.PORCELAIN, 3.0, true)
	if _hit > 0.0:
		var h := Color("ff8a66") if _hit_heavy else Look.SUN
		for d: Vector2 in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
			draw_line(c + d * 9.0, c + d * 17.0, Color(h, _hit / 0.22), 2.5, true)


## Short arcs round the crosshair: crimson for where a blow came from, amber for one that is on its way.
func _directions(c: Vector2) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	for pair: Array in _blows.map(func(b: Array) -> Array: return [b[0], Color("d0455a", clampf(b[1], 0.0, 1.0))]) + threats.map(func(p: Vector3) -> Array: return [p, Color("e7ac61", 0.85)]):
		var to: Vector3 = camera.global_basis.inverse() * (pair[0] - camera.global_position)
		var a := atan2(to.x, -to.z) - PI * 0.5
		draw_arc(c, 88.0, a - 0.26, a + 0.26, 14, Color(Look.CHARCOAL, pair[1].a * 0.6), 11.0, true)
		draw_arc(c, 88.0, a - 0.24, a + 0.24, 14, pair[1], 6.0, true)


func _mates() -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	for m in mates:
		if camera.is_position_behind(m.at):
			continue
		var at := camera.unproject_position(m.at)
		var distance: float = camera.global_position.distance_to(m.at)
		var a := clampf((distance - 6.0) / 10.0, 0.35, 0.9)
		_centred(at, m.name + ("  needs help" if m.down else ""), Look.sans_bold, 16, Color(Color("ffb59c") if m.down else Look.PORCELAIN, a))
		draw_rect(Rect2(at + Vector2(-18, 5), Vector2(36.0 * m.hp / 100.0, 2)), Color(Look.PORCELAIN, a))


func _marker(middle: Vector2) -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or marker == Vector3.INF:
		return
	var a := 0.85 if _objective_age < 14.0 else 0.4
	var distance := camera.global_position.distance_to(marker)
	if distance < 18.0:
		return
	var at := camera.unproject_position(marker)
	if camera.is_position_behind(marker):
		at = middle * 2.0 - at
		at.y = size.y - 90.0
	at = at.clamp(Vector2(80 + inset.x, 110), Vector2(size.x - 80 - inset.z, size.y - 150))
	if touch:  # never underneath a thumb: the buttons own the right-hand corner, the stick the left
		var corner := Vector2(size.x - 430 - inset.z, size.y - 440)
		if at.x > corner.x and at.y > corner.y:
			at = Vector2(corner.x, at.y) if at.x - corner.x < at.y - corner.y else Vector2(at.x, corner.y)
		if at.x < 260 + inset.x and at.y > size.y - 270:
			at.y = size.y - 270
	var d := 7.0
	draw_circle(at, 15.0, Color(Look.CHARCOAL, a * 0.42))
	draw_colored_polygon(PackedVector2Array([at + Vector2(0, -d), at + Vector2(d, 0), at + Vector2(0, d), at + Vector2(-d, 0)]), Color(Look.SUN, a))
	_centred(at + Vector2(0, 26), "%d m" % int(distance), Look.sans, 15, Color(Look.SUN, a))


## A soft dark wash that fades to the right, so words stay readable over bright snow without a panel.
func _shade(at: Vector2, extent: Vector2, strength: float) -> void:
	var dark := Color(0.13, 0.16, 0.27, 0.5 * strength)
	var none := Color(dark, 0.0)
	var a := at
	var b := at + Vector2(extent.x, 0)
	var mid := Vector2(0, extent.y * 0.62)
	draw_polygon(PackedVector2Array([a, b, b + mid, a + mid]), PackedColorArray([dark, none, none, dark]))
	draw_polygon(PackedVector2Array([a + mid, b + mid, b + Vector2(0, extent.y), a + Vector2(0, extent.y)]), PackedColorArray([dark, none, none, none]))


func _vignette(strength: float) -> void:
	var c := Color(0.32, 0.10, 0.12, 0.55 * clampf(strength, 0.0, 1.0))
	var none := Color(c, 0.0)
	var e := 190.0
	for q: Array in [[Vector2.ZERO, Vector2(size.x, 0), Vector2(size.x, e), Vector2(0, e)],
			[Vector2(0, size.y), size, size - Vector2(0, e), Vector2(0, size.y - e)],
			[Vector2.ZERO, Vector2(0, size.y), Vector2(e, size.y), Vector2(e, 0)],
			[Vector2(size.x, 0), size, size - Vector2(e, 0), Vector2(size.x - e, 0)]]:
		draw_polygon(PackedVector2Array(q), PackedColorArray([c, c, none, none]))


func _text(at: Vector2, words: String, font: Font, points: int, colour: Color, width := 0.0, shade := true) -> void:
	var w := width if width > 0.0 else -1.0
	if shade:
		draw_multiline_string_outline(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, w, points, -1, 6, Color(Look.CHARCOAL, colour.a * 0.6))
	draw_multiline_string(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, w, points, -1, colour)


func _text_right(at: Vector2, words: String, font: Font, points: int, colour: Color) -> void:
	_text(at - Vector2(font.get_string_size(words, 0, -1, points).x, 0), words, font, points, colour)


func _centred(at: Vector2, words: String, font: Font, points: int, colour: Color) -> void:
	_text(at - Vector2(font.get_string_size(words, 0, -1, points).x * 0.5, 0), words, font, points, colour)
