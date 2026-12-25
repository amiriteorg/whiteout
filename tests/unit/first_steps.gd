extends SceneTree
## tools/godot.sh --headless --path game -s ../tests/unit/first_steps.gd

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	if not ok:
		failures += 1
	print("  ok   " if ok else " FAIL  ", what)


func _run() -> void:
	Prefs.ephemeral = true
	Prefs.choose("language", "en")
	var hud := Hud.new()
	var input := InputHub.new()
	input.enabled = true
	hud.touch = true
	_check(hud.tip() == "Drag the stick to move", "start with a single movement prompt")
	input.move = Vector2.RIGHT
	hud.guide(input, false, false)
	_check(hud.tip() == "Swipe on the right to look", "movement gives way to look")
	input.look(Vector2(0, -0.22))
	hud.guide(input, false, false)
	_check(hud.tip() == "Tap the double arrow to jump", "manual look gives way to jump")
	Hud.remember("jump")
	_check(hud.tip() == "Hold jump to fly", "direct flight follows a jump")
	hud.guide(input, false, true)
	_check(hud.tip() == "", "no wings prompt while mounted")
	hud.guide(input, false, false)
	Hud.remember("fly")
	_check(hud.tip() == "", "finished movement stays quiet")
	hud.flying = true
	hud.marker = hud.eye + Vector3(0, 0, -200)
	_check(hud.tip() == "", "nobody far from the goal is told to land")
	hud.marker = hud.eye + Vector3(0, 0, -40)
	_check(hud.tip() == "Pull the stick back to slow down and land", "near the goal they hear how")
	hud._riding = true
	_check(hud.tip() == "", "an animal lands by itself")
	hud._riding = false
	input.move = Vector2(0, 1)
	hud.guide(input, false, false)
	_check(hud.tip() == "", "whoever has braked once knows it")
	input.move = Vector2.ZERO
	hud.flying = false
	hud.marker = Vector3.INF
	hud.prompt = "Examine"
	hud.tried(8, "examine")
	hud.answered(8, false)
	_check(hud.tip() == "Tap the hand to interact", "a refused interaction never completes a lesson")
	hud.tried(9, "examine")
	hud.answered(9, true)
	hud.unshared = 1
	_check(hud.tip() == "", "no sharing hint alone")
	hud.mates.append({"id": 4})
	_check(hud.tip() == "Open the book to share a clue", "an unshared clue with friends teaches sharing")
	hud.guide(input, true, false)
	_check(hud.tip() == "Tap Help, then stay close", "helping takes priority in reach")
	hud.tried(10, "revive")
	hud.answered(10, true)
	_check(hud.tip() == "Tap Help, then stay close", "starting a revive is not completing one")
	Hud.remember("help")
	hud.tried(11, "share")
	hud.answered(11, true)
	_check(hud.tip() == "", "completed lessons stay quiet")
	Hud.remember("enabled", false)
	_check(not Hud.tips_on() and hud.tip() == "", "the setting disables tips")
	input.free()
	hud.free()
	print("PASS" if failures == 0 else "FAIL")
	quit(1 if failures else 0)
