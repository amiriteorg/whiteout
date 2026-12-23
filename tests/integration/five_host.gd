extends SceneTree
## Only the test host knows the scenario and profile counters. No extra network commands.

class Host extends "res://scripts/server/server_main.gd":
	var sent := 0

	func _send(client: Client, text: String) -> void:
		var before := _bytes_out
		super(client, text)
		if _bytes_out > before:
			sent += text.to_utf8_buffer().size()


var host := Host.new()
var room := Room.new()
var meter := preload("five_room.gd").new()
var control: String
var started := 0
var vacant := false
var waiting_for_thread := false


func _initialize() -> void:
	_start.call_deferred()


func _start() -> void:
	control = Args.parse().control
	room.valley_seed = 77  # same first night as the Caller test
	host.room = room
	root.add_child(host)
	room.valley_seed = 0
	physics_frame.connect(_poll)


func _report(row: Dictionary) -> void:
	print("FIVE ", JSON.stringify(row))


func _poll() -> void:
	if room.tick % 6 != 0:
		return
	var empty := room.seats.all(func(s: Room.Seat) -> bool: return s == null)
	if empty != vacant:
		vacant = empty
		_report({"empty": empty})
	if waiting_for_thread and room.first.bound() == 1:
		waiting_for_thread = false
		_report({"pass": true})
	if not FileAccess.file_exists(control):
		return
	var cmd := FileAccess.get_file_as_string(control)
	DirAccess.remove_absolute(control)
	match cmd:
		"start":
			started = Time.get_ticks_msec()
			host.sent = 0
			room.step_probe = meter.record
			_report({"start": OS.get_static_memory_usage(), "players": room.player_count()})
		"stats":
			room.step_probe = Callable()
			var us := meter.steps
			us.sort()
			_report({"stats": {"ms": Time.get_ticks_msec() - started, "memory": OS.get_static_memory_usage(), "bytes": host.sent,
				"ticks": us.size(), "p95_us": us[int(us.size() * 0.95)], "p99_us": us[int(us.size() * 0.99)],
				"max_us": us[-1], "total_us": meter.active_us, "sections_us": meter.totals}})
		"pass":
			_late()
		"finish":
			room.lose()
		"mark":
			_pin()
			_report({"marked": room.case.pinned.size()})
		"stop":
			quit()


func _pin() -> void:
	var pair: Dictionary = room.case.data.conflicts[0]
	for id: String in [pair.left, pair.right]:
		room.case._grant(0, id)
		room.case.share(0, id)
	room.case.pin(pair.id, true)


## The touring bot doesn't investigate. Arrange one non-default instance of every shared system.
## The existing seats get events; the late seat gets only the welcome and private baseline.
func _late() -> void:
	if room.ended or room.player_count() != 4:
		_report({"failed": "expected a live party of four"})
		return
	# During a long game the Gaunt may already have taken somebody. Also exercise that case in smoke runs.
	if room.caller.ring.is_empty():
		var previous := room.seats[2]
		previous.motor.pos = room._ground(room.world.landmarks.lake + Vector3.UP * 6.0)
		if not room.caller._shut_in(previous):
			_report({"failed": "no space for initial ring"})
			return
	room.caller._free("lost")
	# The old ring collider is queued for deletion. Wait for it to leave the physics space.
	await process_frame
	await physics_frame
	_pin()
	for i in room.case.data.stages.size():
		if room.case.data.stages[i].id == "pass":
			room.case.stage = i
	room.case.outcome = "solved"
	room.case.public.emit("obj", room.case.objective())
	room.hoard._open(room.hoard.chests[0], null, true)
	room.seven.lose("snow", room.seats[0])
	room._open_seal("eyrie")
	var held := room.seats[1]
	room._spawn(held)
	held.motor.pos = room._ground(room.world.landmarks.lake + Vector3.UP * 6.0)
	var leader := room.seats[0]
	room._spawn(leader)
	leader.motor.pos = room.first.stones[0].pos + Vector3.RIGHT * 2.0
	if not room.caller._shut_in(held):
		_report({"failed": "no space for ring"})
		return
	var result := room._act(leader, "stone_0", "strike", "")
	if result != "":
		_report({"failed": "could not strike stone: " + result})
		return
	room.first.stones[0].taken = 0.99
	waiting_for_thread = true
