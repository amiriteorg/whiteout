extends RefCounted
## Room sends phase boundaries only while this observer is connected. Keep the clock and samples out of production.

var steps := PackedInt64Array()
var totals := {}
var active_us := 0
var _start := 0
var _last := 0


func record(section: StringName) -> void:
	var now := Time.get_ticks_usec()
	if section == &"begin":
		_start = now
	else:
		totals[section] = totals.get(section, 0) + now - _last
		if section == &"snapshots":
			steps.append(now - _start)
			active_us += now - _start
	_last = now
