class_name GuestLink
## Only show a web invitation while this Mac is serving this address. Never send the code to a probe.

static func watch(tip: Label, room: String) -> void:
	var address := RoomCode.address(room)
	if address.is_empty():
		return
	var usual := tip.text
	var request := HTTPRequest.new()
	request.timeout = 1.5
	request.max_redirects = 0
	request.body_size_limit = 64
	tip.add_child(request)
	request.request_completed.connect(func(result: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
		var live := result == HTTPRequest.RESULT_SUCCESS and code == 200 and body.get_string_from_utf8() == "WHITEOUT " + address
		tip.custom_minimum_size.x = 390 if live else 240
		tip.text = tip.tr(usual) + "\nhttp://%s:8080/?room=%s" % [address, room] if live else usual)
	var poll := Timer.new()
	poll.wait_time = 3.0
	tip.add_child(poll)
	poll.timeout.connect(func() -> void: request.request("http://127.0.0.1:8080/healthz"))
	poll.start()
	request.request("http://127.0.0.1:8080/healthz")
