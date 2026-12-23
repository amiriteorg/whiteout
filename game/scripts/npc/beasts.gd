class_name Beasts
## Every creature that can become somebody's friend, in one table: how it is won, how it carries them, how it protects them.
## The motor reads `ride`, so both sides have to have the same table. docs/04g-creatures.md is the owner's brief.
##
## needs     trust (0..1) before it can be asked, and `won`: within so many metres, no faster than that, how much a second
## likes     heroes it warms to sooner; Silva, who tames what's wild, gets on with all of them
## once      asking is getting on
## mount     what the motor and the snapshot call it; 0 carries nobody
## ride      on the ground: walk, run, gallop, gathering speed, stopping, rad/s at a gallop, jump, climb (steepest slope, degrees)
##           in the air: cruise, most, lift of a wing beat, ticks between two
## up        how much higher than on foot its rider sees and shoots from
## follows   its fastest at somebody's heel
## fights    beside its friend: "worry" is in, a bite and out; "pounce" one leap and a long rest; "swat" stands and strikes
## protects  `takes` seconds of its own time, and any of: reach+damage+poise+push+slow (a blow all round, for `most` of them), marks (metres), hides, shields, wind (seconds); `rest` before the next.
##           The rider calls for it. On its own it does it when something awake comes within `within`.
## shares    the part of a blow that still reaches its rider
const TABLE := {
	"elk": {"needs": 0.25, "likes": ["Kira"], "once": true, "mount": 1, "up": 1.9, "follows": 13.0,
		"ride": {"walk": 4.0, "run": 11.0, "gallop": 15.5, "gather": 11.0, "stop": 16.0, "turn": 2.6, "jump": 9.6},
		"protects": {"reach": 7.5, "damage": 8, "poise": 1.05, "push": 3.0, "slow": 200, "rest": 14.0, "within": 6.0}},
	"owl": {"needs": 0.25, "won": [16.0, 3.4, 0.09], "likes": ["Eli"], "once": true, "mount": 2, "up": 1.7, "follows": 16.0, "flies": 8.0,
		"ride": {"air": true, "cruise": 17.0, "most": 38.0, "lift": 8.0, "beat": 26},
		"protects": {"marks": 130.0, "rest": 25.0, "within": 40.0}},
	"spirit_wolf": {"needs": 0.5, "won": [20.0, 4.8, 0.03], "likes": ["Freya"], "mount": 3, "up": 0.75, "follows": 13.0,
		"ride": {"walk": 3.4, "run": 9.0, "gallop": 13.0, "gather": 17.0, "stop": 22.0, "turn": 3.8, "jump": 8.6},
		"fights": "worry", "health": 90, "bite": {"damage": 10, "poise": 14.0, "every": 1.5},
		"protects": {"marks": 45.0, "reach": 10.0, "damage": 4, "poise": 1.05, "push": 0.5, "most": 2, "rest": 16.0, "within": 26.0}},
	"bear": {"needs": 0.6, "won": [13.0, 3.2, 0.016], "likes": ["Boden"], "mount": 4, "up": 1.0, "follows": 9.5,
		"ride": {"walk": 2.6, "run": 6.4, "gallop": 10.0, "gather": 6.0, "stop": 10.0, "turn": 1.9, "jump": 5.0},
		"fights": "swat", "health": 200, "bite": {"damage": 18, "poise": 45.0, "every": 3.6}, "rams": 30, "shares": 0.6,
		"protects": {"reach": 4.5, "damage": 22, "poise": 1.3, "push": 8.0, "shields": 4.0, "rest": 18.0, "within": 4.0, "takes": 2.6}},
	"lynx": {"needs": 0.6, "won": [36.0, 1.2, 0.03], "likes": ["Eli", "Kira"], "mount": 5, "up": 0.65, "follows": 12.0, "quiet": 0.5,
		"ride": {"walk": 3.0, "run": 7.6, "gallop": 11.5, "gather": 18.0, "stop": 24.0, "turn": 4.4, "jump": 10.4, "climb": 62.0},
		"fights": "pounce", "health": 80, "bite": {"damage": 34, "every": 10.0},
		"protects": {"hides": 6.0, "rest": 22.0, "hurt": 0.6, "within": 14.0}},
	"manta": {"needs": 0.5, "won": [34.0, 40.0, 0.05], "likes": ["Freya", "Silva"], "aloft": true, "asks": 14.0, "mount": 6, "up": 1.2, "follows": 17.0, "flies": 13.0,
		"ride": {"air": true, "cruise": 15.0, "most": 30.0, "lift": 5.0, "beat": 44},
		"protects": {"wind": 5.0, "rest": 20.0, "within": 9.0}},
	"guardian": {"needs": 0.8, "won": [9.0, 3.2, 0.02], "likes": ["Boden", "Freya"], "mount": 7, "up": 3.1, "follows": 5.5,
		"ride": {"walk": 1.9, "run": 3.6, "gallop": 5.4, "gather": 4.0, "stop": 8.0, "turn": 1.6, "jump": 0.0},
		"fights": "swat", "health": 320, "bite": {"damage": 26, "poise": 90.0, "every": 4.5}, "rams": 24, "shares": 0.5, "cover": 1.7,
		"protects": {"reach": 6.0, "damage": 30, "poise": 1.7, "push": 9.0, "rest": 12.0, "within": 4.5}},
	# The ordinary ones, on the same terms.
	"wolf": {"needs": 0.6, "likes": ["Freya"], "mount": 0, "follows": 11.5, "fights": "worry", "health": 60, "bite": {"damage": 7, "poise": 10.0, "every": 1.7}},
	"snow_leopard": {"needs": 0.7, "likes": ["Eli"], "mount": 0, "follows": 11.5, "fights": "pounce", "health": 70, "bite": {"damage": 28, "every": 12.0}},
	"reindeer": {"needs": 0.5, "likes": ["Kira"], "mount": 8, "up": 0.6, "follows": 11.5,
		"ride": {"walk": 3.6, "run": 9.0, "gallop": 13.5, "gather": 16.0, "stop": 21.0, "turn": 3.7, "jump": 8.2}},
	"musk_ox": {"needs": 0.6, "likes": ["Boden"], "mount": 9, "up": 0.8, "follows": 9.0, "rams": 26,
		"ride": {"walk": 2.6, "run": 6.4, "gallop": 9.4, "gather": 6.0, "stop": 10.0, "turn": 1.8, "jump": 5.0}},
}
const TAMES := 0.6  # the share of the trust that is enough for whoever tames what's wild
const TAMING := 2.0  # how much sooner they earn it
const LIKING := 1.6  # and how much sooner a hero it likes does

static var _by_mount := _index()


static func _index() -> Array[String]:
	var out: Array[String] = []
	out.resize(16)
	for kind: String in TABLE:
		if TABLE[kind].mount > 0:
			out[TABLE[kind].mount] = kind
	return out


static func carrier(mount: int) -> String:
	return _by_mount[mount]


static func ride(mount: int) -> Dictionary:
	return TABLE[_by_mount[mount]].ride


static func up(mount: int) -> float:
	return TABLE[_by_mount[mount]].up if mount > 0 else 0.0


static func needs(kind: String, look: int) -> float:
	return TABLE[kind].needs * (TAMES if Kit.of(look, "tame") else 1.0) if TABLE.has(kind) else INF


static func warmth(kind: String, look: int) -> float:
	if not TABLE.has(kind):
		return 1.0
	var liked: bool = look >= 0 and Kit.PEOPLE[look].name in TABLE[kind].likes
	return (TAMING if Kit.of(look, "tame") else 1.0) * (LIKING if liked else 1.0)


## The mount within the public flags of a snapshot: the two lowest bits where they always were, the other two above everything else.
static func flags(mount: int) -> int:
	return (mount & 3) << 13 | (mount >> 2) << 25


static func from_flags(bits: int) -> int:
	return bits >> 13 & 3 | (bits >> 25 & 3) << 2
