class_name Brush
## Draws an interface in a few calls instead of one for every ring and every word.
##
## It takes the same commands as a CanvasItem and holds them back until `flush`. Then everything made of triangles goes out as one piece and the
## words follow, sorted by letter size. What was held back is laid in this order: shade and plates, shapes, pictures, shapes meant to lie over
## pictures (`over`), words. Whatever has to cover words that came before it needs a `flush` in between.

const SOFT := 1.25  # how far an edge fades out, as the engine's own smooth lines do
const RING := 96  # pieces of a full circle
const KEPT := 700  # finished shapes to remember before starting afresh

static var _made := {}  # a shape already worked out: key -> [points round zero, colours]
static var _round := {}  # pieces -> the triangles of a disc of radius one

var over := false
var _on: CanvasItem
var _under: Array[Callable] = []
var _pictures: Array[Array] = []
var _points := [PackedVector2Array(), PackedVector2Array()]
var _colours := [PackedColorArray(), PackedColorArray()]
var _words := {}  # [outlined, font, size, outline] -> [[at, words, alignment, width, colour], ...]


## Call at the start of `_draw`.
func begin(on: CanvasItem) -> Brush:
	_on = on
	over = false
	_under.clear()
	_pictures.clear()
	_words.clear()
	for i in 2:
		_points[i] = PackedVector2Array()
		_colours[i] = PackedColorArray()
	return self


func flush() -> void:
	for c in _under:
		c.call()
	_under.clear()
	_send(0)
	for p in _pictures:
		_on.draw_texture_rect(p[0], p[1], false, p[2])
	_pictures.clear()
	_send(1)
	for shade: bool in [true, false]:
		for key: Array in _words:
			if key[0] != shade:
				continue
			for w: Array in _words[key]:
				if shade:
					_on.draw_multiline_string_outline(key[1], w[0], w[1], w[2], w[3], key[2], -1, key[3], w[4])
				else:
					_on.draw_multiline_string(key[1], w[0], w[1], w[2], w[3], key[2], -1, w[4])
	_words.clear()
	over = false


func _send(i: int) -> void:
	if not _points[i].is_empty():
		RenderingServer.canvas_item_add_triangle_array(_on.get_canvas_item(), PackedInt32Array(), _points[i], _colours[i])
		_points[i] = PackedVector2Array()
		_colours[i] = PackedColorArray()


func _add(points: PackedVector2Array, colours: PackedColorArray) -> void:
	_points[int(over)].append_array(points)
	_colours[int(over)].append_array(colours)


func _flat(points: PackedVector2Array, colour: Color) -> void:
	var colours := PackedColorArray()
	colours.resize(points.size())
	colours.fill(colour)
	_add(points, colours)


## Something made of several commands, all in one place: worked out once, and only moved after that. `how` draws it round zero.
func stamp(key: Array, at: Vector2, how: Callable) -> void:
	if not _made.has(key):
		var aside := Brush.new()
		how.call(aside)
		_keep(key, aside._points[0], aside._colours[0])
	_add(Transform2D(0.0, at) * (_made[key][0] as PackedVector2Array), _made[key][1])


static func _keep(key: Array, points: PackedVector2Array, colours: PackedColorArray) -> void:
	if _made.size() > KEPT:
		_made.clear()
	_made[key] = [points, colours]


# --- the commands of a CanvasItem ---------------------------------------------------------------------------------

func draw_circle(c: Vector2, r: float, colour: Color) -> void:
	var n := 12 if r < 5.0 else 28 if r < 20.0 else 56
	if not _round.has(n):
		var disc := PackedVector2Array()
		for i in n:
			disc.append_array([Vector2.ZERO, Vector2.from_angle(i * TAU / n), Vector2.from_angle((i + 1) * TAU / n)])
		_round[n] = disc
	_flat(Transform2D(Vector2(r, 0), Vector2(0, r), c) * (_round[n] as PackedVector2Array), colour)


## The number of pieces is the brush's own business.
func draw_arc(c: Vector2, r: float, from: float, to: float, _pieces: int, colour: Color, width := 1.0, _smooth := true) -> void:
	if to < from:
		var other := from
		from = to
		to = other
	var key := [&"ring", r, width, colour]
	if not _made.has(key):
		var line := PackedVector2Array()
		for i in RING + 1:
			line.append(Vector2.from_angle(i * TAU / RING) * r)
		var ring := _strip(line, colour, width)
		_keep(key, ring[0], ring[1])
	var made: Array = _made[key]
	if to - from >= TAU - 0.001:
		_add(Transform2D(0.0, c) * (made[0] as PackedVector2Array), made[1])
		return
	# As many whole pieces as go in, and one more turned back over them so that it ends where it should.
	var each := TAU / RING
	var whole := int((to - from) / each)
	if whole > 0:
		_add(Transform2D(from, c) * (made[0] as PackedVector2Array).slice(0, whole * 18), (made[1] as PackedColorArray).slice(0, whole * 18))
	var rest := to - from - whole * each
	if rest > 0.002:
		var a := from + whole * each
		var bit := _strip(PackedVector2Array([c + Vector2.from_angle(a) * r, c + Vector2.from_angle(to) * r]), colour, width)
		_add(bit[0], bit[1])


func draw_line(a: Vector2, b: Vector2, colour: Color, width := 1.0, _smooth := true) -> void:
	if a.is_equal_approx(b):
		return
	var line := _strip(PackedVector2Array([a, b]), colour, width)
	_add(line[0], line[1])


func draw_polyline(points: PackedVector2Array, colour: Color, width := 1.0, _smooth := true) -> void:
	var line := _strip(points, colour, width)
	_add(line[0], line[1])


## A line with a solid middle and an edge on both sides that fades: eighteen corners for each piece of it.
static func _strip(points: PackedVector2Array, colour: Color, width: float) -> Array:
	var n := points.size()
	var out := PackedVector2Array()
	var colours := PackedColorArray()
	if n < 2:
		return [out, colours]
	var closed := n > 2 and points[0].is_equal_approx(points[n - 1])
	var sides := PackedVector2Array()  # at every point, square to the line and long enough that it keeps its width round a corner
	for i in n:
		var before := points[i] - points[i - 1] if i > 0 else (points[0] - points[n - 2] if closed else points[1] - points[0])
		var after := points[i + 1] - points[i] if i < n - 1 else (points[1] - points[0] if closed else before)
		var p := before.normalized()
		var q := after.normalized()
		var mid := (p + q).normalized()
		if mid == Vector2.ZERO:
			mid = q
		sides.append(mid.orthogonal() / maxf(mid.dot(q), 0.5))
	var w := width * 0.5
	var none := Color(colour, 0.0)
	var inner := maxf(w - SOFT * 0.5, 0.0)  # the fading edge lies half inside the line, or it would look heavier than it is
	var outer := w + SOFT * 0.5
	var rails := PackedFloat32Array([-outer, -inner, inner, outer])
	var hues := PackedColorArray([none, colour, colour, none])
	for i in n - 1:
		for k in 3:
			var a := points[i] + sides[i] * rails[k]
			var b := points[i] + sides[i] * rails[k + 1]
			var c := points[i + 1] + sides[i + 1] * rails[k + 1]
			var d := points[i + 1] + sides[i + 1] * rails[k]
			out.append_array([a, b, c, a, c, d])
			colours.append_array([hues[k], hues[k + 1], hues[k + 1], hues[k], hues[k + 1], hues[k]])
	return [out, colours]


func draw_colored_polygon(points: PackedVector2Array, colour: Color) -> void:
	var out := PackedVector2Array()
	for i in Geometry2D.triangulate_polygon(points):
		out.append(points[i])
	_flat(out, colour)


## Corners in order round a shape without dents.
func draw_polygon(points: PackedVector2Array, colours: PackedColorArray) -> void:
	for i in range(1, points.size() - 1):
		_add(PackedVector2Array([points[0], points[i], points[i + 1]]), PackedColorArray([colours[0], colours[i], colours[i + 1]]))


func draw_rect(box: Rect2, colour: Color, filled := true, width := 1.0) -> void:
	var a := box.position
	var c := box.end
	var b := Vector2(c.x, a.y)
	var d := Vector2(a.x, c.y)
	if filled:
		_flat(PackedVector2Array([a, b, c, a, c, d]), colour)
	else:
		draw_polyline(PackedVector2Array([a, b, c, d, a]), colour, width)


func draw_style_box(style: StyleBox, box: Rect2) -> void:
	_under.append(_on.draw_style_box.bind(style, box))


func draw_texture_rect(picture: Texture2D, box: Rect2, _tile := false, tint := Color.WHITE) -> void:
	_pictures.append([picture, box, tint])


## A picture that lies under everything.
func shade(picture: Texture2D, box: Rect2, tint: Color) -> void:
	_under.append(_on.draw_texture_rect.bind(picture, box, false, tint))


func draw_string(font: Font, at: Vector2, words: String, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0, points := 16, colour := Color.WHITE) -> void:
	draw_multiline_string(font, at, words, align, width, points, -1, colour)


func draw_string_outline(font: Font, at: Vector2, words: String, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0, points := 16, outline := 1, colour := Color.WHITE) -> void:
	draw_multiline_string_outline(font, at, words, align, width, points, -1, outline, colour)


func draw_multiline_string(font: Font, at: Vector2, words: String, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0, points := 16, _lines := -1, colour := Color.WHITE) -> void:
	_words.get_or_add([false, font, points, 0], []).append([at, words, align, width, colour])


func draw_multiline_string_outline(font: Font, at: Vector2, words: String, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0, points := 16, _lines := -1, outline := 1, colour := Color.WHITE) -> void:
	_words.get_or_add([true, font, points, outline], []).append([at, words, align, width, colour])
