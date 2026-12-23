class_name Ritual
extends Node3D
## The bell stones on the lake and the threads that hold the First. The host decides all of it (`First`); this shows it and says it.

const COLD := Color(0.42, 0.95, 0.88)
const WARM := Color(1.0, 0.74, 0.36)

enum { QUIET, UP, KNEELING, OVER }

var fx: Fx
var sound: Sound
var magic: Magic
var creatures: Creatures
var state := QUIET
var left := 0.0  # seconds on its knees
var hush := 0.0
var turn := -1  # the stone that is taking hold; the others wait for it
var hand := 0.0
var holder := -1
var stones: Array[Dictionary] = []  # {pos, node, mark, halo, struck, bound, taken, glow, threads}
var _age := 0.0


func setup(world: WorldBuilder.World, effects: Fx, sounds: Sound, powers: Magic, beasts: Creatures) -> void:
	fx = effects
	sound = sounds
	magic = powers
	creatures = beasts
	for i in Rite.STONES:
		var stone := {"pos": Rite.stone_at(world, i), "node": null, "mark": null, "halo": null, "struck": false, "bound": false, "taken": 0.0, "glow": 0.0, "threads": []}
		if i < world.bell_stones.size():
			stone.node = world.bell_stones[i]
			var mark := StandardMaterial3D.new()
			mark.albedo_color = Color(0.10, 0.16, 0.20)
			mark.emission_enabled = true
			mark.emission = COLD
			mark.emission_energy_multiplier = 0.0
			mark.roughness = 0.6
			for cut in (stone.node as Node3D).find_children("Channels*", "MeshInstance3D", true, false):
				(cut as MeshInstance3D).material_override = mark
			stone.mark = mark
			stone.halo = _halo(stone.pos + Vector3.UP * 1.5)
		stones.append(stone)


func _halo(at: Vector3) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * 5.0
	node.mesh = quad
	var glow := ShaderMaterial.new()
	glow.shader = load("res://assets/materials/glow.gdshader")
	glow.set_shader_parameter("colour", Color(COLD, 0.34))
	node.material_override = glow
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.position = at
	node.visible = false
	add_child(node)
	return node


func reset(now: Dictionary) -> void:
	state = int(now.get("state", QUIET))
	left = float(now.get("left", 0.0))
	hush = 0.0
	hand = 0.0
	holder = -1
	for i in stones.size():
		_loosen(i)
		stones[i].struck = false
		stones[i].taken = 0.0
	for i: Variant in now.get("struck", []):
		stones[int(i)].struck = true
	for i: Variant in now.get("bound", []):
		_bind(int(i))


func held() -> int:
	return stones.filter(func(s: Dictionary) -> bool: return s.bound).size()


func body() -> Titan:
	for h: Dictionary in creatures.hostiles.values():
		if h.kind == "first":
			return h.avatar
	return null


## What the party has to do right now, in place of the story's own line, or "".
func line() -> String:
	match state:
		UP:
			return tr("Three stones have to hold it, one after another. It goes to whatever is loudest. Held by %d of 3") % held()
		KNEELING:
			return tr("It kneels, for %d seconds. All stand still beside it, or one keeps a hand on its stone, or you break it") % ceili(left)
	return ""


## The stone somebody could strike from here, or -1.
func nearest(at: Vector3) -> int:
	if state in [KNEELING, OVER]:
		return -1
	for i in stones.size():
		if not stones[i].bound and not stones[i].struck and at.distance_to(stones[i].pos) < 3.0:
			return i
	return -1


func beside(at: Vector3) -> bool:
	var it := body()
	return state == KNEELING and it != null and Vector2(at.x - it.position.x, at.z - it.position.z).length() < 3.8


func top(i: int) -> Vector3:
	return stones[i].pos + Vector3.UP * 2.3


## One event from the host. Returns what to say about it.
func heard(e: Array, me: int, called: Callable) -> String:
	match e[1]:
		"ring":
			var i := int(e[2])
			stones[i].struck = true
			stones[i].taken = 0.0
			fx.ring(stones[i].pos, 9.0, Color(COLD, 0.7), 1.2)
			sound.play("bell", top(i), 8.0, 0.62)
			return tr("Stay beside it, and be quiet") if int(e[3]) == me else ""
		"wake":
			state = UP
			var it := body()
			if it != null:
				sound.play("ice_creak", it.position + Vector3.UP * 3.0, 16.0, 0.42)
				sound.play("wake", it.position + Vector3.UP * 3.0, 14.0, 0.5)
				fx.puff(it.position + Vector3.UP * 2.0, 60, 4.0, 0.5, Color(0.92, 0.96, 1.0), 0.5, 0.4, 2.0)
			return tr("The First has heard that")
		"hold":
			turn = int(e[2])
			stones[turn].struck = true
			stones[turn].taken = e[3]
		"bound":
			_bind(int(e[2]))
			sound.play("seal", top(int(e[2])), 8.0, 0.8)
			fx.ring(stones[int(e[2])].pos, 5.0, Color(WARM, 0.8), 0.8)
			return tr("A thread holds it. %d of 3") % int(e[3]) if int(e[3]) < 3 else ""
		"loose":
			var i := int(e[2])
			var was: bool = stones[i].bound
			_loosen(i)
			stones[i].struck = false
			stones[i].taken = 0.0
			sound.play("snap", top(i), 8.0, 0.7)
			return tr("It has pulled a thread out") if was else ""
		"kneel":
			state = KNEELING
			left = float(e[2])
			hush = 0.0
			var it := body()
			if it != null:
				sound.play("down", it.position, 14.0, 0.45)
				fx.ring(it.position, 16.0, Color(COLD, 0.6), 1.8)
			return tr("It kneels. Now you choose")
		"rise":
			state = UP
			return tr("You waited too long. It rises")
		"hush":
			hush = e[2]
		"hand":
			var before := holder
			holder = int(e[2])
			hand = e[3]
			if holder >= 0 and before != holder:
				return tr("You have a hand on its stone. Let go, or stay for good") if holder == me else tr("%s has a hand on its stone") % called.call(holder)
		"quiet":
			reset({})
			return tr("It has gone back to listening")
		"end":
			state = OVER
			var it := body()
			if it != null and e[2] != "broken":
				sound.play("bell", it.position + Vector3.UP * 2.0, 12.0, 0.4)
				fx.ring(it.position, 40.0, Color(WARM if e[2] == "listen" else COLD, 0.5), 4.0)
			elif it != null:
				sound.play("shatter", it.position, 16.0, 0.4)
				sound.play("horn", it.position + Vector3.UP * 6.0, 16.0, 0.55)
			for i in stones.size():
				_loosen(i)
	return ""


## What is going on at a place, for the HUD: [where, words, how far].
func busy() -> Array:
	var out := []
	for i in stones.size():
		if stones[i].struck and not stones[i].bound:
			out.append([top(i), "Taking hold" if i == turn or turn < 0 or stones[turn].bound or not stones[turn].struck else "Waits its turn", stones[i].taken])
	var it := body()
	if state == KNEELING and it != null:
		if holder >= 0:
			out.append([it.position + Vector3.UP * 2.6, "Listening", hand])
		elif hush > 0.0:
			out.append([it.position + Vector3.UP * 2.6, "Be still", hush])
	return out


func _bind(i: int) -> void:
	stones[i].bound = true
	stones[i].struck = true
	if stones[i].threads.is_empty() and stones[i].node != null:
		stones[i].threads = [magic.ribbon(0.5, Color(0.30, 0.95, 0.80), Color(0.52, 0.45, 1.0)), magic.ribbon(0.26, Color(0.95, 0.80, 0.42), Color(0.42, 0.90, 0.95))]
		stones[i].age = 0.0


func _loosen(i: int) -> void:
	for r: MeshInstance3D in stones[i].threads:
		r.queue_free()
	stones[i].threads = []
	stones[i].bound = false


func update(delta: float) -> void:
	_age += delta
	if state == KNEELING:
		left = maxf(left - delta, 0.0)
	var it := body()
	var eye := get_viewport().get_camera_3d()
	for i in stones.size():
		var s := stones[i]
		if s.node == null:
			continue
		var want: float = 1.0 if s.bound else (0.35 + 0.65 * float(s.taken) + 0.15 * sin(_age * 7.0) if s.struck else (0.16 + 0.10 * sin(_age * 1.3 + i) if state != QUIET else 0.0))
		s.glow = lerpf(s.glow, want, 1.0 - exp(-4.0 * delta))
		(s.mark as StandardMaterial3D).emission_energy_multiplier = s.glow * 3.2
		var halo: MeshInstance3D = s.halo
		halo.visible = s.glow > 0.02
		if halo.visible and eye != null:
			halo.global_basis = eye.global_basis.scaled(Vector3.ONE * (0.6 + 0.6 * s.glow))
		if not s.threads.is_empty() and it != null:
			s.age += delta
			for k in s.threads.size():
				var m: ShaderMaterial = s.threads[k].material_override
				m.set_shader_parameter("from_point", top(i))
				m.set_shader_parameter("to_point", it.throat())
				m.set_shader_parameter("wave", 0.5 + 0.5 * k)
				m.set_shader_parameter("reach", smoothstep(0.0, 0.8, s.age))
