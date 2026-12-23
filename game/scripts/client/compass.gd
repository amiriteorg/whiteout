class_name Compass
## The strip at the top of the view: which way you face, and which way everything that matters lies.

const VIEW := 130.0  # degrees across the strip
const NAMES := {0: "N", 45: "NE", 90: "E", 135: "SE", 180: "S", 225: "SW", 270: "W", 315: "NW"}


## Degrees clockwise from north of something seen from `at`.
static func bearing(at: Vector3, to: Vector3) -> float:
	return rad_to_deg(atan2(to.x - at.x, -(to.z - at.z)))


## `marks`: [{"at" degrees, "kind" &"goal"|&"mate"|&"ping"|&"clue"|&"air", "colour", "icon"?}]
static func draw(on: CanvasItem, c: Vector2, width: float, heading: float, marks: Array[Dictionary], alpha: float) -> void:
	var half := width * 0.5
	var dark := Color(Look.INK, Look.solid(0.55) * alpha)
	var none := Color(Look.INK, 0.0)
	for side: float in [-1.0, 1.0]:
		on.draw_polygon(PackedVector2Array([c + Vector2(0, -20), c + Vector2(side * (half + 60.0), -20), c + Vector2(side * (half + 60.0), 30), c + Vector2(0, 30)]),
			PackedColorArray([dark, none, none, dark]))
		on.draw_polygon(PackedVector2Array([c, c + Vector2(side * half, 0), c + Vector2(side * half, 1.5), c + Vector2(0, 1.5)]),
			PackedColorArray([Color(Look.IVORY, alpha * 0.8), Color(Look.IVORY, 0), Color(Look.IVORY, 0), Color(Look.IVORY, alpha * 0.8)]))
	var step := width / VIEW
	for d in range(ceili((heading - VIEW * 0.5) / 15.0) * 15, floori(heading + VIEW * 0.5) + 1, 15):
		var x := (d - heading) * step
		var fade := alpha * (1.0 - pow(absf(x) / half, 3.0))
		var named: bool = NAMES.has(posmod(d, 360))
		on.draw_line(c + Vector2(x, 1), c + Vector2(x, 9 if named else 6), Color(Look.IVORY, fade * 0.9), 2.0 if named else 1.2, true)
		if named:
			_word(on, c + Vector2(x, 27), on.tr(NAMES[posmod(d, 360)]), Look.serif, 21, Color(Look.IVORY, fade))
		elif width > 400.0:
			_word(on, c + Vector2(x, 23), str(posmod(d, 360)), Look.sans, 11, Color(Look.IVORY, fade * 0.75))
	on.draw_colored_polygon(PackedVector2Array([c + Vector2(-4, -3), c + Vector2(4, -3), c + Vector2(0, 3)]), Color(Look.IVORY, alpha))
	for m in marks:
		var off := wrapf(m.at - heading, -180.0, 180.0)
		var out := absf(off) > VIEW * 0.5
		var at := c + Vector2(clampf(off * step, -half, half), -9)
		var colour := Color(m.colour, alpha * (0.6 if out else 1.0))
		if m.has("icon"):
			on.draw_circle(at + Vector2(0, -1), 9.0, Color(Look.INK, 0.6 * alpha))
			Icons.draw(on, m.icon, at + Vector2(0, -1), 6.0, colour)
		else:
			Icons.diamond(on, at, 7.0 if m.kind == &"goal" else 5.5, colour, m.kind == &"goal")
		if out:  # behind you: an arrow for the shorter way round
			var s := signf(off)
			on.draw_polyline(PackedVector2Array([at + Vector2(s * 12, -4), at + Vector2(s * 16, 0), at + Vector2(s * 12, 4)]), colour, 1.8, true)


static func _word(on: CanvasItem, at: Vector2, words: String, font: Font, points: int, colour: Color) -> void:
	var p := at - Vector2(font.get_string_size(words, 0, -1, points).x * 0.5, 0)
	on.draw_string_outline(font, p, words, 0, -1, points, 4, Color(Look.INK, colour.a * 0.6))
	on.draw_string(font, p, words, 0, -1, points, colour)
