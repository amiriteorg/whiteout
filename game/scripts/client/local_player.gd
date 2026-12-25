class_name LocalPlayer
extends Node3D
## Predicts the local player with the shared motor and corrects itself when the server disagrees.

signal acted(fx: int)
signal fired(from: Vector3, dir: Vector3, id: int, power: float)

const MAX_PENDING := 240
const LEAP := 18.0  # an animal further off than this is not leapt to but simply sat on

var body: CharacterBody3D
var motor := PlayerMotor.MotorState.new()
var weapon := Weapon.WeaponState.new()
var ready_to_play := false
var downed := false
var corrections := 0
var _agreed: Array = []  # the last command both sides had the same answer to
var worst_correction := 0.0
var at_blade := INF  # metres to whoever a swing would meet: a step into it stops in front of them
var trace := false  # tests: say what differed
var view_position := Vector3.ZERO  # smoothed for rendering
var view_facing := 0.0
var _previous := Vector3.ZERO
var _previous_facing := 0.0
var _error := Vector3.ZERO
var _climbs := false  # the way into a saddle is a leap, slower than putting a wrong guess right
var _seq := 0
var _pending: Array[Array] = []  # [command, motor after it, weapon after it]
var _outbox: Array = []
var _verdict: Array = []  # newest [ack, motor, weapon] from the server, waiting for the next physics tick


func _init() -> void:
	body = PlayerMotor.make_body()
	add_child(body)


func begin(at_seq: int) -> void:
	_seq = maxi(_seq, at_seq)
	_pending.clear()
	_agreed = []
	_outbox.clear()
	_verdict = []
	ready_to_play = false  # the first snapshot places us


func tick(input: InputHub, net: NetClient, render_tick: float) -> void:
	if not _verdict.is_empty():
		_settle(_verdict[0], _verdict[1], _verdict[2])
		_verdict = []
	if not ready_to_play:
		return
	_seq += 1
	var move := input.move.snapped(Vector2(0.001, 0.001))
	if motor.lunge > 0 and at_blade < 1.5 and move.y < 0.0:
		move.y = 0.0
	var yaw := snappedf(wrapf(input.yaw, -PI, PI), 0.0001)
	var pitch := snappedf(input.pitch, 0.0001)
	var cmd := [_seq, move.x, move.y, yaw, pitch, input.take_buttons()]
	_previous = motor.pos
	_previous_facing = motor.facing
	var fx := _apply(motor, weapon, cmd, true)
	if fx != 0:
		acted.emit(fx)
	_pending.append([cmd, motor.copy(), weapon.pack()])
	if _pending.size() > MAX_PENDING:
		_pending.pop_front()
	_outbox.append(cmd)
	if _outbox.size() >= Config.INPUT_EVERY:
		net.send("in", {"c": _outbox, "rt": snappedf(render_tick, 0.01)})
		_outbox = []


## Snapshots arrive during render frames, but replaying moves there would use the render frame's time step: move_and_slide
## takes its delta from the engine. So the verdict waits for the next physics tick.
func reconcile(ack: int, me: Array, wp: Array) -> void:
	_verdict = [ack, me, wp]


func _settle(ack: int, me: Array, wp: Array) -> void:
	var truth := PlayerMotor.MotorState.unpack(me)
	if not ready_to_play:
		_agreed = [[ack], truth.copy(), wp]
		motor = truth
		weapon.restore(wp)
		_previous = truth.pos
		view_position = truth.pos
		_error = Vector3.ZERO
		ready_to_play = true
		return
	var predicted: Array = []
	while not _pending.is_empty() and _pending[0][0][0] <= ack:
		predicted = _pending.pop_front()
	if predicted.is_empty():
		predicted = _agreed  # the server repeats itself when no command reached it in time; that is no disagreement
	if not predicted.is_empty() and predicted[0][0] == ack and not truth.differs(predicted[1]) \
			and _same_weapon(predicted[2], wp):
		_agreed = predicted
		return
	if trace:
		print("correction at %d: %s" % [ack, "nothing pending" if predicted.is_empty() else "\n  truth %s %s\n  guess %s %s" % [me, wp, predicted[1].pack(), predicted[2]]])
	var before := motor.pos
	var mounts := motor.mount == 0 and truth.mount != 0
	# A grant can change without another command arriving. Remember the accepted state for repeated acks.
	_agreed = [[ack], truth.copy(), wp]
	motor = truth
	weapon.restore(wp)
	for p in _pending:
		_apply(motor, weapon, p[0], false)
		p[1] = motor.copy()
		p[2] = weapon.pack()
	var gap := before - motor.pos
	corrections += 1
	# Being lifted into a saddle is the server's news, not a wrong guess, and a sky manta is called from far off.
	if not mounts:
		worst_correction = maxf(worst_correction, gap.length())
	_climbs = mounts or (_climbs and motor.mount != 0)
	var glides := gap.length() < (LEAP if mounts else 3.0)
	_previous -= gap
	_error = _error + gap if glides else Vector3.ZERO
	if not glides:
		_previous = motor.pos


## How far the picture still is from where the player really stands. An animal under them is where it is, not where they come from.
func lag() -> Vector3:
	return _error


## The slot, what is loaded and what is carried. Timers may differ by nothing that matters for long.
static func _same_weapon(a: Array, b: Array) -> bool:
	for i: int in [0, 1, 2, 6, 7, 14, 16]:
		if a[i] != int(b[i]):
			return false
	return absi(a[8] - int(b[8])) < 2 and absi(a[11] - int(b[11])) < 2 and absi(a[13] - int(b[13])) < 4


func update_view(delta: float) -> void:
	_error = _error.lerp(Vector3.ZERO, 1.0 - exp((-7.0 if _climbs else -14.0) * delta))
	_climbs = _climbs and _error.length() > 0.05
	var part := Engine.get_physics_interpolation_fraction()
	view_position = _previous.lerp(motor.pos, part) + _error
	view_facing = lerp_angle(_previous_facing, motor.facing, part)


func _apply(m: PlayerMotor.MotorState, w: Weapon.WeaponState, cmd: Array, live: bool) -> int:
	var move := Vector2(cmd[1], cmd[2]).limit_length()
	var buttons: int = cmd[5]
	if downed:
		move = Vector2.ZERO
		buttons = 0
	var fx := PlayerMotor.step(body, m, move, cmd[3], cmd[4], buttons)
	if Weapon.use(w, body, m, cmd[3], cmd[4], buttons, not downed) and live:
		var left := buttons & Config.B_LEFT_SHOULDER != 0
		var from := Aim.shoulder_point(get_world_3d().direct_space_state, m.pos, cmd[3], left, m.mount)
		fired.emit(from, Aim.astray(cmd[3], cmd[4], w.stray), w.id(), w.power)
	return fx
