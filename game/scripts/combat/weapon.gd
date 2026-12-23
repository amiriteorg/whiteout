class_name Weapon
## Everything that can be held. Timing is counted in commands so the client can predict it exactly; damage is server-only.
##
## how: "hit"    lands at once (gust launcher, rifle)
##      "draw"   held fire charges, letting go looses (bow, staff orb); a tap still does something
##      "bolt"   one press, one bolt in the air
##      "melee"  a chain of three swings; aim raises the shield

## `small` is a sidearm: that much of its full size, and it hangs at the hip. Everybody has one weapon on the back and one there; the rest is in the rucksack.
const KINDS := [
	{"name": "Gust launcher", "model": "launcher", "small": 0.66, "how": "hit", "mag": 14, "cooldown": 10, "reload": 66, "damage": 16, "range": 45.0,
		"spread": 0.012, "auto": true, "push": 4.5, "poise": 8, "kick": 0.12, "climb": 0.004},
	{"name": "Long rifle", "model": "longbow_rifle", "how": "hit", "mag": 5, "cooldown": 52, "reload": 100, "damage": 65, "range": 170.0,
		"spread": 0.0, "auto": false, "push": 3.0, "poise": 40, "kick": 0.42, "climb": 0.035},
	{"name": "Short bow", "model": "short_bow", "how": "draw", "mag": 0, "cooldown": 16, "reload": 0, "damage": 62, "least": 18, "charge": 40, "range": 120.0,
		"speed": 60.0, "slowest": 34.0, "drop": 9.8, "push": 1.5, "poise": 26, "kick": 0.12, "climb": 0.0, "auto": false, "spread": 0.0, "shaft": "arrow"},
	{"name": "Crossbow", "model": "crossbow", "small": 0.62, "how": "bolt", "mag": 1, "cooldown": 20, "reload": 108, "damage": 95, "range": 160.0,
		"speed": 78.0, "slowest": 78.0, "drop": 6.0, "push": 5.0, "poise": 80, "pierce": 1, "kick": 0.36, "climb": 0.02, "auto": false, "spread": 0.0, "shaft": "bolt"},
	{"name": "Frost staff", "model": "frost_staff", "how": "draw", "mag": 0, "cooldown": 20, "reload": 0, "damage": 55, "least": 18, "charge": 52, "range": 70.0,
		"speed": 24.0, "slowest": 40.0, "drop": 0.0, "push": 2.0, "poise": 14, "slow": 150, "blast": 3.5, "kick": 0.1, "climb": 0.0, "auto": false, "spread": 0.0,
		"shaft": "frost"},
	{"name": "Axe and shield", "model": "axe", "off": "shield", "how": "melee", "mag": 0, "cooldown": 26, "reload": 0, "damage": 34, "last": 52, "range": 2.7,
		"push": 3.5, "poise": 38, "kick": 0.16, "climb": 0.0, "auto": true, "spread": 0.0},
	{"name": "Bell mace and shield", "model": "bell_mace", "off": "shield", "how": "melee", "mag": 0, "cooldown": 28, "reload": 0, "damage": 28, "last": 46, "range": 2.6,
		"push": 4.5, "poise": 52, "kick": 0.18, "climb": 0.0, "auto": true, "spread": 0.0},
]
## What a lance becomes when a shield throws it back.
const THROWN_BACK := {"name": "Lance", "how": "bolt", "range": 90.0, "drop": 0.0, "push": 8.0, "poise": 140, "damage": 80}
const SWAP_TICKS := 18
const CHAIN_TICKS := 52  # wait longer than this and the swings start over
const PARRY_TICKS := 13  # a shield raised this recently throws things back


class WeaponState:
	var slot := 0
	var ids := [0, 1]
	var ammo := [14, 5]
	var cooldown := 0
	var reload := 0
	var held := 0
	var draw := 0  # ticks the string or the charge has been held
	var chain := 0  # which swing comes next
	var since := 0  # ticks since the last swing
	var guard := 0  # ticks the shield has been up
	var power := 1.0  # 0..1, of the shot that just left

	static func of(who: int) -> WeaponState:
		var w := WeaponState.new()
		w.carry(Kit.of(who, "weapons"))
		return w

	func carry(what: Array) -> void:
		ids = what.duplicate()
		ammo = [KINDS[ids[0]].mag, KINDS[ids[1]].mag]

	func pack() -> Array:
		return [slot, ammo[0], ammo[1], cooldown, reload, held, ids[0], ids[1], draw, chain, since, guard]

	func restore(a: Array) -> void:
		slot = clampi(int(a[0]), 0, 1)
		ammo = [int(a[1]), int(a[2])]
		cooldown = int(a[3])
		reload = int(a[4])
		held = int(a[5])
		ids = [clampi(int(a[6]), 0, KINDS.size() - 1), clampi(int(a[7]), 0, KINDS.size() - 1)]
		draw = int(a[8])
		chain = int(a[9])
		since = int(a[10])
		guard = int(a[11])

	func id() -> int:
		return ids[slot]

	func kind() -> Dictionary:
		return KINDS[ids[slot]]

	func blocking() -> bool:
		return guard > 0

	## 0..1: how far the string or the charge is.
	func drawn() -> float:
		return float(draw) / kind().charge if kind().how == "draw" else 0.0

	## Puts another weapon in the hand and returns the one that was there.
	func take(new_id: int) -> int:
		var old: int = ids[slot]
		ids[slot] = new_id
		ammo[slot] = KINDS[new_id].mag
		reload = 0
		draw = 0
		guard = 0
		cooldown = SWAP_TICKS
		return old


## Advances one command and returns true when something leaves the weapon (or the blade).
static func step(w: WeaponState, buttons: int, can_fire: bool) -> bool:
	var pressed := buttons & ~w.held
	var released := w.held & ~buttons
	w.held = buttons
	w.cooldown = maxi(w.cooldown - 1, 0)
	w.since = mini(w.since + 1, 1000)
	if pressed & Config.B_SWAP:
		w.slot = 1 - w.slot
		w.reload = 0
		w.draw = 0
		w.guard = 0
		w.cooldown = SWAP_TICKS
		return false
	var kind: Dictionary = w.kind()
	match kind.how:
		"draw":
			if not can_fire:
				w.draw = 0
			elif buttons & Config.B_FIRE and w.cooldown == 0:
				w.draw = mini(w.draw + 1, kind.charge)
			elif released & Config.B_FIRE and w.draw > 0:
				# A tap is a quick weak shot; a full draw is worth more than its share.
				w.power = pow(float(w.draw) / kind.charge, 1.3)
				w.draw = 0
				w.cooldown = kind.cooldown
				return true
			return false
		"melee":
			var raised := buttons & Config.B_AIM != 0 and can_fire and w.cooldown == 0
			w.guard = mini(w.guard + 1, 1000) if raised else 0
			if w.since > CHAIN_TICKS:
				w.chain = 0
			if buttons & Config.B_FIRE and can_fire and w.cooldown == 0:
				w.power = 1.0 if w.chain == 2 else 0.0
				w.cooldown = kind.cooldown + (14 if w.chain == 2 else 0)
				w.chain = (w.chain + 1) % 3
				w.since = 0
				w.guard = 0
				return true
			return false
	if w.reload > 0:
		w.reload -= 1
		if w.reload == 0:
			w.ammo[w.slot] = kind.mag
		return false
	var wants_reload: bool = buttons & Config.B_RELOAD != 0 and w.ammo[w.slot] < kind.mag
	if wants_reload or (w.ammo[w.slot] == 0 and w.cooldown == 0):
		w.reload = kind.reload
		return false
	var trigger := buttons if kind.auto else pressed
	if trigger & Config.B_FIRE and can_fire and w.cooldown == 0 and w.ammo[w.slot] > 0:
		w.ammo[w.slot] -= 1
		w.cooldown = kind.cooldown
		w.power = 1.0
		return true
	return false


## How fast the thing leaves, for whatever flies.
static func speed(kind: Dictionary, power: float) -> float:
	return lerpf(kind.slowest, kind.speed, power)


static func damage(kind: Dictionary, power: float) -> int:
	if kind.how == "melee":
		return kind.last if power > 0.5 else kind.damage
	return roundi(lerpf(kind.get("least", kind.damage), kind.damage, power))
