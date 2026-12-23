extends SceneTree
## Driven by five.mjs. Run the normal game, without sharing a local seat file with other clients on this machine.

class App extends "res://scripts/core/client_main.gd":
	func _remember_seat() -> void:
		pass

	func _forget_seat() -> void:
		pass


var app := App.new()
var control: String
var previous_token := ""
var last_tick := -1
var last_ms := 0
var pause_ms := 0
var respawns := 0
var last_move := ""
var last_move_ms := -1000
var worst := 0.0
var worst_after := ""
var gaps: Array[int] = []
var elapsed := 0
var missing := 0
var welcomes := 0
var moved := 0.0
var start := Vector3.ZERO
var last_check := 0


func _initialize() -> void:
	_start.call_deferred()


func _start() -> void:
	control = Args.parse().control
	root.add_child(app)
	app.net.message.connect(_message)
	app.net.status.connect(func(state: NetClient.State, why: String) -> void:
		if state == NetClient.State.FAILED:
			_report({"failed": why}))
	process_frame.connect(_poll)


func _report(row: Dictionary) -> void:
	print("FIVE ", JSON.stringify(row))


func _message(m: Dictionary) -> void:
	match m.t:
		"welcome":
			welcomes += 1
			last_tick = -1
			_report({"welcome": welcomes, "id": app.me, "rotated": not previous_token.is_empty() and previous_token != app.net.token})
			previous_token = app.net.token
		"s":
			var now := Time.get_ticks_msec()
			if last_tick >= 0:
				elapsed += now - last_ms
				gaps.append(now - last_ms)
				missing += maxi(0, (int(m.k) - last_tick) / Config.SNAPSHOT_EVERY - 1)
			else:
				start = Vector3(m.me[0], m.me[1], m.me[2])
				if last_ms:
					pause_ms = maxi(pause_ms, now - last_ms)
				_report({"playing": welcomes, "party": m.p.size(), "pause_ms": pause_ms})
			last_ms = now
			last_tick = int(m.k)
			moved = maxf(moved, start.distance_to(Vector3(m.me[0], m.me[1], m.me[2])))
		"ev":
			for e: Array in m.e:
				if e[0] in ["respawn", "held"] and int(e[1]) == app.me:
					respawns += int(e[0] == "respawn")
					last_move = e[0]
					last_move_ms = Time.get_ticks_msec()
				if e[0] == "gone":
					_report({"gone": int(e[1]), "roster": app.roster.size(), "muted": app._muted.has(int(e[1])), "way": app._ways.has(int(e[1]))})
				if e[0] == "way":
					_report({"way": int(e[1])})
		"end":
			_report({"end": m.outcome, "party": m.party.size()})
		"err":
			_report({"failed": m.code})


func _state() -> Dictionary:
	var chests := {}
	for key: String in app.trove.chests:
		var c: Dictionary = app.trove.chests[key]
		chests[key] = [c.how, c.state, c.pos.snappedf(0.01)]
	var seals := []
	for key: String in app.world.seals:
		if app.world.seals[key].open >= 1.0:
			seals.append(key)
	var pins := []
	for p: Dictionary in app.screens._pairs:
		if p.pinned and app.screens.facts.has(p.left) and app.screens.facts.has(p.right):
			pins.append(p.id)
	var bound := []
	var struck := []
	for i in app.ritual.stones.size():
		var s: Dictionary = app.ritual.stones[i]
		if s.bound:
			bound.append(i)
		if s.struck:
			struck.append(i)
	var ring := app.stalker
	return {"stage": app.case_state.get("stage"), "flames": app.flames.lit, "chests": chests, "seals": seals,
		"ring": [] if ring.held < 0 else [ring.held, ring.middle, ring.stones, ring.got],
		"first": [app.ritual.state, struck, bound], "pins": pins}


func _poll() -> void:
	var now := Time.get_ticks_msec()
	# Keep raw distances, but flag a large jump just after a server-directed relocation.
	if app.player.worst_correction > worst:
		worst = app.player.worst_correction
		worst_after = last_move if now - last_move_ms <= 500 else ""
	if now - last_check < 60:
		return
	last_check = now
	if not FileAccess.file_exists(control):
		return
	var cmd := FileAccess.get_file_as_string(control)
	DirAccess.remove_absolute(control)
	match cmd:
		"start":
			# Exclude the staggered startup. Do count every correction while the five bots play.
			app.player.corrections = 0
			app.player.worst_correction = 0.0
			worst = 0.0
			worst_after = ""
			gaps.clear()
			missing = 0
			moved = 0.0
			elapsed = 0
			respawns = 0
			start = app.player.motor.pos
			_report({"start": app.me})
		"drop":
			app.net._ws.close(-1)
		"way":
			app._act("self", "way", "30,-40")
		"still":
			app.input.enabled = false
			app._muted[4] = true
		"again":
			app._act("self", "again", "")
		"state":
			_report({"state": _state(), "threads": app.ritual.stones[0].threads.size(),
				"private_order": not app.stalker.order.is_empty(), "roster": app.roster.size()})
		"stats":
			gaps.sort()
			_report({"stats": {"ms": elapsed, "corrections": app.player.corrections, "worst_m": app.player.worst_correction, "worst_after": worst_after,
				"gaps": gaps.size(), "p95_ms": gaps[int(gaps.size() * 0.95)], "max_ms": gaps[-1], "missing": missing,
				"unreadable": app.net.unreadable, "respawns": respawns, "pause_ms": pause_ms, "distance": moved, "lag": app.net.lag * 1000}})
		"leave":
			_report({"unreadable": app.net.unreadable})
			app.net.leave()
			quit()
