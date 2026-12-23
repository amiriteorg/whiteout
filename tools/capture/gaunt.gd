extends SceneTree
## The Gaunt by itself, on grey, the way the owner's sheets show it:
##   tools/godot.sh --path game --resolution 1776x888 -s ../tools/capture/gaunt.gd -- --out=DIR [--reel=1]
## poses.png: its poses laid out like the pose sheet. turn.png: the turnaround. With --reel, frames of it standing, dropping and running.

const SHEET := [["slump", 0.0], ["lean", 0.0], ["crouch", -90.0], ["spider", 78.0], ["lunge", 90.0], ["bridge", 90.0], ["recoil", -80.0], ["tilt", 180.0]]
const TURN := [["stoop", 0.0], ["stoop", -90.0], ["stoop", 180.0], ["stoop", 90.0]]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := Args.parse()
	var out: String = args.get("out", "/tmp")
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.78, 0.78, 0.78)
	root.add_child(world)
	var lens := Camera3D.new()
	root.add_child(lens)
	lens.projection = Camera3D.PROJECTION_ORTHOGONAL
	lens.make_current()
	if args.has("reel"):
		await _reel(out, lens)
	else:
		await _sheet(SHEET, 4, 6.9, lens, out.path_join("poses.png"))
		await _sheet(TURN, 4, 3.4, lens, out.path_join("turn.png"))
	quit()


func _sheet(rows: Array, across: int, tall: float, lens: Camera3D, path: String) -> void:
	var made: Array[Gaunt] = []
	lens.size = tall
	var wide := tall * 2.0
	lens.position = Vector3(0, tall * 0.5 - 0.15, 20)
	for i in rows.size():
		var g := Gaunt.create()
		root.add_child(g)
		g.calm = true
		var down := i / across
		var at := Vector3((i % across + 0.5) / across * wide - wide * 0.5, (tall * 0.5 if rows.size() > across and down == 0 else 0.0), 0)
		g.take(rows[i][0], true)
		g.set_mood(Gaunt.Mood.HANGS)
		var yaw := deg_to_rad(rows[i][1])
		g.prey = at + Basis(Vector3.UP, yaw) * Vector3(0, 1.4, 30)
		g.put(at, yaw)
		g.drive(0.016, at, yaw)
		made.append(g)
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
	for g in made:
		g.queue_free()
	await process_frame


## Twenty-two seconds at 30 a second: it stands and is wrong, it drops, it runs at the lens.
func _reel(out: String, lens: Camera3D) -> void:
	lens.projection = Camera3D.PROJECTION_PERSPECTIVE
	lens.fov = 38.0
	var floor_ := MeshInstance3D.new()
	floor_.mesh = PlaneMesh.new()
	(floor_.mesh as PlaneMesh).size = Vector2(80, 80)
	var plain := StandardMaterial3D.new()
	plain.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	plain.albedo_color = Color(0.70, 0.70, 0.71)
	floor_.material_override = plain
	root.add_child(floor_)
	var g := Gaunt.create()
	root.add_child(g)
	var at := Vector3(-0.5, 0, -4.6)
	for n in 660:
		var t := n / 30.0
		if t > 13.0:
			g.set_mood(Gaunt.Mood.DROPS if t < 14.8 else Gaunt.Mood.RUNS)
		if t > 14.8:  # round in a ring, so that every side of it is seen
			var a := (t - 14.8) * 1.5
			at = Vector3(-0.5 + 3.2 * sin(a), 0, -4.6 + 2.2 * (1.0 - cos(a)))
			g.prey = Vector3(0, 1.4, 5)
			g.drive(1.0 / 30.0, at, atan2(3.2 * cos(a), 2.2 * sin(a)))
		else:
			g.prey = Vector3(0, 1.4, 5)
			g.drive(1.0 / 30.0, at, 0.2)
		lens.position = Vector3(0, 1.9, 6.2)
		lens.look_at(Vector3(-0.3, 1.45, -4))
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_jpg(out.path_join("f%04d.jpg" % n), 0.9)
