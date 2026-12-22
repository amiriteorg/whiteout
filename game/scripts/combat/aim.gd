class_name Aim
## Shot geometry. The camera sits straight behind the shoulder point, so a ray from that point along the view
## direction passes exactly under the reticle and can never hit something between the camera and the player.


static func direction(yaw: float, pitch: float) -> Vector3:
	return Vector3(-sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch))


## Riders look and shoot from the saddle.
static func pivot_height(mount: int) -> float:
	return Config.PIVOT_HEIGHT + [0.0, 1.9, 1.7][mount]


static func shoulder_point(space: PhysicsDirectSpaceState3D, pos: Vector3, yaw: float, left: bool, mount := 0) -> Vector3:
	var pivot := pos + Vector3.UP * pivot_height(mount)
	var side := Vector3.RIGHT.rotated(Vector3.UP, yaw) * (-Config.SHOULDER if left else Config.SHOULDER)
	var query := PhysicsRayQueryParameters3D.create(pivot, pivot + side * 1.4, Config.LAYER_WORLD)
	var hit := space.intersect_ray(query)
	if hit.is_empty():
		return pivot + side
	return pivot + side * clampf((pivot.distance_to(hit.position) - 0.18) / Config.SHOULDER, 0.0, 1.0)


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
