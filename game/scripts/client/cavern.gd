class_name Cavern
extends Node3D
## What the serpent's cave looks and sounds like. The host says what happens (Vigil); this shows it: flames in the bowls, a head that lifts, eyes.

const FLAME := Color(1.0, 0.72, 0.30)
## Lighter and bluer than the model was photographed in: people have to find their way.
const AIR := {"ambient": "#9CC2DC", "ambient_energy": 1.0, "fog": "#3F8BA0", "fog_density": 0.55, "fog_end": 80.0}

enum Ear { ASLEEP, STIRRING, LISTENING, AWAKE }

var here := false  # the camera is down there
var din := 0.0
var ear := Ear.ASLEEP
var lit: Array[int] = []
var open := false
var root: Node3D
var _world: WorldBuilder.World
var _fx: Fx
var _sound: Sound
var _head: Node3D
var _rest := Basis.IDENTITY
var _lids: Node3D
var _bowls: Array[Dictionary] = []  # {node, lamp, on}
var _lamps: Array[OmniLight3D] = []
var _bell: Node3D
var _halos: Array[MeshInstance3D] = []
var _door := 0.0
var _lift := 0.0
var _clock := 0.0
var _breath := 0.0
var _taught := false


func setup(world: WorldBuilder.World, fx: Fx, sound: Sound) -> void:
	_world = world
	_fx = fx
	_sound = sound


func ready_to_enter() -> bool:
	return root != null


func reset(state: Dictionary, unlocked: bool) -> void:
	if root != null:
		root.queue_free()
		root = null
	_bowls.clear()
	_lamps.clear()
	_halos.clear()
	lit.clear()
	din = 0.0
	_door = 0.0
	_lift = 0.0
	ear = int(state.get("ear", 0)) as Ear
	open = state.get("open", false)
	if not unlocked:
		return
	unlock()
	for i: Variant in state.get("lit", []):
		_kindle(int(i), true)
	if open:
		_door = 1.0
		Grotto.set_door(root, 1.0)


## The seal has given way: the cave is made now, before anybody can walk into it.
func unlock() -> void:
	if root != null:
		return
	var seen := DisplayServer.get_name() != "headless"
	root = Grotto.build(self, seen)
	_head = root.find_child("Head", true, false)
	_rest = _head.basis
	_lids = root.find_child("Lids", true, false)
	for i in Grotto.BOWLS.size():
		_bowls.append({"node": null, "lamp": null, "on": 0.0})
	if not seen:
		return
	var data := Grotto.data()
	var stone := _paint({"depth": 0.45, "gain": 1.0, "bounce": 0.35})
	var crystal := _paint({"depth": 0.2, "gain": 1.35, "emission_strength": 1.5})
	for mesh: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		mesh.material_override = crystal if mesh.name in ["Crystals", "Fall"] else stone
		if mesh.name == "Daylight":
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		elif mesh.name == data.pool.node:
			var ice: ShaderMaterial = load(data.pool.material).duplicate()
			for key: String in data.pool.parameters:
				var v: Variant = data.pool.parameters[key]
				ice.set_shader_parameter(key, Color(v) if v is String else v)
			for pair: Array in [["sky_low", Color("#63C3CC")], ["sky_tint", Color("#2C7C94")], ["emerald", Color("#6CFBEA")], ["deep_water", Color("#127482")]]:
				ice.set_shader_parameter(pair[0], pair[1])
			mesh.material_override = ice
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for l: Dictionary in data.lights:
		_lamps.append(_lamp(Vector3(l.at[0], l.at[1], l.at[2]), Color(l.colour), l.reach * 1.15, l.energy * 1.7))
	_daylight(data.shaft)
	for i in _bowls.size():
		var at: Array = data.stands[i]
		_bowls[i].node = _flame(Vector3(at[0], at[1], at[2]))
		_bowls[i].lamp = _lamp(Vector3(at[0], at[1] + 0.9, at[2]), Color(1.0, 0.74, 0.16), 9.0, 0.0)
	_steam()
	_plinth()
	_bell = (load("res://assets/models/relics/listeners_bell.glb") as PackedScene).instantiate()
	WorldBuilder.paint(_bell, "listeners_bell")
	root.add_child(_bell)
	_bell.position = Grotto.HOLLOW + Vector3(0, 1.0, -0.35)
	_bell.scale = Vector3.ONE * 1.6
	_lamps.append(_lamp(Grotto.HOLLOW + Vector3(0, 1.9, 0.35), Color(1.0, 0.80, 0.35), 5.5, 0.8))


func _lamp(at: Vector3, colour: Color, reach: float, energy: float) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.position = at
	l.light_color = colour
	l.omni_range = reach
	l.omni_attenuation = 1.2
	l.light_specular = 0.0
	l.light_energy = energy
	root.add_child(l)
	return l


func _paint(with: Dictionary) -> ShaderMaterial:
	var m: ShaderMaterial = load("res://assets/materials/paint.tres").duplicate()
	for key: String in with:
		m.set_shader_parameter(key, with[key])
	return m


## Soft light that always faces the camera.
func _halo(parent: Node3D, at: Vector3, size: Vector2, colour: Color) -> MeshInstance3D:
	var halo := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = size
	halo.mesh = quad
	var glow := ShaderMaterial.new()
	glow.shader = load("res://assets/materials/glow.gdshader")
	glow.set_shader_parameter("colour", colour)
	halo.material_override = glow
	halo.position = at
	halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(halo)
	_halos.append(halo)
	return halo


## Cold breath where the frozen fall meets the ground, and the glare of the opening above it.
func _steam() -> void:
	for at: Array in [[-13.0, 1.4, -7.5, 9.0, 4.0], [-11.0, 1.0, -2.0, 8.0, 3.0], [-14.5, 2.4, -11.5, 8.0, 5.0], [-8.0, 0.8, -8.0, 9.0, 2.6]]:
		_halo(root, Vector3(at[0], at[1], at[2]), Vector2(at[3], at[4]), Color(0.62, 0.86, 0.92, 0.22))
	_halo(root, Vector3(-18.0, 12.6, -8.6), Vector2(15, 13), Color(1.0, 0.76, 0.48, 0.42))


## What the bell stands on.
func _plinth() -> void:
	var stone := MeshInstance3D.new()
	var block := CylinderMesh.new()
	block.top_radius = 0.30
	block.bottom_radius = 0.40
	block.height = 1.0
	block.radial_segments = 6
	block.rings = 1
	stone.mesh = block
	var colour := StandardMaterial3D.new()
	colour.albedo_color = Color("6f7284")
	colour.roughness = 1.0
	stone.material_override = colour
	stone.position = Grotto.HOLLOW + Vector3(0, 0.5, -0.35)
	root.add_child(stone)
	_halo(root, Grotto.HOLLOW + Vector3(0, 1.35, -0.6), Vector2(3.4, 3.4), Color(1.0, 0.78, 0.40, 0.5))


## The one opening in the roof lies on the line to the sun, so the beams of the valley fit it.
func _daylight(shaft: Dictionary) -> void:
	var beam := ShaderMaterial.new()
	beam.shader = load("res://assets/materials/shaft.gdshader")
	beam.set_shader_parameter("tint", Vector3(1.0, 0.80, 0.58))
	beam.set_shader_parameter("strength", 0.62)
	beam.set_shader_parameter("clear", Vector2(2.0, 14.0))
	var foot := Vector3(shaft.foot[0], shaft.foot[1], shaft.foot[2])
	var top := Vector3(shaft.top[0], shaft.top[1], shaft.top[2])
	for k: float in [-0.30, 0.04, 0.34]:
		var strip := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2.ONE
		strip.mesh = quad
		strip.material_override = beam
		strip.transform = Transform3D(Basis.from_scale(Vector3(shaft.width * (0.80 - absf(k) * 0.6), top.distance_to(foot), 1)), foot + Vector3(0, k * shaft.width, k * shaft.width * 0.4))
		strip.custom_aabb = AABB(Vector3(-9, -2, -90), Vector3(18, 5, 180))
		strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(strip)


## A few cut planes of fire and a soft light round them.
func _flame(at: Vector3) -> Node3D:
	var node := Node3D.new()
	node.position = at
	node.visible = false
	root.add_child(node)
	for part: Array in [[0.15, 0.52, Color(1.0, 0.50, 0.14)], [0.10, 0.36, Color(1.0, 0.78, 0.30)], [0.055, 0.22, Color(1.0, 0.96, 0.74)]]:
		var tongue := MeshInstance3D.new()
		var cone := CylinderMesh.new()
		cone.top_radius = 0.0
		cone.bottom_radius = part[0]
		cone.height = part[1]
		cone.radial_segments = 5
		cone.rings = 1
		tongue.mesh = cone
		var colour := StandardMaterial3D.new()
		colour.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		colour.albedo_color = part[2]
		colour.disable_fog = true
		colour.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		colour.albedo_color.a = 0.75
		colour.render_priority = node.get_child_count()
		tongue.material_override = colour
		tongue.position.y = part[1] * 0.5
		tongue.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(tongue)
	_halo(node, Vector3.UP * 0.3, Vector2.ONE * 2.6, Color(FLAME, 0.42))
	return node


func _kindle(i: int, at_once := false) -> void:
	if i in lit or i >= _bowls.size():
		return
	lit.append(i)
	if at_once:
		_bowls[i].on = 1.0
		return
	var at := bowl(i)
	_sound.play("staff", at, 0.0, 0.7)
	_sound.play("clue", at, -2.0, 0.8)
	_fx.puff(at + Vector3.UP * 0.4, 22, 2.2, 0.10, Color(1.0, 0.72, 0.30), 0.9, 0.2, 1.1)


func bowl(i: int) -> Vector3:
	return Grotto.point(Grotto.data().stands[i])


func kindled(i: int) -> void:
	_kindle(i)


func snuffed(i: int) -> void:
	lit.erase(i)
	if i < _bowls.size():
		_fx.puff(bowl(i) + Vector3.UP * 0.3, 18, 1.2, 0.3, Color(0.55, 0.60, 0.72), 1.0, 0.2, 1.8)
		_sound.play("veil", bowl(i), 0.0, 1.4)


func hollow() -> void:
	open = true
	din = 0.0
	_sound.play("seal", Grotto.AT + Grotto.HOLLOW, 9.0, 0.8)


## Returns what to tell the player, if anything.
func listen(now: int) -> String:
	ear = now as Ear
	if not here or open:
		return ""
	var mouth := Grotto.point(Grotto.data().serpent_curve.head)
	match ear:
		Ear.STIRRING:
			_sound.play("ice_creak", mouth, 10.0, 0.7)
			return "It is listening. Stand still" if not _taught else ""
		Ear.LISTENING:
			_taught = true
		Ear.AWAKE:
			_sound.play("breach", mouth, 14.0, 0.7)
			_sound.play("growl", mouth, 12.0, 0.45)
			return "It's awake"
	return ""


## The place the player could use from where they stand, or "".
func nearest(feet: Vector3) -> String:
	if root == null:
		return ""
	var best := ""
	var reach := 2.7
	var spots := Grotto.spots(_world)
	for key: String in spots:
		if key == "hollow" and (not open or _door < 1.0):
			continue
		var i := Grotto.BOWLS.find(key)
		if i >= 0 and (i in lit or open):
			continue
		var d := feet.distance_to(spots[key])
		if d < reach and WorldBuilder.can_reach(get_world_3d().direct_space_state, feet, spots[key], reach):
			reach = d
			best = key
	return best


func action_for(key: String) -> String:
	return "pass" if key.begins_with("way") else ("take" if key == "hollow" else "kindle")


func prompt_for(key: String) -> String:
	return {"way_down": "Go down into the dark", "way_up": "Climb back up", "hollow": "See what it was guarding"}.get(key, "Light the bowl")


func update(delta: float, eye: Vector3) -> void:
	here = root != null and Grotto.below(eye)
	if root == null:
		return
	root.visible = here
	if open and _door < 1.0:
		_door = minf(_door + delta / Grotto.OPENING, 1.0)
		Grotto.set_door(root, _door)
	if not here:
		return
	_clock += delta
	# Asleep it breathes; disturbed it lifts its head by as much as it has heard; awake it rears.
	var want := 0.06 + 0.05 * sin(_clock * 0.9) + clampf(din, 0.0, 1.0) * 0.45
	if ear == Ear.STIRRING or ear == Ear.LISTENING:
		want = maxf(want, 0.55 + din * 0.3)
	elif ear == Ear.AWAKE:
		want = 1.0
	if open:
		want = 0.04 + 0.04 * sin(_clock * 0.6)
	_lift = lerpf(_lift, want, 1.0 - exp(-(6.0 if ear == Ear.AWAKE else 1.8) * delta))
	var curve: Dictionary = Grotto.data().serpent_curve
	var axis := Vector3(curve.head_lift_axis[0], curve.head_lift_axis[1], curve.head_lift_axis[2]).normalized()
	_head.basis = Basis(axis, deg_to_rad(float(curve.head_lift_max)) * _lift) * _rest
	var watching := ear == Ear.LISTENING or ear == Ear.AWAKE
	if _lids != null:
		_lids.visible = not watching
	_breath -= delta
	if _breath <= 0.0:
		_breath = 5.2 if ear == Ear.ASLEEP else 9.0
		var mouth := Grotto.point(curve.head) + Vector3(-1.5, -0.7, 1.4)
		if ear == Ear.ASLEEP:
			_fx.puff(mouth, 14, 1.4, 0.55, Color(0.80, 0.93, 1.0, 0.4), 0.1, 0.4, 2.6)
			_sound.play("wind", mouth, -8.0, 0.6)
	for i in _bowls.size():
		var b := _bowls[i]
		if b.node == null:
			continue
		b.on = move_toward(b.on, 1.0 if i in lit else 0.0, delta * 2.2)
		b.node.visible = b.on > 0.01
		b.lamp.visible = b.on > 0.01
		var flicker := 1.0 + 0.09 * sin(_clock * 11.0 + i * 2.0) + 0.06 * sin(_clock * 23.0 + i)
		b.lamp.light_energy = 0.55 * b.on * flicker
		b.node.scale = Vector3(1.0, flicker * 1.05, 1.0) * maxf(b.on, 0.01)
		b.node.rotation.y = _clock * 0.7
	var camera := get_viewport().get_camera_3d()
	if camera != null:
		for halo in _halos:
			halo.global_basis = camera.global_basis
	if _bell != null:
		_bell.rotation.z = 0.04 * sin(_clock * 1.3)
