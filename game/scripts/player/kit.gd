class_name Kit
## Who can do what. Both sides read this table: the motor for how someone moves, the weapon code for what they carry, the host for
## what their spells do. Plan: docs/09-adventure-plan.md section 4.

const BASE := {
	"name": "", "model": "scout", "hp": 100, "weapons": [0, 1], "rolls": [0, 0, 0, 0],
	"sprint": 1.0, "air_jumps": 1, "dash": 1.0, "breath": 1.0, "ledge": 0.0, "slide": 1.0, "sink": 1.0, "glide": 1.0, "push": 1.0, "revive": 1.0,
	"sight": 1.0, "tame": false,
	"spells": ["bloom", "veil"],
}
## Cost in breath; how long until the next spell, in ticks; what the button shows.
const SPELLS := {
	"bloom": {"name": "Ice Bloom", "cost": 30.0, "rest": 45}, "veil": {"name": "White Veil", "cost": 38.0, "rest": 45},
	"frostline": {"name": "Frostline", "cost": 26.0, "rest": 30}, "lens": {"name": "The Long Look", "cost": 40.0, "rest": 45},
	"double": {"name": "Echo Double", "cost": 34.0, "rest": 45}, "thunder": {"name": "Thunderhead", "cost": 36.0, "rest": 55},
	"wolf": {"name": "Wolf Call", "cost": 55.0, "rest": 60}, "updraft": {"name": "Updraft", "cost": 36.0, "rest": 45},
}
const PEOPLE: Array[Dictionary] = [
	{"name": "Kira", "model": "scout", "hp": 90, "weapons": [2, 0], "rolls": [0, 4, 2, 0], "spells": ["frostline", "veil"],
		"sprint": 1.14, "air_jumps": 2, "dash": 0.7},
	{"name": "Eli", "model": "tracker", "hp": 85, "weapons": [4, 0], "rolls": [-1, 1, 4, 2], "spells": ["lens", "double"],
		"breath": 1.35, "ledge": 1.1, "sight": 2.0},
	{"name": "Boden", "model": "courier", "hp": 130, "weapons": [5, 3], "rolls": [4, 0, 2, 0], "spells": ["bloom", "thunder"],
		"sprint": 0.96, "slide": 0.55, "push": 0.0},
	{"name": "Silva", "model": "ranger", "hp": 100, "weapons": [1, 2], "rolls": [1, 1, 0, 4], "spells": ["wolf", "updraft"],
		"sink": 0.6, "glide": 1.12, "tame": true},
]


## A trait of person `who`, or of nobody in particular for -1.
static func of(who: int, key: String) -> Variant:
	if who >= 0 and who < PEOPLE.size() and PEOPLE[who].has(key):
		return PEOPLE[who][key]
	return BASE[key]


static func spell(who: int, second: bool) -> Dictionary:
	return SPELLS[spell_id(who, second)]


static func spell_id(who: int, second: bool) -> String:
	return of(who, "spells")[int(second)]


static func by_model(model: String) -> int:
	for i in PEOPLE.size():
		if PEOPLE[i].model == model:
			return i
	return -1
