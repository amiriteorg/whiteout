class_name Quality
extends Node
## Measures real frame times and trades resolution, shadow reach and particle count for a steady frame rate.
## Also reports samples to the server's benchmark log.

const STEPS := [1.0, 0.88, 0.77, 0.67, 0.58, 0.5]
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
	_measure()
	get_window().size_changed.connect(func() -> void:
		_measure()
		set_level(level))
	if OS.has_feature("web_ios") or OS.has_feature("web_android") or OS.has_feature("mobile"):
		level = 1
	set_level(level)


## A phone's native resolution is more than this art needs: aim for at most 820 lines of 3D in a browser
## and 1400 in the app, and start a step below that. The short side counts,
## because a page can load while the phone is still upright.
func _measure() -> void:
	var size := DisplayServer.window_get_size()
	var lines := maxf(minf(size.x, size.y), 1.0)
	var want := 820.0 if OS.has_feature("web") else (1400.0 if OS.has_feature("mobile") else 1500.0)
	_base = clampf(want / lines, 0.3, 1.0)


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
