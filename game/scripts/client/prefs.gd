class_name Prefs
## What this player likes. Kept on their own device; nothing here is sent anywhere except the language, so the host can answer in it.

const FILE := "user://settings.cfg"
const DEFAULTS := {
	"sensitivity": 1.0, "invert_y": false, "aim_help": true, "left_handed": false, "buzz": true,
	"quality": 0,  # 0 looks after itself, 1..5 best to lightest
	"music": 0.8, "sounds": 1.0, "ambience": 1.0, "voices": 1.0,
	"subtitles": 1.0, "speakers": true, "hud_scale": 1.0, "hud_opacity": 1.0, "contrast": false, "steady": false, "shake": 1.0,
	"blood": 2,  # 0 none, 1 less, 2 as drawn
	"round_map": false, "chat": true, "voice": false, "name": "", "look": 0, "language": "",
}

static var values := DEFAULTS.duplicate()
static var ephemeral := false  # tests and pictures leave the player's own file alone


static func on(key: String) -> bool:
	return values[key]


static func num(key: String) -> float:
	return values[key]


static func choose(key: String, value: Variant) -> void:
	values[key] = value
	if key == "language":
		speak()


static func read() -> void:
	var file := ConfigFile.new()
	if not ephemeral and file.load(FILE) == OK:
		for key: String in DEFAULTS:
			var v: Variant = file.get_value("settings", key, DEFAULTS[key])
			if typeof(v) == typeof(DEFAULTS[key]):
				values[key] = v
	speak()


static func write() -> void:
	if ephemeral:
		return
	var file := ConfigFile.new()
	for key: String in DEFAULTS:
		file.set_value("settings", key, values[key])
	file.save(FILE)


## The language chosen, or the device's own when there is one for it.
static func language() -> String:
	var l: String = values.language
	if l == "":
		l = "da" if OS.get_locale_language() in ["da"] else "en"
	return l


static func speak() -> void:
	const DANISH := "res://assets/words/da.json"
	if not TranslationServer.get_loaded_locales().has("da") and FileAccess.file_exists(DANISH):
		var words: Variant = JSON.parse_string(FileAccess.get_file_as_string(DANISH))
		if words is Dictionary:
			var t := Translation.new()
			t.locale = "da"
			for english: String in words:
				t.add_message(english, words[english])
			TranslationServer.add_translation(t)
	TranslationServer.set_locale(language())
