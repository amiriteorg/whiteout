class_name Company
extends RefCounted
## What people say to each other through the host: the lobby, written lines, marks on the world, waypoints, and each one's own language.
## Nothing said here is stored or logged. A private line goes to the two concerned and nobody else.

const LINE := 160  # characters
const BURST := 5.0  # lines somebody may send at once; one more every 1.5 s
const REFILL := 1.0 / (1.5 * Config.TICK_RATE)
const MARK_EVERY := 30  # ticks
const MARK_REACH := 400.0
const KINDS := ["danger", "look", "gather"]
const LANGUAGES := ["en", "da"]

var room: Room
var lobby := false
var cards: Array[Dictionary] = []
var _paths := {}  # story id -> server path. A client can only name a card.
var _card_words := {}
var words := {}  # language -> {English line: the same in that language}. Authored beside the case and read only by the host.


func _init(in_room: Room) -> void:
	room = in_room


## Read both jackets once. Only the current book supplies the words inside it.
func learn(case_path: String) -> void:
	if cards.is_empty() and case_path.get_file().get_basename() in CaseEngine.STORIES:
		for id: String in CaseEngine.STORIES:
			var path := case_path.get_base_dir().path_join(id + ".json")
			if not FileAccess.file_exists(path):
				continue
			var story := CaseEngine.from_file(path)
			if story == null or story.data.id != id or not story.data.has("card"):
				continue
			_paths[id] = path
			var card := {"id": id, "title": story.data.title, "text": story.data.card.text}
			cards.append(card)
			for lang: String in LANGUAGES:
				var translated := _translation(path, lang)
				for line: String in [card.title, card.text]:
					if translated.has(line):
						_card_words.get_or_add(lang, {})[line] = translated[line]
	words.clear()
	for lang: String in LANGUAGES:
		var translated := _translation(case_path, lang)
		translated.merge(_card_words.get(lang, {}))
		if not translated.is_empty():
			words[lang] = translated


func _translation(path: String, lang: String) -> Dictionary:
	var file := path.get_basename() + "." + lang + ".json"
	var read: Variant = JSON.parse_string(FileAccess.get_file_as_string(file)) if FileAccess.file_exists(file) else null
	return read if read is Dictionary else {}


func stories() -> Dictionary:
	return {"selected": room.case.data.id, "cards": cards}


func _choose(seat: Room.Seat, id: String) -> String:
	if not lobby:
		return "too_early"
	if seat != lead():
		return "not_yours"
	if not _paths.has(id):
		return "unknown"
	if id == room.case.data.id:
		return ""
	if not room.open_story(_paths[id]):
		return "unknown"
	room.deal_secrets()
	room.guide.reset()
	room.case.party_changed(room.player_count())
	for s in _here():
		s.ready = false
		s.personal = room.case.data.personal[room.rng.randi() % room.case.data.personal.size()]
		room.baseline(s)
	tell_lobby()
	return ""


func replay() -> void:
	lobby = true
	for s in _here():
		s.ready = false
	for id: String in _paths:
		if id != room.case.data.id:
			room.case_path = _paths[id]
			break


## The same message with every authored line in it said in `lang`.
func said_in(lang: String, v: Variant) -> Variant:
	if not words.has(lang):
		return v
	if v is String:
		return words[lang].get(v, v)
	if v is Array:
		return v.map(func(x: Variant) -> Variant: return said_in(lang, x))
	if v is Dictionary:
		var out := {}
		for k: Variant in v:
			out[k] = said_in(lang, v[k])
		return out
	return v


func act(seat: Room.Seat, action: String, arg: String) -> String:
	match action:
		"story":
			return _choose(seat, arg)
		"lang":
			if not arg in LANGUAGES:
				return "unknown"
			if seat.lang != arg:
				seat.lang = arg
				room.baseline(seat)  # what they already know, again, in words they read
			return ""
		"mark":
			return _mark(seat, arg)
		"way":
			return _waypoint(seat, arg)
		"ready":
			seat.ready = arg == "1"
			tell_lobby()
			return ""
		"look":
			return _dress(seat, arg)
		"begin":
			if not lobby:
				return ""
			if seat != lead():
				return "not_yours"
			for s in _here():
				if s != seat and not s.ready:
					return "not_ready"
			lobby = false
			room.begin()
			tell_lobby()
			return ""
	return "unknown"


## The one who opens the door: whoever has been here longest in the first seat.
func lead() -> Room.Seat:
	var here := _here()
	return here[0] if not here.is_empty() else null


func _here() -> Array[Room.Seat]:
	var out: Array[Room.Seat] = []
	for s in room.seats:
		if s != null and s.connected:
			out.append(s)
	return out


## Who is here, whom they play and whether they are ready. Nothing else: no role, no secret, ever goes in this message.
func tell_lobby() -> void:
	room._broadcast_as("lobby", state())


func state() -> Dictionary:
	var first := lead()
	return {"open": lobby, "lead": first.id if first != null else -1, "seats": room.seats.size(),
		"people": _here().map(func(s: Room.Seat) -> Array: return [s.id, s.name, s.look, int(s.ready)])}


func _dress(seat: Room.Seat, arg: String) -> String:
	if not lobby:
		return "too_early"
	if not arg.is_valid_int() or arg.to_int() < 0 or arg.to_int() >= Kit.PEOPLE.size():
		return "unknown"
	for s in room.seats:
		if s != null and s != seat and s.look == arg.to_int():
			return "taken"
	seat.look = arg.to_int()
	if not seat.named:
		seat.name = Kit.PEOPLE[seat.look].name
	room.redress(seat)
	tell_lobby()
	return ""


## One written line. `to` -1 is everybody. Returns the code for the sender.
func say(seat: Room.Seat, to: int, text: String) -> String:
	var line := clean(text)
	if line == "":
		return "bad_msg"
	if seat.lines < 1.0:
		return "slower"
	seat.lines -= 1.0
	var fields := {"from": seat.id, "to": to, "text": line}
	if to < 0:
		for s in _here():
			room.send.emit(s, Protocol.encode("said", fields))
		return ""
	if to >= room.seats.size() or to == seat.id or room.seats[to] == null or not room.seats[to].connected:
		return "unknown"
	for s in [room.seats[to], seat]:
		room.send.emit(s, Protocol.encode("said", fields))
	return ""


static func clean(text: String) -> String:
	var out := ""
	for ch in text.strip_edges().left(LINE):
		var code := ch.unicode_at(0)
		if code >= 32 and code != 127 and not (code >= 0x200B and code <= 0x202E) and not (code >= 0x2060 and code <= 0x206F):
			out += ch
	return out


func step() -> void:
	for s in room.seats:
		if s != null:
			s.lines = minf(s.lines + REFILL, BURST)


## Points at what is under the crosshair, as the host sees it: the client only says that it is pointing.
func _mark(seat: Room.Seat, kind: String) -> String:
	if not kind in KINDS:
		return "unknown"
	if room.tick < seat.marked_at + MARK_EVERY:
		return "cooldown"
	seat.marked_at = room.tick
	room.first.sound(seat.motor.pos, 26.0)  # a shout: the one way to be loud without doing anything
	var from := seat.motor.pos + Vector3.UP * Aim.pivot_height(seat.motor.mount)
	var dir := Aim.direction(seat.yaw, seat.pitch)
	var hit := room.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + dir * MARK_REACH, Config.LAYER_WORLD | Config.LAYER_NPCS))
	var at := seat.motor.pos
	if (kind != "gather" or not hit.is_empty()) and not (kind == "gather" and room.lost.on):
		at = hit.position if not hit.is_empty() else from + dir * 60.0
	room.events.append(["mark", seat.id, kind, Room._r(at.x), Room._r(at.y), Room._r(at.z)])
	return ""


func _waypoint(seat: Room.Seat, arg: String) -> String:
	if arg == "":
		seat.way = Vector3.INF
		room.events.append(["way", seat.id])
		return ""
	var p := arg.split(",")
	if p.size() != 2 or not p[0].is_valid_float() or not p[1].is_valid_float():
		return "range"
	var at := Vector3(p[0].to_float(), 0, p[1].to_float())
	if not at.is_finite() or absf(at.x) > PlayerMotor.reach or absf(at.z) > PlayerMotor.reach:
		return "range"
	var ground := room._ground(at + Vector3.UP * 400.0, 900.0)
	at.y = ground.y if ground != Vector3.INF else 0.0
	seat.way = at
	room.events.append(["way", seat.id, Room._r(at.x), Room._r(at.y), Room._r(at.z)])
	return ""


func ways() -> Array:
	var out := []
	for s in room.seats:
		if s != null and s.way != Vector3.INF:
			out.append([s.id, Room._r(s.way.x), Room._r(s.way.y), Room._r(s.way.z)])
	return out
