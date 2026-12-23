extends SceneTree
## Round portraits of everybody with a face, for the interface: game/assets/ui/portraits/<model>.png.
##   tools/godot.sh --path game --resolution 400x400 -s ../tools/capture/portraits.gd
## Run it again whenever a character model changes.

const WHO := ["scout", "tracker", "courier", "ranger", "freya", "mira", "ivar", "runa", "soren", "orm", "edda", "tor"]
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
	glass.msaa_3d = Viewport.MSAA_4X
	glass.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	glass.world_3d = root.world_3d
	stage.add_child(glass)
	var camera := Camera3D.new()
	camera.fov = 21.0
	var plain := Environment.new()
	plain.background_mode = Environment.BG_COLOR
	plain.background_color = Color("4b6076")
	plain.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	plain.ambient_light_color = Color("aebfd8")
	plain.ambient_light_energy = 0.75
	camera.environment = plain
	glass.add_child(camera)
	camera.make_current()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://assets/ui/portraits"))
	for who: String in WHO:
		if not ResourceLoader.exists(Avatar.RIG % who):
			print("no model ", who)
			continue
		var a := Avatar.create(who, false)
		stage.add_child(a)
		# Faces the evening sun, a little turned away from the lens.
		var facing := atan2(Atmosphere.TO_SUN.x, Atmosphere.TO_SUN.z) + 0.25
		for i in 40:
			a.drive(1.0 / 60.0, Avatar.motion(Vector3.ZERO, facing))
			a.rotation.y = facing
			await process_frame
		var face := a.mouth() + Vector3.UP * 0.045
		var ahead := Vector3(sin(facing - 0.5), 0, cos(facing - 0.5))
		camera.look_at_from_position(face + ahead * 1.75 + Vector3.UP * 0.04, face - Vector3(0, 0.03, 0))
		await process_frame
		for i in 2:
			RenderingServer.force_draw()  # a covered window draws nothing by itself, and everybody would get the last face
		var image := glass.get_texture().get_image()
		image.convert(Image.FORMAT_RGBA8)
		image.resize(SIZE, SIZE, Image.INTERPOLATE_LANCZOS)
		for x in SIZE:
			for y in SIZE:
				var c := image.get_pixel(x, y)
				c.a = clampf(SIZE * 0.5 - Vector2(x + 0.5 - SIZE * 0.5, y + 0.5 - SIZE * 0.5).length(), 0.0, 1.0)
				image.set_pixel(x, y, c)
		image.save_png(ProjectSettings.globalize_path("res://assets/ui/portraits/%s.png" % who))
		print("portrait ", who)
		a.queue_free()
	quit()
