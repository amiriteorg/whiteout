extends SceneTree
## Round portraits of everybody with a face, for the interface: game/assets/ui/portraits/<model>.png.
##   tools/godot.sh --path game --resolution 400x400 -s ../tools/capture/portraits.gd
## Run it again whenever a character model changes.

const WHO := ["scout", "tracker", "courier", "ranger", "freya", "mira", "ivar", "runa", "soren", "orm", "edda", "tor"]
const SIZE := 160
## What each stands before: a quiet colour that is not in what they wear.
const BEHIND := {"scout": "408694", "tracker": "a2865a", "courier": "486aa5", "ranger": "6660ab", "freya": "9e6378", "orm": "468080", "mira": "925c61", "ivar": "5078ae", "runa": "9e7e5e",
	"soren": "4e8889", "edda": "5474aa", "tor": "8e5d62"}
const HEAD := 0.55  # of the picture's height, from the chin to the top of the hair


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
	plain.ambient_light_energy = 1.0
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
		plain.background_color = Color(BEHIND.get(who, "4b6076"))
		camera.h_offset = 0.0
		camera.v_offset = 0.0
		camera.fov = 21.0
		var face := a.mouth() + Vector3.UP * 0.045
		var ahead := Vector3(sin(facing - 0.5), 0, cos(facing - 0.5))
		camera.look_at_from_position(face + ahead * 1.75 + Vector3.UP * 0.04, face - Vector3(0, 0.03, 0))
		await process_frame
		_centre(camera, glass, plain.background_color, camera.unproject_position(a.mouth()))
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


## Turns the lens so that the head, hat and hair and all, fills the round and stands in the middle of it. Ears and plaits don't count: `chin` is where the mouth is.
func _centre(camera: Camera3D, glass: SubViewport, behind: Color, chin: Vector2) -> void:
	for i in 2:
		RenderingServer.force_draw()
	var image := glass.get_texture().get_image()
	var wide := image.get_width()
	var top := -1
	var sum := 0.0
	var rows := 0
	for y in roundi(chin.y):
		var left := wide
		var right := -1
		for x in wide:
			var c := image.get_pixel(x, y)
			if absf(c.r - behind.r) + absf(c.g - behind.g) + absf(c.b - behind.b) > 0.10:
				left = mini(left, x)
				right = x
		if right > left:
			if top < 0:
				top = y
			if y > lerpf(top, chin.y, 0.15) and y < lerpf(top, chin.y, 0.55):  # above the ears
				sum += (left + right) * 0.5
				rows += 1
	if top < 0 or rows == 0:
		return
	var low := chin.y + (chin.y - top) * 0.22
	var far := 1.75
	var metres := 2.0 * far * tan(deg_to_rad(camera.fov * 0.5)) / wide  # one pixel, at the face
	camera.h_offset = (sum / rows - wide * 0.5) * metres
	camera.v_offset = -((top + low) * 0.5 + (low - top) * 0.05 - wide * 0.5) * metres
	camera.fov = rad_to_deg(2.0 * atan((low - top) * metres / HEAD * 0.5 / far))
