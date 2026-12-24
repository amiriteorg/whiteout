extends SceneTree
## What touching things feels like, on the paths people take. Where solid and drawn differ is solid.gd's business.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/bump.gd [-- --list]
## Paths, houses and things come from the layout, so new land is covered as soon as it has routes, statics or scatter in there.
## Somebody sprints along every path and up to 4 m beside it, both ways, with the camera behind them:
##   hops     a small ledge is stepped onto, not jumped onto and dropped back from
##   camera   no tree beside or behind the path throws the camera into the hero's neck, and the lens stays out of everything else
## and then runs, dashes, slides and glides into walls, posts, trunks and stones:
##   through  nobody comes out on the other side or stops inside
##   wall     whoever meets a long wall at an angle goes on along it
##   roof     whoever lands on a roof edge stays down or goes over it, and doesn't bounce
## and stands in a resident's place.

const HOP := 0.03  # metres up in one tick and down in the next, or the other way round
const HOPS := 90  # of some 210000 ticks; what is left is broken ground
const JERK := 0.5  # metres the camera may come closer in a tick
## Left as they are: an inner corner of the lodge and a seam in the slope behind the storage office, where a step now and then is lost,
## and a wall of the same house met almost head on.
const STOPS := 4
const OFFSETS: Array[float] = [-4.0, -2.5, -1.2, 0.0, 1.2, 2.5, 4.0]

var failures := 0
var space: PhysicsDirectSpaceState3D
var body: CharacterBody3D
var world: WorldBuilder.World
var rig := CameraRig.new()
var input := InputHub.new()
var ticks := 0
var hops := {}
var jerks := {}
var inside := {}
var folding := {}  # where the trees stand that foliage.gdshader folds away; a dead trunk stays, and so the camera stops at it


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	failures += int(not ok)
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	var room := Room.new()
	room.case_path = ProjectSettings.globalize_path("res://").path_join("../server_content/cases/borrowed_light.json")
	root.add_child(room)
	world = room.world
	body = PlayerMotor.make_body()
	room.add_child(body)
	root.add_child(rig)
	root.add_child(input)
	rig.past = world.fold
	await physics_frame
	await physics_frame
	space = room.get_world_3d().direct_space_state
	var layout: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(WorldBuilder.LAYOUT))
	for model: String in layout.scatter:
		if model.begins_with("spruce") or model.begins_with("birch"):
			for i: Array in layout.scatter[model].items:
				folding[Vector2(i[0], i[2])] = true
	for key: String in layout.routes:
		var line := WorldBuilder.points(layout.routes[key])
		for off in OFFSETS:
			_path(line, off)
			var back := line.duplicate()
			back.reverse()
			_path(back, off)
	var list := Args.parse().has("list")
	for found: Dictionary in [hops, jerks, inside]:
		for at: Vector3i in found:
			if list or found != hops:
				print("         ", found[at])
	_check(ticks > 150000, "%d ticks along the paths" % ticks)
	_check(_sum(hops) <= HOPS, "hops: %d on small ledges" % _sum(hops))
	_check(_sum(jerks) == 0, "camera: thrown forward by a tree %d times" % _sum(jerks))
	_check(_sum(inside) == 0, "camera: inside something %d times" % _sum(inside))
	_rush(layout)
	_along(_houses(layout, ["lodge", "cabin", "storage_office", "relay_station"]))
	_roofs(_houses(layout, ["lodge", "cabin", "storage_office", "hamlet_house_a", "hamlet_house_b", "relay_station"]))
	await _resident(room)
	print("%s %d failures" % ["PASS" if failures == 0 else "FAIL", failures])
	quit(mini(failures, 1))


func _sum(found: Dictionary) -> int:
	return found.values().reduce(func(n: int, f: Array) -> int: return n + f[1], 0)


func _note(found: Dictionary, at: Vector3, what: String) -> void:
	var place := Vector3i((at / 1.5).floor())
	if found.has(place):
		found[place][1] += 1
	else:
		found[place] = [at.snappedf(0.01), 1, what]


func _floor(at: Vector3, up := 3.0, down := 6.0) -> Vector3:
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * up, at + Vector3.DOWN * down, Config.LAYER_WORLD))
	return hit.position if not hit.is_empty() else Vector3.INF


## Not inside a house or under the skin of a hill: nothing solid between here and a little way up, seen from up there.
func _above_ground(at: Vector3) -> bool:
	return space.intersect_ray(PhysicsRayQueryParameters3D.create(at + Vector3.UP * 60.0, at + Vector3.UP * 0.2, Config.LAYER_WORLD)).is_empty()


func _beside(line: Array[Vector3], i: int, off: float) -> Vector3:
	var along := line[mini(i + 1, line.size() - 1)] - line[maxi(i - 1, 0)]
	along.y = 0.0
	return line[i] + along.normalized().cross(Vector3.UP) * off


func _path(line: Array[Vector3], off: float) -> void:
	var s := PlayerMotor.MotorState.new()
	var start := _floor(_beside(line, 0, off))
	s.pos = (start if start != Vector3.INF else line[0]) + Vector3.UP * 0.1
	rig.snap()
	var i := 1
	var wait := 0
	var last_rise := 0.0
	var last_eye := 0.0
	input.pitch = -0.12
	for t in 7200:
		var to := _beside(line, i, off) - s.pos
		to.y = 0.0
		if to.length() < 1.5 or wait > 240:  # there, or something the size of a house is in the way
			var skipped := wait > 240
			i += 1
			wait = 0
			while skipped and i < line.size():  # put down at the next place with room to stand
				s.pos = _floor(_beside(line, i, off), 1.5, 6.0) + Vector3.UP * 0.1
				if s.pos.is_finite() and _above_ground(s.pos) and not body.test_move(Transform3D(Basis.IDENTITY, s.pos), Vector3.ZERO, null, 0.001, true):
					break
				i += 1
			if i >= line.size():
				return
			if skipped:
				s.vel = Vector3.ZERO
				rig.snap()
			continue
		var yaw := atan2(-to.x, -to.z)
		var before := s.pos.y
		var was_grounded := s.grounded
		PlayerMotor.step(body, s, Vector2(0, -1), yaw, 0.0, Config.B_SPRINT)
		ticks += 1
		var rise := s.pos.y - before
		if was_grounded and s.grounded and rise * last_rise < 0.0 and minf(absf(rise), absf(last_rise)) > HOP:
			_note(hops, s.pos, "%.2f, %.2f" % [last_rise, rise])
		last_rise = rise
		input.yaw = yaw if wait == 0 and i == 1 else lerp_angle(input.yaw, yaw, 0.1)
		rig.follow(Config.DT, s.pos, input, s)
		var eye := rig.camera.global_position
		var arm := eye.distance_to(s.pos + Vector3.UP * 1.5)
		if wait > 1 and last_eye - arm > JERK and _tree_at(eye + Vector3.BACK.rotated(Vector3.UP, input.yaw) * 0.03):
			_note(jerks, s.pos, "%.1f, %.1f" % [last_eye, arm])
		last_eye = arm
		if t % 4 == 0 and _lens_in(eye):
			_note(inside, s.pos, "lens at %s" % eye.snappedf(0.01))
		wait += 1


func _tree_at(eye: Vector3) -> bool:
	var ball := Aim.probe(0.24)
	ball.transform.origin = eye
	var hits := space.intersect_shape(ball, 4)
	return not hits.is_empty() and hits.all(func(h: Dictionary) -> bool: return _is_tree(h))


func _is_tree(h: Dictionary) -> bool:
	if not String(h.collider.name).begins_with("ScatterColliders"):
		return false
	var owner_: CollisionShape3D = h.collider.shape_owner_get_owner(h.collider.shape_find_owner(h.shape))
	return folding.has(Vector2(owner_.position.x, owner_.position.z))


func _lens_in(eye: Vector3) -> bool:
	var ball := Aim.probe(0.1)
	ball.transform.origin = eye
	return space.intersect_shape(ball, 4).any(func(h: Dictionary) -> bool: return not _is_tree(h))


## Into one of everything from all round, as fast as each way of moving goes.
func _rush(layout: Dictionary) -> void:
	var marks: Array[Vector3] = []
	for item: Dictionary in layout.static:
		if item.pos[0] != 0 or item.pos[2] != 0:
			marks.append(Vector3(item.pos[0], item.pos[1], item.pos[2]))
	for list: Dictionary in [layout.props, layout.scatter]:
		for model: String in list:
			if model in WorldBuilder.LOOSE or model.begins_with("grass"):
				continue
			var items: Array = list[model] if list[model] is Array else list[model].items
			for i in mini(items.size(), 12):
				var p: Array = items[i * items.size() / mini(items.size(), 12)]
				marks.append(Vector3(p[0], p[1], p[2]))
	for i in Rite.STONES:
		marks.append(Rite.stone_at(world, i))
	var through := 0
	var runs := 0
	for mark in marks:
		for d in 10:
			var dir := Vector3.FORWARD.rotated(Vector3.UP, TAU * d / 10.0)
			var from := _floor(mark - dir * 9.0, 4.0, 10.0)
			if from == Vector3.INF:
				continue
			for mode in 4:
				var s := PlayerMotor.MotorState.new()
				s.pos = from + Vector3.UP * (0.1 if mode < 3 else 1.6)
				if body.test_move(Transform3D(Basis.IDENTITY, s.pos), Vector3.ZERO, null, 0.001, true):
					continue
				if mode == 3:
					s.flying = true
					s.vel = dir * PlayerMotor.FLY_MAX
				runs += 1
				for t in 70:
					var before := s.pos
					var to := mark - s.pos
					PlayerMotor.step(body, s, Vector2(0, -1), atan2(-to.x, -to.z), 0.0,
						[Config.B_SPRINT, Config.B_SPRINT | (Config.B_DASH if t % 40 == 20 else 0), Config.B_SPRINT | (Config.B_SLIDE if t == 30 else 0), 0][mode])
					var a := before + Vector3.UP * 0.8
					var b := s.pos + Vector3.UP * 0.8
					# A hill is one skin that stops from outside, so whoever began under it may come out.
					if _wall_between(a, b):
						through += 1
						if through < 6:
							print("         through something at %s, way %d" % [s.pos.snappedf(0.01), mode])
						break
	_check(runs > 3000 and through == 0, "through: %d of %d runs into %d things" % [through, runs, marks.size()])


func _wall_between(a: Vector3, b: Vector3) -> bool:
	return a.distance_squared_to(b) > 0.0001 and not space.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, Config.LAYER_WORLD)).is_empty()


func _houses(layout: Dictionary, models: Array) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for item: Dictionary in layout.static:
		if item.model in models:
			out.append(Vector3(item.pos[0], item.pos[1], item.pos[2]))
	return out


## The lodge's and the cabin's long walls, at three angles. Going along costs what the angle costs and no more.
func _along(houses: Array[Vector3]) -> void:
	var slow := 0
	var tried := 0
	for centre in houses:
		for d in 16:
			var into := Vector3.FORWARD.rotated(Vector3.UP, TAU * d / 16.0)
			var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(centre - into * 14.0 + Vector3.UP * 1.2, centre + Vector3.UP * 1.2, Config.LAYER_WORLD))
			if hit.is_empty() or absf(hit.normal.y) > 0.1:
				continue
			var side: Vector3 = hit.normal.cross(Vector3.UP)
			for lean: float in [30.0, 45.0, 60.0]:
				var dir := (-hit.normal as Vector3).rotated(Vector3.UP, deg_to_rad(lean))
				var s := PlayerMotor.MotorState.new()
				var from := _floor(hit.position + hit.normal * 1.0, 0.3, 3.0)
				if from == Vector3.INF:
					continue
				s.pos = from + Vector3.UP * 0.05
				var stops := 0
				var along := side * signf(side.dot(dir))
				for t in 60:
					var before := s.pos
					PlayerMotor.step(body, s, Vector2(0, -1), atan2(-dir.x, -dir.z), 0.0, Config.B_SPRINT)
					var near := space.intersect_ray(PhysicsRayQueryParameters3D.create(s.pos + Vector3.UP * 0.8, s.pos + Vector3.UP * 0.8 - hit.normal * 0.45, Config.LAYER_WORLD))
					# In a corner, or up against a crate, stopping is right.
					var ahead := body.test_move(Transform3D(Basis.IDENTITY, s.pos + hit.normal * 0.05 + Vector3.UP * 0.35), along * 0.3)
					if t > 20 and not near.is_empty() and not ahead and (s.pos - before).length() < PlayerMotor.RUN * sin(deg_to_rad(lean)) * Config.DT * 0.3:
						stops += 1
				tried += 1
				slow += int(stops > 6)
				if stops > 6:
					print("         at %s, %d degrees off" % [s.pos.snappedf(0.01), lean])
	_check(tried > 40 and slow <= STOPS, "wall: %d of %d stopped dead on a wall they met at an angle" % [slow, tried])


func _roofs(houses: Array[Vector3]) -> void:
	var bounced := 0
	var landed := 0
	for centre in houses:
		for d in 24:
			for out: float in [2.5, 3.5, 4.5, 5.5]:
				var s := PlayerMotor.MotorState.new()
				var top := _floor(centre + Vector3(sin(d * TAU / 24), 0, cos(d * TAU / 24)) * out, 20.0, 20.0)
				if top == Vector3.INF or top.y < centre.y + 2.0:
					continue
				s.pos = top + Vector3.UP * 3.0
				var changes := 0
				var was := false
				for t in 120:
					PlayerMotor.step(body, s, Vector2.ZERO, 0.0, 0.0, 0)
					changes += int(s.grounded != was)
					was = s.grounded
				landed += 1
				if changes > 6:
					bounced += 1
					if bounced < 4:
						print("         %d times on and off at %s" % [changes, s.pos.snappedf(0.01)])
	_check(landed > 100 and bounced == 0, "roof: %d of %d bounced" % [bounced, landed])


func _resident(room: Room) -> void:
	var seat: Room.Seat = room.join("Kira", "", 0).seat
	room.company.lobby = false
	for i in 5:
		await physics_frame
	for h in room.hostiles:
		h.damage(9999, -1)
	for r in room.residents:
		r.pos = r.post  # they stroll: one in fourteen was out on a walk already, further from their post than this allows
		r.act = Resident.Act.WORK
		r.timer = 60.0
		seat.motor = PlayerMotor.MotorState.new()
		seat.motor.pos = r.pos + Vector3(0.1, 0.05, 0.0)
		for i in 90:
			await physics_frame
		var gap := Vector2(r.pos.x - seat.motor.pos.x, r.pos.z - seat.motor.pos.z).length()
		_check(gap > 0.5 and r.pos.distance_to(r.post) < 2.0, "%s steps back from somebody standing in them (%.2f m)" % [r.key, gap])
