class_name Battle
extends Node3D
## What a fight looks like: things in the air, pieces that fly off and come to rest, blood on the snow, cracks through ice, helpers and
## loose barrels. The host decided every one of these before it is shown; own shots are shown at once and matched up afterwards.

const SHARDS := 220
const STAINS := 180
const CHUNKS := 60
const STUCK := 28
const BLOOD := Color("8e202d")
const DRIED := Color("48151e")
const ICE := Color("a9d6de")
const STONE := Color("7d8494")
const CLOTH := Color("2b3040")
const SNOW := Color("ece8e0")
const WOOD := Color("7a5a41")
const FROST := Color(0.55, 0.9, 1.0)

var blood := 2:  # 2 full, 1 less, 0 none: dark ice and powder instead
	set(value):
		if value == 0 and blood > 0 and _stains != null:
			_wash()
		blood = value
		Creatures.drain(value == 0)
var fx: Fx
var sound: Sound
var creatures: Creatures
var world: WorldBuilder.World
var me := -1
var _clock := 0.0
var _bolts := {}  # id -> {node, trail, vel, drop, life, kind, mine, wait}
var _mine: Array[Dictionary] = []  # own shots the host hasn't named yet
var _stuck: Array[Node3D] = []
var _shards: MultiMesh
var _live: Array[Dictionary] = []
var _next_shard := 0
var _stains: MultiMesh
var _stain_paint: ShaderMaterial
var _next_stain := 0
var _bloody: PackedByteArray  # which stains are blood
var _loose: Array[Dictionary] = []
var _chunks: Array[Dictionary] = []
var _helpers := {}  # id -> {kind, track, node, act}
var _lenses := {}
var _waves: Array[Dictionary] = []
var _hearths: Array[Dictionary] = []  # {node, light, fire, age, life, wait}
var _air: Array[Array] = []  # [pos, radius, height, seconds left, node]
var _ghost := {}
var _paint: Material
var _rng := RandomNumberGenerator.new()


func setup(built: WorldBuilder.World, effects: Fx, sounds: Sound, beasts: Creatures) -> void:
	world = built
	fx = effects
	sound = sounds
	creatures = beasts
	_paint = load("res://assets/materials/paint.tres")
	_shards = MultiMesh.new()
	_shards.transform_format = MultiMesh.TRANSFORM_3D
	_shards.use_colors = true
	_shards.mesh = _chunk()
	_shards.instance_count = SHARDS
	for i in SHARDS:
		_shards.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.0001), Vector3(0, -500, 0)))
		_live.append({"on": false})
	_show(_shards, _paint, true)
	_stains = MultiMesh.new()
	_stains.transform_format = MultiMesh.TRANSFORM_3D
	_stains.use_custom_data = true
	var flat := PlaneMesh.new()
	flat.size = Vector2(2, 2)
	_stains.mesh = flat
	_stains.instance_count = STAINS
	_bloody.resize(STAINS)
	for i in STAINS:
		_stains.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.0001), Vector3(0, -500, 0)))
	_stain_paint = ShaderMaterial.new()
	_stain_paint.shader = load("res://assets/materials/stain.gdshader")
	_show(_stains, _stain_paint, false)
	for item in world.loose:
		var holder := Node3D.new()
		var model: Node3D = (load(WorldBuilder.MODELS % item.model) as PackedScene).instantiate()
		WorldBuilder.paint(model, item.model)
		model.scale = Vector3.ONE * item.scale
		model.position.y = -item.lift
		holder.add_child(model)
		holder.transform = item.at
		add_child(holder)
		_loose.append({"node": holder, "home": item.at, "pos": item.at.origin, "turn": item.at.basis.get_rotation_quaternion(), "still": true})


func _show(multi: MultiMesh, material: Material, shadow: bool) -> void:
	var node := MultiMeshInstance3D.new()
	node.multimesh = multi
	node.material_override = material
	node.custom_aabb = AABB(Vector3.ONE * -5000, Vector3.ONE * 10000)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)


## A splinter: six corners, none of them square.
static func _chunk() -> Mesh:
	var p := [Vector3(0, 0.62, 0.08), Vector3(0.42, 0.05, 0.2), Vector3(-0.06, -0.12, 0.44), Vector3(-0.44, 0.1, -0.06), Vector3(0.1, 0.0, -0.4), Vector3(-0.04, -0.5, -0.02)]
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in 4:
		var a: Vector3 = p[1 + k]
		var b: Vector3 = p[1 + (k + 1) % 4]
		for tri: Array in [[p[0], a, b], [p[5], b, a]]:
			var n: Vector3 = (tri[2] - tri[0]).cross(tri[1] - tri[0]).normalized()
			for v: Vector3 in tri:
				tool.set_color(Color.WHITE)
				tool.set_normal(n)
				tool.add_vertex(v)
	return tool.commit()


func reset(moved: Array) -> void:
	for b: Dictionary in _bolts.values() + _mine:
		_drop(b)
	_bolts.clear()
	_mine.clear()
	for n in _stuck:
		if is_instance_valid(n):
			n.queue_free()
	_stuck.clear()
	for h: Dictionary in _helpers.values():
		h.node.queue_free()
	_helpers.clear()
	for l: Dictionary in _lenses.values():
		l.node.queue_free()
	_lenses.clear()
	for a in _air:
		a[4].queue_free()
	_air.clear()
	for h in _hearths:
		h.node.queue_free()
	_hearths.clear()
	for w in _waves:
		w.node.queue_free()
	_waves.clear()
	for i in STAINS:
		_lift(i)
	_sweep()
	fx.clear()
	for l in _loose:
		l.node.transform = l.home
		l.pos = l.home.origin
		l.turn = l.home.basis.get_rotation_quaternion()
	roll(moved)


## Air the last few spells left rising; the motor needs it as much as the eye does.
func columns() -> Array[Array]:
	var out: Array[Array] = []
	for a in _air:
		out.append([a[0], a[1], a[2]])
	return out


# --- things in the air --------------------------------------------------------------------------------------------

func shoot(from: Vector3, muzzle: Vector3, dir: Vector3, id: int, power: float) -> void:
	var kind: Dictionary = Weapon.KINDS[id]
	var b := _bolt(kind, from, dir * Weapon.speed(kind, power), power, true)
	b["offset"] = Aim.muzzle(get_world_3d().direct_space_state, from, muzzle) - from  # leaves the string, not the camera's line, and joins the true path within a few metres
	_mine.append(b)


func loosed(e: Array) -> void:
	var owner := int(e[1])
	if owner == me and not _mine.is_empty() and int(e[3]) >= 0:
		var b: Dictionary = _mine.pop_front()
		_bolts[int(e[2])] = b
		if b.has("gone"):
			b.wait = 0.0
		return
	var kind: Dictionary = Weapon.KINDS[int(e[3])] if int(e[3]) >= 0 else Weapon.THROWN_BACK
	_bolts[int(e[2])] = _bolt(kind, Vector3(e[4], e[5], e[6]), Vector3(e[7], e[8], e[9]), e[10], false)


func _bolt(kind: Dictionary, from: Vector3, vel: Vector3, power: float, mine: bool) -> Dictionary:
	var shaft: String = kind.get("shaft", "lance")
	var node := _shaft(shaft, power)
	add_child(node)
	var trail := MeshInstance3D.new()
	trail.mesh = fx._quad
	trail.material_override = fx._glow(Color(0.62, 0.92, 1.0) if shaft == "frost" else Color(1.0, 0.95, 0.86), 1, 1.5 if shaft == "frost" else 0.55)
	trail.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(trail)
	return {"node": node, "trail": trail, "pos": from, "vel": vel, "drop": kind.drop, "life": kind.range / maxf(vel.length(), 1.0) + 0.6, "shaft": shaft, "mine": mine, "wait": -1.0,
		"power": power, "offset": Vector3.ZERO, "age": 0.0, "from": from}


func _shaft(shaft: String, power: float) -> Node3D:
	var path := Avatar.RIG % shaft
	if ResourceLoader.exists(path):
		var model: Node3D = (load(path) as PackedScene).instantiate()
		for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			mesh.material_override = load("res://assets/materials/character.tres")
		return model
	var node := MeshInstance3D.new()
	if shaft == "frost" or shaft == "lance":
		node.mesh = _chunk_long()
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(0.72, 0.93, 1.0)
		m.emission_enabled = true
		m.emission = Color(0.35, 0.72, 0.95)
		node.material_override = m
		node.scale = Vector3.ONE * (lerpf(0.22, 0.62, power) if shaft == "frost" else 0.8)
		var holder := Node3D.new()
		holder.add_child(node)
		return holder
	var stick := BoxMesh.new()
	var length := 0.75 if shaft == "arrow" else 0.4
	stick.size = Vector3(0.022, 0.022, length)
	node.mesh = stick
	node.position.z = -length * 0.5
	var wood := StandardMaterial3D.new()
	wood.albedo_color = WOOD
	node.material_override = wood
	var out := Node3D.new()
	out.add_child(node)
	return out


static func _chunk_long() -> Mesh:
	var m := CylinderMesh.new()
	m.top_radius = 0.0
	m.bottom_radius = 0.16
	m.height = 1.3
	m.radial_segments = 5
	m.rings = 0
	var tool := SurfaceTool.new()
	tool.append_from(m, 0, Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3.ZERO))
	return tool.commit()


## Returns whether it was one's own.
func ended(e: Array) -> bool:
	var id := int(e[1])
	if not _bolts.has(id):
		return false
	var b: Dictionary = _bolts[id]
	_bolts.erase(id)
	var at := Vector3(e[3], e[4], e[5])
	var dir: Vector3 = b.vel.normalized()
	if b.shaft == "frost":
		var full: bool = b.power > 0.5
		fx.puff(at, 26 if full else 10, 7.0 if full else 3.5, 0.34 if full else 0.16, Color(0.8, 0.95, 1.0), 0.35, 0.3, 0.8)
		if full:
			fx.ring(at, 3.6, Color(0.6, 0.93, 1.0, 0.9), 0.45)
			mark(at, 1.6, 1, 0.8)
		break_up(at, [ICE, SNOW], 12 if full else 5, 6.0 if full else 3.5, 0.13)
		sound.play("bloom" if full else "shatter", at, 2.0 if full else -4.0, 1.4)
		_drop(b)
		return b.mine
	if int(e[2]) == 0:
		_drop(b)
		return b.mine
	b.trail.queue_free()
	var node: Node3D = b.node
	if int(e[2]) == 2 and creatures.hostiles.has(int(e[6])):
		var limb := _limb(creatures.hostiles[int(e[6])].avatar, at)
		remove_child(node)
		limb.add_child(node)
		sound.play("hit_stone", at, 0.0, 1.3)
	else:
		sound.play("thunk", at, -2.0)
		fx.puff(at, 6, 2.0, 0.12, Color(0.95, 0.95, 1.0), 0.6)
	node.global_position = at + dir * 0.12
	_point(node, dir)
	node.add_to_group(&"stuck")
	_stuck.append(node)
	if _stuck.size() > STUCK:
		var old: Node3D = _stuck.pop_front()
		if is_instance_valid(old):
			old.queue_free()
	return b.mine


## Whether one's own bolt is at this place: a crossbow's goes on through the first it hits, and the host only says where it ended.
func passes(at: Vector3) -> bool:
	for b: Dictionary in _bolts.values() + _mine:
		if b.mine and b.pos.distance_to(at) < 2.5:
			return true
	return false


## The bone nearest to `at`, to hang an arrow on: it goes wherever that part of the body goes.
func _limb(body: Avatar, at: Vector3) -> Node3D:
	var s := body.skeleton
	var near := 0
	var least := INF
	for i in s.get_bone_count():
		var d := (s.global_transform * s.get_bone_global_pose(i).origin).distance_squared_to(at)
		if d < least:
			least = d
			near = i
	var key := StringName("Limb%d" % near)
	if not s.has_node(NodePath(key)):
		var hold := BoneAttachment3D.new()
		hold.name = key
		s.add_child(hold)
		hold.bone_idx = near
		hold.global_transform = s.global_transform * s.get_bone_global_pose(near)
	return s.get_node(NodePath(key))


func _drop(b: Dictionary) -> void:
	if is_instance_valid(b.node):
		b.node.queue_free()
	if is_instance_valid(b.trail):
		b.trail.queue_free()


static func _point(node: Node3D, dir: Vector3) -> void:
	node.global_basis = Basis.looking_at(-dir, Vector3.UP if absf(dir.y) < 0.98 else Vector3.RIGHT)  # the models' business end is +Z


func _fly(b: Dictionary, delta: float) -> bool:
	if b.wait >= 0.0:
		b.wait += delta
		return b.wait < 0.7
	b.age += delta
	b.life -= delta
	b.vel.y -= b.drop * delta
	var step: Vector3 = b.vel * delta
	var before: Vector3 = b.pos
	# Stop at cover even while another player's impact event is still on the wire.
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(before, before + step, Config.LAYER_WORLD))
	var target := creatures.first_hit(before, step) if b.mine else 1.0
	if not hit.is_empty() or target < 1.0:
		b.pos = hit.position if not hit.is_empty() and (target >= 1.0 or before.distance_to(hit.position) < step.length() * target) else before + step * target
		b.wait = 0.0
		b["gone"] = true
		b.offset = Vector3.ZERO
		_place(b, before)
		return true
	b.pos = before + step
	_place(b, before)
	return b.life > 0.0


func _place(b: Dictionary, _before: Vector3) -> void:
	var off: Vector3 = b.offset * clampf(1.0 - b.age * 7.0, 0.0, 1.0)
	b.node.global_position = b.pos if off.is_zero_approx() else Aim.muzzle(get_world_3d().direct_space_state, b.pos, b.pos + off)
	_point(b.node, b.vel.normalized())
	if b.shaft == "frost":
		b.node.rotate_object_local(Vector3.BACK, b.age * 9.0)
	var tail: float = minf(b.vel.length() * (0.09 if b.shaft == "frost" else 0.05), b.pos.distance_to(b.from))
	fx._ribbon(b.trail, b.node.global_position - b.vel.normalized() * tail, b.node.global_position, 0.22 * lerpf(0.5, 1.4, b.power) if b.shaft == "frost" else 0.05)
	b.trail.visible = tail > 0.3


# --- pieces -------------------------------------------------------------------------------------------------------

## Throws `count` splinters out of a point. They fall, bounce, lie about for a while and are gone.
func break_up(at: Vector3, colours: Array, count: int, speed: float, size: float, push := Vector3.ZERO, stay := 9.0) -> void:
	for i in maxi(int(count * lerpf(0.5, 1.0, fx.detail)), 2):
		var s := _live[_next_shard]
		var turn := Vector3(_rng.randf_range(-1, 1), _rng.randf_range(0.1, 1.2), _rng.randf_range(-1, 1)).normalized()
		s.merge({"on": true, "pos": at + turn * size * _rng.randf_range(0.2, 2.0), "vel": turn * speed * _rng.randf_range(0.4, 1.0) + push * _rng.randf_range(0.5, 1.1),
			"spin": Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-1, 1), _rng.randf_range(-1, 1)) * 13.0, "basis": Basis.from_euler(Vector3(_rng.randf(), _rng.randf(), _rng.randf()) * TAU),
			"size": size * _rng.randf_range(0.55, 1.5), "left": stay * _rng.randf_range(0.7, 1.2), "resting": false, "tick": _rng.randi() % 3}, true)
		var c: Color = colours[_rng.randi() % colours.size()]
		_shards.set_instance_color(_next_shard, c.lightened(_rng.randf_range(0.0, 0.12)).srgb_to_linear())
		_next_shard = (_next_shard + 1) % SHARDS


func _step_shards(delta: float) -> void:
	var space := get_world_3d().direct_space_state
	for i in SHARDS:
		var s := _live[i]
		if not s.on:
			continue
		s.left -= delta
		if s.left <= 0.0:
			s.on = false
			_shards.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.0001), Vector3(0, -500, 0)))
			continue
		if s.resting and s.left > 0.8:
			continue
		if not s.resting:
			s.vel.y -= 16.0 * delta
			s.tick = (s.tick + 1) % 3
			if s.tick == 0:
				var ahead: Vector3 = s.vel * delta * 3.0
				var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(s.pos, s.pos + ahead + ahead.normalized() * s.size * 0.4, Config.LAYER_WORLD))
				if not hit.is_empty():
					s.vel = s.vel.bounce(hit.normal) * 0.34
					s.spin *= 0.5
					if s.vel.length() < 1.3:
						s.resting = true
						s.pos = hit.position + hit.normal * s.size * 0.18
			if not s.resting:
				s.pos += s.vel * delta
				s.basis = Basis(s.spin.normalized(), s.spin.length() * delta) * s.basis if s.spin.length() > 0.01 else s.basis
		_shards.set_instance_transform(i, Transform3D((s.basis as Basis).orthonormalized().scaled(Vector3.ONE * s.size * minf(s.left / 0.8, 1.0)), s.pos))


# --- marks --------------------------------------------------------------------------------------------------------

## `what`: 0 blood, 1 crack, 2 scuffed snow. Laid on whatever is under the point.
func mark(at: Vector3, size: float, what: int, strength := 1.0) -> void:
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * 1.2, at + Vector3.DOWN * 3.0, Config.LAYER_WORLD))
	if hit.is_empty() or what == 1 and not (hit.collider as Node).is_in_group(&"ice"):
		return
	var up: Vector3 = hit.normal
	var side := up.cross(Vector3.FORWARD.rotated(Vector3.UP, _rng.randf() * TAU)).normalized()
	_stains.set_instance_transform(_next_stain, Transform3D(Basis(side, up, side.cross(up)).scaled_local(Vector3.ONE * size), hit.position + up * (0.018 + 0.0002 * (_next_stain % 40))))
	_stains.set_instance_custom_data(_next_stain, Color(_clock, _rng.randf() * 90.0, what, strength))
	_bloody[_next_stain] = int(what == 0)
	_next_stain = (_next_stain + 1) % STAINS


func _lift(i: int) -> void:
	_bloody[i] = 0
	_stains.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.0001), Vector3(0, -500, 0)))


## Pieces lying about, small and large.
func _sweep() -> void:
	for i in SHARDS:
		if _live[i].on:
			_live[i].on = false
			_shards.set_instance_transform(i, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * 0.0001), Vector3(0, -500, 0)))
	for c in _chunks:
		c.node.queue_free()
	_chunks.clear()


## Blood is switched off in the middle of a game: what already lies there goes too. Cracks and scuffed snow stay.
func _wash() -> void:
	for i in STAINS:
		if _bloody[i]:
			_lift(i)
	_sweep()
	fx.wash()


## Somebody living is hurt: chips fly the way the blow went, and the snow behind keeps it.
func bleed(at: Vector3, amount: int, away: Vector3) -> void:
	if blood == 0:
		break_up(at, [Color("56606f"), ICE], 4, 3.0, 0.05, away * 2.0, 3.0)
		return
	var heavy := clampf(amount / 34.0, 0.3, 1.4) * (1.0 if blood == 2 else 0.45)
	break_up(at, [BLOOD, BLOOD, DRIED], int(9 * heavy) + 2, 3.6, 0.055, away * 2.6 + Vector3.UP, 14.0)
	fx.puff(at, int(10 * heavy), 2.6, 0.11, BLOOD, 0.25, 0.1, 0.45)
	mark(at + away * _rng.randf_range(0.4, 1.0), 0.45 + 0.4 * heavy, 0)
	if blood == 2 and heavy > 0.8:
		mark(at + away * _rng.randf_range(1.2, 2.2), 0.4, 0)


func drip(at: Vector3) -> void:
	if blood > 0:
		mark(at + Vector3(_rng.randf_range(-0.2, 0.2), 0, _rng.randf_range(-0.2, 0.2)), _rng.randf_range(0.10, 0.22) * (1.0 if blood == 2 else 0.7), 0)


## What a Still One is hit with knocks chips off it: ice, stone, and something that froze red a long time ago.
func chip(at: Vector3, away: Vector3, amount: int) -> void:
	var inside := [ICE, STONE, DRIED] if blood > 0 else [ICE, STONE, STONE]
	break_up(at, inside, clampi(amount / 9, 3, 10), 4.0, 0.075, away * 2.4)


## The body itself comes apart into its own pieces, which tumble, lie there and sink into the snow after a while.
func fall_apart(model: String, at: Transform3D, away: Vector3) -> void:
	var path := "res://assets/models/enemies/%s.glb" % model
	if blood == 0 or not ResourceLoader.exists(path):
		return  # there is red frozen into them; without blood the splinters have to do
	var body: Node3D = (load(path) as PackedScene).instantiate()
	add_child(body)
	body.global_transform = at
	for piece: MeshInstance3D in body.find_children("*", "MeshInstance3D", true, false):
		var where := piece.global_transform
		piece.owner = null
		piece.reparent(self)
		piece.global_transform = where
		piece.material_override = _paint
		var middle := where.origin - at.origin
		var out := Vector3(middle.x, 0, middle.z).normalized() if Vector2(middle.x, middle.z).length() > 0.05 else Vector3.FORWARD.rotated(Vector3.UP, _rng.randf() * TAU)
		_chunks.append({"node": piece, "vel": out * _rng.randf_range(0.8, 2.2) + away * _rng.randf_range(0.35, 1.0) * clampf(middle.y, 0.4, 1.8) * 0.7 + Vector3.UP * _rng.randf_range(0.4, 2.6),
			"spin": Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-1, 1), _rng.randf_range(-1, 1)) * 6.0, "size": piece.get_aabb().size.length() * 0.28, "left": _rng.randf_range(26.0, 38.0), "resting": false})
	body.queue_free()
	while _chunks.size() > CHUNKS:
		_chunks.pop_front().node.queue_free()


func _step_chunks(delta: float) -> void:
	var space := get_world_3d().direct_space_state
	for c in _chunks.duplicate():
		var node: MeshInstance3D = c.node
		c.left -= delta
		if c.left <= 0.0:
			node.queue_free()
			_chunks.erase(c)
			continue
		if c.resting:
			if c.left < 3.0:
				node.position.y -= delta * 0.22
			continue
		c.vel.y -= 16.0 * delta
		var step: Vector3 = c.vel * delta
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(node.position, node.position + step + step.normalized() * c.size, Config.LAYER_WORLD))
		if not hit.is_empty():
			var hard: float = c.vel.length()
			c.vel = c.vel.bounce(hit.normal) * 0.32
			c.vel.x *= 0.7
			c.vel.z *= 0.7
			c.spin *= 0.45
			if hard > 3.0:
				fx.puff(hit.position, 3, 0.9, 0.13, Color(0.95, 0.95, 1.0, 0.7), 0.6)
			if hard < 1.7:
				c.resting = true
				node.position = hit.position + hit.normal * c.size * 0.5
				if blood == 2 and _rng.randf() < 0.3:
					mark(hit.position, _rng.randf_range(0.2, 0.45), 0, 0.8)
			continue
		node.position += step
		if c.spin.length() > 0.05:
			node.basis = Basis(c.spin.normalized(), c.spin.length() * delta) * node.basis


func shatter(at: Vector3, away: Vector3, warden: bool) -> void:
	var inside := [CLOTH, CLOTH, ICE, STONE, DRIED, DRIED] if blood == 2 else ([CLOTH, CLOTH, ICE, STONE, DRIED] if blood == 1 else [CLOTH, ICE, STONE])
	for k in 3:
		break_up(at + Vector3.UP * (0.4 + 0.6 * k), inside, 8 if warden else 6, 4.4, 0.13 if blood > 0 else 0.22, away * 0.9, 20.0)
	if blood > 0:
		mark(at + away * 0.15, 1.1 if blood == 2 else 0.6, 0, 0.9)
	mark(at, 1.2, 1, 0.7)


# --- loose things, helpers and ground magic ------------------------------------------------------------------------

func roll(rows: Array) -> void:
	for r: Array in rows:
		var i := int(r[0])
		if i < _loose.size():
			_loose[i].pos = Vector3(r[1], r[2], r[3])
			_loose[i].turn = Quaternion(r[4], r[5], r[6], r[7]).normalized()
			_loose[i].still = false


func helpers(tick: float, rows: Array) -> void:
	for r: Array in rows:
		var id := int(r[0])
		if not _helpers.has(id):
			_helpers[id] = _helper(r[1], int(r[7]))
			_helpers[id].node.position = Vector3(r[2], r[3], r[4])
		_helpers[id].track.push(tick, Vector3(r[2], r[3], r[4]), r[5], [int(r[6])])


var look_of := Callable()  # player id -> character name


func _helper(kind: String, owner: int) -> Dictionary:
	var material := ShaderMaterial.new()
	material.shader = load("res://assets/materials/ghost.gdshader")
	var node: Node3D
	if kind == "double":
		node = Avatar.create(look_of.call(owner), true)
		(node as Avatar).wear(material)
		material.set_shader_parameter("strength", 0.92)
	else:
		var path := Creatures.CREATURE % "spirit_wolf"
		node = (load(path if ResourceLoader.exists(path) else Creatures.WILDLIFE % "wolf") as PackedScene).instantiate()
		node.scale = Vector3.ONE * 1.15
		for clip in (node.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer).get_animation_list():
			if clip in ["run", "idle", "walk"]:
				(node.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer).get_animation(clip).loop_mode = Animation.LOOP_LINEAR
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			mesh.material_override = load("res://assets/materials/character.tres")
	add_child(node)
	return {"kind": kind, "track": Track.new(), "node": node, "act": -1}


func helper_end(e: Array) -> void:
	var at := Vector3(e[2], e[3], e[4])
	fx.puff(at + Vector3.UP * 0.8, 24, 3.4, 0.34, Color(0.8, 0.95, 1.0), 0.5, 0.5, 1.0)
	break_up(at + Vector3.UP, [ICE, SNOW], 9, 3.6, 0.09)
	sound.play("shatter", at, 0.0, 1.3)
	if _helpers.has(int(e[1])):
		_helpers[int(e[1])].node.queue_free()
		_helpers.erase(int(e[1]))


func lens(id: int, at: Vector3, seconds: float) -> void:
	var node := Node3D.new()
	var hoop := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.30
	torus.outer_radius = 0.36
	torus.rings = 9
	torus.ring_segments = 5
	hoop.mesh = torus
	hoop.material_override = _glass(Color(0.86, 0.68, 0.38), 0.35)
	var eye := MeshInstance3D.new()
	eye.mesh = _chunk()
	eye.scale = Vector3.ONE * 0.36
	eye.material_override = _glass(Color(0.55, 0.92, 1.0), 1.2)
	node.add_child(hoop)
	node.add_child(eye)
	add_child(node)
	node.position = at
	_lenses[id] = {"node": node, "age": 0.0, "life": seconds}
	fx.ring(at + Vector3.DOWN * 1.5, 16.0, Color(0.55, 0.92, 1.0, 0.7), 1.1)
	sound.play("sight", at, 2.0, 1.4)


func lens_end(id: int) -> void:
	if _lenses.has(id):
		break_up(_lenses[id].node.position, [ICE, Color("d9ad62")], 7, 2.6, 0.07)
		sound.play("shatter", _lenses[id].node.position, -4.0, 1.6)
		_lenses[id].node.queue_free()
		_lenses.erase(id)


static func _glass(colour: Color, glow: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = colour
	m.emission_enabled = true
	m.emission = colour * glow
	m.roughness = 1.0
	return m


func air(at: Vector3, radius: float, height: float, seconds: float, magic: Magic) -> void:
	_air.append([at, radius, height, seconds, magic._wind(at, radius, height)])
	fx.puff(at + Vector3.UP * 0.4, 40, 9.0, 0.6, Color(0.95, 0.97, 1.0), 0.8, 1.6, 1.3)
	sound.play("wings", at, 6.0, 0.6)


## A ring of stones, three billets and a fire that is gone in ten seconds. Its light is as wide as its warmth.
func hearth(at: Vector3, radius: float, seconds: float) -> void:
	var node := Node3D.new()
	add_child(node)
	node.position = at
	for i in 9:
		var stone := MeshInstance3D.new()
		stone.mesh = _chunk()
		stone.material_override = _glass(STONE, 0.0)
		stone.scale = Vector3(0.22, 0.15, 0.17) * (0.85 + 0.3 * sin(i * 2.3))
		var a := i * TAU / 9.0
		stone.position = Vector3(sin(a) * 0.46, 0.05, cos(a) * 0.46)
		stone.rotation.y = i * 1.7
		node.add_child(stone)
	var fire: Array[MeshInstance3D] = []
	for i in 5:
		var tongue := MeshInstance3D.new()
		tongue.mesh = _chunk()
		tongue.material_override = _glass([Color(1.0, 0.45, 0.12), Color(1.0, 0.66, 0.2), Color(1.0, 0.86, 0.5)][i % 3], 1.0)
		tongue.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		tongue.position = Vector3(sin(i * 1.26 * 2.0), 0, cos(i * 1.26 * 2.0)) * (0.14 if i > 0 else 0.0)
		node.add_child(tongue)
		fire.append(tongue)
	var light := OmniLight3D.new()
	light.light_color = Color(1.0, 0.62, 0.28)
	light.omni_range = radius * 1.5
	light.position.y = 0.9
	node.add_child(light)
	_hearths.append({"node": node, "light": light, "fire": fire, "age": 0.0, "life": seconds, "wait": 0.0, "radius": radius})
	fx.ring(at + Vector3.UP * 0.1, radius, Color(1.0, 0.72, 0.36, 0.9), 0.9)
	sound.play("seal", at, 0.0, 1.25)


func _step_hearth(h: Dictionary, delta: float) -> bool:
	h.age += delta
	var up := smoothstep(0.0, 0.5, h.age) * smoothstep(0.0, 1.2, h.life - h.age)
	h.light.light_energy = up * (0.9 + 0.12 * sin(h.age * 11.0) + 0.08 * sin(h.age * 27.0))
	for i in h.fire.size():
		var lick := 0.5 + 0.5 * sin(h.age * (7.0 + i) + i * 2.1)
		var tall := (0.75 if i == 0 else 0.5) * (0.75 + 0.4 * lick) * maxf(up, 0.01)
		h.fire[i].scale = Vector3(0.20 * maxf(up, 0.01), tall, 0.20 * maxf(up, 0.01))
		h.fire[i].position.y = tall * 0.5 + 0.05
		h.fire[i].rotation.y = h.age * 1.5 + i
	h.wait -= delta
	if h.wait <= 0.0 and h.age < h.life - 1.0:
		h.wait = 0.9
		fx.ring(h.node.position + Vector3.UP * 0.08, h.radius, Color(1.0, 0.70, 0.36, 0.35), 1.4)
		fx.puff(h.node.position + Vector3.UP * 0.7, 5, 0.6, 0.05, Color(1.0, 0.72, 0.3), 1.6, 0.25, 1.2)
	return h.age < h.life


## One clear note. The rings go out as far as it is heard.
func bell(at: Vector3, reach: float) -> void:
	for i in 3:
		fx.ring(at + Vector3.UP * (0.3 + 0.6 * i), reach * (1.0 - 0.22 * i), Color(1.0, 0.90, 0.66, 0.9 - 0.2 * i), 0.8 + 0.2 * i)
	fx.puff(at + Vector3.UP * 1.6, 18, 5.0, 0.16, Color(1.0, 0.94, 0.78), 0.3, 0.6, 0.8)
	sound.play("bell", at, 6.0, 1.9)


func thunder(at: Vector3) -> void:
	fx.ring(at, 7.5, Color(0.85, 0.95, 1.0, 1.0), 0.5)
	fx.puff(at + Vector3.UP * 0.2, 60, 11.0, 0.7, Color(0.96, 0.97, 1.0), 0.25, 1.4, 1.2)
	break_up(at + Vector3.UP * 0.2, [SNOW, SNOW, ICE], 22, 8.0, 0.2, Vector3.ZERO, 7.0)
	mark(at, 6.0, 1)
	mark(at, 2.4, 2)
	sound.play("breach", at, 4.0, 1.5)


## The warden's ring. It is drawn exactly where the host has it, because people jump over it.
func wave(at: Vector3) -> void:
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_colors = true
	multi.mesh = _chunk()
	multi.instance_count = 54
	var node := MultiMeshInstance3D.new()
	node.multimesh = multi
	node.material_override = _paint
	node.custom_aabb = AABB(Vector3.ONE * -14.0 + at, Vector3.ONE * 28.0)
	add_child(node)
	for i in 54:
		multi.set_instance_color(i, (ICE if i % 3 else SNOW).srgb_to_linear())
	_waves.append({"node": node, "multi": multi, "at": at, "r": 0.6})
	mark(at, 3.2, 1)
	mark(at, 1.6, 2)
	fx.puff(at + Vector3.UP * 0.2, 26, 6.0, 0.5, Color(0.92, 0.96, 1.0), 0.4, 0.6, 0.9)
	sound.play("breach", at, 2.0, 1.8)


func _step_wave(w: Dictionary, delta: float) -> bool:
	w.r += 9.0 * delta
	var space := get_world_3d().direct_space_state
	for i in 54:
		var a := i * TAU / 54.0 + 0.05 * sin(i * 7.0)
		var out := Vector3(sin(a), 0, cos(a))
		var p: Vector3 = w.at + out * (w.r + 0.12 * sin(i * 3.0))
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * 2.0, p + Vector3.DOWN * 2.5, Config.LAYER_WORLD))
		var tall := (0.55 + 0.25 * sin(i * 5.3)) * smoothstep(11.4, 9.5, w.r)
		if hit.is_empty():
			tall = 0.0001
		else:
			p = hit.position
		w.multi.set_instance_transform(i, Transform3D(Basis(Vector3.UP, a) * Basis(Vector3.RIGHT, 0.5) * Basis.from_scale(Vector3(0.42, maxf(tall, 0.0001), 0.42)), p))
	return w.r < 11.2


# --- every frame --------------------------------------------------------------------------------------------------

func update(delta: float, tick: float) -> void:
	_clock += delta
	_stain_paint.set_shader_parameter("clock", _clock)
	for id: int in _bolts.keys():
		if not _fly(_bolts[id], delta):
			_drop(_bolts[id])
			_bolts.erase(id)
	for b in _mine.duplicate():
		if not _fly(b, delta):
			_drop(b)
			_mine.erase(b)
	_step_shards(delta)
	_step_chunks(delta)
	for l in _loose:
		if l.still:
			continue
		var node: Node3D = l.node
		var k := 1.0 - exp(-14.0 * delta)
		node.position = node.position.lerp(l.pos, k)
		node.quaternion = node.quaternion.slerp(l.turn, k)
		l.still = node.position.distance_squared_to(l.pos) < 0.00001
	for id: int in _helpers.keys():
		var h: Dictionary = _helpers[id]
		var now: Array = h.track.at(tick)
		if now.is_empty() or tick - h.track.samples[-1][0] > 60.0:
			h.node.queue_free()
			_helpers.erase(id)
			continue
		h.node.position = now[0]
		if h.kind == "double":
			(h.node as Avatar).drive(delta, (h.node as Avatar).likeness(now[3], now[1]))
			continue
		h.node.rotation.y = now[1]
		if now[2][0] != h.act:
			h.act = now[2][0]
			var anim: AnimationPlayer = h.node.find_children("*", "AnimationPlayer", true, false)[0]
			var clip: String = ["idle", "run", "leap", "howl"][h.act]
			for other: String in [clip, "run", "idle"]:
				if anim.has_animation(other):
					anim.play(other, 0.12)
					break
			if h.act == 2:
				sound.play("growl", now[0], 2.0)
			elif h.act == 3:
				sound.play("howl", now[0], 6.0)
	for l: Dictionary in _lenses.values():
		l.age += delta
		var grown := smoothstep(0.0, 0.5, l.age)
		l.node.scale = Vector3.ONE * maxf(grown, 0.01)
		l.node.rotation = Vector3(0.35 * sin(l.age * 0.9), l.age * 1.1, 0.0)
	for a in _air.duplicate():
		a[3] -= delta
		((a[4] as MultiMeshInstance3D).material_override as ShaderMaterial).set_shader_parameter("strength", clampf(a[3], 0.0, 1.0))
		if a[3] <= 0.0:
			a[4].queue_free()
			_air.erase(a)
	for h in _hearths.duplicate():
		if not _step_hearth(h, delta):
			h.node.queue_free()
			_hearths.erase(h)
	for w in _waves.duplicate():
		if not _step_wave(w, delta):
			w.node.queue_free()
			_waves.erase(w)
