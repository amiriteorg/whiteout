class_name Sound
extends Node3D
## Sound playback: a small pool of positional voices, plus ambience and music beds that crossfade with the mood.

const BEDS := ["wind", "storm", "rush", "slide", "relay_tone", "music_calm", "music_dread", "music_fight", "music_rite", "music_dawn", "heart"]
## What is heard out there now and then, by how the listener stands: at ease, uneasy, alone in the dark, in a room.
const AFAR := {
	"calm": ["ice_creak", "ice_creak", "bell", "howl", "owl"], "dread": ["ice_creak", "howl", "bell"],
	"alone": ["behind", "behind", "breath", "weep", "howl", "ice_creak"], "room": ["knock", "ice_creak", "weep"],
}
const VOICES := 20
const HEARD := 130.0  # metres; further off there is nothing to hear
const LOUDEST := 3.0  # dB, for something right beside the listener
const TAKE := "_take"  # hit_ice, hit_ice_take2, hit_ice_take3: the same thing once more, so that nothing sounds like a machine
## Files that were made louder than the rest, in dB. Measured, not heard: integrated loudness by ebur128.
const TRIM := {"relay_tone": -10.5, "veil": -4.0, "rush": -2.0}

var _streams := {}
var _takes := {}  # clip -> [its versions, which came last], for those that have more than one
var _voices: Array[AudioStreamPlayer3D] = []
var _next := 0
var _flat: Array[AudioStreamPlayer] = []
var _next_flat := 0
var _beds := {}
var _levels := {}
var _ambient_in := 9.0
var music_volume := 0.8
var ambience_volume := 1.0
var effects_volume := 1.0


func _ready() -> void:
	for file in ResourceLoader.list_directory("res://assets/audio"):
		if file.ends_with(".wav"):
			_streams[file.get_basename()] = load("res://assets/audio/" + file)
	for clip: String in _streams.keys():
		if clip.contains(TAKE):
			var first := clip.get_slice(TAKE, 0)
			_takes.get_or_add(first, [[_streams[first]], 0])[0].append(_streams[clip])
	for i in VOICES:
		var v := AudioStreamPlayer3D.new()
		v.unit_size = 7.0
		v.max_distance = HEARD
		v.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
		add_child(v)
		_voices.append(v)
	for i in 4:
		var f := AudioStreamPlayer.new()
		add_child(f)
		_flat.append(f)
	for bed: String in BEDS:
		var stream: AudioStreamWAV = _streams[bed].duplicate()
		stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
		stream.loop_begin = 0
		stream.loop_end = int(stream.get_length() * stream.mix_rate)
		var p := AudioStreamPlayer.new()
		p.stream = stream
		p.volume_db = -80.0
		add_child(p)
		_beds[bed] = p
		_levels[bed] = 0.0


## Never the same one twice running.
func _pick(clip: String) -> AudioStream:
	var all: Array = _takes.get(clip, [])
	if all.is_empty():
		return _streams[clip]
	var many: int = all[0].size()
	all[1] = (all[1] + 1 + randi() % (many - 1)) % many
	return all[0][all[1]]


func play(clip: String, at: Vector3, volume := 0.0, pitch := 1.0) -> void:
	if not _streams.has(clip):
		return
	var ear := get_viewport().get_camera_3d()
	if ear != null and ear.global_position.distance_to(at) > HEARD:
		return
	# The oldest voice gives way, but only when all of them are busy.
	for i in VOICES:
		if not _voices[(_next + i) % VOICES].playing:
			_next = (_next + i) % VOICES
			break
	var v := _voices[_next]
	_next = (_next + 1) % VOICES
	var level: float = TRIM.get(clip, 0.0) + linear_to_db(maxf(effects_volume, 0.001))
	v.stream = _pick(clip)
	v.global_position = at
	v.volume_db = volume + level
	v.max_db = LOUDEST + level
	v.pitch_scale = pitch * randf_range(0.95, 1.05)
	v.play()


func ui(clip: String, volume := 0.0, pitch := 1.0) -> void:
	if not _streams.has(clip):
		return
	var f := _flat[_next_flat]
	_next_flat = (_next_flat + 1) % _flat.size()
	f.stream = _pick(clip)
	f.volume_db = volume + float(TRIM.get(clip, 0.0)) + linear_to_db(maxf(effects_volume, 0.001))
	f.pitch_scale = pitch
	f.play()


## `targets`: bed name -> linear level. Beds that are silent are stopped so they cost nothing.
func update(delta: float, targets: Dictionary, listener: Vector3, mood: String, behind: Vector3) -> void:
	for bed: String in BEDS:
		var goal: float = targets.get(bed, 0.0) * (music_volume if bed.begins_with("music") else ambience_volume)
		var rate := 0.5 if bed == "music_fight" else 0.16 if bed.begins_with("music") else 2.2
		_levels[bed] = move_toward(_levels[bed], goal, delta * rate)
		var p: AudioStreamPlayer = _beds[bed]
		if _levels[bed] > 0.002:
			p.volume_db = linear_to_db(_levels[bed]) + float(TRIM.get(bed, 0.0))
			if not p.playing:
				p.play()
		elif p.playing:
			p.stop()
	# Long silences, then one distant thing.
	_ambient_in -= delta
	if _ambient_in <= 0.0:
		_ambient_in = randf_range(16.0, 38.0)
		_afar((AFAR[mood] as Array).pick_random(), listener, behind)


## `behind`: a step or two behind the listener's back. There is nobody there.
func _afar(what: String, listener: Vector3, behind: Vector3) -> void:
	match what:
		"behind":
			var away := (behind - listener) * 1.6
			for i in 4:
				play("step_snow_%d" % (randi() % 4), listener + away * (1.6 - i * 0.22), -7.0 + i * 1.5, 0.82)
				await get_tree().create_timer(0.62).timeout
		"breath":
			play("breath", behind, -5.0, 0.9)
		"knock":
			play("knock", listener + (behind - listener) * 2.2 + Vector3.UP * 0.4, 0.0, 0.92)
		"weep":
			play("weep", listener + Vector3(randf_range(-1, 1), 0.0, randf_range(-1, 1)).normalized() * 48.0, 4.0, 0.95)
		_:
			play(what, listener + Vector3(randf_range(-1, 1), 0.1, randf_range(-1, 1)).normalized() * 55.0, 2.0)
