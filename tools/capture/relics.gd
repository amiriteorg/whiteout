extends SceneTree
## Pictures of the relics and weapons for the interface: game/assets/ui/relics/<relic>.png and ui/gear/<weapon>.png, on nothing.
##   tools/godot.sh --path game --resolution 400x400 -s ../tools/capture/relics.gd
## Run it again whenever a relic's model changes.

const SIZE := 160


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var stage := Node3D.new()
	root.add_child(stage)
	var sky := Atmosphere.new()
	stage.add_child(sky)
	sky.pose(true)
	var glass := SubViewport.new()
	glass.size = Vector2i.ONE * SIZE * 2
	glass.transparent_bg = true
	glass.msaa_3d = Viewport.MSAA_4X
	glass.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	glass.world_3d = root.world_3d
	stage.add_child(glass)
	var camera := Camera3D.new()
	camera.fov = 20.0
	var plain := Environment.new()
	plain.background_mode = Environment.BG_COLOR
	plain.background_color = Color(0, 0, 0, 0)
	plain.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	plain.ambient_light_color = Color("c8d2e6")
	plain.ambient_light_energy = 0.95
	camera.environment = plain
	glass.add_child(camera)
	camera.make_current()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://assets/ui/relics"))
	var sun := Vector3(Atmosphere.TO_SUN.x, 0, Atmosphere.TO_SUN.z).normalized()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://assets/ui/gear"))
	var gear := Weapon.KINDS.map(func(k: Dictionary) -> String: return k.model)
	for which: String in Kit.RELICS.keys() + gear:
		var arm := which in gear
		var thing: Node3D = (load(("res://assets/models/characters/%s.glb" if arm else "res://assets/models/relics/%s.glb") % which) as PackedScene).instantiate()
		stage.add_child(thing)
		if arm:
			for mesh: MeshInstance3D in thing.find_children("*", "MeshInstance3D", true, false):
				mesh.material_override = load("res://assets/materials/character.tres")
		else:
			WorldBuilder.paint(thing, which)
		thing.position = Vector3(0, 500, 0)
		thing.rotation.y = atan2(sun.x, sun.z) - 0.4
		if arm:  # its long side from corner to corner
			var guns: bool = Weapon.KINDS[gear.find(which)].how in ["hit", "bolt"]
			thing.basis = Basis(Vector3.UP, atan2(sun.x, sun.z) + 0.5) * Basis(Vector3.BACK, -0.8) * (Basis(Vector3.UP, PI / 2) * Basis(Vector3.RIGHT, -PI / 2) if guns else Basis(Vector3.UP, PI / 2))
			if which == "crossbow":
				thing.basis = Basis(Vector3.UP, atan2(sun.x, sun.z) + 0.5) * Basis(Vector3.BACK, -0.8) * Basis(Vector3.RIGHT, PI / 2) * Basis(Vector3.UP, PI)
		var room := AABB()
		var first := true
		for mesh: MeshInstance3D in thing.find_children("*", "MeshInstance3D", true, false):
			var box := mesh.global_transform * mesh.get_aabb()
			room = box if first else room.merge(box)
			first = false
		var middle := room.get_center()
		var wide := room.size.length() * 0.5
		camera.look_at_from_position(middle + (sun.rotated(Vector3.UP, 0.5) + Vector3.UP * 0.75).normalized() * wide / tan(deg_to_rad(10.0)) * (0.92 if arm else 0.62), middle)
		for i in 4:
			await process_frame
		await RenderingServer.frame_post_draw
		var image := glass.get_texture().get_image()
		image.convert(Image.FORMAT_RGBA8)
		image.resize(SIZE, SIZE, Image.INTERPOLATE_LANCZOS)
		image.save_png(ProjectSettings.globalize_path("res://assets/ui/%s/%s.png" % ["gear" if arm else "relics", which]))
		print("relic ", which)
		thing.queue_free()
	quit()
