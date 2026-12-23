extends "res://scripts/core/main.gd"
## Only in the temporary Mac release built by guests.mjs. Press Set out when the two guests
## have readied, then drive the host as usual. The test can finish a night without solving a case.

var app: Node
var started := false
var opened := false
var showed_link := false
var control: String


func _ready() -> void:
	super()
	app = get_child(0)
	control = Args.parse().control


func _process(_delta: float) -> void:
	if not app.hosting:
		return
	if app.screens.current == "lobby":
		if not showed_link:
			for label: Label in app.screens.find_children("*", "Label", true, false):
				if "http://" in label.text:
					_report("link", label.text.split("\n")[-1])
					showed_link = true
		if not started and app.screens.company.people.size() == 3 and app.screens._all_ready():
			started = true
			app.screens._ready_button.pressed.emit()
	if app.opening.visible and not opened:
		opened = true
		_report("opening", "yes")
	if Engine.get_process_frames() % 10 == 0 and FileAccess.file_exists(control):
		DirAccess.remove_absolute(control)
		app._host.room.lose()
	if app.screens.current == "ending":
		_report("ending", "yes")
		set_process(false)


func _report(key: String, value: String) -> void:
	var file := FileAccess.open(control + "." + key, FileAccess.WRITE)
	file.store_string(value)
