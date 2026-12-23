class_name Trove
extends Node3D
## The chests as they are seen: the box in the snow, what is being done to it, the lid that gives way. What is in them only the host knows.

## What stands there when somebody comes near: how it is shut, and a word about what might open it.
const HOW := ["Frozen shut: warm it, or force it", "Locked: break it, or force it", "Runes on the lid: use Echo Sight, or force it", "It hums: open it together, or cool it"]
const KNOWS := ["Frozen shut: you can thaw it quietly", "Locked: you can pick the lock", "Runes on the lid: you can read them", "It hums: it trusts you"]
const DOING := ["", "Opening it quietly", "Forcing it. Everyone can hear that", "It takes two to open", "The ice is melting", "It is giving way"]
const SEALS := ["Ice", "Lock", "Runes", "Hum"]  # what lies on the lid while it is shut, by how it is shut
const SHOWN := 3.0  # seconds the marks of a blow stay up

var chests := {}  # id -> {node, lid, body, pos, how, state, open, glow, way, share, rate, by, age}
var me := -1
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
	chests.clear()
	place(rows)


func place(rows: Array) -> void:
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
		chests[r[0]] = {"node": node, "lid": node.find_child("Lid", true, false), "body": body, "glow": glow, "pos": at, "how": int(r[5]), "state": int(r[6]), "open": 1.0 if int(r[6]) > 0 else 0.0,
			"way": 0, "share": 0.0, "rate": 0.0, "by": -1, "age": 0.0}
		_seal(chests[r[0]], int(r[6]) == 0)


## Shows how it is shut, or nothing once it isn't.
func _seal(c: Dictionary, shut: bool) -> void:
	for i in SEALS.size():
		var part: Node3D = (c.node as Node3D).find_child(SEALS[i], true, false)
		if part != null:
			part.visible = shut and i == c.how


## Somebody is at it, or something works on it: `way` as in Hoard, how far along, and the seconds the rest takes.
func at(id: String, way: int, share: float, seconds: float, by: int) -> void:
	if not chests.has(id):
		return
	var c: Dictionary = chests[id]
	c.merge({"way": way, "share": share, "rate": (1.0 - share) / seconds if seconds > 0.0 else 0.0, "by": by, "age": 0.0}, true)
	match way:
		1, 3:
			_sound.play("stone", c.pos, -12.0, 1.7)
		2:
			_sound.play("thunk", c.pos, 0.0, 0.8)
		5:
			_fx.puff(c.pos + Vector3.UP * 0.5, 7, 1.6, 0.2)
			_sound.play("shatter" if c.how == 0 else "thunk", c.pos, -4.0, 1.1)


func opened(id: String, quiet: bool) -> void:
	if not chests.has(id):
		return
	var c: Dictionary = chests[id]
	c.state = 1
	c.way = 0
	_seal(c, false)
	_fx.puff(c.pos + Vector3.UP * 0.5, 16, 1.4, 0.35)
	if quiet:
		_sound.play("bell", c.pos, -8.0, 1.2)
	else:
		_sound.play("thunk", c.pos, 2.0, 0.6)
	_sound.play("clue", c.pos, -4.0, 0.8)


func emptied(id: String, left: bool) -> void:
	if chests.has(id):
		chests[id].state = 1 if left else 2


func nearest(feet: Vector3) -> String:
	var best := ""
	var reach := 2.6
	for id: String in chests:
		if chests[id].state in [0, 1] and (chests[id].by < 0 or chests[id].by != me):
			var d: float = feet.distance_to(chests[id].pos)
			if d < reach:
				reach = d
				best = id
	return best


## `opens` is the kind this player opens quietly.
func prompt_for(id: String, opens: int) -> String:
	var c: Dictionary = chests[id]
	if c.state == 1:
		return "Look inside"
	if c.by >= 0:
		return "Lend a hand"
	return KNOWS[c.how] if c.how == opens else HOW[c.how]


## What to write over chests somebody is busy with: [where, words, 0..1].
func busy() -> Array:
	var out := []
	for id: String in chests:
		var c: Dictionary = chests[id]
		if c.way > 0:
			out.append([c.pos + Vector3.UP * 0.95, DOING[c.way], minf(c.share + c.rate * c.age, 1.0)])
	return out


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
		c.age += delta
		if c.way == 5 and c.age > SHOWN:
			c.way = 0
		c.open = move_toward(c.open, 1.0 if c.state > 0 else 0.0, delta * 1.8)
		if c.lid != null:
			var swing: float = c.open * c.open * (3.0 - 2.0 * c.open)
			c.lid.rotation.x = -1.85 * swing - (0.05 * absf(sin(_clock * 17.0)) if c.way == 2 else (0.02 * absf(sin(_clock * 5.0)) if c.way in [1, 3] else 0.0))
		var near: float = camera.global_position.distance_to(c.pos)
		c.glow.visible = c.state == 1 and near < 60.0
		if c.glow.visible:
			c.glow.global_basis = camera.global_basis
			(c.glow.material_override as ShaderMaterial).set_shader_parameter("strength", 0.55 * c.open * (0.85 + 0.15 * sin(_clock * 2.3)))
