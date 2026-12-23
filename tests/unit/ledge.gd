extends SceneTree
## Whoever has run up against something knee-high can still jump, with the stick held towards it.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/ledge.gd

var failures := 0
var checks := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	var place := Node3D.new()
	root.add_child(place)
	var world := WorldBuilder.build(place, false)
	var body := PlayerMotor.make_body()
	place.add_child(body)
	await physics_frame
	await physics_frame
	# The straight way from the lodge to the red cabin meets the edge of a floe here.
	var cabin: Vector3 = world.landmarks.cabin
	for side: float in [-6.0, -3.0, -1.0, 0.0, 1.0, 3.0, 6.0]:
		var s := PlayerMotor.MotorState.new()
		s.pos = Vector3(68, 0.5, 30) + Vector3(1, 0, 1).normalized() * side
		var to := cabin - s.pos
		var yaw := atan2(-to.x, -to.z)
		for i in 90:
			PlayerMotor.step(body, s, Vector2(0, -1), yaw, 0, 0)
		var held := Vector2(s.vel.x, s.vel.z).length() < 0.5
		var from := s.pos
		var top := 0.0
		for i in 45:
			PlayerMotor.step(body, s, Vector2(0, -1), yaw, 0, Config.B_JUMP if i < 12 else 0)
			top = maxf(top, s.pos.y - from.y)
		_check(top > 0.6, "%+.0f m: %s at %s, a jump rises %.2f m" % [side, "held up" if held else "running", from.snappedf(0.1), top])
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)
