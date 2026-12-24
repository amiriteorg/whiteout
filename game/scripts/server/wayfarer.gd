class_name Wayfarer
## Orm, who walks ahead. He stands somewhere on the way to what comes next, his lamp lit, and is gone when nobody is looking.
## Every word he says is written in the case. He helps in three steps, as often as he is asked, and never says who did it.

const SIGHT := 90.0
const SEEN_FROM := 260.0  # his lamp is told about this far away
const LEAVES := 16.0  # everybody has to be this far off before he goes
const RESTS := 75 * Config.TICK_RATE
const STUCK := 3 * 60 * Config.TICK_RATE
const KEY := "npc_orm"

var room: Room
var here := false
var pos := Vector3.ZERO
var yaw := 0.0
var _stage := ""
var _arrives := 0
var _spoken := false  # since he last turned up
var _progress := -1
var _nudge_at := 0


func _init(r: Room) -> void:
	room = r


func reset() -> void:
	here = false
	_stage = ""
	_arrives = room.tick + 2 * Config.TICK_RATE
	_spoken = false
	for seat in room.seats:
		if seat != null:
			seat.orm.clear()
	_progress = -1
	_nudge_at = 0


func _script() -> Dictionary:
	return room.case.data.get("guide", {}) if room.case != null else {}


## Ten times a second.
func step() -> void:
	var guide := _script()
	if guide.is_empty():
		return
	var stage := room.case.stage_id()
	if stage != _stage:
		# He may still be standing at the old place; he goes as soon as nobody would see it.
		_stage = stage
		_arrives = room.tick + 3 * Config.TICK_RATE
		_spoken = true
		_progress = -1
		_nudge_at = room.tick + STUCK
	if not room.ended and guide.stages.get(stage, {}).has("nudge"):
		_nudge(guide)
	if here:
		var near := _nearest()
		if near.x < INF and near.x < 24.0:
			yaw = rotate_toward(yaw, near.y, 0.22)
		var wrong: bool = not guide.stages.has(stage) or pos.distance_to(_post(guide.stages[stage])) > 3.0
		if _spoken and not _watched(pos) and (near.x > LEAVES or wrong and near.x > 7.0):
			here = false
			_arrives = maxi(_arrives, room.tick + (3 * Config.TICK_RATE if wrong else RESTS))
		return
	if room.tick < _arrives or not guide.stages.has(stage):
		return
	var at := _post(guide.stages[stage])
	if at == Vector3.INF or _watched(at) or _nearest_to(at) < 9.0:
		return
	pos = at
	yaw = deg_to_rad(float(guide.stages[stage].at[2]))
	here = true
	_spoken = false


## Once per stretch without progress. A new find or vote starts a fresh three minutes.
## Only the person holding back a needed paper hears the reminder to share.
func _nudge(guide: Dictionary) -> void:
	var c := room.case
	var progress := c._proposals
	for token: String in c.tokens:
		if not token.begins_with("asked:"):
			progress += 1
	for id: String in c.facts:
		if c.data.facts[id].category not in ["memory", "keepsake", "orm"]:
			progress += 1 + int(c.facts[id].shared)
	if progress != _progress:
		_progress = progress
		_nudge_at = room.tick + STUCK
	if _nudge_at == 0 or room.tick < _nudge_at:
		return
	_nudge_at = 0
	for s in room.seats:
		if s == null or not s.connected:
			continue
		var line: String = guide.stages[_stage].nudge.text
		for requirement: String in c.data.stages[c.stage].done.get("all", []):
			if requirement.begins_with("team:"):
				var group := requirement.trim_prefix("team:")
				if c._has_group(group, s.id) and not c._has_group(group, -1):
					line = guide.share.text
		room.tell(s, "hint", {"name": guide.name.title, "text": line})


## Level ground near the place that was written down, with nothing standing on it.
var _posts := {}

func _post(s: Dictionary) -> Vector3:
	var key := str(s.at)
	if _posts.has(key):
		return _posts[key]
	_posts[key] = room.level_ground(s.at[0], s.at[1], 1.7)
	return _posts[key]


## How far away the nearest person is, and which way they stand from him.
func _nearest() -> Vector2:
	var best := Vector2(INF, 0)
	for s in room.seats:
		if s != null and s.connected and not s.below:
			var to: Vector3 = s.motor.pos - pos
			if to.length() < best.x:
				best = Vector2(to.length(), atan2(to.x, to.z))
	return best


func _nearest_to(at: Vector3) -> float:
	var best := INF
	for s in room.seats:
		if s != null and s.connected:
			best = minf(best, s.motor.pos.distance_to(at))
	return best


func _watched(at: Vector3) -> bool:
	var chest := at + Vector3.UP * 1.3
	for s in room.seats:
		if s == null or not s.connected or s.below:
			continue
		var head := s.motor.pos + Vector3.UP * Config.PIVOT_HEIGHT
		var to := chest - head
		if to.length() > SIGHT or Vector2(to.x, to.z).angle_to(Vector2(-sin(s.yaw), -cos(s.yaw))) > 0.95 or Vector2(to.x, to.z).angle_to(Vector2(-sin(s.yaw), -cos(s.yaw))) < -0.95:
			continue
		if room.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(head, chest, Config.LAYER_WORLD)).is_empty():
			return true
	return false


func row(seat: Room.Seat) -> Array:
	if not here or seat.below or pos.distance_to(seat.motor.pos) > SEEN_FROM:
		return []
	return [KEY, snappedf(pos.x, 0.01), snappedf(pos.y, 0.01), snappedf(pos.z, 0.01), snappedf(yaw, 0.01), Resident.Act.WATCH]


func act(seat: Room.Seat, action: String, arg: String) -> String:
	if not here:
		return "range"
	if seat.motor.mount != 0:
		return "mounted"
	if not WorldBuilder.can_reach(room.get_world_3d().direct_space_state, seat.motor.pos, pos, Room.INTERACT_RANGE):
		return "range"
	var guide := _script()
	var stage := room.case.stage_id()
	var words: Dictionary = guide.stages.get(stage, {})
	_spoken = true
	match action:
		"talk":
			var first: bool = not words.is_empty() and not seat.orm.has(stage)
			if first:
				seat.orm[stage] = 0
			_say(seat, words.text if first else guide.again.text)
			return ""
		"ask":
			if arg == "help" and not words.is_empty():
				var level := mini(seat.orm.get(stage, 0), words.help.size() - 1)
				seat.orm[stage] = level + 1
				_say(seat, words.help[level].text)
				return ""
			for t: Dictionary in guide.tales:
				if t.id == arg and _known(t):
					seat.orm["tale:" + t.id] = true
					_say(seat, t.text)
					return ""
	return "unknown"


func _known(tale: Dictionary) -> bool:
	for r: String in tale.requires:
		if r.begins_with("opened:"):
			if not room.opened.has(r.trim_prefix("opened:")):
				return false
		elif r.begins_with("stage:"):
			if room.case.stage_id() != r.trim_prefix("stage:"):
				return false
		elif not room.case._met([r], -1):
			return false
	for r: String in tale.get("until", []):
		if room.case._met([r], -1):
			return false
	return true


func _say(seat: Room.Seat, text: String) -> void:
	var guide := _script()
	var topics := []
	var stage := room.case.stage_id()
	if guide.stages.has(stage):
		var level := mini(seat.orm.get(stage, 0), guide.asks.size() - 1)
		topics.append(["help", guide.asks[level].label, false])
	for t: Dictionary in guide.tales:  # what he has told already isn't offered again
		if topics.size() < CaseEngine.CHOICES and _known(t) and not seat.orm.has("tale:" + t.id):
			topics.append([t.id, t.label, false])
	room.tell(seat, "dlg", {"npc": "orm", "name": guide.name.title, "text": text, "topics": topics})
