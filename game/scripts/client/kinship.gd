class_name Kinship
extends RefCounted
## What somebody sees and hears of the creatures that are their friends, or might be. The host decides all of it.

const NAMES := {"elk": "the elk", "owl": "the owl", "spirit_wolf": "the winter wolf", "bear": "the bear", "lynx": "the lynx", "manta": "the sky manta", "guardian": "the stone guardian",
	"wolf": "the wolf", "snow_leopard": "the snow leopard", "reindeer": "the reindeer", "musk_ox": "the musk ox"}
const VOICES := {"elk": ["elk", 1.0], "owl": ["owl", 1.0], "spirit_wolf": ["growl", 1.1], "bear": ["growl", 0.6], "lynx": ["growl", 1.6], "manta": ["manta", 1.2], "guardian": ["stone", 0.9],
	"wolf": ["growl", 1.3], "snow_leopard": ["growl", 1.5], "reindeer": ["elk", 1.5], "musk_ox": ["elk", 0.6]}
## How it looks when each of them protects somebody: colour, sound, pitch.
const SIGNS := {"elk": [Color(0.62, 0.92, 1.0), "crack", 0.8], "owl": [Color(0.86, 0.90, 1.0), "owl", 1.2], "spirit_wolf": [Color(0.72, 0.90, 1.0), "howl", 1.0], "bear": [Color(0.70, 0.86, 1.0), "growl", 0.5],
	"lynx": [Color(0.45, 0.92, 0.72), "veil", 1.2], "manta": [Color(0.80, 0.88, 1.0), "wings", 0.6], "guardian": [Color(0.60, 0.82, 0.95), "stone", 0.7]}

var creatures: Creatures
var fx: Fx
var sound: Sound
var hud: Hud
var me := -1
var courting := []  # [animal, how much of the trust it takes], as the host last said
var ready_at := 0  # msec at which the one being ridden can protect again
var whole := 1  # and how long it takes, msec
var _told := -1
var _shown := false  # what the button in the saddle does


func setup(beasts: Creatures, effects: Fx, sounds: Sound, face: Hud) -> void:
	creatures = beasts
	fx = effects
	sound = sounds
	hud = face


func reset(id: int, pairs: Array) -> void:
	me = id
	courting = []
	_told = -1
	ready_at = 0
	for p: Array in pairs:
		_belongs(int(p[0]), int(p[1]))


func _belongs(animal: int, to: int) -> void:
	if creatures.animals.has(animal):
		creatures.animals[animal]["friend"] = to


static func capital(words: String) -> String:
	return words.left(1).to_upper() + words.substr(1)


func _named(a: Dictionary) -> String:
	return tr(NAMES[a.kind])


## What is near enough to be asked: one's own, to climb onto, or one that has come to trust them.
func near(at: Vector3) -> Dictionary:
	var best := {}
	var reach := 4.4
	for a: Dictionary in creatures.animals.values():
		if a.get("friend", -1) == me and a.rider < 0 and a.node.visible and Beasts.TABLE[a.kind].mount > 0 and a.state != Animal.State.LIMP:
			var d := at.distance_to(a.node.position)
			if d < float(Beasts.TABLE[a.kind].get("asks", reach)):
				best = a
	if best.is_empty() and courting.size() == 2 and courting[1] >= 1.0 and creatures.animals.has(int(courting[0])):
		var a: Dictionary = creatures.animals[int(courting[0])]
		if a.node.visible and a.get("friend", -1) < 0 and at.distance_to(a.node.position) < float(Beasts.TABLE[a.kind].get("asks", reach)):
			best = a
	return best


func prompt(a: Dictionary) -> String:
	var mine: bool = a.get("friend", -1) == me
	if a.kind == "owl":
		return "Climb on the owl"
	if a.kind == "elk":
		return "Ride the elk" if mine or a.state == Animal.State.BOW else ""
	return tr("Ride %s" if mine else "Make friends with %s") % _named(a)


## A heart over the one that is getting used to them, filling up. Returns where, or INF.
func show(prompting: bool) -> void:
	hud.fond = -1.0
	if courting.size() < 2 or not creatures.animals.has(int(courting[0])):
		return
	var a: Dictionary = creatures.animals[int(courting[0])]
	if not a.node.visible or a.get("friend", -1) >= 0 or a.rider >= 0:
		return
	hud.fond = courting[1]
	hud.fond_at = a.node.position + Vector3.UP * (1.1 + 0.8 * float(a.spec.get("size", 1.0)) + (0.7 if prompting else 0.0))
	if courting[1] >= 1.0 and _told != int(courting[0]):
		_told = int(courting[0])
		sound.ui("clue", -9.0, 1.35)


## True when this was news about one of them.
func heard(e: Array) -> bool:
	match e[0]:
		"friend", "unfriend":
			var a: Variant = creatures.animals.get(int(e[2]))
			if a == null:
				return true
			_belongs(int(e[2]), int(e[1]) if e[0] == "friend" else -1)
			courting = []
			if e[0] == "friend":
				fx.puff(a.node.position + Vector3.UP, 16, 1.6, 0.12, Color(1.0, 0.80, 0.62), 1.2, 0.5, 1.3)
				_voice(a)
			if int(e[1]) == me:
				hud.toast(capital(tr("%s is your friend now and comes with you" if e[0] == "friend" else "%s goes its own way") % _named(a)), 4.0)
			return true
		"growl":
			var a: Variant = creatures.animals.get(int(e[1]))
			if a != null:
				_voice(a)
			return true
		"yelp":
			var a: Variant = creatures.animals.get(int(e[1]))
			if a != null:
				fx.puff(a.node.position + Vector3.UP * 0.7, 12, 2.2, 0.2)
				sound.play("growl", a.node.position, 0.0, 2.0)
				if int(e[2]) == 1 and a.get("friend", -1) == me:
					hud.toast(capital(tr("%s is hurt and needs to rest") % _named(a)), 3.0)
			return true
		"mended":
			var a: Variant = creatures.animals.get(int(e[2]))
			if a != null and int(e[1]) == me:
				hud.toast(capital(tr("%s is back") % _named(a)), 3.0)
			return true
		"ram":
			for a: Dictionary in creatures.animals.values():
				if a.rider == int(e[1]):
					fx.puff(a.node.position + Vector3.UP, 26, 5.0, 0.4)
					sound.play("bash", a.node.position, 4.0, 0.7)
			return true
		"protect":
			var a: Variant = creatures.animals.get(int(e[2]))
			if a == null:
				return true
			var at := Vector3(e[3], e[4], e[5])
			var sign: Array = SIGNS[a.kind]
			var p: Dictionary = Beasts.TABLE[a.kind].protects
			fx.ring(at + Vector3.UP * 0.3, p.get("reach", Friends.WIND_REACH if p.has("wind") else 3.0), Color(sign[0], 0.9), 0.7)
			fx.puff(at + Vector3.UP * 0.8, 34, float(p.get("reach", 4.0)) * 1.1, 0.35, sign[0], 0.5, 1.0, 1.1)
			sound.play(sign[1], at, 3.0, sign[2])
			if int(e[1]) == me and a.rider == me:
				whole = int(e[6] * 1000.0)
				ready_at = Time.get_ticks_msec() + whole
			return true
	return false


func _voice(a: Dictionary) -> void:
	sound.play(VOICES[a.kind][0], a.node.position, 2.0, VOICES[a.kind][1])


## Whether the one being ridden has something to protect with, and how much of the wait is left (0..1).
func waits() -> float:
	return clampf(float(ready_at - Time.get_ticks_msec()) / whole, 0.0, 1.0)


## In the saddle for the first time: what the dash button does there.
func climbed(kind: String, touch: bool, pad: bool) -> void:
	ready_at = 0
	if _shown or not Beasts.TABLE.get(kind, {}).has("protects"):
		return
	_shown = true
	hud.toast("Press the shield and it protects you" if touch else ("Press the left stick and it protects you" if pad else "Press Q and it protects you"), 5.0)


## A small heart, filled from the bottom.
static func heart(on: CanvasItem, at: Vector2, r: float, share: float) -> void:
	var shape := outline(at, r)
	on.draw_colored_polygon(shape.slice(0, 24), Color(Look.INK, 0.6))
	for part in filled(at, r, share):
		on.draw_colored_polygon(part, Look.AMBER)
	on.draw_polyline(shape, Color(Look.IVORY, 0.9), 1.8, true)


static func outline(at: Vector2, r: float) -> PackedVector2Array:
	var shape := PackedVector2Array()
	for i in 25:
		var t := i * TAU / 24.0
		shape.append(at + Vector2(16.0 * pow(sin(t), 3.0), -(13.0 * cos(t) - 5.0 * cos(2.0 * t) - 2.0 * cos(3.0 * t) - cos(4.0 * t))) * r / 16.0)
	return shape


## The part below the level, only as pieces that can be drawn: cut in the middle so that no notch is left in them, and without points on top of each other.
static func filled(at: Vector2, r: float, share: float) -> Array[PackedVector2Array]:
	var out: Array[PackedVector2Array] = []
	if share <= 0.02:
		return out
	var level := at.y + r - share * r * 2.0
	for side: float in [-1.0, 1.0]:
		var half := PackedVector2Array([Vector2(at.x, level), Vector2(at.x + side * r * 2.0, level), at + Vector2(side * r * 2.0, r * 2.0), at + Vector2(0.0, r * 2.0)])
		for part in Geometry2D.intersect_polygons(outline(at, r).slice(0, 24), half):
			var clean := PackedVector2Array()
			for p in part:
				if clean.is_empty() or p.distance_to(clean[-1]) > 0.05 and p.distance_to(clean[0]) > 0.05:
					clean.append(p)
			if clean.size() > 2 and absf(_area(clean)) > 1.0 and not Geometry2D.triangulate_polygon(clean).is_empty():
				out.append(clean)
	return out


static func _area(of: PackedVector2Array) -> float:
	var sum := 0.0
	for i in of.size():
		sum += of[i].cross(of[(i + 1) % of.size()])
	return sum * 0.5
