extends Node
## Things that went wrong once, tried again through the real interface with recorded views and synthetic input.
##   xvfb-run -a godot --path godot res://tests/regress.tscn -- --profile=REGRESS --out=/tmp/dir [--only=name,name] [--like=climb]
## Exits 0 when every scenario passed.

const Shot := preload("res://tests/shot.gd")

var opt := {}
var failed := 0
var errors := []
## Set at the end of every scenario: a script error ends one early.
var _done := false

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	get_tree().current_scene = null
	Client.error.connect(func(code: String, _m: String) -> void: errors.append(code))
	_run.call_deferred()

func _run() -> void:
	TtProfile.set_player_name("Regress")
	TtProfile.set_setting("seen_howto", true)
	TtProfile.set_setting("hints_seen", Hints.ALL.keys())
	for m in get_method_list():
		var n: String = m.name
		if n.begins_with("test_") and _wanted(n.trim_prefix("test_")):
			print("- ", n.trim_prefix("test_"))
			errors.clear()
			_done = false
			await call(n)
			check(_done, "it broke off")
			Ui.close_all()
			await wait(0.1)
	print("REGRESS OK" if failed == 0 else "REGRESS FAILED: %d" % failed)
	Audio.quit_game(mini(failed, 1))

func _wanted(n: String) -> bool:
	if opt.has("like"):
		return n.begins_with(str(opt.like))
	return not opt.has("only") or n in str(opt.only).split(",")

func check(ok: bool, what: String) -> void:
	if not ok:
		failed += 1
		printerr("  FAILED: ", what)

func wait(t: float) -> void:
	await get_tree().create_timer(t).timeout

func shoot(id: String) -> void:
	await Shot.save(self, "%s/%s.png" % [opt.get("out", "user://"), id])

func key(code: Key) -> void:
	await Shot.key(self, code)
	await wait(0.05)

func pad(b: JoyButton) -> void:
	for down in [true, false]:
		var j := InputEventJoypadButton.new()
		j.button_index = b
		j.pressed = down
		Input.parse_input_event(j)
		await get_tree().process_frame
		await get_tree().process_frame
	await wait(0.05)

## The run screen showing a recorded view.
func run_with(name_: String, change := Callable()) -> Control:
	var f := Shot.fixture(name_)
	if change.is_valid():
		change.call(f.view)
	Router.current = ""
	Game.view = f.view
	Router.go("run", {}, true)
	await Router.changed
	await wait(1.2)
	return get_tree().current_scene

func again(change := Callable()) -> void:
	var v := Game.view.duplicate(true)
	if change.is_valid():
		change.call(v)
	Game.inject([], v)
	await wait(0.1)

func press(text: String) -> bool:
	var root: Node = Ui.modals.back() if Ui.has_popup() else get_tree().current_scene
	for b: Button in root.find_children("*", "Button", true, false):
		if b.is_visible_in_tree() and not b.disabled and b.text.begins_with(text):
			await Shot.click(self, b.get_global_rect().get_center())
			await wait(0.1)
			return true
	check(false, "no button " + text)
	return false

# ------------------------------------------------------------------ choices

## Every item can be reached, picked and confirmed without a mouse, and Esc shows the fight meanwhile.
func test_choice_keyboard() -> void:
	await run_with("pick")
	var d := Ui.modals.back() as ChoiceOverlay
	check(d != null, "the fight asks")
	await key(KEY_RIGHT)
	check(d._items[0].has_focus(), "the first arrow finds a card")
	await key(KEY_RIGHT)
	await key(KEY_ENTER)
	check(d._picks == [1], "Enter marks a card: %s" % [d._picks])
	await key(KEY_ESCAPE)
	check(d._looking and d._peek.is_visible_in_tree() and d._peek.has_focus(), "Esc makes way for a look")
	await shoot("choice_looking")
	await key(KEY_ENTER)
	check(not d._looking and d._items[1].has_focus() and d._picks == [1], "and Enter comes back to the same card")
	await key(KEY_RIGHT)
	await key(KEY_ENTER)
	await shoot("choice_keyboard")
	var got := []
	d.closed.connect(func(r: Variant) -> void: got.append(r))
	for i in 3:
		if not d._ok.has_focus():
			await key(KEY_DOWN)
	for i in 3:
		if not d._ok.has_focus():
			await key(KEY_RIGHT if d._ok.global_position.x > get_viewport().gui_get_focus_owner().global_position.x else KEY_LEFT)
	check(d._ok.has_focus(), "Confirm can be reached")
	await key(KEY_ENTER)
	check(got == [[1, 2]], "the answer carries both: %s" % [got])
	_done = true

## With one card to pick, pressing A twice on it is enough.
func test_choice_gamepad() -> void:
	await run_with("pick", func(v: Dictionary) -> void:
		v.me.choice.min = 1
		v.me.choice.max = 1
		v.me.choice.options.resize(3))
	var d := Ui.modals.back() as ChoiceOverlay
	var got := []
	d.closed.connect(func(r: Variant) -> void: got.append(r))
	await pad(JOY_BUTTON_DPAD_LEFT)
	for i in 2:
		await pad(JOY_BUTTON_DPAD_RIGHT)
	check(d._items[2].has_focus(), "right walks along the cards, not to the buttons")
	await pad(JOY_BUTTON_DPAD_DOWN)
	await pad(JOY_BUTTON_DPAD_UP)
	check(d._items[2].has_focus(), "down and up again")
	await pad(JOY_BUTTON_DPAD_LEFT)
	await pad(JOY_BUTTON_A)
	await shoot("choice_gamepad")
	check(got.is_empty() and d._picks == [1], "A marks: %s" % [d._picks])
	await pad(JOY_BUTTON_B)
	await pad(JOY_BUTTON_A)
	check(not d._looking, "B looks, A returns")
	await pad(JOY_BUTTON_A)
	check(got == [[1]], "A again takes it: %s" % [got])
	_done = true

## An answer that never arrived (here: offline) is asked for again.
func test_choice_refused() -> void:
	await run_with("pick")
	var d: Modal = Ui.modals.back()
	d.close([0, 1])
	await wait(0.2)
	check(errors == ["offline"], "the answer was refused: %s" % [errors])
	check(Ui.has_popup() and Ui.modals.back() is ChoiceOverlay and Ui.modals.back() != d, "the question is back")
	_done = true

## Lost on a dying line without any error: the state after the reconnection asks again.
func test_choice_lost() -> void:
	var run := await run_with("pick")
	Client.error.disconnect(run._on_error)
	Ui.modals.back().close([0, 1])
	await again()
	check(not Ui.has_popup(), "no hasty second question while the answer is on its way")
	Client.connected.emit(1, true)
	await again()
	check(Ui.has_popup(), "asked again after the reconnection")
	_done = true

func test_choice_outside_fights() -> void:
	await run_with("r_rewards_pick")
	await wait(0.6)
	var d := Ui.modals.back() as ChoiceDialog
	check(d != null, "asked")
	await key(KEY_RIGHT)
	await key(KEY_ENTER)
	await wait(1.0)
	check(errors.has("offline") and Ui.has_popup() and Ui.modals.back() is ChoiceDialog and Ui.modals.back() != d, "refused, so asked again: %s" % [errors])
	_done = true

## A team-mate's play changes numbers on my cards: my picks stay.
func test_choice_survives_updates() -> void:
	await run_with("pick")
	var d := Ui.modals.back() as ChoiceOverlay
	await Shot.click(self, d._items[0].get_global_rect().get_center())
	await again(func(v: Dictionary) -> void:
		v.me.choice.options[1].card.glow = true
		v.me.choice.options[0].card.text = "Deal [up]99[/up] damage.")
	check(Ui.modals.back() == d and d._picks == [0], "the same dialog with the same picks")
	check("99" in d._items[0].card.text and d._items[0].selected, "and the newest numbers")
	await again(func(v: Dictionary) -> void: v.me.choice = null)
	check(not Ui.has_popup(), "gone once answered")
	_done = true

# ------------------------------------------------------------------ fights

## What was played on a dead line does not hang in the middle of the stage.
func test_frozen_card() -> void:
	var run := await run_with("combat")
	Client.error.disconnect(run.room._on_error)
	await key(KEY_2)
	await key(KEY_ENTER)
	check(run.room._flying.size() == 1, "a card is up: %d" % run.room._flying.size())
	run.room._on_reconnecting(1, 1.0, "")
	await wait(0.3)
	check(run.room._flying.is_empty(), "taken back")
	check(run.room._hand._views.size() == Game.view.room.combat.hand.size(), "and in the hand once")
	check(run.room._flights.get_children().filter(func(c: Node) -> bool: return c is CardView).is_empty(), "nothing left on the stage")
	_done = true

## In company, too, Enter belongs to the card; T opens the chat.
func test_enter_in_company() -> void:
	var run := await run_with("coop")
	var hand: Hand = run.room._hand
	for i in 8:
		await key(KEY_RIGHT)
		if hand._hover and hand._hover.card.playable:
			break
	await key(KEY_ENTER)
	check(hand.held != null and not run._chat._input_line.visible, "Enter picks the card up")
	await key(KEY_ESCAPE)
	await key(KEY_T)
	check(run._chat._input_line.visible, "T opens the chat")
	_done = true

## Down, and everybody who still stands is away: the button lets the fight go on.
func test_left_alone() -> void:
	var down := func(away: bool) -> Callable:
		return func(v: Dictionary) -> void:
			var me: int = v.me.id
			for a: Dictionary in v.room.combat.allies:
				a.alive = a.player != me
				a.ready = a.player != me
			for p: Dictionary in v.players:
				p.connected = p.id == me or not away
	var run := await run_with("coop", down.call(false))
	check(run.room._end.disabled and run.room._end_label.text == "Down", "others are here: wait")
	await again(down.call(true))
	await wait(0.2)
	check(not run.room._end.disabled and run.room._end_label.text == "Go On", "nobody is here: " + run.room._end_label.text)
	await shoot("left_alone")
	await key(KEY_E)
	check(errors == ["offline"], "and the key sends it")
	_done = true

const AIMED := {10: "Deal [up]9[/up] damage.", 11: "Deal [b]6[/b] damage.", 12: "Deal [down]3[/down] damage twice."}

## Checks the seventh card, held over `id`, and the number beside that enemy.
func _reads(room: CombatScreen, id: int, mark: String, what: String) -> void:
	var words := room._hand._views[6]._words
	check(words == AIMED.get(id, AIMED[11]), "%s: the card says %s" % [what, words])
	check(room._mark.text() == mark, "%s: beside the enemy stands \"%s\"" % [what, room._mark.text()])
	check(mark == "" or room._mark._free(Rect2(room._mark.position, room._mark.size)), "%s: it covers something" % what)

## A card over an enemy reads as it would hit that one, and says so beside it: with the mouse and the keyboard, one enemy after the other,
## while a team-mate changes things, and as before once it is over nobody.
func test_aim_numbers() -> void:
	var give := func(v: Dictionary) -> void:
		v.room.combat.hand[6].aimed = [{"unit": 10, "text": AIMED[10], "hits": [{"damage": 9, "base": 6, "times": 1}]}, {"unit": 11, "hits": [{"damage": 6, "base": 6, "times": 1}]},
			{"unit": 12, "text": AIMED[12], "hits": [{"damage": 3, "base": 6, "times": 2}, {"damage": 15, "base": 10, "times": 1}]}]
	var room: CombatScreen = (await run_with("combat", give)).room
	var hand := room._hand
	var card := hand._views[6]
	# Click, then point.
	await Shot.click(self, hand._slot(6) + Vector2(0, -10))
	check(hand.held == card, "the card is up")
	_reads(room, -1, "", "just lifted")
	for id: int in [10, 11, 12, 10]:
		await Shot.move(self, room.unit_center(id))
		_reads(room, id, {10: "9", 11: "6", 12: "3x2+15"}[id], "mouse on %d" % id)
	await wait(0.3)
	await shoot("aim_more")
	var body := card._body
	for i in 6:
		await Shot.move(self, room.unit_center(10) + Vector2(i, i))
	check(card._body == body, "nothing is made anew while the target stays")
	await Shot.move(self, Vector2(200, 330))
	_reads(room, -1, "", "the mouse left")
	# A new state while it is held over somebody.
	await Shot.move(self, room.unit_center(10))
	await again(func(v: Dictionary) -> void:
		v.room.combat.hand[6].aimed[0] = {"unit": 10, "hits": [{"damage": 6, "base": 6, "times": 1}]}
		v.room.combat.enemies[0].statuses = [])
	check(hand.held == card, "still held")
	_reads(room, 11, "6", "worn off")
	await again(give)
	_reads(room, 10, "9", "back again")
	await again(func(v: Dictionary) -> void:
		v.room.combat.enemies.remove_at(0)
		v.room.combat.hand[6].aimed.remove_at(0))
	check(hand.held == card and room._mark._unit != 10 and not "9" in card._words, "it died: %s" % card._words)
	await Shot.button(self, Vector2(200, 330), true, MOUSE_BUTTON_RIGHT)
	await Shot.button(self, Vector2(200, 330), false, MOUSE_BUTTON_RIGHT)
	check(hand.held == null, "put down")
	_reads(room, -1, "", "put down")
	# Drag.
	room = (await run_with("combat", give)).room
	hand = room._hand
	card = hand._views[6]
	var from := hand._slot(6) + Vector2(0, -10)
	await Shot.move(self, from)
	await Shot.button(self, from, true)
	await Shot.move(self, from.lerp(room.unit_center(12), 0.5))
	await Shot.move(self, room.unit_center(12))
	_reads(room, 12, "3x2+15", "dragged")
	await shoot("aim_less")
	await Shot.move(self, Vector2(200, 330))
	await Shot.button(self, Vector2(200, 330), false)
	_reads(room, -1, "", "dropped")
	# Keyboard and gamepad.
	await Shot.move(self, Vector2(200, 60))
	await key(KEY_7)
	_reads(room, 10, "9", "the first with the keys")
	await key(KEY_RIGHT)
	_reads(room, 11, "6", "the next")
	await pad(JOY_BUTTON_DPAD_RIGHT)
	_reads(room, 12, "3x2+15", "the last")
	await pad(JOY_BUTTON_DPAD_RIGHT)
	_reads(room, 10, "9", "round again")
	await again(func(v: Dictionary) -> void:
		v.room.combat.enemies.remove_at(0)
		v.room.combat.hand[6].aimed.remove_at(0))
	_reads(room, -1, "", "dead under the keys")
	await key(KEY_RIGHT)
	_reads(room, 11, "6", "on to the living")
	await key(KEY_ESCAPE)
	_reads(room, -1, "", "Esc")
	# Without damage there is nothing to say, and neither is there with a host from before.
	await key(KEY_1)
	check(hand.held != null and not room._mark.visible, "no number from an older host")
	await key(KEY_ESCAPE)
	# Totals that are only known over an enemy make the longest texts.
	for t in ["Deal [b]8[/b] damage, +[b]2[/b] per [kw=venom]Venom[/kw] on the target (now [up]118[/up]).", "Gain [b]7[/b] [kw=block]Block[/kw], +[b]3[/b] per [kw=chill]Chill[/kw] on the target (now [b]13[/b])."]:
		var c := hand._views[6]
		c.show_text(t)
		await wait(0.1)
		check(not c.overflow, "it fits: " + t)
		await shoot("aim_long_%d" % t.length())
	_done = true

## The number finds a place beside everybody, whoever is on the stage.
func test_aim_places() -> void:
	for f in ["combat", "coop", "bones", "boss", "marsh", "night", "trench", "trench_boss", "act2", "act3"]:
		var room: CombatScreen = (await run_with(f)).room
		for id: int in room.targets("Enemy"):
			var hits := [{"damage": 12, "base": 8, "times": 3}]
			await again(func(v: Dictionary) -> void:
				for c: Dictionary in v.room.combat.hand: c.aimed = room.targets("Enemy").map(func(u: int) -> Dictionary: return {"unit": u, "hits": hits}))
			await key(KEY_1)
			for i in 8:
				if room._hand._key_target != id:
					await key(KEY_RIGHT)
			await wait(0.35)
			var r := Rect2(room._mark.position, room._mark.size)
			check(room._mark.visible and Rect2(0, 0, 640, 360).encloses(r), "%s: seen at %d" % [f, id])
			check(room._mark._free(r), "%s: it covers something at %d: %s" % [f, id, r])
			check(r.get_center().distance_to(room.unit_center(id)) < 130.0, "%s: far from %d" % [f, id])
			await shoot("aim_%s_%d" % [f, id])
			await key(KEY_ESCAPE)
	_done = true

## In a real fight: Roar makes one enemy take half as much again. The card says so over that one, not over the other, and then it happens.
func test_aim_for_real() -> void:
	for i in 40:
		await title()
		Client.play_solo("Dino", 0, "AIM%d" % i)
		await until(at("run"), "the climb")
		for k in 40:
			await wait(0.15)
			var v := Game.view
			if v.is_empty() or v.room.t == "combat":
				continue
			if v.me.choice != null:
				Client.choose(range(maxi(1, int(v.me.choice.min))))
			elif v.room.t == "map":
				Client.vote_node(v.map.options[0])
			elif v.room.t == "event" and not v.room.done:
				Client.pick_event_option(v.room.options.size() - 1)
			else:
				Client.proceed()
		if Game.view.room.t == "combat" and Game.view.room.combat.enemies.size() > 1 and _in_hand("roar") >= 0 and _in_hand("bite") >= 0:
			break
	var room: CombatScreen = get_tree().current_scene.room
	var hand := room._hand
	await until(func() -> bool: return room.my_move() and not hand.locked, "my turn")
	await wait(1.5)
	var foes := room.targets("Enemy")
	await key((KEY_1 + _in_hand("roar")) as Key)
	await key(KEY_ENTER)
	await until(func() -> bool: return _in_hand("roar") < 0 and room.my_move(), "Roar")
	await wait(1.5)
	var at_ := _in_hand("bite")
	await Shot.click(self, hand._slot(at_) + Vector2(-10, -10))
	var card := hand.held
	var said := []
	for id: int in [foes[1], foes[0]]:
		await Shot.move(self, room.unit_center(id) + Vector2(4, 6))
		await wait(0.4)
		await shoot("aim_real_%s" % ("exposed" if id == foes[0] else "plain"))
		said.append(int(room._mark.text()))
		check("[up]%d[/up]" % said.back() in card._words if id == foes[0] else card._words == card.card.text, "the card: " + card._words)
	check(said[1] == said[0] * 3 / 2, "half as much again: %s" % [said])
	var was: Dictionary = Game.view.room.combat.enemies.filter(func(e: Dictionary) -> bool: return e.id == foes[0])[0]
	var got := []
	var listen := func(events: Array, _v: Dictionary) -> void: got.append_array(events.filter(func(e: Dictionary) -> bool: return e.e == "damage" and e.to == foes[0]))
	Game.updated.connect(listen)
	await Shot.click(self, room.unit_center(foes[0]) + Vector2(4, 6))
	await until(func() -> bool: return not got.is_empty(), "the bite")
	Game.updated.disconnect(listen)
	check(int(got[0].amount) + int(got[0].blocked) == said[1], "%s was said to %s, and it got %s" % [said[1], was.name, got[0]])
	await wait(0.5)
	await title()
	TtClient.forget_local_save()
	_done = true

func _in_hand(id: String) -> int:
	var h: Array = Game.view.get("room", {}).get("combat", {}).get("hand", [])
	for i in h.size():
		if h[i].id == id:
			return i
	return -1

func test_settings_in_a_run() -> void:
	await run_with("combat")
	await key(KEY_ESCAPE)
	await press("Settings")
	check(Ui.modals.back() is SettingsDialog, "Settings open")
	await wait(0.2)
	await shoot("settings_in_run")
	Ui.close_all()
	TtProfile.set_setting("status_shapes", true)
	await run_with("combat")
	await shoot("status_shapes")
	TtProfile.set_setting("status_shapes", false)
	_done = true

# ------------------------------------------------------------------ rooms and menus

## The press that shows the whole story does not choose anything yet.
func test_story_press() -> void:
	for way in ["mouse", "key"]:
		errors.clear()
		TtProfile.set_setting("text_speed", "slow")
		var run := await run_with("r_event", func(v: Dictionary) -> void:
			for o: Dictionary in v.room.options: o.enabled = true)
		check(run.room._writing, "still writing")
		var b: Button = run.room._options.get_child(0)
		if way == "key":
			b.grab_focus()
		for n in 2:
			if way == "mouse":
				await Shot.click(self, b.get_global_rect().get_center())
			else:
				await key(KEY_ENTER)
			check(not run.room._writing, "written")
			check(errors.size() == n, "%s press %d sent %d" % [way, n + 1, errors.size()])
	TtProfile.set_setting("text_speed", "normal")
	_done = true

## Every enemy has its page, also those that belong to no act.
func test_bestiary() -> void:
	Router.go("compendium", {}, true)
	await wait(0.8)
	await press("Bestiary")
	var page := get_tree().current_scene
	for e: Dictionary in TtContent.all("enemies"):
		if e.get("act") == null:
			e.act = 9
		for known in [true, false]:
			page._beast(e, known)
			var box: Node = page._page.get_node_or_null("Beast")
			check(box and box.get_child_count() == 3, "%s has a page" % e.id)
		await get_tree().process_frame
		if e.id == "lava_slimelet":
			page._beast(e, true)
			await wait(0.1)
			await shoot("bestiary_no_act")
	_done = true

## A room that is set to the daily says so, instead of offering what will be ignored.
func test_daily_again() -> void:
	var l: Dictionary = Shot.fixture("r_lobby").view
	l.merge({"daily": true, "mode": "Daily"}, true)
	Game.view = {}
	Game.lobby = l
	Router.go("lobby", {"mode": "host"}, true)
	await wait(0.8)
	var s := get_tree().current_scene
	var texts := s.find_children("*", "Label", true, false).map(func(x: Label) -> String: return x.text)
	check("Daily Climb" in texts and not "Extinction" in texts, "it is the daily")
	await shoot("lobby_daily")
	Game.lobby = {}
	_done = true

# ------------------------------------------------------------------ second wave

func labels(root: Node) -> String:
	return " | ".join(root.find_children("*", "Label", true, false).filter(func(l: Label) -> bool: return l.is_visible_in_tree()).map(func(l: Label) -> String: return l.text))

## Hints come one at a time, go when they are needless, and never come back.
func test_hints() -> void:
	TtProfile.set_setting("hints_seen", [])
	await run_with("combat")
	var h: Hints = get_tree().current_scene.find_children("*", "Hints", true, false)[0]
	await until(func() -> bool: return h.showing == "intent", "the first hint")
	await wait(0.4)
	await shoot("hint")
	await press("Got it")
	await until(func() -> bool: return h.showing == "card", "the second hint")
	h.acted("card")
	await until(func() -> bool: return h.showing == "block", "the third hint")
	h.acted("end_turn")
	check(Hints.all_seen() and h.showing == "", "all of them are done")
	await run_with("combat")
	await wait(2.0)
	h = get_tree().current_scene.find_children("*", "Hints", true, false)[0]
	check(h.showing == "", "none comes twice")
	_done = true

## A hint waits for the ribbon to go, and covers nobody and nobody's intent, whoever is on the stage.
func test_hint_places() -> void:
	for name_: String in ["combat", "boss", "trench_boss", "bones", "act3", "night"]:
		TtProfile.set_setting("hints_seen", [])
		var s := await run_with(name_)
		var h: Hints = s.find_children("*", "Hints", true, false)[0]
		await until(func() -> bool: return h.showing == "intent", "a hint in " + name_)
		await wait(0.3)
		if name_ == "boss":
			s.room._banner("Your Turn", Pal.WHITE)
			await wait(0.1)
			check(not h._box.visible, "the note makes way for the ribbon")
			await until(func() -> bool: return not s.room.announcing(), "the ribbon to go")
			await wait(0.1)
			check(h._box.visible, "and comes back")
		var note: Rect2 = h._box.get_child(0).get_rect()
		await shoot("hint_place_" + name_)
		for u: UnitNode in s.room.units.values():
			check(not u.space().any(note.intersects), "%s: the note %s covers %s %s" % [name_, note, u.view.name, u.space()])
	TtProfile.set_setting("hints_seen", Hints.ALL.keys())
	_done = true

## A long name takes two lines on a small card; only a line that is still too long ends in dots.
func test_card_names() -> void:
	var cut := []
	for e: Dictionary in TtContent.all("cards"):
		var v := CardView.make(e.base)
		for l: Label in v.find_children("*", "Label", true, false):
			var w := l.get_theme_font("font").get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, l.get_theme_font_size("font_size")).x
			if l.position.y < 12 and w > l.size.x:
				check(l.text_overrun_behavior == TextServer.OVERRUN_TRIM_ELLIPSIS, "%s is cut off" % e.base.name)
				cut.append(e.base.name)
		v.free()
	print("  shortened: ", cut)
	check(cut.size() <= 8, "hardly any are shortened: %s" % [cut])
	_done = true

## Whatever a tooltip has to say, and wherever: all of it is on the screen.
func test_tips_fit() -> void:
	await title()
	var screen := Rect2(0, 0, 640, 360)
	var worst := []
	for e: Dictionary in TtContent.all("cards"):
		worst.append([Ui.card_sections(e.base).size(), e.base])
	worst.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	for i in 12:
		for at_: Vector2 in [Vector2(2, 30), Vector2(630, 350), Vector2(320, 340), Vector2(630, 20)]:
			Ui.show_tip(Rect2(at_, Vector2(8, 8)), Ui.card_sections(worst[i][1]) + Ui.card_sections(worst[i + 1][1]), self)
			for f in 4:
				await get_tree().process_frame
			var b: Control = Ui._tips._box
			check(screen.encloses(b.get_rect()), "%s at %s: %s" % [worst[i][1].name, at_, b.get_rect()])
	await shoot("tip_long")
	Ui.hide_tip(self)
	_done = true

## Altitude lifts Kite and whatever belongs to the head, more with every stack; without it Kite stands.
func test_altitude() -> void:
	await run_with("bones")
	var fight: CombatScreen = get_tree().current_scene.find_children("*", "CombatScreen", true, false)[0]
	var u: UnitNode = fight.units[1]
	await wait(0.8)
	var low := u.lift
	check(low > 6.0 and u.sprite.rest == "cast", "three stacks fly: %s" % low)
	await again(func(v: Dictionary) -> void: v.room.combat.allies[0].statuses[0].amount = 10)
	await wait(1.2)
	check(u.lift > low + 10.0, "ten fly higher: %s" % u.lift)
	await again(func(v: Dictionary) -> void: v.room.combat.allies[0].statuses.remove_at(0))
	await wait(1.5)
	check(u.lift == 0.0 and u.sprite.rest == "idle" and u.sprite.position.y == 0.0, "down again: %s" % u.lift)
	_done = true

## A new level is shown once, with everything it opened, however impatient the player.
func test_bond_up() -> void:
	await title()
	var new: Array = TtContent.bond_unlocks("Ptero", 1)
	check(not new.is_empty(), "Bond 1 opens something")
	var gain := {"class": "Ptero", "gained": 100, "before": {"level": 0, "max_level": 5, "score": 90, "into": 90, "needed": 150},
		"after": {"level": 1, "max_level": 5, "score": 190, "into": 40, "needed": 250}, "unlocked": new}
	var d := BondDialog.new().with(gain)
	Ui.open(d)
	await wait(0.3)
	await key(KEY_SPACE)
	await until(func() -> bool: return not d._ok.disabled, "the end of it")
	check(d._row.get_child_count() + d._things.get_child_count() == new.size(), "everything is there")
	check(d._bar._word.text == "Bond 1" and d._bar._num.text == "40/250", "the bar is right: " + d._bar._num.text)
	await wait(0.5)
	await shoot("bond_up")
	await press("Wonderful")
	check(not Ui.has_popup(), "closed")
	_done = true

## What is locked says what opens it.
func test_locked() -> void:
	TtProfile.reset_progress()
	Router.go("compendium", {}, true)
	await until(at("compendium"), "the compendium")
	await press("Kite")
	await wait(1.0)
	check("Bond 1\nwith Kite" in labels(get_tree().current_scene), "cards name their Bond")
	_done = true

## One's own place is lit, or stands below the list; a server without a board says so; nobody answering is no dead end.
func test_leaderboard() -> void:
	await title()
	TtProfile.set_setting("server", "127.0.0.1:9")
	Router.go("leaderboard", {}, true)
	await until(at("leaderboard"), "the leaderboard")
	var s := get_tree().current_scene
	await until(func() -> bool: return "does not answer" in labels(s), "the reason")
	check(Router.current == "leaderboard" and not Ui.has_popup(), "it stays")
	var one := {"rank": 1, "score": 500, "floors": 20, "victory": false, "players": [{"name": "Ann", "class": "Seal"}]}
	var mine := {"rank": 140, "score": 5, "floors": 2, "victory": false, "players": [{"name": "Me", "class": "Ptero"}]}
	s.show_board({"date": s.date(), "solo": [one], "party": [], "mine": mine})
	await wait(0.3)
	check(s._mine.get_child_count() == 1 and "140" in labels(s._mine), "my place below")
	s.show_board({"date": "2020-01-01", "solo": [], "party": [], "mine": null})
	check(s._list.get_child_count() == 1, "an old answer is ignored")
	await press("Together")
	check("No party has" in labels(s), "an empty side")
	await press("Back")
	await until(at("lobby"), "the way back")
	var friend := await friend_hosts()
	Router.go("leaderboard", {}, true)
	await until(at("leaderboard"), "the leaderboard")
	s = get_tree().current_scene
	await until(func() -> bool: return "keeps no leaderboard" in labels(s), "a server without one")
	await done_hosting(friend)
	_done = true

## A game nearby: one click leads to choosing a climber for it. Full and foreign ones cannot be clicked.
func test_nearby() -> void:
	await title()
	await press("Play Together")
	await press("Join a Game")
	await wait(0.4)
	var d: JoinDialog = Ui.modals.back()
	check(Client.is_lan_searching(), "it listens")
	Client.stop_lan_search()
	var g := {"id": "1", "address": "ws://127.0.0.1:9", "code": "FERN", "host": "Grandpip", "players": 2, "max_players": 4, "act": 2, "floor": 21, "extinction": 3, "started": true, "daily": false, "compatible": true}
	d.show_games([g, g.merged({"id": "2", "players": 4}, true), g.merged({"id": "3", "compatible": false}, true)])
	await wait(0.2)
	check(d._near.get_children().map(func(b: Button) -> bool: return b.disabled) == [false, true, true], "only the first is open")
	await Shot.click(self, d._near.get_child(0).get_global_rect().get_center())
	await until(at("lobby"), "the lobby")
	var s := get_tree().current_scene
	check(s._with.get("code") == "FERN" and s._with.get("address") == "ws://127.0.0.1:9", "for that game")
	Net.quiet = true
	await title()
	Net.quiet = false
	_done = true

# ------------------------------------------------------------------ connections, against a server in this process

func until(done: Callable, what: String) -> void:
	var end := Time.get_ticks_msec() + 12000
	while not done.call():
		if Time.get_ticks_msec() > end:
			check(false, "waited in vain for " + what)
			return
		await get_tree().process_frame

func toasts() -> String:
	return " | ".join(Ui._toasts.get_children().map(func(c: Node) -> String: return str(c.get_meta("text", ""))))

func at(screen: String) -> Callable:
	return func() -> bool: return Router.current == screen and not Router.busy

func title() -> void:
	Client.disconnect_from_server()
	Game.view = {}
	Game.lobby = {}
	Router.go("title", {}, true)
	await until(at("title"), "the title")
	await wait(0.6)

## Somebody else's server, with a room of theirs. Everything online goes there.
func friend_hosts() -> TtClient:
	var friend := TtClient.new()
	add_child(friend)
	TtClient.forget_local_save()
	friend.start_local(true)
	friend.create_room("Seal")
	await until(func() -> bool: return friend.room_code() != "", "a friend's room")
	TtProfile.set_setting("server", "127.0.0.1:%d" % friend.lan_info().port)
	return friend

func sit_down(friend: TtClient) -> void:
	await title()
	Router.go("lobby", {"mode": "join", "code": friend.room_code()}, true)
	await until(at("lobby"), "the lobby")
	await wait(0.3)
	await press("Join")
	await until(func() -> bool: return Game.lobby.get("players", []).size() == 2, "a seat")
	await title()

func done_hosting(friend: TtClient) -> void:
	await title()
	friend.disconnect_from_server()
	friend.free()
	TtClient.forget_local_save()
	TtProfile.set_setting("seat", {})

## The invitation carries the address and the code, at once and later.
func test_open_to_friends() -> void:
	await title()
	Client.play_solo("Dino", 0, "REGRESS")
	await until(at("run"), "the run")
	await wait(1.0)
	var code: String = Game.view.code
	await key(KEY_ESCAPE)
	await press("Open to Friends")
	check(("with code %s." % code) in toasts() and ":" in toasts(), "the whole invitation: " + toasts())
	await wait(1.0)
	await shoot("lan_toast")
	await key(KEY_ESCAPE)
	await wait(0.2)
	await shoot("lan_menu")
	var texts: Array = Ui.modals.back().find_children("*", "RichTextLabel", true, false).map(func(x: RichTextLabel) -> String: return x.get_parsed_text())
	check(texts.any(func(t: String) -> bool: return code in t and str(Client.lan_info().addresses[0]) in t), "the menu keeps it: %s" % [texts])
	await title()
	TtClient.forget_local_save()
	_done = true

## A save that does not open says so and goes away.
func test_dead_save() -> void:
	await title()
	Client.play_solo("Dino", 0, "REGRESS")
	await until(at("run"), "the run")
	await wait(0.5)
	await title()
	var dir := TtProfile.data_path().path_join("local/rooms")
	for f in DirAccess.get_files_at(dir):
		if not f.ends_with(".json"):
			continue
		var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir.path_join(f)))
		for k: String in d:
			if k != "header":
				d[k] = "eaten by a seal"
		var w := FileAccess.open(dir.path_join(f), FileAccess.WRITE)
		w.store_string(JSON.stringify(d).replace(".0,", ",").replace(".0}", "}"))
		w.close()
	check(not TtClient.local_save().is_empty(), "looks fine from outside")
	Router.go("title", {}, true)
	await wait(1.0)
	await press("Continue")
	await until(func() -> bool: return "could not be opened" in toasts(), "a word about it")
	check(Router.current == "title" and TtClient.local_save().is_empty() and Client.state() == "offline", "and the menu is clean again")
	await wait(0.4)
	await shoot("dead_save")
	_done = true

## With a seat kept on the server, going elsewhere asks first instead of landing in the old room.
func test_kept_seat() -> void:
	var friend := await friend_hosts()
	await sit_down(friend)
	check(Net.seat().get("code") == friend.room_code(), "a kept seat")
	Router.go("title", {}, true)
	await wait(1.0)
	await press("Play Together")
	await wait(0.4)
	await press("Quick Play")
	check(Ui.has_popup() and Ui.modals.back() is SeatDialog, "asked")
	await wait(0.2)
	await shoot("kept_seat")
	await press("Cancel")
	check(Router.current == "title" and not Net.seat().is_empty(), "cancelled")
	await press("Quick Play")
	await press("Rejoin")
	await until(at("lobby"), "the old lobby")
	await wait(0.4)
	check(Client.room_code() == friend.room_code(), "back in the old room")
	await title()
	await press("Play Together")
	await wait(0.4)
	var strays := []
	Client.lobby_updated.connect(func(l: Dictionary) -> void: strays.append(l.code))
	await press("Browse Rooms")
	await press("Give it up")
	await until(at("browser"), "the browser")
	await wait(1.0)
	check(Router.current == "browser" and strays.is_empty() and Net.seat().is_empty(), "browsing, with no old room in the way: %s" % [strays])
	check(friend.lobby().players.size() == 1, "the friend sees the free place")
	await done_hosting(friend)
	_done = true

## The connection comes back, the seat does not: say so and leave the dead room.
func test_seat_lost() -> void:
	var friend := await friend_hosts()
	await title()
	Router.go("lobby", {"mode": "join", "code": friend.room_code()}, true)
	await until(at("lobby"), "the lobby")
	await wait(0.3)
	await press("Join")
	await until(func() -> bool: return Game.lobby.get("players", []).size() == 2, "a seat")
	friend.disconnect_from_server()
	TtClient.forget_local_save()
	await until(func() -> bool: return Client.state() == "reconnecting", "the connection to break")
	check(friend.start_local(true), "the server is back, the room is not")
	await until(at("title"), "the title")
	check("Your seat in that room is gone" in toasts() and Net.seat().is_empty() and Client.state() == "offline", "told: " + toasts())
	await wait(0.4)
	await shoot("seat_lost")
	await done_hosting(friend)
	_done = true

## A team-mate hands me cards while I point at one: a press takes the card that is shown large, not the one that slid under the pointer.
func test_hand_shifts() -> void:
	for i in 4:
		var s := await run_with("bones")
		var hand: Hand = s.room._hand
		var card: CardView = hand._views[i]
		# Both edges of what can be seen of the card.
		var at := card.position + Vector2(14 if i % 2 == 0 else 64, 40)
		await Shot.move(self, at)
		check(hand._hover == card, "card %d is shown large" % i)
		await again(func(v: Dictionary) -> void:
			for k in 3:
				var c: Dictionary = v.room.combat.hand.back().duplicate(true)
				c.uid = 9000 + k
				v.room.combat.hand.append(c))
		await wait(0.3)
		await Shot.button(self, at, true)
		check(hand.held == card, "card %d is taken, not %s" % [i, hand.held.card.name if hand.held else "nothing"])
		await Shot.button(self, at, false)
		hand.cancel()
		# A pointer that moves on looks at what is there now.
		await Shot.move(self, Vector2(320, 60))
		var other: CardView = hand._views[5]
		await Shot.move(self, hand._slot(5) + Vector2(-25, -14))
		check(hand._hover == other, "the next card is found where it is now")
	_done = true

## The fight with `n` cards in hand, the added ones playable without a target. Every play is written down.
func big_hand(n: int, played: Array) -> Hand:
	var s := await run_with("bones")
	await again(func(v: Dictionary) -> void:
		var h: Array = v.room.combat.hand
		var c: Dictionary = h.filter(func(x: Dictionary) -> bool: return x.targeting == "None" and x.playable)[0]
		for k in n:
			var d: Dictionary = c.duplicate(true)
			d.uid = 9100 + k
			if k < h.size():
				h[k] = d
			else:
				h.append(d))
	await wait(0.8)
	var hand: Hand = s.room._hand
	hand.play.connect(func(c: Dictionary, _t: int) -> void: played.append(int(c.uid)))
	return hand

## A quick second click belongs to the card that the first one lifted, on every part of the enlarged card.
func test_double_click() -> void:
	for n in [8, 10]:
		for off in [-20, 0, 15, 26]:
			var played := []
			var hand := await big_hand(n, played)
			var at := hand._slot(3)
			await Shot.move(self, at + Vector2(0, -10))
			at += Vector2(off, -10)
			await Shot.move(self, at)
			var uid := int(hand._hover.card.uid)
			for k in 2:
				await Shot.button(self, at, true)
				await Shot.button(self, at, false)
			check(played == [uid], "%d cards, %d px from the middle: played %s, not [%d]" % [n, off, played, uid])
	_done = true

## A lifted card lies on top of the hand: a click on any part of it is for it, and one beside it for what is seen there.
func test_lifted_card() -> void:
	for i in [0, 3, 6]:
		for y in [20, 60, 80, 100]:
			var played := []
			var hand := await big_hand(7, played)
			await Shot.click(self, hand._slot(i) + Vector2(-20, -10))
			var card := hand.held
			check(card == hand._views[i], "card %d is lifted" % i)
			await wait(0.6)
			await Shot.click(self, card.position + Vector2(39, y))
			check(played == [9100 + i], "card %d clicked at %d: played %s" % [i, y, played])
	var played := []
	var hand := await big_hand(7, played)
	await Shot.click(self, hand._slot(0) + Vector2(-20, -10))
	await wait(0.6)
	await Shot.click(self, hand._slot(6) + Vector2(10, -10))
	check(played.is_empty() and hand.held == hand._views[6], "another card takes its place")
	_done = true

## "Got it" closes the note, and does not play the card in hand.
func test_hint_button() -> void:
	TtProfile.set_setting("hints_seen", ["intent"])
	var played := []
	var hand := await big_hand(7, played)
	var h: Hints = get_tree().current_scene.find_children("*", "Hints", true, false)[0]
	await until(func() -> bool: return h.showing == "card", "the hint about cards")
	await wait(0.3)
	await Shot.click(self, hand._slot(1) + Vector2(-20, -10))
	check(hand.held != null, "a card is lifted")
	await press("Got it")
	check(played.is_empty() and h.showing != "card" and "card" in Hints.seen(), "the note goes, the card stays: played %s, showing %s" % [played, h.showing])
	TtProfile.set_setting("hints_seen", Hints.ALL.keys())
	_done = true

## Updates that came during the way into a fight, and one that overtook them: the hand never goes back in time.
func test_late_updates() -> void:
	var s := await run_with("r_map")
	var a: Dictionary = Shot.fixture("coop").view
	var b: Dictionary = a.duplicate(true)
	var c: Dictionary = b.duplicate(true)
	var gone: Dictionary = c.room.combat.hand.pop_front()
	c.room.combat.energy = 0
	Game.inject([{"e": "combat_started", "encounter": "Late", "tier": "Normal"}], a)
	await until(func() -> bool: return s._swapping, "the curtain")
	Game.inject([], b)
	await until(func() -> bool: return not s._swapping, "the fight")
	check(s._pumping, "it is still opening")
	Game.inject([], c)
	await until(func() -> bool: return not s._pumping, "the end of it all")
	check(int(s.room._latest.energy) == 0 and not s.room._hand._by_uid.has(gone.uid), "the newest state stays: energy %s" % s.room._latest.energy)
	_done = true

## Going back while the server of the daily does not answer means going back.
func test_daily_back() -> void:
	var deaf := TCPServer.new()
	check(deaf.listen(0, "127.0.0.1") == OK, "a server that says nothing")
	TtProfile.set_setting("server", "127.0.0.1:%d" % deaf.get_local_port())
	TtProfile.set_setting("daily_online", true)
	for way in ["Back", "Give up"]:
		await title()
		Router.go("lobby", {"mode": "daily"}, true)
		await until(at("lobby"), "the lobby")
		await wait(0.3)
		await press("Set out")
		await until(func() -> bool: return Client.state() == "connecting", "the attempt")
		await wait(0.9)
		if way == "Back":
			await press(way)
		else:
			await Shot.click(self, Net._bar.find_children("*", "Button", true, false)[0].get_global_rect().get_center())
		await wait(1.5)
		check(Router.current == "title" and Client.state() == "offline" and Game.view.is_empty() and not Net.quiet, "%s leads to %s, %s" % [way, Router.current, Client.state()])
	deaf.stop()
	TtClient.forget_local_save()
	_done = true

## The server refused the first try and we are still signed in: the next one asks for a room at once.
func test_daily_refused() -> void:
	var friend := await friend_hosts()
	TtProfile.set_setting("daily_online", true)
	await title()
	Router.go("lobby", {"mode": "daily"}, true)
	await until(at("lobby"), "the lobby")
	await wait(0.3)
	Net.go_online()
	await until(func() -> bool: return Client.is_online(), "the server")
	Client.join_room("ZZZZZ", "Dino")
	await until(func() -> bool: return not errors.is_empty(), "a refusal")
	await wait(0.3)
	await press("Set out")
	await until(func() -> bool: return Client.room_code() != "", "a room")
	check(not Net.quiet, "and it speaks up again")
	await done_hosting(friend)
	_done = true

## A fresh copy knows no online server: nothing tries to reach one, and everything says what to do.
func test_no_server() -> void:
	TtProfile.set_setting("server", "")
	TtProfile.set_setting("daily_online", true)
	await title()
	var tried := []
	var watch := func() -> void:
		if Client.state() != "offline" and not Client.is_local():
			tried.append(Router.current)
	get_tree().process_frame.connect(watch)
	check(not Net.has_server(), "no server")
	await press("Play Together")
	await wait(0.4)
	var s := get_tree().current_scene
	for text in ["Quick Play", "Browse Rooms"]:
		check(s.find_children("*", "Button", true, false).any(func(b: Button) -> bool: return b.text == text and b.disabled and not b.is_queued_for_deletion()), text + " is off")
	check(Net.NO_SERVER in labels(s), "and it says why")
	await shoot("no_server_menu")
	await press("Host Game")
	await wait(0.3)
	var h: HostDialog = Ui.modals.back()
	check(h._lan and not h._ok.disabled, "hosting starts with the same network")
	await press("Game server")
	check(h._ok.disabled and h._note.text == Net.NO_SERVER, "online is not possible yet")
	await shoot("no_server_host")
	await press("Settings")
	await wait(0.3)
	var d := Ui.modals.back() as SettingsDialog
	check(d != null and d._server.is_visible_in_tree() and d._server.text == "", "the button leads to the empty field")
	await shoot("no_server_settings")
	d._server.text = "127.0.0.1:7777"
	d._server.text_changed.emit(d._server.text)
	await press("Done")
	await wait(0.2)
	check(Net.has_server() and not h._ok.disabled and not h._set.visible, "typed on purpose, so it counts, and hosting online is possible")
	await press("Cancel")
	await wait(0.3)
	check(_enabled(s, "Quick Play"), "the menu knows it, too")
	TtProfile.set_setting("server", "")
	await press("Join a Game")
	await wait(0.3)
	var j: JoinDialog = Ui.modals.back()
	check(j._where.selected == 1 and j._addr.visible, "joining starts with the same network")
	j._code.text = "FERNY"
	j._where.select(0)
	j._where.item_selected.emit(0)
	check(j._ok.disabled and j._set.visible and j._hint.text == Net.NO_SERVER, "online says what is missing")
	await wait(0.1)
	await shoot("no_server_join")
	await press("Cancel")
	Router.go("leaderboard", {}, true)
	await until(at("leaderboard"), "the leaderboard")
	s = get_tree().current_scene
	check(s._note.text.begins_with(Net.NO_SERVER) and s._retry.visible and s._retry.text == "Settings", "said at once")
	await wait(0.4)
	await shoot("no_server_board")
	Router.go("lobby", {"mode": "daily"}, true)
	await until(at("lobby"), "the daily")
	await wait(0.4)
	await shoot("no_server_daily")
	var from := Time.get_ticks_msec()
	await press("Set out")
	await until(func() -> bool: return Router.current == "run", "the climb")
	check(Client.is_local() and Time.get_ticks_msec() - from < 3000, "the daily starts here, without a wait")
	check(not "does not answer" in toasts(), "and without a complaint: " + toasts())
	get_tree().process_frame.disconnect(watch)
	check(tried.is_empty(), "nothing went looking for a server: %s" % [tried])
	await title()
	TtClient.forget_local_save()
	_done = true

## With a server everything starts online.
func test_with_server() -> void:
	TtProfile.set_setting("server", Net.DEFAULT_SERVER)
	await title()
	check(Net.has_server(), "one's own computer, typed on purpose, counts")
	await press("Play Together")
	await wait(0.4)
	var s := get_tree().current_scene
	check(_enabled(s, "Quick Play") and _enabled(s, "Browse Rooms") and not Net.NO_SERVER in labels(s), "all is open")
	await press("Host Game")
	await wait(0.3)
	var h: HostDialog = Ui.modals.back()
	check(h._way == "server" and not h._ok.disabled and not h._set.visible, "hosting starts on the server")
	await press("Cancel")
	await press("Join a Game")
	await wait(0.3)
	var j: JoinDialog = Ui.modals.back()
	check(j._where.selected == 0 and not j._set.visible, "joining starts online")
	await press("Cancel")
	Router.go("lobby", {"mode": "daily"}, true)
	await until(at("lobby"), "the daily")
	check(get_tree().current_scene._online_daily(), "the daily is climbed online")
	TtProfile.set_setting("server", "")
	_done = true

func _enabled(s: Node, text: String) -> bool:
	return s.find_children("*", "Button", true, false).any(func(b: Button) -> bool: return b.text == text and not b.disabled and not b.is_queued_for_deletion())
