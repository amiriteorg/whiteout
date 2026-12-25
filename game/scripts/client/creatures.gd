class_name Creatures
extends Node3D
## Shows the hostiles and wildlife the server reports. Nothing here decides anything.

signal hostile_state(id: int, kind: String, state: int, at: Vector3)

signal came(kind: String, at: Vector3)  # a spirit steps out of the snow, or back into it

const HOSTILE_VIEW := 105.0
const GIANT_VIEW := 420.0  # the First: a shape on the ice from anywhere round the lake
const ANIMAL_VIEW := 140.0
const WILDLIFE := "res://assets/models/wildlife/%s.glb"
const CREATURE := "res://assets/models/creatures/%s.glb"
const IK_RANGE := 26.0
## Where the hips of a rider go on those without a bone `seat`: the bone they move with, and how far from it.
const SADDLES := {"reindeer": ["spine", Vector3(0, 0.40, 0.05)], "musk_ox": ["spine", Vector3(0, 0.74, 0.02)], "manta": ["seat", Vector3(0, 0.35, 0)]}  # those without a seat of their own, or with one a little too deep
const CLIPS := {
	Animal.State.IDLE: "idle", Animal.State.GRAZE: "graze", Animal.State.WALK: "walk", Animal.State.RUN: "run", Animal.State.LOOK: "look",
	Animal.State.FLY: "fly", Animal.State.SOAR: "soar", Animal.State.PERCH: "perch", Animal.State.HOWL: "howl", Animal.State.BOW: "bow",
	Animal.State.CROUCH: "crouch", Animal.State.PROWL: "prowl", Animal.State.LEAP: "leap", Animal.State.STAND: "stand", Animal.State.RISE: "rise",
	Animal.State.BLOCK: "block", Animal.State.SLAM: "slam", Animal.State.RUBBLE: "rubble", Animal.State.SWIM: "swim", Animal.State.BREACH: "breach",
	Animal.State.VANISH: "vanish", Animal.State.DRIFT: "drift", Animal.State.GLIDE: "glide", Animal.State.STAMP: "stamp", Animal.State.GROWL: "growl",
	Animal.State.DIVE: "dive", Animal.State.HIDDEN: "idle", Animal.State.RIDDEN: "idle", Animal.State.BITE: "bite", Animal.State.LIMP: "walk",
}
const FALLBACK := {"graze": "sniff", "howl": "idle", "look": "bend", "bend": "idle", "sniff": "idle", "walk": "hop", "hop": "idle", "vanish": "fade", "fade": "idle",
	"growl": "idle", "block": "stand", "stamp": "idle", "prowl": "stalk", "stalk": "walk", "crouch": "lie", "lie": "idle", "perch": "idle", "dive": "soar", "glide": "fly", "soar": "fly", "leap": "jump",
	"jump": "run", "bow": "graze", "bite": "strike", "strike": "growl", "rise": "stand", "slam": "block", "rubble": "stand"}
const ONCE := ["look", "jump", "land", "bow", "rear", "ruffle", "takeoff", "turn", "beckon", "vanish", "leap", "open", "fade", "bend", "rise", "block", "slam",
	"settle", "breach", "howl", "stamp", "hop", "bite"]
const GHOSTLY := ["ribbon_fox", "spirit_wolf", "lynx"]  # they come out of the snow and go back into it

## What a Still One's newer moves look like: clip, seconds. Avatar falls back to what the model has.
const POSES := {
	Hostile.State.STAGGER: [[0.0, "stagger", 1.0]], Hostile.State.FLOORED: [[0.0, "knockdown", 1.0], [0.8, "get_up", 1.0]], Hostile.State.CROUCH: [[0.0, "lunge", 1.0]],
	Hostile.State.LEAP: [[0.0, "lunge", 0.8]], Hostile.State.SECOND: [[0.0, "cut_b", 0.75]], Hostile.State.FAN: [[0.0, "fan", 1.0]], Hostile.State.SLAM: [[0.0, "ground_slam", 1.0]],
	Hostile.State.HORN: [[0.0, "horn", 1.0]], Hostile.State.THROW: [[0.0, "throw", 1.0]], Hostile.State.WAKE: [[0.0, "wake", 1.0]],
}
const CUT := [[0.0, "windup", 1.0], [0.35, "cut_a", 1.0]]  # a sentinel's blow: raised first, then the cut, which lands when the host says it does
const SNOWED := [Hostile.State.STILL, Hostile.State.STALK, Hostile.State.SEARCH, Hostile.State.HUSHED, Hostile.State.WAKE, Hostile.State.DOWN]  # what it may be with its snow still on
## The light each kind gives off after dark (`moonlit` in figure.gdshader, which fades it in). Still Ones, the First and the Gaunt are not in it.
const MOON := Color(0.42, 0.62, 1.0, 0.9)
const PEARL := Color(0.84, 0.82, 1.0, 0.9)
const AURORA := Color(0.30, 0.78, 0.58, 0.65)
const OWN_LIGHT := {
	"reindeer": MOON, "reindeer_cow": MOON, "elk": MOON, "musk_ox": MOON, "fox": Color(0.98, 0.50, 0.22, 0.95), "wolf": Color(0.36, 0.76, 0.90, 0.9),
	"hare": PEARL, "owl": PEARL, "snowy_owl": PEARL, "ptarmigan": PEARL, "stoat": PEARL, "snow_leopard": PEARL, "eagle": PEARL, "raven": Color(0.56, 0.52, 0.88, 0.8),
}
const STRIDE := 1.1  # metres between two prints of theirs
const SMALL := 0.78  # a frostling is a Still One that never got big
const GAITS := {"frostling": {"stalk": 6.4 * SMALL, "chase": 5.2 * SMALL}, "sentinel": {"stalk": 6.4, "chase": 5.2}, "warden": {"stalk": 2.2, "chase": 2.6}}  # metres a second the clips were made for

signal frosted(at: Vector3)
signal stepped(at: Vector3, facing: float, side: float)  # a Still One's foot, whether anybody is looking or not
signal cracked(at: Vector3)  # a neck of ice, turning

var _heeds := 0.0
var _heeds_for := 0.0
var _heeds_at := Vector3.ZERO
var hostiles := {}  # id -> {kind, track, avatar, state, hp}
var animals := {}  # id -> {kind, track, node, anim, clip}
static var _hide: ShaderMaterial
static var _coats := {}  # picture -> hide with that picture on it


## What beasts and Still Ones are painted with. A material of their own, so that the blood on them can be switched off (see `drain`).
static func hide_of() -> ShaderMaterial:
	if _hide == null:
		_hide = (load("res://assets/materials/character.tres") as ShaderMaterial).duplicate()
	return _hide


## The hide, with the model's own picture on it where it has one (as Avatar.paint does for people).
static func coat(mesh: MeshInstance3D) -> ShaderMaterial:
	var own := mesh.mesh.surface_get_material(0) as BaseMaterial3D
	if own == null or own.albedo_texture == null:
		return hide_of()
	if not _coats.has(own.albedo_texture):
		var m: ShaderMaterial = hide_of().duplicate()
		m.set_shader_parameter("painted", own.albedo_texture)
		m.set_shader_parameter("grain", 0.0)
		_coats[own.albedo_texture] = m
	return _coats[own.albedo_texture]


static func drain(on: bool) -> void:
	for m: ShaderMaterial in [hide_of()] + _coats.values():
		m.set_shader_parameter("drained", float(on))


func reset(hostile_list: Array, fauna: Array) -> void:
	for h: Dictionary in hostiles.values():
		h.avatar.queue_free()
	for a: Dictionary in animals.values():
		a.node.queue_free()
	hostiles.clear()
	animals.clear()
	for h: Array in hostile_list:
		var avatar: Avatar = Titan.rise(h[1]) if h[1] in ["first", "drifter"] else Avatar.create("sentinel" if h[1] == "frostling" else h[1], false)
		if h[1] == "frostling":
			avatar.scale = Vector3.ONE * SMALL
		avatar.visible = false
		avatar.wear(hide_of())
		add_child(avatar)
		hostiles[int(h[0])] = {"kind": h[1], "track": Track.new(), "avatar": avatar, "state": -1, "hp": 100.0, "fade": 0.0, "clock": 0.0}
	for f: Array in fauna:
		_add_animal(int(f[0]), f[1])


func _add_animal(id: int, kind: String) -> void:
	var path := CREATURE % kind if ResourceLoader.exists(CREATURE % kind) else WILDLIFE % kind
	if not ResourceLoader.exists(path):
		return
	var node: Node3D = (load(path) as PackedScene).instantiate()
	add_child(node)
	node.visible = false
	node.process_mode = Node.PROCESS_MODE_DISABLED
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = coat(mesh)
		mesh.set_instance_shader_parameter(&"moonlit", OWN_LIGHT.get(kind, AURORA))
	var anim: AnimationPlayer = node.find_children("*", "AnimationPlayer", true, false)[0]
	for clip in anim.get_animation_list():
		anim.get_animation(clip).loop_mode = Animation.LOOP_NONE if String(clip) in ONCE or kind == "bear" and String(clip) in ["stand", "strike"] else Animation.LOOP_LINEAR
	if SADDLES.has(kind):
		node.set_meta(&"saddle", SADDLES[kind])
	# Individuals differ a little in size so a herd doesn't look stamped.
	if Animal.SPECS.has(kind):
		node.scale = Vector3.ONE * (0.92 + 0.16 * fmod(id * 0.37, 1.0))
	var spec: Dictionary = Spirit.KINDS.get(kind, Animal.SPECS.get(kind, {}))
	var skeletons := node.find_children("*", "Skeleton3D", true, false)
	var footing: Footing = null
	if not skeletons.is_empty() and not kind in ["raven", "eagle", "manta", "serpent", "wisp", "ptarmigan", "snowy_owl"]:
		footing = Footing.attach(skeletons[0], node, spec.get("size", 1.0))
	animals[id] = {"id": id, "kind": kind, "track": Track.new(), "node": node, "anim": anim, "clip": "", "footing": footing, "spec": spec, "tilt": 0.0, "bank": 0.0,
		"state": -1, "rider": -1}


func snapshot(tick: float, npcs: Array, fauna: Variant) -> void:
	for n: Array in npcs:
		var h: Variant = hostiles.get(int(n[0]))
		if h != null:
			h.track.push(tick, Vector3(n[1], n[2], n[3]), n[4], [int(n[5]), int(n[6]), int(n[7])])
	if fauna is Array:
		for f: Array in fauna:
			var a: Variant = animals.get(int(f[0]))
			if a != null:
				a.track.push(tick, Vector3(f[1], f[2], f[3]), f[4], [int(f[5])])


## Every Still One in sight turns its head: first to where the sound came from, then to whoever is looking. The body stays as it stood.
func heed(at: Vector3, seconds: float) -> void:
	_heeds = seconds
	_heeds_for = seconds
	_heeds_at = at


func _turn_head(h: Dictionary, delta: float, yaw: float) -> bool:
	var on: bool = _heeds > 0.0 and h.state == Hostile.State.STILL and _watcher != Vector3.INF
	if not h.has("wring"):
		if not on:
			return false
		h.wring = Stalker.Wring.on(h.avatar.skeleton)
		h.wring.full = 0.0
	var w: Stalker.Wring = h.wring
	if on:
		var to: Vector3 = (_heeds_at if _heeds_for - _heeds < 5.0 else _watcher) - h.avatar.position
		w.full = rotate_toward(w.full, angle_difference(yaw, atan2(to.x, to.z)), delta * 0.9)
	var was := w.turn
	w.advance(delta, 1.0 if on else 0.0, false)
	if on and int(was * 4.0) != int(w.turn * 4.0):
		cracked.emit(h.avatar.position + Vector3.UP * 1.7)
	return on or w.turn > 0.0


func update(delta: float, tick: float, eye: Vector3, watcher := Vector3.INF) -> void:
	_watcher = watcher
	_tick = tick
	_heeds = maxf(_heeds - delta, 0.0)
	for id: int in hostiles:
		_update_hostile(id, hostiles[id], delta, tick, eye)
		_part(hostiles[id], eye)
	for a: Dictionary in animals.values():
		_update_animal(a, delta, tick, eye)


## Whoever stands between the eye and the hero is drawn in dots, or an attacker from behind would hide the one it attacks.
func _part(h: Dictionary, eye: Vector3) -> void:
	var thin := false
	if h.avatar.visible and _watcher != Vector3.INF and not h.avatar is Titan:
		var line := _watcher - eye
		var way := line.length_squared()
		if way > 0.5 and way < 400.0:
			var middle: Vector3 = h.avatar.position + Vector3.UP * 1.2
			var along := (middle - eye).dot(line) / way
			thin = along > -0.15 and along < 0.86 and (eye + line * along).distance_to(middle) < (1.15 if h.get("thin", false) else 0.95)
	if thin == h.get("thin", false):
		return
	h.thin = thin
	for mesh: MeshInstance3D in h.avatar.find_children("*", "MeshInstance3D", true, false):
		if thin and mesh.material_override is ShaderMaterial:
			mesh.set_meta(&"whole", mesh.material_override)
			mesh.material_override = thinned(mesh.material_override)
		elif not thin and mesh.has_meta(&"whole"):
			mesh.material_override = mesh.get_meta(&"whole")
			mesh.remove_meta(&"whole")


static var _thin_shaders := {}
static var _thin_paints := {}


## The same paint with three dots of four left out. Only what stands in the way wears it: a shader that leaves out dots costs a phone more.
static func thinned(paint: ShaderMaterial) -> ShaderMaterial:
	if not _thin_paints.has(paint):
		if not _thin_shaders.has(paint.shader):
			var shader := Shader.new()
			var folder := paint.shader.resource_path.get_base_dir() + "/"
			shader.code = paint.shader.code.replace('#include "', '#include "' + folder).replace("void fragment() {",
				"void fragment() {\n\tif (mod(floor(FRAGCOORD.x), 2.0) + mod(floor(FRAGCOORD.y), 2.0) > 0.5) {\n\t\tdiscard;\n\t}")
			_thin_shaders[paint.shader] = shader
		var thin: ShaderMaterial = paint.duplicate()
		thin.shader = _thin_shaders[paint.shader]
		_thin_paints[paint] = thin
	return _thin_paints[paint]


func _update_hostile(id: int, h: Dictionary, delta: float, tick: float, eye: Vector3) -> void:
	var avatar: Avatar = h.avatar
	var now: Array = h.track.at(tick)
	if now.is_empty() or eye.distance_to(now[0]) > (GIANT_VIEW if h.kind == "first" else HOSTILE_VIEW) or tick - h.track.samples[-1][0] > (12.0 if h.kind == "drifter" else 60.0):
		avatar.visible = false
		avatar.process_mode = Node.PROCESS_MODE_DISABLED
		return
	avatar.process_mode = Node.PROCESS_MODE_INHERIT
	var state: int = now[2][0]
	if not avatar is Titan and state != Hostile.State.DOWN:
		_tread(h, avatar.position, now[0], now[1])
	avatar.position = now[0]
	h.hp = now[2][1]
	if state != h.state:
		h.state = state
		hostile_state.emit(id, h.kind, state, now[0])
		if state == Hostile.State.DOWN:
			avatar.shed(false)
			for arrow in get_tree().get_nodes_in_group(&"stuck"):
				if avatar.is_ancestor_of(arrow):
					arrow.queue_free()  # it broke up; whole again, it stands there without them
		elif not state in SNOWED:
			avatar.shed(true)
		if not (state == Hostile.State.STRIKE or state == Hostile.State.LEAP):  # those go on with what the one before began
			h.clock = 0.0
	h.clock += delta
	var down := state == Hostile.State.DOWN
	h.fade = move_toward(h.fade, 1.0 if down else 0.0, delta * (1.4 if down else 3.0))
	# Brought down it breaks, and Battle throws the pieces.
	avatar.visible = not down and h.fade < 0.98
	var turning := not avatar is Titan and _turn_head(h, delta, now[1]) and state == Hostile.State.STILL
	avatar.freeze(not turning and (now[2][2] & 1 == 1 or (state == Hostile.State.STILL and now[3].length() < 0.2)))
	if not avatar is Titan:
		avatar.settle(delta, eye.distance_to(now[0]))
	if now[2][2] & 2 and avatar.visible and randf() < delta * 9.0:
		frosted.emit(now[0] + Vector3(randf_range(-0.4, 0.4), randf_range(0.2, 1.8), randf_range(-0.4, 0.4)))
	if down:
		return
	if avatar is Titan:
		(avatar as Titan).act(now[1], state, Vector2(now[3].x, now[3].z).length())
		return
	var steps: Array = POSES.get(state, [])
	if state in [Hostile.State.WINDUP, Hostile.State.STRIKE]:
		steps = CUT if h.kind in ["sentinel", "frostling"] else ([[0.0, "windup", 1.0]] if state == Hostile.State.WINDUP else [[0.0, "strike", 1.0]])
	elif state == Hostile.State.DODGE:
		var right: bool = now[3].dot(Vector3(-cos(now[1]), 0, sin(now[1]))) > 0.0
		steps = [[0.0, "sidestep_r" if right else "sidestep_l", 1.0]]
	if not steps.is_empty():
		var step: Array = steps[0]
		for s: Array in steps:
			if h.clock >= s[0]:
				step = s
		avatar.pose(delta, now[1], step[1], step[2], false)
		return
	var speed := Vector2(now[3].x, now[3].z).length()
	var gait := "stalk" if state in [Hostile.State.STALK, Hostile.State.STILL, Hostile.State.SEARCH] else "chase"
	if speed > 0.5:
		avatar.pose(delta, now[1], gait, clampf(speed / GAITS[h.kind][gait], 0.35, 1.5))
	else:
		avatar.pose(delta, now[1], "search" if state == Hostile.State.SEARCH else ("listen" if state == Hostile.State.STILL and id % 3 == 0 else "idle_look" if state == Hostile.State.RECOVER else "idle"))


## Prints lie a stride apart. A jump further than anything walks in a frame is one put back in its place, and leaves none.
func _tread(h: Dictionary, from: Vector3, to: Vector3, facing: float) -> void:
	var gone := Vector2(to.x - from.x, to.z - from.z).length()
	h["stride"] = h.get("stride", 0.0) + gone if gone < 1.5 and h.avatar.visible else 0.0
	if h.stride > STRIDE:
		h.stride -= STRIDE
		h["side"] = -h.get("side", 1.0)
		stepped.emit(to, facing, h.side)


var _tick := 0.0
var _watcher := Vector3.INF  # the local player's head: what curious animals look at


func _update_animal(a: Dictionary, delta: float, tick: float, eye: Vector3) -> void:
	if a.rider >= 0:
		return  # `carry` moves it
	var node: Node3D = a.node
	# Animals are sampled at 5 Hz, so they are shown further in the past than people.
	var now: Array = a.track.at(tick - 8.0)
	var gone: bool = now.is_empty() or tick - a.track.samples[-1][0] > 45.0
	var distance := INF if gone else eye.distance_to(now[0])
	if distance > a.spec.get("view", ANIMAL_VIEW):
		if node.visible and distance == INF and a.kind in GHOSTLY:
			came.emit(a.kind, node.position)
		_show(a, false)
		return
	var state: int = now[2][0]
	if not node.visible:
		node.position = now[0]
		node.rotation.y = now[1]
		if a.kind in GHOSTLY:
			came.emit(a.kind, now[0])
	_show(a, true)
	node.position = node.position.lerp(now[0], 1.0 - exp(-16.0 * delta)) if node.position.distance_to(now[0]) < 8.0 else now[0]
	var turn := angle_difference(node.rotation.y, now[1])
	# It comes round, it doesn't flick round.
	node.rotation.y += clampf(turn * (1.0 - exp(-7.0 * delta)), -4.2 * delta, 4.2 * delta)
	a.state = state
	var speed := Vector2(now[3].x, now[3].z).length()
	var clip: String = CLIPS[state]
	if clip in ["walk", "run", "prowl"] and speed < 0.15:
		clip = "idle"  # held up by something: it stands, it doesn't tread the air
	elif clip == "run" and speed < a.spec.get("walk", 1.0) * 1.6 and a.kind != "lynx":
		clip = "walk"
	_play(a, clip, speed)
	var tilt := 0.0
	var bank := 0.0
	if a.kind in ["manta", "owl", "snowy_owl"] and speed > 3.0:
		tilt = clampf(-atan2(now[3].y, speed), -0.6, 0.6)
		bank = clampf(-turn * 2.4, -0.7, 0.7)
	elif a.footing != null and distance < IK_RANGE * 2.0 and not state in [Animal.State.FLY, Animal.State.PERCH]:
		tilt = _slope(node, a.spec.get("size", 1.0))
	a.tilt = lerpf(a.tilt, tilt, 1.0 - exp(-6.0 * delta))
	a.bank = lerpf(a.bank, bank, 1.0 - exp(-2.5 * delta))
	if state == Animal.State.LIMP:
		a.tilt += maxf(sin(_tick * 0.12), 0.0) * 1.4 * delta  # one leg won't carry it
	node.rotation.x = a.tilt
	node.rotation.z = a.bank
	if a.footing != null:
		var close: bool = distance < IK_RANGE + 8.0 * a.spec.get("size", 1.0)
		a.footing.active = close
		a.footing.weight = 0.0 if state in [Animal.State.FLY, Animal.State.LEAP, Animal.State.RUBBLE, Animal.State.RISE, Animal.State.BOW] else 1.0
		var curious: bool = state in [Animal.State.LOOK, Animal.State.CROUCH, Animal.State.BOW, Animal.State.PERCH, Animal.State.STAND, Animal.State.BLOCK, Animal.State.IDLE]
		a.footing.gaze = _watcher if curious and _watcher != Vector3.INF and _watcher.distance_to(node.position) < 22.0 + 6.0 * a.spec.get("size", 1.0) else Vector3.INF


## Out of sight an animal stops altogether: its skeleton would go on bending bones nobody sees, and there are over a hundred of them.
func _show(a: Dictionary, on: bool) -> void:
	a.node.visible = on
	a.anim.active = on
	a.node.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED


## Ground pitch along the body, from one ray at each end.
func _slope(node: Node3D, size: float) -> float:
	var space := get_world_3d().direct_space_state
	var ahead := Vector3(sin(node.rotation.y), 0, cos(node.rotation.y)) * 0.75 * size
	var heights: Array[float] = []
	for end: float in [1.0, -1.0]:
		var at := node.position + ahead * end
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * 1.2, at + Vector3.DOWN * 1.2, Config.LAYER_WORLD))
		heights.append(hit.position.y if not hit.is_empty() else node.position.y)
	return clampf(-atan2(heights[0] - heights[1], 1.5 * size), -0.6, 0.6)


func _play(a: Dictionary, clip: String, speed: float, blend := 0.25) -> void:
	while not a.anim.has_animation(clip) and FALLBACK.has(clip):
		clip = FALLBACK[clip]
	if not a.anim.has_animation(clip) and a.anim.has_animation("perch"):
		clip = "perch"  # a bird that only sits or flies
	if clip != a.clip and a.anim.has_animation(clip):
		a.clip = clip
		a.anim.play(clip, blend)
	var pace := 1.0
	if clip in ["walk", "run", "prowl", "stalk"] and a.spec.has("walk"):
		pace = clampf(speed / maxf(a.spec.run if clip == "run" else (0.7 if clip == "stalk" else a.spec.walk), 0.1), 0.45, 2.1 if clip == "walk" else 1.6)
	a.anim.speed_scale = pace


## Finds the animal under a rider. The host says who mounted what; somebody who joins later goes by nearness.
func steed_of(rider: int, mount: int, at: Vector3) -> Dictionary:
	var kind := Beasts.carrier(mount)
	for a: Dictionary in animals.values():
		if a.rider == rider and a.kind == kind:
			return a
	var best := {}
	var reach := 14.0
	for a: Dictionary in animals.values():
		if a.kind == kind and a.rider < 0 and a.get("friend", rider) in [rider, -1] and not a.track.samples.is_empty():
			var d: float = at.distance_to(a.track.samples[-1][1])
			if d < reach:
				reach = d
				best = a
	if not best.is_empty():
		best.rider = rider
		best.node.rotation.x = 0.0
	return best


func release(rider: int) -> void:
	for a: Dictionary in animals.values():
		if a.rider == rider:
			a.rider = -1
			a.erase("slip")
			# What the host said while it was ridden is old. It stands where it was left until there is news, instead of being gone till then.
			var last: Array = a.track.samples.pop_back() if not a.track.samples.is_empty() else []
			a.track.samples.clear()
			if not last.is_empty():
				a.track.push(maxf(last[0], _tick - 8.0), a.node.position, a.node.rotation.y, last[3])
			if a.footing != null:
				a.footing.grounded = true


## A ridden animal goes exactly where its rider's motor goes.
func carry(a: Dictionary, delta: float, at: Vector3, vel: Vector3, facing: float, grounded: bool, flying: bool) -> void:
	var node: Node3D = a.node
	_show(a, true)
	var turn := angle_difference(node.rotation.y, facing) / maxf(delta, 0.001)
	# It was drawn a moment behind where the host had it. It slides those metres instead of jumping them.
	var slip: Vector3 = a.get("slip", node.position - at)
	a.slip = slip.lerp(Vector3.ZERO, 1.0 - exp(-7.0 * delta)) if slip.length() < 8.0 else Vector3.ZERO
	node.position = at + a.slip
	node.rotation.y = facing
	var speed := Vector2(vel.x, vel.z).length()
	var tilt := 0.0
	var bank := 0.0
	if flying:
		tilt = clampf(-atan2(vel.y, maxf(speed, 1.0)) * 0.8, -0.6, 1.0)
		bank = clampf(-turn * speed * 0.03, -0.9, 0.9)
		_play(a, "dive" if tilt > 0.55 else ("fly" if vel.y > 0.5 or speed < 12.0 else "soar"), speed, 0.35)
	else:
		bank = clampf(-turn * speed * 0.006, -0.16, 0.16)
		tilt = _slope(node, a.spec.size) if grounded else clampf(-vel.y * 0.03, -0.3, 0.3)
		if a.kind in ["owl", "manta"]:
			_play(a, "perch" if a.kind == "owl" else "glide", speed)
		elif not grounded:
			_play(a, "jump", speed, 0.1)
		else:
			_play(a, "run" if speed > (6.0 if a.kind == "elk" else float(a.spec.walk) * 2.2) else ("walk" if speed > 0.4 else "idle"), speed)
	a.tilt = lerpf(a.tilt, tilt, 1.0 - exp(-7.0 * delta))
	a.bank = lerpf(a.bank, bank, 1.0 - exp(-5.0 * delta))
	node.rotation.x = a.tilt
	node.rotation.z = a.bank
	if a.footing != null:
		a.footing.active = true
		a.footing.grounded = grounded
		a.footing.weight = 0.0 if flying else 1.0
		a.footing.gaze = Vector3.INF


func by_kind(kind: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for a: Dictionary in animals.values():
		if a.kind == kind:
			out.append(a)
	return out


## Where along a step (0..1) something would strike a Still One as it is drawn here, or 1 for nowhere.
func first_hit(from: Vector3, step: Vector3) -> float:
	var length := maxf(step.length(), 0.0001)
	var best := length
	for h: Dictionary in hostiles.values():
		if h.avatar.visible and h.state != Hostile.State.DOWN and h.avatar.position.distance_squared_to(from) < 900.0:
			best = minf(best, Aim.ray_capsule(from, step / length, h.avatar.position, Hostile.girth(h.kind) + 0.1, Hostile.SPECS[h.kind].height))
	return best / length


## How far along a shot the first of them is, as they are seen here.
func first_on(from: Vector3, dir: Vector3) -> float:
	var best := INF
	for id: int in hostiles:
		var h: Dictionary = hostiles[id]
		if h.avatar.visible and h.state != Hostile.State.DOWN:
			best = minf(best, Aim.ray_capsule(from, dir, h.avatar.position, Hostile.girth(h.kind) + 0.1, Hostile.SPECS[h.kind].height))
	return best


## Who stands nearest to the front of somebody with a blade, within `reach` and `half` an arc.
func beside(at: Vector3, yaw: float, reach: float, half: float) -> Dictionary:
	var best := {}
	var least := INF
	for id: int in hostiles:
		var h: Dictionary = hostiles[id]
		if not h.avatar.visible or h.state == Hostile.State.DOWN:
			continue
		var to: Vector3 = h.avatar.position - at
		if absf(to.y) > 1.8:
			continue
		var away := Vector2(to.x, to.z).length() - Hostile.girth(h.kind) + Hostile.RADIUS
		var turn := atan2(-to.x, -to.z)
		var off := absf(angle_difference(yaw, turn))
		if away < reach and (off < half or away < 0.9) and away + off * 1.5 < least:
			least = away + off * 1.5
			best = {"away": away, "yaw": turn, "id": id}
	return best


func nearest_hostile(from: Vector3, dir: Vector3, cone: float, reach: float) -> Dictionary:
	var best := {}
	var best_angle := cone
	for id: int in hostiles:
		var h: Dictionary = hostiles[id]
		if not h.avatar.visible or h.state == Hostile.State.DOWN:
			continue
		var to: Vector3 = h.avatar.position + Vector3.UP * 1.25 - from
		var angle := to.angle_to(dir)
		if to.length() < reach and angle < best_angle:
			best_angle = angle
			best = {"id": id, "to": to, "angle": angle}
	return best
