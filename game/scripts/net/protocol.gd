class_name Protocol
## Wire format v1: docs/contracts/protocol-v1.md. Everything from the network passes through `parse_client` first.

const MAX_CLIENT_FRAME := 2048
const MAX_COMMANDS := 8
const LEFT := 4010  # close code of somebody who chose to leave; any other close holds their seat


static func encode(type: String, fields: Dictionary = {}) -> String:
	var out := {"v": Config.PROTOCOL, "t": type}
	out.merge(fields)
	return JSON.stringify(out, "", false)


## Returns the frame with typed, bounded fields, or {} when anything about it is wrong.
static func parse_client(text: String) -> Dictionary:
	if text.length() > MAX_CLIENT_FRAME:
		return {}
	var json := JSON.new()
	if json.parse(text) != OK or not json.data is Dictionary:
		return {}
	var d: Dictionary = json.data
	if not _num(d.get("v"), 1, 1000000) or not d.get("t") is String:
		return {}
	if int(d.v) != Config.PROTOCOL:
		return {"t": "version"}
	match d.t:
		"join":
			return _join(d)
		"in":
			return _input(d)
		"act":
			if _num(d.get("req"), 0, 1e9) and _text(d.get("target"), 1, 32) and _text(d.get("action"), 1, 16):
				var arg: Variant = d.get("arg", "")
				if _text(arg, 0, 200):
					return {"t": "act", "req": int(d.req), "target": d.target, "action": d.action, "arg": arg}
		"say":
			if _num(d.get("to"), -1, Config.MAX_PLAYERS - 1) and _text(d.get("text"), 1, 200):
				return {"t": "say", "to": int(d.to), "text": d.text}
		"ping":
			if _num(d.get("n"), 0, 1e15):
				return {"t": "ping", "n": d.n}
		"perf":
			return _perf(d)
	return {}


static func parse_server(text: String) -> Dictionary:
	var json := JSON.new()
	if json.parse(text) != OK or not json.data is Dictionary:
		return {}
	var d: Dictionary = json.data
	return d if d.get("v") == Config.PROTOCOL and d.get("t") is String else {}


static func _join(d: Dictionary) -> Dictionary:
	if not _text(d.get("room"), 1, 12) or not _text(d.get("name"), 0, 64) or not _text(d.get("build"), 1, 32):
		return {}
	var token: Variant = d.get("token", "")
	if not token is String or token.length() > 64:
		return {}
	var look: Variant = d.get("look", 0)
	if not _num(look, 0, Kit.PEOPLE.size() - 1):
		return {}
	var lang: Variant = d.get("lang", "en")
	if not lang in ["en", "da"]:
		lang = "en"
	return {"t": "join", "lang": lang, "room": d.room.to_upper(), "name": clean_name(d.name) if d.name.strip_edges() != "" else "", "build": d.build, "token": token, "look": int(look)}


static func _input(d: Dictionary) -> Dictionary:
	var cmds: Variant = d.get("c")
	if not cmds is Array or cmds.is_empty() or cmds.size() > MAX_COMMANDS or not _num(d.get("rt"), 0, 1e12):
		return {}
	var out: Array[Array] = []
	for c: Variant in cmds:
		if not c is Array or c.size() != 6:
			return {}
		if not (_num(c[0], 1, 1e9) and _num(c[1], -1.001, 1.001) and _num(c[2], -1.001, 1.001)
				and _num(c[3], -1000, 1000) and _num(c[4], -2, 2) and _num(c[5], 0, Config.B_MASK)):
			return {}
		out.append([int(c[0]), Vector2(c[1], c[2]).limit_length(), wrapf(c[3], -PI, PI),
			clampf(c[4], Config.PITCH_MIN, Config.PITCH_MAX), int(c[5])])
	return {"t": "in", "c": out, "rt": float(d.rt)}


static func _perf(d: Dictionary) -> Dictionary:
	var out := {"t": "perf"}
	for key: Variant in d:
		if key == "v" or key == "t":
			continue
		if out.size() > 28 or not _text(key, 1, 16):
			return {}
		if _num(d[key], -1e12, 1e12) or _text(d[key], 0, 256):
			out[key] = d[key]
		else:
			return {}
	return out


static func clean_name(raw: String) -> String:
	var out := ""
	for ch in raw.strip_edges():
		var code := ch.unicode_at(0)
		if code >= 32 and code != 127 and not (code >= 0x200B and code <= 0x202E) and not (code >= 0x2060 and code <= 0x206F):
			out += ch
		if out.length() == 14:
			break
	return out if out != "" else "Ranger"


static func _num(v: Variant, lo: float, hi: float) -> bool:
	return (v is float or v is int) and is_finite(v) and v >= lo and v <= hi


static func _text(v: Variant, lo: int, hi: int) -> bool:
	return v is String and v.length() >= lo and v.length() <= hi
