class_name JumpRings
extends Node3D
## Watch the ripple or listen for the high bell. Three lanterns count the jumps.

const COLD := Color(0.08, 0.78, 1.0)
const GOLD := Color(1.0, 0.48, 0.08)

var _count := 0
var _standing := 0
var _score := 0
var _due := 0
var _jumped := 0
var _near := false
var _beat := -1
var _pads: Array[MeshInstance3D] = []
var _lights: Array[MeshInstance3D] = []
var _wave: MeshInstance3D
var _ice: ShaderMaterial
var _fire: ShaderMaterial
var _plane := PlaneMesh.new()


func reset(row: Array) -> void:
	hide()
	_near = false
	_beat = -1
	_read(row if not row.is_empty() else [0, 0, 0, 0, 0])


func _read(row: Array) -> void:
	_count = int(row[0])
	_standing = int(row[1])
	_score = int(row[2])
	_due = int(row[3])
	_jumped = int(row[4])


func hear(row: Array, game: Node) -> void:
	var was := _score
	var before := _due
	var steps := _jumped
	var occupied := _standing
	if _count != int(row[0]):
		_near = false
	_read(row)
	if before != _due:
		_beat = -1
	if not _near:
		return
	if _score > was:
		game.sound.play("seal", IceDance.MIDDLE, 2.0, 0.7 + _score * 0.2)
		game.fx.puff(IceDance.MIDDLE, 24, 2.0, 0.11, GOLD, 1.2)
		game.fx.ring(IceDance.MIDDLE, 9.0, GOLD, 1.0)
		if _score == IceDance.ROUNDS:
			game.hud.team_hint(tr("The ice has opened. A page of Orm’s is in your journal."))
		elif _count == 1:
			game.fx.beacon(IceDance.circle(1, _score, 0), COLD, null, 5.0)
			game.hud.team_hint(tr("Follow the light to the next ring"))
	elif before != 0 and _due == 0:
		game.hud.team_hint(tr("Back to the rings. Jump on the high bell."))
	elif _due == 0 and _standing != occupied and _standing != 0:
		var filled := 0
		for i in _count:
			filled += (_standing >> i) & 1
		game.hud.team_hint(tr("One to a ring   %d / %d") % [filled, _count])
	elif _jumped != steps:
		for i in _count:
			if (_jumped ^ steps) & (1 << i):
				game.fx.puff(IceDance.circle(_count, _score, i), 12, 1.5, 0.1, GOLD, 0.9)


func _piece(mesh: Mesh, parent: Node3D) -> MeshInstance3D:
	var piece := MeshInstance3D.new()
	piece.mesh = mesh
	piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(piece)
	return piece


func _build(fx: Fx) -> void:
	_ice = fx._glow(COLD, 2, 1.7)
	_fire = fx._glow(GOLD, 2, 2.0)
	for i in Config.MAX_PLAYERS:
		var pad := _piece(_plane, self)
		pad.scale = Vector3.ONE * IceDance.RADIUS
		_pads.append(pad)
	_wave = _piece(_plane, self)
	_wave.position = IceDance.MIDDLE + Vector3.UP * 0.17
	_wave.material_override = fx._glow(Color(0.5, 0.88, 1.0), 2, 1.5)
	var frame := Flames._frame()
	var fire := Flames._tongue()
	var glow := fx._glow(GOLD, 0, 2.4)
	var waiting := fx._glow(COLD, 0, 1.4)
	for i in IceDance.ROUNDS:
		var lamp := _piece(frame, self)
		_piece(fire, lamp).position.y = -0.17
		_piece(fx._quad, lamp).material_override = glow
		_piece(fx._quad, lamp).material_override = waiting
		_lights.append(lamp)


func update(game: Node) -> void:
	var distance: float = game.player.view_position.distance_to(IceDance.MIDDLE)
	visible = _score < IceDance.ROUNDS and _count > 0 and distance < 85
	if not visible or distance > 23:
		_near = false
	if not visible:
		return
	if _wave == null:
		_build(game.fx)
	if not _near and distance < 18:
		_near = true
		game.hud.team_hint(tr("Stand in the ring. Jump as the ripple reaches you.") if _count == 1 else tr("One to a ring. Jump together as the ripple reaches you."))
	var now: float = game._server_tick
	var angle := 0.0 if game.rig.steady else now * Config.DT * 0.4
	for i in _lights.size():
		var lamp := _lights[i]
		var side := angle + TAU * i / IceDance.ROUNDS
		lamp.position = IceDance.MIDDLE + Vector3(sin(side), 2.2 if i < _score else 1.35, cos(side))
		lamp.get_child(0).visible = i < _score
		for j in [1, 2]:
			var halo: MeshInstance3D = lamp.get_child(j)
			halo.visible = (i < _score) == (j == 1)
			halo.global_basis = game.rig.camera.global_basis.scaled(Vector3.ONE * 2.1)
	for i in _pads.size():
		var pad := _pads[i]
		pad.visible = i < _count
		if pad.visible:
			var bit := 1 << i
			pad.position = IceDance.circle(_count, _score, i) + Vector3.UP * (0.65 if _jumped & bit else 0.09)
			pad.material_override = _fire if _standing & bit else _ice
	_wave.visible = _due > 0
	if _due == 0:
		return
	var progress := 1.0 + (now - _due) / IceDance.windup(_count, _score)
	_wave.scale = Vector3.ONE * maxf(0.02, progress * IceDance.OUT * 1.08)
	var beat := clampi(floori(progress * 3.0), 0, 3)
	if beat > _beat and _near:
		_beat = beat
		game.sound.play("bell", IceDance.MIDDLE, 0.0 if beat < 3 else 5.0, 0.6 + beat * 0.28)
		if beat == 0:
			game.hud.team_hint(tr("Jump on the high bell   %d / 3") % (_score + 1))
		elif beat == 3:
			game.hud.team_hint(tr("Jump!"))
