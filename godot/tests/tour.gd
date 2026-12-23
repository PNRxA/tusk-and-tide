extends Node
## Plays whole runs through the real interface: clicks buttons, cards and map nodes like a person would.
##   xvfb-run -a godot --path godot res://tests/tour.tscn -- --profile=BOT --out=/tmp/dir [--class=Seal] [--runs=1] [--speed=4]
##       [--god=0] [--host [--party=2]] [--join=CODE] [--server=localhost:7811] [--codefile=path] [--max=600] [--menus] [--floors=12] [--again]
##       [--board]   after a daily run: look myself up on the leaderboard
##       [--nearby=NAME]   with --join: pick that host's game from the games nearby instead of typing a code
##       [--online]   with --host or --join=@: friends anywhere, by code (needs LILYPAD_SERVER)
##       [--back]   with those: whenever the connection ends, try again      [--remove=NAME:5]   the host keeps that player out from floor 5
##       [--mode=Daily|Weekly|Custom|Endless] [--rules=big_game,haunted] [--endless] [--loops=2]   rest at the gate after so many loops
##       [--loadout=1] [--story]   go for every meeting
##       [--seed=X] [--quick] [--film] [--social] [--each=2] [--until=act2] [--extinction]
##       [--cut=FILE --cuts=3]   break the line (see flaky.py) while a choice is open, answer into the void, and expect to be asked again
## Cards are played with mouse and keyboard; --quick sends the commands directly instead. --film also saves a
## strip of small pictures for everything unusual (phases, summons, burning cards...). To see the late game,
## start with TT_DEV_BOOST=hp=900,might=6 in the environment (debug builds only).
## --join=@ waits for the code that a --host copy writes to the code file.
## Saves a picture of every kind of screen it meets. Exits 0 when a run ended and the title came back.

const Shot := preload("res://tests/shot.gd")
const Hands := preload("res://tests/hands.gd")
const DRAMA := ["phase_changed", "summoned", "player_downed", "fled", "died", "status_changed", "card_moved", "card_added", "act_started", "council_decided", "story_advanced", "loop_started", "combat_won", "player_joined"]
var opt := {}
var shots := {}
var started := 0
var steps := 0
var last_key := ""
var stuck := 0
var hands: Hands
var _filming := false
var _film_n := 0
var _bosses := []
var _cuts := 0
var overlays := 0

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	get_tree().current_scene = null
	Engine.time_scale = float(opt.get("speed", "4"))
	hands = Hands.new(self, func(id: String, limit: int) -> void: await shoot(id, limit))
	hands.social = opt.has("social")
	if opt.has("film"):
		Game.updated.connect(_on_drama)
	_run.call_deferred()

func wait(t: float) -> void:
	await get_tree().create_timer(t).timeout

func shoot(id: String, limit := 0) -> void:
	var n := int(shots.get(id, 0))
	if n >= (limit if limit > 0 else int(opt.get("each", "2"))):
		return
	shots[id] = n + 1
	await Shot.save(self, "%s/%s_%d.png" % [opt.get("out", "user://"), id, n])

## Film rare moments: 24 small pictures over three seconds, joined into one file.
func _on_drama(events: Array, view: Dictionary) -> void:
	for e: Dictionary in events:
		if _filming or not e.e in DRAMA:
			continue
		var id: String = e.e
		match id:
			"status_changed":
				if not e.status in ["stunned", "high_tide", "burning", "venom"]: continue
				id += "_" + str(e.status)
			"card_moved":
				if e.to != "Exhaust": continue
				id = "exhaust"
			"player_joined":
				if view.room.t != "combat":
					continue
			"died", "summoned", "phase_changed":
				id += "_%s" % (view.room.combat.encounter if view.room.t == "combat" else "last")
		if int(shots.get("film_" + id, 0)) >= 1:
			continue
		shots["film_" + id] = 1
		_film(id.to_lower().replace(" ", "_").replace("'", ""))

func _film(id: String) -> void:
	_filming = true
	var sheet := Image.create(320 * 4, 180 * 6, false, Image.FORMAT_RGB8)
	for i in 24:
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		img.convert(Image.FORMAT_RGB8)
		img.resize(320, 180, Image.INTERPOLATE_BILINEAR)
		sheet.blit_rect(img, Rect2i(0, 0, 320, 180), Vector2i(i % 4 * 320, i / 4 * 180))
		await wait(0.13)
	sheet.save_png("%s/film_%s.png" % [opt.get("out", "user://"), id])
	_filming = false

func find_button(root: Node, text: String) -> BaseButton:
	for c in root.find_children("*", "Button", true, false):
		var b := c as Button
		if b.is_visible_in_tree() and not b.disabled and (b.text == text or b.text.begins_with(text)):
			return b
	return null

func press(text: String) -> bool:
	var root: Node = Ui.modals.back() if Ui.has_popup() else get_tree().current_scene
	var b := find_button(root, text)
	if b == null:
		return false
	await Shot.click(self, b.get_global_rect().get_center())
	return true

func press_c(c: Variant) -> void:
	if c is Control and is_instance_valid(c):
		await Shot.click(self, c.get_global_rect().get_center())

## A part of the room on screen, or null when the party has moved on in the meantime.
func part(name_: String, child := -1) -> Variant:
	var r: Variant = get_tree().current_scene.get("room") if get_tree().current_scene else null
	var c: Variant = r.get(name_) if r else null
	if child < 0 or c == null:
		return c
	return c.get_child(child) if child < c.get_child_count() else null

func fail(why: String) -> void:
	printerr("TOUR FAILED: ", why)
	await shoot("failed")
	Audio.quit_game(1)

func _run() -> void:
	TtProfile.set_player_name(str(opt.get("name", "Bot")))
	TtProfile.set_setting("seen_howto", true)
	if opt.has("quick"):
		# Nobody is there to read them.
		TtProfile.set_setting("hints_seen", Hints.ALL.keys())
	if opt.has("server"):
		TtProfile.set_setting("server", opt.server)
	elif not Net.has_server() and not opt.has("daily") and not opt.has("lan"):
		TtProfile.set_setting("server", Net.DEFAULT_SERVER)
	if not opt.has("join") and not opt.has("keep"):
		TtClient.forget_local_save()
	Router.go("title", {}, true)
	await wait(1.5)
	await shoot("title")
	if opt.has("menus"):
		await _menus()
		return
	var via := str(opt.get("via", ""))
	if via in ["Continue", "Rejoin"]:
		if not await press(via):
			await fail("no " + via)
			return
		var t := 0
		while Router.current == "title" and t < 60:
			t += 1
			await wait(0.25)
		await wait(1.5)
		await shoot(via.to_lower())
		if Router.current == "run":
			await _climb()
			return
	elif via != "":
		await press("Play Together")
		await wait(0.6)
		await press(via)
		if via == "Browse Rooms":
			await wait(2.5)
			await shoot("browser")
			await press_c(get_tree().current_scene._list.get_child(0))
	elif opt.has("host") or opt.has("join"):
		await press("Play Together")
		await wait(0.6)
		if opt.has("host"):
			await press("Host Game")
			await wait(0.5)
			await shoot("host_dialog")
			if opt.has("seed"):
				(Ui.modals.back() as HostDialog)._seed.text = opt.seed
			if opt.has("lan"):
				await press("Same network")
			elif opt.has("online"):
				await press("With a code")
			else:
				await press("Game server")
			if opt.has("public"):
				await press("Show in the public")
			if opt.has("mode"):
				await press("Climb")
				await wait(0.4)
				await _way(str(opt.mode))
				await wait(0.4)
			await shoot("host_dialog_set")
			await press("Open the room")
		else:
			var code: String = opt.join
			if opt.has("nearby"):
				await _nearby()
				code = ""
			while code == "@":
				await wait(0.5)
				var f := FileAccess.open(str(opt.get("codefile", "/tmp/tt_room_code")), FileAccess.READ)
				if f:
					code = f.get_as_text().strip_edges()
					code = code if code != "" else "@"
			if code != "":
				await press("Join with Code" if opt.has("online") else "Join a Game")
				await wait(0.5)
			if opt.has("address"):
				var d: JoinDialog = Ui.modals.back()
				d._where.select(1)
				d._where.item_selected.emit(1)
				d._addr.text = opt.address
				d._code.grab_focus()
			for ch in code:
				var e := InputEventKey.new()
				e.unicode = ch.unicode_at(0)
				e.keycode = OS.find_keycode_from_string(ch)
				e.pressed = true
				Input.parse_input_event(e)
				await get_tree().process_frame
				e = e.duplicate()
				e.pressed = false
				Input.parse_input_event(e)
				await get_tree().process_frame
			if code != "":
				await wait(0.3)
				await shoot("join_dialog")
				if opt.has("online"):
					await press_c((Ui.modals.back() as CodeDialog)._heads[opt.get("class", "Dino")])
					await press("Join")
					await wait(0.2)
					await shoot("join_connecting")
				else:
					await press("Next")
	else:
		if opt.has("daily"):
			opt.mode = "Daily"
		if opt.has("mode"):
			await press("Other Climbs")
			await wait(0.6)
			await shoot("mode_picker")
			await _way(str(opt.mode))
		else:
			await press("Play Solo")
	await wait(0.5)
	if Ui.has_popup() and Ui.modals.back() is SeatDialog:
		await shoot("seat_dialog")
		await press("Give it up")
	await wait(2.0)
	for i in 60:
		if opt.has("online") and Router.current == "title":
			await wait(0.5)
	if opt.has("online") and opt.has("join") and Router.current == "run":
		await _climb()	# they had set out already
		return
	if Router.current != "lobby":
		await fail("no lobby, at " + Router.current)
		return
	await press_c(get_tree().current_scene._tabs[opt.get("class", "Dino")])
	await wait(0.6)
	if opt.has("loadout"):
		await press("Loadout")
		await wait(0.5)
		var d := Ui.modals.back() as LoadoutPicker
		if d == null:
			await fail("no loadouts")
			return
		await press_c(d._tabs[int(opt.loadout)])
		await wait(0.4)
		await shoot("loadouts")
		if d._pick.disabled:
			await press("Back")
		else:
			await press_c(d._pick)
		await wait(0.4)
	if opt.get("mode", "") == "Custom" and not opt.has("join") and not await _rules():
		return
	await shoot("lobby")
	if opt.has("seed") and is_instance_valid(get_tree().current_scene._seed):
		get_tree().current_scene._seed.text = opt.seed
	if opt.has("host"):
		await wait(1.0)
		var f := FileAccess.open(str(opt.get("codefile", "/tmp/tt_room_code")), FileAccess.WRITE)
		while opt.has("online") and Online.code() == "":
			await wait(0.5)
		f.store_string(Online.code() if opt.has("online") else str(Client.room_code()))
		f.close()
		while Game.lobby.get("players", []).size() < int(opt.get("party", "2")):
			await wait(0.5)
		await wait(1.0)
		await shoot("lobby_full")
	if not await press("Set out") and not await press("Join") and not await press("Find a party") and not await press("Ready!"):
		await fail("no start button")
		return
	while Router.current == "lobby":
		await wait(1.0)
		if Router.current == "lobby" and not Ui.has_popup():
			await press("Ready!")
	await wait(1.0)
	await _climb()

## One card of the mode picker.
func _way(id: String) -> void:
	var d := Ui.modals.back() as ModePicker
	if d == null or not ModePicker.open(id):
		await fail("no way to climb " + id)
		return
	await press_c(d._cards[id])

## Pick the rules of a Custom climb, by clicking on them.
func _rules() -> bool:
	if not await press("Choose the rules"):
		await fail("no rules to choose")
		return false
	await wait(0.5)
	var d := Ui.modals.back() as RulePicker
	d._scroll.follow_focus = true
	for id in str(opt.get("rules", "")).split(",", false):
		if not d._items.has(id):
			await fail("no rule " + id)
			return false
		if id in d._picked:
			continue
		d._scroll.ensure_control_visible(d._items[id])
		await wait(0.15)
		await press_c(d._items[id])
	if opt.has("endless") and not d._loop.button_pressed:
		await press_c(d._loop)
	if opt.has("seed"):
		d._seed.text = opt.seed
	await wait(0.3)
	await shoot("rules")
	await press("Done")
	await wait(0.8)
	return true

## Wait until somebody's game (--nearby=NAME) turns up in the list, and click it.
func _nearby() -> void:
	await press("Join a Game")
	for i in 240:
		await wait(0.5)
		var d := Ui.modals.back() as JoinDialog
		for b in d._near.get_children() if d else []:
			if b is Button and not b.disabled and b.find_children("*", "Label", true, false)[0].text.begins_with(str(opt.nearby)):
				await shoot("nearby")
				await press_c(b)
				return
	await fail("nobody nearby")

func _climb() -> void:
	while steps < int(opt.get("max", "3000")):
		steps += 1
		if Router.current == "run" and not Game.view.is_empty() and not Router.busy:
			if await _step():
				break
		elif opt.has("online") and Router.current == "title" and not Router.busy and Ui.has_popup() and Ui.modals.back() is ConfirmDialog:
			if not await _ended():
				break
		else:
			await wait(0.4)
	print("steps: %d, cards: %d, turns: %d, misses: %d, target gone: %d, answer: %s" % [steps, hands.plays, hands.turns, hands.misses, hands.beaten, hands.latency_text()])
	print("bosses: ", _bosses, ", choices in fights: ", overlays, ", cuts: ", _cuts)
	await wait(1.0)
	if Router.current != "title":
		await fail("ended at %s" % Router.current)
		return
	await shoot("title_after")
	if opt.has("board"):
		await press("Other Climbs")
		await wait(0.6)
		await _way(str(opt.get("mode", "Daily")))
		await wait(1.5)
		await press("Leaderboard")
		await wait(2.5)
		await shoot("board")
		var s := get_tree().current_scene
		if Router.current != "leaderboard" or s._board.is_empty() or s._board.mine == null:
			await fail("not on the leaderboard")
			return
	print("TOUR OK")
	Audio.quit_game(0)

## The game by code is over for us. Whether we go back in.
func _ended() -> bool:
	await wait(0.6)
	var d := Ui.modals.back() as ConfirmDialog
	var why := " ".join(d.find_children("*", "RichTextLabel", true, false).map(func(l: RichTextLabel) -> String: return l.get_parsed_text()))
	var again: Button = null
	for b: Button in d.find_children("*", "Button", true, false):
		if b.text == "Try again":
			again = b
	print("ended: ", why, " (can try again)" if again else "", " with ", Net.code)
	await shoot("ended")
	if again == null or not opt.has("back"):
		Ui.close_all()
		return false
	await press_c(again)
	for i in 80:
		await wait(0.5)
		if Router.current == "run":
			print("back in, at floor %d as player %d" % [Game.view.floor, Game.my_id()])
			await shoot("back_in")
			return true
		var c: Modal = Ui.modals.back() if Ui.has_popup() else null
		if c is CodeDialog and c._state == "typing":
			print("not yet: ", c._note.text)
			await press("Join")
	return false

## Send a player away for good, the way a host does: through the menu.
func _remove(who: String) -> void:
	for p: Dictionary in Game.view.players:
		if p.name == who:
			get_tree().current_scene.show_menu()
			await wait(0.4)
			await press("Friends Online")
			await wait(0.6)
			await shoot("remove_guests")
			for b: Button in Ui.modals.back()._list.find_children("*", "Button", true, false):
				if b.get_parent().find_children("*", "Label", true, false).any(func(l: Label) -> bool: return l.text == who):
					await press_c(b)
					break
			await wait(0.4)
			await shoot("remove_dialog")
			await press("Keep out")
			await wait(3.0)
			await shoot("removed")
			print("kept out: ", who, ", the code is now ", Online.code())
			Ui.close_all()

## Every page of every menu, by clicking through it.
func _menus() -> void:
	await press("How to Play")
	for i in 5:
		await wait(0.8)
		await shoot("howto%d" % i)
		if not await press("Next"):
			break
	Ui.close_all()
	await wait(0.4)
	await press("Settings")
	for t in ["Sound", "Display", "Play", "Online", "Account"]:
		await wait(0.4)
		if not await press(t):
			await fail("no settings tab " + t)
			return
		await wait(0.4)
		await shoot("settings_" + t.to_lower())
	await press("Done")
	await wait(0.6)
	for e in [["Compendium", ["Relics", "Potions", "Bestiary", "Glossary", "Cards", "Marlow", "Pip", "Kite", "Hilda", "Duo", "Neutral", "All", "Upgraded"]],
			["Profile", ["Runs", "Achievements", "Climbers"]], ["Credits", []]]:
		if not await press(e[0]):
			await fail("no way to " + e[0])
			return
		await wait(1.5)
		await shoot(e[0].to_lower())
		for t in e[1]:
			await press(t)
			await wait(1.0)
			await shoot("%s_%s" % [e[0].to_lower(), t.to_lower()])
			if t == "Leaderboard":
				await press("Back")
				await wait(1.5)
		await press("Back")
		await wait(1.5)
		if Router.current != "title":
			await fail("no way back from " + e[0])
			return
	for id: String in MenuKit.MODES:
		if not ModePicker.open(id):
			continue
		await press("Other Climbs")
		await wait(0.8)
		await shoot("mode_picker")
		await _way(id)
		await wait(1.5)
		await shoot("select_" + id.to_lower())
		if id in ["Daily", "Weekly"]:
			await press("Leaderboard")
			await wait(1.5)
			await shoot("board_" + id.to_lower())
			await press("Back")
			await wait(1.5)
		await press("Back")
		await wait(1.5)
		if Router.current != "title":
			await fail("no way back from " + id)
			return
	await press("Play Together")
	await wait(0.5)
	await press("Browse Rooms")
	await wait(3.0)
	await shoot("browser")
	await press("Back")
	await wait(1.5)
	print("TOUR OK")
	Audio.quit_game(0)

## Frame time, and whether anything piles up. Under a software renderer the drawing dominates; run --headless to see the scripts alone.
var _perf_floor := -1
var _perf := []
func _measure(v: Dictionary) -> void:
	_perf.append(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0)
	if int(v.floor) == _perf_floor:
		return
	_perf_floor = int(v.floor)
	_perf.sort()
	print("PERF floor %d: frame %.1f ms median, %.1f ms worst of %d; %d objects, %d nodes, %d orphans, %d resources, %.1f MB" % [v.floor, _perf[_perf.size() / 2], _perf[-1], _perf.size(),
		Performance.get_monitor(Performance.OBJECT_COUNT), Performance.get_monitor(Performance.OBJECT_NODE_COUNT), Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT),
		Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT), Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0])
	_perf.clear()

func _step() -> bool:
	var v: Dictionary = Game.view
	if opt.has("online") and Client.state() == "reconnecting":
		await wait(0.5)	# how that ends is not for us to say
		return false
	if opt.has("perf"):
		_measure(v)
	var key := JSON.stringify([v.room.t, v.map.at, v.map.votes, v.me, v.room, v.players]).md5_text()
	stuck = stuck + 1 if key == last_key else 0
	last_key = key
	if stuck > 60 and not opt.has("host") and not opt.has("join") or stuck > 400:
		await fail("stuck in " + str(v.room.t))
		return true
	v = Game.view
	var run := get_tree().current_scene
	if run == null or run.get("_pumping") or run.room == null:
		await wait(0.2)
		return false
	if opt.get("until", "") == "act%d" % v.act:
		await shoot("until")
		return await _stop_early()
	# The curtain may still be between two rooms.
	if run.room_type != str(v.room.t):
		await wait(0.2)
		return false
	var mine := Game.player(v.me.id)
	if opt.has("remove") and int(v.floor) >= int(str(opt.remove).get_slice(":", 1)) and not Ui.has_popup():
		var who := str(opt.remove).get_slice(":", 0)
		opt.erase("remove")
		await _remove(who)
		return false
	if v.me.choice != null:
		await wait(0.9)
		if not Ui.has_popup():
			return false
		var picture := "choice_" + ("card" if v.me.choice.options.size() <= 5 else "deck") + ("_relic" if v.me.choice.options[0].t == "relic" else "")
		await shoot(picture)
		var d: Modal = Ui.modals.back()
		if not d is ChoiceDialog and not d is ChoiceOverlay:
			return false
		if d is ChoiceOverlay:
			overlays += 1
			await shoot("choice_in_fight", 3)
		var breaking: bool = opt.has("cut") and _cuts < int(opt.get("cuts", "3"))
		if breaking:
			_cuts += 1
			_line("hold")
			await wait(0.3)
		var n := maxi(1, int(v.me.choice.min))
		for i in mini(n, d._items.size()):
			if is_instance_valid(d):	# the party may have moved on
				await press_c(d._items[i])
		await wait(0.5)
		if is_instance_valid(d) and Ui.modals.has(d):
			await shoot(picture + "_picked")
			if d._ok.visible and not d._ok.disabled:
				await press_c(d._ok)
		await wait(0.4)
		if breaking:
			return await _broken_line(v)
		return false
	if Ui.has_popup() and Ui.modals.back() is EndingScreen:
		await _ending(Ui.modals.back())
		return false
	if Ui.has_popup():
		await shoot("popup")
		Ui.close_all()
		await wait(0.2)
		return false
	match str(v.room.t):
		"map":
			await wait(1.2)
			if not mine.ready:
				await shoot("map")
				var want: Array = v.map.options.duplicate()
				# See every kind of room.
				want.sort_custom(func(a: int, b: int) -> bool: return _taste(v, a) > _taste(v, b))
				var spots: Variant = part("_spots")
				if spots:
					await press_c(spots.get(int(want[0])))
			await wait(0.5)
		"combat":
			await _fight(v)
		"rewards":
			await wait(0.6)
			# A relic may forbid potions; then a second try is no use either.
			var next: int = v.room.rewards.find_custom(func(r: Dictionary) -> bool: return r.t != "potion" or v.me.potions.has(null) and stuck < 3)
			if mine.ready:
				await wait(0.5)
			elif next >= 0:
				await shoot("rewards")
				await press_c(part("_list", next))
				await wait(0.4)
			else:
				await shoot("rewards_empty")
				await press_c(part("_done"))
		"shop":
			await wait(1.0)
			await shoot("shop")
			if mine.ready:
				return false
			for i in v.room.items.size():
				var it: Dictionary = v.room.items[i]
				if not it.sold and int(it.price) <= int(mine.gold) and (it.item.t != "potion" or v.me.potions.has(null)):
					if run.room.has_method("_buy"):
						run.room._buy(i, Vector2(300, 200))
					await wait(0.6)
					await shoot("shop_bought")
					return false
			await press_c(part("_done"))
		"rest":
			await wait(0.8)
			await shoot("rest" if not v.room.taken else "rest_done")
			if mine.ready:
				return false
			if v.room.taken:
				await press_c(part("_done"))
			else:
				var pick := 0 if float(mine.hp) / mine.max_hp < 0.6 else 1
				if not v.room.actions[pick].enabled:
					pick = v.room.actions.find_custom(func(a: Dictionary) -> bool: return a.enabled)
				if pick < 0:
					await press_c(part("_done"))
					return false
				await press_c(part("_row", pick))
			await wait(0.4)
		"event":
			await wait(0.5)
			if part("_writing"):
				await wait(1.0 if v.room.get("chapter") != null else 0.0)
				if v.room.get("chapter") != null:
					await shoot("chapter_telling")
				await Shot.click(self, Vector2(320, 300))
				await wait(0.4)
			if v.room.get("council") != null:
				await shoot("council_%s_%s" % [v.room.council.kind, "done" if v.room.done else ("mine" if v.room.council.mine != null else "open")])
				if v.room.council.mine != null and not v.room.done:
					return false
			await shoot("blessing" if int(v.floor) == 0 else ("event_%s_" % v.room.id) + ("p%d" % v.room.text.hash() if not v.room.done else "done"), 1)
			if mine.ready:
				return false
			if v.room.done:
				await press_c(part("_done"))
			else:
				var open := range(v.room.options.size()).filter(func(i: int) -> bool: return v.room.options[i].enabled)
				if not open.is_empty():
					await press_c(part("_options", open[randi() % open.size()] if int(v.floor) > 0 else open[0]))
			await wait(0.4)
		"treasure":
			await wait(0.8)
			await shoot("treasure" if not v.room.opened else "treasure_open")
			if mine.ready:
				return false
			await press_c(part("_chest") if not v.room.opened else part("_done"))
			await wait(1.5)
		"toll":
			await wait(1.2)
			await shoot("toll", 3)
			print("gate to loop ", v.room.next)
			if int(v.room.next) > int(opt.get("loops", "1")):
				if v.room.rest.any(func(id: Variant) -> bool: return Game.is_me(int(id))):
					return false
				await press_c(part("_rest"))
				await wait(0.6)
				if Ui.has_popup():
					await press("Rest")
			elif not v.room.votes.any(func(e: Array) -> bool: return Game.is_me(int(e[0]))):
				await press_c(part("_row", 0))
			await wait(0.8)
		"over":
			if int(v.get("loop", 0)) < int(opt.get("loops", "0")):
				await fail("the climb ended in loop %d, before loop %s" % [int(v.get("loop", 0)), opt.loops])
				await wait(60.0)
				return false
			for i in 20:
				await wait(0.5)
				if Ui.has_popup() and Ui.modals.back() is EndingScreen:
					break
			while Ui.has_popup() and Ui.modals.back() is EndingScreen:
				await _ending(Ui.modals.back())
				await wait(3.0)
			await shoot("over")
			# The Bond dialog comes after the bar has run, and takes its time.
			var quiet := 0
			for i in 160:
				quiet = 0 if Ui.has_popup() else quiet + 1
				if quiet > 8:
					break
				await wait(0.5)
				if not Ui.has_popup():
					continue
				if find_button(Ui.modals.back(), "Wonderful"):
					await shoot("bond_up")
					await press("Wonderful")
					await wait(0.5)
					await shoot("over_bond")
			if opt.has("again") and started == 0:
				started = 1
				await press("Climb Again")
				await wait(2.0)
				await shoot("lobby_again")
				if not await press("Set out"):
					await press("Ready!")
				await wait(2.0)
				return false
			await press("Back to Title")
			await wait(1.0)
			return true
	return false

## Read an ending to its last page.
func _ending(d: EndingScreen) -> void:
	print("ENDING ", d._after.get("name"))
	for i in 40:
		if not is_instance_valid(d) or not Ui.modals.has(d):
			break
		if d._at >= 0 and not d._text.writing and not d._naming:
			await shoot("ending_%s_%d" % [d._after.id, d._at], 1)
		if d._at >= 0 and not d._naming:
			await Shot.click(self, Vector2(320, 300))
		elif d._naming:
			await shoot("ending_title", 1)
		await wait(0.5)

func _line(mode: String) -> void:
	var f := FileAccess.open(opt.cut, FileAccess.WRITE)
	f.store_string(mode)
	f.close()

## The answer went into the void. Once the line is back the question has to be, too, unless the server answered for me.
func _broken_line(before: Dictionary) -> bool:
	print("CUT %d in %s: %s, dialog gone: %s" % [_cuts, before.room.t, before.me.choice.prompt, not Ui.has_popup()])
	_line("cut")
	var t := 0
	while Client.state() != "reconnecting" and t < 200:
		t += 1
		await wait(0.1)
	await wait(1.0)
	await shoot("cut")
	_line("")
	t = 0
	while Client.state() != "online" and t < 600:
		t += 1
		await wait(0.1)
	await wait(2.0)
	await shoot("cut_back")
	# It may come back in the middle of a fight that is just opening.
	t = 0
	while not Ui.has_popup() and Game.view.get("me", {}).get("choice") != null and t < 100:
		t += 1
		await wait(0.1)
	var now: Variant = Game.view.get("me", {}).get("choice")
	print("BACK %s in %s, choice open: %s, dialog: %s" % [Client.state(), Game.view.get("room", {}).get("t"), now != null, Ui.has_popup()])
	if now != null and not Ui.has_popup():
		await fail("not asked again")
		return true
	return false

func _stop_early() -> bool:
	Client.disconnect_from_server()
	Game.view = {}
	Router.go("title")
	await wait(1.5)
	return true

func _taste(v: Dictionary, id: int) -> int:
	if opt.has("story"):
		for n in v.map.nodes:
			if int(n.id) == id:
				return int({"event": 9, "rest": 5, "treasure": 4, "shop": 3, "combat": 2}.get(n.kind, 0))
	for n in v.map.nodes:
		if int(n.id) == id:
			return int({"shop": 5, "rest": 4, "event": 3, "treasure": 6, "combat": 1, "elite": 0, "boss": 0}[n.kind]) - 4 * int(shots.get({"rest": "rest_done"}.get(n.kind, n.kind), 0)) / 2
	return 0

func _fight(v: Dictionary) -> void:
	var c: Dictionary = v.room.combat
	if c.side != "players":
		await wait(0.2)
		return
	var foes: Array = c.enemies.filter(func(e: Dictionary) -> bool: return e.alive)
	var mine: Dictionary = {}
	for a: Dictionary in c.allies:
		if int(a.id) == int(c.me):
			mine = a
	var tag: String = {"Boss": "boss_", "Elite": "elite_"}.get(c.tier, "fight_") + str(c.encounter).to_lower().replace(" ", "_").replace("'", "")
	if c.tier == "Boss" and not _bosses.has(c.encounter):
		_bosses.append(c.encounter)
		print("boss: ", c.encounter, " hp ", mine.get("hp"))
		await wait(1.0)
	if int(c.turn) == 1:
		await shoot(tag, 1)
	elif int(c.turn) == 3:
		await shoot(tag + "_later", 1)
	if mine.is_empty() or not mine.alive or foes.is_empty() or mine.ready:
		await wait(0.3)
		return
	# Time to lose: the ending has to be seen too.
	if int(v.floor) > int(opt.get("floors", "9999" if opt.has("loops") else "99")):
		Client.end_turn()
		await wait(0.4)
		return
	if not opt.has("quick"):
		await hands.act(get_tree().current_scene)
		return
	foes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.hp + a.block < b.hp + b.block)
	var threat := 0
	for f: Dictionary in foes:
		if f.intent != null and f.intent.damage != null:
			threat += int(f.intent.damage) * int(f.intent.times)
	var best := {}
	var score := -1
	for card: Dictionary in c.hand:
		if not card.playable:
			continue
		var s := int(card.cost) * 2 + int(card.rarity in ["Rare", "Uncommon"])
		s += 9 if card.kind == "Power" else 0
		s += 7 if card.kind == "Skill" and threat > int(mine.block) + 3 else (3 if card.kind == "Attack" else 0)
		if s > score:
			score = s
			best = card
	if best.is_empty():
		Client.end_turn()
		await wait(0.4)
		return
	var to := -1
	match str(best.targeting):
		"Enemy": to = int(foes[0].id)
		"Player": to = int(c.me)
		"Ally":
			for a: Dictionary in c.allies:
				if int(a.id) != int(c.me) and a.alive:
					to = int(a.id)
			if to < 0:
				Client.end_turn()
				await wait(0.4)
				return
	Client.play_card(best.uid, to)
	await wait(0.25)
