extends SceneTree
## Headless check of the extension: local server, room, run, reconnect, profile.
##   godot --headless --path godot -s tests/smoke.gd -- --profile=SMOKE
## Exits 0 on success.

var client: TtClient
var step := "start"
var updates := 0
var code := ""

func _initialize() -> void:
	create_timer(30.0).timeout.connect(func(): _fail("timed out"))
	_run.call_deferred()

func _run() -> void:
	_check(TtProfile.data_path().ends_with("profiles/SMOKE"), "run me with -- --profile=SMOKE")
	TtProfile.reset_progress()
	_check(TtProfile.set_player_name("  [b]Pip[/b] ") == "bPip/b", "names are cleaned")
	TtProfile.set_setting("volume", {"music": 0.5, "sfx": 3, "tags": PackedStringArray(["a"])})
	var v: Dictionary = TtProfile.setting("volume", {})
	_check(v.music == 0.5 and typeof(v.sfx) == TYPE_INT and v.tags == ["a"], "settings round-trip")
	_check(TtProfile.setting("nope", 7) == 7, "setting default")
	_check(TtProfile.achievements().size() >= 30, "achievements listed")
	_check(TtProfile.max_extinction("dino") == 0, "extinction starts locked")
	_check(TtClient.escape_bbcode("[b]hi") == "[lb]b]hi", "bbcode is escaped")
	if OS.get_name() == "Linux":
		# What the system sends when a connection is written to that the other side has closed. It ends the whole game unless it is ignored.
		OS.execute("kill", ["-PIPE", str(OS.get_process_id())])
	_check_content()
	_check_modes()
	TtClient.delete_local_save()
	_check(TtClient.local_save().is_empty(), "no save left")

	client = TtClient.new()
	client.connected.connect(func(id, resumed): print("connected as %d, resumed=%s" % [id, resumed]))
	client.error.connect(func(c, m): _fail("error signal: %s: %s" % [c, m]))
	client.disconnected.connect(func(c, m): _fail("disconnected: %s: %s" % [c, m]))
	client.lobby_updated.connect(func(l): print("lobby ", l.code, " players=", l.players.size()))
	client.game_updated.connect(_on_game)
	root.add_child(client)
	_check(client.play_solo("Hyrax", 0, "SMOKE"), "local server starts")

func _on_game(events: Array, view: Dictionary) -> void:
	updates += 1
	if step == "start":
		print("events: ", events.map(func(e): return e.e))
		print("view keys: ", view.keys())
		print("room: ", view.room.t, "  deck: ", view.me.deck.size(), "  map nodes: ", view.map.nodes.size())
		_check(typeof(view.floor) == TYPE_INT and typeof(view.me.id) == TYPE_INT, "integers stay integers")
		_check(view.me.id == client.player_id(), "my id")
		_check(client.view() == view and client.lobby().is_empty(), "cached view")
		_check(TtProfile.seen("cards").size() > 0, "cards discovered")
		code = view.code
		step = "play"
	if step == "play":
		# Calling back into the client from inside its own signal must work.
		if updates > 12:
			step = "saved"
			_restart.call_deferred()
		else:
			_act(view)
	elif step == "resumed":
		_check(view.code == code, "same run after a restart")
		step = "lan"
		_lan.call_deferred()
	elif step == "lan":
		_check(client.is_lan() and view.code == code, "same run on LAN")
		print("LAN address: ", client.lan_address(), "  ping: ", client.latency_ms(), " ms")
		_finish.call_deferred()

## The dullest possible player.
func _act(view: Dictionary) -> void:
	if view.me.choice != null:
		client.choose(range(view.me.choice.min))
		return
	match view.room.t:
		"map":
			client.vote_node(view.map.options[0])
		"combat":
			for card in view.room.combat.hand:
				if card.playable and card.targeting in ["None", "Enemy"]:
					var foes = view.room.combat.enemies.filter(func(e): return e.alive)
					client.play_card(card.uid, foes[0].id if card.targeting == "Enemy" else -1)
					return
			client.end_turn()
		"event" when not view.room.done and not view.room.options.is_empty():
			client.pick_event_option(view.room.options.size() - 1)
		_:
			client.proceed()

func _restart() -> void:
	client.disconnect_from_server()
	_check(client.state() == "offline", "offline after closing")
	var save := TtClient.local_save()
	print("save: ", save)
	_check(save.get("code") == code, "the run was saved")
	step = "resumed"
	_check(client.start_local(), "local server starts again")

func _lan() -> void:
	_check(client.set_lan(true), "opens to LAN")

func _finish() -> void:
	client.disconnect_from_server()
	TtClient.delete_local_save()
	print("SMOKE OK")
	quit(0)

func _check_content() -> void:
	for section in ["cards", "relics", "potions", "enemies", "statuses", "keywords", "events", "modifiers", "loadouts", "stories"]:
		var all := TtContent.all(section)
		_check(all.size() > 0 and all.size() == TtContent.count(section), section + " listed")
		print(section, ": ", all.size())
	_check(TtContent.find("cards", "bite").base.name == "Bite", "find a card")
	_check(TtContent.find("relics", "amber_heart").relic.text != "", "find a relic")
	_check(TtContent.find("enemies", "compy").moves.size() > 0, "find an enemy")
	_check(TtContent.find("cards", "nope").is_empty(), "unknown card")

func _check_modes() -> void:
	_check(TtProfile.mode_allowed("Weekly") and not TtProfile.mode_allowed("Endless") and not TtProfile.mode_allowed("Chess"), "modes")
	_check(not TtProfile.endless().open and TtProfile.endless().opened_by == null and TtProfile.custom().runs == 0, "no records yet")
	var w := TtProfile.weekly()
	_check(w.seed == "WEEKLY-" + str(w.week) and w.modifiers.size() > 0 and w.modifiers[0].text != "" and w.attempts == 0 and w.best_solo == null, "this week %s" % w)
	_check(w.ends_at > Time.get_unix_time_from_system() and TtProfile.weekly(w.week) == w and TtProfile.weekly("../x").is_empty(), "weeks")
	var some: Array = w.modifiers.map(func(m: Dictionary) -> String: return m.id)
	_check(TtProfile.legal_modifiers(some + ["nope"] + some) == some and TtProfile.score_pct(some) > 0 and TtProfile.score_pct([]) == 100, "a picker")
	TtProfile.set_custom_rules({"modifiers": some + ["nope"], "extinction": 99, "endless": true})
	_check(TtProfile.custom_rules() == {"modifiers": some, "extinction": 15, "endless": true}, "rules last picked %s" % TtProfile.custom_rules())
	for hero in ["Dino", "Seal", "Hyrax", "Ptero", "Mammoth"]:
		var all := TtProfile.loadouts(hero)
		_check(all.size() >= 1 and all[0].unlocked and all[0].chosen and all[0].deck.size() >= 10 and all[0].hp > 0 and all[0].relic.name != "", "loadouts of " + hero)
		_check(TtProfile.loadout(hero) == all[0].id and TtProfile.set_loadout(hero, all[0].id) and not TtProfile.set_loadout(hero, "nope"), "a choice for " + hero)
		var s := TtProfile.story(hero)
		_check(s["class"] == hero and s.name != "" and s.chapter == 0 and s.chapters == 5 and s.title == "" and s.keepsake == "" and s.keepsake_on and not s.alt_open, "story %s" % s)
		_check(not TtProfile.set_alt(hero, true) and not TtProfile.story(hero).alt, "no other colours yet")
		TtProfile.set_keepsake(hero, false)
		_check(not TtProfile.story(hero).keepsake_on, "left at home")
		TtProfile.set_keepsake(hero, true)
		var j := TtProfile.journal(hero)
		_check(j.size() == 5 and j.all(func(e: Dictionary) -> bool: return e.name != "" and not e.done and e.pages.is_empty()), "an empty journal %s" % [j])
	_check(not TtProfile.morning().open and TtProfile.morning().pages.is_empty() and TtProfile.morning().told == 0, "no morning yet")

func _check(ok: bool, what: String) -> void:
	if not ok:
		_fail(what)

func _fail(why: String) -> void:
	printerr("SMOKE FAILED at '%s': %s" % [step, why])
	quit(1)
