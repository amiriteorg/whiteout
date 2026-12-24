class_name Skipping
extends RefCounted
## When every circle has somebody in it, a ripple runs out across the ice. There are never more than three, for
## whoever wants to play. Only a jump from your own circle counts. A missed beat costs this try, never a beat the party has already cleared.

const EARLY := 28
const LATE := 48

var room: Room
var count := 0
var standing := 0
var score := 0
var due := 0
var jumped := 0
var _places := {}  # seat -> circle bit at the start of this beat


func _init(r: Room) -> void:
	room = r


func state() -> Array:
	return [count, standing, score, due, jumped]


func _place(s: Room.Seat) -> int:
	var feet := s.motor.pos
	if not s.alive() or s.motor.mount != 0 or absf(feet.y) > 1.25 or feet.distance_squared_to(IceDance.MIDDLE) > 64.0:
		return 0
	feet.y = 0
	for i in count:
		if feet.distance_squared_to(IceDance.circle(count, score, i)) <= IceDance.RADIUS * IceDance.RADIUS:
			return 1 << i
	return 0


func _stop() -> void:
	due = 0
	jumped = 0
	_places.clear()


func step() -> void:
	if room.ended or score == IceDance.ROUNDS:
		return
	var n := 0
	for s in room.seats:
		if s != null and s.connected:
			n += 1
	n = mini(n, Config.TEAM)
	var changed := n != count
	if changed:
		count = n
		_stop()
	var before := standing
	var was := due
	var hits := jumped
	var all := (1 << count) - 1
	standing = 0
	if due == 0:
		for s in room.seats:
			if s != null and s.connected and s.motor.grounded:
				var bit := _place(s)
				standing |= bit
				if bit != 0:
					_places[s.id] = bit
				else:
					_places.erase(s.id)
		if count > 0 and standing == all:
			due = room.tick + IceDance.windup(count, score)
	else:
		for s in room.seats:
			if s != null and s.connected and _places.has(s.id) and _place(s) == _places[s.id]:
				standing |= _places[s.id]
		if standing != all or room.tick > due + LATE:
			_stop()
		elif room.tick >= due - EARLY:
			for event in room.events:
				if event[0] == "fx" and int(event[2]) & PlayerMotor.FX_JUMP and _places.has(event[1]):
					jumped |= _places[event[1]]
			if jumped == all and room.tick >= due:
				var finder: int = _places.find_key(1)  # the first circle holds the page
				score += 1
				_stop()
				standing = 0
				if score == IceDance.ROUNDS:
					room.hoard.unearth(IceDance.MIDDLE)
					room.case.ice_page(finder)
	if changed or standing != before or was != due or hits != jumped:
		room.events.append(["skipping", state()])
