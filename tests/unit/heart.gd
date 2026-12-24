extends SceneTree
## The heart over an animal that is getting used to somebody can be drawn wherever it is on the screen and however full it is.
##   tools/godot.sh --headless --path game --fixed-fps 60 -s ../tests/unit/heart.gd


func _initialize() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 901
	var broken := 0
	var empty := 0
	var before := 0  # the way it was drawn at first
	for i in 40000:
		var far := 100000.0 if i % 5 == 0 else 0.0  # beside the lens an animal can be this far off the screen
		var at := Vector2(rng.randf_range(-far, 2400 + far), rng.randf_range(-far, 1100 + far))
		var share := rng.randf() if i % 4 else float(i % 101) / 100.0
		if far == 0.0 and Geometry2D.triangulate_polygon(Kinship.outline(at, 13.0).slice(0, 24)).is_empty():
			broken += 1
		var area := 0.0
		for part in Kinship.filled(at, 13.0, share):
			area += absf(Kinship._area(part))
			broken += int(Geometry2D.triangulate_polygon(part).is_empty())
		# What is filled has to be as large as the part of the heart below the level.
		var level := at.y + 13.0 - share * 26.0
		var want := 0.0
		for part in Geometry2D.intersect_polygons(Kinship.outline(at, 13.0).slice(0, 24), PackedVector2Array([Vector2(at.x - 26, level), Vector2(at.x + 26, level), at + Vector2(26, 26), at + Vector2(-26, 26)])):
			want += absf(Kinship._area(part))
			before += int(share > 0.02 and part.size() > 2 and absf(Kinship._area(part)) > 1.0 and Geometry2D.triangulate_polygon(part).is_empty())
		if far == 0.0 and share > 0.03 and absf(area - want) > 6.0:
			empty += 1
	print("as it was: %d of 40000 could not be drawn" % before)
	print("%s %d cannot be drawn, %d not filled as they should" % ["PASS" if broken + empty == 0 else "FAIL", broken, empty])
	quit(mini(broken + empty, 1))
