extends SceneTree
## Which sounds get a voice, and how loud the loudest may become.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/voices.gd

var failures := 0
var sound := Sound.new()


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	failures += int(not ok)
	print("  ok   " if ok else " FAIL  ", what)


func _busy() -> int:
	return sound._voices.filter(func(v: AudioStreamPlayer3D) -> bool: return v.playing).size()


func _run() -> void:
	var camera := Camera3D.new()
	root.add_child(sound)
	root.add_child(camera)
	camera.make_current()
	await process_frame
	for i in 5:
		sound.play("horn", Vector3(0, 0, 400), 12.0)
	check(_busy() == 0, "what is too far away to be heard takes no voice (%d taken)" % _busy())
	sound.play("howl", Vector3(0, 0, 20))
	var long: AudioStreamPlayer3D = sound._voices.filter(func(v: AudioStreamPlayer3D) -> bool: return v.playing)[0]
	var howl := long.stream
	for i in 3 * Sound.VOICES:
		sound.play("step_snow_0", Vector3(0, 0, 3))
		for v in sound._voices:
			if v != long:
				v.stop()  # over by the time of the next one
	check(long.stream == howl and long.playing, "short steps don't cut off a long howl while there are voices to spare")
	sound.effects_volume = 0.25
	sound.play("horn", Vector3(0, 0, 1), 12.0)
	var top := -INF
	for v in sound._voices:
		if v.playing and v.stream != howl:
			top = maxf(top, minf(v.volume_db + 20.0, v.max_db))
	check(top < -6.0, "turned down to a quarter, a horn close by is quieter too (%.1f dB)" % top)
	for i in 40:
		sound.update(0.1, {"relay_tone": 0.6, "storm": 0.55, "music_dread": 0.42}, Vector3.ZERO, "calm", Vector3.ZERO)
	var loud := func(bed: String, lufs: float) -> float: return (sound._beds[bed] as AudioStreamPlayer).volume_db + lufs
	# Integrated loudness of the files, by ffmpeg's ebur128.
	check(loud.call("relay_tone", -12.8) < loud.call("music_dread", -18.2) + 1.0, "the relay's tone doesn't drown the music (%.1f against %.1f LUFS)" % [loud.call("relay_tone", -12.8), loud.call("music_dread", -18.2)])
	print("%s %d failures" % ["PASS" if failures == 0 else "FAIL", failures])
	quit(1 if failures else 0)
