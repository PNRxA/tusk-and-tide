extends SceneTree
## Headless check of online play with a code, as scripts see it. Host and guest are two clients in one process.
##   LILYPAD_SERVER=<what `cargo run -p tt-server --example lilypad` prints> godot --headless --path godot -s tests/online_api.gd -- --profile=ONLINE
## With an empty LILYPAD_SERVER: that everything says so. Exits 0 on success.

var host: TtClient
var guest: TtClient
var errors := []
var ended := []
var signed_in := []
var news := []
var moves := []
var failed := false

func _initialize() -> void:
	create_timer(55.0).timeout.connect(func() -> void: _fail("timed out"))
	host = TtClient.new()
	guest = TtClient.new()
	root.add_child(host)
	root.add_child(guest)
	for c: TtClient in [host, guest]:
		c.error.connect(func(code: String, _m: String) -> void: errors.append(code))
	guest.disconnected.connect(func(code: String, reason: String) -> void: ended.append([code, reason]))
	guest.connected.connect(func(_id: int, resumed: bool) -> void: signed_in.append(resumed))
	guest.server_url_changed.connect(func(url: String) -> void: moves.append(url))
	host.online_host_changed.connect(func(i: Dictionary) -> void: news.append(i))
	_run.call_deferred()

func _run() -> void:
	TtClient.forget_local_save()
	for f in ["tokens.json", "seats.json"]:
		DirAccess.remove_absolute(TtProfile.data_path().path_join(f))
	_check(not host.host_online(), "nothing to host yet")
	await _error("not_local")
	host.start_local()
	host.create_room("Dino")
	await _until(func() -> bool: return host.room_code() != "", "a room")
	_check(not _lilypad_runs(), "nothing goes online by itself, whatever server is built in")
	if OS.get_environment("LILYPAD_SERVER") == "":
		if not TtClient.online_available():
			_check(TtClient.online_problem() == "Online play is not set up in this build.", "a sentence")
			_check(not host.host_online() and not host.is_hosting_online() and host.online_host().is_empty(), "no hosting")
			await _error("online_not_set_up")
			_check(not guest.join_online("7K3M-QX9D", "Seal") and guest.state() == "offline", "no joining")
			await _error("online_not_set_up")
			_check(host.is_online(), "a local game does not mind")
		return _done()

	_check(TtClient.online_available() and TtClient.online_problem() == "", "set up")
	for s in ["online_host_relay_only", "online_join_relay_only"]:
		TtProfile.set_setting(s, false)
	_check(not TtClient.host_relay_only(), "nobody asked for the relay")
	_check(host.host_online() and host.host_online() and host.is_hosting_online(), "hosting")
	await _until(func() -> bool: return host.online_host().status == "online", "a code")
	_check(_lilypad_runs() or OS.get_name() != "Linux", "now it does")
	var code: String = host.online_host().code
	_check(code.length() == 9 and host.online_host().max_guests == 3 and not host.is_lan(), "what to show: %s" % host.online_host())
	await _until(func() -> bool: return news.size() > 0 and news.back().get("code", "") == code, "news of the code")
	_check(not host.set_lan(true), "that would throw the friends out")
	await _error("hosting_online")

	_check(not guest.join_online("7K3M", "Seal"), "no code")
	await _error("online_bad_code")
	_check(guest.join_online(code.to_lower(), "Seal", "Guesty") and guest.state() == "connecting", "on the way")
	guest.disconnect_from_server()
	_check(guest.state() == "offline" and guest.online_join().is_empty(), "cancelled")
	_check(guest.join_online(code.to_lower(), "Seal", "Guesty"), "on the way again")
	await _until(func() -> bool: return guest.lobby().get("players", []).size() == 2, "in the host's room")
	_check(guest.room_code() == host.room_code() and guest.lobby().players[1].name == "Guesty", "the same one")
	_check(guest.server_url() == "lilypad:" + code and not guest.is_local() and guest.lan_info().is_empty(), "a friend's game, by its code")
	_check(guest.online_join().status == "connected" and guest.online_join().route in ["direct", "relayed"], "%s" % guest.online_join())
	await _until(func() -> bool: return news.back().get("guests", []).size() == 1, "news of the guest")

	await _until(func() -> bool: return news.back().guests.size() == 1 and news.back().guests[0].player == guest.player_id(), "who that is")
	_check(host.online_host().open, "open")
	host.set_online_open(false)
	await _until(func() -> bool: return not news.back().open, "news that it is closed")
	host.set_online_open(true)
	var tokens: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(TtProfile.data_path().path_join("tokens.json")))
	var filed := tokens.keys()
	filed.sort()
	_check(filed.size() == 2 and filed[0].begins_with("lilypad:") and filed[0].length() == 8 + 64 and filed[1] == "local" and tokens.local != tokens[filed[0]], "tokens are filed by the host's key: %s" % [filed])

	# As the title screen does it, with what it has saved.
	var address: String = guest.server_url()
	guest.disconnect_from_server()
	_check(guest.server_url() == "", "nowhere")
	_check(guest.connect_to(address) and guest.server_url() == address, "back by the same name")
	await _until(func() -> bool: return signed_in.size() == 2 and guest.room_code() == host.room_code(), "the old seat")
	_check(signed_in == [false, true], "resumed")

	host.stop_hosting_online()
	await _until(func() -> bool: return ended.size() == 1, "the end")
	_check(ended[0][0] == "online_host_gone" and not "127.0.0.1" in ended[0][1] and guest.state() == "offline", "said why: %s" % [ended])
	await _until(func() -> bool: return news.back().is_empty(), "news of the end")
	_check(host.is_online() and host.room_code() != "", "the host plays on")
	var room := host.room_code()
	_check(host.set_lan(true), "to the network instead, from the lobby")
	await _until(func() -> bool: return host.is_online() and not host.lobby().is_empty(), "the lobby again")
	_check(host.room_code() == room and host.lan_info().code == room, "the same room")
	host.set_ready(true)
	await _until(func() -> bool: return not host.view().is_empty(), "a run")
	_check(host.set_lan(false) and host.host_online(), "back to a code in the middle of it")
	await _until(func() -> bool: return host.online_host().status == "online", "another code")
	_check(host.online_host().code != code and not host.online_host().relay_only, "a new one")
	# The same run, the same friend, another code: a run needs no more than that to find the seat again.
	var seat: int = 0
	_check(guest.join_online(host.online_host().code, "Hyrax"), "the friend comes back into the run")
	await _until(func() -> bool: return not guest.view().is_empty(), "the friend in the run")
	seat = guest.player_id()
	guest.disconnect_from_server()
	host.disconnect_from_server()
	_check(host.start_local(), "another day")
	await _until(func() -> bool: return host.is_online() and not host.view().is_empty(), "the saved run")
	_check(host.host_online(), "online again")
	await _until(func() -> bool: return host.online_host().status == "online", "one more code")
	_check(guest.join_online(host.online_host().code, "Dino"), "with the new code")
	await _until(func() -> bool: return not guest.view().is_empty(), "back in the run")
	_check(guest.player_id() == seat and signed_in.back() == true, "in the old seat")
	var seats: String = FileAccess.get_file_as_string(TtProfile.data_path().path_join("seats.json"))
	_check(JSON.parse_string(seats).size() == 1 and not "127.0.0.1" in seats and not "lilypad:" in seats, "one key for one party, whatever the code")
	for t: String in JSON.parse_string(FileAccess.get_file_as_string(TtProfile.data_path().path_join("tokens.json"))).values():
		_check(t == "" or not t in seats, "no token among them")
	guest.remove_player(host.player_id())
	await _error("not_host")

	# Another code for all, and nobody has to do anything.
	var before: String = host.online_host().code
	_check(host.new_online_code(), "another code")
	await _until(func() -> bool: return host.online_host().status == "online" and moves.size() == 1, "news of it for the friend")
	var now: String = host.online_host().code
	_check(now != before and moves == ["lilypad:" + now] and guest.server_url() == moves[0] and guest.online_join().code == now, "the new one: %s" % [moves])
	guest.disconnect_from_server()
	_check(guest.connect_to(moves[0]), "back with it")
	await _until(func() -> bool: return not guest.view().is_empty(), "the friend again")
	_check(guest.player_id() == seat and signed_in.back() == true, "in the old seat again")

	_check(not host.remove_online_guest("nobody"), "nobody like that")
	await _error("no_such_guest")
	await _until(func() -> bool: return host.online_host().guests.any(func(g: Dictionary) -> bool: return g.player == seat), "the friend on the list")
	var id: String = host.online_host().guests.filter(func(g: Dictionary) -> bool: return g.player == seat)[0].id
	ended.clear()
	_check(host.remove_online_guest(id, true), "out, and for good")
	await _until(func() -> bool: return ended.size() == 1 and host.view().players.size() == 1, "an empty seat")
	_check(ended[0] == ["online_kicked", "The host removed you from the game."] and guest.state() == "offline", "said why: %s" % [ended])
	_check(moves.size() == 1, "the newest code is not for them")
	ended.clear()
	_check(guest.join_online(now, "Dino"), "the code they know")
	await _until(func() -> bool: return ended.size() == 1, "an answer")
	_check(ended[0][0] == "online_no_such_code", "is good for nothing: %s" % [ended])
	await _until(func() -> bool: return host.online_host().status == "online", "the newest code")
	_check(guest.join_online(host.online_host().code, "Dino"), "given to them after all")
	await _until(func() -> bool: return not guest.view().is_empty(), "somebody new")
	_check(guest.player_id() != seat, "not in the old seat")
	seat = guest.player_id()
	host.remove_player(seat)
	await _error("removed")
	await _until(func() -> bool: return guest.room_code() == "" and host.view().players.size() == 1, "an empty seat")
	guest.disconnect_from_server()
	ended.clear()
	host.stop_hosting_online()
	_check(not host.new_online_code() and not host.remove_online_guest(id), "nothing to change any more")
	await _until(func() -> bool: return errors.size() == 2, "two errors")
	_check(errors == ["not_hosting_online", "not_hosting_online"], "%s" % [errors])
	errors.clear()
	_check(host.set_lan(true), "and to the network again")
	await _until(func() -> bool: return host.is_online() and not host.view().is_empty(), "the run again")
	_check(host.room_code() == room, "still the same room")
	_check(guest.join_online(code, "Seal"), "the old code")
	await _until(func() -> bool: return ended.size() == 1, "an answer")
	_check(ended[0][0] == "online_no_such_code", "lets nobody in: %s" % [ended])
	await _relay_only()
	_done()

## The host wants nobody to see an address: the code tells the friend's game.
func _relay_only() -> void:
	ended.clear()
	moves.clear()
	_check(host.set_lan(false), "off the network")
	await _until(func() -> bool: return host.is_online() and not host.view().is_empty(), "the run once more")
	TtProfile.set_setting("online_host_relay_only", true)
	_check(TtClient.host_relay_only() and host.host_online(), "relay only")
	await _until(func() -> bool: return host.online_host().status == "online", "a marked code")
	TtProfile.set_setting("online_host_relay_only", false)
	var code: String = host.online_host().code
	_check(code.length() == 11 and host.online_host().relay_only and TtClient.find_online_code("Join me: %s!" % code.to_lower()) == code, "all of it: " + code)
	_check(guest.join_online(code.right(9), "Seal"), "half of it")
	await _until(func() -> bool: return ended.size() == 1, "an answer")
	_check(ended[0][0] == "online_no_such_code" and host.online_host().guests.is_empty(), "leads nowhere: %s" % [ended])
	_check(guest.join_online(code.to_lower().replace("-", " "), "Seal"), "the whole code")
	await _until(func() -> bool: return not guest.view().is_empty() and host.online_host().guests.size() == 1, "in the run")
	await create_timer(1.0).timeout
	var j := guest.online_join()
	_check(j.relay_only and j.route == "relayed" and host.online_host().guests[0].route == "relayed" and j.code == code and guest.server_url() == "lilypad:" + code, "by the relay: %s" % j)
	_check(host.new_online_code(), "another code")
	await _until(func() -> bool: return moves.size() == 1 and host.online_host().code != "", "news of it")
	_check(moves[0] == "lilypad:" + host.online_host().code and moves[0].length() == 19, "marked as well: %s" % [moves])
	_check(not j.hide and TtClient.code_hides_everyone(code) and not TtClient.code_hides_everyone("7K3M-QX9D") and not TtClient.code_hides_everyone("R-"), "the host's wish, not ours")
	guest.disconnect_from_server()
	_check(guest.connect_to(moves[0], "", false, 1) and guest.online_join().hide, "back with it")
	await _until(func() -> bool: return not guest.view().is_empty(), "the run")
	_check(guest.online_join().relay_only and signed_in.back() == true, "the same way, to the old seat")

## Its threads have its name. Only Linux tells.
func _lilypad_runs() -> bool:
	for t in DirAccess.get_directories_at("/proc/self/task"):
		var f := FileAccess.open("/proc/self/task/%s/comm" % t, FileAccess.READ)
		if f and "lilypad" in f.get_line():
			return true
	return false

func _error(code: String) -> void:
	await _until(func() -> bool: return not errors.is_empty(), "error " + code)
	_check(errors == [code], "%s, not %s" % [code, errors])
	errors.clear()

func _until(ok: Callable, what: String) -> void:
	var end := Time.get_ticks_msec() + 20000
	while not ok.call():
		if Time.get_ticks_msec() > end:
			_fail("still waiting for " + what)
			return
		await process_frame

func _check(ok: bool, what: String) -> void:
	if not ok:
		_fail(what)

func _fail(what: String) -> void:
	failed = true
	printerr("ONLINE FAILED: ", what)
	quit(1)

func _done() -> void:
	_check(errors.is_empty(), "no other errors: %s" % [errors])
	if failed:
		return # or the last quit() would count
	print("ONLINE OK")
	quit(0)
