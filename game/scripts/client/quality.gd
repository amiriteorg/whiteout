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
var _before := 0.0  # frame time when the last drop in resolution was made, until it has proved its worth
var _steps_tried := 0
var _patience := 0.0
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
		# The average, not a percentile: a phone hands out its 60 frames a second at uneven moments, and that is not slowness.
		var mean := 0.0
		for ms in _frames:
			mean += ms / _frames.size()
		_patience = maxf(_patience - _clock, 0.0)
		if not fixed:
			if _before > 0.0 and mean > _before * 0.92:
				# Fewer pixels bought no time, so pixels are not what it waits for: take the sharpness back and leave it be.
				_steps_tried += 1
				if _steps_tried >= 2:
					set_level(maxi(level - 2, 0))
					_before = 0.0
					_steps_tried = 0
					_patience = 60.0
				else:
					set_level(level + 1)
			elif mean > target_ms * 1.25 and level < STEPS.size() - 1 and _patience <= 0.0:
				_before = mean
				_steps_tried = 0
				set_level(level + 1)
				_good = 0.0
			elif mean < target_ms * 1.03:
				_before = 0.0
				_good += _clock
				if _good > 20.0 and level > 0:  # climb back slowly so it doesn't flap
					set_level(level - 1)
					_good = 0.0
			else:
				_before = 0.0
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
		"n": n, "fps": snappedf(n / _long_clock, 0.1), "p50": snappedf(_long[n / 2], 0.01), "p95": snappedf(_long[int(n * 0.95)], 0.01),
		"p99": snappedf(_long[int(n * 0.99)], 0.01), "max": snappedf(_long[n - 1], 0.1), "secs": snappedf(_long_clock, 0.1),
		"draws": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		"tris": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		"vram": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"mem": snappedf(OS.get_static_memory_usage() / 1048576.0, 0.1), "scale": snappedf(get_viewport().scaling_3d_scale, 0.01), "level": level,
		"think": snappedf(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, 0.01), "tick": snappedf(Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0, 0.01),
	}
	_long.clear()
	_long_clock = 0.0
	return out
