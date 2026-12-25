extends SceneTree
## What a fight tells the one who fights, on the real client against its own server: a sound and a marker for every weapon's hit, a sound before
## every blow, prints where a Still One walked, and the way up onto an animal's back.
## tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/felt.gd -- --solo

const S := Hostile.State

class Ears:
	extends Sound
	var heard: Array[String] = []

	func play(clip: String, at: Vector3, volume := 0.0, pitch := 1.0) -> void:
		heard.append(clip)
		super(clip, at, volume, pitch)


class Held:
	extends Bot
	var buttons := 0

	func drive(input: InputHub, _delta: float) -> void:
		input.move = Vector2.ZERO
		input._held = buttons


var client: Node
var room: Room
var seat: Room.Seat
var ears := Ears.new()
var hand := Held.new()
var open := Vector3.ZERO
var dropped := 0
var paced := false  # no faster than a clock on the wall, so that the host doesn't hang up
var _last := 0
var checks := 0
var failures := 0


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
	print(" ok   " if ok else " FAIL ", what)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	client = (load("res://scripts/core/client_main.gd") as GDScript).new()
	root.add_child(client)
	for i in 1200:
		await process_frame
		if client._started and client.player.ready_to_play:
			break
	if not client._started:
		print("FAIL the client never joined")
		quit(1)
		return
	room = client._host.room
	client.net.status.connect(func(state: NetClient.State, _why: String) -> void: dropped += int(state == NetClient.State.RETRYING))
	seat = room.seats[0]
	client.add_child(ears)
	client.sound = ears
	client.battle.sound = ears
	client.input.bot = hand
	room.animals.clear()
	room.caller._until = 1 << 40
	room.pace._next = 1 << 40
	open = room._ground(Vector3(92, 60, 268), 60.0)
	await _frames(60)
	await _hits()
	await _warnings()
	await _prints()
	await _found()
	paced = true
	await _saddles()
	await _watched()
	print("%s %d checks, %d failures" % ["PASS" if failures == 0 else "FAIL", checks, failures])
	quit(0 if failures == 0 else 1)


## Every weapon: what it hits is heard once, and the one who hit it sees that they did.
func _hits() -> void:
	for who in Kit.PEOPLE.size():
		for id: int in Kit.PEOPLE[who].weapons:
			var melee: bool = Weapon.KINDS[id].how == "melee"
			var h: Hostile
			var before := 0
			var marked := false
			var hits := 0
			for again in 3:
				await _joined()
				var lost := dropped
				_become(who)
				_place()
				h = _foe("sentinel", 1.8 if melee else 8.0)
				h.hushed_until = 1 << 40
				while seat.weapon.id() != id:
					seat.weapon.slot = 1 - seat.weapon.slot
				await _frames(40)
				_look(h)
				await _frames(20)
				before = h.hp
				ears.heard.clear()
				client.hud._hit = 0.0
				marked = false
				for i in 120:
					hand.buttons = Config.B_AIM * int(not melee) | (Config.B_FIRE if i < 45 else 0)
					await _frames(1)
					marked = marked or client.hud._hit > 0.0
					if h.hp < before and i > 70:
						break
				hand.buttons = 0
				hits = ears.heard.filter(func(c: String) -> bool: return c in ["hit_stone", "shatter", "bloom"]).size()
				if dropped == lost:
					break  # else the host, whose clock is a real one, hung up on a client whose clock runs ahead: that trial says nothing
			check(h.hp < before and hits > 0 and marked, "%s with %s: %d damage, %d sounds, %s" % [Kit.PEOPLE[who].name, Weapon.KINDS[id].name, before - h.hp, hits, "marked" if marked else "not marked"])


## Nothing is raised without being heard.
func _warnings() -> void:
	for state: S in [S.WINDUP, S.SECOND, S.CROUCH, S.THROW, S.FAN, S.SLAM]:
		_place()
		var h := _foe("warden" if state in [S.THROW, S.FAN, S.SLAM] else "sentinel", 5.0)
		h.awake = true
		h.hushed_until = 1 << 40
		await _frames(60)
		h.hushed_until = 0
		ears.heard.clear()
		h.target_id = seat.id
		h._enter(state, 5.0)
		for i in 200:  # the news travels over a real socket, which doesn't keep pace with a clock that runs ahead
			await _frames(1)
			if not ears.heard.is_empty() and client.creatures.hostiles[h.id].state == state:
				break
		check("throw" in ears.heard or "stone" in ears.heard, "%s is heard" % S.keys()[state])


## One that comes up behind somebody leaves its steps in the snow, a stride apart; one that is put back where it stood leaves none on the way.
func _prints() -> void:
	_place()
	var h := _foe("sentinel", -20.0)  # behind them
	h.target_id = seat.id
	var from: int = client.fx._next_print
	h._enter(S.STALK)
	var start := h.global_position
	for i in 400:
		await _frames(1)
		if h.global_position.distance_to(start) > 14.0:
			break
	h.hushed_until = 1 << 40
	await _frames(40)
	var made: int = posmod(client.fx._next_print - from, Fx.PRINTS)
	var walked := h.global_position.distance_to(start)
	check(made >= walked / 1.8 and made <= walked / 0.7, "what comes up behind leaves its steps: %d in %.0f m" % [made, walked])
	from = client.fx._next_print
	h.global_position = room._ground(open + Vector3(12, 6, 12))
	await _frames(60)
	check(client.fx._next_print == from, "what is put somewhere else leaves none")


## What lies by the way is told while they go on, and can be read again.
func _found() -> void:
	_place()
	await _joined()
	client.screens.close()
	room.tell(seat, "read", {"title": "A knot", "text": "Somebody tied this.", "passing": true})
	for i in 300:
		await _frames(1)
		if client.hud._caption == "Somebody tied this.":
			break
	check(client.hud._caption == "Somebody tied this." and not client.screens.is_open() and client.screens.history[-1] == ["A knot", "Somebody tied this."], "a find by the way doesn't stop anybody, and stays in the history")


## An animal is got onto, not cut to: the figure and the camera cover the way there, and the animal stays where it is.
func _saddles() -> void:
	for h in room.hostiles:  # an animal that smells one lets nobody near
		h.global_position = Vector3(200, 0, 200)
		h.home = h.global_position
		h.hushed_until = 1 << 40
	for case: Array in [["elk", 2.6], ["manta", 11.0]]:
		var body := 0.0
		var eye := 0.0
		var beast := 0.0
		var drop := 0.0
		var sat := false
		for again in 3:
			await _joined()
			var lost := dropped
			room._unseat(seat)
			room.animals.clear()
			_place()
			await _frames(60)
			var a := Spirit.new(9000 + again + int(case[1]) * 10, case[0], [open.x, open.y, open.z, 0.0], RandomNumberGenerator.new())
			a.pos = room._ground(seat.motor.pos + Vector3(case[1], 20, 0), 40.0) + Vector3.UP * (3.0 if case[0] == "manta" else 0.0)
			a.state = Animal.State.LOOK
			a.trust[seat.id] = 1.0
			room.animals.append(a)
			for i in 1500:  # it only hears which animals there are when it joins
				if not client.creatures.animals.has(a.id):
					client.creatures._add_animal(a.id, case[0])
				await _frames(1)
				if client.creatures.animals.has(a.id) and client.creatures.animals[a.id].node.visible:
					break
			await _frames(20)
			var figure: Avatar = client.avatars[client.me]
			var was := _hips(figure)
			var saw: Vector3 = client.rig.camera.global_position
			var stood: Vector3 = client.creatures.animals[a.id].node.position
			body = 0.0
			eye = 0.0
			beast = 0.0
			for i in 150:
				if seat.motor.mount == 0 and i % 20 == 0:
					room.act(seat, 1, str(a.id), "ride", "")
				await _frames(1)
				body = maxf(body, _hips(figure).distance_to(was))
				eye = maxf(eye, client.rig.camera.global_position.distance_to(saw))
				beast = maxf(beast, client.creatures.animals[a.id].node.position.distance_to(stood))
				was = _hips(figure)
				saw = client.rig.camera.global_position
				stood = client.creatures.animals[a.id].node.position
			sat = figure.steed != null and seat.motor.mount != 0
			drop = 0.0
			hand.buttons = Config.B_SLIDE
			for i in 14:
				was = _hips(figure)
				await _frames(1)
				drop = maxf(drop, _hips(figure).distance_to(was))
			sat = sat and figure.steed == null
			hand.buttons = 0
			if dropped == lost:
				break
		check(sat, "somebody gets onto the %s from %.1f m, and off" % case)
		check(body < 1.2 and eye < 2.0, "in a leap: the figure moves %.2f m in a frame at most, the camera %.2f m" % [body, eye])
		check(drop < 1.2, "and slides down again (%.2f m)" % drop)
		check(beast < 0.8, "and the %s waits where it is (%.2f m)" % [case[0], beast])


## The same, seen by somebody who stands beside it.
func _watched() -> void:
	room.animals.clear()
	var other: Room.Seat = room.join("Kira", "", 2).seat
	_place()
	for case: Array in [["elk", 2.8], ["manta", 7.5]]:
		var body := 0.0
		var beast := 0.0
		for again in 3:
			await _joined()
			var lost := dropped
			room._unseat(other)
			other.motor = PlayerMotor.MotorState.new()
			other.motor.who = other.look
			other.motor.pos = room._ground(open + Vector3(3, 20, -8), 40.0)
			var a := Spirit.new(9100 + again + int(case[1]) * 10, case[0], [open.x, open.y, open.z, 0.0], RandomNumberGenerator.new())
			a.pos = room._ground(other.motor.pos + Vector3(case[1], 20, 0), 40.0) + Vector3.UP * (2.0 if case[0] == "manta" else 0.0)
			a.state = Animal.State.LOOK
			a.trust[other.id] = 1.0
			room.animals.assign([a])
			for i in 600:
				if not client.creatures.animals.has(a.id):
					client.creatures._add_animal(a.id, case[0])
				await _frames(1)
				if i > 60 and client.creatures.animals[a.id].node.visible and client.avatars.has(other.id) and client.avatars[other.id].visible:
					break
			body = 0.0
			beast = 0.0
			var was := _hips(client.avatars[other.id])
			var stood: Vector3 = client.creatures.animals[a.id].node.position
			for i in 150:
				if other.motor.mount == 0 and i % 20 == 0:
					room.act(other, 1, str(a.id), "ride", "")
				await _frames(1)
				body = maxf(body, _hips(client.avatars[other.id]).distance_to(was))
				beast = maxf(beast, client.creatures.animals[a.id].node.position.distance_to(stood))
				was = _hips(client.avatars[other.id])
				stood = client.creatures.animals[a.id].node.position
			if dropped == lost:
				break
		check(client.avatars[other.id].steed != null and body < 1.2 and beast < 0.8, "others see them leap onto the %s: %.2f m in a frame at most, and it waits (%.2f m)" % [case[0], body, beast])


func _hips(a: Avatar) -> Vector3:
	return a.skeleton.global_transform * a.skeleton.get_bone_global_pose(a._hips).origin


## A trial that starts while they are still coming back says nothing.
func _joined() -> void:
	for i in 1200:
		if seat.connected and client.net.state == NetClient.State.JOINED:
			return
		await _frames(1)


func _frames(n: int) -> void:
	for i in n:
		seat.hp = 1000
		await process_frame
		if paced:
			OS.delay_usec(clampi(16667 - (Time.get_ticks_usec() - _last), 0, 16667))
			_last = Time.get_ticks_usec()


func _become(i: int) -> void:
	seat.look = i
	seat.weapon = Weapon.WeaponState.of(i)
	seat.motor.who = i
	room.events.append(["gone", 0])
	room.events.append(["join", 0, Kit.PEOPLE[i].name, Kit.PEOPLE[i].model])


func _place() -> void:
	seat.motor = PlayerMotor.MotorState.new()
	seat.motor.who = seat.look
	seat.motor.pos = open
	client.input.yaw = 0.0
	client.input.pitch = 0.0


func _look(h: Hostile) -> void:
	var space := room.get_world_3d().direct_space_state
	for i in 2:
		var from := Aim.shoulder_point(space, seat.motor.pos, client.input.yaw, false)
		var to: Vector3 = h.global_position + Vector3.UP * h.spec.height * 0.55 - from
		client.input.yaw = atan2(-to.x, -to.z)
		client.input.pitch = asin(to.normalized().y)


## One of those the client knows of, put in front of the player; the others are out of the way.
func _foe(kind: String, ahead: float) -> Hostile:
	var found: Hostile = null
	for h in room.hostiles:
		if found == null and h.kind == kind:
			found = h
		else:
			h.global_position = Vector3(200, 0, 200)
			h.home = h.global_position
			h.hushed_until = 1 << 40
	found.hushed_until = 0
	found.global_position = room._ground(open + Vector3(0, 6, -ahead))
	found.home = found.global_position
	found.velocity = Vector3.ZERO
	found.history.clear()
	found.hp = found.full
	found.target_id = -1
	found._called = true
	found.awake = false
	found._enter(S.STILL)
	return found
