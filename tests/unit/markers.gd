extends SceneTree
## tools/godot.sh --headless --path game -s ../tests/unit/markers.gd
## A friend crossing the plane of the camera can project to coordinates at which a seven-pixel diamond collapses.

class Markers extends Hud:
	var labels: Array[String] = []

	func _draw() -> void:
		labels.clear()
		_pen.begin(self)
		_places(size * 0.5)
		_pen.flush()

	func _text(_at: Vector2, words: String, _font: Font, _points: int, _colour: Color, _width := 0.0, _shade := true) -> void:
		labels.append(words)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	root.add_child(Camera3D.new())
	var hud := Markers.new()
	root.add_child(hud)
	hud.size = root.get_visible_rect().size
	hud.mates.append({"at": Vector3(0, 0, -20), "down": false, "name": "Near"})
	hud.mates.append({"at": Vector3(300, 90, -0.1), "down": false, "name": "Far"})
	for i in 4:
		await process_frame
	var ok := hud.labels == ["Near"]
	print("PASS" if ok else "FAIL", " teammate labels submitted for drawing: ", hud.labels)
	quit(0 if ok else 1)
