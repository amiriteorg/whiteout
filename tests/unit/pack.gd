extends SceneTree
## How the Still Ones hunt, over seconds: when shot from far off, at a wall, several round one player, and while somebody watches.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/pack.gd

const S := Hostile.State

var room := Room.new()
var seat: Room.Seat
var open := Vector3.ZERO
var checks := 0
var failures := 0
var blows: Array[int] = []  # the ticks at which one landed on the player
var _seq := 0
var _next := 900


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print(" ok   " if ok else " FAIL ", what)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	room.valley_seed = 77
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/silent_relay.json")
	root.add_child(room)
	room.send.connect(_heard)
	seat = room.join("Silva", "", 3).seat
	await _ticks(30)
	room.animals.clear()
	room.caller._until = 1 << 40
	open = room._ground(Vector3(8, 20, -240), 60.0)  # level snow
	await _shot_from_afar()
	await _at_a_wall()
	await _watched()
	await _round_one()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(0 if failures == 0 else 1)


## Somebody who shoots from beyond its leash is hunted for a while, and then let go.
func _shot_from_afar() -> void:
	for far: float in [58.0, 90.0]:
		_clear()
		var h := _foe("sentinel", 10.0)
		_put(room._ground(h.home + Vector3(0, 30, far), 90.0))
		await _ticks(20)
		h.damage(40, seat.id, Vector3.ZERO, 0.0)
		await _ticks(360)
		var gap := h.global_position.distance_to(seat.motor.pos)
		check(gap < far - 15.0, "shot from %d m it comes for whoever did it: %.0f m away after 6 s" % [far, gap])
		_put(room._ground(h.home + Vector3(0, 30, 85), 90.0))
		seat.yaw = PI
		await _ticks(1800)
		check(h.state == S.STILL and Hostile._flat(h.global_position - h.home).length() < 2.0, "and after a while it lets them be and goes home")


## With a wall between them it goes round. It doesn't swing at the planks.
func _at_a_wall() -> void:
	_clear()
	_put(open)
	var wall := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(5, 4, 0.3)
	wall.add_child(shape)
	wall.collision_layer = Config.LAYER_WORLD
	room.add_child(wall)
	wall.global_position = open + Vector3(0, 1.5, -0.9)
	await _ticks(2)
	var h := _foe("sentinel", 2.0)
	h.wake()
	h.target_id = seat.id
	var blind := 0
	var was := -1
	for i in 900:
		await _ticks(1)
		if h.state != was:
			was = h.state
			blind += int(was == S.WINDUP and not h._sees(seat.motor.pos))
		if not blows.is_empty():
			break
	check(blind == 0, "nothing winds up for a blow at a wall: %d times" % blind)
	check(not blows.is_empty(), "it finds the way round one")
	wall.free()


## An unwoken one can be held by looking, up to the moment the blow falls.
func _watched() -> void:
	for looking: bool in [true, false]:
		_clear()
		_put(open)
		seat.yaw = 0.0 if looking else PI
		var h := _foe("sentinel", 1.5)
		h.target_id = seat.id
		h._enter(S.WINDUP, Hostile.WINDUP_TIME)
		await _ticks(90)
		check(blows.is_empty() == looking, "a raised arm stops when you look at it" if looking else "and comes down when you don't")


## Four awake ones round one player who stands still: two press, two wait their turn at a distance, walking the way they face.
func _round_one() -> void:
	_clear()
	_put(open)
	var pack: Array[Hostile] = []
	for i in 4:
		var h := _foe("sentinel", 14.0, (i - 1.5) * 2.5)
		h.wake()
		h.target_id = seat.id
		pack.append(h)
	var crowded := 0
	var sideways := 0
	var walking := 0
	for i in 1500:
		await _ticks(1)
		for h in pack:
			var v := Hostile._flat(h.velocity)
			if h.state == S.AWAKE and v.length() > 1.0:
				walking += 1
				sideways += int(v.normalized().dot(h._ahead()) < 0.5)
			for o in pack:
				crowded += int(o.id > h.id and Hostile._flat(o.global_position - h.global_position).length() < 1.1)
	var together := 0
	for i in range(1, blows.size()):
		together += int(blows[i] - blows[i - 1] < 20)
	check(together == 0, "a third of a second at least between two blows: %d came closer" % together)
	check(crowded < 600, "they keep out of one another: %.1f s shoulder to shoulder of 25" % (crowded / 60.0))
	check(sideways < walking * 0.2, "their feet go where they face: sideways %d %% of the time" % (100 * sideways / maxi(walking, 1)))
	check(blows.size() >= 10, "and they do press: %d blows" % blows.size())


func _heard(_to: Room.Seat, text: String) -> void:
	var m := Protocol.parse_server(text)
	if m.t == "ev":
		for e: Array in m.e:
			if e[0] == "hit":
				blows.append(room.tick)


func _ticks(n: int, move := Vector2.ZERO) -> void:
	for i in n:
		_seq += 1
		seat.hp = 1000
		room.commands(seat, [[_seq, move, seat.yaw, 0.0, 0]], room.tick)
		await physics_frame


func _put(at: Vector3) -> void:
	seat.motor = PlayerMotor.MotorState.new()
	seat.motor.who = seat.look
	seat.motor.pos = at
	seat.yaw = 0.0


func _foe(kind: String, ahead: float, aside := 0.0) -> Hostile:
	_next += 1
	var h := Hostile.create(_next, kind, room._ground(open + Vector3(aside, 6, -ahead)), 0)
	h.active = true
	h._called = true
	room.add_child(h)
	room.hostiles.append(h)
	return h


func _clear() -> void:
	for h in room.hostiles:
		h.queue_free()
	room.hostiles.clear()
	room.lances.clear()
	room.rings.clear()
	blows.clear()
