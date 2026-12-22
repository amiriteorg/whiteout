extends Node
## Picks server or client. The server script is loaded by path so the web export can leave it out entirely.


func _ready() -> void:
	if Args.parse().has("server"):
		add_child((load("res://scripts/server/server_main.gd") as GDScript).new())
	else:
		add_child((load("res://scripts/core/client_main.gd") as GDScript).new())
