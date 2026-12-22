extends SceneTree
## Headless check of rooms, seats and local saves as `TtClient` shows them: a host with a LAN game and a friend.
##   godot --headless --path godot -s tests/net_api.gd -- --profile=NETAPI
## Exits 0 on success.

var host: TtClient
var friend: TtClient
var heard := []	# what the friend's client said, in order

func _initialize() -> void:
	create_timer(40.0).timeout.connect(func() -> void: _fail("timed out; heard %s" % [heard]))
	_run.call_deferred()

func _run() -> void:
	_check(TtClient.forget_local_save() and TtClient.local_save().is_empty(), "a clean start")
	host = TtClient.new()
	friend = TtClient.new()
	root.add_child(host)
	root.add_child(friend)
	friend.connected.connect(func(_id: int, resumed: bool) -> void: heard.append("connected %s" % resumed))
	friend.left.connect(func(reason: String) -> void: heard.append("left " + reason))
	friend.lobby_updated.connect(func(l: Dictionary) -> void: heard.append("lobby " + l.code))
	friend.game_updated.connect(func(e: Array, v: Dictionary) -> void: heard.append("game %s %d" % [v.code, e.size()]))
	friend.error.connect(func(c: String, _m: String) -> void: heard.append("error " + c))

	# What to tell friends, also while the connection blinks.
	_check(host.play_solo("Dino", 0, "NETAPI"), "a local game")
	await _until(func() -> bool: return not host.view().is_empty(), "the run")
	var code := str(host.view().code)
	_check(host.lan_info().is_empty(), "closed to the network")
	_check(host.set_lan(true), "opens")
	var info := host.lan_info()
	_check(info.code == code and info.addresses.size() >= 1 and info.addresses[0] == host.lan_address() and str(info.addresses[0]).ends_with(":%d" % info.port), "LAN info %s" % info)
	_check(not TtClient.forget_local_save(), "saves of a running game are safe")
	await _until(func() -> bool: return not host.view().is_empty(), "the run again")

	# A refused command brings the state again.
	var url := "ws://127.0.0.1:%d" % info.port
	friend.connect_to(url, "Friend")
	friend.join_room(code, "Seal")
	await _until(func() -> bool: return not friend.view().is_empty(), "the friend's game")
	heard.clear()
	friend.choose([99, 98])
	await _until(func() -> bool: return heard.size() >= 2, "a refusal")
	_check(str(heard[0]).begins_with("error ") and heard[1] == "game %s 0" % code, "state after a refusal %s" % [heard])

	# A kept seat is given up without its room being shown.
	friend.disconnect_from_server()
	heard.clear()
	friend.connect_to(url, "Friend", true)
	friend.create_room("Seal")
	await _until(func() -> bool: return friend.room_code() != "", "a new room")
	_check(heard.slice(0, 2) == ["connected false", "left requested"] and heard.size() == 3 and str(heard[2]).begins_with("lobby ") and friend.room_code() != code, "a seat given up: %s" % [heard])
	friend.disconnect_from_server()
	heard.clear()
	friend.connect_to("ws://localhost:%d" % info.port, "Friend", true)
	await _until(func() -> bool: return heard.size() >= 2, "no seat to give up")
	_check(heard == ["connected false", "left requested"], "no seat to give up: %s" % [heard])
	friend.join_room(code, "Seal")
	await _until(func() -> bool: return not friend.view().is_empty(), "back in the run")

	# The server comes back without the room.
	heard.clear()
	host.disconnect_from_server()
	_check(TtClient.local_save().code == code, "the host can continue")
	_check(TtClient.forget_local_save() and TtClient.local_save().is_empty(), "forgotten")
	_check(host.start_local(true) and host.lan_info().port == info.port, "a new server on the old port")
	await _until(func() -> bool: return "left seat_lost" in heard, "the friend to notice")
	_check(heard.slice(-2) == ["connected false", "left seat_lost"] and friend.view().is_empty(), "a lost seat: %s" % [heard])

	# A run that the host has left is no save of the host's.
	host.create_room("Dino")
	await _until(func() -> bool: return host.room_code() != "", "a lobby")
	friend.join_room(host.room_code(), "Seal")
	friend.set_ready(true)
	await _until(func() -> bool: return friend.room_code() != "", "the friend's lobby")
	host.set_ready(true)
	await _until(func() -> bool: return not host.view().is_empty(), "a run for two")
	host.leave_room()
	await _until(func() -> bool: return host.room_code() == "", "the host to leave")
	host.disconnect_from_server()
	_check(TtClient.local_save().is_empty(), "no Continue for somebody else's run")

	friend.disconnect_from_server()
	TtClient.forget_local_save()
	host.free()
	friend.free()
	print("NET API OK")
	quit(0)

func _until(done: Callable, what: String) -> void:
	var end := Time.get_ticks_msec() + 15000
	while not done.call():
		if Time.get_ticks_msec() > end:
			_fail("no sign of %s; heard %s" % [what, heard])
			return
		await process_frame

func _check(ok: bool, what: String) -> void:
	if ok:
		print("ok   ", what)
	else:
		_fail(what)

func _fail(what: String) -> void:
	printerr("FAILED: ", what)
	quit(1)
