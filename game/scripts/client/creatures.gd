class_name Creatures
extends Node3D
## Shows the hostiles and wildlife the server reports. Nothing here decides anything.

signal hostile_state(id: int, kind: String, state: int, at: Vector3)

const HOSTILE_VIEW := 105.0
const ANIMAL_VIEW := 140.0
const WILDLIFE := "res://assets/models/wildlife/%s.glb"
const CLIPS := {
	Animal.State.IDLE: "idle", Animal.State.GRAZE: "graze", Animal.State.WALK: "walk", Animal.State.RUN: "run", Animal.State.LOOK: "look",
	Animal.State.FLY: "fly", Animal.State.SOAR: "soar", Animal.State.PERCH: "idle", Animal.State.HOWL: "howl",
}
const FALLBACK := {"graze": "sniff", "howl": "idle", "look": "idle", "sniff": "idle", "walk": "hop", "hop": "idle"}

var hostiles := {}  # id -> {kind, track, avatar, state, hp}
var animals := {}  # id -> {kind, track, node, anim, clip}
var _material: Material


func reset(hostile_list: Array, fauna: Array) -> void:
	for h: Dictionary in hostiles.values():
		h.avatar.queue_free()
	for a: Dictionary in animals.values():
		a.node.queue_free()
	hostiles.clear()
	animals.clear()
	_material = load("res://assets/materials/character.tres")
	for h: Array in hostile_list:
		var avatar := Avatar.create(h[1], false)
		avatar.visible = false
		add_child(avatar)
		hostiles[int(h[0])] = {"kind": h[1], "track": Track.new(), "avatar": avatar, "state": -1, "hp": 100.0, "fade": 0.0}
	for f: Array in fauna:
		_add_animal(int(f[0]), f[1])


func _add_animal(id: int, kind: String) -> void:
	if not ResourceLoader.exists(WILDLIFE % kind):
		return
	var node: Node3D = (load(WILDLIFE % kind) as PackedScene).instantiate()
	add_child(node)
	node.visible = false
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = _material
	var anim: AnimationPlayer = node.find_children("*", "AnimationPlayer", true, false)[0]
	for clip in anim.get_animation_list():
		if not String(clip) in ["look", "jump", "howl", "bite", "takeoff"]:
			anim.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	# Individuals differ a little in size so a herd doesn't look stamped.
	node.scale = Vector3.ONE * (0.92 + 0.16 * fmod(id * 0.37, 1.0))
	animals[id] = {"kind": kind, "track": Track.new(), "node": node, "anim": anim, "clip": ""}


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


func update(delta: float, tick: float, eye: Vector3) -> void:
	for id: int in hostiles:
		_update_hostile(id, hostiles[id], delta, tick, eye)
	for a: Dictionary in animals.values():
		_update_animal(a, delta, tick, eye)


func _update_hostile(id: int, h: Dictionary, delta: float, tick: float, eye: Vector3) -> void:
	var avatar: Avatar = h.avatar
	var now: Array = h.track.at(tick)
	if now.is_empty() or eye.distance_to(now[0]) > HOSTILE_VIEW or tick - h.track.samples[-1][0] > 60.0:
		avatar.visible = false
		avatar.process_mode = Node.PROCESS_MODE_DISABLED
		return
	avatar.process_mode = Node.PROCESS_MODE_INHERIT
	avatar.position = now[0]
	var state: int = now[2][0]
	h.hp = now[2][1]
	if state != h.state:
		h.state = state
		hostile_state.emit(id, h.kind, state, now[0])
		match state:
			Hostile.State.WINDUP:
				avatar.play_state("windup", Hostile.WINDUP_TIME)
			Hostile.State.STRIKE:
				avatar.play_state("strike", Hostile.STRIKE_TIME)
			Hostile.State.THROW:
				avatar.play_state("throw", Hostile.THROW_TIME)
	var down := state == Hostile.State.DOWN
	h.fade = move_toward(h.fade, 1.0 if down else 0.0, delta * (1.4 if down else 3.0))
	avatar.visible = h.fade < 0.98
	# Brought down, it sinks and crumbles into the snow; the particles are the client's business.
	avatar.position.y -= h.fade * 1.7
	avatar.freeze(now[2][2] == 1 or (state == Hostile.State.STILL and now[3].length() < 0.2))
	if state in [Hostile.State.WINDUP, Hostile.State.STRIKE, Hostile.State.THROW]:
		avatar.rotation.y = now[1]
		return
	avatar.drive(delta, {"vel": now[3], "facing": now[1], "grounded": true, "sliding": false, "flying": false, "windrun": false,
		"dash": false, "aiming": false, "downed": false, "pitch": 0.0, "slot": 0, "reload": false})


func _update_animal(a: Dictionary, delta: float, tick: float, eye: Vector3) -> void:
	var node: Node3D = a.node
	# Animals are sampled at 5 Hz, so they are shown further in the past than people.
	var now: Array = a.track.at(tick - 8.0)
	var distance := INF if now.is_empty() else eye.distance_to(now[0])
	if distance > ANIMAL_VIEW:
		node.visible = false
		a.anim.active = false
		return
	node.visible = true
	a.anim.active = true
	node.position = node.position.lerp(now[0], 1.0 - exp(-16.0 * delta)) if node.position.distance_to(now[0]) < 8.0 else now[0]
	node.rotation.y = lerp_angle(node.rotation.y, now[1], 1.0 - exp(-9.0 * delta))
	var clip: String = CLIPS[now[2][0]]
	while not a.anim.has_animation(clip) and FALLBACK.has(clip):
		clip = FALLBACK[clip]
	if clip != a.clip and a.anim.has_animation(clip):
		a.clip = clip
		a.anim.play(clip, 0.25)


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
