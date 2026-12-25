class_name CaseEngine
extends RefCounted
## Runs one authored case. Pure rules: no nodes, no sockets, no clock beyond `tick_hold`. It is the only code that ever
## reads the truth; what players may know leaves through `private` and `public`.

signal private(player: int, type: String, fields: Dictionary)
signal public(type: String, fields: Dictionary)
signal forced(spot: String)

const STORIES := ["silent_relay", "borrowed_light"]
const HOLD_SECONDS := 70.0
const CHOICES := 3  # questions offered at a time
const ONE_HAND := 40.0  # seconds the dials take to turn for somebody who has set both, though there are others to help
const PATIENCE := 120.0  # seconds without a find before somebody who waits is sent to help
const BALLOT_SECONDS := 90.0
const PLACES := {"solved": "board", "winch": "lift", "gate_open": "lift", "escaped": "extract"}  # where a goal is reached that is no clue

var data: Dictionary
var stage := 0
var tokens := {}  # team-wide state
var facts := {}  # fact id -> {"holders": {player: true}, "shared": bool, "finder": player}
var consoles := {"channel": 1, "bearing": 1}
var waiting_cue := ""
var wrong := 0
var accused: Array[String] = []
var ballot_left := 0.0
var proposal := {}
var _proposals := 0  # the same accusation put again is a new question
var hold_left := 0.0
var outcome := ""
var party_size := 1
var here: Array = []  # seat ids of those who are there, in order
var _errand := {}  # seat id -> the stop they were sent to
var _waited := 0.0  # seconds since anything was found
var _waited_at := []
var dials_left := ONE_HAND
var _set_by := {"channel": -1, "bearing": -1}  # who turned which dial last
var traces := {}  # floor positions of extra props, never their contents
var last_return := {}  # the last traveller brought back this night
var pinned := {}  # shared comparisons on the lodge board


static func from_file(path: String) -> CaseEngine:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not parsed is Dictionary or not parsed.has("facts"):
		return null
	var engine := CaseEngine.new()
	engine.data = parsed
	return engine


## The map follows the papers this reader can actually see. Skip the detour
## if the lock is already open and all that remains is to share the result.
func marker(player: int) -> String:
	var s: Dictionary = data.stages[stage]
	var needs: Array = s.done.get("all", [])
	if player >= 0 and data.has("sharing") and not needs.is_empty() and needs.all(func(need: String) -> bool:
		return need.begins_with("team:") and _has_group(need.trim_prefix("team:"), player)):
		return ""
	if _half(player):
		return ""
	return _stop(player).get("marker", s.marker)


## The errand this reader is on before the goal itself. A party divides them: nobody is sent for what somebody else is
## fetching or has found, as long as there is something else to look for.
func _stop(player: int) -> Dictionary:
	var missing := _errands().filter(func(stop: Dictionary) -> bool: return not _has(stop, player))
	if missing.is_empty():
		return {}
	if not player in here:
		var unfound := _unfound(missing)
		return missing[0] if unfound.is_empty() else unfound[0]
	_divide()
	return _errand.get(player, missing[0])


## What has to be fetched for this goal. A piece that opens something is of no use once that is open.
func _errands() -> Array:
	return data.stages[stage].get("via", []).filter(func(stop: Dictionary) -> bool: return not facts.has(stop.get("opens", "")))


## From three up somebody can go ahead to where the pieces are wanted, so that not all of them race for the same one.
## Two stay together.
func _ahead() -> Dictionary:
	var stop: Dictionary = data.stages[stage].get("ahead", {})
	if here.size() < 3:
		return {}
	return stop.get("then", {}) if facts.has(stop.get("fact", "")) else stop


## Everybody keeps the errand they are on until it is done, whatever the others find meanwhile. Whoever has found least
## chooses first. Two on one errand is a race that the same one wins every time, so each has their own and the rest go ahead.
func _divide() -> void:
	var left := _unfound(_errands())
	var ahead := _ahead()
	var open := left if ahead.is_empty() else left + [ahead]
	for id: int in _errand.keys():
		if id in here and not ahead.is_empty() and _errand[id].get("then", {}) == ahead:
			_errand[id] = ahead
		elif not id in here or not _errand[id] in open:
			_errand.erase(id)
	if left.is_empty():
		for id: int in here:
			if ahead.has("bring") and not _errand.has(id):
				_errand[id] = ahead  # it is found, and on its way: nobody goes back for it
		return
	for id: int in _least_first():
		if _errand.has(id):
			continue
		var taken := _errand.values()
		var best := _least_taken(left)
		if best in taken and not ahead.is_empty() and taken.count(ahead) < ahead.get("most", here.size()):
			best = ahead
		_errand[id] = best


func _least_taken(stops: Array) -> Dictionary:
	var taken := _errand.values()
	var best: Dictionary = stops[0]
	for stop: Dictionary in stops:
		if taken.count(stop) < taken.count(best):
			best = stop
	return best


## Those who are there, whoever has found least before the others.
func _least_first() -> Array:
	var found := func(id: int) -> int: return facts.values().filter(func(f: Dictionary) -> bool: return f.finder == id).size()
	var order := here.duplicate()
	order.sort_custom(func(a: int, b: int) -> bool: return [found.call(a), here.find(a)] < [found.call(b), here.find(b)])
	return order


## Somebody may have wandered off with the only errand that is left. Those who wait for them are sent to help, one at a time.
func tick_errands(delta: float) -> void:
	var now := [stage, facts.size()]
	_waited = _waited + delta if now == _waited_at else 0.0
	_waited_at = now
	if _waited < PATIENCE:
		return
	_waited = 0.0
	var ahead := _ahead()
	var left := _unfound(_errands())
	if ahead.is_empty() or left.is_empty():
		return
	for id: int in _least_first():
		if _errand.get(id, {}) == ahead:
			var before := _ways(id)
			_errand[id] = _least_taken(left)
			_redirect(before)
			return


func _unfound(stops: Array) -> Array:
	return stops.filter(func(stop: Dictionary) -> bool:
		var gives: Array = data.facts[stop.fact].get("gives", [])
		return not facts.keys().any(func(id: String) -> bool: return _same(id, stop)) and (gives.is_empty() or not tokens.has_all(gives)))


## Everything is found, but in different pockets: this one holds a part, and lacks another's. Once somebody has what it all
## leads to, the parts no longer matter.
func _half(player: int) -> bool:
	if player < 0 or here.size() < 2 or not data.has("sharing"):
		return false
	var via := _errands()
	var part := func(id: String) -> bool: return via.any(func(stop: Dictionary) -> bool: return _same(id, stop))
	if not _unfound(via).is_empty() or via.all(func(stop: Dictionary) -> bool: return _has(stop, player)):
		return false
	if facts.keys().any(func(id: String) -> bool: return not part.call(id) and "team:" + data.facts[id].get("group", "") in data.stages[stage].done.get("all", [])):
		return false
	return facts.keys().any(func(id: String) -> bool: return part.call(id) and not facts[id].shared and _knows(id, player))


## Some evidence lies in two places; one of them is enough.
func _same(id: String, stop: Dictionary) -> bool:
	return id == stop.fact or data.facts[id].get("duplicate_of", "") == stop.fact


func _has(stop: Dictionary, player: int) -> bool:
	return facts.keys().any(func(id: String) -> bool: return _same(id, stop) and _knows(id, player))


func _turn(player: int) -> int:
	return maxi(here.find(player), 0)


## Who is there to share the work. Whoever has left or put the phone down does nobody's errand.
func regroup(ids: Array) -> void:
	if ids == here:
		return
	var way := func() -> Array: return ids.map(_way)
	var before: Array = way.call()
	var company := here.size() > 1 != (ids.size() > 1)  # somebody alone is told so in other words
	here = ids
	if company or before != way.call():
		public.emit("obj", objective())


## The place to look, for the mark on it: whatever this reader still lacks for the goal. Ids only, and only of what can be found now anyway.
func sought(player: int) -> String:
	if marker(player) == "":
		return ""
	var s: Dictionary = data.stages[stage]
	var open := open_spots()
	var stop := _stop(player)
	if stop.has("spot"):
		return stop.spot if stop.spot in open else ""
	if stop.has("fact"):
		return _told_by(stop.fact) if data.facts[stop.fact].spot == "" else data.facts[stop.fact].spot if data.facts[stop.fact].spot in open else ""
	for need: String in s.done.get("any", []) + s.done.get("all", []):
		var what := need.get_slice(":", 1)
		if need.begins_with("seen:") and what in open:
			return what
		if need == "relay_on" and not tokens.has(need) and marker(player) == "relay":
			return _dial(player)
		if PLACES.has(need):
			return PLACES[need]
		if tokens.has(need) or need.begins_with("team:") and _has_group(what, player):
			continue
		for id: String in data.facts:
			var f: Dictionary = data.facts[id]
			if f.spot in open and not _knows(id, player) and (need in f.get("gives", []) or need.begins_with("team:") and f.get("group", "") == what):
				return f.spot
	return ""


## Whom to ask, for what is nowhere to be found.
func _told_by(id: String) -> String:
	for who: String in data.npcs:
		if data.npcs[who].topics.any(func(t: Dictionary) -> bool: return t.get("gives", "") == id):
			return "npc_" + who
	return ""


## A dial each. Who has turned one stays at it; somebody alone goes to the other. It never says whether one stands right.
func _dial(player: int) -> String:
	var dials := ["console_a", "console_b"]
	var untouched := dials.filter(func(which: String) -> bool: return _set_by[data.puzzle[which]] < 0)
	if here.size() > 1:
		for which: String in dials:
			if player >= 0 and _set_by[data.puzzle[which]] == player:
				return which
	if not untouched.is_empty():
		return untouched[_turn(player) % untouched.size()]
	return dials[_turn(player) % 2]


func _knows(id: String, player: int) -> bool:
	return facts.has(id) and (facts[id].shared or facts[id].holders.has(player))


## One thing at a time: the one the mark is on.
func _told(player: int) -> String:
	var s: Dictionary = data.stages[stage]
	if marker(player) == "":
		return data.sharing.text
	var stop := _stop(player)
	if stop.is_empty() and _awaited(player):
		return s.ahead.bring
	return stop.get("text", s.get("alone", s.objective) if here.size() == 1 else s.objective)


## Somebody has gone ahead and stands there without what this one has in their rucksack.
func _awaited(player: int) -> bool:
	var ahead := _ahead()
	return ahead.has("bring") and here.any(func(id: int) -> bool: return id != player and _stop(id) == ahead) \
		and _errands().any(func(stop: Dictionary) -> bool: return facts.keys().any(func(id: String) -> bool:
			return _same(id, stop) and not facts[id].shared and _knows(id, player)))


## Where a player is sent, and in which words.
func _way(player: int) -> Array:
	return [marker(player), sought(player), _told(player)]


## Not everybody is told the same.
func differs(player: int, fields: Dictionary) -> bool:
	return _way(player) != [fields.marker, fields.sought, fields.text]


func objective(player := -1) -> Dictionary:
	var s: Dictionary = data.stages[stage]
	var parts := _unfound(_errands()).size()
	return {"stage": s.id, "text": _told(player), "marker": marker(player), "sought": sought(player),
		"split": here.size() > 1 and parts > 0 and parts + int(not _ahead().is_empty()) > 1,
		"weather": s.weather, "hold": snappedf(hold_left, 0.1),
		"consoles": consoles.duplicate(), "relay": tokens.has("relay_on"), "outcome": outcome,
		"open": open_spots(), "traces": traces, "body": data.scenes.has("body")}


## Everything one player is entitled to know, for a first join or a reconnect.
func baseline(player: int) -> void:
	public_to(player, "obj", objective(player))
	for id: String in facts:
		if facts[id].shared or facts[id].holders.has(player):
			_send_fact(player, id)
	private.emit(player, "conflicts", {"pairs": _comparisons()})
	if not proposal.is_empty():
		private.emit(player, "vote", _public_proposal())


func public_to(player: int, type: String, fields: Dictionary) -> void:
	private.emit(player, type, fields)


## Which spots can still be examined; used for prompts and Snowsight. Ids only.
func open_spots() -> Array[String]:
	var out: Array[String] = []
	for scene: String in data.scenes:
		if not tokens.has("seen:" + scene):
			out.append(scene)
	for id: String in data.facts:
		var f: Dictionary = data.facts[id]
		if f.spot != "" and _met(f.get("requires", []), -1) and not (facts.has(id) and facts[id].shared):
			out.append(f.spot)
	return out


func examine(player: int, spot: String, answer := "", opens := -1) -> String:
	if data.scenes.has(spot):
		var scene: Dictionary = data.scenes[spot]
		private.emit(player, "read", {"title": scene.title, "text": scene.text})
		for token: String in scene.sets:
			_mark(token)
		public.emit("obj", objective())
		return ""
	for id: String in data.facts:
		var f: Dictionary = data.facts[id]
		if spot != "" and f.spot == spot:
			if not _met(f.get("requires", []), player):
				return "locked" if "relay_on" in f.requires and not tokens.has("relay_on") else "too_early"
			if not facts.has(id) and data.get("locks", {}).has(id):
				if not _unlock(player, spot, data.locks[id], answer, opens):
					return ""
			_grant(player, id)
			return ""
	return "unknown"


## A party can read numbers to each other without first publishing the evidence.
## The first successful attempt opens it for everybody. The contents still have to be examined or shared.
func _unlock(player: int, spot: String, lock: Dictionary, answer: String, opens: int) -> bool:
	var skilled := opens == int(lock.opens)
	if answer == "force":
		forced.emit(spot)
		return true
	if answer == "talent" and skilled:
		return true
	var reply := ""
	if answer != "":
		reply = "wrong"
		for alternatives: Array in lock.needs:
			if not alternatives.any(func(id: String) -> bool: return facts.has(id)):
				reply = "missing"
				break
		if reply != "missing" and answer == lock.answer:
			return true
	private.emit(player, "lock", {"spot": spot, "title": lock.title, "text": lock.text, "digits": lock.answer.length(),
		"clock": lock.get("clock", false), "talent": lock.talent.label if skilled else "", "reply": reply})
	return false


## In a party the two dials want two people. Somebody who set both alone waits, so that no one who has gone can hold up the night.
func console(which: String, value: int, by := -1) -> String:
	var dial: String = data.puzzle.get(which, "")
	if dial == "":
		return "unknown"
	if tokens.has("relay_on"):
		return "done"
	if value < 1 or value > int(data.puzzle.max):
		return "range"
	consoles[dial] = value
	_set_by[dial] = by
	dials_left = ONE_HAND
	_try_relay()
	public.emit("obj", objective())
	return ""


## The dials may already have stood right before the party found what the story asks for first.
func _try_relay() -> void:
	if not tokens.has("relay_on") and _dials_right() and (party_size < 2 or _set_by.channel != _set_by.bearing or _set_by.channel < 0 or dials_left <= 0.0):
		_mark("relay_on")


func _dials_right() -> bool:
	return consoles.channel == int(data.puzzle.channel) and consoles.bearing == int(data.puzzle.bearing) and _met(data.puzzle.get("requires", ["seen:body"]), -1)


## Both stand right, and a second person is all that is missing.
func waits_for_hands() -> bool:
	return not tokens.has("relay_on") and _dials_right()


func tick_dials(delta: float) -> void:
	if dials_left > 0.0 and not tokens.has("relay_on") and _dials_right():
		dials_left -= delta
		if dials_left <= 0.0 or party_size < 2:
			_try_relay()


func talk(player: int, npc: String, first_up := false) -> String:
	if not data.npcs.has(npc):
		return "unknown"
	for g: Dictionary in data.npcs[npc].greeting:
		if (first_up or not g.get("first_up", false)) and _met(g.requires, player):
			_dialogue(player, npc, g.text)
			return ""
	return "unknown"


func _can_ask(t: Dictionary, player: int) -> bool:
	return not tokens.has(t.get("until", "")) and _met(t.requires, player)


func ask(player: int, npc: String, topic: String) -> String:
	if not data.npcs.has(npc):
		return "unknown"
	for t: Dictionary in data.npcs[npc].topics:
		if t.id == topic and _can_ask(t, player):
			var previous := stage
			var before := _ways(player)
			_mark("asked:%s.%s" % [npc, topic])
			for token: String in t.get("sets", []):
				_mark(token)
			if stage == previous:
				_redirect(before)
			_dialogue(player, npc, t.text)
			if t.has("gives"):
				_grant(player, t.gives)
			return ""
	return "unknown"


func share(player: int, id: String) -> String:
	if not facts.has(id) or not facts[id].holders.has(player):
		return "not_yours"
	if not facts[id].shared:
		facts[id].shared = true
		_announce(id)
	return ""


## Evidence or a key to it this player carries and hasn't shown to anybody, or "".
func held_by(player: int) -> String:
	for id: String in facts:
		if not facts[id].shared and facts[id].holders.has(player) and (data.facts[id].has("group") or data.stages.any(func(s: Dictionary) -> bool:
				return s.get("via", []).any(func(stop: Dictionary) -> bool: return stop.fact == id))):
			return id
	return ""


## Never send even the name of the other half of a contradiction before both are public.
func _comparisons() -> Array:
	var pairs := []
	for pair: Dictionary in data.get("conflicts", []):
		if facts.get(pair.left, {}).get("shared", false) and facts.get(pair.right, {}).get("shared", false):
			pairs.append({"id": pair.id, "left": pair.left, "right": pair.right, "text": pair.text, "pinned": pinned.has(pair.id)})
	return pairs


func pin(id: String, on: bool) -> String:
	for pair: Dictionary in _comparisons():
		if pair.id == id:
			if pinned.has(id) != on:
				if on:
					pinned[id] = true
				else:
					pinned.erase(id)
				public.emit("conflicts", {"pairs": _comparisons()})
			return ""
	return "unknown"


func board(player: int) -> String:
	if data.stages[stage].id != "accuse":
		return "too_early"
	var fields := {"suspects": data.suspects, "motives": data.motives}
	if data.has("question"):
		fields["question"] = data.question.title
	private.emit(player, "board", fields)
	return ""


## One player proposes, the others agree or not. A strict majority of the connected party carries it.
func propose(player: int, suspect: String, motive: String, evidence: Array) -> String:
	if data.stages[stage].id != "accuse":
		return "too_early"
	if not data.suspects.has(suspect) or not data.motives.has(motive) or evidence.is_empty() or evidence.size() > data.facts.size():
		return "bad_vote"
	for id: Variant in evidence:
		if not id is String or not facts.has(id) or not (facts[id].shared or facts[id].holders.has(player)):
			return "not_yours"
	for id: String in evidence:
		share_for_board(id)
	_proposals += 1
	proposal = {"n": _proposals, "by": player, "suspect": suspect, "motive": motive, "evidence": evidence.duplicate(), "yes": {player: true}, "no": {}}
	ballot_left = BALLOT_SECONDS
	public.emit("vote", _public_proposal())
	_count()
	return ""


func share_for_board(id: String) -> void:
	if not facts[id].shared:
		facts[id].shared = true
		_announce(id)


func vote(player: int, agree: bool) -> String:
	if proposal.is_empty():
		return "no_vote"
	proposal.yes.erase(player)
	proposal.no.erase(player)
	proposal["yes" if agree else "no"][player] = true
	public.emit("vote", _public_proposal())
	_count()
	return ""


## A phone left on the table can't hold up the night: when the time is out, those who answered decide.
func tick_ballot(delta: float) -> void:
	if proposal.is_empty():
		return
	ballot_left -= delta
	if ballot_left > 0.0:
		return
	var p := proposal
	proposal = {}
	if p.yes.size() > p.no.size():
		_resolve(p)
	else:
		public.emit("vote", {"open": false, "result": "rejected"})


func party_changed(size: int, gone := -1, reserved := false) -> void:
	party_size = maxi(size, 1)
	if gone >= 0 and not reserved:
		# Whatever a departed player was holding goes to the team, so no clue can leave with them.
		# Whoever is left on their own has nobody to show anything to.
		for id: String in facts:
			if (facts[id].holders.has(gone) or party_size == 1) and not facts[id].shared:
				facts[id].shared = true
				_announce(id)
	# A dropped connection reserves the papers, never a vote. Nobody can
	# answer on behalf of the proposer, even if they take the same seat.
	if proposal.is_empty():
		return
	if gone == proposal.by:
		proposal = {}
		public.emit("vote", {"open": false, "result": "rejected"})
		return
	proposal.yes.erase(gone)
	proposal.no.erase(gone)
	_count()
	if not proposal.is_empty():
		public.emit("vote", _public_proposal())


func winch() -> String:
	if data.stages[stage].id != "pass":
		return "too_early"
	hold_left = HOLD_SECONDS
	_mark("winch")
	return ""


func tick_hold(delta: float) -> void:
	if hold_left > 0.0:
		hold_left = maxf(hold_left - delta, 0.0)
		if hold_left == 0.0:
			_mark("gate_open")


func escape() -> Dictionary:
	if data.stages[stage].id != "leave":
		return {}
	tokens["escaped"] = true
	var ending: Dictionary = data.endings[outcome]
	return {"outcome": outcome, "title": ending.title, "text": ending.text, "chain": data.chain,
		"culprit": data.suspects[data.resolution.culprit]}


## After the last page is earned. Only count what was missed, never send its title or contents.
func night(ending: Dictionary) -> Array:
	var words: Dictionary = data.get("night", {})
	if words.is_empty():
		return []
	var lines := []
	if not last_return.is_empty():
		lines.append({"text": words[last_return.how].text, "args": last_return.names})
	var way: String = ending.outcome
	var names := []
	if way in ["solved", "unsolved"]:
		way = "pass"
	elif way == "listen":
		names.append(ending.who)
	elif way == "lost" and not ending.out.is_empty():
		names.append(ending.out.back()[2])
	if way != "lost" or not names.is_empty():
		lines.append({"text": words[way].text, "args": names})
	var missing := 0
	for id: String in data.facts:
		if data.facts[id].category in ["memory", "keepsake"] and not facts.has(id):
			missing += 1
	if missing < words.missed.size():
		lines.append({"text": words.missed[missing].text, "args": []})
	return lines


func stage_id() -> String:
	return data.stages[stage].id


func _count() -> void:
	var needed := party_size / 2 + 1
	if proposal.yes.size() >= needed:
		var p := proposal
		proposal = {}
		_resolve(p)
	elif proposal.no.size() >= maxi(party_size - needed + 1, 1):
		proposal = {}
		public.emit("vote", {"open": false, "result": "rejected"})


func _resolve(p: Dictionary) -> void:
	var r: Dictionary = data.resolution
	var have := {}
	for id: String in p.evidence:
		if data.facts[id].has("group"):
			have[data.facts[id].group] = true
	var hint := ""
	if p.suspect != r.culprit:
		hint = r.wrong_suspect
	elif p.motive != r.motive:
		hint = r.wrong_motive
	else:
		for group: String in r.groups:
			if not have.has(group):
				hint = r.hints[group]
				break
	if hint == "":
		outcome = "solved"
		public.emit("vote", {"open": false, "result": "solved", "title": data.suspects[r.culprit], "text": r.solved})
		_mark("solved")
		return
	wrong += 1
	if not data.suspects[p.suspect] in accused:
		accused.append(data.suspects[p.suspect])
	if wrong > int(r.max_wrong):
		outcome = "unsolved"
		public.emit("vote", {"open": false, "result": "unsolved", "title": "No answer", "text": r.unsolved})
		_mark("unsolved")
	else:
		public.emit("vote", {"open": false, "result": "wrong", "text": hint, "left": int(r.max_wrong) + 1 - wrong})


func _public_proposal() -> Dictionary:
	return {"open": true, "n": proposal.n, "by": proposal.by, "suspect": data.suspects[proposal.suspect], "motive": data.motives[proposal.motive],
		"evidence": proposal.evidence, "yes": proposal.yes.size(), "need": party_size / 2 + 1}


func _dialogue(player: int, npc: String, text: String) -> void:
	var topics := []
	# Few at a time, and what matters first. Once somebody has asked, only what the party may need to hear again is still offered.
	for again: bool in [false, true]:
		for t: Dictionary in data.npcs[npc].topics:
			if topics.size() < CHOICES and _can_ask(t, player) and tokens.has("asked:%s.%s" % [npc, t.id]) == again and (not again or t.has("gives") or t.has("sets")):
				topics.append([t.id, t.label, again])
	private.emit(player, "dlg", {"npc": npc, "name": data.npcs[npc].get("title", data.suspects.get(npc, "")), "text": text, "topics": topics})


## Earned together. A page of Orm’s has no group, clue token or place on the board.
func ice_page(finder: int) -> void:
	facts["ice_page"] = {"holders": {}, "shared": true, "finder": finder}
	public.emit("fact", _fact_fields("ice_page"))


func _grant(player: int, id: String) -> void:
	var previous := stage
	var before := _ways(player)
	var first := not facts.has(id)
	if first:
		facts[id] = {"holders": {}, "shared": false, "finder": player}
	facts[id].holders[player] = true
	var alone: bool = party_size == 1 and not facts[id].shared
	if alone:
		facts[id].shared = true  # before they read it: there is nobody to show it to
	_send_fact(player, id)
	for token: String in data.facts[id].get("gives", []):
		_mark(token)
	if alone:
		_announce(id)
	elif first:
		public.emit("found", {"player": player})  # that something was found, never what
	_advance()
	if stage == previous and not facts[id].shared:
		_redirect(before)


## Where this reader and everybody who shares the work are being sent.
func _ways(player: int) -> Dictionary:
	var out := {player: _way(player)}
	for id: int in here:
		out[id] = _way(id)
	return out


## What one of them finds or hears can be another's errand.
func _redirect(before: Dictionary) -> void:
	for id: int in before:
		if before[id] != [marker(id), sought(id)]:
			private.emit(id, "obj", objective(id))


func _announce(id: String) -> void:
	public.emit("fact", _fact_fields(id))
	var pairs := _comparisons()
	if pairs.any(func(pair: Dictionary) -> bool: return id in [pair.left, pair.right]):
		public.emit("conflicts", {"pairs": pairs})
	_advance()
	public.emit("obj", objective())


func _send_fact(player: int, id: String) -> void:
	private.emit(player, "fact", _fact_fields(id))


func _fact_fields(id: String) -> Dictionary:
	var f: Dictionary = data.facts[id]
	return {"id": id, "title": f.title, "text": f.text, "category": f.category, "shared": facts[id].shared, "finder": facts[id].finder,
		"spot": f.spot}


func _mark(token: String) -> void:
	if not tokens.has(token):
		tokens[token] = true
		_advance()


func _advance() -> void:
	_try_relay()
	var before := stage
	while stage < data.stages.size() - 1 and _stage_done(data.stages[stage].done):
		stage += 1
	if stage != before:
		public.emit("obj", objective())
		var chapter: Dictionary = data.get("chapters", {}).get(stage_id(), {})
		if not chapter.is_empty():
			waiting_cue = chapter.get("cue", "")
			public.emit("chapter", {"id": stage_id(), "title": chapter.title, "text": chapter.text})


func _stage_done(done: Dictionary) -> bool:
	for token: String in done.get("any", []):
		if tokens.has(token):
			return true
	return done.has("all") and _met(done.all, -1)


## `player` -1 asks on behalf of the team, which only counts shared facts.
func _met(requirements: Array, player: int) -> bool:
	for r: String in requirements:
		if r.begins_with("group:") or r.begins_with("team:"):
			var who := player if r.begins_with("group:") else -1
			if not _has_group(r.get_slice(":", 1), who):
				return false
		elif not tokens.has(r):
			return false
	return true


func _has_group(group: String, player: int) -> bool:
	for id: String in facts:
		if data.facts[id].get("group", "") == group and (facts[id].shared or facts[id].holders.has(player)):
			return true
	return false
