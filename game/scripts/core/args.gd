class_name Args
## `--key=value` and `--flag` options given after `--`.


static func parse() -> Dictionary:
	var out := {}
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			var parts := a.substr(2).split("=", true, 1)
			out[parts[0]] = parts[1] if parts.size() > 1 else "1"
	return out
