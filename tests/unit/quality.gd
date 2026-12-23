extends SceneTree
## What makes the picture simpler and finer again, and that it does so without a jump and without going up and down for ever.
##   tools/godot.sh --headless --path game -s ../tests/unit/quality.gd

const TURN := 2.5

var failures := 0
var checks := 0
var seen: Array[float] = []


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		print("FAIL ", what)


func _made() -> Quality:
	var q := Quality.new()
	root.add_child(q)
	q.set_process(false)
	seen.clear()
	q.setup(func(level: float) -> void: seen.append(level))
	return q


## How often the level changed in `secs`, with `cost` saying what a frame takes at a level.
func _play(q: Quality, secs: float, cost: Callable) -> int:
	var changes := 0
	for i in int(secs / TURN):
		var was := q.level
		q.judge(cost.call(q.level), TURN)
		changes += int(q.level != was)
	return changes


func _run() -> void:
	var q := _made()
	_play(q, 60.0, func(_l: int) -> float: return 16.7)
	check(q.level == 0, "a steady sixty keeps the finest picture")
	_play(q, 30.0, func(l: int) -> float: return 30.0 if l < 2 else 16.7)
	check(q.level >= 1, "a slow one gets a simpler picture (%d)" % q.level)
	q.free()

	q = _made()
	var slow := func(l: int) -> float: return 24.0 if l < 1 else 16.7
	var early := _play(q, 120.0, slow)
	var late := 0
	for i in 5:
		late = _play(q, 120.0, slow)
	check(early > 0, "it steps down and tries the finer picture again")
	check(late <= 2, "and tries less and less often when that doesn't last (%d changes in two minutes, %d at first)" % [late, early])
	q.free()

	q = _made()
	q.set_level(4)
	var stuck := func(_l: int) -> float: return 33.3
	var first := _play(q, 120.0, stuck)
	check(q.level == 4, "simpler pictures that buy nothing are taken back, to the level they came from (%d)" % q.level)
	var last := 0
	for i in 8:
		last = _play(q, 120.0, stuck)
	check(last < first, "and tried less often (%d, %d at first)" % [last, first])
	q.free()

	q = _made()
	seen.clear()
	q.set_level(3)
	var most := 0.0
	var at := 0.0
	for i in 300:
		q._ease(1.0 / 60.0)
		most = maxf(most, q.shown - at)
		at = q.shown
	check(seen.size() > 8 and seen[-1] == 3.0, "distances arrive at the level (%s)" % [seen])
	check(most <= Quality.NUDGE * 3.0, "in small steps (%.2f of a level at most)" % most)
	q.free()

	q = _made()
	q.fixed = true
	q.set_level(2)
	_play(q, 120.0, func(_l: int) -> float: return 50.0)
	check(q.level == 2, "a level the player chose stays")
	q.free()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(1 if failures else 0)
