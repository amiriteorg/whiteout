extends SceneTree
## The brush that draws the interface in one go: tools/godot.sh --headless --path game -s ../tests/unit/brush.gd
## Its shapes have to be where the engine's own commands put them, and nothing may be left over for the next frame.

var checks := 0
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	failures += int(not ok)
	print("  ok   " if ok else " FAIL  ", what)


## The corners that can be seen, those of the fading edge left out.
func _solid(b: Brush) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in b._points[0].size():
		if b._colours[0][i].a > 0.0:
			out.append(b._points[0][i])
	return out


func _run() -> void:
	var on := Control.new()
	root.add_child(on)
	var b := Brush.new()
	var c := Vector2(300, 200)

	b.begin(on).draw_circle(c, 40.0, Color.RED)
	check(Array(b._points[0]).all(func(p: Vector2) -> bool: return p.distance_to(c) < 40.01) and b._points[0].size() % 3 == 0, "a disc stays inside its radius")

	b.begin(on).draw_arc(c, 50.0, 0, TAU, 64, Color.RED, 4.0, true)
	check(Array(_solid(b)).all(func(p: Vector2) -> bool: return absf(p.distance_to(c) - 50.0) < 2.05), "a ring is as wide as it was asked to be")
	check(Array(b._points[0]).all(func(p: Vector2) -> bool: return absf(p.distance_to(c) - 50.0) < 2.0 + Brush.SOFT), "and its edge ends soon after")

	for part: Array in [[-PI * 0.5, -PI * 0.5 + TAU * 0.37], [0.2, 0.21], [2.0, 2.0 + TAU / Brush.RING * 3.0], [1.4, 0.9]]:
		b.begin(on).draw_arc(c, 50.0, part[0], part[1], 48, Color.RED, 3.0, true)
		var from: float = minf(part[0], part[1])
		var most := 0.0
		var ok := true
		for p in _solid(b):
			var a := fposmod((p - c).angle() - from, TAU)
			if a > TAU - 0.001:
				a = 0.0
			most = maxf(most, a)
			ok = ok and a < absf(part[1] - part[0]) + 0.002
		check(ok and absf(most - absf(part[1] - part[0])) < 0.002, "part of a ring from %.2f to %.2f ends where it should (%.3f)" % [part[0], part[1], most])

	b.begin(on).draw_line(Vector2(10, 10), Vector2(110, 10), Color.RED, 6.0, true)
	var box := Rect2(_solid(b)[0], Vector2.ZERO)
	for p in _solid(b):
		box = box.expand(p)
	check(box.position.x == 10.0 and box.end.x == 110.0 and absf(box.size.y - (6.0 - Brush.SOFT)) < 0.01, "a line keeps its length and its width (%s)" % box)
	b.begin(on).draw_line(c, c, Color.RED, 2.0)
	check(b._points[0].is_empty(), "a line without length is nothing")

	Brush._made.clear()
	b.begin(on)
	Icons.draw(b, &"gear", c, 20.0, Color.RED)
	var first: PackedVector2Array = b._points[0].duplicate()
	var kept := Brush._made.size()
	b.begin(on)
	Icons.draw(b, &"gear", c + Vector2(70, 5), 20.0, Color.RED)
	check(first.size() > 100 and first.size() == b._points[0].size() and Brush._made.size() == kept, "an icon is worked out once (%d corners)" % first.size())
	check(range(first.size()).all(func(i: int) -> bool: return (first[i] + Vector2(70, 5)).distance_to(b._points[0][i]) < 0.01), "and only moved after that")
	for which: StringName in Icons.LINES:
		b.begin(on)
		Icons.draw(b, which, c, 20.0, Color.RED)
		if b._points[0].is_empty() or not Array(b._points[0]).all(func(p: Vector2) -> bool: return p.is_finite() and p.distance_to(c) < 40.0):
			check(false, "the icon %s stays in its place" % which)

	# A night of fading words must not fill the memory with every shade they had.
	for i in Brush.KEPT * 3:
		b.begin(on).draw_arc(c, 20.0, 0, TAU, 40, Color(1, 1, 1, i / 5000.0), 2.0)
	check(Brush._made.size() <= Brush.KEPT + 1, "it doesn't remember without end (%d)" % Brush._made.size())

	# Everything is sent, in one of the frames the engine allows drawing in.
	var sent := [0, 0]
	on.draw.connect(func() -> void:
		b.begin(on)
		b.draw_circle(c, 9.0, Color.RED)
		b.over = true
		b.draw_circle(c, 5.0, Color.BLUE)
		b.over = false
		b.draw_string_outline(Look.sans_bold, c, "words", 0, -1, 14, 4, Color.BLACK)
		b.draw_string(Look.sans_bold, c, "words", 0, -1, 14, Color.WHITE)
		b.draw_style_box(Look.plate(Color.RED, 6), Rect2(c, c))
		sent[0] = b._points[0].size() + b._points[1].size() + b._words.size() + b._under.size()
		b.flush()
		sent[1] = b._points[0].size() + b._points[1].size() + b._words.size() + b._under.size() + b._pictures.size())
	on.queue_redraw()
	for i in 3:
		await process_frame
	check(sent[0] > 0 and sent[1] == 0, "a flush leaves nothing behind (%d, %d)" % sent)
	print("%s: %d checks, %d failed" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures > 0 else 0)
