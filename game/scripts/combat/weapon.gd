class_name Weapon
## Everything that can be held. Timing is counted in commands so the client can predict it exactly; damage is server-only.
##
## how: "hit"    lands at once (gust launcher, rifle)
##      "draw"   held fire charges, letting go looses (bow, staff orb); a tap still does something
##      "bolt"   one press, one bolt in the air
##      "melee"  a chain of three swings; aim raises the guard, and a blow out of the guard is its own (`counter`); one from high up is a dive

## `small` is a sidearm: that much of its full size, and it hangs at the hip; in the hand it is `held`, or full size. Everybody has one weapon on the back and one there; the rest is in the rucksack.
const KINDS := [
	{"name": "Gust launcher", "model": "launcher", "small": 0.66, "how": "hit", "mag": 14, "cooldown": 10, "reload": 66, "damage": 16, "range": 45.0,
		"spread": 0.030, "auto": true, "push": 4.5, "poise": 8, "kick": 0.10, "climb": 0.009},
	{"name": "Long rifle", "model": "longbow_rifle", "how": "hit", "mag": 5, "cooldown": 52, "reload": 100, "damage": 65, "range": 170.0,
		"spread": 0.0, "auto": false, "push": 3.0, "poise": 40, "kick": 0.42, "climb": 0.035},
	{"name": "Short bow", "model": "short_bow", "how": "draw", "mag": 0, "cooldown": 16, "reload": 0, "damage": 62, "least": 18, "charge": 40, "range": 120.0,
		"speed": 60.0, "slowest": 34.0, "drop": 9.8, "push": 1.5, "poise": 26, "kick": 0.12, "climb": 0.0, "auto": false, "spread": 0.0, "shaft": "arrow"},
	{"name": "Crossbow", "model": "crossbow", "small": 0.62, "how": "bolt", "mag": 1, "cooldown": 20, "reload": 108, "damage": 95, "range": 160.0,
		"speed": 78.0, "slowest": 78.0, "drop": 6.0, "push": 5.0, "poise": 80, "pierce": 1, "kick": 0.36, "climb": 0.02, "auto": false, "spread": 0.0, "shaft": "bolt"},
	{"name": "Frost staff", "model": "frost_staff", "how": "draw", "mag": 0, "cooldown": 20, "reload": 0, "damage": 55, "least": 18, "charge": 52, "range": 70.0,
		"speed": 24.0, "slowest": 40.0, "drop": 0.0, "push": 2.0, "poise": 14, "slow": 150, "blast": 3.5, "kick": 0.1, "climb": 0.0, "auto": false, "spread": 0.0,
		"shaft": "frost"},
	{"name": "Axe and shield", "model": "axe", "off": "shield", "how": "melee", "mag": 0, "cooldown": 26, "reload": 0, "damage": 34, "last": 52, "range": 2.7, "pace": 1.0, "counter": BASH,
		"push": 3.5, "poise": 38, "kick": 0.16, "climb": 0.0, "auto": true, "spread": 0.0},
	{"name": "Bell mace and shield", "model": "bell_mace", "off": "shield", "how": "melee", "mag": 0, "cooldown": 28, "reload": 0, "damage": 28, "last": 46, "range": 2.6, "pace": 1.0, "counter": BASH,
		"push": 4.5, "poise": 52, "kick": 0.18, "climb": 0.0, "auto": true, "spread": 0.0},
	{"name": "Short sword", "model": "short_sword", "small": 0.74, "held": 0.8, "how": "melee", "mag": 0, "cooldown": 19, "reload": 0, "damage": 24, "last": 40, "range": 2.5, "pace": 0.72,
		"counter": THRUST, "push": 2.2, "poise": 24, "kick": 0.12, "climb": 0.0, "auto": true, "spread": 0.0},
]
## Everything an arm can do with something that is swung. `land`: ticks from the press until it arrives, as the clip shows it; the weapon's `pace`
## shortens it. `rest`: ticks on top of the weapon's own. `arc`: cosine of the half angle. `side`: 1 sweeps from right to left, -1 back, 0 comes
## straight. The other numbers multiply what the weapon says.
enum {CUT, RETURN, OVERHEAD, BASH, THRUST, PLUNGE}
const BLOWS := [
	{"clip": "a", "land": 10, "rest": 0, "arc": 0.2, "side": 1, "reach": 1.0, "hurt": 1.0, "poise": 1.0, "push": 1.0},
	{"clip": "b", "land": 10, "rest": 0, "arc": 0.2, "side": -1, "reach": 1.0, "hurt": 1.0, "poise": 1.0, "push": 1.0},
	{"clip": "c", "land": 18, "rest": 14, "arc": 0.75, "side": 0, "reach": 1.12, "hurt": 1.0, "poise": 1.7, "push": 1.8},
	{"clip": "bash", "land": 6, "rest": 6, "arc": 0.4, "side": 0, "reach": 0.85, "hurt": 0.4, "poise": 2.8, "push": 2.6},
	{"clip": "thrust", "land": 8, "rest": 6, "arc": 0.9, "side": 0, "reach": 1.4, "hurt": 1.5, "poise": 1.2, "push": 1.0},
	{"clip": "plunge", "land": 0, "rest": 20, "arc": -1.0, "side": 0, "reach": 1.2, "hurt": 1.4, "poise": 2.6, "push": 2.0},
]
const SWEEP := 4  # ticks a blade takes from one side of its arc to the other
const EAGER_TICKS := 9  # a press this soon before the weapon is ready still counts
const HOT := 100  # as wild as a gust launcher gets
const HEAT := 19  # what one shot adds
const RIPOSTE_TICKS := 60  # after a blow that was turned, the next one lands harder for this long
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
	var eager := 0  # ticks a press still waits for the weapon to be ready
	var heat := 0  # 0..HOT: how far off the shots of a long burst go
	var shots := 0  # which shot this is: the same number strays the same way on both sides
	var riposte := 0  # ticks left in which a blow lands harder
	var power := 1.0  # 0..1, of the shot that just left
	var move := CUT  # which of BLOWS that was
	var stray := Vector2.ZERO  # and how far off it went, in radians

	static func of(who: int) -> WeaponState:
		var w := WeaponState.new()
		w.carry(Kit.of(who, "weapons"))
		return w

	func carry(what: Array) -> void:
		ids = what.duplicate()
		ammo = [KINDS[ids[0]].mag, KINDS[ids[1]].mag]

	func pack() -> Array:
		return [slot, ammo[0], ammo[1], cooldown, reload, held, ids[0], ids[1], draw, chain, since, guard, eager, heat, shots, riposte, move]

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
		eager = int(a[12])
		heat = int(a[13])
		shots = int(a[14])
		riposte = int(a[15])
		move = clampi(int(a[16]), 0, BLOWS.size() - 1)

	func id() -> int:
		return ids[slot]

	func kind() -> Dictionary:
		return KINDS[ids[slot]]

	func blocking() -> bool:
		return guard > 0

	## 0..1: how far the string or the charge is.
	func drawn() -> float:
		return float(draw) / kind().charge if kind().how == "draw" else 0.0

	## Half the angle the next shot may stray by.
	func wander(aiming: bool) -> float:
		return float(kind().spread) * (0.08 + 0.92 * heat / HOT) * (0.6 if aiming else 1.0)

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


## Advances one command and returns true when something leaves the weapon (or the blade). `aloft`: high enough up to dive at the ground.
static func step(w: WeaponState, buttons: int, can_fire: bool, aloft := false) -> bool:
	var pressed := buttons & ~w.held
	w.held = buttons
	w.cooldown = maxi(w.cooldown - 1, 0)
	w.since = mini(w.since + 1, 1000)
	w.stray = Vector2.ZERO
	w.eager = EAGER_TICKS if pressed & Config.B_FIRE else maxi(w.eager - 1, 0)
	w.riposte = maxi(w.riposte - 1, 0)
	w.heat = maxi(w.heat - (1 if w.since < 16 else 4), 0)
	if not can_fire:
		w.eager = 0
	if pressed & Config.B_SWAP:
		w.slot = 1 - w.slot
		w.reload = 0
		w.draw = 0
		w.guard = 0
		w.eager = 0
		w.heat = 0
		w.cooldown = SWAP_TICKS
		return false
	var kind: Dictionary = w.kind()
	match kind.how:
		"draw":
			if not can_fire:
				w.draw = 0
			elif buttons & Config.B_FIRE and w.cooldown == 0:
				w.draw = mini(w.draw + 1, kind.charge)
			elif w.eager > 0 and w.cooldown == 0 and w.draw == 0:
				w.draw = 1  # a tap that came too soon goes off when the hand is ready
			elif not buttons & Config.B_FIRE and w.draw > 0:
				# A tap is a quick weak shot; a full draw is worth more than its share.
				w.power = strength(w.drawn())
				w.draw = 0
				w.eager = 0
				w.cooldown = kind.cooldown
				return true
			return false
		"melee":
			return _strike(w, kind, buttons, can_fire, aloft)
	if w.reload > 0:
		if w.eager == 0 or w.ammo[w.slot] == 0:
			w.reload -= 1
			if w.reload == 0:
				w.ammo[w.slot] = kind.mag
			return false
		w.reload = 0  # what is still loaded goes off rather than waiting for the rest
	var wants_reload: bool = buttons & Config.B_RELOAD != 0 and w.ammo[w.slot] < kind.mag
	if wants_reload or (w.ammo[w.slot] == 0 and w.cooldown == 0):
		w.reload = kind.reload
		return false
	if (w.eager > 0 or kind.auto and buttons & Config.B_FIRE) and can_fire and w.cooldown == 0 and w.ammo[w.slot] > 0:
		w.ammo[w.slot] -= 1
		w.cooldown = kind.cooldown
		w.power = 1.0
		w.eager = 0
		w.since = 0
		w.shots = (w.shots + 1) % 1000
		# The first shot goes where it is pointed; a long burst opens up. Which way each one goes is the same on both sides.
		var turn := fposmod(w.shots * 0.754877, 1.0) * TAU
		w.stray = Vector2.from_angle(turn) * w.wander(buttons & Config.B_AIM != 0) * sqrt(fposmod(w.shots * 0.569840, 1.0))
		w.heat = mini(w.heat + HEAT, HOT) if kind.spread > 0.0 else 0
		return true
	return false


## The same for both sides: one command for the weapon, and what a blow does to whoever strikes it.
static func use(w: WeaponState, body: CharacterBody3D, m: PlayerMotor.MotorState, yaw: float, pitch: float, buttons: int, alive: bool) -> bool:
	var swung: bool = w.kind().how == "melee"
	var above := swung and alive and PlayerMotor.aloft(body, m)
	var went := step(w, buttons, alive and not m.sliding and m.plunge == 0, above)
	if went and swung:
		PlayerMotor.throw_into(m, w.move, yaw, pitch)
	return went


static func _strike(w: WeaponState, kind: Dictionary, buttons: int, can_fire: bool, aloft: bool) -> bool:
	var up := buttons & Config.B_AIM != 0
	if w.since > CHAIN_TICKS:
		w.chain = 0
	var wants := w.eager > 0 or buttons & Config.B_FIRE != 0 and not up and not aloft
	if wants and can_fire and w.cooldown == 0:
		w.move = PLUNGE if aloft else (int(kind.counter) if up else w.chain)
		w.power = 1.0 if w.move == OVERHEAD or w.move == PLUNGE else 0.0
		w.cooldown = kind.cooldown + int(BLOWS[w.move].rest)
		w.chain = (w.chain + 1) % 3 if w.move <= OVERHEAD else 0
		w.since = 0
		w.guard = 0
		w.eager = 0
		return true
	# Once the blade has landed the guard may come up again: nobody has to stand there until the arm is back.
	var landed := w.cooldown == 0 or w.since > landing(kind, w.move) + SWEEP
	w.guard = mini(w.guard + 1, 1000) if up and can_fire and landed else 0
	return false


## Ticks from the press until the blow arrives.
static func landing(kind: Dictionary, move: int) -> int:
	return roundi(BLOWS[move].land * float(kind.pace))


## A shield covers whoever is behind it. A bare blade only turns what it meets in time.
static func covers(kind: Dictionary) -> bool:
	return kind.has("off")


## How fast the thing leaves, for whatever flies.
## What a string drawn that far gives the shot.
static func strength(drawn: float) -> float:
	return pow(drawn, 1.3)


## How far below the line of sight a shot let go now would be after `far` metres.
static func falls(kind: Dictionary, drawn: float, far: float) -> float:
	var time := far / speed(kind, strength(drawn))
	return 0.5 * kind.drop * time * time


static func speed(kind: Dictionary, power: float) -> float:
	return lerpf(kind.slowest, kind.speed, power)


static func damage(kind: Dictionary, power: float) -> int:
	if kind.how == "melee":
		return kind.last if power > 0.5 else kind.damage
	return roundi(lerpf(kind.get("least", kind.damage), kind.damage, power))


static func blow_damage(kind: Dictionary, move: int) -> int:
	return roundi(float(kind.last if move == OVERHEAD or move == PLUNGE else kind.damage) * BLOWS[move].hurt)
