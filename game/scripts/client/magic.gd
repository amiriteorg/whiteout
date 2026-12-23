class_name Magic
extends Node3D
## What the old powers look like: ice walls, veils, threads, memories, moths and rising air. The host decides all of it.

const RIBBON := "res://assets/materials/ribbon.gdshader"
const MODEL := "res://assets/models/%s.glb"
const HEEL := 0.85  # metres a dog walks beside and behind its master, in a memory
const MOTHS := 46

var world: WorldBuilder.World
var fx: Fx
var sound: Sound
var blooms := {}  # id -> {node, body, age}
var _veils: Array[Dictionary] = []
var _threads := {}  # player id -> {node, seal}
var _ghosts: Array[Dictionary] = []
var _moths := {}  # landmark -> [material, node]
var _air: Array[MultiMeshInstance3D] = []  # one per updraft, then one per manta
var _opening := {}  # seal -> true while its doors turn
var _strip: PlaneMesh
var _streaks: MultiMesh
var _lit_trail := ""
var _air_shown := 0.38
var _fixed := 0  # columns that stay put
var _offered := {}  # last tick each opportunity was available
var _cloaks: Array[Node3D] = []
var _skims := {}  # player id -> last pair of plumes
var _spray_sound := 0.0


func setup(built: WorldBuilder.World, effects: Fx, sounds: Sound) -> void:
	world = built
	fx = effects
	sound = sounds
	_strip = PlaneMesh.new()
	_strip.size = Vector2.ONE
	_strip.subdivide_depth = 28
	_streaks = MultiMesh.new()
	_streaks.transform_format = MultiMesh.TRANSFORM_3D
	_streaks.use_custom_data = true
	var stroke := PlaneMesh.new()
	stroke.size = Vector2.ONE
	stroke.subdivide_depth = 12
	_streaks.mesh = stroke
	_streaks.instance_count = 26
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	for i in _streaks.instance_count:
		_streaks.set_instance_transform(i, Transform3D.IDENTITY)
		_streaks.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
	rebuild_air()
	for key: String in world.moth_trails:
		_build_moths(key, WorldBuilder.points(world.moth_trails[key]), rng)


func reset() -> void:
	_offered.clear()
	_skims.clear()
	_spray_sound = 0.0
	for column in _cloaks:
		column.queue_free()
	_cloaks.clear()
	for id: int in blooms.keys():
		_drop_bloom(id, false)
	for v in _veils:
		v.node.queue_free()
		v.storm.queue_free()
	_veils.clear()
	for id: int in _threads.keys():
		thread(id, "")
	for g in _ghosts:
		g.node.queue_free()
	_ghosts.clear()
	_opening.clear()
	for key: String in world.seals:
		WorldBuilder.set_seal(world, key, 0.0)


# --- Ice Bloom ----------------------------------------------------------------------------------------------------

func bloom(id: int, at: Vector3, yaw: float, fresh: bool) -> void:
	if blooms.has(id):
		return
	var node := Node3D.new()
	if ResourceLoader.exists(MODEL % "bloom"):
		var model: Node3D = (load(MODEL % "bloom") as PackedScene).instantiate()
		WorldBuilder.paint(model, "bloom")
		node.add_child(model)
	add_child(node)
	node.position = at
	node.rotation.y = yaw
	var body := WorldBuilder.bloom_body(at, yaw)
	add_child(body)
	blooms[id] = {"node": node, "body": body, "age": 0.0 if fresh else 9.0}
	if fresh:
		sound.play("bloom", at, 4.0)
		for side: float in [-1.6, 0.0, 1.6]:
			fx.puff(at + Vector3(cos(yaw), 0, -sin(yaw)) * side, 16, 5.0, 0.28, Color(0.84, 0.95, 1.0), 0.75, 0.5, 0.9)


func bloom_end(id: int) -> void:
	_drop_bloom(id, true)


func _drop_bloom(id: int, loud: bool) -> void:
	if not blooms.has(id):
		return
	var b: Dictionary = blooms[id]
	if loud:
		sound.play("shatter", b.node.position, 2.0, 0.8)
		for k in 3:
			fx.puff(b.node.position + Vector3(cos(b.node.rotation.y), 0.6 * k, -sin(b.node.rotation.y)) * (k - 1.0) * 1.5 + Vector3.UP, 16, 3.5, 0.22, Color(0.82, 0.94, 1.0), 0.3, 0.7, 1.0)
	b.node.queue_free()
	b.body.queue_free()
	blooms.erase(id)


## Two fans splay out from under the wing tips. Space pairs by distance, independent of frame rate.
func skim(id: int, at: Vector3, velocity: Vector3, clearance: int, night: float) -> void:
	if clearance == 0:
		_skims.erase(id)
		return
	if _skims.has(id):
		if at.distance_squared_to(_skims[id]) < 2.2 * 2.2:
			return
	elif _spray_sound <= 0.0:
		sound.play("slide", at, -3.0, 1.35)
		_spray_sound = 0.75
	_skims[id] = at
	var forward := Vector3(velocity.x, 0, velocity.z).normalized()
	var surface := at - Vector3.UP * ((clearance - 1) * PlayerMotor.SKIM_STEP)
	var weight := lerpf(1.0, 2.1, smoothstep(16.0, 30.0, velocity.length()))
	for side: float in [-1.0, 1.0]:
		var out := forward.cross(Vector3.UP) * side
		fx.spray(surface + out * 0.85, out * 1.7 - forward * 0.65, weight, night)


# --- White Veil ---------------------------------------------------------------------------------------------------

## One line on approach. Crossing the edge of a wake repeatedly shouldn't keep calling for attention.
func team_hint(key: String, tick: int) -> String:
	if key.is_empty():
		return ""
	var last: int = _offered.get(key, -10000)
	_offered[key] = tick
	if tick - last < 20 * Config.TICK_RATE:
		return ""
	match key:
		"brace": return tr("Stand still and hold Slide to boost a friend")
		"jump": return tr("Jump now for a boost")
		"follow": return tr("Fly close behind a friend to keep your speed")
		"wake": return tr("Stay in the slipstream to keep your speed")
		"lead": return tr("Dash to speed up friends behind you")
		"veil": return tr("Cast White Veil here to stay hidden as you leave")
		"air": return tr("Cast Updraft here to stay hidden as you leave")
	return ""


func snowcloak(at: Vector3, radius: float, height: float, seconds: float) -> void:
	var column := _wind(at, radius, height)
	_cloaks.append(column)
	var material := column.material_override as ShaderMaterial
	material.set_shader_parameter("tint", Color(0.65, 0.96, 1.0))
	material.set_shader_parameter("under", Color(0.62, 0.48, 0.95))
	material.set_shader_parameter("spin", -1.4)
	material.set_shader_parameter("width", 0.9)
	fx.ring(at, radius, Color(Look.GLACIER, 0.9), 0.7)
	var tween := column.create_tween()
	var fade := minf(0.6, seconds)
	tween.tween_interval(seconds - fade)
	tween.tween_method(func(t: float) -> void: material.set_shader_parameter("strength", t), 1.0, 0.0, fade)
	tween.tween_callback(func() -> void:
		_cloaks.erase(column)
		column.queue_free())


func veil(at: Vector3, seconds: float) -> void:
	var node := MeshInstance3D.new()
	var dome := SphereMesh.new()
	dome.radius = 1.0
	dome.height = 2.0
	dome.radial_segments = 32
	dome.rings = 16
	node.mesh = dome
	var material := ShaderMaterial.new()
	material.shader = load("res://assets/materials/veil.gdshader")
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
	node.position = at + Vector3.DOWN * 0.3
	# Snow tearing round it.
	var storm := _wind(at + Vector3.DOWN * 0.5, 6.4, 5.0)
	for pair: Array in [["speed", 1.2], ["spin", 2.6], ["stroke", 1.5], ["climb", 0.9], ["width", 0.55], ["near_fade", 1.5]]:
		(storm.material_override as ShaderMaterial).set_shader_parameter(pair[0], pair[1])
	_veils.append({"storm": storm, "node": node, "material": material, "age": 0.0, "life": seconds})
	sound.play("veil", at, 5.0)
	fx.puff(at + Vector3.UP * 0.6, 40, 8.0, 0.7, Color(0.97, 0.96, 1.0), 0.35, 1.0, 1.4)
	fx.ring(at, 6.0, Color(Look.GLACIER, 0.9), 0.7)


# --- Aurora Thread ------------------------------------------------------------------------------------------------

func ribbon(width: float, near: Color, far: Color) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = _strip
	var material := ShaderMaterial.new()
	material.shader = load(RIBBON)
	material.set_shader_parameter("width", width)
	material.set_shader_parameter("near_colour", near)
	material.set_shader_parameter("far_colour", far)
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = AABB(Vector3.ONE * -4000, Vector3.ONE * 8000)
	add_child(node)
	return node


## A brief ripple of light travels down the wake. It never occupies a seal thread.
func tailwind(lead: Node3D, follower: Node3D) -> void:
	var gust := ribbon(0.42, Look.AMBER, Look.GLACIER)
	var front: WeakRef = weakref(lead)
	var back: WeakRef = weakref(follower)
	var material := gust.material_override as ShaderMaterial
	var sweep := gust.create_tween()
	sweep.tween_method(func(t: float) -> void:
		var source: Node3D = front.get_ref()
		var target: Node3D = back.get_ref()
		if source == null or target == null or source.position.distance_to(target.position) > 24.0:
			gust.queue_free()
			return
		var a := source.position + Vector3.UP * 1.6
		var b := target.position + Vector3.UP * 1.6
		material.set_shader_parameter("from_point", a.lerp(b, smoothstep(0.3, 1, t)))
		material.set_shader_parameter("to_point", a.lerp(b, smoothstep(0, 0.7, t)))
		material.set_shader_parameter("strength", sin(t * PI)), 0.0, 1.0, PlayerMotor.TAILWIND_TICKS * Config.DT)
	sweep.tween_callback(gust.queue_free)


func thread(player: int, seal: String) -> void:
	if _threads.has(player):
		for r: MeshInstance3D in _threads[player].nodes:
			r.queue_free()
		_threads.erase(player)
	if seal == "" or not world.seals.has(seal):
		return
	_threads[player] = {"seal": seal, "age": 0.0, "nodes": [ribbon(0.34, Color(0.30, 0.95, 0.80), Color(0.52, 0.45, 1.0)), ribbon(0.2, Color(0.42, 0.80, 1.0), Color(0.85, 0.55, 0.98))]}
	sound.play("thread", world.seals[seal].pos, 4.0)


func threading(player: int) -> String:
	return _threads[player].seal if _threads.has(player) else ""


func open_seal(key: String, at_once := false) -> void:
	if not world.seals.has(key):
		return
	if at_once:
		WorldBuilder.set_seal(world, key, 1.0)
		return
	_opening[key] = true
	var at: Vector3 = world.seals[key].pos
	sound.play("seal", at, 9.0)
	fx.ring(at, 12.0, Color(0.45, 0.95, 0.88, 0.9), 1.6)
	fx.puff(at + Vector3.UP * 2.0, 40, 3.0, 0.6, Color(0.95, 0.95, 1.0), 0.4, 1.6, 1.8)


# --- Echo Sight ---------------------------------------------------------------------------------------------------

## Lets what happened here walk past once. Every person is the same figure: this shows deeds, not identities.
func echo(key: String, actors: Array) -> void:
	if not world.memories.has(key):
		return
	var line := WorldBuilder.points(world.memories[key])
	for a: Dictionary in actors:
		var who := "sentinel" if a.look == "still" else "aksel"
		var node: Node3D
		var material := ShaderMaterial.new()
		material.shader = load("res://assets/materials/ghost.gdshader")
		material.set_shader_parameter("strength", 0.0)
		if a.look == "dog":
			node = (load(Creatures.WILDLIFE % "wolf") as PackedScene).instantiate()
			node.scale = Vector3.ONE * 0.8
			var anim: AnimationPlayer = node.find_children("*", "AnimationPlayer", true, false)[0]
			anim.get_animation("walk").loop_mode = Animation.LOOP_LINEAR
			anim.play("walk")
			Limp.on(node, anim)
			for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
				mesh.material_override = material
				mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		else:
			node = Avatar.create(who, false)
			(node as Avatar).wear(material, false)
		add_child(node)
		node.position = _walked(line, a.from, a)
		_ghosts.append({"node": node, "material": material, "line": line, "a": a, "age": -0.6, "at": float(a.from), "turned": 0.0, "end": -1.0})
	if not line.is_empty():
		sound.play("echo", line[0], 6.0)


## Keeps one forepaw off the ground and drops the head each time the other one takes the weight.
class Limp:
	extends SkeletonModifier3D
	const LEG := [["front_upper_l", 0.2], ["front_lower_l", -1.15], ["front_cannon_l", 1.25], ["front_foot_l", 0.6]]  # how far each part is turned about the body's side, radians
	var walk: AnimationPlayer

	static func on(node: Node3D, anim: AnimationPlayer) -> void:
		var it := Limp.new()
		it.walk = anim
		(node.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D).add_child(it)

	func _process_modification() -> void:
		var skeleton := get_skeleton()
		var phase := TAU * walk.current_animation_position / maxf(walk.current_animation_length, 0.01)
		_turn(skeleton, skeleton.find_bone("neck"), 0.10 + 0.20 * cos(phase + 0.6))
		for part: Array in LEG:
			var bone := skeleton.find_bone(part[0])
			# Nearly still: only a fifth of the stride is left in it.
			skeleton.set_bone_pose_rotation(bone, skeleton.get_bone_rest(bone).basis.get_rotation_quaternion().slerp(skeleton.get_bone_pose_rotation(bone), 0.2))
			_turn(skeleton, bone, part[1])

	func _turn(skeleton: Skeleton3D, bone: int, angle: float) -> void:
		var now := skeleton.get_bone_global_pose(bone)
		now.basis = Basis(Vector3.RIGHT, angle) * now.basis
		skeleton.set_bone_global_pose(bone, now)


static func _along(line: Array[Vector3], t: float) -> Vector3:
	var total := 0.0
	for i in line.size() - 1:
		total += line[i].distance_to(line[i + 1])
	var want := clampf(t, 0.0, 1.0) * total
	for i in line.size() - 1:
		var part := line[i].distance_to(line[i + 1])
		if want <= part and part > 0.0:
			return line[i].lerp(line[i + 1], want / part)
		want -= part
	return line[-1] if not line.is_empty() else Vector3.ZERO


## Where on its way a ghost is. A dog keeps at its master's heel: the two walk the same line at the same pace.
static func _walked(line: Array[Vector3], t: float, a: Dictionary) -> Vector3:
	var at := _along(line, t)
	if a.look != "dog":
		return at
	var way := (_along(line, t + 0.05) - _along(line, t - 0.05)).normalized()
	return at + way.cross(Vector3.UP) * HEEL - way * HEEL


func _step_ghost(g: Dictionary, delta: float) -> bool:
	g.age += delta
	var a: Dictionary = g.a
	if g.age < float(a.start):
		return true
	var total: float = 0.0
	var line: Array[Vector3] = g.line
	for i in line.size() - 1:
		total += line[i].distance_to(line[i + 1])
	var goal: float = a.to
	var rest := 5.0
	if a.has("back") and g.end >= 0.0 and g.age - g.end > float(a.back):
		goal = a.from
		rest = 1.0
		g.turned = 1.0
	var before: Vector3 = g.node.position
	g.at = move_toward(g.at, goal, float(a.pace) * delta / maxf(total, 1.0))
	var there := _walked(line, g.at, a)
	var ground := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(there + Vector3.UP * 2.0, there + Vector3.DOWN * 4.0, Config.LAYER_WORLD))
	if not ground.is_empty():
		there = ground.position
	g.node.position = there
	var arrived := absf(g.at - goal) < 0.0001
	if arrived and (g.end < 0.0 or g.turned == 1.0 and not g.has("done")):
		g.end = g.age
		if g.turned == 1.0:
			g["done"] = true
	var velocity := (there - before) / maxf(delta, 0.001) if not arrived else Vector3.ZERO
	var facing: float = g.node.rotation.y
	if Vector2(velocity.x, velocity.z).length() > 0.2:
		facing = lerp_angle(facing, atan2(velocity.x, velocity.z), 1.0 - exp(-6.0 * delta))
	if g.node is Avatar:
		(g.node as Avatar).drive(delta, Avatar.motion(velocity, facing))
	else:
		g.node.rotation.y = facing
	var leaving: bool = arrived and g.end >= 0.0 and g.age - g.end > rest and (not a.has("back") or g.has("done"))
	g["shown"] = move_toward(g.get("shown", 0.0), 0.0 if leaving else 1.0, delta * 0.8)
	g.material.set_shader_parameter("strength", g.shown * 0.95)
	return not (leaving and g.shown <= 0.0)


# --- air and moths ------------------------------------------------------------------------------------------------

func _column(at: Vector3, radius: float, height: float) -> void:
	_air.append(_wind(at, radius, height))


func _wind(at: Vector3, radius: float, height: float) -> MultiMeshInstance3D:
	var node := MultiMeshInstance3D.new()
	node.multimesh = _streaks
	var material := ShaderMaterial.new()
	material.shader = load("res://assets/materials/updraft.gdshader")
	material.set_shader_parameter("radius", radius)
	material.set_shader_parameter("height", height)
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = AABB(Vector3(-radius * 1.4, 0, -radius * 1.4), Vector3(radius * 2.8, height, radius * 2.8))
	node.visibility_range_end = 270.0
	add_child(node)
	node.position = at
	return node


## The wilds bring their own rising air, so the columns are made anew when they grow.
func rebuild_air() -> void:
	for node in _air:
		node.queue_free()
	_air.clear()
	for u in PlayerMotor.updrafts:
		_column(u[0], u[1], u[2])
	_fixed = _air.size()


## Where air can be seen going up, for the compass.
func rising() -> Array[Vector3]:
	var out: Array[Vector3] = []
	for node in _air:
		if node.visible:
			out.append(node.position)
	return out


## Keeps one column of visible air under every manta.
func moving_air(columns: Array[Array]) -> void:
	var fixed := _fixed
	while _air.size() - fixed < columns.size():
		_column(Vector3.ZERO, columns[0][1], columns[0][2])
	for i in _air.size() - fixed:
		_air[fixed + i].visible = i < columns.size()
		if i < columns.size():
			_air[fixed + i].position = columns[i][0]


func _build_moths(key: String, line: Array[Vector3], rng: RandomNumberGenerator) -> void:
	if line.size() < 2:
		return
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_custom_data = true
	var wings := SurfaceTool.new()
	wings.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side: float in [-1.0, 1.0]:
		for p: Vector3 in [Vector3(0, 0, 0.05), Vector3(side * 0.13, 0, 0.09), Vector3(side * 0.09, 0, -0.08), Vector3(0, 0, 0.05), Vector3(side * 0.09, 0, -0.08), Vector3(0, 0, -0.05)]:
			wings.add_vertex(p)
	multi.mesh = wings.commit()
	multi.instance_count = MOTHS
	var box := AABB(line[0], Vector3.ZERO)
	for i in MOTHS:
		# In small flocks, each a little further on than the last: something to follow.
		var flock := floorf(i / 6.0) / floorf(MOTHS / 6.0)
		var at := _along(line, flock) + Vector3(rng.randf_range(-0.8, 0.8), rng.randf_range(1.1, 2.4), rng.randf_range(-0.8, 0.8))
		multi.set_instance_transform(i, Transform3D(Basis.IDENTITY, at))
		multi.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
		box = box.expand(at)
	var node := MultiMeshInstance3D.new()
	node.multimesh = multi
	var material := ShaderMaterial.new()
	material.shader = load("res://assets/materials/moth.gdshader")
	material.set_shader_parameter("strength", 0.0)
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = box.grow(4.0)
	node.visible = false
	add_child(node)
	_moths[key] = {"material": material, "node": node, "on": 0.0}


## Moths gather along the way to the place the story is waiting at.
func light_trail(landmark: String) -> void:
	_lit_trail = landmark


# --- every frame --------------------------------------------------------------------------------------------------

## `hands`: player id -> world position of the hand that holds a thread.
func update(delta: float, hands: Callable, flying: bool) -> void:
	_spray_sound = maxf(0.0, _spray_sound - delta)
	# Someone in the air needs to find the lift; someone on the ground only a hint of it.
	_air_shown = move_toward(_air_shown, 1.0 if flying else 0.38, delta * 0.8)
	for node in _air:
		(node.material_override as ShaderMaterial).set_shader_parameter("strength", _air_shown)
	for b: Dictionary in blooms.values():
		if b.age < 1.0:
			b.age += delta
			var t := clampf(b.age / 0.42, 0.0, 1.0)
			var spring := 1.0 + 0.22 * sin(t * PI) * (1.0 - t * 0.4)
			b.node.scale = Vector3(lerpf(0.5, 1.0, t), maxf(smoothstep(0.0, 1.0, t) * spring, 0.02), lerpf(0.5, 1.0, t))
	for v in _veils.duplicate():
		v.age += delta
		var open := smoothstep(0.0, 0.5, v.age) * smoothstep(0.0, 1.2, v.life - v.age)
		v.material.set_shader_parameter("open", open)
		v.node.scale = Vector3.ONE * 6.0 * (0.35 + 0.65 * smoothstep(0.0, 0.6, v.age))
		v.node.rotation.y -= delta * 0.6
		(v.storm.material_override as ShaderMaterial).set_shader_parameter("strength", open * 1.2)
		if v.age > v.life:
			v.node.queue_free()
			v.storm.queue_free()
			_veils.erase(v)
	for id: int in _threads.keys():
		var t: Dictionary = _threads[id]
		t.age += delta
		var hand: Vector3 = hands.call(id)
		if hand == Vector3.ZERO:  # they left for good with the thread in their hand
			thread(id, "")
			continue
		var at: Vector3 = world.seals[t.seal].pos + Vector3.UP * 1.7
		for i in t.nodes.size():
			var m: ShaderMaterial = t.nodes[i].material_override
			m.set_shader_parameter("from_point", hand)
			m.set_shader_parameter("to_point", at)
			m.set_shader_parameter("wave", 0.42 + 0.3 * i)
			m.set_shader_parameter("reach", smoothstep(0.0, 0.5, t.age))
	for g in _ghosts.duplicate():
		if not _step_ghost(g, delta):
			g.node.queue_free()
			_ghosts.erase(g)
	for key: String in _opening.keys():
		var amount: float = world.seals[key].open + delta / 3.5
		WorldBuilder.set_seal(world, key, minf(amount, 1.0))
		if amount >= 1.0:
			_opening.erase(key)
	for key: String in _moths:
		var m: Dictionary = _moths[key]
		var on := move_toward(m.on, 1.0 if key == _lit_trail else 0.0, delta * 0.4)
		if on != m.on:
			m.on = on
			m.material.set_shader_parameter("strength", on)
			m.node.visible = on > 0.01
