class_name Snare
## The ring of ice somebody is shut into, and the six stones round it. Both sides build it from this, so nobody is corrected for walking into it.

const PILLARS := 11
const INNER := 2.5
const TALL := 6.0
const STONES := 6
const OUT := 6.4  # how far from the middle the stones stand
const STONE_REACH := 2.4
## Six signs, as strokes from -1 to 1. They are told apart by shape alone, never by colour.
const SIGNS := [
	[[0, -0.9, 0, 0.9], [-0.6, -0.5, 0, -0.9, 0.6, -0.5]],
	[[-0.7, -0.7, 0.7, 0.7], [0.7, -0.7, -0.7, 0.7]],
	[[-0.5, 0.9, -0.5, -0.9, 0.6, -0.3, -0.5, 0.2]],
	[[0, -0.9, 0.7, 0, 0, 0.9, -0.7, 0, 0, -0.9]],
	[[-0.7, 0.9, -0.7, -0.4, 0, -0.9, 0.7, -0.4, 0.7, 0.9]],
	[[-0.8, -0.6, 0.1, -0.6, -0.1, 0.0, 0.8, 0.0], [-0.8, 0.6, 0.8, 0.6]],
]


static func stone_at(middle: Vector3, i: int) -> Vector3:
	var a := i * TAU / STONES + 0.3
	return middle + Vector3(sin(a), 0, cos(a)) * OUT


static func body(middle: Vector3) -> StaticBody3D:
	var out := StaticBody3D.new()
	out.collision_layer = Config.LAYER_WORLD
	out.collision_mask = 0
	for i in PILLARS:
		var a := i * TAU / PILLARS
		_box(out, Vector3(1.75, TALL + 1.0, 0.8), Vector3(sin(a) * (INNER + 0.4), TALL * 0.5 - 0.5, cos(a) * (INNER + 0.4)), a)
	_box(out, Vector3(INNER * 2.6, 0.5, INNER * 2.6), Vector3(0, TALL, 0), 0.0)  # nobody is lifted out
	out.position = middle
	return out


static func _box(on: StaticBody3D, size: Vector3, at: Vector3, turn: float) -> void:
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	shape.position = at
	shape.rotation.y = turn
	on.add_child(shape)
