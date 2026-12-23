class_name Wilds
extends RefCounted
## The country beyond the rim, different every game: forests, rising air, herds, old places and what was left there.
## Host and clients grow it from the same seed. Every candidate draws the same number of random values whether it is used or
## not, so a rounding difference between two machines can at most move one tree, never shift everything after it.

const INNER := 218.0  # the authored valley ends here
const REACH := 700.0  # beyond this the wind turns you back
const STEP := 9.0  # metres between places a tree may stand
const CELL := 100.0
const SITES := ["camp", "stones", "procession", "arch", "house", "stones", "camp", "procession", "arch", "stones", "camp", "house"]
const SITE_GAP := 130.0
const LIFTS := 20
const TREES := ["spruce_a", "spruce_b", "spruce_c"]
const HERDS := {"reindeer": 4, "musk_ox": 2, "ptarmigan": 2, "wolf": 2, "hare": 3, "elk": 2, "fox": 1,
	"snow_leopard": 3, "stoat": 3, "snowy_owl": 3}  # new kinds at the end: whoever was here before stays where they were

var seed_ := 0
var trees := {}  # model -> [[x, y, z, yaw, scale], ...]
var rocks := {}
var sites: Array[Dictionary] = []  # {kind, pos, yaw}
var lifts: Array[Array] = []  # like the valley's updrafts
var herds := {}  # kind -> [[x, y, z, radius], ...]
var secrets: Array[Vector3] = []


## The triangles of the landscape in a grid, so that placing things needs no physics and gives everyone the same answer.
class Ground:
	const SIZE := 48.0
	var faces: PackedVector3Array
	var colours: PackedColorArray
	var cells := {}

	func _init(mesh: Mesh) -> void:
		var arrays := mesh.surface_get_arrays(0)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var tints: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
		var index: Variant = arrays[Mesh.ARRAY_INDEX]
		if index is PackedInt32Array and not index.is_empty():
			faces.resize(index.size())
			colours.resize(index.size())
			for i in index.size():
				faces[i] = points[index[i]]
				colours[i] = tints[index[i]]
		else:
			faces = points
			colours = tints
		for i in range(0, faces.size(), 3):
			var a := faces[i]
			var b := faces[i + 1]
			var c := faces[i + 2]
			var low := Vector2(minf(a.x, minf(b.x, c.x)), minf(a.z, minf(b.z, c.z)))
			var high := Vector2(maxf(a.x, maxf(b.x, c.x)), maxf(a.z, maxf(b.z, c.z)))
			if low.x > REACH + 60.0 or low.y > REACH + 60.0 or high.x < -REACH - 60.0 or high.y < -REACH - 60.0:
				continue
			for x in range(floori(low.x / SIZE), floori(high.x / SIZE) + 1):
				for z in range(floori(low.y / SIZE), floori(high.y / SIZE) + 1):
					cells.get_or_add(Vector2i(x, z), PackedInt32Array()).append(i)

	## [height, steepness as the normal's y, how wooded it was painted 0..1], or [] where there is nothing.
	func at(x: float, z: float) -> Array:
		for i: int in cells.get(Vector2i(floori(x / SIZE), floori(z / SIZE)), PackedInt32Array()):
			var a := faces[i]
			var b := faces[i + 1]
			var c := faces[i + 2]
			var d := (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z)
			if absf(d) < 0.0001:
				continue
			var u := ((b.z - c.z) * (x - c.x) + (c.x - b.x) * (z - c.z)) / d
			var v := ((c.z - a.z) * (x - c.x) + (a.x - c.x) * (z - c.z)) / d
			if u < -0.0001 or v < -0.0001 or u + v > 1.0001:
				continue
			var w := 1.0 - u - v
			var tint := colours[i] * u + colours[i + 1] * v + colours[i + 2] * w
			return [a.y * u + b.y * v + c.y * w, absf((b - a).cross(c - a).normalized().y), smoothstep(1.35, 2.1, tint.b / maxf(tint.r, 0.01))]
		return []


static func grow(with_seed: int, ground: Ground) -> Wilds:
	var w := Wilds.new()
	w.seed_ = with_seed
	w._sites(ground)
	w._forest(ground)
	return w


func _stream(label: int) -> RandomNumberGenerator:
	var r := RandomNumberGenerator.new()
	r.seed = hash([seed_, label])
	return r


## A random place out there: [Vector3, steepness, wooded], or [].
func _anywhere(r: RandomNumberGenerator, ground: Ground, near := INNER + 45.0, far := REACH - 60.0) -> Array:
	var angle := r.randf() * TAU
	var out := sqrt(lerpf(near * near, far * far, r.randf()))
	var x := cos(angle) * out
	var z := sin(angle) * out
	var here := ground.at(x, z)
	if here.is_empty() or maxf(absf(x), absf(z)) < near:
		return []
	return [Vector3(x, here[0], z), here[1], here[2]]


func _clear(at: Vector3, gap: float) -> bool:
	for s in sites:
		if Vector2(s.pos.x - at.x, s.pos.z - at.z).length() < gap:
			return false
	return true


func _sites(ground: Ground) -> void:
	var r := _stream(1)
	var kinds := SITES.duplicate()
	for tries in 900:
		var yaw := r.randf() * TAU
		var here := _anywhere(r, ground)
		if kinds.is_empty():
			break
		if here.is_empty() or here[1] < 0.95 or here[0].y < 1.0 or not _clear(here[0], SITE_GAP):
			continue
		var kind: String = kinds.pop_front()
		if kind == "procession":  # they all face the lake
			yaw = atan2(-here[0].x, -here[0].z)
		sites.append({"kind": kind, "pos": here[0], "yaw": yaw})
		if kind in ["camp", "stones", "house"]:
			secrets.append(here[0])
		if kind == "arch":
			lifts.append([here[0] + Vector3.DOWN * 2.0, 10.0, 62.0])
	r = _stream(2)
	for tries in 400:
		var here := _anywhere(r, ground, INNER + 10.0)
		if lifts.size() >= LIFTS:
			break
		if here.is_empty() or lifts.any(func(l: Array) -> bool: return l[0].distance_to(here[0]) < 105.0):
			continue
		lifts.append([here[0] + Vector3.DOWN * 2.0, 11.0, 58.0])
	r = _stream(3)
	for kind: String in HERDS:
		herds[kind] = []
		for tries in 160:
			var here := _anywhere(r, ground, INNER + 30.0)
			if herds[kind].size() >= HERDS[kind]:
				break
			if not here.is_empty() and here[1] > 0.93 and here[0].y > 1.0 and _clear(here[0], 40.0):
				herds[kind].append([here[0].x, here[0].y, here[0].z, 26.0])


func _forest(ground: Ground) -> void:
	var r := _stream(4)
	var clumps := FastNoiseLite.new()
	clumps.seed = seed_ & 0x7FFFFFFF
	clumps.frequency = 1.0 / 90.0
	for model: String in TREES:
		trees[model] = []
	for model: String in ["rock_a", "rock_b", "snowbank_a"]:
		rocks[model] = []
	var n := int(REACH / STEP)
	for ix in range(-n, n + 1):
		for iz in range(-n, n + 1):
			var x := (ix + r.randf_range(-0.46, 0.46)) * STEP
			var z := (iz + r.randf_range(-0.46, 0.46)) * STEP
			var chance := r.randf()
			var pick := r.randf()
			var yaw := r.randf() * TAU
			var size := r.randf_range(0.8, 1.45)
			if maxf(absf(x), absf(z)) < INNER:
				continue
			var here := ground.at(x, z)
			if here.is_empty() or here[0] < 0.8:
				continue
			var at := Vector3(x, here[0], z)
			var wooded: float = here[2] * 0.85 + 0.09 + 0.35 * maxf(clumps.get_noise_2d(x, z), 0.0)
			if here[1] > 0.74 and here[0] < 128.0 and chance < wooded and _clear(at, 15.0):
				var model := "spruce_a" if pick < 0.5 else ("spruce_b" if pick < 0.82 else "spruce_c")
				trees[model].append([x, here[0] - 0.12 - 0.5 * (1.0 - here[1]), z, yaw, size])
			elif chance > 0.985 and here[1] > 0.7 and _clear(at, 12.0):
				var stone := "rock_a" if pick < 0.45 else ("rock_b" if pick < 0.7 else "snowbank_a")
				var fall: float = sqrt(1.0 - here[1] * here[1]) / here[1]  # metres down for every metre out: the low side has to reach the ground too
				rocks[stone].append([x, here[0] - 0.15 - fall * size * 1.5 * {"rock_a": 0.8, "rock_b": 0.45, "snowbank_a": 0.5}[stone], z, yaw, size * 1.5])
