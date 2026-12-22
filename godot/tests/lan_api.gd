extends SceneTree
## Headless check of LAN discovery, Bond and the daily board as scripts see them. Two copies are needed, as a game does not find itself:
##   godot --headless --path godot -s tests/lan_api.gd -- --profile=LANGUEST --prepare
##   godot --headless --path godot -s tests/lan_api.gd -- --profile=LANHOST --host &
##   godot --headless --path godot -s tests/lan_api.gd -- --profile=LANGUEST [--server=ws://127.0.0.1:7777]
## All exit 0 on success. With `--server` the guest also plays a daily run there and looks it up on the leaderboard.

const SEED := "LANAPI"
var c: TtClient
var games := []
var boards := []
var gains := []
var errors := []

func _initialize() -> void:
	create_timer(50.0).timeout.connect(func() -> void: _fail("timed out"))
	c = TtClient.new()
	root.add_child(c)
	c.lan_games.connect(func(g: Array) -> void:
		games = g
		_check(not g.any(func(x: Dictionary) -> bool: return _is_host(x) and x.floor < 1), "a run is not announced before it is opened"))
	c.daily_board.connect(func(b: Dictionary) -> void: boards.append(b))
	c.bond_gained.connect(func(g: Dictionary) -> void: gains.append(g))
	c.error.connect(func(code: String, _m: String) -> void: errors.append(code))
	if "--prepare" in OS.get_cmdline_user_args():
		_prepare.call_deferred()
	elif "--host" in OS.get_cmdline_user_args():
		_host.call_deferred()
	else:
		_guest.call_deferred()

## A profile one point short of a Bond with Rexa. In a process of its own, as a profile is read only once.
func _prepare() -> void:
	TtProfile.reset_progress()	# saved now, so that nothing is written on the way out
	var f := FileAccess.open(TtProfile.data_path().path_join("profile.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify({"classes": {"Dino": {"total_score": 149}}}))
	f.close()
	_done("PREPARED")

func _host() -> void:
	TtProfile.set_player_name("Hosty")
	TtClient.forget_local_save()
	_check(c.play_solo("Ptero", 0, SEED), "a solo run")
	await _until(func() -> bool: return not c.view().is_empty(), "the run")
	await create_timer(3.0).timeout
	while c.view().floor < 1:
		await _step()
	_check(c.set_lan(true), "opened to friends")
	await _until(func() -> bool: return c.view().get("players", []).size() == 2, "a guest")
	c.request_daily()
	await _until(func() -> bool: return "not_offered" in errors, "no leaderboard at home")
	await create_timer(1.0).timeout
	c.leave_room()
	await _until(func() -> bool: return c.room_code() == "", "the end")
	_done("HOST OK")

func _guest() -> void:
	_check(c.start_lan_search() and c.is_lan_searching(), "listening")
	await _until(func() -> bool: return games.any(_is_host), "the host's game")
	var g: Dictionary = games.filter(_is_host)[0]
	_check(g.started and g.players == 1 and g.max_players == 4 and g.compatible and not g.daily, "what it says: %s" % g)
	c.connect_to(g.address, "Guesty")
	c.join_room(g.code, "Seal")
	await _until(func() -> bool: return c.view().get("seed", "") == SEED and c.view().players.size() == 2, "joined with one click")
	await _until(func() -> bool: return games.any(func(x: Dictionary) -> bool: return x.id == g.id and x.players == 2), "news of the second player")
	await _until(func() -> bool: return not games.any(func(x: Dictionary) -> bool: return x.id == g.id), "the goodbye")
	c.stop_lan_search()
	c.disconnect_from_server()

	var b := TtProfile.bond("ptero")
	_check(b.level == 0 and b.max_level == 5 and b.score == 0 and b.needed > 0 and TtProfile.last_bond().is_empty(), "a new Bond %s" % b)
	var first: Array = TtContent.bond_unlocks("Ptero", 1)
	_check(first.size() > 0 and not TtContent.find(first[0].kind, first[0].id).is_empty() and not TtProfile.is_unlocked(first[0].kind, first[0].id), "Bond 1 adds %s" % [first])
	_check(TtProfile.is_unlocked("cards", "peck"), "starters are always there")

	await _again()
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--server="):
			await _daily(a.trim_prefix("--server="))
	_done("GUEST OK")

## The run after the one that raised the Bond offers what was unlocked.
func _again() -> void:
	c.play_solo("Dino")
	await _until(func() -> bool: return not c.view().is_empty(), "a run of my own")
	await _until(func() -> bool: return TtClient.local_save().get("seats", []).size() == 1, "a saved run")
	_check(TtProfile.bond("Dino").level == 0 and TtClient.local_save().seats[0].bond == 0, "played at Bond 0")
	while c.view().room.t != "over":
		await _step()
	_check(TtProfile.bond("Dino").level == 1 and gains.size() == 1 and gains[0].unlocked.size() > 0, "Bond 1 reached %s" % [gains])
	c.return_to_lobby()
	await _until(func() -> bool: return not c.lobby().is_empty(), "climb again")
	c.set_ready(true)
	# The save may still be the one of the last run for a moment.
	await _until(func() -> bool: return not c.view().is_empty() and TtClient.local_save().get("seats", [{"bond": 0}])[0].bond == 1, "the next run, at Bond 1")
	c.leave_room()
	await _until(func() -> bool: return c.room_code() == "", "its end")
	gains.clear()

func _daily(url: String) -> void:
	c.connect_to(url, "Guesty")
	c.create_room("Ptero", 0, "", false, true)
	c.set_ready(true)
	await _until(func() -> bool: return not c.view().is_empty(), "a daily run")
	while c.view().room.t != "over":
		await _step()
	_check(gains.size() == 1 and gains[0].class == "Ptero" and gains[0].gained == gains[0].after.score and TtProfile.last_bond() == gains[0], "Bond gained %s" % [gains])
	c.request_daily()
	await _until(func() -> bool: return boards.size() == 1, "the leaderboard")
	var b: Dictionary = boards[0]
	_check(b.date == TtProfile.daily_seed().trim_prefix("DAILY-") and b.mine != null and b.mine.score == gains[0].gained and b.solo.size() >= 1, "my entry %s" % b)
	c.request_daily("1999-01-01")
	await _until(func() -> bool: return "bad_date" in errors, "no such day")
	TtProfile.clear_last_bond()
	_check(TtProfile.last_bond().is_empty(), "shown")

	# The week: as often as one likes, in the same room.
	var weeks := []
	c.weekly_board.connect(func(w: Dictionary) -> void: weeks.append(w))
	gains.clear()
	c.leave_room()
	c.create_room_with("Seal", {"mode": "Weekly"})
	for i in 2:
		await _until(func() -> bool: return c.lobby().get("mode", "") == "Weekly", "a weekly lobby")
		c.set_ready(true)
		await _until(func() -> bool: return c.lobby().is_empty() and not c.view().is_empty(), "a weekly run")
		while c.view().room.t != "over":
			await _step()
		c.return_to_lobby()
	c.request_weekly()
	await _until(func() -> bool: return weeks.size() == 1, "the weekly board")
	var w := TtProfile.weekly()
	_check(weeks[0].week == w.week and weeks[0].mine.score == w.best_solo.score and w.attempts == 2 and w.best_party == null and gains.size() == 2, "my best %s" % w)
	c.request_weekly("2020-W01")
	await _until(func() -> bool: return "bad_week" in errors, "no such week")

## Any legal move, the lazier the better.
func _step() -> void:
	var v := c.view()
	if v.me.choice != null:
		c.choose(range(int(v.me.choice.min)))
	else:
		match str(v.room.t):
			"map": c.vote_node(v.map.options[0])
			"combat": c.end_turn()
			"event" when not v.room.done: c.pick_event_option(v.room.options.size() - 1)
			_: c.proceed()
	await create_timer(0.06).timeout

func _is_host(g: Dictionary) -> bool:
	return g.host == "Hosty"

func _until(done: Callable, what: String) -> void:
	var end := Time.get_ticks_msec() + 25000
	while not done.call():
		if Time.get_ticks_msec() > end:
			_fail("no sign of %s; games %s, errors %s" % [what, games, errors])
			await create_timer(60.0).timeout
		await process_frame
	print("ok   ", what)

func _check(ok: bool, what: String) -> void:
	if ok:
		print("ok   ", what)
	else:
		_fail(what)

func _done(words: String) -> void:
	c.disconnect_from_server()
	TtClient.forget_local_save()
	c.free()
	print(words)
	quit(0)

func _fail(what: String) -> void:
	printerr("FAILED: ", what)
	quit(1)
