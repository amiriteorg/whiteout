class_name Titan
extends Avatar
## The First as it is seen. Its own clips, played straight: it needs neither a weapon, nor a gait to blend, nor feet on the ground.

const BODY := "res://assets/models/enemies/first.glb"
const ENDLESS := ["listen", "stand", "loom", "walk", "still"]
const SHOWS := {
	Hostile.State.STILL: "listen", Hostile.State.WAKE: "stand_up", Hostile.State.WINDUP: "sweep", Hostile.State.SLAM: "ring", Hostile.State.HORN: "call",
	Hostile.State.FAN: "cast", Hostile.State.STAGGER: "stagger", Hostile.State.KNEEL: "kneel", Hostile.State.SEARCH: "loom", Hostile.State.RECOVER: "stand",
	Hostile.State.HUSHED: "still", Hostile.State.DOWN: "shatter",
}
const STRIDE := 1.4  # metres a second the walk was made for

signal stepped(at: Vector3)

var _anim: AnimationPlayer
var _playing := ""
var _foot := 0


static func rise() -> Titan:
	var t := Titan.new()
	t.character = "first"
	t.name = "First"
	t._build(false)
	return t


func _build(_armed: bool) -> void:
	add_child(_pivot)
	_model = (load(BODY) as PackedScene).instantiate()
	_pivot.add_child(_model)
	for mesh: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = paint(mesh)
		mesh.extra_cull_margin = 3.0  # it swings its stone well outside the box it was made in
	skeleton = _model.find_children("*", "Skeleton3D", true, false)[0]
	_anim = _model.find_children("*", "AnimationPlayer", true, false)[0]
	for clip in _anim.get_animation_list():
		has[String(clip)] = true
		_anim.get_animation(clip).loop_mode = Animation.LOOP_LINEAR if String(clip) in ENDLESS else Animation.LOOP_NONE


## What it does now. A statue until it is woken: nobody sees it breathe.
func act(facing: float, state_: int, speed: float) -> void:
	rotation.y = facing
	var clip: String = SHOWS.get(state_, "walk" if speed > 0.25 else "stand")
	if clip != _playing:
		_anim.play(clip, 0.0 if _playing == "" else 0.35)
		_playing = clip
		_foot = 0
		if state_ == Hostile.State.STILL:
			_anim.advance(0.4)
	_anim.speed_scale = clampf(speed / STRIDE, 0.6, 2.2) if clip == "walk" else (0.0 if state_ == Hostile.State.STILL else 1.0)
	if clip == "walk":
		var half := int(_anim.current_animation_position / _anim.current_animation_length * 2.0)
		if half != _foot:
			_foot = half
			stepped.emit(global_position)


func freeze(on: bool) -> void:
	frozen = on


func shot(_which: String) -> void:
	pass


func play_state(_next: String, _seconds := 0.0) -> void:
	pass


## Where the threads take hold of it: under the hood.
func throat() -> Vector3:
	var bone := skeleton.find_bone("chest")
	return skeleton.global_transform * skeleton.get_bone_global_pose(bone).origin if bone >= 0 else global_position + Vector3.UP * 3.2
