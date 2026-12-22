class_name Icons
## Line icons drawn with one stroke weight, so the interface needs no image files.


static func draw(on: CanvasItem, which: StringName, c: Vector2, r: float, colour: Color) -> void:
	var w := maxf(r * 0.13, 2.0)
	match which:
		&"fire":
			on.draw_arc(c, r * 0.62, 0, TAU, 32, colour, w, true)
			for d: Vector2 in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
				on.draw_line(c + d * r * 0.4, c + d * r, colour, w, true)
		&"aim":
			on.draw_arc(c, r * 0.8, 0, TAU, 32, colour, w, true)
			on.draw_circle(c, r * 0.16, colour)
		&"jump":
			_path(on, c, r, [Vector2(-0.7, 0.1), Vector2(0, -0.6), Vector2(0.7, 0.1)], colour, w)
			_path(on, c, r, [Vector2(-0.7, 0.7), Vector2(0, 0.0), Vector2(0.7, 0.7)], colour, w)
		&"wings":
			_path(on, c, r, [Vector2(0, 0.5), Vector2(-0.35, -0.15), Vector2(-1.0, -0.5), Vector2(-0.75, 0.1), Vector2(-0.45, 0.3), Vector2(0, 0.5)], colour, w)
			_path(on, c, r, [Vector2(0, 0.5), Vector2(0.35, -0.15), Vector2(1.0, -0.5), Vector2(0.75, 0.1), Vector2(0.45, 0.3), Vector2(0, 0.5)], colour, w)
		&"dash":
			for i in 3:
				var y := (i - 1) * 0.5
				_path(on, c, r, [Vector2(-0.8 + absf(y) * 0.5, y), Vector2(0.5 - absf(y) * 0.4, y)], colour, w)
			_path(on, c, r, [Vector2(0.35, -0.5), Vector2(0.9, 0), Vector2(0.35, 0.5)], colour, w)
		&"slide":
			_path(on, c, r, [Vector2(-0.9, 0.55), Vector2(0.5, 0.55), Vector2(0.9, 0.2)], colour, w)
			_path(on, c, r, [Vector2(-0.6, 0.15), Vector2(0.1, 0.1), Vector2(-0.35, -0.45)], colour, w)
			on.draw_circle(c + Vector2(-0.55, -0.6) * r, r * 0.17, colour)
		&"swap":
			_path(on, c, r, [Vector2(-0.8, -0.3), Vector2(0.75, -0.3), Vector2(0.4, -0.65)], colour, w)
			_path(on, c, r, [Vector2(0.8, 0.3), Vector2(-0.75, 0.3), Vector2(-0.4, 0.65)], colour, w)
		&"sight":
			var lid := PackedVector2Array()
			for i in 17:
				var t := i / 16.0
				lid.append(c + Vector2(lerpf(-1, 1, t), -sin(t * PI) * 0.6) * r)
			on.draw_polyline(lid, colour, w, true)
			for i in lid.size():
				lid[i].y = 2.0 * c.y - lid[i].y
			on.draw_polyline(lid, colour, w, true)
			on.draw_circle(c, r * 0.26, colour)
		&"magic":
			for i in 6:
				var d := Vector2.UP.rotated(i * TAU / 6.0)
				on.draw_line(c, c + d * r, colour, w, true)
				for side: float in [-1.0, 1.0]:
					on.draw_line(c + d * r * 0.55, c + d * r * 0.55 + d.rotated(side * 0.8) * r * 0.36, colour, w, true)
		&"dismount":
			_path(on, c, r, [Vector2(0, -0.8), Vector2(0, 0.35)], colour, w)
			_path(on, c, r, [Vector2(-0.45, -0.1), Vector2(0, 0.38), Vector2(0.45, -0.1)], colour, w)
			_path(on, c, r, [Vector2(-0.8, 0.75), Vector2(0.8, 0.75)], colour, w)
		&"book":
			_path(on, c, r, [Vector2(0, -0.5), Vector2(-0.8, -0.7), Vector2(-0.8, 0.55), Vector2(0, 0.75), Vector2(0.8, 0.55), Vector2(0.8, -0.7), Vector2(0, -0.5), Vector2(0, 0.75)], colour, w)
		&"lantern":
			_path(on, c, r, [Vector2(-0.45, -0.35), Vector2(0.45, -0.35), Vector2(0.55, 0.75), Vector2(-0.55, 0.75), Vector2(-0.45, -0.35)], colour, w)
			on.draw_arc(c + Vector2(0, -0.42) * r, r * 0.4, PI, TAU, 16, colour, w, true)
			_path(on, c, r, [Vector2(0, -0.05), Vector2(0.2, 0.35), Vector2(0, 0.52), Vector2(-0.2, 0.35), Vector2(0, -0.05)], colour, w)
		&"menu":
			for i in 3:
				_path(on, c, r, [Vector2(-0.7, (i - 1) * 0.5), Vector2(0.7, (i - 1) * 0.5)], colour, w)


static func _path(on: CanvasItem, c: Vector2, r: float, points: Array, colour: Color, w: float) -> void:
	var out := PackedVector2Array()
	for p: Vector2 in points:
		out.append(c + p * r)
	on.draw_polyline(out, colour, w, true)
