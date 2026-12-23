class_name Opening
extends Control
## Four views on the way in. The ordinary shoulder camera keeps following underneath the last one.

signal finished

const SHOT := 8.0
const LENGTH := 4 * SHOT
const FIRE := Color(1.0, 0.21, 0.06)

var inset := Vector4.ZERO
var touch := false
var chapters: Array[Dictionary] = []
var elapsed := 0.0
var _typing := false
var _story := {}
var _shot := -1
var _flare: MeshInstance3D
var _spark := 0.0
var _lamp: MeshInstance3D
var _crossing := -1.0
var _pane: MeshInstance3D
var _cord: Array[MeshInstance3D] = []
const PANES := [Vector3(5.85, 1.9, -1.5), Vector3(5.85, 1.9, 1.5), Vector3(4.275, 1.85, 3.45),
		Vector3(2.35, 1.85, 3.45), Vector3(-5.85, 1.9, 1.5), Vector3(-5.85, 1.9, -1.5)]


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	hide()


func begin(message: Dictionary, typing := false) -> void:
	cancel()
	_typing = typing
	_story = message
	elapsed = 0.0
	_shot = -1
	_spark = 0.0
	show()


func cancel() -> void:
	hide()
	_story = {}
	if _flare != null:
		_flare.queue_free()
		_flare = null
	_crossing = -1.0
	_cord.clear()
	if _pane != null:
		_pane.queue_free()
		_pane = null
	if _lamp != null:
		_lamp.queue_free()
		_lamp = null


func _input(event: InputEvent) -> void:
	if visible and (event is InputEventScreenTouch or event is InputEventMouseButton or event is InputEventKey or event is InputEventJoypadButton) and event.is_pressed() and not event.is_echo():
		get_viewport().set_input_as_handled()
		# A last word or Return can still be on its way from the lobby chat.
		if _typing and elapsed < 0.75 and event is InputEventKey and event.keycode != KEY_ESCAPE:
			return
		cancel()
		finished.emit()


func frame(delta: float, game: Node) -> void:
	elapsed += delta
	if elapsed >= LENGTH or game._server_tick >= _story.until - Config.TICK_RATE:
		cancel()
		finished.emit()
		return
	var rig: CameraRig = game.rig
	var ice := Rite.middle(game.world)
	var time := fmod(elapsed, SHOT)
	var drift := 0.0 if rig.steady else time - 4.0
	var next := int(elapsed / SHOT)
	if next != _shot:
		_shot = next
		game.screens.overheard(_story.name, _story.lines[next].text)
		if _shot == 0:
			game.sky.change("dusk", true)
		elif _shot == 1 and _flare != null:
			_flare.hide()
		elif _shot == 2:
			game.sound.ui("ice_creak", -4.0, 0.8)
		elif _shot == 3:
			if _lamp != null:
				_lamp.hide()
			game.sound.ui("bell", -10.0, 0.85)
	match _story.lines[next].get("view", _shot):
		"crossing":
			var bridge: Vector3 = game.world.landmarks.bridge
			rig.orbit(delta, bridge + Vector3.UP, bridge + Vector3(24, 6, 19), drift * 1.6)
		"windows":
			var hamlet: Vector3 = game.world.landmarks.hamlet
			rig.orbit(delta, hamlet + Vector3(0, 3, 0), hamlet + Vector3(-38, 6, -17), drift * 1.5)
		"line":
			var window: Vector3 = game.flames.to_global(Vector3(0, 1.7, -3.8))
			rig.orbit(delta, window, window + Vector3(-8, 0.6, 2), drift * 0.5)
			_red_lamp(game, window + Vector3.BACK * (time - 4.0))
		0:
			rig.orbit(delta, ice + Vector3(30, 12, -9), ice + Vector3(-7, 9, 49), drift * 2.0)
			_signal_flare(time, ice, rig, game.fx, game.sound)
		1:
			var cabin: Vector3 = game.world.landmarks.cabin
			rig.orbit(delta, cabin + Vector3(0, 2, 0), cabin + Vector3(-17, 3, 7), drift)
		2:
			rig.orbit(delta, ice + Vector3.UP * 4.0, ice + Vector3(13, 1.7, -7), drift * 0.6)
		3:
			var shoulder := rig.camera.global_transform
			var fov := rig.camera.fov
			var porch: Vector3 = game.flames.to_global(Flames.RAIL[3])
			rig.orbit(delta, porch, porch + Vector3(10, 0, 2), drift * 0.5)
			var blend := float(time >= 7.0) if rig.steady else smoothstep(2.6, 7.8, time)
			rig.camera.global_transform = rig.camera.global_transform.interpolate_with(shoulder, blend)
			rig.camera.fov = lerpf(rig.camera.fov, fov, blend)
	queue_redraw()


## A level light passing the back windows. Its movement is part of the evidence.
func _red_lamp(game: Node, at: Vector3) -> void:
	if _lamp == null:
		_lamp = MeshInstance3D.new()
		_lamp.mesh = Flames._frame()
		game.fx.add_child(_lamp)
		var glow := MeshInstance3D.new()
		glow.mesh = game.fx._quad
		glow.material_override = game.fx._glow(Color(1.0, 0.035, 0.02), 0, 5.0)
		glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_lamp.add_child(glow)
		var spill := OmniLight3D.new()
		spill.light_color = Color(1.0, 0.04, 0.02)
		spill.omni_range = 2.4
		spill.light_energy = 3.5
		_lamp.add_child(spill)
	_lamp.global_position = at
	_lamp.get_child(0).global_basis = game.rig.camera.global_basis.scaled(Vector3.ONE * 1.4)


## The same light at walking height along the other three walls. No change of camera.
func windows(game: Node) -> void:
	if not visible and game.player.view_position.distance_to(game.flames.global_position) < 35.0:
		_crossing = 0.0


func step_windows(delta: float, game: Node) -> void:
	if _crossing < 0:
		return
	if _crossing == 0:
		if not game.hud.visible:
			return  # let the reader put the page down
		_pane = MeshInstance3D.new()
		_pane.mesh = game.fx._quad
		_pane.material_override = game.fx._glow(Color(1.0, 0.015, 0.01), 0, 2.8)
		_pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		game.flames.add_child(_pane)
		game.sound.play("ice_creak", game.flames.to_global(PANES[0]), 3.0, 0.7)
	var before := _crossing
	_crossing += delta
	if _crossing >= 7.2:
		cancel()
		return
	var travel := _crossing * 26.0 / 7.2
	var local := _along_wall(travel)
	_red_lamp(game, game.flames.to_global(local))
	if _cord.is_empty():
		for i in 6:
			var link := MeshInstance3D.new()
			link.mesh = game.fx._quad
			link.material_override = _lamp.mesh.surface_get_material(0)
			_lamp.add_child(link)
			_cord.append(link)
	var knot := _lamp.global_position + Vector3.UP * 0.55
	for i in _cord.size():
		var length := (i + 1) * 0.28
		var loose: Vector3 = game.flames.to_global(_along_wall(travel - length) + Vector3.UP * (0.55 - length * length * 0.55))
		game.fx._ribbon(_cord[i], knot, loose, 0.035)
		knot = loose
	var nearest := 0
	for i in PANES.size():
		if local.distance_squared_to(PANES[i]) < local.distance_squared_to(PANES[nearest]):
			nearest = i
	_pane.position = PANES[nearest]
	_pane.rotation.y = 0 if _pane.position.z > 3 else PI / 2
	var light := 1.0 - smoothstep(0.35, 1.35, local.distance_to(_pane.position))
	_pane.visible = light > 0.0
	_pane.scale = Vector3(2.45, 2.7, 1.0) * maxf(0.01, light)
	for i in 3:
		var knock := 2.45 + i * 0.13
		if before < knock and _crossing >= knock:
			game.sound.play("hit_stone", game.flames.to_global(Vector3(3.6, 1.18, 3.92)), 2.0 - i, 1.9 - i * 0.18)


func _along_wall(travel: float) -> Vector3:
	return Vector3(clampf(13.0 - travel, -6.1, 6.1), 1.9, minf(3.8, 9.9 - absf(13.0 - travel)))


func _signal_flare(time: float, ice: Vector3, rig: CameraRig, fx: Fx, sound: Sound) -> void:
	var age := time - 1.6
	if age < 0:
		return
	if _flare == null:
		sound.ui("shot_burst", -9.0, 0.65)
		_flare = MeshInstance3D.new()
		_flare.mesh = fx._quad
		_flare.material_override = fx._glow(FIRE, 0, 1.7)
		_flare.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		fx.add_child(_flare)
		var core := MeshInstance3D.new()
		core.mesh = fx._quad
		core.material_override = fx._glow(Color(1.0, 0.72, 0.62), 0, 1.6)
		core.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		core.scale = Vector3.ONE * 0.22
		_flare.add_child(core)
		var glare := OmniLight3D.new()  # the whole shore goes red under it
		glare.light_color = FIRE
		glare.omni_range = 75.0
		glare.omni_attenuation = 0.7
		glare.light_energy = 2.6
		glare.light_specular = 0.0
		_flare.add_child(glare)
	_flare.position = ice + Vector3(59 - 4 * age, 2 + age * (13 - 1.55 * age), -16 + age)
	_flare.global_basis = rig.camera.global_basis.scaled(Vector3.ONE * (11.0 + 0.8 * sin(age * 19.0)))
	if age >= _spark:
		_spark = age + 0.09
		fx.puff(_flare.position, 6, 1.5, 0.42, FIRE, 0.0, 0.2, 1.1)


func _draw() -> void:
	if _shot < 0 or _story.is_empty():
		return
	var time := fmod(elapsed, SHOT)
	var shade := 1.0 - smoothstep(0.0, 0.6, minf(time, SHOT - time) if _shot < 3 else time)
	if _shot == 3 and Prefs.on("steady"):
		shade = maxf(shade, 1.0 - smoothstep(0.0, 0.65, absf(time - 7.0)))
	draw_rect(Rect2(Vector2.ZERO, size), Color(Look.INK, shade))
	var by: String = _story.name + ":  " if Prefs.on("speakers") else ""
	var alpha := smoothstep(0.3, 1.0, time) * (1.0 - smoothstep(6.5, 7.5, time))
	Hud.subtitle(self, Vector2(size.x * 0.5, size.y - 72 - inset.w), by, _story.lines[_shot].text, roundi(22 * Prefs.num("subtitles")), minf(850, size.x - 100 - inset.x - inset.z), alpha)
	Hud.subtitle(self, Vector2(size.x * 0.5, size.y - 18 - inset.w), "", tr("Tap to skip" if touch else "Press any key to skip"), 15, size.x - 80, 0.78 * (1.0 - shade))


## A page or a conversation may still cover the valley when the news arrives.
func tell_chapter(game: Node) -> void:
	if chapters.is_empty():
		return
	var hud: Hud = game.hud
	if not hud.visible or not hud.signs.is_empty() or hud._caption_left > 0.0 or hud.downed_for >= 0.0:
		return
	var page: Dictionary = chapters.pop_front()
	hud.arrive(page.title)
	hud.caption(page.text, 6.0)
	game.screens.overheard(page.title, page.text)
	var at: Vector3 = game.player.view_position
	match page.id:
		"station_records":
			game.sound.ui("wake", -4.0, 0.8)
			game.fx.beacon(game.world.landmarks.relay, Flames.WARM, null, 5.0)
			game.fx.ring(at, 11.0, Flames.WARM, 1.8)
		"accuse":
			game.sound.ui("echo", -5.0, 0.7)
			game.fx.ring(at, 8.0, Ritual.COLD, 2.5)
		"pass":
			game.sound.ui("ice_creak", -3.0, 0.65)
			game.fx.puff(at + Vector3.UP, 32, 1.5, 0.12, Ritual.COLD, 0.5, 1.7, 2.5)
