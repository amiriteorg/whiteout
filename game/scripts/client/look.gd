class_name Look
## Shared interface style: palette from docs/04a-art-direction.md, type, and the few shapes the screens are built from.

const PORCELAIN := Color("e9eaf0")
const SUN := Color("fff1d8")
const GLACIER := Color("a8cbe7")
const SHADOW := Color("667fa5")
const SPRUCE := Color("395a58")
const STONE := Color("a78f78")
const EMBER := Color("b6503a")
const CHARCOAL := Color("28333e")

static var serif: Font = load("res://assets/fonts/Spectral-Regular.ttf")
static var serif_medium: Font = load("res://assets/fonts/Spectral-Medium.ttf")
static var serif_italic: Font = load("res://assets/fonts/Spectral-Italic.ttf")
static var sans: Font = load("res://assets/fonts/Barlow-Medium.ttf")
static var sans_bold: Font = load("res://assets/fonts/Barlow-SemiBold.ttf")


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
	l.add_theme_constant_override("line_spacing", 3)
	return l


static func box(colour: Color, radius := 4, margin := Vector2(16, 10), line := Color.TRANSPARENT) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = colour
	s.set_corner_radius_all(radius)
	s.content_margin_left = margin.x
	s.content_margin_right = margin.x
	s.content_margin_top = margin.y
	s.content_margin_bottom = margin.y
	s.border_color = line
	s.set_border_width_all(1 if line.a > 0.0 else 0)
	s.anti_aliasing_size = 0.8
	return s


## Paper-coloured sheet used for everything the player reads.
static func sheet(margin := Vector2(34, 28)) -> PanelContainer:
	var p := PanelContainer.new()
	var s := box(Color("f7f1e6"), 3, margin)
	s.shadow_color = Color(0.09, 0.12, 0.2, 0.35)
	s.shadow_size = 24
	p.add_theme_stylebox_override("panel", s)
	return p


static func button(text: String, action: Callable, primary := false, on_paper := true) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, 50)
	b.focus_mode = Control.FOCUS_ALL
	b.add_theme_font_override("font", sans_bold)
	b.add_theme_font_size_override("font_size", 19)
	var ink := CHARCOAL if on_paper else PORCELAIN
	# Off paper the button sits on the world itself, so it brings its own dark ground.
	var fill := ink if on_paper else Color("475673")
	var rest := 0.08 if on_paper else 0.66
	var normal := EMBER if primary else Color(fill, rest)
	for state: Array in [["normal", normal], ["hover", normal.lightened(0.1) if primary else Color(fill, rest + 0.12)],
			["pressed", normal.darkened(0.12) if primary else Color(fill, rest + 0.22)], ["disabled", Color(ink, 0.05)]]:
		b.add_theme_stylebox_override(state[0], box(state[1], 3, Vector2(22, 10)))
	var focus := box(Color.TRANSPARENT, 3, Vector2(22, 10), ink)
	focus.set_border_width_all(2)
	b.add_theme_stylebox_override("focus", focus)
	var text_colour := SUN if primary else ink
	for c in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(c, text_colour)
	b.add_theme_color_override("font_disabled_color", Color(ink, 0.4))
	b.pressed.connect(action)
	return b


static func row(gap := 12) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", gap)
	return h


static func column(gap := 12) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", gap)
	return v
