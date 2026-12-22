class_name Sound
extends Node3D
## Sound playback: a small pool of positional voices, plus ambience and music beds that crossfade with the mood.

const BEDS := ["wind", "storm", "rush", "slide", "relay_tone", "music_calm", "music_dread"]
const VOICES := 20

var _streams := {}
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
	for i in VOICES:
		var v := AudioStreamPlayer3D.new()
		v.unit_size = 7.0
		v.max_distance = 130.0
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


func play(clip: String, at: Vector3, volume := 0.0, pitch := 1.0) -> void:
	if not _streams.has(clip):
		return
	var v := _voices[_next]
	_next = (_next + 1) % VOICES
	v.stream = _streams[clip]
	v.global_position = at
	v.volume_db = volume + linear_to_db(maxf(effects_volume, 0.001))
	v.pitch_scale = pitch * randf_range(0.95, 1.05)
	v.play()


func ui(clip: String, volume := 0.0, pitch := 1.0) -> void:
	if not _streams.has(clip):
		return
	var f := _flat[_next_flat]
	_next_flat = (_next_flat + 1) % _flat.size()
	f.stream = _streams[clip]
	f.volume_db = volume + linear_to_db(maxf(effects_volume, 0.001))
	f.pitch_scale = pitch
	f.play()


## `targets`: bed name -> linear level. Beds that are silent are stopped so they cost nothing.
func update(delta: float, targets: Dictionary, listener: Vector3, calm: bool) -> void:
	for bed: String in BEDS:
		var goal: float = targets.get(bed, 0.0) * (music_volume if bed.begins_with("music") else ambience_volume)
		var rate := 0.16 if bed.begins_with("music") else 2.2
		_levels[bed] = move_toward(_levels[bed], goal, delta * rate)
		var p: AudioStreamPlayer = _beds[bed]
		if _levels[bed] > 0.002:
			p.volume_db = linear_to_db(_levels[bed])
			if not p.playing:
				p.play()
		elif p.playing:
			p.stop()
	# Long silences, then one distant thing.
	_ambient_in -= delta
	if _ambient_in <= 0.0:
		_ambient_in = randf_range(16.0, 38.0)
		var off := Vector3(randf_range(-1, 1), 0.1, randf_range(-1, 1)).normalized() * 55.0
		play(["ice_creak", "ice_creak", "bell", "howl"].pick_random() if calm else ["ice_creak", "howl", "bell"].pick_random(), listener + off, 2.0)
