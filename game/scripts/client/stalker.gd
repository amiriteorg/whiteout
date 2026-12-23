class_name Stalker
extends Node3D
## What hunts the party, as it is seen: the figure far off, the lantern that isn't there, the ring of ice and the stones round it.
## The host decides all of it and tells each player only what they are meant to see.

const CALLS := ["Over here!", "Hey, come and look at this!", "I found something! Come here a second.", "Wait for me!"]
const PALE := Color(0.62, 0.95, 0.92)
const RIGHT := Color(1.0, 0.72, 0.36)

var fx: Fx
var sound: Sound
var me := -1
var near := 0.0  # 0..1, how much of it there is about: for the music
var held := -1  # who is inside the ring, or -1
var middle := Vector3.INF
var order: Array = []  # only ever filled for the one inside
var got := 0
var stones: Array = []
var lure := Vector3.INF
var cracked := 0.0
var double_of := ""  # whose voice and shape it uses, a friend's name
var steady := false  # less motion was asked for

var _figure: Gaunt
var _track := Track.new()
var _heard := -1000.0
var _shown := 0.0
var _coming := false
var _state := 0  # what the host says it is doing: Caller's and Blind's states
var _warned := 0  # how often this player has been told what to do about it
var _sniff := 0.0
var _after_me := true
var _quiet := 0.0  # until its joints may be heard again
var _light: Node3D
var _light_left := 0.0
var _double: Avatar
var _wring: Wring
var _double_yaw := 0.0
var _calls := 0.0
var _ring: Node3D
var _body: StaticBody3D
var _marks: Array[StandardMaterial3D] = []
var _right: Array[int] = []  # stones touched rightly so far; they burn amber
var _age := 0.0
var _clock := 0.0


func setup(effects: Fx, sounds: Sound) -> void:
	fx = effects
	sound = sounds


func reset(snare: Dictionary) -> void:
	_put_out()
	_end_ring()
	_heard = -1000.0
	_shown = 0.0
	if _figure != null:
		_figure.visible = false
	if not snare.is_empty():
		close(int(snare.id), snare.at, true)
		order = snare.get("order", [])


# --- the figure ---------------------------------------------------------------------------------------------------

func snapshot(tick: float, row: Array) -> void:
	if row.is_empty():
		return
	if tick - _heard > 30.0:
		_track = Track.new()
	_heard = tick
	_state = int(row[4])
	_coming = _state in [3, 6]
	_track.push(tick, Vector3(row[0], row[1], row[2]), row[3], [])


func _make_figure() -> void:
	_figure = Gaunt.create()
	add_child(_figure)
	_figure.ground = _ground
	_figure.cracked.connect(_on_cracked)


func _ground(at: Vector3) -> float:
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * 3.0, at + Vector3.DOWN * 5.0, Config.LAYER_WORLD))
	return NAN if hit.is_empty() else (hit.position as Vector3).y


func _on_cracked(at: Vector3, loud: float) -> void:
	if _quiet > 0.0 or _shown < 0.5:
		return
	_quiet = 0.07
	sound.play("joint", at, linear_to_db(loud) + (4.0 if _coming else 0.0), randf_range(0.72, 1.15))


func _step_figure(delta: float, tick: float, eye: Vector3) -> void:
	var there := tick - _heard < 24.0
	_shown = move_toward(_shown, 1.0 if there else 0.0, delta * (2.4 if there else 3.0))
	_quiet -= delta
	var close := 0.45
	if there and _state in [4, 5] and _figure != null:  # the nearer, the louder one's own heart
		close = remap(clampf(_figure.position.distance_to(eye), 4.0, 40.0), 4.0, 40.0, 0.95, 0.4)
	near = move_toward(near, 1.0 if there and _coming else (close if there or lure != Vector3.INF else 0.0), delta * 0.5)
	if _shown <= 0.0:
		if _figure != null:
			_figure.visible = false
		return
	if _figure == null:
		_make_figure()
	var now := _track.at(tick)
	if now.is_empty():
		return
	_figure.visible = true
	_figure.calm = steady
	var at: Vector3 = now[0]
	# Its face is on whoever it is after. From behind their own eyes that is the lens.
	# When it goes by its ears there is nobody it looks at, until it stops with its head right before yours.
	var blind := _state in [4, 5, 6]
	var before_me := _state == 5 and at.distance_to(eye) < 6.5
	_figure.prey = eye if before_me or _after_me and not blind else at + Vector3(sin(now[1]), 0.12, cos(now[1])) * 12.0
	var moving := _figure.position.distance_to(at) > 0.25
	if _state in [4, 5]:
		_figure.set_mood(Gaunt.Mood.CREEPS if _state == 4 else Gaunt.Mood.LISTENS)
		_sniff -= delta
		if _sniff <= 0.0 and _shown > 0.5:
			_sniff = randf_range(2.6, 4.2)
			sound.play("breath", at + Vector3.UP, 7.0 if _state == 5 else 2.0, randf_range(0.5, 0.62))
	else:
		_figure.set_mood(Gaunt.Mood.STANDS if not _coming else (Gaunt.Mood.RUNS if moving or _state == 6 else Gaunt.Mood.DROPS))
	_figure.drive(delta, at, now[1])
	_figure.skin().set_shader_parameter("strength", _shown)


## How much of it is in the air, and where it is.
func fear() -> float:
	if _double != null and _wring.turn > 0.0:
		return maxf(smoothstep(0.25, 1.0, near), 0.7 * _wring.turn)
	return maxf(smoothstep(0.25, 1.0, near), 0.45 if held == me and held >= 0 else 0.0)


func whereabouts() -> Vector3:
	return _figure.position if _figure != null and _figure.visible else (middle if held >= 0 else Vector3.INF)


func comes(at: Vector3, after: int) -> void:
	_after_me = after == me
	fx.puff(at + Vector3.UP * 0.4, 24, 2.4, 0.4, Color(0.80, 0.86, 0.96), 0.4, 0.8, 1.2)
	sound.play("joints", at, 9.0, 0.8)
	sound.play("gasp", at, 8.0, 0.75)


## The blind one is about. Returns whether to tell them how to get through it: the first few times, and only when it is near.
func stirs(at: Vector3, eye: Vector3) -> bool:
	sound.play("joints", at, 8.0, 0.7)
	if at.distance_to(eye) > 60.0 or _warned >= 3:
		return false
	_warned += 1
	return true


## It has heard somebody: its head comes round, and there is a moment left.
func hears(at: Vector3) -> void:
	sound.play("gasp", at, 10.0, 0.55)
	sound.play("joints", at, 9.0, 1.25)


func goes(at: Vector3, how: String) -> void:
	if how == "":
		return
	fx.puff(at + Vector3.UP * 1.6, 40, 4.5, 0.55, Color(0.10, 0.08, 0.16), 0.7, 0.9, 1.4)
	sound.play("howl" if how == "driven" else "rush", at, 6.0, 0.55)
	_heard = -1000.0
	_after_me = true


# --- the lantern that isn't there -----------------------------------------------------------------------------------

func call_from(at: Vector3, seconds: float) -> void:
	_put_out()
	lure = at
	_light_left = seconds
	_calls = 1.5
	_light = Node3D.new()
	add_child(_light)
	_light.position = at
	var lamp: Node3D = (load(Avatar.RIG % "lantern") as PackedScene).instantiate()
	for mesh: MeshInstance3D in lamp.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = load("res://assets/materials/character.tres")
	_light.add_child(lamp)
	lamp.position.y = 1.25
	var glow := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * 3.4
	glow.mesh = quad
	var paint := ShaderMaterial.new()
	paint.shader = load("res://assets/materials/glow.gdshader")
	paint.set_shader_parameter("colour", Color(1.0, 0.68, 0.30))
	paint.set_shader_parameter("strength", 0.0)
	glow.material_override = paint
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glow.position.y = 1.15
	glow.name = "Glow"
	_light.add_child(glow)
	var bulb := OmniLight3D.new()
	bulb.light_color = Color(1.0, 0.66, 0.32)
	bulb.omni_range = 9.0
	bulb.light_energy = 0.0
	bulb.position.y = 1.2
	bulb.name = "Bulb"
	_light.add_child(bulb)


## Somebody they know stands before the light with their back turned. The name over a friend's head is missing, and so is the face.
func pretend(model: String, friend: String, eye: Vector3) -> void:
	double_of = friend
	if model == "" or lure == Vector3.INF:
		return
	_double = Avatar.create(model, true)
	add_child(_double)
	var from := lure - eye
	_double_yaw = atan2(from.x, from.z)
	_double.position = _beside_light(eye)
	_wring = Wring.on(_double.skeleton)


func _beside_light(eye: Vector3) -> Vector3:
	var to := Vector3(eye.x - lure.x, 0, eye.z - lure.z).normalized()
	var at := lure + to * 1.1 + to.cross(Vector3.UP) * 0.45
	var floor_ := _ground(at)
	return at if is_nan(floor_) else Vector3(at.x, floor_, at.z)


## However one walks round it, there is only ever the back. Close to, the head comes round alone, and further than a head can.
func _step_double(delta: float, eye: Vector3) -> void:
	if _double == null:
		return
	var from := _double.position - eye
	var away := atan2(from.x, from.z)
	_double_yaw = rotate_toward(_double_yaw, away, delta * 1.6)
	_double.drive(delta, _double.likeness(Vector3.ZERO, _double_yaw))
	_double.footing.gaze = Vector3.INF
	var near_ := smoothstep(15.0, 7.0, Vector2(from.x, from.z).length())
	if near_ > 0.0 and _wring.turn < 0.02:
		_wring.jerk = 0.0
	var was := _wring.turn
	_wring.advance(delta, near_, steady)
	if int(was * 9.0) != int(_wring.turn * 9.0):
		sound.play("joint", _double.position + Vector3.UP * 1.6, -2.0, randf_range(0.8, 1.1))


## It was never there: what stood in its place comes apart like smoke.
func _undo_double() -> void:
	if _double == null:
		return
	fx.puff(_double.position + Vector3.UP * 1.0, 46, 2.2, 0.5, Color(0.07, 0.06, 0.12), 0.5, 1.0, 1.3)
	_double.queue_free()
	_double = null
	_wring = null


## A neck that turns past what a neck does. It goes in small catches, not in one movement.
class Wring:
	extends SkeletonModifier3D
	var neck := -1
	var head := -1
	var turn := 0.0  # 0 to 1, as far as `full`
	var full := PI * 0.97  # straight behind
	var jerk := 0.0

	static func on(skeleton: Skeleton3D) -> Wring:
		var it := Wring.new()
		it.neck = skeleton.find_bone("neck")
		it.head = skeleton.find_bone("head")
		skeleton.add_child(it)
		return it

	func advance(delta: float, to: float, calm: bool) -> void:
		jerk -= delta
		if jerk <= 0.0 or calm:
			jerk = 0.22
			turn = move_toward(turn, to, 0.6 * delta if calm else 0.11)

	func _process_modification() -> void:
		var skeleton := get_skeleton()
		if turn <= 0.0 or head < 0:
			return
		for part: Array in [[neck, 0.4], [head, 0.6]]:
			if part[0] < 0:
				continue
			var now := skeleton.get_bone_global_pose(part[0])
			now.basis = Basis(Vector3.UP, full * turn * part[1]) * now.basis
			skeleton.set_bone_global_pose(part[0], now)


func _put_out() -> void:
	_undo_double()
	if _light != null:
		_light.queue_free()
		_light = null
	lure = Vector3.INF


## Returns a line when the voice speaks, "" otherwise.
func _step_lure(delta: float, camera: Camera3D) -> String:
	if _light == null:
		return ""
	_light_left -= delta
	if _light_left <= 0.0:
		_put_out()
		return ""
	_step_double(delta, camera.global_position)
	var flicker := 0.85 + 0.10 * sin(_clock * 9.0) + 0.05 * sin(_clock * 23.0)
	var glow: MeshInstance3D = _light.get_node("Glow")
	glow.global_basis = camera.global_basis
	(glow.material_override as ShaderMaterial).set_shader_parameter("strength", 0.9 * flicker)
	(_light.get_node("Bulb") as OmniLight3D).light_energy = 0.8 * flicker
	_light.position.y = lure.y + 0.10 * sin(_clock * 1.1)
	_calls -= delta
	if _calls > 0.0:
		return ""
	_calls = 9.0
	sound.play("echo", lure, 6.0, 0.8)
	return CALLS[int(_clock) % CALLS.size()]


# --- the ring -------------------------------------------------------------------------------------------------------

func close(id: int, at: Array, at_once := false) -> void:
	var known := order  # the one inside is told the order just before everybody is told of the ring
	_end_ring()
	held = id
	middle = Vector3(at[0], at[1], at[2])
	stones = at[3]
	got = int(at[4])
	order = known
	cracked = 0.0
	_age = 9.0 if at_once else 0.0
	_body = Snare.body(middle)
	add_child(_body)
	_ring = Node3D.new()
	add_child(_ring)
	_ring.position = middle
	var ice := _pillars()
	ice.name = "Ice"
	_ring.add_child(ice)
	_marks.clear()
	for i in Snare.STONES:
		_ring.add_child(_stone(i))
	_right.clear()
	for i: Variant in at[5] if at.size() > 5 else []:
		_right.append(int(i))  # touched before this screen came back
	if not at_once:
		sound.play("bloom", middle, 8.0, 0.7)
		sound.play("breach", middle, 4.0, 0.8)
		fx.puff(middle + Vector3.UP, 40, 6.0, 0.4, Color(0.84, 0.95, 1.0), 0.8, 1.4, 1.2)


func sign(i: int, now: int, right: bool) -> void:
	got = now
	if right:
		_right.append(i)
	else:
		_right.clear()
	var at := Snare.stone_at(middle, i) + Vector3.UP * 1.2
	sound.play("bell" if right else "stone", at, 4.0, 0.9 + 0.2 * now if right else 0.6)
	if right:
		fx.ring(at, 1.6, Color(RIGHT, 0.9), 0.6)
	else:
		fx.puff(middle + Vector3.UP * 1.5, 24, 2.5, 0.3, Color(0.75, 0.92, 1.0), 0.3, 1.6, 1.0)


func cracks(share: float) -> void:
	cracked = share
	sound.play("ice_creak", middle, 8.0, 0.8)
	fx.puff(middle + Vector3.UP * 1.6, 16, 3.0, 0.2, Color(0.82, 0.94, 1.0), 0.4, 2.4, 0.9)


func open() -> void:
	if held < 0:
		return
	sound.play("shatter", middle, 8.0, 0.7)
	for i in 6:
		var a := i * TAU / 6.0
		fx.puff(middle + Vector3(sin(a) * Snare.INNER, 1.0 + 0.5 * i, cos(a) * Snare.INNER), 14, 4.0, 0.28, Color(0.82, 0.94, 1.0), 0.4, 0.7, 1.1)
	_end_ring()


func _end_ring() -> void:
	if _ring != null:
		_ring.queue_free()
		_ring = null
	if _body != null:
		_body.queue_free()
		_body = null
	held = -1
	middle = Vector3.INF
	order = []
	stones = []


## The stone within reach, or -1. Whoever is inside reaches none.
func nearest(feet: Vector3) -> int:
	if held < 0 or held == me:
		return -1
	for i in Snare.STONES:
		var to := Snare.stone_at(middle, i) - feet
		if Vector2(to.x, to.z).length() < Snare.STONE_REACH and absf(to.y) < 3.5:
			return i
	return -1


## Leaning fingers of ice with gaps one can look and call through.
func _pillars() -> MeshInstance3D:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	for i in Snare.PILLARS:
		var a := i * TAU / Snare.PILLARS
		_finger(tool, rng, Vector3(sin(a), 0, cos(a)) * (Snare.INNER + 0.35), a, rng.randf_range(0.40, 0.52), rng.randf_range(4.4, 6.4), -0.20)
		if i % 2 == 0:
			_finger(tool, rng, Vector3(sin(a + 0.2), 0, cos(a + 0.2)) * (Snare.INNER + 1.05), a, rng.randf_range(0.22, 0.34), rng.randf_range(1.2, 2.6), 0.28)
	var node := MeshInstance3D.new()
	node.mesh = tool.commit()
	node.material_override = load("res://assets/materials/paint.tres")
	return node


static func _finger(tool: SurfaceTool, rng: RandomNumberGenerator, at: Vector3, a: float, wide: float, tall: float, lean: float) -> void:
	const SIDES := 5
	var out := Vector3(sin(a), 0, cos(a))
	var rows: Array[PackedVector3Array] = []
	for row: Array in [[-0.6, 1.15], [0.35, 1.0], [0.72, 0.72], [1.0, 0.05]]:
		var ring := PackedVector3Array()
		var h: float = row[0] if row[0] < 0.0 else tall * row[0]
		for k in SIDES:
			var b := k * TAU / SIDES + a + rng.randf_range(-0.12, 0.12)
			ring.append(at + out * lean * maxf(h, 0.0) * 0.45 + Vector3(sin(b), 0, cos(b)) * wide * row[1] + Vector3.UP * h)
		rows.append(ring)
	for r in 3:
		for k in SIDES:
			var n := (k + 1) % SIDES
			# Deep teal below, near white at the tips, one plane at a time.
			var tone := Color(0.10, 0.42, 0.50).lerp(Color(0.72, 0.90, 0.95), clampf((r + rng.randf()) / 3.0, 0.0, 1.0))
			tone.a = 0.86
			for tri: Array in [[rows[r][k], rows[r + 1][k], rows[r][n]], [rows[r][n], rows[r + 1][k], rows[r + 1][n]]]:
				var normal: Vector3 = (tri[2] - tri[0]).cross(tri[1] - tri[0]).normalized()
				if normal.dot((tri[0] + tri[1] + tri[2]) / 3.0 - at - Vector3.UP * (rows[r][0].y + rows[r + 1][0].y) * 0.5) < 0.0:
					normal = -normal
					tri = [tri[0], tri[2], tri[1]]
				for v: Vector3 in tri:
					tool.set_color(tone)
					tool.set_normal(normal)
					tool.add_vertex(v)


func _stone(i: int) -> Node3D:
	var node := Node3D.new()
	var at := Snare.stone_at(Vector3.ZERO, i)
	node.position = at
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(middle + at + Vector3.UP * 4.0, middle + at + Vector3.DOWN * 5.0, Config.LAYER_WORLD))
	if not hit.is_empty():
		node.position.y = hit.position.y - middle.y
	node.rotation.y = atan2(at.x, at.z)
	node.rotation.z = 0.06 * sin(i * 2.7)
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	# A slab with cut corners and a cap of snow.
	var side := PackedVector2Array([Vector2(-0.52, -0.5), Vector2(-0.56, 1.25), Vector2(-0.30, 1.86), Vector2(0.18, 1.98), Vector2(0.50, 1.50), Vector2(0.55, -0.5)])
	_slab(tool, side, 0.20, Color(0.115, 0.125, 0.19))
	_slab(tool, PackedVector2Array([Vector2(-0.42, 1.62), Vector2(-0.33, 1.96), Vector2(0.18, 2.11), Vector2(0.44, 1.74), Vector2(0.18, 1.94), Vector2(-0.28, 1.82)]), 0.24, Color(0.80, 0.82, 0.92))
	var slab := MeshInstance3D.new()
	slab.mesh = tool.commit()
	slab.material_override = load("res://assets/materials/paint.tres")
	node.add_child(slab)
	var mark := StandardMaterial3D.new()
	mark.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mark.cull_mode = BaseMaterial3D.CULL_DISABLED
	mark.albedo_color = PALE
	_marks.append(mark)
	var strokes := MeshInstance3D.new()
	strokes.mesh = _strokes(Snare.SIGNS[int(stones[i])], 0.34, 0.075)
	strokes.material_override = mark
	strokes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	strokes.position = Vector3(0, 1.02, 0.215)
	node.add_child(strokes)
	var back := strokes.duplicate()
	back.position.z = -0.215
	back.rotation.y = PI
	node.add_child(back)
	return node


static func _slab(tool: SurfaceTool, line: PackedVector2Array, thick: float, tone: Color) -> void:
	tone = Color(tone, 1.0)
	var faces := Geometry2D.triangulate_polygon(line)
	for z: float in [thick, -thick]:
		for k in faces.size() / 3:
			var tri := [line[faces[k * 3]], line[faces[k * 3 + 1]], line[faces[k * 3 + 2]]]
			var turn: bool = (tri[1] - tri[0]).cross(tri[2] - tri[0]) > 0.0
			if turn == (z > 0.0):
				tri.reverse()
			for p: Vector2 in tri:
				tool.set_color(tone)
				tool.set_normal(Vector3(0, 0, signf(z)))
				tool.add_vertex(Vector3(p.x, p.y, z))
	var wise := Geometry2D.is_polygon_clockwise(line)
	for k in line.size():
		var a := line[k]
		var b := line[(k + 1) % line.size()]
		var n := (b - a).orthogonal().normalized() * (1.0 if wise else -1.0)
		var quad := [Vector3(a.x, a.y, thick), Vector3(b.x, b.y, thick), Vector3(b.x, b.y, -thick), Vector3(a.x, a.y, -thick)]
		for tri: Array in [[0, 1, 2], [0, 2, 3]]:
			var p := [quad[tri[0]], quad[tri[1]], quad[tri[2]]]
			var normal := Vector3(n.x, n.y, 0)
			if (p[2] - p[0]).cross(p[1] - p[0]).dot(normal) < 0.0:
				p.reverse()
			for v: Vector3 in p:
				tool.set_color(tone)
				tool.set_normal(normal)
				tool.add_vertex(v)


## A sign as flat strokes, in the plane that looks along +Z.
static func _strokes(lines: Array, size: float, wide: float) -> Mesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for line: Array in lines:
		for k in line.size() / 2 - 1:
			var a := Vector2(line[k * 2], -line[k * 2 + 1]) * size
			var b := Vector2(line[k * 2 + 2], -line[k * 2 + 3]) * size
			var on := (b - a).normalized() * wide * 0.5
			var off := on.orthogonal()
			var q := [a - on + off, b + on + off, b + on - off, a - on - off]
			for i: int in [0, 1, 2, 0, 2, 3]:
				tool.set_normal(Vector3.BACK)
				tool.add_vertex(Vector3(q[i].x, q[i].y, 0))
	return tool.commit()


## Returns what the false voice says this frame, or "".
func update(delta: float, tick: float, camera: Camera3D) -> String:
	_clock += delta
	_step_figure(delta, tick, camera.global_position)
	if _ring != null:
		_age += delta
		var ice: Node3D = _ring.get_node("Ice")
		ice.scale = Vector3(1, clampf(_age / 0.45, 0.02, 1.0), 1)
		ice.position = Vector3(sin(_clock * 60.0), 0, cos(_clock * 47.0)) * 0.012 * cracked
		var beat := 0.75 + 0.25 * sin(_clock * 2.2)
		for i in _marks.size():
			_marks[i].albedo_color = RIGHT if i in _right else PALE.darkened(1.0 - beat)
	return _step_lure(delta, camera)
