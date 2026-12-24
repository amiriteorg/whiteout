class_name Config
## Constants both sides must agree on, plus the tunables from docs/01-game-design.md.

const BUILD := "0.2.0"
const PROTOCOL := 1
const STAMP := "res://public_content/build.json"  # written by tools/build.sh, absent when run from source

static var _build := ""

const TICK_RATE := 60
const TEAM := 3  # no task needs more of them than this, however many have come; the others scout, fight or find something else
const WIND_REACH := 6.0  # how far around a befriended animal its wind throws enemies back; the ring is drawn as wide
const DT := 1.0 / TICK_RATE
const SNAPSHOT_EVERY := 4  # ticks: 15 Hz
const INPUT_EVERY := 2  # ticks: 30 frames per second, two commands each
const INTERP_TICKS := 7.0  # remote avatars render ~117 ms behind the newest snapshot
const MAX_REWIND_TICKS := 15  # 250 ms

const MAX_PLAYERS := 5  # one for each hero; everything is written for up to 6
const MAX_HP := 100  # of nobody in particular: see Kit

const REVIVE_TICKS := 150  # a friend's hand, before they stand

const LAYER_WORLD := 1
const LAYER_PLAYERS := 2
const LAYER_NPCS := 4
const LAYER_LOOSE := 8

# Buttons
const B_JUMP := 1
const B_SLIDE := 2
const B_AIM := 4
const B_FIRE := 8
const B_WALK := 16
const B_SPRINT := 32
const B_RELOAD := 64
const B_LEFT_SHOULDER := 128
const B_DASH := 256
const B_WINGS := 512
const B_SWAP := 1024
const B_SPELL_A := 2048  # which spells these are depends on who you are: Kit.PEOPLE
const B_SPELL_B := 4096
const B_LANTERN := 8192  # lights it or puts it out
const B_ANGEL := 16384  # down on one's back in the snow
const B_MASK := 32767

# Player capsule
const CAPSULE_RADIUS := 0.32
const CAPSULE_HEIGHT := 1.6

# Camera and aim geometry. Shared: the server derives the shot ray from the same numbers.
const PIVOT_HEIGHT := 1.5
const SHOULDER := 0.78
const PITCH_MIN := -1.2
const PITCH_MAX := 1.0
const THREAD_RANGE := 14.0  # metres an Aurora Thread reaches


## What two installs have to agree on. The movement code is in both, so anything built from another game folder is another game.
static func build() -> String:
	if _build == "":
		var stamp: Variant = JSON.parse_string(FileAccess.get_file_as_string(STAMP)) if FileAccess.file_exists(STAMP) else null
		_build = BUILD + ("+" + String(stamp.game).left(20) if stamp is Dictionary and stamp.get("game") is String else "")
	return _build
