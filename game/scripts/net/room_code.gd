class_name RoomCode
## Eight letters that say both which room and where it is, so friends on the same network type one code and nothing else.
## 39 bits: which private range (2), the host's address inside it (24), and 13 random bits that make it this evening's room.
## The random part is a speed bump against strangers on the same Wi-Fi, not a password.

const LETTERS := "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no I, L, O, 0 or 1
const LENGTH := 8
const RANGES := [["192.168.0.0", 16], ["10.0.0.0", 8], ["172.16.0.0", 12], ["100.64.0.0", 10]]


## Returns "" when the address is not in a private range.
static func make(address: String, chance: int) -> String:
	var ip := _number(address)
	for i in RANGES.size():
		var free: int = 32 - RANGES[i][1]
		var base := _number(RANGES[i][0])
		if ip >= 0 and ip >> free == base >> free:
			var value := i << 37 | (ip & ((1 << free) - 1)) << 13 | (chance & 0x1FFF)
			var out := ""
			for n in LENGTH:
				out = LETTERS[value % LETTERS.length()] + out
				value /= LETTERS.length()
			return out
	return ""


## The host's address, or "" when this is not such a code.
static func address(code: String) -> String:
	if code.length() != LENGTH:
		return ""
	var value := 0
	for ch in code.to_upper():
		var digit := LETTERS.find(ch)
		if digit < 0:
			return ""
		value = value * LETTERS.length() + digit
	if value >> 39 != 0:
		return ""
	var i := value >> 37
	var free: int = 32 - RANGES[i][1]
	var inside := value >> 13 & 0xFFFFFF
	if inside >> free != 0:
		return ""
	var ip := _number(RANGES[i][0]) | inside
	return "%d.%d.%d.%d" % [ip >> 24 & 255, ip >> 16 & 255, ip >> 8 & 255, ip & 255]


## This device's address on the network friends are most likely to share: Wi-Fi and cable first, tunnels last.
static func local_address() -> String:
	var best := ""
	var best_rank := 99
	for card: Dictionary in IP.get_local_interfaces():
		for a: String in card.addresses:
			var ip := _number(a)
			for i in RANGES.size():
				var free: int = 32 - RANGES[i][1]
				if ip >= 0 and ip >> free == _number(RANGES[i][0]) >> free:
					var rank := i + (0 if String(card.name) in ["en0", "wlan0", "eth0"] else 10)
					if rank < best_rank:
						best_rank = rank
						best = a
	return best


static func _number(address_: String) -> int:
	var parts := address_.split(".")
	if parts.size() != 4:
		return -1
	var out := 0
	for p in parts:
		if not p.is_valid_int() or p.to_int() < 0 or p.to_int() > 255:
			return -1
		out = out << 8 | p.to_int()
	return out
