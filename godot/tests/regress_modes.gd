extends "res://tests/regress.gd"
## The second expansion's part of the regress tests: ways to climb, rules, loadouts, councils, stories, tolls, endings.
## `--like=climb` runs only these.

const TWISTS := [
	{"id": "big_game", "name": "Big Game", "text": "Enemies have 25% more HP.", "score_pct": 10, "toll": false, "count": 1},
	{"id": "haunted", "name": "Haunted", "text": "At the start of every fight, shuffle a Regret into your draw pile.", "score_pct": 10, "toll": false, "count": 1},
	{"id": "head_start", "name": "Head Start", "text": "Start with 2 random relics.", "score_pct": -10, "toll": false, "count": 1},
	{"id": "toll_sharp_teeth", "name": "Sharp Teeth", "text": "Enemies deal 10% more damage.", "score_pct": 5, "toll": true, "count": 2}]

## Whatever can be pressed or read lies on the screen, unless it is in something that scrolls or cuts.
func inside(root: Node, what: String) -> void:
	var screen := Rect2(-1, -1, 642, 362)
	for c: Control in root.find_children("*", "Control", true, false):
		if not (c is Button or c is Label or c is LineEdit) or not c.is_visible_in_tree() or c.size.x < 1:
			continue
		var p := c.get_parent()
		var cut := false
		while p != null and p != root:
			cut = cut or p is ScrollContainer or (p is Control and p.clip_contents)
			p = p.get_parent()
		if not cut and not screen.encloses(c.get_global_rect()):
			check(false, "%s: %s \"%s\" is off the screen at %s" % [what, c.get_class(), c.get("text"), c.get_global_rect()])

func scene() -> Node:
	return get_tree().current_scene

func to(screen: String, args := {}) -> Node:
	Router.go(screen, args, true)
	await until(at(screen), screen)
	await wait(0.4)
	return scene()

func room(names: Array, more: Dictionary) -> Dictionary:
	var v: Dictionary = Shot.fixture("r_event").view
	var one: Dictionary = v.players[0]
	v.players = []
	for i in names.size():
		v.players.append(one.duplicate(true).merged({"id": int(v.me.id) + i, "name": names[i], "class": MenuKit.CLASSES[i], "ready": false, "connected": true}, true))
	v.room.merge(more, true)
	return v

func show(v: Dictionary) -> Node:
	Router.current = ""
	Game.view = v
	Router.go("run", {}, true)
	await Router.changed
	Game.inject([], v)
	await wait(1.2)
	return scene().room

# ------------------------------------------------------------------ choosing a climb

## Arrows and Enter pick a way to climb; a closed one stays closed; Esc leads back.
func test_climb_picker() -> void:
	TtProfile.reset_progress()
	await title()
	var got := []
	var d := ModePicker.new().with()
	d.closed.connect(func(r: Variant) -> void: got.append(r))
	Ui.open(d)
	await wait(0.3)
	inside(d, "the picker")
	check(d._cards.size() == 5, "five ways")
	await pad(JOY_BUTTON_DPAD_RIGHT)
	check(d._cards.Standard.has_focus(), "the plain climb comes first")
	await pad(JOY_BUTTON_DPAD_RIGHT)
	check(d._cards.Daily.has_focus(), "a pad goes along")
	await Shot.click(self, d._cards.Endless.get_global_rect().get_center())
	await wait(0.1)
	check(got.is_empty() and Ui.modals.has(d), "Endless is closed for now")
	await Shot.click(self, d._cards.Weekly.get_global_rect().get_center())
	await wait(0.2)
	check(got == ["Weekly"], "one press is enough: %s" % [got])
	d = ModePicker.new().with(true)
	d.closed.connect(func(r: Variant) -> void: got.append(r))
	Ui.open(d)
	await wait(0.3)
	await key(KEY_ESCAPE)
	await wait(0.2)
	check(got == ["Weekly", null], "Esc picks nothing")
	_done = true

## Every rule fits and can be read; two that exclude each other swap; Esc keeps what was picked.
func test_climb_rules() -> void:
	await title()
	var d := RulePicker.new().with({}, 15, "", 1)
	var got := []
	d.closed.connect(func(r: Variant) -> void: got.append(r))
	Ui.open(d)
	await wait(0.3)
	inside(d, "the rules")
	check(d._items.size() >= 18, "%d rules" % d._items.size())
	for id: String in d._items:
		var b: Button = d._items[id]
		for l: Label in b.find_children("*", "Label", true, false):
			check(b.get_global_rect().grow(1).encloses(l.get_global_rect()), "%s: \"%s\" fits" % [id, l.text])
	var groups := {}
	for m: Dictionary in d._all:
		if m.get("group") != null:
			groups.get_or_add(m.group, []).append(m)
	var pair: Array = groups.values().filter(func(g: Array) -> bool: return g.size() > 1)
	check(not pair.is_empty(), "some rules exclude each other")
	if not pair.is_empty():
		d._toggle(pair[0][0])
		d._toggle(pair[0][1])
		check(d._picked == [pair[0][1].id] and pair[0][0].name in d._note.text, "the new one takes the place: %s" % d._note.text)
	check(Array(TtProfile.legal_modifiers(d._picked)) == Array(d._picked), "it stays legal")
	for i in 20:
		d._more.pressed.emit()
	check(d._extinction == 15 and d._more.disabled, "Extinction ends at 15")
	d.show_feel("Chosen")
	await wait(0.1)
	check(d._items.values().filter(func(b: Button) -> bool: return b.visible).size() == 1, "only the chosen one")
	await key(KEY_ESCAPE)
	await wait(0.2)
	check(got.size() == 1 and got[0].modifiers.size() == 1 and got[0].extinction == 15, "nothing is lost: %s" % [got])
	_done = true

## The daily and weekly start everybody alike; Custom goes up to Extinction 15 at once; no way shows a `null`.
func test_climb_select() -> void:
	TtProfile.reset_progress()
	for id: String in MenuKit.MODES:
		var s := await to("lobby", {"mode": "solo", "climb": id})
		for c: String in MenuKit.CLASSES:
			s._pick(c, false)
			await wait(0.05)
			inside(s, "%s as %s" % [id, c])
		check(s._cap() == (15 if id == "Custom" else 0), "Extinction in %s" % id)
		check(not "<null>" in labels(s), "no nothing")
	_done = true

## A party's rules: guests read, the host chooses, long names stay in their place.
func test_climb_room() -> void:
	var l: Dictionary = Shot.fixture("r_lobby").view
	var ps := []
	for i in 4:
		ps.append({"id": Client.player_id() + i, "name": ["WWWWWWWWWWWWWWWW", "a", "[b]Bold[/b]", "Sixteen Letters."][i], "class": MenuKit.CLASSES[4 - i], "ready": false, "connected": true, "loadout": "", "title": "The Third Rex", "alt": i % 2 == 0})
	Game.view = {}
	for id: String in MenuKit.MODES:
		for host in [0, 1]:
			var one: Dictionary = l.duplicate(true)
			one.merge({"mode": id, "daily": id == "Daily", "seed": null, "players": ps, "host": Client.player_id() + host, "modifiers": TWISTS.slice(0, 3) if id in ["Weekly", "Custom"] else [], "endless": id == "Endless", "score_pct": 110}, true)
			Game.lobby = one
			var s := await to("lobby", {"mode": "host" if host == 0 else "join"})
			s._on_lobby(one)
			await wait(0.2)
			inside(s, "%s room" % id)
			check(not "<null>" in labels(s), "%s: a room without a seed says nothing" % id)
			var texts := s.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.is_visible_in_tree()).map(func(b: Button) -> String: return b.text)
			if id == "Custom":
				check(("Choose the rules" in texts) == (host == 0) and ("Read the rules" in texts) == (host == 1), "who may choose: %s" % [texts])
	Game.lobby = {}
	_done = true

## A closed loadout can be looked at, not taken; an open one is kept.
func test_climb_loadouts() -> void:
	TtProfile.reset_progress()
	await title()
	for c: String in MenuKit.CLASSES:
		var all: Array = TtProfile.loadouts(c)
		check(all.size() == 3, "%s has three ways to set out" % c)
		var d := LoadoutPicker.new().with(c)
		Ui.open(d)
		await wait(0.2)
		for i in all.size():
			d.show_one(i)
			await wait(0.05)
			inside(d, "%s, %s" % [c, all[i].name])
			check(d._pick.disabled == not all[i].unlocked or not d._pick.visible, "%s: %s" % [all[i].name, d._pick.text])
		d.cancel()
		await wait(0.15)
	# Whatever is in the bag, the panel about the climber stays above the bar.
	for c: String in MenuKit.CLASSES:
		var s := await to("lobby", {"mode": "solo", "climb": "Standard"})
		s._pick(c, false)
		await wait(0.2)
		check(s._info.size.y <= s.INFO_HIGH, "%s: the panel is %d high" % [c, s._info.size.y])
		var worst: Dictionary = {}
		for l: Dictionary in TtProfile.loadouts(c):
			if worst.is_empty() or l.relic.text.length() > worst.relic.text.length():
				worst = l
		var t: RichTextLabel = s._info.find_children("*", "RichTextLabel", true, false).back()
		t.text = "[color=#f4d069]%s.[/color] %s" % [worst.relic.name, worst.relic.text]
		await wait(0.1)
		s._squeeze(s._info.get_child(-1))
		await wait(0.1)
		check(s._info.size.y <= s.INFO_HIGH, "%s with %s: the panel is %d high" % [c, worst.relic.name, s._info.size.y])
	_done = true

# ------------------------------------------------------------------ on the way

const LONG := "The stream is hardly a stream. It is about as deep as a puddle with ambitions, and at the bottom of it, in the clay, is a footprint. It has three toes.\n\nYou know that notch. You have looked at it every morning of your life, on the end of your own foot."

## The first press shows the rest of the page, only the second one chooses; a team-mate's progress does not start it over.
func test_climb_story() -> void:
	var opts := [{"label": "Put your foot in it", "hint": "Heal 12 HP.", "enabled": true}, {"label": "Follow the water up", "hint": "Upgrade a card.", "enabled": true}]
	var v := room(["Me", "Grandpip"], {"id": "story_dino_1", "name": "Three Toes and a Notch", "text": LONG, "options": opts, "done": false, "chapter": 1, "council": null})
	var r := await show(v)
	check(r.is_story() and r._book != null and r._writing, "a chapter tells itself in a book")
	check(Audio.current == "journal", "quietly: " + Audio.current)
	inside(r, "a chapter")
	errors.clear()
	await Shot.click(self, r._options.get_child(0).get_global_rect().get_center())
	check(not r._writing and errors.is_empty(), "the first press is for the text")
	var w: Dictionary = v.duplicate(true)
	w.players[1].ready = true
	Game.inject([], w)
	await wait(0.3)
	check(not r._writing, "somebody else being done does not start it over")
	var x: Dictionary = w.duplicate(true)
	x.room.merge({"options": [], "done": true, "text": "It does not fit."}, true)
	Game.inject([{"e": "story_advanced", "player": v.me.id, "class": "Dino", "chapter": 1, "flags": []}], x)
	await wait(0.4)
	check("Chapter One is in your Journal" in labels(r), "it is noted")
	check(r._done.visible, "and the book can be closed")
	inside(r, "a chapter's end")
	_done = true

## Votes show who has chosen and nothing else; the choice under the keyboard stays; the reveal says who chose what.
func test_climb_council() -> void:
	var opts := []
	for i in 4:
		opts.append({"label": "Choice number %d, which goes on for quite some time" % i, "hint": "Everybody gains something, loses something else and then heals 5 HP after all.", "enabled": true})
	for kind: String in ["vote", "secret"]:
		var v := room(["Me", "WWWWWWWWWWWWWWWW", "Third", "Fourth"], {"id": "council_supper", "name": "One Pot", "text": LONG, "options": opts, "done": false, "chapter": null, "council": {"kind": kind, "voted": [], "mine": null, "reveal": [], "winner": null}})
		var r := await show(v)
		r._finish()
		await wait(0.3)
		inside(r, "a council")
		r._options.get_child(2).grab_focus()
		var w: Dictionary = v.duplicate(true)
		w.room.council.voted = [int(v.me.id) + 1]
		Game.inject([], w)
		await wait(0.2)
		check(r._options.get_child(2).has_focus(), "a vote by somebody else leaves my place alone")
		check(not r.busy(w.players[1]) and r.busy(w.players[2]), "the party knows whom it waits for")
		var ids: Array = v.players.map(func(p: Dictionary) -> int: return int(p.id))
		var x: Dictionary = w.duplicate(true)
		x.room.merge({"options": [], "done": true, "text": "It is beige."}, true)
		x.room.council.merge({"voted": ids, "reveal": [[ids[0], 1], [ids[1], 0], [ids[2], 3], [ids[3], 2]], "winner": 1 if kind == "vote" else null}, true)
		Game.inject([{"e": "council_decided", "winner": x.room.council.winner}], x)
		await wait(3.6)
		inside(r, "the reveal")
		var said := labels(r)
		check("You" in said and "Third" in said and "Choice number 3" in said, "who chose what")
		check(("It is decided" in said) == (kind == "vote"), "a vote has a winner")
		check(r._done.visible and r._text.text != "", "and it goes on")
	# Coming back into a council that is over shows the result, too.
	var late := room(["Me", "Other"], {"id": "council_supper", "name": "One Pot", "text": "Done.", "options": [], "done": true, "chapter": null, "council": {"kind": "vote", "voted": [], "mine": 0, "reveal": [], "winner": null}})
	late.room.council.reveal = [[int(late.me.id), 0], [int(late.me.id) + 1, 1]]
	late.room.council.winner = 1
	var r2 := await show(late)
	check("It is decided" in labels(r2), "after a reconnect")
	var first: Array = Game.content("events", "council_supper").get("options", [])
	check(first.size() > 1 and Ui.plain(str(first[1])) in labels(r2) and not "Choice 2" in labels(r2), "with the names of what was chosen: %s" % [first])
	_done = true

func test_climb_toll() -> void:
	var opts := [TWISTS[3].merged({"count": 1}, true), TWISTS[3].merged({"id": "toll_thick_hides", "name": "Thick Hides"}, true), TWISTS[3].merged({"id": "toll_old_bones", "name": "Old Bones", "text": "Campfires heal 15% less of your max HP."}, true)]
	for n in [["Me"], ["Me", "WWWWWWWWWWWWWWWW", "C", "D"]]:
		var v := room(n, {})
		v.merge({"mode": "Endless", "loop": 3, "endless": true, "twists": [TWISTS[3]], "score_pct": 110}, true)
		v.room = {"t": "toll", "next": 4, "options": opts, "votes": [], "rest": []}
		var r := await show(v)
		inside(scene(), "the gate")
		if n.size() == 1:
			await Shot.click(self, r._rest.get_global_rect().get_center())
			await wait(0.3)
			check(Ui.has_popup(), "alone, resting is asked about first")
			await press("Not yet")
			await wait(0.2)
			check(not r._picked, "and nothing has happened")
		else:
			r._row.get_child(1).grab_focus()
			var w: Dictionary = v.duplicate(true)
			w.room.votes = [[int(v.me.id) + 1, 0]]
			w.room.rest = [int(v.me.id)]
			Game.inject([], w)
			await wait(0.3)
			check(r._row.get_child(1).has_focus(), "a vote by somebody else leaves my place alone")
			check("the climb goes on" in labels(r), "one who climbs is enough")
			inside(scene(), "the gate, half voted")
	_done = true

## A lone vote that got lost on the way can be given again, and what is lit is what the server knows.
func test_climb_lost_votes() -> void:
	var opts := [TWISTS[3].merged({"count": 1}, true), TWISTS[3].merged({"id": "toll_thick_hides", "name": "Thick Hides"}, true)]
	var v := room(["Me"], {})
	v.merge({"mode": "Endless", "loop": 1, "endless": true, "twists": []}, true)
	v.room = {"t": "toll", "next": 2, "options": opts, "votes": [], "rest": []}
	var r := await show(v)
	for k in 2:
		errors.clear()
		await Shot.click(self, r._row.get_child(k).get_global_rect().get_center())
		await wait(0.2)
		check(errors == ["offline"], "vote %d is sent, and refused: %s" % [k, errors])
		check(not r._row.get_child(k).button_pressed, "a refused vote is not lit")
	r._picked = true
	Client.connected.emit(int(v.me.id), true)
	check(not r._picked, "a new connection asks again")
	var c := room(["Me", "Other"], {"id": "council_supper", "name": "One Pot", "text": "Pot.", "options": [{"label": "A", "hint": "", "enabled": true}, {"label": "B", "hint": "", "enabled": true}], "done": false, "chapter": null, "council": {"kind": "vote", "voted": [], "mine": 1, "reveal": [], "winner": null}})
	c.room.council.voted = [int(c.me.id)]
	r = await show(c)
	r._finish()
	for k in 2:
		await Shot.click(self, r._options.get_child(k).get_global_rect().get_center())
		await wait(0.1)
		check(r._options.get_child(1).button_pressed and not r._options.get_child(0).button_pressed, "the vote that counts stays lit")
	_done = true

## A second press is not an answer to the page that has not come yet.
func test_climb_one_answer() -> void:
	var v := room(["Me"], {"id": "story_dino_1", "name": "Three Toes", "text": "One.", "options": [{"label": "Go on", "hint": "", "enabled": true}], "done": false, "chapter": 1, "council": null})
	var r := await show(v)
	r._finish()
	r._send_once()
	errors.clear()
	await Shot.click(self, r._options.get_child(0).get_global_rect().get_center())
	check(errors.is_empty(), "nothing is sent while an answer is on its way")
	var w: Dictionary = v.duplicate(true)
	w.room.text = "Two."
	Game.inject([], w)
	await wait(0.3)
	r._finish()
	await Shot.click(self, r._options.get_child(0).get_global_rect().get_center())
	check(errors == ["offline"], "the next page is answered")
	_done = true

## Away during one meeting, back in the next: it is a new room, whatever kinds the two are of.
func test_climb_meeting_to_meeting() -> void:
	var plain := {"id": "hot_spring", "name": "A Warm Pool", "text": "Steam.", "options": [{"label": "In", "hint": "", "enabled": true}], "done": false, "chapter": null, "council": null}
	var council := plain.merged({"id": "council_supper", "name": "One Pot", "council": {"kind": "vote", "voted": [], "mine": null, "reveal": [], "winner": null}}, true)
	var story := plain.merged({"id": "story_dino_1", "name": "Three Toes", "chapter": 1}, true)
	var floor_ := 5
	for pair in [[council, plain], [plain, council], [story, plain], [council, council], [plain, story]]:
		var v := room(["Me", "Other"], pair[0])
		v.floor = floor_
		var r := await show(v)
		var w := room(["Me", "Other"], pair[1])
		w.floor = floor_ + 2
		Game.inject([], w)
		await until(func() -> bool: return is_instance_valid(scene().room) and scene().room != r and not Router.busy, "the next meeting")
		await wait(0.5)
		r = scene().room
		check((r._table != null) == (pair[1].council != null) and (r._book != null) == (pair[1].chapter != null), "%s after %s looks like itself" % [pair[1].id, pair[0].id])
		# The same meeting goes on in the same room.
		var x: Dictionary = w.duplicate(true)
		x.room.text = "More steam."
		Game.inject([], x)
		await wait(0.3)
		check(scene().room == r, "a page does not change the room")
		floor_ += 4
	_done = true

## What a council brings is asked once everybody has seen who chose what.
func test_climb_reveal_first() -> void:
	var v := room(["Me", "Other"], {"id": "council_supper", "name": "One Pot", "text": "Pot.", "options": [{"label": "A", "hint": "", "enabled": true}, {"label": "B", "hint": "", "enabled": true}], "done": false, "chapter": null, "council": {"kind": "secret", "voted": [], "mine": null, "reveal": [], "winner": null}})
	var r := await show(v)
	var x: Dictionary = v.duplicate(true)
	var ids := [int(v.me.id), int(v.me.id) + 1]
	x.room.merge({"options": [], "done": true, "text": "Done."}, true)
	x.room.council.merge({"voted": ids, "reveal": [[ids[0], 0], [ids[1], 1]]}, true)
	x.me.choice = Shot.fixture("pick").view.me.choice
	# In a slow frame, as on a busy computer: the wait must not end sooner for it.
	OS.delay_msec(120)
	Game.inject([{"e": "council_decided", "winner": null}], x)
	await wait(0.5)
	check(not Ui.has_popup() and r.hold() > 0.0, "first the reveal")
	await until(func() -> bool: return Ui.has_popup(), "the question")
	check(r.hold() <= 0.0, "then the question, %.3f s early" % r.hold())
	_done = true

## A press during the picture shows the first page and no more; the music under it comes back, however it is closed.
func test_climb_ending_hurry() -> void:
	await title()
	var under := Audio.current
	var ending := {"id": "dino", "name": "Door", "title": "The First Rex", "pages": [LONG, "Noon.", "The end."]}
	var d: EndingScreen = Ui.open(EndingScreen.new().with(ending, true))
	await wait(0.3)
	await key(KEY_RIGHT)
	await key(KEY_ENTER)
	check(d._at == 0 and d._band.modulate.a == 1.0, "the first page, to be seen: %d" % d._at)
	await wait(4.0)
	check(d._at == 0, "and nothing turns it")
	check(Audio.current == "ending", "with its music")
	await key(KEY_ESCAPE)
	await wait(0.3)
	check(not Ui.has_popup() and Audio.current == under, "Esc brings %s back: %s" % [under, Audio.current])
	d = Ui.open(EndingScreen.new().with(ending))
	await wait(0.3)
	d._finish()
	await wait(0.2)
	Ui.close_all()
	await wait(0.2)
	check(not is_instance_valid(d) and Audio.current == under, "a lost connection closes it, too")
	await wait(3.6)
	check(Audio.current == under, "and nothing comes after")
	_done = true

## The bag shown is the bag carried; a climb cannot change while a room is on its way; an open list of rules follows the host.
func test_climb_shared_bag() -> void:
	TtProfile.set_setting("server", "")
	await title()
	var s := await to("lobby", {"mode": "solo", "climb": "Standard"})
	var filled := func() -> Node: return scene()._info.get_child(-1)
	var was: Node = filled.call()
	s._choose_climb()
	await wait(0.3)
	Ui.modals[-1].close("Weekly")
	await wait(0.3)
	check(s._climb == "Weekly" and filled.call() != was, "the bag is packed again for the weekly")
	s._busy = true
	s._refresh()
	check(s.find_child("Climb", true, false).disabled, "no other climb while one is on its way")
	s._choose_climb()
	await wait(0.2)
	check(not Ui.has_popup() and s._climb == "Weekly", "not by any way")
	s._busy = false
	var l: Dictionary = Shot.fixture("r_lobby").view.duplicate(true)
	l.merge({"mode": "Weekly", "modifiers": [TWISTS[0]], "endless": false, "score_pct": 110, "extinction": 0, "host": 999}, true)
	Router.current = ""
	Game.lobby = {}
	s = await to("lobby", {"mode": "join", "code": "KELP7"})
	was = filled.call()
	s._climb = "Standard"
	s._on_lobby(l)
	await wait(0.2)
	check(filled.call() != was and s._shared(), "a guest's bag, too")
	l = l.duplicate(true)
	l.mode = "Custom"
	s._on_lobby(l)
	s._read_rules()
	await wait(0.2)
	check("Big Game" in labels(Ui.modals[-1]), "the rules are read")
	l = l.duplicate(true)
	l.modifiers = [TWISTS[1]]
	s._on_lobby(l)
	await wait(0.3)
	check(Ui.modals.size() == 1 and "Haunted" in labels(Ui.modals[-1]) and not "Big Game" in labels(Ui.modals[-1]), "and follow the host")
	Ui.close_all()
	_done = true

## A room handed on keeps its Endless, though the new host has not opened it.
func test_climb_kept_endless() -> void:
	TtProfile.reset_progress()
	await title()
	var d := RulePicker.new().with({"modifiers": [], "extinction": 0, "endless": true}, 15, "", 2)
	Ui.open(d)
	await wait(0.2)
	check(d.rules().endless, "looking changes nothing")
	d.cancel()
	await wait(0.2)
	_done = true

## The Journal is read to the end without a mouse, and the arrows can leave it again.
func test_climb_journal_keys() -> void:
	await title()
	var j := Journal.new().with("Dino")
	Ui.open(j)
	await wait(0.3)
	j._say((LONG + "\n\n").repeat(12), "Long")
	await wait(0.2)
	j._scroll.grab_focus()
	for i in 60:
		await Shot.key(self, KEY_DOWN)
		if not j._scroll.has_focus():
			break
	var bar := j._scroll.get_v_scroll_bar()
	check(j._scroll.scroll_vertical >= bar.max_value - bar.page - 1 and bar.max_value > bar.page + 200, "to the last line: %d of %d" % [j._scroll.scroll_vertical, bar.max_value - bar.page])
	j._scroll.grab_focus()
	await Shot.key(self, KEY_UP)
	check(j._scroll.scroll_vertical < bar.max_value - bar.page - 1, "and back up")
	j.cancel()
	await wait(0.2)
	_done = true

## My own best is shown on either side of the weekly, and a server that knows only the better one still works.
func test_climb_weekly_mine() -> void:
	TtProfile.set_setting("server", "")
	await title()
	var s := await to("leaderboard", {"back": "weekly", "board": "Weekly"})
	var one := {"rank": 40, "score": 777, "victory": false, "floors": 20, "players": [{"name": "Me", "class": "Dino"}]}
	var two := {"rank": 50, "score": 888, "victory": false, "floors": 20, "players": [{"name": "Me", "class": "Dino"}, {"name": "Bo", "class": "Seal"}]}
	var board := {"week": s._board.get("week", ""), "date": "", "solo": [], "party": [], "mine": two, "mine_solo": one, "mine_party": two}
	for old in [false, true]:
		var b: Dictionary = board.duplicate(true)
		if old:
			b.erase("mine_solo")
			b.erase("mine_party")
		s._board = b
		s._show_side(false)
		await wait(0.2)
		check(("777" in labels(s._mine)) == not old, "alone")
		s._show_side(true)
		await wait(0.2)
		check("888" in labels(s._mine), "together")
	_done = true

## A wide name and a hero with every honour fit the profile.
func test_climb_profile() -> void:
	TtProfile.set_player_name("WWWWWWWWWWWWWWWWWWWW")
	var s := await to("profile")
	inside(s, "the profile of a wide name")
	for p: Control in s._page.get_children():
		if p is PanelContainer and p.position.y < 100:
			var v: VBoxContainer = p.get_child(0)
			var sub := Ui.label("Somebody Trying the Door", "text")
			sub.clip_text = true
			if v.get_child(2) is Label:
				sub.free()
			else:
				v.add_child(sub)
			await wait(0.05)
			check(p.get_global_rect().end.y <= 280, "a card with a title ends at %d" % p.get_global_rect().end.y)
	TtProfile.set_player_name("Regress")
	_done = true

## Pages turn one press at a time, the title is said once, and the results follow.
func test_climb_ending() -> void:
	var f := Shot.fixture("r_over_win")
	f.view.room.ending = {"id": "dino", "name": "Somebody Trying the Door", "title": "The First Rex", "pages": [LONG, "It takes until noon.", "The end."]}
	Router.current = ""
	Game.view = f.view
	Router.go("run", {}, true)
	await Router.changed
	Game.inject(f.get("events", []), f.view)
	await until(func() -> bool: return Ui.has_popup() and Ui.modals[-1] is EndingScreen and Ui.modals[-1]._at == 0, "the ending")
	var d: EndingScreen = Ui.modals[-1]
	await wait(0.4)
	inside(d, "the ending")
	await key(KEY_ENTER)
	check(d._at == 0 and not d._text.writing, "first the rest of the page")
	await key(KEY_ENTER)
	check(d._at == 1, "then the next one")
	await key(KEY_ESCAPE)
	check(Ui.modals.has(d), "Esc does not throw it away")
	await press("Skip")
	await wait(0.4)
	check("The First Rex" in labels(d), "the title is said")
	await until(func() -> bool: return not Ui.modals.has(d), "the results")
	await wait(1.0)
	check(Router.current == "run" and str(scene().room_type) == "over", "back at the summit")
	Ui.close_all()
	_done = true

## Three mountains fill the results to the brim: nothing slides under the buttons or over the seed, and all three count.
func test_climb_long_over() -> void:
	for n: int in [1, 3]:
		var f := Shot.fixture("r_over")
		var v: Dictionary = f.view.duplicate(true)
		var sum: Dictionary = v.room.summary
		var relics: Array = TtContent.all("relics").slice(0, 44).map(func(e: Dictionary) -> Dictionary: return e.relic)
		var cards: Array = TtContent.all("cards").slice(0, 80).map(func(e: Dictionary) -> Dictionary: return e.base)
		sum.players = range(n).map(func(i: int) -> Dictionary: return sum.players[i % sum.players.size()].merged({"relics": relics, "deck": cards}, true))
		sum.loop = 2
		v.merge({"mode": "Endless", "loop": 2}, true)
		v.room.victory = true
		Net.records.assign([{"kind": "loop", "class": "Dino", "value": 2, "before": 1}, {"kind": "extinction", "class": "Dino", "value": 1, "before": 0}, {"kind": "extinction", "class": "Dino", "value": 2, "before": 1}])
		Net.earned.assign(cards.slice(0, 9))
		Router.current = ""
		Game.view = v
		await to("run")
		await until(func() -> bool: return "and 9 more" in labels(scene()), "the notes")
		await wait(0.6)
		inside(scene(), "long results")
		var panels := scene().find_children("*", "PanelContainer", true, false).filter(func(p: Control) -> bool: return p.is_visible_in_tree() and p.size.y > 200)
		check(panels.size() >= 2, "both tables are there")
		for p: Control in panels:
			check(p.get_global_rect().end.y <= 326, "a table reaches down to %d" % p.get_global_rect().end.y)
		var more: Button = scene().find_child("MoreRelics", true, false)
		check(more != null and more.text == ("+4" if n == 1 else "+25"), "the rest of the relics is counted")
		await walk(more, "the rest of the relics")
		await pad(JOY_BUTTON_A)
		await wait(0.3)
		check(Ui.has_popup() and Ui.modals[-1] is RelicList, "and listed by gamepad")
		inside(Ui.modals[-1], "all relics")
		Ui.close_all()
		await wait(0.2)
		check("3 mountains climbed. The next one will still be there tomorrow." in labels(scene()), "three mountains count as three")
	Net.records.clear()
	Net.earned.clear()
	Ui.close_all()
	_done = true

## The Journal opens for everybody, with nothing told yet as well.
func test_climb_journal() -> void:
	TtProfile.reset_progress()
	await title()
	for c: String in MenuKit.CLASSES + ["Morning"]:
		var j := Journal.new().with("Dino" if c == "Morning" else c)
		Ui.open(j)
		await wait(0.2)
		j.show_story(c)
		await wait(0.1)
		inside(j, "the Journal of " + c)
		await key(KEY_ESCAPE)
		await wait(0.2)
		check(not Ui.has_popup(), "Esc closes it")
	_done = true

## The weekly board: its own tab, its own answers; Back leads to where one came from.
func test_climb_weekly_board() -> void:
	TtProfile.set_setting("server", "")
	await title()
	var s := await to("leaderboard", {"back": "weekly", "board": "Weekly"})
	check(s._weekly and s._kinds[1].button_pressed and "This week" in labels(s) and s.date() == str(TtProfile.weekly().week), "this week: %s, %s" % [s.date(), TtProfile.weekly().week])
	var one := {"rank": 1, "score": 500, "floors": 20, "victory": false, "players": [{"name": "Ann", "class": "Mammoth"}]}
	s.show_board({"date": "2026-01-01", "solo": [one], "party": [], "mine": null})
	check(not "Ann" in labels(s), "a daily does not land here")
	s.show_board({"week": s.date(), "solo": [one], "party": [], "mine": null})
	await wait(0.2)
	check("Ann" in labels(s), "a weekly does")
	inside(s, "the board")
	await press("Back")
	await until(at("lobby"), "the lobby")
	check(scene()._climb == "Weekly", "of the weekly climb")
	_done = true

# ------------------------------------------------------------------ in a fight

## Rumble fills its bar, breaks, and starts again; other clothes and pictures that are missing break nothing.
func test_climb_rumble() -> void:
	var st := func(id: String, n: int) -> Dictionary: return {"id": id, "name": id, "kind": "Buff", "text": "", "amount": n, "show_amount": true}
	await run_with("combat", func(v: Dictionary) -> void:
		var a: Dictionary = v.room.combat.allies[0]
		a.merge({"sprite": "mammoth_alt", "block": 9, "statuses": [st.call("rumble", 11), st.call("wool", 4)]}, true)
		v.players[0]["class"] = "Mammoth")
	var fight: CombatScreen = scene().room
	var u: UnitNode = fight.units[fight.me]
	check(u._rumble.visible and u._rumble.now == 11 and u.bar.wool == 4, "eleven, and four are knitted")
	var foe: Dictionary = Game.view.room.combat.enemies[0]
	var v: Dictionary = Game.view.duplicate(true)
	v.room.combat.allies[0].statuses = [st.call("wool", 4)]
	Game.inject([{"e": "status_changed", "unit": fight.me, "status": "rumble", "delta": 1, "now": 12},
		{"e": "damage", "from": fight.me, "to": foe.id, "amount": 3, "blocked": 0, "attack": false},
		{"e": "status_changed", "unit": fight.me, "status": "rumble", "delta": -12, "now": 0}], v)
	await until(func() -> bool: return not fight._fx.find_children("*", "Avalanche", true, false).is_empty() or fight._fx.get_children().any(func(n: Node) -> bool: return n is Avalanche), "the avalanche")
	await until(func() -> bool: return not u._rumble.visible, "quiet again")
	await wait(1.6)
	check(not fight._fx.get_children().any(func(n: Node) -> bool: return n is Avalanche), "the snow is gone")
	check(Pal.base("mammoth_alt") == "mammoth" and MenuKit.bark("mammoth_alt") == MenuKit.bark("mammoth"), "the same animal")
	_done = true

## Every new card can be drawn, small and big, and duo cards carry their mark.
func _all_said(views: Array) -> void:
	for i in 3:
		await get_tree().process_frame
	for v: CardView in views:
		check(not v.overflow, "%s says more than fits: %s" % [v.card.name, v.card.text])
		v.queue_free()
	views.clear()

func test_climb_cards() -> void:
	await title()
	var n := 0
	for e: Dictionary in TtContent.all("cards"):
		if e.base.pool != "Mammoth" and e.base.get("duo") == null:
			continue
		n += 1
		check(Assets.has("cards/%s.png" % e.base.id), "%s has a picture" % e.base.id)
		for k in [1, 2]:
			var v := CardView.make(e.base, k)
			scene().add_child(v)
			v.queue_free()
		if n % 10 == 0:
			await get_tree().process_frame
	check(n >= 60, "%d cards" % n)
	# Every card of every pool has room for all it says, upgraded too.
	var views := []
	for e: Dictionary in TtContent.all("cards"):
		for c: Variant in [e.base, e.get("upgraded")]:
			if c != null:
				views.append(CardView.make(c))
				scene().add_child(views[-1])
		if views.size() >= 80:
			await _all_said(views)
	await _all_said(views)
	_done = true

# ------------------------------------------------------------------ without a mouse

## Go to a control with the directional pad alone.
func walk(c: Control, what: String) -> bool:
	var been := {}
	for i in 40:
		var f := get_viewport().gui_get_focus_owner()
		if f == c:
			return true
		been[f] = int(been.get(f, 0)) + 1
		var way := c.get_global_rect().get_center() - f.get_global_rect().get_center() if f else Vector2.DOWN
		var tall := absf(way.y) > 8 and not (f and f.get_global_rect().position.y < c.get_global_rect().end.y and f.get_global_rect().end.y > c.get_global_rect().position.y)
		if been[f] % 2 == 0:
			tall = not tall
		await pad((JOY_BUTTON_DPAD_DOWN if way.y > 0 else JOY_BUTTON_DPAD_UP) if tall else (JOY_BUTTON_DPAD_RIGHT if way.x > 0 else JOY_BUTTON_DPAD_LEFT))
		if opt.has("v"):
			print("  walk ", what, " ", way, " now ", get_viewport().gui_get_focus_owner(), " ", get_viewport().gui_get_focus_owner().get_global_rect() if get_viewport().gui_get_focus_owner() else "")
		if get_viewport().gui_get_focus_owner() == f and f != null:
			await pad([JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_UP][i % 4])
	check(false, "%s cannot be reached, at %s" % [what, get_viewport().gui_get_focus_owner()])
	return false

func button(root: Node, text: String) -> Button:
	for b: Button in root.find_children("*", "Button", true, false):
		if b.is_visible_in_tree() and not b.disabled and b.text.begins_with(text):
			return b
	check(false, "no button " + text)
	return null

func push(root: Node, text: String) -> void:
	var b := button(root, text)
	if b and await walk(b, text):
		await pad(JOY_BUTTON_A)
	await wait(0.4)

## From the title into a Custom climb with rules and a look at the loadouts, with a gamepad only.
func test_climb_by_pad() -> void:
	TtProfile.set_setting("server", "")
	await title()
	TtClient.forget_local_save()
	await push(scene(), "Other Climbs")
	var d := Ui.modals.back() as ModePicker
	check(d != null, "the picker")
	if d and await walk(d._cards.Custom, "Custom"):
		await pad(JOY_BUTTON_A)
	await until(at("lobby"), "the lobby")
	await wait(0.4)
	var s := scene()
	await push(s, "Choose the rules")
	var r := Ui.modals.back() as RulePicker
	check(r != null, "the rules")
	if r:
		var ids := r._items.keys()
		if await walk(r._items[ids[-1]], "the last rule"):
			await pad(JOY_BUTTON_A)
		check(r._picked == [ids[-1]], "picked: %s" % [r._picked])
		var box := r._scroll.get_global_rect()
		check(box.grow(2).encloses(r._items[ids[-1]].get_global_rect()), "and it has been scrolled to")
		await walk(r._seed, "the seed")
		await walk(r._more, "Extinction")
		await push(r, "Done")
	check(not Ui.has_popup(), "the rules are made")
	if await walk(s._tabs.Mammoth, "Hilda"):
		await pad(JOY_BUTTON_A)
	await push(s, "Loadout")
	var l := Ui.modals.back() as LoadoutPicker
	check(l != null and l._class == "Mammoth", "her loadouts")
	if l:
		await walk(l._tabs[2], "the third one")
		await pad(JOY_BUTTON_B)
		await wait(0.3)
	await push(s, "Set out")
	await until(at("run"), "the climb")
	check(Game.view.get("mode") == "Custom" and Game.view.twists.size() == 1, "by these rules")
	check(Game.player(Game.view.me.id)["class"] == "Mammoth", "as Hilda")
	await title()
	TtClient.forget_local_save()
	_done = true

## The gate and the council, with a gamepad only.
func test_climb_votes_by_pad() -> void:
	var opts := [TWISTS[3], TWISTS[3].merged({"id": "toll_thick_hides"}, true), TWISTS[3].merged({"id": "toll_old_bones"}, true)]
	var v := room(["Me", "Other"], {})
	v.merge({"mode": "Endless", "loop": 1, "twists": []}, true)
	v.room = {"t": "toll", "next": 2, "options": opts, "votes": [], "rest": []}
	var r := await show(v)
	for i in 3:
		await walk(r._row.get_child(i), "toll %d" % i)
	await walk(r._rest, "resting")
	v = room(["Me", "Other"], {"id": "council_supper", "name": "One Pot", "text": "Short.", "options": [{"label": "A", "hint": "a", "enabled": true}, {"label": "B", "hint": "b", "enabled": true}, {"label": "C", "hint": "c", "enabled": true}], "done": false, "chapter": null,
		"council": {"kind": "vote", "voted": [], "mine": null, "reveal": [], "winner": null}})
	r = await show(v)
	r._finish()
	for i in [2, 0]:
		await walk(r._options.get_child(i), "option %d" % i)
	_done = true
