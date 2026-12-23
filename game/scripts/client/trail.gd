class_name Trail
extends MeshInstance3D
## What the eye keeps of a blade: a pale ribbon between the guard and the point, along the way they really went, for the fast part of a swing only.
## One mesh for everybody, written over in place. It is drawn in the last moment before the picture, when the arms are where they will be seen.

const AT_ONCE := 6  # swings that can be seen at the same time; one more takes over the oldest
const ROWS := 18  # places along a ribbon
const KEPT := 24  # moments remembered of each swing
const LASTS := 0.10  # seconds until a place the blade has left is clear again
const BEFORE := 0.075  # seconds before the blow lands when the arm is fast enough to leave anything
const AFTER := 0.055  # and until when, after it
const COLOUR := Color(0.62, 0.81, 1.0)  # colder than snow, or it would be lost before it
const DENSE := 0.66  # how white it is at the point, where it is whitest
const ACROSS := [0.0, 0.42, 1.0]  # guard, a place between, point
const VEIL := [0.0, 0.42, 1.0]  # how much there is of it at each


class Swing:
	var who: Avatar
	var blow := -1  # which of the avatar's blows this belongs to
	var tool: Node3D
	var low := Vector3.ZERO  # both ends of what cuts, in the axes of the weapon
	var high := Vector3.ZERO
	var from := 0.0
	var until := 0.0
	var count := 0  # moments written, the last KEPT of them still there
	var times := PackedFloat32Array()
	var lows := PackedVector3Array()
	var highs := PackedVector3Array()
	var shown := false


var _swings: Array[Swing] = []
var _next := 0
var _points := PackedByteArray()
var _paint := PackedByteArray()
var _sampled := 0


func _init() -> void:
	name = "Trail"
	top_level = true
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	custom_aabb = AABB(Vector3.ONE * -5000, Vector3.ONE * 10000)
	for i in AT_ONCE:
		var s := Swing.new()
		s.times.resize(KEPT)
		s.lows.resize(KEPT)
		s.highs.resize(KEPT)
		_swings.append(s)
	var wide := ACROSS.size()
	var points := PackedVector3Array()
	points.resize(AT_ONCE * ROWS * wide)
	var colours := PackedColorArray()
	colours.resize(points.size())
	colours.fill(Color(COLOUR, 0.0))
	var order := PackedInt32Array()
	for i in AT_ONCE:
		for row in ROWS - 1:
			for k in wide - 1:
				var a := (i * ROWS + row) * wide + k
				order.append_array([a, a + 1, a + wide, a + 1, a + wide + 1, a + wide])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_COLOR] = colours
	arrays[Mesh.ARRAY_INDEX] = order
	var ribbon := ArrayMesh.new()
	ribbon.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_FLAG_USE_DYNAMIC_UPDATE)
	mesh = ribbon
	_points = points.to_byte_array()
	_paint.resize(points.size() * 4)
	for i in points.size():
		_paint.encode_u32(i * 4, Color(COLOUR, 0.0).to_abgr32())
	var steel := StandardMaterial3D.new()
	steel.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	steel.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	steel.cull_mode = BaseMaterial3D.CULL_DISABLED
	steel.vertex_color_use_as_albedo = true
	steel.render_priority = 2  # its box is the whole world, so by distance alone the ice and the snow under it would be laid over it
	material_override = steel
	visible = false


func _enter_tree() -> void:
	RenderingServer.frame_pre_draw.connect(_draw)


func _exit_tree() -> void:
	RenderingServer.frame_pre_draw.disconnect(_draw)


## `who` has begun a blow: from now on the ribbon looks after itself.
func follow(who: Avatar) -> void:
	if who.blow < 0 or who.blow == Weapon.BASH:
		return
	var tool := who.blade()
	if tool == null:
		return
	var s := _swings[_next]
	for old in _swings:
		if old.who == who:
			s = old  # the arm has only one blade; what it left behind is nearly gone by now
	if s == _swings[_next]:
		_next = (_next + 1) % AT_ONCE
	s.who = who
	s.blow = who.blows
	s.tool = tool
	s.from = who.blow_lands - BEFORE
	s.until = who.blow_lands + AFTER
	s.count = 0
	var edge := tool.find_child("Edge", true, false) as Node3D
	var guard := tool.find_child("Guard", true, false) as Node3D
	if edge == null:
		edge = tool.find_child("Bell", true, false) as Node3D
	var into := tool.global_transform.affine_inverse()
	s.high = into * edge.global_position if edge != null else Vector3(0, 0.45, 0)
	if guard != null:
		s.low = into * guard.global_position
	else:  # a head on a haft: as wide as the head is
		s.low = s.high - Vector3(0, 0.13, 0)
		s.high.y += 0.08
	visible = true


## One ribbon at `at` for a few pictures, so that it is not drawn for the first time in a fight (Warmup).
func sample(at: Vector3) -> void:
	for i in ROWS * ACROSS.size():
		var p := at + Vector3(0.02 * (i % 3), 0.002 * i, 0)
		_put(i, p, 0.02)
	_sampled = 8
	visible = true
	_send()


func _draw() -> void:
	if not visible:
		return
	if _sampled > 0:
		_sampled -= 1
		if _sampled > 0:
			return
		for i in ROWS * ACROSS.size():
			_put(i, Vector3.ZERO, 0.0)
		_send()
	var any := false
	var changed := false
	for i in AT_ONCE:
		var s := _swings[i]
		if s.who == null:
			continue
		if not is_instance_valid(s.who) or not is_instance_valid(s.tool) or s.who.blows != s.blow or s.who.blow < 0 or s.who.blow_time > s.until + LASTS:
			s.who = null
			s.tool = null
		if s.who == null:
			changed = _clear(i, s) or changed
			continue
		any = true
		var now := s.who.blow_time
		if now < s.from:
			changed = _clear(i, s) or changed
			continue
		if s.count == 0 or now > s.times[(s.count - 1) % KEPT]:
			var here := s.tool.global_transform
			var at := s.count % KEPT
			s.times[at] = now
			s.lows[at] = here * s.low
			s.highs[at] = here * s.high
			s.count += 1
		if s.count > 1 and s.who.visible:
			_lay(i, s, now)
			changed = true
	if changed:
		_send()
	visible = any


## The ribbon from where the blade is back to where it was LASTS ago, in even steps of time, so it bends the same however few pictures a second there are.
func _lay(i: int, s: Swing, now: float) -> void:
	s.shown = true
	var oldest := maxi(s.count - KEPT, 0)
	var head := minf(now, s.until)
	var tail := maxf(now - LASTS, s.times[oldest % KEPT])
	var k := s.count - 1
	for row in ROWS:
		var t := lerpf(head, minf(tail, head), float(row) / (ROWS - 1))
		while k > oldest + 1 and s.times[(k - 1) % KEPT] > t:
			k -= 1
		var a := (k - 1) % KEPT
		var b := k % KEPT
		var before := maxi(k - 2, oldest) % KEPT
		var after := mini(k + 1, s.count - 1) % KEPT
		var u := clampf((t - s.times[a]) / maxf(s.times[b] - s.times[a], 0.0001), 0.0, 1.0)
		var low := s.lows[a].cubic_interpolate(s.lows[b], s.lows[before], s.lows[after], u)
		var high := s.highs[a].cubic_interpolate(s.highs[b], s.highs[before], s.highs[after], u)
		var left := clampf(1.0 - (now - t) / LASTS, 0.0, 1.0)  # of its time
		var dense := DENSE * left * left * smoothstep(s.from, s.from + 0.03, t) * (1.0 - smoothstep(s.until - 0.03, s.until, t))
		low = low.lerp(high, 0.75 * (1.0 - left))
		for c in ACROSS.size():
			_put((i * ROWS + row) * ACROSS.size() + c, low.lerp(high, ACROSS[c]), dense * VEIL[c])


func _clear(i: int, s: Swing) -> bool:
	if not s.shown:
		return false
	s.shown = false
	for v in ROWS * ACROSS.size():
		_put(i * ROWS * ACROSS.size() + v, Vector3.ZERO, 0.0)
	return true


func _put(v: int, at: Vector3, dense: float) -> void:
	_points.encode_float(v * 12, at.x)
	_points.encode_float(v * 12 + 4, at.y)
	_points.encode_float(v * 12 + 8, at.z)
	_paint.encode_u8(v * 4 + 3, int(dense * 255.0))


func _send() -> void:
	RenderingServer.mesh_surface_update_vertex_region(mesh.get_rid(), 0, 0, _points)
	RenderingServer.mesh_surface_update_attribute_region(mesh.get_rid(), 0, 0, _paint)
