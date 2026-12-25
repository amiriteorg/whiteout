class_name Quality
extends Node
## Measures real frame times and trades resolution, shadow reach and particle count for a steady frame rate.
## Also reports samples to the server's benchmark log.

const STEPS := [1.0, 0.88, 0.77, 0.67, 0.58, 0.5]
const WINDOW := 2.5
const EASE := 1.2  # seconds in which distances and shadows walk to a new level, so nothing vanishes in one frame
const NUDGE := 0.125  # of a level at a time
const CLIMB := 20.0  # seconds of good frames before a step up...
const CLIMB_MOST := 160.0  # ...and at most this, after steps up that didn't last
const REST := 60.0  # before trying fewer pixels again when they bought nothing, twice as long each time
const REST_MOST := 960.0

var level := 0
var shown := 0.0  # what the distances stand at now, on the way to `level`
var target_ms := 17.5
var report := {}
var fixed := false
var loading := false:  # frames behind the dark say nothing about the game's
	set(on):
		loading = on
		_frames.clear()
		_clock = 0.0
var _frames := PackedFloat32Array()
var _long := PackedFloat32Array()
var _given := PackedFloat32Array()  # the same frames as the engine tells the game about them, evened out or not
var _last := 0
var _clock := 0.0
var _good := 0.0
var _climb := CLIMB
var _climbed := INF  # seconds since the last step up
var _eased := 0.0
var _before := 0.0  # frame time when the last drop in resolution was made, until it has proved its worth
var _from := 0  # the level it was made from
var _steps_tried := 0
var _patience := 0.0
var _rest := REST
var _long_clock := 0.0
var _base := 1.0
var _apply: Callable


func setup(apply: Callable) -> void:
	_apply = apply
	_measure()
	get_window().size_changed.connect(func() -> void:
		_measure()
		_sharpen())
	if OS.has_feature("web_ios") or OS.has_feature("web_android") or OS.has_feature("mobile"):
		level = 1
	shown = level
	set_level(level)
	_apply.call(shown)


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
	_sharpen()


## Only the 3D picture: words and buttons are drawn on top of it at the screen's own resolution.
func _sharpen() -> void:
	get_viewport().scaling_3d_scale = _base * STEPS[level]


## The next small step of everything else on its way to `level`.
func _ease(delta: float) -> void:
	if shown == level:
		return
	_eased += delta
	if _eased < EASE * NUDGE:
		return
	_eased = 0.0
	shown = move_toward(shown, level, NUDGE * maxf(1.0, ceilf(absf(shown - level))))
	_apply.call(shown)


func _process(delta: float) -> void:
	_ease(delta)
	var now := Time.get_ticks_usec()
	if _last > 0:
		var ms := (now - _last) / 1000.0
		if ms < 500.0 and not loading:  # a hidden tab is not a slow frame
			_frames.append(ms)
			_long.append(ms)
			_given.append(delta * 1000.0)
	_last = now
	_clock += delta
	_long_clock += delta
	if _clock > WINDOW and _frames.size() > 20:
		judge(_mean(), _clock)
		_frames.clear()
		_clock = 0.0


## The average, not a percentile: a phone hands out its 60 frames a second at uneven moments, and that is not slowness.
func _mean() -> float:
	var mean := 0.0
	for ms in _frames:
		mean += ms / _frames.size()
	return mean


## What `secs` of frames of `mean` ms each say about the level.
func judge(mean: float, secs: float) -> void:
	_patience = maxf(_patience - secs, 0.0)
	_climbed += secs
	if fixed:
		return
	if _before > 0.0 and mean > _before * 0.92:
		# Fewer pixels bought no time, so pixels are not what it waits for: take the sharpness back and leave it be.
		_steps_tried += 1
		if _steps_tried >= 2:
			set_level(_from)
			_before = 0.0
			_steps_tried = 0
			_patience = _rest
			_rest = minf(_rest * 2.0, REST_MOST)  # a phone saving its battery draws 30 a second whatever is left out
		else:
			set_level(level + 1)
	elif mean > target_ms * 1.25 and level < STEPS.size() - 1 and _patience <= 0.0:
		# A step up that is taken back at once was one too many: wait longer before the next, or it goes up and down all evening.
		_climb = minf(_climb * 2.0, CLIMB_MOST) if _climbed < CLIMB else CLIMB
		_before = mean
		_from = level
		_steps_tried = 0
		_good = 0.0
		set_level(level + 1)
	elif mean < target_ms * 1.03:
		_before = 0.0
		_good += secs
		if _good > _climb and level > 0:  # climb back slowly so it doesn't flap
			_good = 0.0
			_climbed = 0.0
			set_level(level - 1)
	else:
		_before = 0.0
		_good = 0.0


## Statistics since the previous call.
func sample() -> Dictionary:
	if _long.size() < 10:
		return {}
	_long.sort()
	_given.sort()
	var n := _long.size()
	var out := {
		"n": n, "fps": snappedf(n / _long_clock, 0.1), "p50": snappedf(_long[n / 2], 0.01), "p95": snappedf(_long[int(n * 0.95)], 0.01),
		"p99": snappedf(_long[int(n * 0.99)], 0.01), "max": snappedf(_long[n - 1], 0.1), "given05": snappedf(_given[int(n * 0.05)], 0.01), "given95": snappedf(_given[int(n * 0.95)], 0.01), "secs": snappedf(_long_clock, 0.1),
		"draws": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		"tris": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		"vram": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"mem": snappedf(OS.get_static_memory_usage() / 1048576.0, 0.1), "scale": snappedf(get_viewport().scaling_3d_scale, 0.01), "level": level,
		"think": snappedf(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, 0.01), "tick": snappedf(Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0, 0.01),
	}
	_long.clear()
	_given.clear()
	_long_clock = 0.0
	return out
