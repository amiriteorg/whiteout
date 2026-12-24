class_name MapView
extends Control
## The full map: a picture of tonight's real landscape taken from high above, cloud over what the party hasn't seen, names as places are
## found, and one waypoint each. The round map in the corner looks at the same picture.

signal waypoint(at: Vector3)  # Vector3.INF takes it away

const HALF := 860.0  # metres from the middle to the edge of the picture
const TILT := deg_to_rad(-60.0)
const CELLS := 100
const FOOT := 62.0  # metres seen around somebody walking, and from the air
const WING := 125.0
const NAMES := {"cabin": ["Lake cabin", &"house"], "refuge": ["Lodge", &"house"], "relay": ["Relay station", &"tower"], "archive": ["Observatory", &"peaks"],
	"pass": ["Mountain pass", &"arch"], "lake": ["The lake", &"wave"], "hamlet": ["Hamlet", &"house"], "woods": ["Birch wood", &"tree"], "bridge": ["Railway bridge", &"arch"],
	"wreck": ["Ship in the ice", &"flag"], "canyon": ["Blue canyon", &"peaks"], "plateau": ["Bones on the plateau", &"wave"], "farm": ["Far farm", &"house"],
	"oldwood": ["Golden tree", &"tree"], "stones": ["Giants’ ring", &"person"], "steeple": ["Drowned church", &"tower"]}
const SITES := {"camp": ["Old camp", &"flag"], "stones": ["Standing stones", &"peaks"], "procession": ["Stone walkers", &"person"], "arch": ["Ruined arch", &"arch"], "house": ["Empty house", &"house"]}

var world: WorldBuilder.World
var picture: Texture2D
var me := Vector3.ZERO
var yaw := 0.0
var mates: Array[Dictionary] = []  # {"name", "at", "down"}
var waypoints: Array[Dictionary] = []  # {"at", "name", "mine"}
var pings: Array[Dictionary] = []
var goal := Vector3.INF
var objective := ""
var touch := false
var found := {}  # landmark -> true
var inset := Vector4.ZERO:
	set(value):
		inset = value
		_fit()
var _chart := TextureRect.new()
var _seen := Image.create_empty(CELLS, CELLS, false, Image.FORMAT_L8)
var _seen_texture: ImageTexture
var _dirty := false
var _paint := ShaderMaterial.new()
var _basis := Basis.from_euler(Vector3(TILT, 0, 0))
var _zoom := 2.6
var _middle := Vector2(0.5, 0.5)  # what the view is centred on, in the picture's own units
var _fingers := {}
var _moved := 0.0
var _side: PanelContainer
var _steps: VBoxContainer  # closer, further, back to where I stand
var _places: GridContainer
var _clues: VBoxContainer
var _aim: Label
var _labels: Array[Rect2] = []


func _ready() -> void:
	clip_contents = true
	mouse_filter = MOUSE_FILTER_STOP


func setup(of: WorldBuilder.World) -> void:
	world = of
	_paint.shader = load("res://assets/materials/chart.gdshader")
	_paint.set_shader_parameter("cloud", load("res://assets/textures/snow_detail.png"))
	forget()
	_chart.material = _paint
	_chart.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_chart.stretch_mode = TextureRect.STRETCH_SCALE
	_chart.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_chart)
	var over := Control.new()
	over.mouse_filter = MOUSE_FILTER_IGNORE
	over.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	over.draw.connect(func() -> void: _draw_over(over))
	add_child(over)
	_chart.draw.connect(over.queue_redraw)
	_build_side()
	var zoom := Look.column(8)
	_steps = zoom
	zoom.set_anchors_and_offsets_preset(PRESET_BOTTOM_RIGHT)
	zoom.grow_vertical = GROW_DIRECTION_BEGIN
	zoom.grow_horizontal = GROW_DIRECTION_BEGIN
	add_child(zoom)
	_fit()
	for b: Array in [[&"plus", func() -> void: _zoom_at(1.4, _centre())], [&"minus", func() -> void: _zoom_at(1.0 / 1.4, _centre())], [&"aim", func() -> void: _look_at_me()]]:
		var button := Look.button("", b[1])
		button.custom_minimum_size = Vector2(62, 62)
		Look.dress(button, false, Vector2(4, 4))
		button.draw.connect(func() -> void: Icons.draw(button, b[0], button.size * 0.5, 11, Look.IVORY))
		zoom.add_child(button)


## The picture runs to every edge; what is read and pressed on it keeps clear of the notch and the home bar.
func _fit() -> void:
	if _steps == null:
		return
	_side.offset_left = 26 + inset.x
	_side.offset_right = 326 + inset.x
	_side.offset_top = 22 + inset.y
	_side.offset_bottom = -62 - inset.w
	_steps.offset_right = -32 - inset.z
	_steps.offset_left = _steps.offset_right
	_steps.offset_bottom = -72 - inset.w
	_steps.offset_top = _steps.offset_bottom


## A new night: nobody has been anywhere.
func forget() -> void:
	_seen.fill(Color.BLACK)
	_seen_texture = ImageTexture.create_from_image(_seen)
	_paint.set_shader_parameter("seen", _seen_texture)
	found.clear()
	picture = null


## What this player has uncovered, for the same night after a restart.
func memory() -> Dictionary:
	return {"half": HALF, "seen": Marshalls.raw_to_base64(_seen.get_data().compress(FileAccess.COMPRESSION_DEFLATE)), "found": found.keys()}


func recall(kept: Dictionary) -> void:
	var seen := Marshalls.base64_to_raw(str(kept.get("seen", ""))).decompress(CELLS * CELLS, FileAccess.COMPRESSION_DEFLATE)
	if seen.size() == CELLS * CELLS and float(kept.get("half", 740.0)) == HALF:  # one kept from a smaller world would lie in the wrong place
		_seen.set_data(CELLS, CELLS, false, Image.FORMAT_L8, seen)
		_seen_texture.update(_seen)
	for key: Variant in kept.get("found", []) if kept.get("found") is Array else []:
		if NAMES.has(key) and world.landmarks.has(key):
			found[key] = true


## Takes the picture, once, in clear weather. The main view is covered while it happens.
func paint(sky: Atmosphere, big: bool) -> void:
	var glass := SubViewport.new()
	glass.world_3d = world.root.get_world_3d()
	glass.size = Vector2i.ONE * (2048 if big else 1024)
	glass.msaa_3d = Viewport.MSAA_2X if big else Viewport.MSAA_DISABLED
	glass.render_target_update_mode = SubViewport.UPDATE_ONCE
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = HALF * 2.0
	camera.near = 1.0
	camera.far = 3000.0
	camera.transform = Transform3D(_basis, _basis.z * 1200.0)
	glass.add_child(camera)
	world.root.add_child(glass)  # this view itself is only in the tree while it is open
	camera.make_current()
	sky.pose(true)
	await RenderingServer.frame_post_draw
	sky.pose(false)
	if not is_instance_valid(glass):
		return
	var image := glass.get_texture().get_image()
	glass.queue_free()
	if image == null or image.is_empty():
		return
	image.generate_mipmaps()
	picture = ImageTexture.create_from_image(image)
	_chart.texture = picture


## Where a place in the valley is on the picture, 0..1 both ways.
func at_picture(p: Vector3) -> Vector2:
	return Vector2(0.5 + p.dot(_basis.x) / (HALF * 2.0), 0.5 - p.dot(_basis.y) / (HALF * 2.0))


func see(at: Vector3, flying: bool) -> void:
	var r := WING if flying else FOOT
	var c := at_picture(at) * CELLS
	var wide := r / (HALF * 2.0) * CELLS
	for y in range(maxi(floori(c.y - wide), 0), mini(ceili(c.y + wide), CELLS - 1) + 1):
		for x in range(maxi(floori(c.x - wide), 0), mini(ceili(c.x + wide), CELLS - 1) + 1):
			var d := Vector2(x + 0.5 - c.x, (y + 0.5 - c.y) / sin(-TILT)).length() / wide
			var light := clampf(1.6 - d * 1.35, 0.0, 1.0)
			if light > _seen.get_pixel(x, y).r + 0.02:
				_seen.set_pixel(x, y, Color(light, light, light))
				_dirty = true
	if _dirty:
		_dirty = false
		_seen_texture.update(_seen)


func _known(at: Vector3) -> bool:
	var c := at_picture(at) * CELLS
	return Rect2(0, 0, CELLS, CELLS).has_point(c) and _seen.get_pixelv(Vector2i(c)).r > 0.45


## The name of a landmark reached for the first time, or "".
func arrive(at: Vector3) -> String:
	for key: String in NAMES:
		if not found.has(key) and world.landmarks.has(key) and at.distance_to(world.landmarks[key]) < (48.0 if key != "lake" else 70.0):
			found[key] = true
			return NAMES[key][0]
	return ""


# --- the open map -------------------------------------------------------------------------------------------------

func opened(facts: Dictionary, order: Array[String]) -> void:
	_fingers.clear()
	_look_at_me()
	_paint.set_shader_parameter("steady", float(Prefs.on("steady")))
	for c in _places.get_children() + _clues.get_children():
		c.queue_free()
	_aim.text = objective
	for id in order.slice(-5):
		var r := Look.row(10)
		r.add_child(Look.icon(&"check" if facts[id].shared else &"diamond", 14, Look.IVORY if facts[id].shared else Look.AMBER))
		var l := Look.paragraph(facts[id].title, Look.sans, 15, Look.IVORY)
		l.size_flags_horizontal = SIZE_EXPAND_FILL
		r.add_child(l)
		_clues.add_child(r)
	if order.is_empty():
		_clues.add_child(Look.label("Nothing yet", Look.sans, 15, Color(Look.IVORY, 0.75)))
	var known: Array = found.keys()
	known.sort_custom(func(a: String, b: String) -> bool: return world.landmarks[a].distance_to(me) < world.landmarks[b].distance_to(me))
	_places.columns = 2 if touch else 1
	for key: String in known.slice(0, 5):
		var far := int(world.landmarks[key].distance_to(me))
		var words := tr(NAMES[key][0]) + ("\n" if touch else "     ") + "%d m" % far
		var b := Look.button(words, func() -> void: waypoint.emit(world.landmarks[key]))
		Look.dress(b, false, Vector2(4, 3))
		b.size_flags_horizontal = SIZE_EXPAND_FILL
		b.custom_minimum_size.y = 62 if touch else 44
		b.add_theme_font_override("font", Look.sans)
		b.add_theme_font_size_override("font_size", 14 if touch else 15)
		_places.add_child(b)


func _build_side() -> void:
	_side = Look.sheet(Vector2(20, 18))
	_side.set_anchors_and_offsets_preset(PRESET_LEFT_WIDE)
	add_child(_side)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	_side.add_child(scroll)
	var col := Look.column(8)
	col.size_flags_horizontal = SIZE_EXPAND_FILL
	scroll.add_child(col)
	col.add_child(Look.heading("Map", 24))
	col.add_child(_small("Objective"))
	_aim = Look.paragraph("", Look.serif, 20, Look.IVORY, 250)
	col.add_child(_aim)
	col.add_child(_small("Clues"))
	_clues = Look.column(4)
	col.add_child(_clues)
	col.add_child(_small("Places found"))
	_places = GridContainer.new()
	col.add_child(_places)


func _small(text: String) -> Label:
	var l := Look.label(text, Look.spaced(), 15, Look.AMBER)
	l.uppercase = true
	return l


func _span() -> float:
	return size.x * _zoom * 0.62


func _screen(p: Vector2) -> Vector2:
	return _centre() + (p - _middle) * _span()


## The middle of what the page beside it leaves free.
func _centre() -> Vector2:
	return Vector2((size.x + inset.x - inset.z) * 0.5 + 150.0, size.y * 0.5)


func _look_at_me() -> void:
	_middle = at_picture(me)
	_zoom = maxf(_zoom, 2.2)


## Closer or further, with the same ground staying under `at`.
func _zoom_at(by: float, at: Vector2) -> void:
	var off := (at - _centre()) / _span()
	_zoom = clampf(_zoom * by, 0.9, 7.0)
	_middle += off - (at - _centre()) / _span()


func _process(_delta: float) -> void:
	if not is_visible_in_tree():
		return
	_middle = _middle.clamp(Vector2.ONE * 0.02, Vector2.ONE * 0.98)
	_chart.position = _screen(Vector2.ZERO)
	_chart.size = Vector2.ONE * _span()
	_chart.queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch or (event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and not touch):
		var i: int = event.index if event is InputEventScreenTouch else 0
		if event.pressed:
			_fingers[i] = event.position
			_moved = 0.0 if _fingers.size() == 1 else INF
		elif _fingers.erase(i):
			if not event.canceled and _moved < 9.0 and _fingers.is_empty():
				_tap(event.position)
	elif event is InputEventScreenDrag or (event is InputEventMouseMotion and _fingers.has(0) and not touch):
		var i: int = event.index if event is InputEventScreenDrag else 0
		if not _fingers.has(i):
			return
		_moved += event.relative.length()
		if _fingers.size() == 1:
			_middle -= event.relative / _span()
		else:
			for other: int in _fingers:
				if other != i:
					var before: float = _fingers[i].distance_to(_fingers[other])
					_zoom_at(event.position.distance_to(_fingers[other]) / maxf(before, 1.0), (event.position + _fingers[other]) * 0.5)
					break
		_fingers[i] = event.position
	elif event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		_zoom_at(1.12 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / 1.12, event.position)
	elif event is InputEventMagnifyGesture:  # a trackpad: pinch, and two fingers to move
		_zoom_at(event.factor, event.position)
	elif event is InputEventPanGesture:
		_middle += event.delta * 30.0 / _span()


## Puts the waypoint on the ground under the finger; tapping the waypoint takes it up again.
func _tap(at: Vector2) -> void:
	for w in waypoints:
		if w.mine and _screen(at_picture(w.at)).distance_to(at) < 28.0:
			waypoint.emit(Vector3.INF)
			return
	var p := (at - _screen(Vector2.ZERO)) / _span()
	var from := _basis.x * (p.x - 0.5) * HALF * 2.0 - _basis.y * (p.y - 0.5) * HALF * 2.0 + _basis.z * 1200.0
	var hit := world.root.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from - _basis.z * 3000.0, Config.LAYER_WORLD))
	waypoint.emit(hit.position if not hit.is_empty() else from - _basis.z * (from.y / _basis.z.y))


func _draw_over(on: Control) -> void:
	# Straight to where you are going, in dashes.
	var here := _screen(at_picture(me))
	_labels.clear()
	_labels.append(Rect2(here - Vector2.ONE * 18, Vector2.ONE * 36))
	if goal != Vector3.INF:
		_labels.append(Rect2(_screen(at_picture(goal)) - Vector2(19, 44), Vector2(38, 48)))
	for p in waypoints + pings:
		_labels.append(Rect2(_screen(at_picture(p.at)) - Vector2(19, 44), Vector2(38, 48)))
	for m in mates:
		_labels.append(Rect2(_screen(at_picture(m.at)) - Vector2.ONE * 9, Vector2.ONE * 18))
	for w in waypoints:
		if w.mine:
			on.draw_dashed_line(here, _screen(at_picture(w.at)), Color(Look.INK, 0.6), 6.0, 13.0, true, true)
			on.draw_dashed_line(here, _screen(at_picture(w.at)), Look.AMBER, 3.0, 13.0, true, true)
	for site: Dictionary in (world.wilds.sites if world.wilds != null else []):
		if _known(site.pos) and SITES.has(site.kind):
			_sign(on, _screen(at_picture(site.pos)), SITES[site.kind][0] if _zoom > 3.2 else "", SITES[site.kind][1])
	for key: String in found:
		_sign(on, _screen(at_picture(world.landmarks[key])), NAMES[key][0], NAMES[key][1])
	if goal != Vector3.INF:
		_pin(on, _screen(at_picture(goal)), Look.AMBER, &"diamond")
	for w in waypoints:
		_pin(on, _screen(at_picture(w.at)), Look.IVORY if w.mine else Look.GLACIER, &"flag")
	for p in pings:
		_pin(on, _screen(at_picture(p.at)), Look.BLOOD if p.kind == &"danger" else Look.GLACIER, StringName(Hud.PINGS[p.kind][0]))
	for m in mates:
		var at := _screen(at_picture(m.at))
		if not _label_area().has_point(at):
			continue
		var colour := Look.BLOOD.lightened(0.25) if m.down else Look.GLACIER
		var width := Look.sans_bold.get_string_size(m.name, 0, -1, 15).x + 36
		var box := Look.tag_rect(at, Vector2(width, 25), _label_area(), _labels, false)
		if box.has_area():
			on.draw_line(at, box.get_center(), Color(Look.INK, 0.7), 2, true)
			on.draw_style_box(Look.plate(Color(Look.INK, 0.88), 6, colour), box)
			Icons.diamond(on, box.position + Vector2(13, 12), 6, colour, true)
			on.draw_string(Look.sans_bold, box.position + Vector2(24, 18), m.name, 0, -1, 15, Look.IVORY)
		Icons.diamond(on, at, 7.0, colour, true)
	arrow(on, here, yaw, 14.0)
	# Legend.
	var y := size.y - 28.0 - inset.w
	on.draw_rect(Rect2(0, size.y - 52 - inset.w, size.x, 52 + inset.w), Color(Look.INK, 0.72))
	var x := 40.0 + inset.x
	for l: Array in [[&"you", "You"], [&"mate", "Others"], [&"goal", "Objective"], [&"flag", "Waypoint: tap the map" if touch else "Waypoint: click the map"], [&"fog", "Not seen yet"]]:
		match l[0]:
			&"you": arrow(on, Vector2(x, y), 0.0, 9.0)
			&"mate": Icons.diamond(on, Vector2(x, y), 8.0, Look.GLACIER, true)
			&"goal": Icons.diamond(on, Vector2(x, y), 8.0, Look.AMBER, true)
			&"flag": Icons.draw(on, &"flag", Vector2(x, y), 9.0, Look.IVORY)
			&"fog": on.draw_rect(Rect2(x - 12, y - 8, 24, 16), Color("6b7885"))
		var words := on.tr(l[1])
		on.draw_string(Look.sans, Vector2(x + 20, y + 5), words, 0, -1, 14, Look.IVORY)
		x += 58.0 + Look.sans.get_string_size(words, 0, -1, 14).x


static func arrow(on: CanvasItem, at: Vector2, facing: float, r: float) -> void:
	var d := Vector2.UP.rotated(-facing)
	var side := d.orthogonal()
	var shape := PackedVector2Array([at + d * r * 1.25, at - d * r * 0.8 + side * r * 0.85, at - d * r * 0.35, at - d * r * 0.8 - side * r * 0.85])
	on.draw_colored_polygon(shape, Look.INK)
	shape.append(shape[0])
	on.draw_polyline(shape, Look.IVORY, 2.5, true)


func _pin(on: Control, at: Vector2, colour: Color, icon: StringName) -> void:
	var c := at + Vector2(0, -24)
	on.draw_colored_polygon(PackedVector2Array([at, c + Vector2(-9, 9), c + Vector2(9, 9)]), colour)
	on.draw_circle(c, 15, Look.INK)
	on.draw_arc(c, 15, 0, TAU, 40, colour, 3.0, true)
	Icons.draw(on, icon, c, 7.0, colour)


func _sign(on: Control, at: Vector2, words: String, icon: StringName) -> void:
	if words == "":
		on.draw_circle(at, 10, Color(Look.INK, 0.75))
		Icons.draw(on, icon, at, 6, Look.IVORY)
		return
	var said := on.tr(words)
	var w := Look.sans_bold.get_string_size(said, 0, -1, 14).x
	if not _label_area().has_point(at):
		return
	var box := Look.tag_rect(at, Vector2(w + 42, 26), _label_area(), _labels, false)
	if not box.has_area():
		return
	on.draw_line(at, box.get_center(), Color(Look.IVORY, 0.7), 2.0, true)
	on.draw_style_box(Look.plate(Color(Look.IVORY, 0.94), 5), box)
	Icons.draw(on, icon, box.position + Vector2(15, 13), 7, Look.INK)
	on.draw_string(Look.sans_bold, box.position + Vector2(30, 18), said, 0, -1, 14, Look.INK)
	on.draw_circle(at, 3.5, Look.IVORY)


func _label_area() -> Rect2:
	return Rect2(332 + inset.x, 8 + inset.y, size.x - 430 - inset.x - inset.z, size.y - 66 - inset.y - inset.w)


# --- the round one ------------------------------------------------------------------------------------------------

class Round:
	extends Control
	## Off unless somebody asks for it. Turns with nothing: north stays up.
	const R := 74.0
	const SHOWN := 130.0  # metres from the middle to the rim

	var chart: MapView
	var shown := false
	var _picture := TextureRect.new()
	var _paint := ShaderMaterial.new()

	func _init(of: MapView) -> void:
		chart = of
		mouse_filter = MOUSE_FILTER_IGNORE
		_picture.mouse_filter = MOUSE_FILTER_IGNORE
		_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		_picture.size = Vector2.ONE * R * 2.0
		add_child(_picture)
		var over := Control.new()
		over.mouse_filter = MOUSE_FILTER_IGNORE
		add_child(over)
		over.draw.connect(func() -> void:
			var c := Vector2.ONE * R
			over.draw_arc(c, R, 0, TAU, 72, Color(Look.IVORY, 0.75), 2.0, true)
			for m in chart.mates:
				_dot(over, m.at, Look.BLOOD if m.down else Look.GLACIER, false)
			for w in chart.waypoints:
				_dot(over, w.at, Look.IVORY, false)
			if chart.goal != Vector3.INF:
				_dot(over, chart.goal, Look.AMBER, true)
			MapView.arrow(over, c, chart.yaw, 8.0))
		_picture.draw.connect(over.queue_redraw)

	## Under the row in the corner, on the side away from the party, and above the buttons on glass.
	func stand(hud: Hud) -> void:
		shown = hud.visible
		var under := 80.0 + hud.inset.y
		var k := 1.0
		if hud.touch:
			k = clampf((hud.size.y - hud.inset.w - 376.0 - 4.0 - under) / (R * 2.0), 0.5, 1.0)
		var left := hud.touch and Prefs.on("left_handed")
		scale = hud.scale * k
		position = Vector2(hud.inset.x + 24.0 if left else hud.size.x - hud.inset.z - 24.0 - R * 2.0 * k, under) * hud.scale
		modulate.a = Prefs.num("hud_opacity")

	func _dot(on: Control, at: Vector3, colour: Color, full: bool) -> void:
		var off := (chart.at_picture(at) - chart.at_picture(chart.me)) * R / (SHOWN / (HALF * 2.0))
		Icons.diamond(on, Vector2.ONE * R + off.limit_length(R), 7.0, colour, full)

	func _process(_delta: float) -> void:
		visible = shown and Prefs.on("round_map") and chart.picture != null
		if not visible:
			return
		if _paint.shader == null:
			_paint.shader = chart._paint.shader
			_paint.set_shader_parameter("cloud", load("res://assets/textures/snow_detail.png"))
			_paint.set_shader_parameter("circle", 1.0)
			_paint.set_shader_parameter("reach", SHOWN / (HALF * 2.0))
			_picture.material = _paint
		_picture.texture = chart.picture
		_paint.set_shader_parameter("seen", chart._seen_texture)
		_paint.set_shader_parameter("centre", chart.at_picture(chart.me))
		_picture.queue_redraw()
