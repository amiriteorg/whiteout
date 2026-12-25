class_name Track
extends RefCounted
## Interpolation buffer for one remote thing: [tick, position, yaw, extra...] samples, read a little in the past.

const KEEP := 14

var samples: Array[Array] = []


## `cut`: it didn't go there, it was put there, so there is nothing to see in between.
func push(tick: float, pos: Vector3, yaw: float, extra: Array, cut := false) -> void:
	if not samples.is_empty() and tick <= samples[-1][0]:
		return
	samples.append([tick, pos, yaw, extra, cut])
	if samples.size() > KEEP:
		samples.pop_front()


## Returns [position, yaw, newest extra at that time, velocity]. Extrapolates for at most 0.2 s, then holds.
func at(tick: float) -> Array:
	var n := samples.size()
	if n == 0:
		return []
	if n == 1 or tick <= samples[0][0]:
		return [samples[0][1], samples[0][2], samples[0][3], Vector3.ZERO]
	for i in range(n - 1, 0, -1):
		var a := samples[i - 1]
		var b := samples[i]
		if tick >= a[0]:
			var span: float = b[0] - a[0]
			var t := minf((tick - a[0]) / span, 1.0 + 12.0 / span)
			var gap: float = a[1].distance_to(b[1])
			var jumps: bool = gap > 9.0 or b[4]  # respawn or teleport: don't slide across the map
			if jumps:
				t = 1.0 if t >= 1.0 else 0.0
			return [a[1].lerp(b[1], t), lerp_angle(a[2], b[2], minf(t, 1.0)), (b if t >= 0.5 else a)[3],
				(b[1] - a[1]) / (span * Config.DT) if not jumps and t < 1.0 + 11.9 / span else Vector3.ZERO]
	return []
