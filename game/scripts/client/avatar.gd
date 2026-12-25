class_name Avatar
extends Node3D
## A person: skinned model, animation graph, wings and weapon. Fed with plain motion facts each frame, so local, remote and
## computer-controlled people all move by the same rules.

signal footstep(foot_position: Vector3, running: bool)
signal worked(at: Vector3)  # a part of a weapon clicked into place
signal snapped(at: Vector3, on_back: bool)  # a weapon met the catch on the back, or the palm

const LOOPS := ["idle", "idle_look", "walk", "run", "sprint", "walk_back", "strafe_l", "strafe_r", "fall", "slide", "glide", "aim_idle", "talk",
	"talk_b", "lean", "sit", "downed", "revive", "dead", "ride", "ride_fast", "hang", "cast_hold", "bow_aim", "crossbow_aim", "staff_aim", "axe_ready",
	"shield_up", "staff_charge", "lantern", "idle_free", "walk_free", "run_free", "sprint_free", "glide_l", "glide_r", "glide_dive", "glide_flare", "stalk", "chase", "search", "listen"]
const STATES := ["loco", "idle", "idle_look", "jump", "double_jump", "fall", "slide", "glide", "dash", "downed", "roll", "windup", "strike", "throw", "talk", "sit", "dead",
	"revive", "victory", "land_hard", "ride", "ride_fast", "cast_hold", "mount", "mantle", "slam", "stagger", "knockdown", "crouch", "lunge", "cut_b", "fan", "ground_slam", "horn", "sidestep", "stalk",
	"chase", "search", "listen", "wake", "cut_a", "get_up", "sidestep_l", "sidestep_r", "plunge", "plunge_land"]
## What the arms hold ready, by weapon, and what they do once. All of it runs through one blend each, whichever clip is picked.
const STOOD := ["bow_draw", "staff_gather"]  # not played: stood at the point the weapon is at (Workings)
const HOLDS := ["aim_idle", "bow_aim", "crossbow_aim", "staff_aim", "axe_ready", "shield_up", "bow_draw", "staff_gather", "staff_charge", "lantern", "sword_ready", "sword_guard"]
const ACTS := ["fire", "reload", "interact", "cast", "veil", "bow_loose", "crossbow_fire", "crossbow_reload", "staff_bolt", "staff_orb", "axe_a", "axe_b", "axe_c", "shield_hit",
	"shield_parry", "slam", "call", "plant", "shield_bash", "sword_a", "sword_b", "sword_c", "sword_thrust", "sword_parry",
	"rifle_cycle", "rifle_reload", "launcher_reload"]
const LEFT := ["call", "cast", "interact"]  # done with the open left hand, so a bow has to go over the shoulder first
const QUICK := ["fire", "rifle_cycle", "bow_loose", "crossbow_fire", "staff_bolt", "axe_a", "axe_b", "axe_c", "shield_hit", "shield_parry", "shield_bash", "sword_a", "sword_b", "sword_c", "sword_thrust", "sword_parry"]
const UPPER := ["spine", "chest", "neck", "head", "shoulder_l", "shoulder_r", "upper_arm_l", "upper_arm_r", "lower_arm_l", "lower_arm_r", "hand_l", "hand_r",
	"hand_socket_r", "hand_socket_l", "finger_l_1", "finger_l_2", "finger_r_1", "finger_r_2", "upper_arm_twist_l", "lower_arm_twist_l", "upper_arm_twist_r", "lower_arm_twist_r"]
const INSTEAD := {"idle_free": "idle", "walk_free": "walk", "run_free": "run", "sprint_free": "sprint", "jump": "fall", "double_jump": "fall", "glide": "fall", "ride": "sit", "ride_fast": "ride", "cast_hold": "aim_idle", "cast": "interact",
	"veil": "interact", "mount": "jump", "mantle": "double_jump", "slam": "cast", "stagger": "hit", "knockdown": "downed", "crouch": "windup", "lunge": "strike", "cut_b": "strike",
	"fan": "throw", "ground_slam": "windup", "horn": "throw", "sidestep": "strafe_l", "bow_aim": "aim_idle", "crossbow_aim": "aim_idle", "staff_aim": "aim_idle",
	"axe_ready": "aim_idle", "shield_up": "aim_idle", "bow_draw": "bow_aim", "staff_charge": "staff_aim", "lantern": "aim_idle", "bow_loose": "fire", "crossbow_fire": "fire",
	"crossbow_reload": "reload", "staff_bolt": "fire", "staff_orb": "cast", "axe_a": "interact", "axe_b": "interact", "axe_c": "interact", "shield_hit": "hit", "shield_parry": "hit",
	"call": "interact", "plant": "interact", "glide_l": "glide", "glide_r": "glide", "glide_dive": "glide", "glide_flare": "glide",
	"stalk": "walk", "chase": "run", "search": "idle_look", "listen": "idle", "wake": "idle", "cut_a": "strike", "get_up": "idle", "sidestep_l": "strafe_l", "sidestep_r": "strafe_r",
	"sword_ready": "axe_ready", "sword_guard": "shield_up", "shield_bash": "shield_parry", "plunge": "fall", "plunge_land": "land_hard", "sword_a": "axe_a", "sword_b": "axe_b", "sword_c": "axe_c", "sword_thrust": "axe_c",
	"sword_parry": "shield_parry", "rifle_cycle": "fire", "rifle_reload": "reload", "launcher_reload": "reload", "staff_gather": "staff_charge"}
## A weapon nobody uses goes on the back after this many seconds, and both arms are free to swing.
const KEEP_OUT := 4.0
const RISING := 0.6  # seconds to get up from being down
## Seconds from the start of `plunge_land` until the edge meets the ground, so it starts that long before the ground is there.
const DIVE_STRIKES := 0.1
## Everybody flies on wings of their own (docs/concept/wings.jpg); who isn't here has the birch and cloth ones. They all fly the same.
const WINGS := {"scout": "wings_moth", "tracker": "wings_crystal", "courier": "wings", "ranger": "wings_owl", "freya": "wings_aurora"}
const RIME := ["rime_hood", "rime_l", "rime_r"]  # what lies on a Still One until it wakes
const REACH_BACK := 0.17  # seconds until the hand is over the shoulder and lets go
## How the hips go before the arm in each of Weapon.BLOWS: turned away first, then into it (radians, to the left), and how far they sink as it lands (metres).
const HIPS := [Vector3(-0.17, 0.26, 0.025), Vector3(0.17, -0.26, 0.025), Vector3(-0.14, 0.16, 0.075), Vector3(0.16, -0.26, 0.035), Vector3(-0.20, 0.30, 0.045), Vector3.ZERO]
## How far each leans into a run, and how loosely the trunk follows the hips.
const CARRIAGE := {"scout": Vector2(0.20, 1.2), "tracker": Vector2(0.17, 1.0), "courier": Vector2(0.19, 0.7), "ranger": Vector2(0.14, 0.8), "freya": Vector2(0.17, 1.0)}
## And how much of a run is falling forward from the ankles, as every runner does.
const FALLING := 0.16
# Positive yaw turns left. The other axis runs from a flare to a dive.
const FLIGHT_POSES := {"glide": Vector2.ZERO, "glide_l": Vector2(1, 0), "glide_r": Vector2(-1, 0),
	"glide_dive": Vector2(0, 1), "glide_flare": Vector2(0, -1)}
const RIG := "res://assets/models/characters/%s.glb"

static var _material: Material
static var _painted := {}  # texture -> the same material with that picture on it
static var _rigs := {}  # character -> its scene
static var _expected := {}
static var _plain := {}  # mesh -> the same without face shapes
static var _libraries := {}
static var _packs := {}  # character -> the shape of what is on the back

var wounded := 0.0  # 0 to 1, how badly; it shows in the snow behind them
var character := ""
var speed_scale := 1.0
var pitch := 0.0
var skeleton: Skeleton3D
var has := {}
var tree: AnimationTree
var wings: Node3D
var weapons := {}  # id in Weapon.KINDS -> [node in the right hand, node on the left or null]
var works := {}  # id -> Workings, for those with something on them that moves
var _hands: Array[BoneAttachment3D] = []
var _held := -1
var _back: BoneAttachment3D
var holster: Holster  # on the back
var hip: Holster  # the sidearm
var _spare := -1  # the other weapon: it stays on the back while this one is used
var _out := 0.0  # seconds until the weapon goes back
var _stowed := 1.0  # 0 in the hand, 1 on the back
var _holding := ""
var _loads := false
var _pulls := false
var _stands := {}  # how long each clip of STOOD is
var _free := 0.0  # seconds the left hand is wanted for something else than a bow
var muzzle := Vector3.ZERO
var state := ""
var frozen := false
var _caught := 0.0  # seconds left of standing in the moment of a blow
var _stood := 0.0  # seconds it has been frozen and far away
var _beat := 1  # its bones move one frame in so many, 0 for not at all
var _waited := 0.0  # seconds since they last did, and how many frames
var _missed := 0
var _diving := 0.0  # seconds since this one threw itself at the ground, blade first; 0 when not
var blows := 0  # how many this one has struck
var blow := -1  # which of Weapon.BLOWS the arms are at, -1 for none
var blow_time := 0.0  # seconds into it; it stands still while the body does
var blow_lands := 0.0  # and when it arrives
var speaking := 0.0  # seconds of words left, for whoever says something without standing still for it
var _pivot := Node3D.new()
var _model: Node3D
var _wing_anim: AnimationPlayer
var _flight_pose := Vector2.ZERO
var _has_flight_poses := false
var _aim_weight := 0.0
var _change: AnimationNodeTransition
var _worn: Material  # see `wear`
var _loco := Vector2.ZERO
var _idles := 1.0  # how many times longer the idle is than one cycle of the walk
var _bank := 0.0
var _tilt := 0.0
var _last_facing := 0.0
var _last_velocity := Vector3.ZERO
var _sway := Vector2.ZERO
var _sway_speed := Vector2.ZERO
var _squash := 0.0
var _squash_speed := 0.0
var _hold := 0.0  # seconds the current one-shot state still owns the body
var _wing_scale := 0.0
var _stride := 0.0
var _fell := 1.0  # the foot that came down last, 1 the right, -1 the left
var footing: Footing
var steed: Node3D  # what carries this person; has a bone `seat`
var _seat: Array = []  # [skeleton, bone] of the steed
var _leapt_from := Vector3.INF  # where the figure was before it had an animal under it
var _way := Vector3.ZERO
var _leap := 0.0  # 1 as it leaves the ground, 0 in the saddle
var _saddle := Vector3.INF  # where it sat last, until it has come down from there
var _fall := Vector3.ZERO
var _down := 0.0  # 1 as it leaves the saddle, 0 on its own feet
var _hips := -1
var _lamp: Node3D  # the lantern at the hip, made the first time it is lit
var _flame: OmniLight3D
var _swing := Vector2.ZERO
var _swing_speed := Vector2.ZERO


static func create(name_: String, armed: bool) -> Avatar:
	var a := Avatar.new()
	a.character = name_
	a.name = name_.capitalize()
	a._build(armed)
	return a


## Kept once it has been read: unpacking a painted person takes a tenth of a second, and people come and go in the middle of a fight.
static func rig(who: String) -> PackedScene:
	if not _rigs.has(who):
		_rigs[who] = load(RIG % who)
	return _rigs[who]


## Reads everybody who may still walk in, on the side, before they do.
static func expect(people: Array) -> void:
	for who: String in people:
		if not _rigs.has(who) and not _expected.has(who):
			_expected[who] = true
			ResourceLoader.load_threaded_request(RIG % who)


## The one material of people, with the model's own picture on it where it has one.
static func paint(mesh: MeshInstance3D) -> Material:
	if _material == null:
		_material = load("res://assets/materials/character.tres")
	var own := mesh.mesh.surface_get_material(0) as BaseMaterial3D
	if own == null or own.albedo_texture == null:
		return _material
	if not _painted.has(own.albedo_texture):
		var m: ShaderMaterial = _material.duplicate()
		m.set_shader_parameter("painted", own.albedo_texture)
		m.set_shader_parameter("grain", 0.0)
		_painted[own.albedo_texture] = m
	return _painted[own.albedo_texture]


func _build(armed: bool) -> void:
	add_child(_pivot)
	_model = rig(character).instantiate()
	_pivot.add_child(_model)
	var meshes := _model.find_children("*", "MeshInstance3D", true, false)
	for mesh: MeshInstance3D in meshes:
		mesh.material_override = paint(mesh)
		mesh.lod_bias = 0.5
		if mesh.get_blend_shape_count() > 0:
			_still_face(mesh)
	Face.attach(self, meshes)
	skeleton = _model.find_children("*", "Skeleton3D", true, false)[0]
	var player: AnimationPlayer = _model.find_children("*", "AnimationPlayer", true, false)[0]
	for clip in player.get_animation_list():
		has[String(clip)] = true
		player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR if String(clip) in LOOPS else Animation.LOOP_NONE
	_has_flight_poses = has.has_all(FLIGHT_POSES.keys())
	_build_tree(player)
	var pose := AimPose.new()
	pose.avatar = self
	skeleton.add_child(pose)
	footing = Footing.attach(skeleton, self, 1.0)
	_hips = skeleton.find_bone("hips")
	if armed:
		_attach_gear()


## The same body without lids and lips. The renderer bends every point of a body once a frame for each copy of it and again for each shape,
## and that is most of what a person costs, so this one is drawn and casts the shadow, and the one with a face only while the face moves (Face).
static func _still_face(mesh: MeshInstance3D) -> void:
	if not _plain.has(mesh.mesh):
		var plain := ArrayMesh.new()
		var surfaces: Array = mesh.mesh.get("_surfaces")
		for s: Dictionary in surfaces:
			s.erase("blend_shapes")
		plain.set("_surfaces", surfaces)
		_plain[mesh.mesh] = plain
	var twin := mesh.duplicate() as MeshInstance3D
	twin.name = "Shade"
	twin.mesh = _plain[mesh.mesh]
	mesh.visible = false
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mesh.get_parent().add_child(twin)


func _clip(clip: String) -> AnimationNodeAnimation:
	var node := AnimationNodeAnimation.new()
	if clip == "glide" and has.has("hang") and not _has_flight_poses:
		clip = "hang"
	while not has.has(clip):
		clip = INSTEAD.get(clip, "idle")
	node.animation = clip
	return node


func _build_tree(player: AnimationPlayer) -> void:
	for clip: String in STOOD:
		_stands[clip] = player.get_animation(clip).length if has.has(clip) else 0.0
	var graph := AnimationNodeBlendTree.new()
	var loco := AnimationNodeBlendSpace2D.new()
	loco.min_space = Vector2(-7, -7)
	loco.max_space = Vector2(7, 7)
	loco.sync_mode = AnimationNodeBlendSpace2D.SYNC_MODE_CYCLIC_MUTABLE
	for p: Array in [["idle", 0, 0], ["walk", 0, 2.8], ["run", 0, 4.7], ["sprint", 0, 6.5], ["walk_back", 0, -2.6], ["strafe_l", -2.6, 0],
			["strafe_r", 2.6, 0]]:
		loco.add_blend_point(_clip(p[0]), Vector2(p[1], p[2]), -1, p[0])
	graph.add_node("loco", loco)
	_idles = player.get_animation(_clip("idle").animation).length / player.get_animation(_clip("walk").animation).length
	var free := AnimationNodeBlendSpace1D.new()
	free.min_space = 0.0
	free.max_space = 7.0
	free.sync_mode = AnimationNodeBlendSpace1D.SYNC_MODE_CYCLIC_MUTABLE
	for p: Array in [["idle_free", 0.0], ["walk_free", 2.8], ["run_free", 4.7], ["sprint_free", 6.5]]:
		free.add_blend_point(_clip(p[0]), p[1], -1, p[0])
	graph.add_node("free", free)
	var arms := AnimationNodeBlend2.new()
	arms.sync = true
	arms.filter_enabled = true
	for path in _upper_tracks(player):
		arms.set_filter_path(path, true)
	graph.add_node("arms", arms)
	graph.connect_node("arms", 0, "loco")
	graph.connect_node("arms", 1, "free")
	graph.add_node("pace", AnimationNodeTimeScale.new())
	graph.connect_node("pace", 0, "arms")

	var pick := AnimationNodeTransition.new()
	_change = pick
	var states: Array = STATES + (["lean", "lift_lamp"] if has.has("lift_lamp") else [])
	pick.input_count = states.size()
	graph.add_node("state", pick)
	for i in states.size():
		pick.set_input_name(i, states[i])
		pick.set_input_reset(i, states[i] != "loco")
		if states[i] == "loco":
			graph.connect_node("state", i, "pace")
		elif states[i] == "glide" and _has_flight_poses:
			var air := AnimationNodeBlendSpace2D.new()
			air.sync_mode = AnimationNodeBlendSpace2D.SYNC_MODE_CYCLIC_MUTABLE
			for clip: String in FLIGHT_POSES:
				air.add_blend_point(_clip(clip), FLIGHT_POSES[clip], -1, clip)
			graph.add_node("s_glide", air)
			graph.connect_node("state", i, "s_glide")
		else:
			graph.add_node("s_" + states[i], _clip(states[i]))
			graph.connect_node("state", i, "s_" + states[i])

	var filter := _upper_tracks(player)
	var aim := AnimationNodeBlend2.new()
	aim.filter_enabled = true
	for path in filter:
		aim.set_filter_path(path, true)
	graph.add_node("gait", AnimationNodeTimeScale.new())
	graph.connect_node("gait", 0, "state")
	_pick(graph, "hold", HOLDS, 0.12)
	graph.add_node("aim", aim)
	graph.connect_node("aim", 0, "gait")
	graph.connect_node("aim", 1, "hold")
	_pick(graph, "acts", ACTS, 0.0)
	graph.add_node("hit_clip", _clip("hit"))
	var last := "aim"
	for pair: Array in [["act", "acts"], ["hit", "hit_clip"]]:
		var one := AnimationNodeOneShot.new()
		one.fadein_time = 0.05
		one.fadeout_time = 0.14
		one.filter_enabled = true
		for path in filter:
			one.set_filter_path(path, true)
		graph.add_node(pair[0], one)
		graph.connect_node(pair[0], 0, last)
		graph.connect_node(pair[0], 1, pair[1])
		last = pair[0]
	graph.connect_node("output", 0, last)

	tree = AnimationTree.new()
	tree.tree_root = graph
	_model.add_child(tree)
	tree.anim_player = tree.get_path_to(player)
	tree.active = true


func _pick(graph: AnimationNodeBlendTree, name_: String, clips: Array, fade: float) -> void:
	var pick := AnimationNodeTransition.new()
	pick.xfade_time = fade
	pick.input_count = clips.size()
	graph.add_node(name_, pick)
	for i in clips.size():
		pick.set_input_name(i, clips[i])
		pick.set_input_reset(i, not clips[i].ends_with("_aim"))
		graph.add_node("%s_%s" % [name_, clips[i]], _clip(clips[i]))
		if clips[i] in STOOD:
			graph.add_node("seek_" + clips[i], AnimationNodeTimeSeek.new())
			graph.connect_node("seek_" + clips[i], 0, "%s_%s" % [name_, clips[i]])
			graph.connect_node(name_, i, "seek_" + clips[i])
		else:
			graph.connect_node(name_, i, "%s_%s" % [name_, clips[i]])


func _upper_tracks(player: AnimationPlayer) -> Array[NodePath]:
	var out: Array[NodePath] = []
	for clip in player.get_animation_list():
		var animation := player.get_animation(clip)
		for t in animation.get_track_count():
			var path := animation.track_get_path(t)
			if path.get_subname_count() > 0 and String(path.get_subname(0)) in UPPER and not path in out:
				out.append(path)
	return out


func _attach_gear() -> void:
	for bone: String in ["hand_socket_r", "hand_socket_l"]:
		var hand := BoneAttachment3D.new()
		skeleton.add_child(hand)
		hand.bone_name = bone if skeleton.find_bone(bone) >= 0 else "hand_l"
		_hands.append(hand)
	var back := BoneAttachment3D.new()
	skeleton.add_child(back)
	back.bone_name = "back_socket"
	_back = back
	holster = Holster.new()
	holster.back = back
	holster.shape = _shape_of("back", ["chest", "spine", "back_socket"], skeleton.get_bone_global_rest(skeleton.find_bone("back_socket")).origin, Basis.IDENTITY)
	holster.snapped.connect(_on_snapped)
	var belt := BoneAttachment3D.new()
	skeleton.add_child(belt)
	belt.bone_name = "hips"
	var rest := skeleton.get_bone_global_rest(skeleton.find_bone("hips"))
	var thigh := skeleton.get_bone_global_rest(skeleton.find_bone("upper_leg_r")).origin
	var side := Transform3D(Basis(Vector3.FORWARD, Vector3.UP, Vector3.RIGHT), Vector3(thigh.x, lerpf(rest.origin.y, thigh.y, 0.6), thigh.z - 0.01))
	hip = Holster.new()
	hip.back = Node3D.new()
	belt.add_child(hip.back)
	hip.back.transform = rest.affine_inverse() * side
	hip.lies = Holster.AT_HIP
	hip.tuck = Holster.TUCK
	hip.over = Vector3(0, 0.05, -0.14)
	hip.shape = _shape_of("hip", ["hips", "spine", "upper_leg_r", "skirt_r_1", "skirt_br_1", "skirt_fr_1", "coat_r_1"], side.origin, side.basis)
	hip.snapped.connect(_on_snapped)
	var own: String = WINGS.get(character, "wings")
	if ResourceLoader.exists(RIG % own):
		wings = (load(RIG % own) as PackedScene).instantiate()
		back.add_child(wings)
		wings.visible = false
		for mesh: MeshInstance3D in wings.find_children("*", "MeshInstance3D", true, false):
			mesh.material_override = _material
		_wing_anim = wings.find_children("*", "AnimationPlayer", true, false)[0]
		if _wing_anim.has_animation("glide"):
			_wing_anim.get_animation("glide").loop_mode = Animation.LOOP_LINEAR


## Both nodes of weapon `id`, made the first time they are needed, on the back.
func _make(id: int) -> Array:
	if not weapons.has(id):
		var kind: Dictionary = Weapon.KINDS[id]
		weapons[id] = [_tool(kind.model, 1 if _left(id) else 0, kind.how, kind.get("small", 1.0), kind.get("held", 1.0)), _tool(kind.off, 1, "off") if kind.has("off") else null]
		if weapons[id][0] != null:
			var moving := Workings.of(weapons[id][0], kind, _hands[0 if _left(id) else 1], _worn if _worn != null else _material)
			if moving != null:
				works[id] = moving
				moving.clicked.connect(worked.emit)
	return weapons[id]


## A bow is held in the left hand; the right one has the string.
func _left(id: int) -> bool:
	return Weapon.KINDS[id].how == "draw" and Weapon.KINDS[id].get("shaft") == "arrow"


## Weapon `id` is the one in use, `spare` the one on the back. A third one is nowhere to be seen.
func _take(id: int, spare: int) -> void:
	var first := _held < 0
	if spare < 0 or spare == id:
		spare = _held if _held != id else _spare
	_held = id
	_spare = spare
	_make(id)
	if spare >= 0:
		_make(spare)
	for other: int in weapons:
		for part: Variant in weapons[other]:
			if part == null:
				continue
			part.visible = other == id or other == spare
			if first or other != id:
				_catch(part).stow(part, 0.0, first or other != spare)
	_out = 0.0 if first else KEEP_OUT
	_stowed = 1.0


## How far whatever is worn reaches out around a catch at `at`, whose -Z points away from the body. A scarf hangs further out, but it moves.
func _shape_of(where: String, fixed: Array, at: Vector3, basis_: Basis) -> Dictionary:
	var key := character + where
	if _packs.has(key):
		return _packs[key]
	var out := {}
	var into := Transform3D(basis_, at).affine_inverse()
	for mesh: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
		var trunk := {}
		for i in mesh.skin.get_bind_count() if mesh.skin != null else 0:
			var bone := String(mesh.skin.get_bind_name(i))
			if bone == "":
				bone = skeleton.get_bone_name(mesh.skin.get_bind_bone(i))
			if bone in fixed:
				trunk[i] = true
		var parts := mesh.mesh.surface_get_arrays(0)
		var points: PackedVector3Array = parts[Mesh.ARRAY_VERTEX]
		var bones: PackedInt32Array = parts[Mesh.ARRAY_BONES]
		var each := bones.size() / maxi(points.size(), 1)
		for i in points.size():
			if not trunk.has(bones[i * each]):
				continue
			var v := into * points[i]
			if v.z < 0.1 and absf(v.x) < 0.45 and absf(v.y) < 0.6:
				var here := Vector2i(roundi(v.x / Holster.CELL), roundi(v.y / Holster.CELL))
				for near: Vector2i in [here, here + Vector2i.LEFT, here + Vector2i.RIGHT, here + Vector2i.UP, here + Vector2i.DOWN]:
					out[near] = minf(out.get(near, INF), v.z)
	_packs[key] = out
	return out


## What is in use is in the hand; what nobody has used for a while goes over the shoulder and onto the catch.
func _carry(delta: float, busy: bool) -> void:
	_free = maxf(_free - delta, 0.0)
	if _free > 0.0:
		busy = false
		_out = 0.0
	_out = KEEP_OUT if busy else maxf(_out - delta, 0.0)
	_stowed = move_toward(_stowed, 0.0 if _out > 0.0 else 1.0, delta * (9.0 if _out > 0.0 else 2.6))
	tree.set("parameters/arms/blend_amount", smoothstep(0.3, 1.0, _stowed))
	if _held >= 0:
		for part: Variant in weapons[_held]:
			if part == null:
				continue
			var catch_ := _catch(part)
			var side := 1 if part.get_meta("hand") == _hands[1] else 0
			if _out > 0.0:
				if catch_.on_back(part):
					footing.reach_back(side, 0.0, catch_ == hip)
				catch_.draw(part)
			elif not catch_.on_back(part):
				footing.reach_back(side, REACH_BACK, catch_ == hip)
				catch_.stow(part, REACH_BACK)
	holster.step(delta)
	hip.step(delta)


## Into the rucksack with it: `node` is drawn over the shoulder and gone, and one feels the pack take it.
func put_away(node: Node3D) -> void:
	if _back == null:
		node.queue_free()
		return
	node.reparent(_back, true)
	var from := node.transform
	var tween := node.create_tween()
	tween.tween_method(func(t: float) -> void:
		var u := t * t * (3.0 - 2.0 * t)
		var top := Vector3(0, 0.12, -0.12)
		var half := (from.origin + top) * 0.5 + Vector3(0, 0.55, 0.1)
		node.transform = Transform3D(from.basis * Basis(Vector3.UP, u * 5.0).scaled(Vector3.ONE * lerpf(1.0, 0.35, u * u)), from.origin.lerp(half, u).lerp(half.lerp(top, u), u)), 0.0, 1.0, 0.55)
	tween.tween_callback(func() -> void:
		_on_snapped(node.global_position, true)
		node.queue_free())
	footing.reach_back(0, 0.35)


## A sidearm hangs at the hip, anything else on the back.
func _catch(part: Node3D) -> Holster:
	return hip if part.has_meta("size") else holster


## In the hand at once: somebody just used it.
func _at_hand() -> void:
	if _held >= 0:
		_out = KEEP_OUT
		_stowed = 0.0
		for part: Variant in weapons[_held]:
			if part != null:
				_catch(part).draw(part, true)


## One feels it arrive: a knock between the shoulders, or the weight in the palm.
func _on_snapped(at: Vector3, on_back: bool) -> void:
	_sway_speed.x += 0.9 if on_back else 0.35
	snapped.emit(at, on_back)


## `size` on the catch, `held` in the hand: a sidearm that fits a hip would be lost between two fists.
func _tool(model: String, side: int, how: String, size := 1.0, held := 1.0) -> Node3D:
	var path := RIG % model
	if not ResourceLoader.exists(path):
		return null
	var node: Node3D = (load(path) as PackedScene).instantiate()
	_hands[side].add_child(node)
	node.set_meta("hand", _hands[side])
	if size != 1.0:
		node.set_meta("size", size)
		node.set_meta("held", held)
		node.scale = Vector3.ONE * held
	_catch(node).add(node, _hands[side], how)
	for mesh: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = _worn if _worn != null else _material
	return node


## Everything about this one in one material, weapons still to be drawn included: ghosts and doubles. `shadow` false: none falls either.
func wear(material: Material, shadow := true) -> void:
	_worn = material
	for mesh: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = material
		if not shadow:
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Motion facts for somebody who only stands or walks.
static func motion(vel: Vector3, facing: float) -> Dictionary:
	return {"vel": vel, "facing": facing, "grounded": true, "sliding": false, "flying": false, "windrun": false, "dash": false, "aiming": false,
		"downed": false, "pitch": 0.0, "weapon": 0, "drawn": 0.0, "guard": false, "turn": 0.0, "reload": false, "mount": 0, "thread": false, "spare": -1, "helps": false}


## The same for whoever only looks like one of the players: with that player's own weapons, not the first in the list.
func likeness(vel: Vector3, facing: float) -> Dictionary:
	var m := motion(vel, facing)
	var own: Array = Kit.of(Kit.by_model(character), "weapons")
	m.weapon = own[0]
	m.spare = own[1]
	return m


## `m` keys: see `motion`.
func drive(delta: float, m: Dictionary) -> void:
	pitch = lerpf(pitch, m.pitch, 1.0 - exp(-18.0 * delta))
	rotation.y = m.facing
	var velocity: Vector3 = m.vel
	var flat := Vector3(velocity.x, 0, velocity.z)
	var speed := flat.length()
	_hold = maxf(_hold - delta, 0.0)

	var local := flat.rotated(Vector3.UP, -m.facing)
	var want := Vector2(-local.x, local.z)
	# How far past the fastest clip for this direction: there the legs turn over faster instead of sliding.
	var past := maxf(absf(want.x) / 2.6 + maxf(want.y / 6.5, want.y / -2.6), 1.0)
	_loco = _loco.lerp(want / past, 1.0 - exp(-14.0 * delta))
	var gait := _loco
	var pace := clampf(past, 1.0, 1.7)
	var walks := absf(_loco.x) / 2.6 + maxf(_loco.y / PlayerMotor.WALK, _loco.y / -2.6)
	if walks < 1.0:
		# Mixed with standing the cycle grows as long as the idle's, and the feet would creep. Short steps in a walk's own time instead.
		var share := sqrt(walks)
		gait *= share / maxf(walks, 0.001)
		pace = maxf(share * lerpf(_idles, 1.0, share), 1.0)
	tree.set("parameters/loco/blend_position", gait)
	tree.set("parameters/free/blend_position", clampf(gait.y, 0.0, 6.5))
	tree.set("parameters/pace/scale", pace * speed_scale)

	if _diving > 0.0:
		_dive(delta, m)
	_work(delta)
	var next := "loco"
	if m.downed:
		next = "downed"
	elif m.get("angel", false):
		next = "dead"  # on their back
	elif m.mount != 0:
		next = "mount" if _leap > 0.15 and _leapt_from != Vector3.INF else ("ride_fast" if speed > 9.0 else "ride")
	elif m.get("helps", false):
		next = "revive"
	elif m.thread and speed < 0.6:
		next = "cast_hold"
	elif _diving > 0.0:
		next = "plunge"
	elif state == "plunge_land" and _hold > (0.22 if speed > 2.0 and m.grounded else 0.0):
		next = state  # whoever walks on is let go sooner
	elif m.flying:
		next = "glide"
	elif m.dash:
		next = "dash"
	elif m.sliding:
		next = "slide"
	elif not m.grounded:
		next = state if state in ["jump", "double_jump", "mantle", "slam"] and _hold > 0.0 else "fall"
	elif _hold > 0.0 and state in ["roll", "land_hard", "slam", "mantle", "lunge", "sidestep"]:
		next = state
	play_state(next)

	var kind: Dictionary = Weapon.KINDS[m.weapon]
	var hold: String = {"draw": "staff_aim" if kind.get("shaft") == "frost" else "bow_aim", "bolt": "crossbow_aim", "melee": "axe_ready" if Weapon.covers(kind) else "sword_ready"}.get(kind.how, "aim_idle")
	if m.guard:
		hold = "shield_up" if Weapon.covers(kind) else "sword_guard"
	elif m.drawn > 0.02 and has.has("bow_draw"):
		hold = "bow_draw" if hold == "bow_aim" else ("staff_gather" if m.drawn < 1.0 else "staff_charge")
	if m.reload and not _loads:
		var own: String = kind.model + "_reload"
		shot(own if has.has(own) else ("rifle_reload" if kind.model == "longbow_rifle" and has.has("rifle_reload") else "reload"))
		if works.has(m.weapon):
			works[m.weapon].loads()
	_loads = m.reload
	if kind.get("shaft") == "arrow" and m.drawn > 0.02 and not _pulls:
		tree.set("parameters/act/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FADE_OUT)  # the hand is on the string again
	_pulls = m.drawn > 0.02
	for id: int in works:
		works[id].step(delta, m.drawn if id == m.weapon else 0.0, m.aiming and id == m.weapon, m.reload and id == m.weapon, id == _held and _stowed < 0.5)
	if hold == "bow_aim" and has.has("bow_draw"):
		hold = "bow_draw"  # the hand is where the string is
	if hold == "bow_draw" and works.has(m.weapon):
		tree.set("parameters/seek_bow_draw/seek_request", works[m.weapon].arms * _stands.bow_draw)
	elif hold == "staff_gather":
		tree.set("parameters/seek_staff_gather/seek_request", m.drawn * _stands.staff_gather)
	if hold != _holding:
		_holding = hold
		tree.set("parameters/hold/transition_request", hold)
	_aim_weight = move_toward(_aim_weight, 1.0 if (m.aiming or m.guard or m.drawn > 0.02) and not m.sliding and not m.downed and not next in ["plunge", "plunge_land"] else 0.0, delta * 8.0)
	tree.set("parameters/aim/blend_amount", _aim_weight)

	# Lean: into acceleration on the ground, into the turn in the air.
	var turn := wrapf(m.facing - _last_facing, -PI, PI) / maxf(delta, 0.001)
	_last_facing = m.facing
	var push := (flat - _last_velocity) / maxf(delta, 0.001)
	_last_velocity = flat
	var forward_push := push.dot(Vector3(sin(m.facing), 0, cos(m.facing)))
	# In the air the wing's own turn decides, so the body never twitches with the hand on the controls.
	var bank_goal := atan(m.turn * speed / PlayerMotor.GRAVITY) * 0.8 if m.flying else clampf(turn * speed * 0.012, -0.22, 0.22)
	var tilt_goal := clampf(forward_push * 0.006, -0.16, 0.16) + (0.10 if m.windrun else 0.0)
	if next == "loco" and m.mount == 0:
		# From the ankles: nothing at a walk, most of it at a sprint.
		tilt_goal += FALLING * smoothstep(2.6, 7.0, _loco.y) * (0.5 if m.aiming else 1.0)
	if m.flying:
		tilt_goal = clampf(-atan2(velocity.y, maxf(speed, 1.0)) * 0.9, -0.7, 1.1)
		if m.get("flaring", false):
			tilt_goal = minf(tilt_goal, -0.38)
		if m.mount == 0 and _has_flight_poses:
			# The clips move the chest and its wing socket together. Don't bank the whole model a second time.
			var dive := smoothstep(0.15, 0.8, tilt_goal)
			var flare := maxf(smoothstep(0.05, 0.55, -tilt_goal), 1.0 - smoothstep(7.5, 12.0, speed))
			var pose := Vector2(bank_goal / 0.8, lerpf(-flare, 1.0, dive))
			pose /= maxf(absf(pose.x) + absf(pose.y), 1.0)
			_flight_pose = _flight_pose.lerp(pose, 1.0 - exp(-8.0 * delta))
			tree.set("parameters/s_glide/blend_position", _flight_pose)
			bank_goal = 0.0
			tilt_goal = 0.0
	else:
		_flight_pose = Vector2.ZERO
	_bank = lerpf(_bank, bank_goal, 1.0 - exp((-5.0 if m.flying else -7.0) * delta))
	_tilt = lerpf(_tilt, tilt_goal, 1.0 - exp(-8.0 * delta))
	_pivot.rotation = Vector3(_tilt, 0, -_bank)
	_pivot.position = Vector3.ZERO
	# From the waist up there is follow-through: thrown back by a start, forward by a stop, and swinging in after a turn.
	var runs: bool = next == "loco" and m.mount == 0
	var style: Vector2 = CARRIAGE.get(character, Vector2(0.10, 1.0))
	var lean := Vector2.ZERO
	if runs:
		var ahead := clampf(_loco.y / 6.5, -0.4, 1.1)
		lean = Vector2(style.x * ahead * absf(ahead) * (0.4 if m.aiming else 1.0), clampf(-turn * speed * 0.010, -0.16, 0.16))
	_sway_speed += ((lean - _sway) * 95.0 - _sway_speed * 12.0) * delta
	if runs:
		_sway_speed.x -= clampf(forward_push * delta * 0.18 * style.y, -0.6, 0.6)
	_sway = (_sway + _sway_speed * delta).limit_length(0.40)
	footing.carriage = _sway if runs else footing.carriage.lerp(Vector2.ZERO, 1.0 - exp(-12.0 * delta))
	footing.weight = 1.0 if next in ["loco", "cast_hold", "talk", "revive"] and visible else 0.0
	if m.mount != 0 and steed != null:
		_sit()
		_climb(delta)
		_saddle = _pivot.global_position if visible else Vector3.INF
		_down = 0.0
	else:
		_dismount(delta)
		_leapt_from = _pivot.global_position if visible else Vector3.INF
		_leap = 1.0

	# A small spring on height gives landings and jumps weight without touching the clips.
	# A long frame can otherwise turn the spring inside out and invert the skeleton.
	var steps := maxi(1, ceili(delta * 60.0))
	var dt := delta / steps
	for i in steps:
		_squash_speed += (-_squash * 260.0 - _squash_speed * 20.0) * dt
		_squash += _squash_speed * dt
	_pivot.scale = Vector3(1.0 - _squash * 0.5, 1.0 + _squash, 1.0 - _squash * 0.5)

	if wings != null:
		_wing_scale = move_toward(_wing_scale, 1.0 if m.flying and m.mount == 0 else 0.0, delta * 5.0)
		wings.visible = _wing_scale > 0.01
		holster.winged = _wing_scale
		wings.scale = Vector3.ONE * maxf(_wing_scale, 0.01)
		if m.flying and m.mount == 0 and not _wing_anim.is_playing():
			_wing_anim.play("glide", 0.15)
	if not _hands.is_empty():
		var spare: int = m.get("spare", -1)
		if m.weapon >= 0 and (m.weapon != _held or (spare >= 0 and spare != _spare)):
			_take(m.weapon, spare)
		_carry(delta, m.aiming or m.guard or m.drawn > 0.0 or m.reload)
		for hand in _hands:
			hand.visible = not m.downed and not m.get("talking", false)
		_back.visible = not m.get("talking", false)  # a staff over the shoulder would stand before the other's face
	_steps(delta, speed, m.grounded and not m.sliding and not m.dash and m.mount == 0)


## The lantern hangs from the belt and swings with every step; its light is what the night is seen by.
func lantern(delta: float, on: bool, dark: float) -> void:
	if _lamp == null:
		if not on:
			return
		var belt := BoneAttachment3D.new()
		skeleton.add_child(belt)
		belt.bone_name = "hips"
		_lamp = Node3D.new()
		belt.add_child(_lamp)
		_lamp.top_level = true
		if ResourceLoader.exists(RIG % "lantern"):
			var model: Node3D = (load(RIG % "lantern") as PackedScene).instantiate()
			for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
				mesh.material_override = _material
				mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			_lamp.add_child(model)
		else:
			_lamp.add_child(_plain_lantern())
		_flame = OmniLight3D.new()
		_flame.light_color = Color(1.0, 0.76, 0.10)
		_flame.omni_range = 13.0
		_flame.omni_attenuation = 1.15
		_flame.light_specular = 0.0
		_flame.light_energy = 0.0
		_flame.distance_fade_enabled = true
		_flame.distance_fade_begin = 80.0
		_flame.distance_fade_length = 20.0
		add_child(_flame)
	_lamp.visible = on
	_flame.visible = on
	if not on:
		_flame.light_energy = 0.0
		return
	var beside := global_basis.orthonormalized() * Vector3(0.30, 0, 0.06)
	var hips := skeleton.global_transform * skeleton.get_bone_global_pose(_hips).origin
	_swing_speed += (-_swing * 60.0 - _swing_speed * 2.6 - Vector2(_last_velocity.x, _last_velocity.z) * 0.8 + Vector2(sin(_stride * 7.0), 0) * _loco.length() * 1.2) * delta
	_swing = (_swing + _swing_speed * delta).limit_length(0.7)
	_lamp.global_transform = Transform3D(Basis.from_euler(Vector3(_swing.y, rotation.y, -_swing.x)), hips + beside + Vector3.UP * 0.02)
	_flame.global_position = hips + beside * 2.2 + Vector3.UP * 0.35
	var t := Time.get_ticks_msec() * 0.001 + float(get_instance_id() % 97)
	_flame.light_energy = lerpf(_flame.light_energy, lerpf(0.12, 0.85, smoothstep(0.0, 0.5, dark)) * (1.0 + 0.05 * sin(t * 9.0) + 0.04 * sin(t * 23.0)), 1.0 - exp(-6.0 * delta))


## Four panes in an iron frame, for as long as there is no better one.
func _plain_lantern() -> Node3D:
	var out := Node3D.new()
	for part: Array in [[0.045, 0.055, 0.13, -0.145, Color(1.0, 0.72, 0.36, 0.0)], [0.02, 0.07, 0.05, -0.055, Color(0.03, 0.035, 0.045)], [0.07, 0.065, 0.02, -0.22, Color(0.03, 0.035, 0.045)]]:
		var node := MeshInstance3D.new()
		var tin := CylinderMesh.new()
		tin.top_radius = part[0]
		tin.bottom_radius = part[1]
		tin.height = part[2]
		tin.radial_segments = 6
		tin.rings = 0
		var tool := SurfaceTool.new()
		tool.create_from(tin, 0)
		var arrays := tool.commit_to_arrays()
		var colours := PackedColorArray()
		colours.resize((arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
		colours.fill(part[4])
		arrays[Mesh.ARRAY_COLOR] = colours
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		node.mesh = mesh
		node.material_override = _material
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.position.y = part[3]
		out.add_child(node)
	return out


func mouth() -> Vector3:
	return skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone("head")).origin + global_basis.orthonormalized() * Vector3(0, 0.05, 0.16)


## For whoever is told what to do frame by frame: a Still One has no controls to read, only what the host says it is doing.
func pose(delta: float, facing: float, clip: String, pace := 1.0, planted := true) -> void:
	rotation.y = facing
	_pivot.rotation = _pivot.rotation.lerp(Vector3.ZERO, 1.0 - exp(-8.0 * delta))
	tree.set("parameters/gait/scale", pace)
	tree.set("parameters/aim/blend_amount", 0.0)
	footing.weight = 1.0 if planted and visible else 0.0
	play_state(clip)


## Puts the hips where the saddle is, turned the way the animal's back is turned.
func _sit() -> void:
	if _seat.is_empty() or _seat[0] == null or not steed.is_ancestor_of(_seat[0]):
		_seat = [null, -1]
		for s: Skeleton3D in steed.find_children("*", "Skeleton3D", true, false):
			_seat = [s, s.find_bone("seat")]
	var at := steed.global_transform.translated_local(Vector3.UP * 1.6)
	if _seat[0] != null and _seat[1] >= 0 and not steed.has_meta(&"saddle"):
		at = (_seat[0] as Skeleton3D).global_transform * (_seat[0] as Skeleton3D).get_bone_global_pose(_seat[1])
	elif _seat[0] != null and steed.has_meta(&"saddle"):
		var saddle: Array = steed.get_meta(&"saddle")
		var bones := _seat[0] as Skeleton3D
		at.origin = bones.global_transform * bones.get_bone_global_pose(bones.find_bone(saddle[0])).origin + steed.global_basis * (saddle[1] as Vector3)
	# The bone's own axes are whatever the exporter made them; only its position and the animal's attitude count.
	var turn := steed.global_transform.basis.orthonormalized()
	_pivot.global_transform = Transform3D(turn, _pivot.global_position)
	var hips := _pivot.global_transform.affine_inverse() * (skeleton.global_transform * skeleton.get_bone_global_pose(_hips)).origin
	_pivot.global_position = at.origin - turn * hips


## And off again: they slide down its side, they aren't suddenly standing.
func _dismount(delta: float) -> void:
	if _saddle.is_finite():
		_fall = _saddle - _pivot.global_position
		_down = 1.0 if _fall.length() < 5.0 else 0.0
		_saddle = Vector3.INF
	if _down > 0.0:
		_down = move_toward(_down, 0.0, delta / 0.24)
		_pivot.global_position += _fall * smoothstep(0.0, 1.0, _down)


## Up into the saddle in one leap from where they stood, however far off the animal let itself be called.
func _climb(delta: float) -> void:
	if _leap <= 0.0:
		return
	if _leap == 1.0:
		_way = _leapt_from - _pivot.global_position  # from here on it goes with the animal, which may be off already
		if not _leapt_from.is_finite() or _way.length() > LocalPlayer.LEAP:
			_leap = 0.0
			return
	_leap = move_toward(_leap, 0.0, delta / 0.55)
	var left := smoothstep(0.0, 1.0, _leap)
	# Up first and then across, or they would go through its neck.
	_pivot.global_position += Vector3(_way.x * left, _way.y * pow(left, 4.0), _way.z * left) + Vector3.UP * sin(left * PI) * (0.8 + _way.length() * 0.05)


func play_state(next: String, hold := 0.0) -> void:
	if hold > 0.0:
		_hold = hold
	if next != state or hold > 0.0:
		_change.xfade_time = RISING if state == "downed" else (0.04 if next == "plunge_land" else 0.13)
		state = next
		tree.set("parameters/state/transition_request", next)


## What of a blow is not in its clip, which moves only the upper body: the hips lead, over whatever the legs are doing.
func _work(delta: float) -> void:
	if blow < 0:
		return
	if _caught <= 0.0 and _diving <= 0.0:
		blow_time += delta
	var way: Vector3 = HIPS[blow] if steed == null else Vector3.ZERO
	var t := blow_time / maxf(blow_lands, 0.01)
	var ends := maxf(blow_lands * 2.6, blow_lands + 0.2)
	var home := 1.0 - smoothstep(blow_lands * 1.3, ends, blow_time)
	footing.turned = lerpf(way.x * smoothstep(0.0, 0.35, t), way.y, smoothstep(0.35, 0.85, t)) * home
	footing.sunk = way.z * smoothstep(0.5, 1.1, t) * home
	if blow_time > ends + Trail.LASTS and _diving <= 0.0:
		blow = -1


## What is in the hand that strikes, or null.
func blade() -> Node3D:
	return weapons[_held][0] if weapons.has(_held) else null


## Falling blade first: over when the ground is there, or when something else has taken hold of whoever falls.
func _dive(delta: float, m: Dictionary) -> void:
	_diving += delta
	if m.downed or m.mount != 0:
		_diving = 0.0
		blow = -1
		return
	var ahead: Vector3 = m.vel * DIVE_STRIKES
	if _diving > 0.05 and ahead.y < 0.0 and is_inside_tree() and not get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * 0.3, global_position + ahead, Config.LAYER_WORLD)).is_empty():
		_land_dive()
	elif _diving > 0.25 and (m.grounded or m.vel.y > -6.0):
		_diving = 0.0
		blow = -1


func _land_dive() -> void:
	_diving = 0.0
	blow_time = 0.0
	play_state("plunge_land", 0.6)


func shot(which: String) -> void:
	if which in LEFT and _held >= 0 and _left(_held) and not _pulls:
		_free = 0.8
	if which != "hit":
		tree.set("parameters/acts/transition_request", which)
		which = "act"
	tree.set("parameters/%s/request" % which, AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)


## A blow that was met: with the shield, or with a blade that has none beside it.
func turned(in_time: bool) -> void:
	var bare: bool = _held >= 0 and Weapon.KINDS[_held].how == "melee" and not Weapon.covers(Weapon.KINDS[_held])
	shot(("sword_parry" if bare else "shield_parry") if in_time else "shield_hit")


## What the arms do when weapon `id` goes off; `step` is which of Weapon.BLOWS, `power` how far it was drawn.
func attack(id: int, step := 0, power := 1.0) -> void:
	_at_hand()
	var kind: Dictionary = Weapon.KINDS[id]
	if works.has(id):
		works[id].loosed()
	if kind.how == "melee":
		blows += 1
		blow = step
		blow_time = 0.0
		blow_lands = DIVE_STRIKES if step == Weapon.PLUNGE else Weapon.landing(kind, step) / 60.0
	if step == Weapon.PLUNGE and kind.how == "melee":
		_diving = 0.001
		tree.set("parameters/act/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FADE_OUT)
		return
	match kind.how:
		"draw":
			shot("bow_loose" if kind.shaft == "arrow" else ("staff_orb" if power > 0.5 else "staff_bolt"))
		"bolt":
			shot("crossbow_fire")
		"melee":
			var clip: String = Weapon.BLOWS[step].clip
			shot({"bash": "shield_bash", "thrust": "sword_thrust"}.get(clip, ("axe_" if Weapon.covers(kind) else "sword_") + clip))
		_:
			shot("rifle_cycle" if kind.model == "longbow_rifle" and has.has("rifle_cycle") else "fire")


## A swing seen from outside: with whatever blade or bell is in the hand.
func swing(step: int) -> void:
	attack(_held if _held >= 0 and Weapon.KINDS[_held].how == "melee" else 5, step)


func effect(fx: int) -> void:
	if fx & PlayerMotor.FX_JUMP:
		play_state("jump", 0.3)
		_squash_speed = 2.2
	if fx & PlayerMotor.FX_AIR_JUMP:
		play_state("double_jump", 0.45)
		_squash_speed = 2.6
	for second: bool in [false, true]:
		if fx & (PlayerMotor.FX_SPELL_B if second else PlayerMotor.FX_SPELL_A):
			var spell := Kit.spell_id(Kit.by_model(character), second)
			if spell == "thunder" and has.has("slam"):
				play_state("slam", 0.7)
			elif spell != "frostline":
				shot({"veil": "veil", "wolf": "call", "lens": "plant", "hearth": "plant", "bell": "call"}.get(spell, "cast"))
	if fx & PlayerMotor.FX_LEDGE and has.has("mantle"):
		play_state("mantle", 0.5)
	if fx & PlayerMotor.FX_LAND:
		_squash_speed = -1.7
	if fx & PlayerMotor.FX_PLUNGE:
		_squash_speed = -2.4
		if _diving > 0.0 or state != "plunge_land":
			_land_dive()
	elif fx & PlayerMotor.FX_LAND_HARD and steed == null:
		_squash_speed = -3.4
		play_state("roll" if _loco.length() > 3.0 else "land_hard", 0.5)
	if fx & PlayerMotor.FX_WINGS and _wing_anim != null and _wing_anim.has_animation("unfold"):
		_wing_anim.play("unfold", 0.05)
	if fx & PlayerMotor.FX_FLAP and _wing_anim != null and _wing_anim.has_animation("flap"):
		_wing_anim.stop()
		_wing_anim.play("flap", 0.06)
		_squash_speed = 1.2


func muzzle_position() -> Vector3:
	_at_hand()
	if weapons.has(_held) and weapons[_held][0] != null:
		var gun: Node3D = weapons[_held][0]
		var node := gun.find_child("Muzzle", true, false) as Node3D
		return node.global_position if node != null else gun.global_position
	return global_position + Vector3.UP * 1.2


func hand_position() -> Vector3:
	return skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone("hand_r")).origin


## The snow on its head and shoulders is off for good, or back.
func shed(off: bool) -> void:
	if footing != null and off == footing.bare.is_empty():  # a Titan has none
		footing.bare.clear()
		for bone in RIME:
			if off and skeleton.find_bone(bone) >= 0:
				footing.bare.append(skeleton.find_bone(bone))


## Holds the current pose exactly, the way a statue does.
func freeze(on: bool) -> void:
	if on != frozen:
		frozen = on
		_run(not on and _caught <= 0.0)
		_stood = 0.0
		skeleton.process_mode = Node.PROCESS_MODE_INHERIT


## The moment a blow lands everything about it stops, for as long as an eye needs to see it.
func catch_for(seconds: float) -> void:
	_caught = maxf(_caught, seconds)
	_run(false)


## Whether the body moves at all.
func _run(on: bool) -> void:
	tree.active = on


func _process(delta: float) -> void:
	if _caught > 0.0:
		_caught -= delta
		if _caught <= 0.0:
			_run(not frozen)
	if tree != null and skeleton != null:
		_keep_beat(delta)


## One frame in how many a body moves that is `away` metres from the eye. A step taken every other frame is a few points on the screen
## from where this begins. One behind the eye shows at most as a shadow, and one that isn't drawn needs none.
static func beat_at(away: float, behind: bool, drawn: bool) -> int:
	if away < 10.0 or away == INF:
		return 1  # the arms of whoever plays are asked where the shot leaves, seen or not
	if not drawn:
		return 0
	var beat := 1 if away < 34.0 else (2 if away < 70.0 else (3 if away < 120.0 else 5))
	return maxi(beat, 2) if behind else beat


## Animation, feet and springs together are most of what somebody costs who is too far off to see it. The time that was left out is made up for.
func _keep_beat(delta: float) -> void:
	var to := global_position - Footing.eye
	var beat := 1 if Footing.eye == Vector3.INF else beat_at(to.length(), to.dot(Footing.ahead) < 0.0, is_visible_in_tree())
	if (beat == 1) != (_beat == 1):
		tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_IDLE if beat == 1 else AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		skeleton.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_IDLE if beat == 1 else Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
		_missed = get_instance_id() % maxi(beat, 1)  # not everybody in the same frame
	if beat > 0 and _beat == 0:
		_missed = beat  # back in sight, at once
	_beat = beat
	if beat == 1:
		_waited = 0.0
		return
	_waited = minf(_waited + delta, 0.25)
	_missed += 1
	if beat == 0 or _missed < beat:
		return
	if tree.active:
		tree.advance(_waited)
	if skeleton.process_mode != Node.PROCESS_MODE_DISABLED:
		skeleton.advance(_waited)
	_waited = 0.0
	_missed = 0


## A statue out of the wind's sight has nothing left to move: its bones rest too, once they have found the ground.
func settle(delta: float, away: float) -> void:
	if not frozen or away < Footing.reach + 2.0:
		_stood = 0.0
	else:
		_stood += delta
	skeleton.process_mode = Node.PROCESS_MODE_DISABLED if _stood > 1.0 else Node.PROCESS_MODE_INHERIT


func _steps(delta: float, speed: float, on_foot: bool) -> void:
	if not on_foot or speed < 0.8:
		_stride = 0.0
		return
	var length := 0.72 if speed < 3.4 else (1.25 if speed < 5.6 else 1.6)
	_stride += speed * delta
	if _stride >= length:
		_stride -= length
		_fell = -_fell
		Fx.foot = _fell
		footstep.emit(global_position, speed > 3.6)


class AimPose:
	extends SkeletonModifier3D
	## Bends the spine and head toward where the player is looking.

	var avatar: Avatar
	var _bones := {}

	func _process_modification_with_delta(_delta: float) -> void:
		var s := get_skeleton()
		if s == null or avatar == null or avatar.state in ["downed", "dead", "glide", "roll", "double_jump", "sit", "plunge", "plunge_land"]:
			return
		var w := avatar._aim_weight
		for part: Array in [["spine", 0.30 * w], ["chest", 0.45 * w], ["head", 0.2 * w + 0.35 * (1.0 - w)]]:
			if not _bones.has(part[0]):
				_bones[part[0]] = s.find_bone(part[0])
			var bone: int = _bones[part[0]]
			if bone < 0:
				continue
			# Rotate about the character's own left-right axis whatever the bone's local axes are.
			var pose := s.get_bone_global_pose(bone)
			pose.basis = Basis(Vector3.RIGHT, -avatar.pitch * part[1]) * pose.basis
			s.set_bone_global_pose(bone, pose)
