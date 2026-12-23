class_name Trove
extends Node3D
## The chests as they are seen: the box in the snow, the die that turns above it, the lid that gives way. What is in them only the host knows.

const TURN := 1.55  # seconds the die is in the air; the host waits a little longer
const HOW := ["Frozen shut", "Locked", "Runes on the lid", "It hums when touched"]
const TRAIT := ["Might", "Grace", "Wits", "Spirit"]

var chests := {}  # id -> {node, lid, body, pos, how, state, open, glow}
var rolls: Array[Dictionary] = []  # {chest, die, bonus, dc, good, age, node, mine}
var _fx: Fx
var _sound: Sound
var _clock := 0.0


func setup(fx: Fx, sound: Sound) -> void:
	_fx = fx
	_sound = sound


## `rows` as the host lists them: [id, x, y, z, yaw, how, 0 shut / 1 something left in it / 2 empty].
func reset(rows: Array) -> void:
	for id: String in chests:
		chests[id].node.queue_free()
		chests[id].body.queue_free()
	for r in rolls:
		r.node.queue_free()
	chests.clear()
	rolls.clear()
	for r: Array in rows:
		var at := Vector3(r[1], r[2], r[3])
		var body := Kit.chest_body(at, r[4])
		add_child(body)
		var node: Node3D = (load(Avatar.RIG % "chest") as PackedScene).instantiate()
		for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
			mesh.material_override = load("res://assets/materials/character.tres")
			mesh.visibility_range_end = 90.0
		add_child(node)
		node.position = at
		node.rotation.y = r[4]
		var glow := MeshInstance3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2.ONE * 1.9
		glow.mesh = quad
		var paint := ShaderMaterial.new()
		paint.shader = load("res://assets/materials/glow.gdshader")
		paint.set_shader_parameter("colour", Color(1.0, 0.74, 0.36))
		paint.set_shader_parameter("strength", 0.0)
		glow.material_override = paint
		glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(glow)
		glow.position = at + Vector3.UP * 0.45
		chests[r[0]] = {"node": node, "lid": node.find_child("Lid", true, false), "body": body, "glow": glow, "pos": at, "how": int(r[5]), "state": int(r[6]), "open": 1.0 if int(r[6]) > 0 else 0.0}


func roll(id: String, die: int, bonus: int, dc: int, good: bool, mine: bool) -> void:
	if not chests.has(id):
		return
	var node: Node3D = (load(Avatar.RIG % "d20") as PackedScene).instantiate()
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = load("res://assets/materials/character.tres")
	add_child(node)
	node.scale = Vector3.ONE * 4.2
	rolls.append({"chest": id, "die": die, "bonus": bonus, "dc": dc, "good": good, "how": chests[id].how, "age": 0.0, "node": node, "mine": mine, "told": false})
	chests[id].state = -1
	_sound.play("throw", chests[id].pos, -6.0, 1.5)


func opened(id: String) -> void:
	if not chests.has(id):
		return
	chests[id].state = 1
	_fx.puff(chests[id].pos + Vector3.UP * 0.5, 16, 1.4, 0.35)
	_sound.play("thunk", chests[id].pos, 2.0, 0.6)
	_sound.play("clue", chests[id].pos, -4.0, 0.8)


func emptied(id: String, left: bool) -> void:
	if chests.has(id):
		chests[id].state = 1 if left else 2


func nearest(feet: Vector3) -> String:
	var best := ""
	var reach := 2.6
	for id: String in chests:
		if chests[id].state in [0, 1]:
			var d: float = feet.distance_to(chests[id].pos)
			if d < reach:
				reach = d
				best = id
	return best


func prompt_for(id: String) -> String:
	return "Look inside" if chests[id].state == 1 else "%s: %s. %s" % [tr(HOW[chests[id].how]), tr(TRAIT[chests[id].how]), tr("Try it")]


## The chest an Old Compass points at.
func closest_shut(from: Vector3) -> Vector3:
	var best := Vector3.INF
	for id: String in chests:
		if chests[id].state == 0 and (best == Vector3.INF or from.distance_to(chests[id].pos) < from.distance_to(best)):
			best = chests[id].pos
	return best


func update(delta: float, camera: Camera3D) -> void:
	_clock += delta
	for id: String in chests:
		var c: Dictionary = chests[id]
		c.open = move_toward(c.open, 1.0 if c.state > 0 else 0.0, delta * 1.8)
		if c.lid != null:
			var swing: float = c.open * c.open * (3.0 - 2.0 * c.open)
			c.lid.rotation.x = -1.85 * swing - (0.05 * absf(sin(_clock * 17.0)) if c.state == -1 and not _turning(id) else 0.0)
		var near: float = camera.global_position.distance_to(c.pos)
		c.glow.visible = c.state == 1 and near < 60.0
		if c.glow.visible:
			c.glow.global_basis = camera.global_basis
			(c.glow.material_override as ShaderMaterial).set_shader_parameter("strength", 0.55 * c.open * (0.85 + 0.15 * sin(_clock * 2.3)))
	for r in rolls.duplicate():
		r.age += delta
		var at: Vector3 = chests[r.chest].pos
		var t := clampf(r.age / TURN, 0.0, 1.0)
		var left := (1.0 - t) * (1.0 - t)
		r.node.position = at + Vector3.UP * (1.25 + 0.55 * sin(t * PI) + 0.12 * absf(sin(t * 14.0)) * (1.0 - t))
		r.node.rotation = Vector3(left * 23.0, left * 17.0 + _clock * 0.4 * t, left * 11.0)
		if t >= 1.0 and not r.told:
			r.told = true
			_fx.puff(r.node.position, 8 if r.good else 4, 0.9, 0.2)
			_sound.play("bell" if r.good else "stone", at, -4.0, 1.2 if r.good else 0.8)
		if r.age > TURN + 2.4:
			r.node.queue_free()
			rolls.erase(r)


func _turning(id: String) -> bool:
	return rolls.any(func(r: Dictionary) -> bool: return r.chest == id and r.age < TURN)
