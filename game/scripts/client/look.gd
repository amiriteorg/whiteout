class_name Look
## Shared interface style from docs/04d-interface.md: five colours, two families of type, and the few shapes every panel is built from.

const IVORY := Color("f3e9d7")
const SLATE := Color("2c3a46")
const GLACIER := Color("a9c4d6")
const AMBER := Color("d4a25c")
const CRIMSON := Color("8b2e2e")
const INK := Color("151e27")  # slate in shadow: under words, behind panels
const BLOOD := Color("cf4a4a")  # crimson with a light behind it, for meters and warnings that have to be read at a glance

static var serif: Font = load("res://assets/fonts/CormorantGaramond-SemiBold.ttf")
static var serif_medium: Font = load("res://assets/fonts/CormorantGaramond-SemiBold.ttf")
static var serif_italic: Font = load("res://assets/fonts/CormorantGaramond-MediumItalic.ttf")
static var sans: Font = load("res://assets/fonts/Inter-Medium.ttf")
static var sans_bold: Font = load("res://assets/fonts/Inter-SemiBold.ttf")
static var finger := 0.0  # the least a button measures on glass: 60 units are 44 pt on a phone
static var _spaced: FontVariation
static var _plates := {}
static var _faces := {}


## Small capitals for names and headings of sections.
static func spaced() -> Font:
	if _spaced == null:
		_spaced = FontVariation.new()
		_spaced.base_font = serif_medium
		_spaced.spacing_glyph = 3
	return _spaced


## How solid a panel is. High contrast closes them.
static func solid(alpha: float) -> float:
	return maxf(alpha, 0.94) if Prefs.on("contrast") else alpha


## The phone viewport is 600 units high (60 units are 44 pt). Keep the top row clear of the ping wheel.
static func touch_scale(window: Vector2) -> float:
	var phone := window.y <= 640.0
	return clampf(Prefs.num("hud_scale"), 1.0 if phone else 0.8, 1.03 if phone else 1.1)


## Gives an overlay the player's interface scale: laid out smaller or larger, drawn back to the full window.
static func fit(c: Control, k: float) -> void:
	var window := c.get_viewport_rect().size
	if c.scale.x != k or c.size != window / k:
		c.set_anchors_preset(Control.PRESET_TOP_LEFT)
		c.position = Vector2.ZERO
		c.scale = Vector2.ONE * k
		c.size = window / k


## Keep labels near their pins even when the whole party is standing on the same spot.
static func tag_rect(at: Vector2, extent: Vector2, bounds: Rect2, used: Array[Rect2], above: bool) -> Rect2:
	var x := clampf(at.x - extent.x * 0.5, bounds.position.x, bounds.end.x - extent.x)
	for row in 8:
		for side: int in ([0, -1, 1] if above else [1, -1, 0]):
			var pos := Vector2(x, at.y - extent.y * 0.5)
			if above:
				pos.x += side * extent.x * 0.38
				pos.y -= (row + 1) * (extent.y + 5.0)
			else:
				pos.x += side * (extent.x * 0.5 + 22)
				if row > 0 or side == 0:
					pos.y += (row / 2 + 1) * (extent.y + 5.0) * (1 if row % 2 == 0 else -1)
			var box := Rect2(pos, extent)
			if not bounds.encloses(box):
				continue
			var free := true
			for occupied in used:
				if occupied.intersects(box):
					free = false
					break
			if free:
				used.append(box.grow(3))
				return box
	return Rect2()


static func room_code(code: String) -> String:
	return code.left(4) + " " + code.right(4) if RoomCode.address(code) != "" else code


static func label(text: String, font: Font, size: int, colour: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", font)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", colour)
	return l


static func paragraph(text: String, font: Font, size: int, colour: Color, width := 0.0) -> Label:
	var l := label(text, font, size, colour)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = width
	l.add_theme_constant_override("line_spacing", 5)
	return l


## The heading of a panel: spaced capitals over a hairline.
static func heading(text: String, size := 24) -> Control:
	var v := column(8)
	var l := label(text, spaced(), size, IVORY)
	l.uppercase = true
	v.add_child(l)
	v.add_child(rule())
	return v


static func rule(colour := Color(IVORY, 0.22)) -> ColorRect:
	var r := ColorRect.new()
	r.color = colour
	r.custom_minimum_size.y = 1
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


static func box(colour: Color, radius := 6, margin := Vector2(16, 10), line := Color.TRANSPARENT, width := 1) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = colour
	s.set_corner_radius_all(radius)
	s.content_margin_left = margin.x
	s.content_margin_right = margin.x
	s.content_margin_top = margin.y
	s.content_margin_bottom = margin.y
	s.border_color = line
	s.set_border_width_all(width if line.a > 0.0 else 0)
	s.anti_aliasing_size = 0.8
	return s


## The same box for things drawn every frame, made once. The opacity goes in steps so a fade doesn't fill the cache.
static func plate(colour: Color, radius: int, line := Color.TRANSPARENT, width := 1) -> StyleBoxFlat:
	var fill := Color(colour, snappedf(solid(colour.a) if colour.a > 0.5 else colour.a, 0.05))
	var edge := Color(line, snappedf(line.a, 0.05))
	var key := [fill, radius, edge, width]
	if not _plates.has(key):
		_plates[key] = box(fill, radius, Vector2.ZERO, edge, width)
	return _plates[key]


static var _smoke: GradientTexture2D


## A breath of shade behind words that stand on the bare picture: no edge anywhere, so it never reads as a box.
static func smoke(on: Variant, area: Rect2, a: float) -> void:
	if _smoke == null:
		_smoke = GradientTexture2D.new()
		_smoke.width = 128
		_smoke.height = 128
		_smoke.fill = GradientTexture2D.FILL_RADIAL
		_smoke.fill_from = Vector2(0.5, 0.5)
		_smoke.fill_to = Vector2(1.0, 0.5)
		_smoke.gradient = Gradient.new()
		_smoke.gradient.offsets = PackedFloat32Array([0.0, 0.35, 0.6, 0.82, 1.0])
		_smoke.gradient.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.86), Color(1, 1, 1, 0.48), Color(1, 1, 1, 0.13), Color(1, 1, 1, 0.0)])
	if on is Brush:
		on.shade(_smoke, area, Color(INK, a))
	else:
		on.draw_texture_rect(_smoke, area, false, Color(INK, a))


static func sheet(margin := Vector2(34, 28)) -> PanelContainer:
	var p := PanelContainer.new()
	var s := box(Color(INK.lerp(SLATE, 0.45), solid(0.86)), 8, margin, Color(IVORY, 0.2))
	s.shadow_color = Color(0.03, 0.05, 0.09, 0.4)
	s.shadow_size = 24
	p.add_theme_stylebox_override("panel", s)
	return p


static func button(text: String, action: Callable, primary := false) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, maxf(52, finger))
	b.focus_mode = Control.FOCUS_ALL
	b.add_theme_font_override("font", serif_medium)
	b.add_theme_font_size_override("font_size", 23)
	dress(b, primary)
	b.pressed.connect(action)
	return b


## Slate with a hairline at rest; amber says "this one", whether by focus, by being switched on, or by being the way forward.
static func dress(b: Button, primary := false, margin := Vector2(24, 9)) -> void:
	var fill := Color(SLATE.lerp(AMBER, 0.22), solid(0.86)) if primary else Color(SLATE, solid(0.62))
	var line := Color(AMBER, 0.95) if primary else Color(IVORY, 0.26)
	b.add_theme_stylebox_override("normal", box(fill, 6, margin, line))
	b.add_theme_stylebox_override("hover", box(fill.lightened(0.09), 6, margin, Color(AMBER, 0.9)))
	b.add_theme_stylebox_override("pressed", box(Color(SLATE.lerp(AMBER, 0.42), 0.92), 6, margin, AMBER))
	b.add_theme_stylebox_override("hover_pressed", box(Color(SLATE.lerp(AMBER, 0.48), 0.92), 6, margin, AMBER))
	b.add_theme_stylebox_override("disabled", box(Color(INK, 0.4), 6, margin, Color(IVORY, 0.1)))
	b.add_theme_stylebox_override("focus", box(Color.TRANSPARENT, 6, margin, AMBER, 2))
	for c in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(c, IVORY)
	b.add_theme_color_override("font_disabled_color", Color(IVORY, 0.4))


static func row(gap := 12) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", gap)
	return h


static func column(gap := 12) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", gap)
	return v


## An icon as a control, for rows of words.
static func icon(which: StringName, size := 22.0, colour := IVORY) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(size, size) * 1.3
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.draw.connect(func() -> void: Icons.draw(c, which, c.size * 0.5, size * 0.5, colour))
	return c


static func relic(which: String) -> Texture2D:
	if not _faces.has(which):
		var path := "res://assets/ui/relics/%s.png" % which
		_faces[which] = load(path) if ResourceLoader.exists(path) else null
	return _faces[which]


static func gear(which: String) -> Texture2D:
	if not _faces.has(which):
		var path := "res://assets/ui/gear/%s.png" % which
		_faces[which] = load(path) if ResourceLoader.exists(path) else null
	return _faces[which]


## Kept: something drawn by hand doesn't hold on to its picture until the frame is shown.
static func portrait(who: String) -> Texture2D:
	if not _faces.has(who):
		var path := "res://assets/ui/portraits/%s.png" % who
		_faces[who] = load(path) if ResourceLoader.exists(path) else null
	return _faces[who]
