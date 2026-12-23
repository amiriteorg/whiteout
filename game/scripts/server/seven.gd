class_name Seven
## The seven flames at the lodge. While one burns the night can be won; when the last goes out it is over for everybody at once,
## so nobody ever sits out while the others play on.
##
## Two things put one out: somebody who fell is left lying until the cold has them, and somebody is left in the Gaunt's ring too long.
## Two things light one: a sealed chest opened, and a friend brought out of the ring by the signs.

const ALL := 7
const LEFT := 150 * Config.TICK_RATE  # this long in the ring and a flame goes out, once

var room: Room
var lit := ALL
var out: Array[Array] = []  # [why, seat id, name] for every flame that went out, for the last page
var _ring: Dictionary = {}  # the ring being counted
var _held := 0


func _init(in_room: Room) -> void:
	room = in_room


func reset() -> void:
	lit = ALL
	out.clear()
	_ring = {}
	_held = 0


func step() -> void:
	var ring := room.caller.ring
	if ring.is_empty():
		_ring = {}
		_held = 0
		return
	if not is_same(ring, _ring):
		_ring = ring
		_held = 0
	_held += 1
	if _held == LEFT:
		lose("ice", room.seats[ring.id])


## Once somebody is through the gate the night is as good as won, and it can't be taken from them.
func _counts() -> bool:
	return not room.ended and not room.first.over() and not room.seats.any(func(s: Room.Seat) -> bool: return s != null and s.escaped)


func lose(why: String, seat: Room.Seat) -> void:
	if seat == null or not seat.connected or lit == 0 or not _counts():
		return
	lit -= 1
	out.append([why, seat.id, seat.name])
	room.events.append(["flame", lit, why, seat.id])
	if lit == 0:
		room.lose()


func light(why: String, seat: Room.Seat) -> void:
	if lit == ALL or not _counts():
		return
	lit += 1
	room.events.append(["flame", lit, why, seat.id if seat != null else -1])
