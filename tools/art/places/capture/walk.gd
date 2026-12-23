extends SceneTree
# Walks the places with the game's own body and motor (PlayerMotor: capsule 0.32 x 1.6 m), at a run.
#   tools/godot.sh --headless --fixed-fps 60 --path game --script <this file> -- [names] [--models DIR]
# routes.json holds the routes: every one has to be walked from its first point to its last without a jump.
# Before that, bodies are dropped all over each model and sent at it from all round, and each has to be able to get away again.
# "within": [x0, z0, x1, z1, y] drops them only there, from that height: for places nobody can see the outside of.
# --models DIR reads <DIR>/places/<name>.glb straight from disk instead of the imported scenes.
const REACH := 0.30
var dir_ := ""
var failed := 0
var ran := 0
var cache := {}


func _initialize() -> void:
	run()


func v3(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func model(name_: String) -> Node3D:
	if dir_ == "":
		return (load("res://assets/models/places/%s.glb" % name_) as PackedScene).instantiate()
	if not cache.has(name_):
		var doc := GLTFDocument.new()
		var st := GLTFState.new()
		if doc.append_from_file("%s/places/%s.glb" % [dir_, name_], st) != OK:
			push_error("cannot read " + name_)
			return Node3D.new()
		cache[name_] = doc.generate_scene(st)
	var n: Node3D = cache[name_].duplicate()
	for m: Node3D in n.find_children("*", "", true, false):
		if String(m.name).ends_with("-colonly"):
			var b := StaticBody3D.new()
			var c := CollisionShape3D.new()
			var mesh: Mesh = m.mesh.get_mesh() if m is ImporterMeshInstance3D else m.mesh
			c.shape = mesh.create_trimesh_shape()
			b.add_child(c)
			m.add_child(b)
	return n


func place(root_: Node3D, items: Array) -> void:
	for i: Dictionary in items:
		var n := model(i.model)
		root_.add_child(n)
		n.position = v3(i.get("pos", [0, 0, 0]))
		n.rotation.y = deg_to_rad(float(i.get("yaw", 0)))
		for k: String in i.get("hide", []):
			n.find_child(k, true, false).free()
		for k: String in i.get("turn", {}):
			var t := n.find_child(k, true, false) as Node3D
			if t == null:
				push_error("%s has no %s" % [i.model, k])
				failed += 1
			else:
				t.rotation_degrees = v3(i.turn[k])


func ground(root_: Node3D) -> void:
	var b := StaticBody3D.new()
	var c := CollisionShape3D.new()
	var s := BoxShape3D.new()
	s.size = Vector3(120, 2, 120)
	c.shape = s
	b.position.y = -1.0
	b.add_child(c)
	root_.add_child(b)


func body(root_: Node3D, at: Vector3) -> Dictionary:
	var b := PlayerMotor.make_body()
	root_.add_child(b)
	var s := PlayerMotor.MotorState.new()
	s.pos = at
	b.global_position = at
	return {"b": b, "s": s}


func go(w: Dictionary, dir: Vector3, buttons := 0) -> void:
	PlayerMotor.step(w.b, w.s, Vector2(dir.x, dir.z), 0.0, 0.0, buttons)


func route(root_: Node3D, title: String, way: Array) -> void:
	ran += 1
	var w := body(root_, v3(way[0]) + Vector3.UP * 0.05)
	for i in 20:
		await physics_frame
		go(w, Vector3.ZERO)
	var top: float = w.s.pos.y
	for k in range(1, way.size()):
		var to := v3(way[k])
		var left := int(60.0 * (2.0 + (to - v3(way[k - 1])).length() / 1.5))
		while true:
			await physics_frame
			var d: Vector3 = to - w.s.pos
			var flat := Vector3(d.x, 0, d.z)
			if flat.length() < REACH and absf(d.y) < 0.40:
				break
			left -= 1
			if left < 0:
				failed += 1
				print("  FAIL %s: stopped at %s on the way to %s (point %d)" % [title, w.s.pos.snappedf(0.01), to, k])
				w.b.queue_free()
				return
			go(w, flat.normalized() * minf(1.0, flat.length() * 2.0 + 0.2))
			top = maxf(top, w.s.pos.y)
	print("  ok   %s: %d points, highest %.2f m" % [title, way.size(), top])
	w.b.queue_free()


func bounds(n: Node) -> AABB:
	var box := AABB()
	var first := true
	for c: CollisionShape3D in n.find_children("*", "CollisionShape3D", true, false):
		var pts: PackedVector3Array = (c.shape as ConcavePolygonShape3D).get_faces()
		for p in pts:
			var q := c.global_transform * p
			box = AABB(q, Vector3.ZERO) if first else box.expand(q)
			first = false
	return box


## True where a body would start inside something: it touches a face, or a ray from there leaves more closed meshes than it enters.
func buried(root_: Node3D, at: Vector3) -> bool:
	var q := PhysicsShapeQueryParameters3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = Config.CAPSULE_RADIUS
	cap.height = Config.CAPSULE_HEIGHT
	q.shape = cap
	q.transform.origin = at + Vector3.UP * Config.CAPSULE_HEIGHT * 0.5
	q.collision_mask = Config.LAYER_WORLD
	if not root_.get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty():
		return true
	var dir := Vector3(0.31, 1.0, 0.17).normalized()
	var n := 0
	for c: CollisionShape3D in root_.find_children("*", "CollisionShape3D", true, false):
		if c.shape is ConcavePolygonShape3D:
			var inv := c.global_transform.affine_inverse()
			var p := (c.shape as ConcavePolygonShape3D).get_faces()
			var o := inv * at
			var d := inv.basis * dir
			for i in range(0, p.size(), 3):
				if Geometry3D.ray_intersects_triangle(o, d, p[i], p[i + 1], p[i + 2]) != null:
					n += 1 if d.dot((p[i + 1] - p[i]).cross(p[i + 2] - p[i])) > 0.0 else -1
	return n != 0


func traps(name_: String, root_: Node3D, deep: float, within: Array) -> void:
	var box := bounds(root_)
	if not within.is_empty():
		box = AABB(Vector3(within[0] + 0.5, 0, within[1] + 0.5), Vector3(within[2] - within[0] - 1.0, within[4], within[3] - within[1] - 1.0))
	ground(root_)
	await physics_frame
	var all: Array[Dictionary] = []
	var pitch := clampf(sqrt(box.size.x * box.size.z / 260.0), 0.35, 0.8)
	var x := box.position.x - 0.5
	while x < box.end.x + 0.5:
		var z := box.position.z - 0.5
		while z < box.end.z + 0.5:
			var from := Vector3(x, maxf(box.end.y, 0.0) + 0.6, z)
			if within.is_empty() or not buried(root_, from):
				all.append(body(root_, from))
			z += pitch
		x += pitch
	var mid := box.get_center()
	for i in 48 if within.is_empty() else 0:
		var a := i * TAU / 48
		# an ellipse round the box, not one that cuts its corners: nobody starts inside a rock
		var w := body(root_, Vector3(mid.x + cos(a) * (box.size.x * 0.7072 + 0.8), 0.05, mid.z + sin(a) * (box.size.z * 0.7072 + 0.8)))
		w.to = Vector3(mid.x + cos(a * 3.0) * box.size.x * 0.3, 0, mid.z + sin(a * 2.0) * box.size.z * 0.3)
		all.append(w)
	for t in 210:
		await physics_frame
		for w in all:
			var d := Vector3.ZERO
			if w.has("to"):
				d = w.to - w.s.pos
				d.y = 0
			go(w, d.normalized() if d.length() > 0.3 else Vector3.ZERO)
	for w in all:
		w.at = w.s.pos
		w.free = w.s.pos.y < -deep
	for k in 16:
		var a := k * TAU / 8 + (0.0 if k < 8 else TAU / 16)
		for t in 45:
			await physics_frame
			for w in all:
				if not w.free:
					go(w, Vector3(cos(a), 0, sin(a)), Config.B_JUMP if t == 2 else 0)
					var d: Vector3 = w.s.pos - w.at
					if Vector2(d.x, d.z).length() > 0.9:
						w.free = true
	var stuck := {}
	for w in all:
		if not w.free:
			stuck[w.at.snappedf(0.1)] = true
	ran += 1
	if stuck.is_empty():
		print("  ok   %s: %d bodies dropped on it and sent at it, all got away" % [name_, all.size()])
	else:
		failed += 1
		print("  FAIL %s: stuck at %s" % [name_, str(stuck.keys().slice(0, 12))])
	for w in all:
		w.b.queue_free()


func run() -> void:
	await process_frame
	var args := Array(OS.get_cmdline_user_args())
	var k := args.find("--models")
	if k >= 0:
		dir_ = args[k + 1]
		args = args.slice(0, k) + args.slice(k + 2)
	var only: Array = Array(String(args[0]).split(",")) if args.size() > 0 and args[0] != "" else []
	var here := (get_script() as Script).resource_path.get_base_dir()
	var routes: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(here + "/routes.json"))
	for name_: String in routes:
		if not only.is_empty() and name_ not in only:
			continue
		var r: Dictionary = routes[name_]
		print(name_)
		var root_ := Node3D.new()
		root.add_child(root_)
		place(root_, r.get("items", [{"model": name_}]))
		if r.get("traps", true):
			await traps(name_, root_, 0.5, r.get("within", []))
		elif r.get("ground", true):
			ground(root_)
		for i in 3:
			await physics_frame
		for title: String in r.get("walk", {}):
			await route(root_, title, r.walk[title])
		root_.queue_free()
		await physics_frame
	print("%s: %d of %d walks failed" % ["PASSED" if failed == 0 and ran > 0 else "FAILED", failed, ran])
	quit(0 if failed == 0 and ran > 0 else 1)
