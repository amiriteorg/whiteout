extends "play.gd"
## A minute and a half of the game as a film, picture and sound, played by the real client and its own host:
##   tools/godot.sh --path game --resolution 1280x720 --write-movie OUT.avi --fixed-fps 30 -s ../tools/capture/trailer.gd -- --solo [--only=party,heads]
## Every shot is staged through the room, like the pictures in play.gd. Nothing here tells who did it.


## Has the last word on where the camera is.
class Lens:
	extends Node
	var rig: CameraRig
	var shot: Callable  # seconds into the shot -> [from, at, field of view]
	var t := 0.0

	func _process(delta: float) -> void:
		if shot.is_valid():
			t += delta
			var s: Array = shot.call(t)
			rig.regard(s[0], s[1], s[2])


var lens := Lens.new()
var words: CanvasLayer
var moving := {}  # seat id -> [yaw, pitch, buttons, move]
var _seq := 1000
var dark := ColorRect.new()  # over everything while a shot is being set up


func _run() -> void:
	only = String(Args.parse().get("only", "")).split(",", false)
	dark.color = Color.BLACK
	dark.set_anchors_preset(Control.PRESET_FULL_RECT)
	var over := CanvasLayer.new()
	over.layer = 100
	over.add_child(dark)
	root.add_child(over)
	client = (load("res://scripts/core/client_main.gd") as GDScript).new()
	root.add_child(client)
	lens.rig = client.rig
	lens.process_priority = 1000
	root.add_child(lens)
	while not client._started or not client.player.ready_to_play:
		await process_frame
	client.quality.fixed = true  # a film has all the time it wants for a frame
	client.quality.set_level(0)
	room = client._host.room
	seat = room.seats[0]
	words = client.get_children().filter(func(n: Node) -> bool: return n is CanvasLayer)[0]
	for i in range(1, 5):
		room.join(Kit.PEOPLE[i].name, "", i)
	room.company.lobby = false
	physics_frame.connect(_push)
	await _wait(1.0)
	client.hud._last_team_hint = ""
	for s: Room.Seat in room.seats:
		s.watching_until = 0
	if _wants("opening"):
		await _opening()
	words.visible = false
	for part: Array in [["party", _party], ["flight", _flight], ["body", _body], ["straw", _straw], ["fight", _fight], ["heads", _heads_film], ["friend", _friend], ["first", _first_film], ["title", _title_film]]:
		if _wants(part[0]):
			dark.visible = true
			lens.shot = Callable()
			moving.clear()
			client.input.release_all()
			await (part[1] as Callable).call()
	quit()


## The shot is ready: open the lens on it.
func _open(shot: Callable) -> void:
	lens.t = 0.0
	lens.shot = shot
	await _wait(0.15)
	dark.visible = false


func _push() -> void:
	_seq += 1
	for id: int in moving:
		var m: Array = moving[id]
		var s: Room.Seat = room.seats[id]
		if id == 0:
			client.input.yaw = m[0]
			client.input.pitch = m[1]
			_hold(m[3], m[2])
		else:
			room.commands(s, [[_seq, m[3], m[0], m[1], m[2]]], room.tick - 6)


## Everybody in a loose arrow, `ahead` first.
func _gather(at: Vector3, yaw: float, up := 4.0, wide := 1.9) -> void:
	var way := Vector3.FORWARD.rotated(Vector3.UP, yaw)
	var side := way.cross(Vector3.UP)
	for i in 5:
		var s: Room.Seat = room.seats[i]
		var there: Vector3 = at + side * [0.0, -1.0, 1.1, -2.0, 2.2][i] * wide - way * [0.0, 1.5, 1.2, 3.4, 3.0][i] * wide * 0.7
		var ground := room._ground(there + Vector3.UP * up, 60.0)
		if not ground.is_finite():
			ground = room._ground(there + Vector3.UP * 60.0, 140.0)
		s.motor = PlayerMotor.MotorState.new()
		s.motor.who = s.look
		s.motor.pos = ground + Vector3.UP * 0.05 if up < 20.0 else there
		s.hp = s.full()
		s.yaw = yaw
	client.input.yaw = yaw


func _clear_foes() -> void:
	for h in room.hostiles:
		if h == room.first.body:
			continue
		h.global_position += Vector3(0, 0, 900)
		h.home = h.global_position


func _opening() -> void:
	room.tell(seat, "opening", {"until": room.tick + 60 * 60, "lines": room.case.data.opening, "name": room.case.data.guide.name.title})
	dark.visible = false
	await _wait(11.0)
	client.opening.cancel()
	client.opening.finished.emit()


func _party() -> void:
	client.sky.change("clear", true)
	_clear_foes()
	var yaw := 1.2
	_gather(room.world.landmarks["lake"] + Vector3(72, 4, 36), yaw)
	for i in 5:
		moving[i] = [yaw, -0.05, Config.B_SPRINT, Vector2(0, -1)]
	var way := Vector3.FORWARD.rotated(Vector3.UP, yaw)
	await _wait(0.4)
	await _open(func(t: float) -> Array:
		var on: Vector3 = client.player.view_position
		return [on + way * (5.5 - t * 0.4) + way.cross(Vector3.UP) * (3.4 - t * 0.9) + Vector3.UP * 1.1, on + Vector3.UP * 1.1 - way * 1.5, 44.0])
	await _wait(5.0)


func _flight() -> void:
	client.sky.change("dusk", true)
	var yaw := 0.6
	_gather(room.world.landmarks["lake"] + Vector3(30, 44, 80), yaw, 44.0, 3.4)
	var way := Vector3.FORWARD.rotated(Vector3.UP, yaw)
	var side := way.cross(Vector3.UP)
	for i in 5:
		var s: Room.Seat = room.seats[i]
		s.motor.flying = true
		s.motor.vel = way * 14.0
		s.motor.pos += Vector3.UP * [0.0, 1.6, -1.2, 2.6, 0.8][i]
		moving[i] = [yaw, -0.07, 0, Vector2(0, -1)]
	await _wait(0.6)
	# Ahead of them, looking back, drifting slowly from one side to the other.
	await _open(func(t: float) -> Array:
		var on: Vector3 = client.player.view_position
		return [on + way * (10.0 - t * 0.4) + side * (6.0 - t * 1.9) + Vector3.UP * (-0.6 + t * 0.45), on + Vector3.UP * 0.9 - way * 2.0, 50.0])
	await _wait(6.0)


func _body() -> void:
	client.sky.change("dusk", true)
	var s: Array = room.world.spots["body"]
	var at := Vector3(s[0], s[1], s[2])
	_gather(at + Vector3(0, 4, -30), 0.0)
	await _open(func(t: float) -> Array:
		return [at + Vector3(4.6 - t * 0.35, 2.3 - t * 0.12, 4.2 - t * 0.3), at + Vector3(0, 0.3, 0), 40.0])
	await _wait(4.5)


## The two children in the birch wood. She turns her back on them, and they turn too.
func _straw() -> void:
	client.sky.change("dusk", true)
	_clear_foes()
	var one: Node3D = client.effigies._figures[2].node
	var two: Node3D = client.effigies._figures[3].node
	var ahead := Vector3(sin(one.rotation.y), 0, cos(one.rotation.y))
	var side := ahead.cross(Vector3.UP)
	var middle := (one.position + two.position) * 0.5
	var there := atan2(-ahead.x, -ahead.z)
	_gather(middle - ahead * 60.0 + Vector3.UP * 4.0, 0.0)
	_place(room._ground(middle - ahead * 3.4 + side * 0.5 + Vector3.UP * 4.0), there)
	moving[0] = [there, -0.02, Config.B_WALK, Vector2(0, -1)]
	await _wait(0.4)
	moving[0] = [there, -0.02, 0, Vector2.ZERO]
	await _open(func(t: float) -> Array:
		var on: Vector3 = client.player.view_position
		return [on - ahead * (1.7 - t * 0.1) - side * 0.75 + Vector3.UP * 1.4, middle + Vector3.UP * 0.8, 38.0])
	await _wait(2.6)
	moving[0] = [there + PI, -0.02, Config.B_WALK, Vector2(0, -1)]
	var from: Vector3 = client.player.view_position - ahead * 3.3 - side * 0.7 + Vector3.UP * 1.35
	lens.t = 0.0
	lens.shot = func(t: float) -> Array:
		return [from - ahead * t * 0.12, middle.lerp(client.player.view_position, 0.45) + Vector3.UP * 1.05, 36.0]
	await _wait(0.75)
	moving[0] = [there + PI, -0.02, 0, Vector2.ZERO]
	await _wait(2.9)


func _fight() -> void:
	client.sky.change("night", true)
	_clear_foes()
	var at: Vector3 = room._ground(room.world.landmarks["lake"] + Vector3(40, 8, 26))
	var yaw := 0.5
	var way := Vector3.FORWARD.rotated(Vector3.UP, yaw)
	var side := way.cross(Vector3.UP)
	_gather(at, yaw, 4.0, 1.5)
	await _wait(0.6)
	for i in 4:
		var h := _foe("sentinel", 5.0 + (i % 2) * 2.0, (i - 1.5) * 2.6)
		h.target_id = [0, 2, 4, 1][i]
		h.wake()
	_foe("warden", 11.0, 0.5).wake()
	for i in 5:
		room.seats[i].hp = 100000
		moving[i] = [yaw, -0.02, Config.B_AIM, Vector2.ZERO]
	await _open(func(t: float) -> Array:
		return [at + way * (1.2 + t * 0.5) + side * (7.2 - t * 0.5) + Vector3.UP * 1.0, at + way * (3.2 + t * 0.2) + Vector3.UP * 1.25, 50.0])
	for k in 9:
		for i in 5:
			var from := room.seats[i].motor.pos
			var foes := room.hostiles.filter(func(h: Hostile) -> bool: return h.state != Hostile.State.DOWN and h.global_position.distance_to(from) < 25.0)
			foes.sort_custom(func(a: Hostile, b: Hostile) -> bool: return a.global_position.distance_to(from) < b.global_position.distance_to(from))
			if foes:
				var to: Vector3 = foes[0].global_position - from
				moving[i][0] = atan2(-to.x, -to.z)
			moving[i][2] = Config.B_AIM | (Config.B_FIRE if (k + i) % 2 == 0 else 0)
		if k == 5:
			# Round to the other side of it for the second half.
			lens.t = 0.0
			lens.shot = func(t: float) -> Array:
				return [at + way * (7.4 - t * 0.4) - side * (3.0 - t * 0.6) + Vector3.UP * 0.9, at + Vector3.UP * 1.3, 46.0]
		await _wait(0.5)
	for s: Room.Seat in room.seats:
		s.hp = s.full()


func _heads_film() -> void:
	client.sky.change("night", true)
	_clear_foes()
	var middle: Vector3 = room._ground(room.world.landmarks["lake"] + Vector3(30, 8, 22))
	var row := room.hostiles.filter(func(h: Hostile) -> bool: return h.kind == "sentinel" and h.state != Hostile.State.DOWN)
	for i in mini(7, row.size()):
		row[i].spec = row[i].spec.merged({"sight": 0.0}, true)
		row[i].global_position = room._ground(middle + Vector3(i * 2.6 - 7.8, 8, absf(i - 3) * -1.7))
		row[i].yaw = [0.4, 2.6, -2.2, 3.0, 1.3, -2.9, 2.2][i]
		row[i].state = Hostile.State.STILL
		row[i].awake = false
	_gather(middle + Vector3(0, 4, 13), 0.0)
	for h in row:
		h.hushed_until = 0
	await _wait(1.2)
	await _open(func(t: float) -> Array:
		return [middle + Vector3(1.0 - t * 0.12, 1.9, 9.6 - t * 0.55), middle + Vector3(0, 1.4, -2.0), 42.0])
	await _wait(1.6)
	client.creatures._watcher = client.rig.camera.global_position
	client.creatures.heed(room.world.landmarks.relay + Vector3.UP * 8.0, 60.0)
	client.creatures._heeds_for = 63.5  # the film hasn't time for the dish
	await _wait(6.4)
	client.creatures.heed(Vector3.ZERO, 0.0)


func _friend() -> void:
	client.sky.change("dusk", true)
	_clear_foes()
	var c := room.caller
	var home: Vector3 = room.world.landmarks["lake"] + Vector3(34, 8, 26)
	_gather(home + Vector3(-90, 4, 60), 0.0)
	_place(room._ground(home), 0.6)
	c.prey = seat.id
	c.state = Caller.WATCHING
	c._stand(seat, 24.0)
	c._until = room.tick
	await _wait(0.5)
	var lamp := c.light
	var way := Vector3(lamp.x - seat.motor.pos.x, 0, lamp.z - seat.motor.pos.z).normalized()
	_place(room._ground(lamp - way * 13.0 + Vector3.UP * 4.0), atan2(-way.x, -way.z))
	await _wait(0.4)
	moving[0] = [atan2(-way.x, -way.z), -0.02, Config.B_WALK, Vector2(0, -1)]
	var side := way.cross(Vector3.UP)
	await _open(func(_t: float) -> Array:
		var on: Vector3 = client.player.view_position
		return [on - way * 1.5 + side * 0.62 + Vector3.UP * 1.55, lamp + Vector3.UP * 1.35 - side * 0.1, 40.0])
	await _until(func() -> bool: return seat.motor.pos.distance_to(lamp) < 6.3, 9.0)
	moving[0] = [atan2(-way.x, -way.z), -0.02, 0, Vector2.ZERO]
	await _wait(2.6)
	c._stand(seat, 9.0)
	c._unlight(seat)
	c.state = Caller.COMING
	c._until = room.tick + Caller.WARNS + Caller.COMES
	room.events.append(["comes", seat.id, c.pos.x, c.pos.y, c.pos.z])
	lens.shot = func(_t: float) -> Array:
		var on: Vector3 = client.player.view_position
		var to := Vector3(c.pos.x - on.x, 0, c.pos.z - on.z).normalized()
		return [on - to * 2.1 + to.cross(Vector3.UP) * 0.8 + Vector3.UP * 1.5, c.pos + Vector3.UP * 1.3, 46.0]
	await _wait(3.4)
	c.leave("")


func _first_film() -> void:
	var f := room.first
	var at := f.body.home
	client.sky.change("night", true)
	_gather(at + Vector3(3, 4, 13), 0.1)
	room.case.outcome = "solved"
	room.case.stage = room.case.data.stages.find_custom(func(s: Dictionary) -> bool: return s.id == "pass")
	room.case.public.emit("obj", room.case.objective())
	client.sky.change("night", true)
	await _wait(0.5)
	f.act(seat, "stone_0", "strike")
	f.stones[0].struck = true
	f.state = First.UP
	f.body.stand_up()
	room.events.append(["first", "wake", 0])
	await _open(func(t: float) -> Array:
		return [at + Vector3(2.4 - t * 0.3, 0.9, 16.5 - t * 0.7), at + Vector3(0, 2.6 + t * 0.12, 0), 44.0])
	await _wait(6.5)


func _title_film() -> void:
	client.sky.change("night", true)
	var at: Vector3 = room.world.landmarks["lake"]
	_gather(at + Vector3(0, 4, 60), 0.0)
	client.hud.visible = false
	var name_ := Look.label("WHITEOUT", Look.spaced(), 84, Look.IVORY)
	name_.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	name_.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	name_.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var over := CanvasLayer.new()
	over.add_child(name_)
	root.add_child(over)
	await _open(func(t: float) -> Array:
		name_.modulate.a = smoothstep(0.6, 2.2, t)
		return [at + Vector3(20 - t, 14.0 + t * 0.6, 78.0), at + Vector3(0, 22.0, -60), 50.0])
	await _wait(5.0)
