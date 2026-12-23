class_name PadNames
## What the buttons of the controller in somebody's hands are called: letters on most of them, shapes on Sony's.

const SHAPES := {"A": "Cross", "B": "Circle", "X": "Square", "Y": "Triangle", "LB": "L1", "RB": "R1", "LT": "L2", "RT": "R2"}

static var sony := false


static func look_at(name_: String) -> void:
	var n := name_.to_lower()
	sony = ["dualsense", "dualshock", "playstation", "ps4", "ps5", "sony"].any(func(w: String) -> bool: return n.contains(w))


## In a sentence.
static func word(button: String) -> String:
	return SHAPES.get(button, button) if sony else button


## On the drawn key. Shapes are drawn, not written: no font has to have them.
static func key(on: CanvasItem, c: Vector2, button: String, a: float) -> void:
	var r := 13.0
	var wide := 0.0 if button.length() == 1 else 8.0
	on.draw_style_box(Look.plate(Color(Look.IVORY, 0.92 * a), 13), Rect2(c - Vector2(r + wide, r), Vector2(r + wide, r) * 2.0))
	var ink := Color(Look.INK, a)
	if sony and button.length() == 1:
		match button:
			"A":
				on.draw_line(c + Vector2(-5, -5), c + Vector2(5, 5), ink, 2.5, true)
				on.draw_line(c + Vector2(5, -5), c + Vector2(-5, 5), ink, 2.5, true)
			"B":
				on.draw_arc(c, 6.0, 0, TAU, 28, ink, 2.5, true)
			"X":
				on.draw_rect(Rect2(c - Vector2.ONE * 5.0, Vector2.ONE * 10.0), ink, false, 2.5)
			"Y":
				on.draw_polyline(PackedVector2Array([c + Vector2(0, -6.5), c + Vector2(6.5, 4.5), c + Vector2(-6.5, 4.5), c + Vector2(0, -6.5)]), ink, 2.5, true)
		return
	var words := word(button)
	on.draw_string(Look.sans_bold, c + Vector2(-Look.sans_bold.get_string_size(words, 0, -1, 14).x * 0.5, 5), words, 0, -1, 14, ink)
