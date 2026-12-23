class_name Aim
## Shot geometry. The camera sits straight behind the shoulder point, so a ray from that point along the view
## direction passes exactly under the reticle and can never hit something between the camera and the player.


static func direction(yaw: float, pitch: float) -> Vector3:
	return Vector3(-sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch))


## The same, a little off: `stray` is to the side and up, in radians.
static func astray(yaw: float, pitch: float, stray: Vector2) -> Vector3:
	return direction(yaw + stray.x / maxf(cos(pitch), 0.2), pitch + stray.y)


## Riders look and shoot from the saddle.
static func pivot_height(mount: int) -> float:
	return Config.PIVOT_HEIGHT + [0.0, 1.9, 1.7][mount]


static func shoulder_point(space: PhysicsDirectSpaceState3D, pos: Vector3, yaw: float, left: bool, mount := 0) -> Vector3:
	var side := Vector3.RIGHT.rotated(Vector3.UP, yaw) * (-Config.SHOULDER if left else Config.SHOULDER)
	return sweep(space, probe(), pos + Vector3.UP, pos + Vector3.UP * pivot_height(mount) + side)


static func probe(radius := 0.2) -> PhysicsShapeQueryParameters3D:
	var ball := SphereShape3D.new()
	ball.radius = radius
	var query := PhysicsShapeQueryParameters3D.new()
	query.collision_mask = Config.LAYER_WORLD
	query.shape = ball
	return query


## Start inside the player's capsule. A cast starting at saddle height can already be through a roof.
static func sweep(space: PhysicsDirectSpaceState3D, query: PhysicsShapeQueryParameters3D, from: Vector3, to: Vector3) -> Vector3:
	query.transform.origin = from
	query.motion = to - from
	var clear := space.cast_motion(query)[0]
	# A sphere already brushing a cliff can miss that entire face on a cast.
	# The centre line must also be clear, even right at the shoulder.
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, query.collision_mask, query.exclude))
	if not hit.is_empty():
		var radius := (query.shape as SphereShape3D).radius
		var reach := from.distance_to(hit.position) - radius
		if reach < 0.0:
			return hit.position + hit.normal * (radius + 0.01)
		return from + query.motion.normalized() * maxf(0.0, minf(reach, query.motion.length() * clear) - 0.01)
	if clear >= 1.0:
		return to
	return from + query.motion.normalized() * maxf(0.0, query.motion.length() * clear - 0.01)


## An animated weapon may stick through cover. Fall back to the real origin for its flash and trail.
static func muzzle(space: PhysicsDirectSpaceState3D, from: Vector3, tip: Vector3) -> Vector3:
	return tip if space.intersect_ray(PhysicsRayQueryParameters3D.create(from, tip, Config.LAYER_WORLD)).is_empty() else from


## Distance along a unit ray to a vertical capsule (feet at `base`), or INF.
static func ray_capsule(from: Vector3, dir: Vector3, base: Vector3, radius: float, height: float) -> float:
	var best := INF
	var a := base + Vector3.UP * radius
	var b := base + Vector3.UP * (height - radius)
	var o := Vector2(from.x - a.x, from.z - a.z)
	var d := Vector2(dir.x, dir.z)
	var qa := d.length_squared()
	if qa > 1e-9:
		var qb := o.dot(d)
		var disc := qb * qb - qa * (o.length_squared() - radius * radius)
		if disc >= 0.0:
			var t := (-qb - sqrt(disc)) / qa
			var y := from.y + dir.y * t
			if t >= 0.0 and y >= a.y and y <= b.y:
				best = t
	for c: Vector3 in [a, b]:
		var oc := from - c
		var half := oc.dot(dir)
		var disc := half * half - (oc.length_squared() - radius * radius)
		if disc >= 0.0:
			var t := -half - sqrt(disc)
			if t >= 0.0:
				best = minf(best, t)
	return best
