extends Bot
## A separate input stream for each hero. Held buttons go through the ordinary input
## hub and predicted motor. Change course often enough to get off walls and fences.

const ACTIONS := [Config.B_FIRE, Config.B_DASH, Config.B_WINGS, Config.B_RELOAD, Config.B_SLIDE,
	Config.B_JUMP, Config.B_SPELL_A, Config.B_SPELL_B, Config.B_LANTERN, Config.B_SWAP,
	Config.B_FIRE | Config.B_AIM, Config.B_JUMP | Config.B_DASH, Config.B_LEFT_SHOULDER, Config.B_WALK]

var rng := RandomNumberGenerator.new()
var turn := 0.0
var tilt := 0.0
var bits := 0
var stick := Vector2.ZERO
var anchor := Vector3.ZERO
var blocked := 0
var longest := 0
var _hold := 0
var _turn_at := 0


func drive(input: InputHub, _delta: float) -> void:
	input.move = stick
	input.yaw = turn
	input.pitch = tilt
	input._held = bits


func stop() -> void:
	stick = Vector2.ZERO
	bits = 0


func move(t: int) -> void:
	if t == 0 or t >= _turn_at:
		turn = rng.randf_range(-PI, PI)
		tilt = rng.randf_range(-0.75, 0.35)
		stick = Vector2.UP.rotated(rng.randf_range(-0.95, 0.95))
		_turn_at = t + rng.randi_range(22, 107)
	# Exercise both weapons and both spells between bursts of completely random input.
	if t < 300:
		bits = Config.B_SPRINT
		if t < 25 or t >= 78 and t < 105:
			bits |= Config.B_FIRE
		if t >= 32 and t < 40:
			bits |= Config.B_SPELL_A
		if t >= 45 and t < 55:
			bits |= Config.B_SWAP
		if t >= 111 and t < 120:
			bits |= Config.B_RELOAD
		if t >= 124 and t < 135:
			bits |= Config.B_SPELL_B
		if t >= 144 and t < 153:
			bits |= Config.B_LANTERN
		if t >= 160 and t < 172:
			bits |= Config.B_SLIDE
		if t >= 185 and t < 204:
			bits |= Config.B_JUMP
		if t >= 206 and t < 214:
			bits |= Config.B_WINGS
		if t >= 222 and t < 235:
			bits |= Config.B_DASH
		_hold = 0
	elif t >= _hold:
		bits = Config.B_SPRINT if rng.randf() < 0.65 else 0
		for i in rng.randi_range(1, 4):
			bits |= ACTIONS[rng.randi() % ACTIONS.size()]
		_hold = t + rng.randi_range(4, 33)
