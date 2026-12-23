extends SceneTree
## Bakes the one small texture the snow, the clouds' shadows and the mist all read (RG slope of wind ridges, B their height,
## A broad soft noise). It tiles, and replaces noise that the shaders used to work out for every pixel.
##   tools/godot.sh --headless --path game -s ../tools/art/make_snow_detail.gd

const N := 256


func _init() -> void:
	var ridge := PackedFloat32Array()
	ridge.resize(N * N)
	var broad := PackedFloat32Array()
	broad.resize(N * N)
	for y in N:
		for x in N:
			var u := Vector2(x, y) / N
			# Ridges run along x and wander; their crests are sharp on one side, as wind leaves them.
			var bend := (_noise(u, Vector2i(3, 3), 11) - 0.5) * 0.16 + (_noise(u, Vector2i(7, 5), 12) - 0.5) * 0.05
			var v := fposmod((u.y + bend) * 9.0, 1.0)
			var crest := smoothstep(0.0, 0.72, v) * (1.0 - smoothstep(0.80, 1.0, v))
			var patchy := smoothstep(0.35, 0.72, _noise(u, Vector2i(4, 6), 13))
			var small := _noise(u, Vector2i(10, 34), 14) * 0.6 + _noise(u, Vector2i(26, 70), 15) * 0.4
			ridge[y * N + x] = crest * patchy * 0.7 + small * 0.3
			broad[y * N + x] = _noise(u, Vector2i(3, 3), 21) * 0.55 + _noise(u, Vector2i(6, 7), 22) * 0.30 + _noise(u, Vector2i(14, 13), 23) * 0.15
	var image := Image.create_empty(N, N, false, Image.FORMAT_RGBA8)
	for y in N:
		for x in N:
			var dx := ridge[y * N + (x + 1) % N] - ridge[y * N + (x + N - 1) % N]
			var dy := ridge[((y + 1) % N) * N + x] - ridge[((y + N - 1) % N) * N + x]
			image.set_pixel(x, y, Color(0.5 + dx * 1.6, 0.5 + dy * 1.6, ridge[y * N + x], broad[y * N + x]))
	image.save_png("res://assets/textures/snow_detail.png")
	print("written")
	quit()


## Value noise that repeats after `cells`.
func _noise(u: Vector2, cells: Vector2i, salt: int) -> float:
	var p := u * Vector2(cells)
	var i := Vector2i(p.floor())
	var f := p - p.floor()
	f = f * f * (Vector2.ONE * 3.0 - f * 2.0)
	var at := func(a: int, b: int) -> float: return (hash(Vector3i(posmod(a, cells.x), posmod(b, cells.y), salt)) % 4096) / 4095.0
	return lerpf(lerpf(at.call(i.x, i.y), at.call(i.x + 1, i.y), f.x), lerpf(at.call(i.x, i.y + 1), at.call(i.x + 1, i.y + 1), f.x), f.y)
