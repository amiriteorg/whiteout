class_name Quality
extends Node
## Measures real frame times and trades resolution, shadow reach and particle count for a steady frame rate.
## Also reports samples to the server's benchmark log.

const STEPS := [1.0, 0.85, 0.72, 0.6, 0.5, 0.42]
const WINDOW := 2.5

var level := 0
var target_ms := 17.5
var report := {}
var fixed := false
var _frames := PackedFloat32Array()
var _long := PackedFloat32Array()
var _last := 0
var _clock := 0.0
var _good := 0.0
var _long_clock := 0.0
var _base := 1.0
var _apply: Callable


func setup(apply: Callable) -> void:
	_apply = apply
	# A phone's native resolution is far beyond what this art needs: aim for about 800 lines of 3D.
	var lines := float(DisplayServer.window_get_size().y)
	_base = clampf(820.0 / maxf(lines, 1.0), 0.3, 1.0) if OS.has_feature("web") or OS.has_feature("mobile") else clampf(1500.0 / maxf(lines, 1.0), 0.5, 1.0)
	if OS.has_feature("web_ios") or OS.has_feature("web_android") or OS.has_feature("mobile"):
		level = 1
	set_level(level)


func set_level(to: int) -> void:
	level = clampi(to, 0, STEPS.size() - 1)
	get_viewport().scaling_3d_scale = _base * STEPS[level]
	_apply.call(level)


func _process(delta: float) -> void:
	var now := Time.get_ticks_usec()
	if _last > 0:
		var ms := (now - _last) / 1000.0
		if ms < 500.0:  # a hidden tab is not a slow frame
			_frames.append(ms)
			_long.append(ms)
	_last = now
	_clock += delta
	_long_clock += delta
	if _clock > WINDOW and _frames.size() > 20:
		_frames.sort()
		var p80 := _frames[int(_frames.size() * 0.8)]
		if not fixed:
			if p80 > target_ms * 1.25 and level < STEPS.size() - 1:
				set_level(level + 1)
				_good = 0.0
			elif p80 < target_ms * 1.03:
				_good += _clock
				if _good > 20.0 and level > 0:  # climb back slowly so it doesn't flap
					set_level(level - 1)
					_good = 0.0
			else:
				_good = 0.0
		_frames.clear()
		_clock = 0.0


## Statistics since the previous call.
func sample() -> Dictionary:
	if _long.size() < 10:
		return {}
	_long.sort()
	var n := _long.size()
	var out := {
		"n": n, "fps": snappedf(1000.0 / _long[n / 2], 0.1), "p50": snappedf(_long[n / 2], 0.01), "p95": snappedf(_long[int(n * 0.95)], 0.01),
		"p99": snappedf(_long[int(n * 0.99)], 0.01), "max": snappedf(_long[n - 1], 0.1), "secs": snappedf(_long_clock, 0.1),
		"draws": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		"tris": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		"vram": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"mem": snappedf(OS.get_static_memory_usage() / 1048576.0, 0.1), "scale": snappedf(get_viewport().scaling_3d_scale, 0.01), "level": level,
	}
	_long.clear()
	_long_clock = 0.0
	return out
