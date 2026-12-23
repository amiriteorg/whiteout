class_name Workings
extends RefCounted
## What moves on a weapon while it is used: the string that comes back with the hand and bends the limbs, the arrow on it, the bolt on its rail.
## The weapon's own clips are made to be stood at any point (tools/art/characters/chars/arsenal.py), so the string is always where the hand is.

signal clicked(at: Vector3)  # a part met another: a bolt shut, a string caught

## Seconds into a shot and into a reload at which that happens, as the clips have it (MANIFEST-characters.json).
const CLICKS := {"longbow_rifle": [[0.24, 0.30, 0.68], [0.40, 1.20, 1.52]], "launcher": [[], [0.28, 0.82, 0.92]], "crossbow": [[], [0.90, 1.33]]}
const READY := 0.3  # how far a bow is drawn while it is only being aimed
const NOCKS := Vector2(0.18, 0.34)  # seconds after a shot between which the next arrow travels from the hand to the string
const LOADS := Vector2(1.16, 1.33)  # the same for a bolt, seconds into the reload: from the belt to the rail
const SHOTS := ["cycle", "fire"]  # what a gun does by itself when it goes off
const REST := {"arrow": Vector3(0, 0.042, 0.02)}  # where the shaft lies on the bow, beside the grip
const RAIL := Vector3(0, 0.074, 0.078)  # and where a bolt lies when it is ready

var node: Node3D
var kind: Dictionary
var pull := 0.0  # how far the string is back, 0..1
var arms := 0.0  # and how far the arms are in drawing it: they stay up a moment longer than the string, until the clip of letting go has them
var spent := false  # nothing on the rail
var _player: AnimationPlayer
var _string: Node3D
var _shaft: Node3D
var _hand: Node3D  # the one that brings the next arrow
var _ready := 0.0
var _since := 9.0  # seconds since the last shot
var _loading := -1.0  # seconds into the reload, or -1
var _shown := -1.0
var _clip := ""


static func of(node_: Node3D, kind_: Dictionary, hand: Node3D, paint: Material) -> Workings:
	var players := node_.find_children("*", "AnimationPlayer", true, false)
	if players.is_empty():
		return null
	var w := Workings.new()
	w.node = node_
	w.kind = kind_
	w._player = players[0]
	w._hand = hand
	w._player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	var frames := node_.find_children("*", "Skeleton3D", true, false)
	if not frames.is_empty() and (frames[0] as Skeleton3D).find_bone("string") >= 0:
		var at := BoneAttachment3D.new()
		frames[0].add_child(at)
		at.bone_name = "string"
		w._string = at
	var shaft: String = kind_.get("shaft", "")
	if w._string != null and ResourceLoader.exists(Avatar.RIG % shaft):
		w._shaft = (load(Avatar.RIG % shaft) as PackedScene).instantiate()
		for mesh: MeshInstance3D in w._shaft.find_children("*", "MeshInstance3D", true, false):
			mesh.material_override = paint
			mesh.set_meta(&"loose", true)  # not part of the shape that hangs at the hip (Holster)
		w._shaft.visible = false
		node_.add_child(w._shaft)
	w._stand()
	return w


func loosed() -> void:
	_since = 0.0
	_ready = 0.0
	_loading = -1.0
	if kind.how == "bolt":
		spent = true
	for clip: String in SHOTS:
		if _player.has_animation(clip):
			_begin(clip)


func loads() -> void:
	_loading = 0.0
	_since = 9.0
	spent = true


## `drawn`: 0..1, how far the hold has brought it. `held`: it is in the hand, not on the catch.
func step(delta: float, drawn: float, aiming: bool, reloading: bool, held: bool) -> void:
	_click(0, _since, _since + delta)
	_since += delta
	if _loading >= 0.0:
		_click(1, _loading, _loading + delta)
		_loading += delta
		if not reloading:
			spent = _loading < kind.reload / 60.0 - 0.1  # broken off, or done
			_loading = -1.0
	if kind.how == "draw":
		_ready = move_toward(_ready, READY if held and (aiming or drawn > 0.0) and _since > NOCKS.y else 0.0, delta * 2.4)
		var before := pull
		pull = move_toward(pull, lerpf(_ready, 1.0, drawn), delta * 6.0) if _since > NOCKS.y or drawn > 0.0 else 0.0
		if pull > 0.0 or before == 0.0 and _since > 0.12:
			arms = pull
	_stand()
	if _shaft != null:
		_lay(aiming or drawn > 0.0 or _ready > 0.0, held)


func _click(which: int, before: float, now: float) -> void:
	if CLICKS.has(kind.model):
		for at: float in CLICKS[kind.model][which]:
			if before < at and now >= at:
				clicked.emit(node.global_position)


## A string that has been let go hums for a moment before it is still.
func _hum() -> float:
	return absf(cos(_since * 95.0)) * exp(-_since * 16.0) * 0.16


func _stand() -> void:
	if kind.how == "draw":
		_seek("draw", maxf(pull, _hum() if _since < 0.4 else 0.0) * _player.get_animation("draw").length)
	elif kind.how == "bolt":
		var length := _player.get_animation("reload").length
		if _loading >= 0.0:
			_seek("reload", minf(_loading, length))
		else:
			_seek("reload", length if not spent else (0.5 + _hum() if _since < 0.4 else 0.0))
	elif _loading >= 0.0 and _player.has_animation("reload"):
		_seek("reload", minf(_loading, _player.get_animation("reload").length))
	elif _clip == "reload":
		_seek("reload", 0.0 if spent else _player.get_animation("reload").length)
	elif _clip in SHOTS:
		_seek(_clip, minf(_since, _player.get_animation(_clip).length))
	else:
		_begin("cycle" if _player.has_animation("cycle") else _player.get_animation_list()[0])


func _begin(clip: String) -> void:
	_clip = ""
	_seek(clip, 0.0)


func _seek(clip: String, at: float) -> void:
	if clip == _clip and is_equal_approx(at, _shown):
		return
	if clip != _clip:
		_player.play(clip)
		_clip = clip
	_shown = at
	_player.seek(at, true)


## The shaft with its nock on the string and its length over the rest; before that it comes with the hand.
func _lay(used: bool, held: bool) -> void:
	var from := NOCKS
	var at := _since
	if kind.how == "bolt":
		used = held and (not spent or _loading > LOADS.x)
		from = LOADS
		at = _loading if _loading >= 0.0 else 9.0
	_shaft.visible = held and used and at > from.x
	if not _shaft.visible:
		return
	var on := smoothstep(from.x, from.y, at)
	var into := node.global_transform.affine_inverse()
	var nock: Vector3 = RAIL if kind.how == "bolt" else into * _string.global_position
	if on < 1.0:
		nock = (into * _hand.global_position).lerp(nock, on)
	var ahead := Vector3.BACK
	if kind.how == "draw":
		ahead = ((REST.arrow as Vector3) - nock).normalized()
	_shaft.transform = Transform3D(Basis.looking_at(-ahead, Vector3.UP), nock)
