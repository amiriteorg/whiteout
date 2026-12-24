extends SceneTree
## The browser's package has no server scripts in it, so nothing outside scripts/server may name a class that lives there,
## or preload one. It runs well here and in the apps, and leaves the browser without whatever script did it.
## tools/godot.sh --headless --path game -s ../tests/unit/apart.gd

const SERVER := "res://scripts/server"


func _init() -> void:
	var theirs := {}
	for c: Dictionary in ProjectSettings.get_global_class_list():
		if String(c.path).begins_with(SERVER):
			theirs[String(c.class)] = c.path
	var word := RegEx.create_from_string("\\b(%s)\\b" % "|".join(theirs.keys()))
	var quoted := RegEx.create_from_string("\"[^\"]*\"")
	var read := 0
	var failures := 0
	for path in _scripts("res://scripts"):
		if path.begins_with(SERVER):
			continue
		read += 1
		var n := 0
		for line in FileAccess.get_file_as_string(path).split("\n"):
			n += 1
			var found := word.search(quoted.sub(line, "\"\"", true).get_slice("#", 0))
			if found or line.contains("preload(\"" + SERVER):
				failures += 1
				print(" FAIL  %s:%d needs %s, which the browser hasn't got" % [path, n, found.get_string() if found else "a server script"])
	if theirs.size() < 5 or read < 20:
		failures += 1
		print(" FAIL  looked at %d scripts for %d classes, that can't be all" % [read, theirs.size()])
	print("%s %d scripts name none of the server's %d classes, %d failures" % ["FAIL" if failures else "PASS", read, theirs.size(), failures])
	quit(1 if failures else 0)


func _scripts(folder: String) -> PackedStringArray:
	var all: PackedStringArray = []
	for f in DirAccess.get_files_at(folder):
		if f.ends_with(".gd"):
			all.append(folder.path_join(f))
	for d in DirAccess.get_directories_at(folder):
		all.append_array(_scripts(folder.path_join(d)))
	return all
