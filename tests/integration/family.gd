extends "chaos.gd"
## A family who know no story: each at their own screen, going for their own mark, pressing what the prompt offers, showing the others what
## they find and voting yes. Tells who found and did what, and how long anybody had nothing to go for.
##   tools/godot.sh --headless --path game --max-fps 60 -s ../tests/integration/family.gd -- --bot --seed=1 [--players=3] [--story=borrowed_light]

const Newcomer := preload("newcomer.gd")
const PATIENCE := 120 * HZ  # on one step before the party is carried there

class Member:
	var app: App
	var walker := Newcomer.Walker.new()
	var did: Array[String] = []
	var idle := 0
	var longest := 0
	var beside := 0
	var last := ""


var party: Array[Member] = []
var carried := 0


func _run() -> void:
	var o := Args.parse()
	run_seed = int(o.get("seed", "1"))
	seed(run_seed)
	var many := int(o.get("players", "3"))
	var story: String = o.get("story", "silent_relay")
	room.valley_seed = maxi(1, run_seed)
	host.room = room
	host.options = {"room": "FAMILY", "port": "0", "bind": "127.0.0.1", "lobby": ""}
	root.add_child(host)
	url = "ws://127.0.0.1:%d" % host.port
	for i in many:
		var view := SubViewport.new()
		view.own_world_3d = true
		view.size = Vector2i(1280, 720)
		root.add_child(view)
		var one := Member.new()
		one.app = App.new()
		one.walker.client = one.app
		party.append(one)
		apps.append(one.app)
		view.add_child(one.app)
	await _wait(2)
	for i in many:
		var a := apps[i]
		a._join("Bot %d" % i, i, host.code, url)
		await _until(func() -> bool: return a.me == i and a.screens.current == "lobby", "lobby")
	apps[0]._act("self", "story", story)
	for i in range(1, many):
		apps[i]._act("self", "ready", "1")
	await _wait(30)
	apps[0]._act("self", "begin", "")
	await _until(func() -> bool: return apps.all(func(a: App) -> bool: return a._started and a.player.ready_to_play), "a start")
	for one in party:
		one.app.input.bot = one.walker
		_member(one)
	var from := room.tick
	var step := ""
	var since := from
	while not room.ended and room.tick - from < 25 * 60 * HZ and carried < 7 and not failed:
		await _wait(1)
		var now := room.case.stage_id() + "/" + " ".join(apps.map(func(a: App) -> String: return a.case_state.get("sought", "")))
		if now != step:
			step = now
			since = room.tick
			print("%5d s  %s" % [(room.tick - from) / HZ, step])
		if room.case.stage_id() != "hold" and room.tick - since > PATIENCE:
			since = room.tick
			carried += 1
			for one in party:
				print("FAR   %s at %s, mark %s, %s" % [one.app.case_state.get("sought", ""), one.app.player.motor.pos.round(), one.app.map.goal.round(), one.app.screens.current])
				_beside(one)
	var good: bool = room.ended and room.case.outcome == "solved"
	for one in party:
		var stats: Dictionary = room.seats[one.app.me].stats
		var found := room.case.facts.keys().filter(func(id: String) -> bool: return room.case.facts[id].finder == one.app.me)
		print("  %d found %d, went for %d: %s; down %d, longest without a goal %d s" % [one.app.me, found.size(), one.did.size(), ", ".join(one.did), stats.falls, one.longest / HZ])
	print("%s family of %d in %s: %s after %d s, carried %d times, %d flames left" % ["PASS" if good else "FAIL", many, story, room.case.outcome if room.ended else "never reached the end, last " + step,
		(room.tick - from) / HZ, carried, room.seven.lit])
	quit(0 if good else 1)


func _member(one: Member) -> void:
	var a := one.app
	var t := 0
	while not room.ended and not failed:
		await _wait(1)
		t += 1
		one.idle = one.idle + 1 if a.map.goal == Vector3.INF and not a.screens.is_open() else 0
		one.longest = maxi(one.longest, one.idle)
		if a.opening.visible or a.screens.is_open():
			if t % 45 == 0:
				_answer(one)
			continue
		var sought: String = a.case_state.get("sought", "")
		var there: bool = sought != "" and a._nearest_spot() == sought
		var way: Vector3 = a.map.goal - a.player.motor.pos if a.map.goal != Vector3.INF else Vector3.ZERO
		one.beside = one.beside + 1 if not there and way != Vector3.ZERO and Vector2(way.x, way.z).length() < 9.0 and absf(way.y) < 9.0 else 0
		if one.beside > 10 * HZ and room.case.stage_id() != "hold":
			one.beside = 0
			_beside(one)
		if there and a.hud.prompt != "" and t % 30 == 0:
			await _use(one, sought)


## What somebody does with a page that has opened: show the others if it offers to, agree to a name, or put it away.
func _answer(one: Member) -> void:
	var a := one.app
	if a.opening.visible:
		var key := InputEventKey.new()
		key.pressed = true
		key.keycode = KEY_SPACE
		a.opening._input(key)
		return
	if a.screens.current == "vote":
		a._act("board", "vote", "yes")
	for b: Button in a.screens.find_children("*", "Button", true, false):
		if b.text == a.tr("Show the others") and b.is_visible_in_tree() and not b.disabled:
			b.pressed.emit()
			return
	a._on_ui(&"menu")


func _use(one: Member, sought: String) -> void:
	var a := one.app
	one.walker.busy = true
	a._on_ui(&"interact")
	await _wait(24)
	var data: Dictionary = room.case.data
	match a.screens.current:
		"lock":
			for id: String in data.locks:
				if data.facts[id].spot == sought and data.locks[id].needs.all(func(any: Array) -> bool: return any.any(func(f: String) -> bool: return room.case.facts.has(f))):
					a._act(sought, "examine", data.locks[id].answer)
		"console" when data.id != "silent_relay" or room.case.tokens.has("code:" + data.puzzle[sought]):
			a._act(sought, "set", str(int(data.puzzle[data.puzzle[sought]])))
		"dialogue":
			for t: Dictionary in data.npcs[sought.trim_prefix("npc_")].topics:
				if t.has("gives") and room.case._can_ask(t, a.me):
					a._act(sought, "ask", t.id)
		"board":
			a._act("board", "propose", Newcomer.VERDICT[data.id])
	if one.last != sought:
		one.last = sought
		one.did.append(sought)
	await _wait(30)
	if a.screens.is_open():
		_answer(one)
	one.walker.busy = false


func _beside(one: Member) -> void:
	var goal: Vector3 = one.app.map.goal
	var seat := room.seats[one.app.me]
	if goal == Vector3.INF:
		return
	for reach: float in [0.9, 1.4, 1.9, 2.3]:
		for turn in 12:
			var at := room._ground(goal + Vector3(0, 0.3, reach).rotated(Vector3.UP, turn * TAU / 12.0), 2.5)
			if at != Vector3.INF and room._fits(seat, at) and WorldBuilder.can_reach(room.get_world_3d().direct_space_state, at, goal, 2.6, true):
				seat.motor.pos = at + Vector3.UP * 0.05
				return
