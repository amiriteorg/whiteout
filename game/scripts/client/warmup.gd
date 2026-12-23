class_name Warmup
extends Node3D
## Draws one of everything behind the dark between the title and the valley. The renderer makes a shader the first time something is drawn
## with it, once more for whatever stands in a lamp's light and once more for things drawn by the hundred, and each of those is a frame that hangs.
## It also forgets a shader as soon as the last thing drawn with it is gone, so the ones that come and go are held on to here.

const PAINT := "res://assets/materials/%s"
## What the sun and the lamps fall on, alone and by the hundred.
const LIT := ["paint.tres", "character.tres", "snow_terrain.tres", "ice.tres"]
const LIT_MANY := ["paint.tres", "spruce.tres", "birch.tres", "grass.tres", "stain.gdshader"]
const PLAIN := ["glow.gdshader", "beacon.gdshader", "veil.gdshader", "ribbon.gdshader", "ghost.gdshader", "updraft.gdshader", "gaunt.tres", "shaft.gdshader", "smoke.gdshader", "streak.gdshader"]
const PLAIN_MANY := ["moth.gdshader", "print.gdshader"]
const AT_ONCE := 4  # a frame, so that the connection is looked after in between

static var _held: Array[Material] = []


## Returns when it is all drawn. Costs nothing the second time.
static func run(camera: Camera3D, fx: Fx, others: bool) -> void:
	if others and OS.has_feature("web"):  # no threads there, so this is the time (Avatar.expect)
		for one: Dictionary in Kit.PEOPLE:
			Avatar.rig(one.model)
			await camera.get_tree().process_frame
	if not _held.is_empty():
		return
	var me := Warmup.new()
	me.position = Vector3(0, 0, -4)
	camera.add_child(me)
	var things: Array[GeometryInstance3D] = []
	for shine: bool in [false, true]:
		var where := Vector3(2.0 if shine else -2.0, 0, 0)
		if shine:
			var lamp := OmniLight3D.new()
			lamp.omni_range = 1.5
			lamp.position = where
			lamp.light_energy = 0.1
			me.add_child(lamp)
		for paint: String in LIT:
			things.append(me._thing(paint, false, where))
		for paint: String in LIT_MANY:
			things.append(me._thing(paint, true, where))
	for paint: String in PLAIN:
		things.append(me._thing(paint, false, Vector3.LEFT * 2.0))
	for paint: String in PLAIN_MANY:
		things.append(me._thing(paint, true, Vector3.LEFT * 2.0))
	for thing in things.filter(func(t: GeometryInstance3D) -> bool: return t.material_override == load(PAINT % "character.tres")):
		var thin: GeometryInstance3D = thing.duplicate()
		thin.material_override = Creatures.thinned(thing.material_override)
		_held.append(thin.material_override)
		me.add_child(thin)
		things.append(thin)
	fx.sample(me.global_position)
	for i in things.size():
		things[i].visible = true
		if i % AT_ONCE == AT_ONCE - 1 or i == things.size() - 1:
			await RenderingServer.frame_post_draw
	me.queue_free()


func _thing(paint: String, many: bool, where: Vector3) -> GeometryInstance3D:
	var found: Resource = load(PAINT % paint)
	var material := found as Material
	if found is Shader:
		material = ShaderMaterial.new()
		(material as ShaderMaterial).shader = found
	_held.append(material)
	var mesh := QuadMesh.new()
	mesh.size = Vector2.ONE * 0.05
	var node: GeometryInstance3D
	if many:
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.mesh = mesh
		multi.instance_count = 1
		node = MultiMeshInstance3D.new()
		(node as MultiMeshInstance3D).multimesh = multi
	else:
		node = MeshInstance3D.new()
		(node as MeshInstance3D).mesh = mesh
	node.material_override = material
	node.custom_aabb = AABB(Vector3.ONE * -0.1, Vector3.ONE * 0.2)
	node.position = where
	node.visible = false
	add_child(node)
	return node
