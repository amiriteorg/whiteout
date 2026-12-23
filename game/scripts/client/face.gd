class_name Face
extends Node
## Lids and mouth: people blink, now and then twice, keep their eyes shut when they are down, and move their lips while they speak.
## A body without the shapes `blink` or `talk` simply keeps still there.

const SHUT := 0.07  # seconds for the lids to fall, rest and rise
const REST := 0.05
const RISE := 0.14
const TWICE := 0.16  # how often a second blink follows the first

const FAR := 26.0  # metres from which nobody sees an eyelid

var avatar: Avatar
var _mesh: MeshInstance3D
var _plain: MeshInstance3D  # the same body with a face that keeps still
var _casts := GeometryInstance3D.SHADOW_CASTING_SETTING_ON
var _blink := -1
var _talk := -1
var _next := 0.0
var _age := INF
var _again := false
var _lids := 0.0
var _lips := 0.0
var _voice := 0.0


static func attach(to: Avatar, meshes: Array[Node]) -> void:
	for mesh: MeshInstance3D in meshes:
		var blink := mesh.find_blend_shape_by_name(&"blink")
		var talk := mesh.find_blend_shape_by_name(&"talk")
		if blink < 0 and talk < 0:
			continue
		var face := Face.new()
		face.name = "Face"
		face.avatar = to
		face._mesh = mesh
		face._plain = mesh.get_parent().get_node_or_null("Shade")
		face._blink = blink
		face._talk = talk
		face._next = randf_range(0.5, 5.0)
		to.add_child(face)
		return


## How far the lids are down `age` seconds into a blink.
static func lids_at(age: float) -> float:
	if age < SHUT:
		return smoothstep(0.0, SHUT, age)
	return 1.0 - smoothstep(SHUT + REST, SHUT + REST + RISE, age)


func _process(delta: float) -> void:
	if not avatar.is_visible_in_tree() or avatar.frozen:
		return
	_age += delta
	_next -= delta
	if _next <= 0.0:
		_age = 0.0
		_again = not _again and randf() < TWICE
		_next = 0.34 if _again else randf_range(2.2, 6.5)
	var lids := lids_at(_age)
	if avatar.state in ["downed", "dead"]:
		lids = move_toward(_lids, 1.0, delta * 4.0)
	var lips := 0.0
	avatar.speaking = maxf(avatar.speaking - delta, 0.0)
	if avatar.state == "talk" or avatar.speaking > 0.0:
		# Two uneven waves and a slow one that lets the mouth close between words.
		_voice += delta
		lips = maxf(0.0, sin(_voice * 17.0) * 0.45 + sin(_voice * 10.3 + 1.0) * 0.35 + sin(_voice * 2.9) * 0.3)
	lips = lerpf(_lips, minf(lips, 0.9), 1.0 - exp(-22.0 * delta))
	_show(_blink, _lids, lids)
	_show(_talk, _lips, lips)
	_lids = lids
	_lips = lips
	_stir((lids > 0.001 or lips > 0.001) and (Footing.eye == Vector3.INF or Footing.eye.distance_to(avatar.global_position) < FAR))


## The body with a face takes the place of the plain one for as long as something moves in it. The shadow stays the plain one's.
func _stir(moves: bool) -> void:
	if _plain == null or moves == _mesh.visible:
		return
	_mesh.visible = moves
	if moves:
		_casts = _plain.cast_shadow
		_plain.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		_plain.visible = _casts != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	else:
		_plain.cast_shadow = _casts
		_plain.visible = true


func _show(shape: int, was: float, now: float) -> void:
	if shape >= 0 and absf(now - was) > 0.0005:
		_mesh.set_blend_shape_value(shape, now)
