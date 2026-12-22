class_name Weapon
## Two weapons. Timing is counted in commands so the client can predict it exactly; damage is server-only.

const KINDS := [
	{"name": "Gust launcher", "model": "launcher", "mag": 14, "cooldown": 10, "reload": 66, "damage": 16, "range": 45.0,
		"spread": 0.012, "auto": true},
	{"name": "Long rifle", "model": "longbow_rifle", "mag": 5, "cooldown": 52, "reload": 100, "damage": 65, "range": 170.0,
		"spread": 0.0, "auto": false},
]
const SWAP_TICKS := 18


class WeaponState:
	var slot := 0
	var ammo := [KINDS[0].mag, KINDS[1].mag]
	var cooldown := 0
	var reload := 0
	var held := 0

	func pack() -> Array:
		return [slot, ammo[0], ammo[1], cooldown, reload, held]

	func restore(a: Array) -> void:
		slot = clampi(int(a[0]), 0, 1)
		ammo = [int(a[1]), int(a[2])]
		cooldown = int(a[3])
		reload = int(a[4])
		held = int(a[5])

	func kind() -> Dictionary:
		return KINDS[slot]


## Advances one command and returns true when a shot leaves the muzzle.
static func step(w: WeaponState, buttons: int, can_fire: bool) -> bool:
	var pressed := buttons & ~w.held
	w.held = buttons
	w.cooldown = maxi(w.cooldown - 1, 0)
	if pressed & Config.B_SWAP:
		w.slot = 1 - w.slot
		w.reload = 0
		w.cooldown = SWAP_TICKS
		return false
	var kind: Dictionary = KINDS[w.slot]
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
		return true
	return false
