class_name Kit
## Who can do what. Both sides read this table: the motor for how someone moves, the weapon code for what they carry, the host for
## what their spells do. `opens` is the kind of chest they open quietly (Hoard: 0 frozen, 1 locked, 2 runes, 3 hums), `force` how long they
## need for any other. Plan: docs/09-adventure-plan.md section 4.

const BASE := {
	"name": "", "model": "scout", "hp": 100, "weapons": [0, 1], "opens": -1, "force": 1.0,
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
	"hearth": {"name": "Hearth", "cost": 46.0, "rest": 60}, "bell": {"name": "Clear Bell", "cost": 42.0, "rest": 70},
}
const PEOPLE: Array[Dictionary] = [
	{"name": "Kira", "model": "scout", "hp": 90, "weapons": [2, 7], "opens": 1, "spells": ["frostline", "veil"],
		"sprint": 1.14, "air_jumps": 2, "dash": 0.7},
	{"name": "Eli", "model": "tracker", "hp": 85, "weapons": [4, 0], "opens": 2, "spells": ["lens", "double"],
		"breath": 1.35, "ledge": 1.1, "sight": 2.0},
	{"name": "Boden", "model": "courier", "hp": 130, "weapons": [5, 3], "force": 0.43, "spells": ["bloom", "thunder"],
		"sprint": 0.96, "slide": 0.55, "push": 0.0},
	{"name": "Silva", "model": "ranger", "hp": 100, "weapons": [1, 0], "opens": 3, "spells": ["wolf", "updraft"],
		"sink": 0.6, "glide": 1.12, "tame": true},
	{"name": "Freya", "model": "freya", "hp": 105, "weapons": [6, 0], "opens": 0, "spells": ["hearth", "bell"],
		"breath": 1.15, "revive": 0.5},
]


## Three at a time, each found in a chest. `charm` is the bit the motor and the host look at.
const CARRIED := 3
const RELICS := {
	"owl_feather": {"name": "Owl Feather", "text": "You sink more slowly when you glide.", "charm": 1},
	"ember_heart": {"name": "Ember Heart", "text": "While your lantern burns, you heal sooner and faster.", "charm": 2},
	"rime_ring": {"name": "Rime Ring", "text": "Your frost lasts one and a half times as long.", "charm": 4},
	"wolf_tooth": {"name": "Wolf Tooth", "text": "You hit harder when an enemy is off balance.", "charm": 8},
	"moth_lantern": {"name": "Moth Lantern", "text": "Echo Sight reaches much further and shows you chests.", "charm": 16},
	"railway_spike": {"name": "Railway Spike", "text": "Your first hit after a dash does much more damage.", "charm": 32},
	"stone_eye": {"name": "Stone Eye", "text": "The Still Ones stay still for a moment after you look away.", "charm": 64},
	"compass": {"name": "Old Compass", "text": "The needle doesn't point north. It points at the nearest chest.", "charm": 128},
}


static func charms(relics: Array) -> int:
	var out := 0
	for r: String in relics:
		out |= int(RELICS[r].charm)
	return out


## The same box on both sides, so nobody is corrected for bumping into it.
static func chest_body(at: Vector3, yaw: float) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.collision_layer = Config.LAYER_WORLD
	body.collision_mask = 0
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(1.0, 0.66, 0.6)
	shape.shape = box
	shape.position.y = 0.18
	body.add_child(shape)
	body.position = at
	body.rotation.y = yaw
	return body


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
