class_name Flames
extends Node3D
## The seven lanterns along the lodge's porch. They show how many flames the party has left; the rules are the host's.

const ALL := 7
const WARM := Color(1.0, 0.63, 0.26)
const IRON := Color(0.13, 0.12, 0.15)
## In the lodge's own measures: hung from the porch's front beam, clear of the way up the steps.
const RAIL := [Vector3(-4.35, 2.36, 6.16), Vector3(-3.35, 2.36, 6.16), Vector3(-2.35, 2.36, 6.16), Vector3(0.0, 2.62, 6.16), Vector3(2.35, 2.36, 6.16), Vector3(3.35, 2.36, 6.16), Vector3(4.35, 2.36, 6.16)]

var lit := ALL
var _fires: Array[MeshInstance3D] = []
var _halos: Array[MeshInstance3D] = []
var _up: Array[float] = []
var _light := OmniLight3D.new()
var _age := 0.0
var _fx: Fx
var _sound: Sound


func setup(world: WorldBuilder.World, fx: Fx, sound: Sound) -> void:
	_fx = fx
	_sound = sound
	var lodge: Node3D = world.root.get_node_or_null("lodge")
	if lodge == null:
		set_process(false)
		return
	transform = lodge.transform
	var frame := _frame()
	var tongue := _tongue()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * 1.5
	for i in ALL:
		var hung := MeshInstance3D.new()
		hung.mesh = frame
		hung.position = RAIL[i]
		hung.visibility_range_end = 90.0
		add_child(hung)
		var fire := MeshInstance3D.new()
		fire.mesh = tongue
		fire.position = RAIL[i] + Vector3.DOWN * 0.17
		fire.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(fire)
		_fires.append(fire)
		var halo := MeshInstance3D.new()
		halo.mesh = quad
		var glow := ShaderMaterial.new()
		glow.shader = load("res://assets/materials/glow.gdshader")
		glow.set_shader_parameter("colour", Color(WARM, 0.5))
		halo.material_override = glow
		halo.position = RAIL[i]
		halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(halo)
		_halos.append(halo)
		_up.append(1.0)
	_light.light_color = WARM
	_light.omni_range = 9.0
	_light.position = Vector3(0, 2.0, 6.9)
	add_child(_light)


## `now` flames burn. The last to be lit is the first to go out.
func show_lit(now: int, quietly := false) -> void:
	var was := lit
	lit = clampi(now, 0, ALL)
	if quietly:
		for i in _up.size():
			_up[i] = float(i < lit)
		return
	if _fires.is_empty():
		return
	for i in range(mini(was, lit), maxi(was, lit)):
		var at := to_global(RAIL[i])
		if lit < was:
			_fx.puff(at, 14, 0.5, 0.12, Color(0.62, 0.62, 0.70), 0.7, 1.6, 1.6)
			_sound.play("veil", at, 2.0, 0.8)
		else:
			_fx.puff(at, 16, 1.2, 0.05, Color(1.0, 0.75, 0.35), 0.4, 0.7, 1.0)
			_sound.play("seal", at, 0.0, 1.4)


func _process(delta: float) -> void:
	var eye := get_viewport().get_camera_3d()
	if eye == null or _fires.is_empty() or eye.global_position.distance_to(global_position) > 260.0:
		return
	_age += delta
	var sum := 0.0
	for i in ALL:
		_up[i] = move_toward(_up[i], float(i < lit), delta * 1.4)
		sum += _up[i]
		var lick := 0.5 + 0.5 * sin(_age * (6.0 + i * 0.7) + i * 2.1)
		_fires[i].visible = _up[i] > 0.01
		_halos[i].visible = _up[i] > 0.01
		_fires[i].scale = Vector3(_up[i], _up[i] * (0.82 + 0.3 * lick), _up[i])
		_fires[i].rotation.y = _age * 1.3 + i
		_halos[i].global_basis = eye.global_basis.scaled(Vector3.ONE * _up[i] * (0.92 + 0.12 * lick))
	_light.light_energy = sum / ALL * (1.0 + 0.06 * sin(_age * 9.0))


## An iron cage of six bars with a peaked cap, hung from a ring.
static func _frame() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cone := func(y0: float, r0: float, y1: float, r1: float) -> void:
		for i in 6:
			var a := i * TAU / 6.0
			var b := (i + 1) * TAU / 6.0
			var p := [Vector3(cos(a) * r0, y0, sin(a) * r0), Vector3(cos(b) * r0, y0, sin(b) * r0), Vector3(cos(b) * r1, y1, sin(b) * r1), Vector3(cos(a) * r1, y1, sin(a) * r1)]
			for k: int in [0, 2, 1, 0, 3, 2]:
				st.add_vertex(p[k])
	cone.call(0.20, 0.19, 0.36, 0.03)
	cone.call(0.17, 0.16, 0.20, 0.19)
	cone.call(0.36, 0.015, 0.56, 0.015)
	cone.call(-0.24, 0.10, -0.19, 0.16)
	cone.call(-0.19, 0.16, -0.17, 0.02)
	for i in 6:
		var foot := Vector3(cos(i * TAU / 6.0), 0, sin(i * TAU / 6.0)) * 0.145
		for side in 4:
			var u := Vector3(cos(side * PI / 2), 0, sin(side * PI / 2)) * 0.013
			var v := Vector3(cos((side + 1) * PI / 2), 0, sin((side + 1) * PI / 2)) * 0.013
			var q := [foot + u + Vector3.DOWN * 0.19, foot + v + Vector3.DOWN * 0.19, foot + v + Vector3.UP * 0.18, foot + u + Vector3.UP * 0.18]
			for k: int in [0, 2, 1, 0, 3, 2]:
				st.add_vertex(q[k])
	st.generate_normals()
	var iron := StandardMaterial3D.new()
	iron.albedo_color = IRON
	iron.roughness = 0.7
	iron.cull_mode = BaseMaterial3D.CULL_DISABLED
	st.set_material(iron)
	return st.commit()


## One faceted tongue of fire, hot at its foot.
static func _tongue() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rows := [[0.0, 0.035, Color(1.0, 0.90, 0.60)], [0.09, 0.085, Color(1.0, 0.74, 0.30)], [0.20, 0.055, Color(1.0, 0.52, 0.16)], [0.33, 0.0, Color(0.95, 0.34, 0.12)]]
	for r in 3:
		for i in 5:
			var a := i * TAU / 5.0 + r * 0.3
			var b := a + TAU / 5.0
			var low: Array = rows[r]
			var top: Array = rows[r + 1]
			var p := [[a, low], [b, low], [b + 0.3, top], [a + 0.3, top]]
			for k: int in [0, 2, 1, 0, 3, 2]:
				st.set_color(p[k][1][2])
				st.add_vertex(Vector3(cos(p[k][0]) * p[k][1][1], p[k][1][0], sin(p[k][0]) * p[k][1][1]))
	var hot := StandardMaterial3D.new()
	hot.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	hot.vertex_color_use_as_albedo = true
	hot.vertex_color_is_srgb = true
	hot.cull_mode = BaseMaterial3D.CULL_DISABLED
	st.set_material(hot)
	return st.commit()
