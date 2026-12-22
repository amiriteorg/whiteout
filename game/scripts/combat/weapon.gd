class_name Weapon
## The burst launcher. Timing is counted in commands so the client can predict it exactly; damage is server-only.

const MAGAZINE := 12
const COOLDOWN := 13  # ticks, ~0.22 s
const RELOAD := 66  # ticks, 1.1 s
const DAMAGE := 20
const RANGE := 38.0


class WeaponState:
	var ammo := MAGAZINE
	var cooldown := 0
	var reload := 0

	func pack() -> Array:
		return [ammo, cooldown, reload]

	func restore(a: Array) -> void:
		ammo = int(a[0])
		cooldown = int(a[1])
		reload = int(a[2])


## Advances one command and returns true when a shot leaves the muzzle.
static func step(w: WeaponState, buttons: int, can_fire: bool) -> bool:
	w.cooldown = maxi(w.cooldown - 1, 0)
	if w.reload > 0:
		w.reload -= 1
		if w.reload == 0:
			w.ammo = MAGAZINE
		return false
	var wants_reload := buttons & Config.B_RELOAD != 0 and w.ammo < MAGAZINE
	if wants_reload or (w.ammo == 0 and w.cooldown == 0):
		w.reload = RELOAD
		return false
	if buttons & Config.B_FIRE and can_fire and w.cooldown == 0 and w.ammo > 0:
		w.ammo -= 1
		w.cooldown = COOLDOWN
		return true
	return false
