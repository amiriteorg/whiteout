extends Room
## Time only the authoritative simulation. The snapshot interval includes encoding and sending to every peer.

var running := false
var steps := PackedInt64Array()
var totals := {}
var active_us := 0


func _physics_process(delta: float) -> void:
	var before := Time.get_ticks_usec()
	super(delta)
	if running:
		var us := Time.get_ticks_usec() - before
		steps.append(us)
		active_us += us


func _time(key: String, from: int) -> void:
	if running:
		totals[key] = totals.get(key, 0) + Time.get_ticks_usec() - from


func _step_seat(seat: Room.Seat) -> void:
	var before := Time.get_ticks_usec()
	super(seat)
	_time("players", before)


func _step_animals() -> void:
	var before := Time.get_ticks_usec()
	super()
	_time("animals", before)


func _step_hostiles() -> void:
	var before := Time.get_ticks_usec()
	super()
	_time("hostiles", before)


func _snapshot() -> void:
	var before := Time.get_ticks_usec()
	super()
	_time("snapshots", before)


func _step_magic() -> void:
	var before := Time.get_ticks_usec()
	super()
	_time("magic", before)
