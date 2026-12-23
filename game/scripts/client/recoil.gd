class_name Recoil
## What a shot does to the view: it climbs over a few frames, waits for the next one and then sinks back most of the way. Whoever pulls down
## against it has done part of that already, and is never pushed below where they are pointing.

const RISE := 26.0  # per second: how soon the climb has happened
const WAIT := 0.11  # seconds before it sinks again
const SINK := 7.0  # per second
const SHARE := 0.8  # of the climb comes back by itself

var _to_come := Vector2.ZERO  # still to climb: yaw, pitch
var _to_sink := Vector2.ZERO
var _since := 1.0
var _left := Vector2.ZERO  # where the view was when this last ran
var _known := false


func kick(up: float, side: float) -> void:
	_to_come += Vector2(side, up)
	_since = 0.0


func clear() -> void:
	_to_come = Vector2.ZERO
	_to_sink = Vector2.ZERO
	_known = false


## Takes where the view is and returns by how much to move it.
func step(delta: float, yaw: float, pitch: float) -> Vector2:
	if _known and _to_sink != Vector2.ZERO:
		var own := Vector2(wrapf(yaw - _left.x, -PI, PI), pitch - _left.y)
		_to_sink = Vector2(_undone(_to_sink.x, own.x), _undone(_to_sink.y, own.y))
	_since += delta
	var up := _to_come * (1.0 - exp(-RISE * delta))
	_to_come -= up
	_to_sink += up * SHARE
	var down := Vector2.ZERO
	if _since > WAIT:
		down = _to_sink * (1.0 - exp(-SINK * delta))
		_to_sink -= down
	if _to_come.length() < 0.00001:
		_to_come = Vector2.ZERO
	if _to_sink.length() < 0.00001:
		_to_sink = Vector2.ZERO
	var by := up - down
	_left = Vector2(yaw, pitch) + by
	_known = true
	return by


## What is left to sink after the player has moved the view by `own`: only a pull against the climb counts.
static func _undone(left: float, own: float) -> float:
	if left * own >= 0.0:
		return left
	return signf(left) * maxf(absf(left) - absf(own), 0.0)
