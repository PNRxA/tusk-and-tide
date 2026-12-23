extends Node
## Pictures of screens that are hard to reach, with made-up data: Bond, leaderboard, games nearby, regions, parties of four.
##   xvfb-run -a godot --path godot res://tests/looks.tscn -- --profile=LOOKS --out=DIR [--only=bond,map]

const Shot := preload("res://tests/shot.gd")
var out := ""
var only := []

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
		if a.begins_with("--only="):
			only = Array(a.trim_prefix("--only=").split(","))
	get_tree().current_scene = null
	_run.call_deferred()

func _run() -> void:
	TtProfile.set_setting("seen_howto", true)
	TtProfile.set_player_name("Looker")
	for m in ["lobby", "profile", "compendium", "join", "board", "bond", "acts", "map", "party", "tips", "hints", "dive", "names",
			"modes", "rules", "story", "council", "heroes", "toll", "ending", "journal", "acts2", "hilda", "duo", "morning", "rooms", "weekly", "strip", "pages", "readme", "long", "wordy"]:
		if only.is_empty() or m in only:
			await call("_" + m)
	Audio.quit_game()

func wait(t: float) -> void:
	await get_tree().create_timer(t).timeout

func snap(id: String, after := 0.8) -> void:
	await wait(after)
	await Shot.save(self, "%s/%s.png" % [out, id])

func open(screen: String, args := {}) -> Node:
	Router.go(screen, args, true)
	await Router.changed
	await get_tree().process_frame
	return get_tree().current_scene

func _lobby() -> void:
	var s := await open("lobby", {"mode": "solo"})
	for c in ["Dino", "Ptero"]:
		s._pick(c, false)
		await snap("lobby_" + c.to_lower())
	await open("lobby", {"mode": "daily"})
	await snap("lobby_daily")

func _profile() -> void:
	await open("profile")
	await snap("profile")

func _compendium() -> void:
	var s := await open("compendium")
	s._pool = "Ptero"
	s._fill()
	await snap("comp_cards", 1.2)
	s.get_node(s.get_path_to(s._page.find_children("*", "ScrollContainer", true, false)[-1])).scroll_vertical = 700
	await snap("comp_cards2")
	s.open_tab("Relics")
	await snap("comp_relics")
	s.open_tab("Bestiary")
	var done := []
	for e: Dictionary in TtContent.all("enemies"):
		var key := "%s_%s" % [e.get("region"), e.tier]
		if e.get("region") in ["saltmarsh", "trench", "boneyard"] and e.tier in ["Elite", "Boss"] and not key in done:
			done.append(key)
			s._beast(e, e.tier == "Boss")
			await snap("comp_" + key)

func _join() -> void:
	await open("title")
	await wait(1.0)
	var d := JoinDialog.new()
	Ui.open(d)
	await snap("join_empty", 0.4)
	Client.stop_lan_search()
	var g := {"id": "1", "address": "ws://192.168.1.5:7777", "code": "FERN", "host": "Grandpip", "players": 2, "max_players": 4, "act": 2, "floor": 21, "extinction": 3, "started": true, "daily": false, "compatible": true}
	d.show_games([g, g.merged({"id": "2", "host": "Marlow", "started": false, "extinction": 0, "players": 1}, true),
		g.merged({"id": "3", "host": "Sixteen Letters.", "players": 4, "daily": true}, true), g.merged({"id": "4", "host": "Old Timer", "compatible": false}, true)])
	await snap("join", 0.4)
	d.close(null)

func _board() -> void:
	var s := await open("leaderboard", {"back": "profile"})
	await snap("board_offline", 4.0)
	var names := ["Marlow", "Grandpip", "Sixteen Letters.", "Looker", "Bo", "Kestrel", "Ann", "Duchess", "Mud", "Oona"]
	var one := func(i: int) -> Dictionary: return {"name": names[i % 10], "class": MenuKit.CLASSES[i % 4]}
	var solo := range(10).map(func(i: int) -> Dictionary: return {"rank": i + 1, "score": 1240 - i * 97, "floors": 52 - i * 4, "victory": i < 2, "players": [one.call(i)]})
	var party := range(3).map(func(i: int) -> Dictionary: return {"rank": i + 1, "score": 940 - i * 97, "floors": 47 - i * 4, "victory": false, "players": range(4 - i).map(one)})
	s.show_board({"date": s.date(), "solo": solo, "party": party, "mine": solo[3]})
	await snap("board")
	s.show_board({"date": s.date(), "solo": solo, "party": party, "mine": solo[3].merged({"rank": 137, "score": 88, "floors": 6}, true)})
	await snap("board_far")
	s._show_side(true)
	await snap("board_party")

func _bond() -> void:
	var f := Shot.fixture("r_over")
	Game.view = f.view
	await open("run")
	Game.inject(f.events, f.view)
	await snap("over", 4.5)
	for class_ in ["Ptero", "Seal"]:
		var gain := {"class": class_, "gained": 420, "before": {"level": 0, "max_level": 5, "score": 90, "into": 90, "needed": 150}, "after": {"level": 2, "max_level": 5, "score": 510, "into": 110, "needed": 400},
			"unlocked": TtContent.bond_unlocks(class_, 1) + TtContent.bond_unlocks(class_, 2)}
		var d := BondDialog.new().with(gain)
		Ui.open(d)
		await snap("bond_%s_early" % class_, 1.2)
		await snap("bond_%s" % class_, 9.0)
		d.close(null)

func _dress(v: Dictionary, region: String, four := true) -> Dictionary:
	v = v.duplicate(true)
	v.region = region
	v.act = Regions.info(region).act
	v.act_name = Regions.info(region).name
	if four:
		var me: Dictionary = v.players[0]
		var names := ["Kite", "Grandpip", "Sixteen Letters.", "Bo"]
		var list := []
		for i in 4:
			list.append(me.duplicate(true).merged({"id": int(me.id) if i == 0 else 90 + i, "name": names[i], "class": MenuKit.CLASSES[3 - i], "ready": i == 2, "connected": i != 3}, true))
		v.players = list
	return v

func _acts() -> void:
	var f := Shot.fixture("r_map_start")
	for r in ["saltmarsh", "trench", "boneyard", "long_night"]:
		Game.view = _dress(f.view, r, false)
		await open("run")
		var c := ActCard.new()
		c._build(Game.view)
		get_tree().current_scene.add_child(c)
		await snap("act_" + r, 1.6)

func _map() -> void:
	var f := Shot.fixture("r_map")
	for e in [["saltmarsh", "admiral_archelon"], ["trench", "the_pale_shark"], ["boneyard", "the_undertaker"], ["fernwild", "old_crocodile"]]:
		Game.view = _dress(f.view, e[0])
		Game.view.boss = e[1]
		await open("run")
		Game.inject([], Game.view)
		await snap("map_" + e[0], 1.6)

func _party() -> void:
	for id in ["r_rewards", "r_rewards_pick", "r_rewards_boss", "r_shop", "r_rest", "r_treasure_open", "r_event"]:
		var f := Shot.fixture(id)
		Game.view = _dress(f.view, "trench" if id == "r_rewards" else "saltmarsh")
		await open("run")
		Game.inject([], Game.view)
		await snap("four_" + id.trim_prefix("r_"), 2.0)

func _tips() -> void:
	var f := Shot.fixture("marsh")
	Game.view = f.view
	await open("run")
	Game.inject([], f.view)
	await wait(2.0)
	for at in [[2, 100], [600, 200], [230, 244], [320, 300], [600, 12], [110, 11]]:
		await Shot.move(self, Vector2(at[0], at[1]))
		await snap("tip_%d_%d" % at, 0.5)

func _hints() -> void:
	TtProfile.set_setting("hints_seen", [])
	var f := Shot.fixture("marsh")
	f.view.players = f.view.players.slice(0, 1)
	f.view.room.combat.allies = f.view.room.combat.allies.slice(0, 1)
	Game.view = f.view
	await open("run")
	Game.inject([], f.view)
	await wait(1.5)
	for id in Hints.ALL:
		if id == "end_turn":
			for c: Dictionary in f.view.room.combat.hand:
				c.playable = false
			Game.inject([], f.view)
		await snap("hint_" + id, 1.8)
		get_tree().current_scene.find_children("*", "Hints", true, false)[0].done(id)
	for name_: String in ["trench_boss", "bones", "boss", "coop", "act3"]:
		TtProfile.set_setting("hints_seen", [])
		Game.view = Shot.fixture(name_).view
		await open("run")
		Game.inject([], Game.view)
		await snap("hint_at_" + name_, 3.5)

## A dive from above, picture by picture.
func _dive() -> void:
	var f := Shot.fixture("bones")
	Game.view = f.view
	await open("run")
	Game.inject([], f.view)
	await wait(2.0)
	var card: Dictionary = f.view.room.combat.hand[1]
	var v: Dictionary = f.view.duplicate(true)
	v.room.combat.hand = v.room.combat.hand.filter(func(c: Dictionary) -> bool: return c.uid != card.uid)
	v.room.combat.allies[0].statuses.remove_at(0)
	Engine.time_scale = 0.15
	Game.inject([{"e": "card_played", "player": 1, "unit": 1, "card": card, "target": 10}, {"e": "status_changed", "unit": 1, "status": "altitude", "delta": -3, "now": 0}], v)
	var sheet := Image.create(480 * 4, 270 * 5, false, Image.FORMAT_RGB8)
	for i in 20:
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		img.convert(Image.FORMAT_RGB8)
		img.resize(640, 360, Image.INTERPOLATE_NEAREST)
		sheet.blit_rect(img, Rect2i(100, 60, 480, 270), Vector2i(i % 4 * 480, i / 4 * 270))
		await wait(0.03)
	Engine.time_scale = 1.0
	sheet.save_png("%s/dive.png" % out)

## Long card names under the corner of Kite's frame, small and big.
func _names() -> void:
	await open("title")
	var c := ColorRect.new()
	c.color = Pal.NIGHT
	c.size = Vector2(640, 360)
	get_tree().current_scene.add_child(c)
	var all: Array = TtContent.all("cards").filter(func(e: Dictionary) -> bool: return e.base.pool == "Ptero")
	all.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.base.name.length() > b.base.name.length())
	var long: Array = TtContent.all("cards").filter(func(e: Dictionary) -> bool: return e.base.pool != "Ptero" and e.base.name.length() > 14)
	long.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.base.name.length() > b.base.name.length())
	for i in 24:
		var v := CardView.make(all[i].base if i < 14 else long[(i - 14) * 5].base, 1, i >= 8)
		v.position = Vector2(2 + i % 8 * 80, 2 + (0 if i < 8 else 50 + i / 8 * 62))
		c.add_child(v)
	await snap("names")
	for i in 4:
		var v := CardView.make(all[i * 4].base, 2)
		v.position = Vector2(2 + i * 160, 130)
		c.add_child(v)
	await snap("names_big")

# ------------------------------------------------------------------ the second expansion

func _modes() -> void:
	await open("title")
	await wait(1.0)
	var d := ModePicker.new().with()
	Ui.open(d)
	await snap("modes", 0.5)
	d.close(null)
	await wait(0.2)

func _rules() -> void:
	await open("title")
	await wait(1.0)
	var d := RulePicker.new().with({"modifiers": ["big_game", "head_start", "haunted"], "extinction": 3}, 6)
	Ui.open(d)
	await snap("rules", 0.5)
	d.show_feel("Chosen")
	await snap("rules_chosen", 0.3)
	d.close(null)
	await wait(0.2)
	var t := TWISTS + [TWISTS[3].merged({"count": 3}, true)]
	var r := RulesDialog.new().with("Rules of the week", t, 135, "The same for everybody until Monday.", true)
	Ui.open(r)
	await snap("rules_read", 0.5)
	r.close(null)
	await wait(0.2)

const TWISTS := [
	{"id": "big_game", "name": "Big Game", "text": "Enemies have 25% more HP.", "score_pct": 10, "toll": false, "count": 1},
	{"id": "haunted", "name": "Haunted", "text": "At the start of every fight, shuffle a Regret into your draw pile.", "score_pct": 10, "toll": false, "count": 1},
	{"id": "head_start", "name": "Head Start", "text": "Start with 2 random relics.", "score_pct": -10, "toll": false, "count": 1},
	{"id": "toll_sharp_teeth", "name": "Sharp Teeth", "text": "Enemies deal 10% more damage.", "score_pct": 5, "toll": true, "count": 2}]

const CHAPTER := "The stream is hardly a stream. It is about as deep as a puddle with ambitions, and at the bottom of it, in the clay, is a footprint. It has three toes. There is a notch in the middle one.\n\nYou know that notch. You have looked at it every morning of your life, on the end of your own foot.\n\nThis foot is four times as large. The edges are *sharp*. The frogs have gone quiet, and they are all looking at you, as people look at somebody who has just been handed a letter."

func _event(names: Array, more: Dictionary) -> Dictionary:
	var v: Dictionary = _dress(Shot.fixture("r_event").view, "fernwild")
	v.act_name = "The Fernwild"
	v.players = v.players.slice(0, maxi(1, names.size()))
	for i in names.size():
		v.players[i].merge({"name": names[i], "ready": false, "connected": true}, true)
	v.room.merge(more, true)
	return v

func _show(v: Dictionary, events := []) -> Node:
	Game.view = v
	var s := await open("run")
	Game.inject(events, v)
	return s

func _story() -> void:
	var opts := [{"label": "Put your foot in it", "hint": "Heal 12 HP.", "enabled": true}, {"label": "Follow the water up", "hint": "Upgrade a card.", "enabled": true}, {"label": "Tell the frogs that it is yours", "hint": "Gain 40 Gold.", "enabled": true}]
	for n in [["Looker"], ["Looker", "Grandpip", "Sixteen Letters."]]:
		var v := _event(n, {"id": "story_dino_1", "name": "Three Toes and a Notch", "text": CHAPTER, "options": opts, "done": false, "chapter": 1})
		v.players[0]["class"] = "Dino"
		await _show(v)
		var id := "story" if n.size() == 1 else "story_party"
		await snap(id + "_telling", 3.5)
		get_tree().current_scene.room._finish()
		await snap(id, 0.5)
		var d := v.duplicate(true)
		d.room.merge({"options": [], "done": true, "text": "It does not fit. There is room in there for you and a picnic. You stand in it anyway until your foot goes numb.\n\nWhen you look up, the frogs have moved over."}, true)
		Game.inject([{"e": "story_advanced", "player": v.me.id, "class": "Dino", "chapter": 1, "flags": []}], d)
		await snap(id + "_turn", 0.2)
		get_tree().current_scene.room._finish()
		await snap(id + "_done", 0.7)

func _council() -> void:
	var opts := [{"label": "Porridge", "hint": "Everybody heals 20% of their max HP. Outvoted: heal 5 HP.", "enabled": true}, {"label": "The mushrooms", "hint": "Everybody upgrades 2 random cards and loses 8 HP. Outvoted: heal 5 HP.", "enabled": true}, {"label": "Sell the pot", "hint": "Everybody gains 60 Gold. Outvoted: heal 5 HP.", "enabled": true}]
	var text := "There is one pot, and there are several opinions. Somebody has found some mushrooms. Somebody knows a man who would pay good money for the pot. Somebody has said \"porridge\", in the voice of a person who is quite ready to say it again."
	for kind: String in ["vote", "secret"]:
		var v := _event(["Looker", "Grandpip", "Sixteen Letters.", "Bo"], {"id": "council_supper", "name": "One Pot", "text": text, "options": opts, "done": false, "council": {"kind": kind, "voted": [], "mine": null, "reveal": [], "winner": null}})
		var ids: Array = v.players.map(func(p: Dictionary) -> int: return int(p.id))
		await _show(v)
		await wait(1.0)
		get_tree().current_scene.room._finish()
		var w := v.duplicate(true)
		w.room.council.merge({"voted": [ids[0], ids[2]], "mine": 1}, true)
		Game.inject([], w)
		await snap("council_" + kind, 0.6)
		var d := w.duplicate(true)
		d.room.merge({"options": [], "done": true, "text": "It is beige. It is filling. Nobody says thank you, and everybody has seconds.\n\nYou make yourself a small piece of toast, by yourself, with your back to everybody."}, true)
		d.room.council.merge({"voted": ids, "reveal": [[ids[0], 1], [ids[1], 0], [ids[2], 0], [ids[3], 2]], "winner": 0 if kind == "vote" else null}, true)
		Game.inject([{"e": "council_decided", "winner": 0}], d)
		await snap("council_%s_reveal" % kind, 1.0)
		await snap("council_%s_done" % kind, 2.5)

func _heroes() -> void:
	var s := await open("lobby", {"mode": "solo"})
	for c in ["Mammoth", "Seal"]:
		s._pick(c, false)
		await snap("lobby_" + c.to_lower())
	for id in ["Weekly", "Custom", "Endless", "Daily"]:
		s = await open("lobby", {"mode": "solo", "climb": id})
		if id == "Custom":
			s._rules = {"modifiers": ["big_game", "haunted", "head_start"], "extinction": 4, "endless": true, "seed": "FERNS"}
			s._refresh()
		await snap("lobby_" + id.to_lower())
	Ui.open(LoadoutPicker.new().with("Mammoth"))
	await snap("loadouts", 0.6)
	Ui.modals[-1].show_one(1)
	await snap("loadouts_locked", 0.5)
	Ui.close_all()
	await wait(0.2)

func _toll() -> void:
	var opts := [TWISTS[3].merged({"count": 1}, true), {"id": "toll_thick_hides", "name": "Thick Hides", "text": "Enemies have 15% more HP.", "score_pct": 5, "toll": true, "count": 1}, {"id": "toll_old_bones", "name": "Old Bones", "text": "Campfires heal 15% less of your max HP.", "score_pct": 5, "toll": true, "count": 1}]
	for n in [["Looker"], ["Looker", "Grandpip", "Sixteen Letters.", "Bo"]]:
		var v := _event(n, {})
		v.merge({"mode": "Endless", "loop": 1, "twists": [TWISTS[3]], "score_pct": 110, "act": 4}, true)
		v.room = {"t": "toll", "next": 2, "options": opts, "votes": [], "rest": []}
		if n.size() > 1:
			v.room.votes = [[v.players[1].id, 0], [v.players[2].id, 0]]
			v.room.rest = [v.players[0].id]
		await _show(v)
		await snap("toll" if n.size() == 1 else "toll_party", 1.2)

const PAGES := ["The star has gone, and nobody has told your legs. You walk down through the first real morning since you were small, a little way behind everybody, with your arms folded. Somewhere below they are singing. The bird is asleep on your head.\n\nSo you are the only one who hears it. It is not much of a noise. It is the noise of somebody in a small dark room, trying the door.", "It takes until noon. You do not help."]

func _ending() -> void:
	var f := Shot.fixture("r_over_win")
	f.view.room.ending = {"id": "dino", "name": "Somebody Trying the Door", "title": "The First Rex", "pages": PAGES}
	Game.view = f.view
	await open("run")
	Game.inject(f.get("events", []), f.view)
	await snap("ending", 5.5)
	var d: Modal = Ui.modals[-1]
	d._forward()
	d._forward()
	d._forward()
	await snap("ending_2", 0.4)
	d._forward()
	await snap("ending_title", 1.2)
	await snap("ending_over", 8.0)

## Results of a climb that went on and on: three packs full of relics, or one with a deck of eighty.
func _long() -> void:
	for n: int in [1, 3]:
		var f := Shot.fixture("r_over")
		var v: Dictionary = f.view.duplicate(true)
		var sum: Dictionary = v.room.summary
		var relics: Array = TtContent.all("relics").slice(0, 44).map(func(e: Dictionary) -> Dictionary: return e.relic)
		var cards: Array = TtContent.all("cards").slice(0, 80).map(func(e: Dictionary) -> Dictionary: return e.base)
		sum.players = range(n).map(func(i: int) -> Dictionary:
			var q: Dictionary = sum.players[i % sum.players.size()].duplicate(true)
			q.relics = relics
			q.deck = cards
			return q)
		sum.loop = 3
		v.mode = "Endless"
		v.room.victory = n == 1
		Net.records.assign([{"kind": "loop", "class": "Dino", "value": 3, "before": 1}])
		Net.earned.assign(cards.slice(0, 9))
		Game.view = v
		await open("run")
		await snap("long_%d" % n, 7.0)
		if n == 1:
			Ui.open(RelicList.new().with("Rexa's Relics", relics))
			await snap("relic_list", 0.6)
			Ui.close_all()

## The cards with the most to say, base and upgraded, in the hand's size and the large one.
func _wordy() -> void:
	var v := Control.new()
	Router.go("title", {}, true)
	await Router.changed
	add_child(v)
	v.z_index = 50
	var dark := ColorRect.new()
	dark.color = Pal.NIGHT
	dark.size = Vector2(640, 360)
	v.add_child(dark)
	var names := ["The Whole Mountain", "Room for a Thousand", "Fish Supper", "Well-Worn Path", "Air Cousins"]
	var all: Array = TtContent.all("cards").filter(func(e: Dictionary) -> bool: return e.base.name in names)
	for i in all.size():
		for u in 2:
			var c := CardView.make(all[i].base if u == 0 else all[i].upgraded)
			c.position = Vector2(8 + i * 126, 20 + u * 130)
			v.add_child(c)
	await snap("wordy_hand", 0.5)
	for i in all.size():
		for u in 2:
			var c := CardView.make(all[i].base if u == 0 else all[i].upgraded, 2)
			c.position = Vector2(8 + (i * 2 + u) % 4 * 158, 130 if false else 70)
			v.add_child(c)
			if (i * 2 + u) % 4 == 3 or i * 2 + u == all.size() * 2 - 1:
				await snap("wordy_big_%d" % ((i * 2 + u) / 4), 0.5)
	v.queue_free()

func _journal() -> void:
	await open("profile")
	await snap("profile5")
	var j := Journal.new().with("Seal")
	Ui.open(j)
	await snap("journal_empty", 0.6)
	j.show_story("Morning")
	await snap("journal_morning", 0.8)
	j.close(null)
	await wait(0.2)

func _acts2() -> void:
	var f := Shot.fixture("r_map_start")
	Game.view = _dress(f.view, "hollow_star", false)
	Game.view.boss = "The First Morning"
	Game.view.merge({"mode": "Endless", "loop": 2, "twists": TWISTS, "score_pct": 130}, true)
	await open("run")
	var c := ActCard.new()
	c._build(Game.view)
	get_tree().current_scene.add_child(c)
	await snap("act_hollow", 1.6)
	c.queue_free()
	Game.inject([], Game.view)
	await snap("map_hollow", 1.6)

func _hero_fight(n: int, sprites := ["mammoth", "seal_alt", "hyrax", "ptero"]) -> Dictionary:
	TtProfile.set_setting("hints_seen", Hints.ALL.keys())
	var v: Dictionary = _dress(Shot.fixture("coop").view, "fernwild")
	var c: Dictionary = v.room.combat
	var one: Dictionary = c.allies[0]
	c.allies = []
	for i in n:
		var a: Dictionary = one.duplicate(true)
		var up: String = Pal.base(sprites[i]).capitalize()
		a.merge({"id": 1 + i, "sprite": sprites[i], "player": v.players[i].id, "name": v.players[i].name, "statuses": [], "block": 0, "hp": 71, "max_hp": 84}, true)
		v.players[i]["class"] = up
		c.allies.append(a)
	for e: Dictionary in c.enemies:
		e.id = int(e.id) + 100
	v.players = v.players.slice(0, n)
	var st := func(id: String, amount: int) -> Dictionary:
		var d := Game.content("statuses", id)
		return {"id": id, "name": d.get("name", id), "kind": d.get("kind", "Buff"), "text": d.get("text", ""), "amount": amount, "show_amount": true}
	c.allies[0].statuses = [st.call("rumble", 10), st.call("wool", 9)]
	c.allies[0].block = 14
	c.hand = []
	var ids := ["trample", "headbutt", "stomp", "wool_coat", "dig_in"]
	var pool: Array = TtContent.all("cards").filter(func(e: Dictionary) -> bool: return e.base.pool == "Mammoth")
	for i in 5:
		c.hand.append(pool[i * 9].base.duplicate(true).merged({"uid": 500 + i, "playable": true}, true))
	return v

func _film(id: String, n: int, step := 0.07, crop := Rect2i(100, 60, 480, 270)) -> void:
	var sheet := Image.create(crop.size.x * 4, crop.size.y * (n / 4), false, Image.FORMAT_RGB8)
	for i in n:
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		img.convert(Image.FORMAT_RGB8)
		img.resize(640, 360, Image.INTERPOLATE_NEAREST)
		sheet.blit_rect(img, crop, Vector2i(i % 4 * crop.size.x, i / 4 * crop.size.y))
		await wait(step)
	sheet.save_png("%s/%s.png" % [out, id])

func _hilda() -> void:
	for n in [1, 4]:
		var v := _hero_fight(n)
		await _show(v)
		await snap("hilda_%d" % n, 2.0)
		var foes: Array = v.room.combat.enemies
		var after: Dictionary = v.duplicate(true)
		after.room.combat.allies[0].statuses.remove_at(0)
		var card: Dictionary = v.room.combat.hand[2].duplicate(true).merged({"tags": ["stomp"], "kind": "Attack"}, true)
		after.room.combat.hand = after.room.combat.hand.filter(func(c: Dictionary) -> bool: return c.uid != card.uid)
		var events := [{"e": "card_played", "player": v.me.id, "unit": 1, "card": card, "target": foes[0].id},
			{"e": "damage", "from": 1, "to": foes[0].id, "amount": 9, "blocked": 0, "attack": true},
			{"e": "status_changed", "unit": 1, "status": "rumble", "delta": 2, "now": 12}]
		for f: Dictionary in foes:
			events.append({"e": "damage", "from": 1, "to": f.id, "amount": 24, "blocked": 0, "attack": false})
		events.append({"e": "status_changed", "unit": 1, "status": "rumble", "delta": -12, "now": 0})
		Engine.time_scale = 0.15
		Game.inject(events, after)
		await _film("avalanche_%d" % n, 24, 0.045)
		Engine.time_scale = 1.0
		await wait(2.0)

func _duo() -> void:
	var duos: Array = TtContent.all("cards").filter(func(e: Dictionary) -> bool: return e.base.get("duo") != null)
	print("duo cards ", duos.size())
	var v := _hero_fight(4)
	v.room.combat.hand = []
	for i in 5:
		v.room.combat.hand.append(duos[i * 4 % duos.size()].base.duplicate(true).merged({"uid": 700 + i, "playable": true}, true))
	await _show(v)
	await snap("duo_hand", 2.0)
	var card: Dictionary = v.room.combat.hand[1]
	var after: Dictionary = v.duplicate(true)
	after.room.combat.hand.remove_at(1)
	Engine.time_scale = 0.2
	Game.inject([{"e": "card_played", "player": v.me.id, "unit": 1, "card": card, "target": null}], after)
	await _film("duo_play", 12)
	Engine.time_scale = 1.0
	await open("title")
	var c := ColorRect.new()
	c.color = Pal.NIGHT
	c.size = Vector2(640, 360)
	get_tree().current_scene.add_child(c)
	for i in mini(duos.size(), 20):
		var k := CardView.make(duos[i].base, 1, i >= 14)
		k.position = Vector2(4 + i % 7 * 90, 4 + i / 7 * 116)
		c.add_child(k)
	await snap("duo_all")
	for i in 4:
		var k := CardView.make(duos[i * 5].base, 2)
		k.position = Vector2(2 + i * 160, 130)
		c.add_child(k)
	await snap("duo_big")

func _morning() -> void:
	TtProfile.set_setting("hints_seen", Hints.ALL.keys())
	for form: String in ["the_first_morning", "first_morning_waking", "first_morning_risen"]:
		var v: Dictionary = _dress(Shot.fixture("boss").view, "hollow_star", false)
		var c: Dictionary = v.room.combat
		var d := Game.content("enemies", form)
		c.enemies = [c.enemies[0].merged({"sprite": form, "name": d.get("name", form)}, true)]
		c.encounter = "The First Morning"
		await _show(v)
		await snap(form, 2.0)

## Rooms of every kind, as the host and as a guest.
func _rooms() -> void:
	var base: Dictionary = Shot.fixture("r_lobby").view
	var who := [["Bramble", "Dino", "", false], ["Sixteen Letters.", "Mammoth", "The Unhurried", true], ["Pip_the_Third", "Hyrax", "", false], ["WWWWWWWWWWWWWWWW", "Seal", "Keeper of the Lost Tide", false]]
	var ps := []
	for i in 4:
		ps.append({"id": Client.player_id() + i, "name": who[i][0], "class": who[i][1], "ready": i == 1, "connected": i != 2, "loadout": "", "title": who[i][2] if who[i][2] != "" else null, "alt": i == 3})
	for id in ["Standard", "Daily", "Weekly", "Custom", "Endless"]:
		for host in [1, 2]:
			var l: Dictionary = base.duplicate(true)
			l.merge({"host": Client.player_id() + host - 1, "mode": id, "daily": id == "Daily", "public": id == "Standard", "players": ps, "seed": "FERNS" if id == "Custom" else null, "endless": id in ["Endless", "Custom"], "modifiers": TWISTS.slice(0, 4) if id == "Custom" else TWISTS.slice(0, 3) if id == "Weekly" else [], "score_pct": 125 if id == "Custom" else 100}, true)
			Game.lobby = l
			var s := await open("lobby", {"mode": "host" if host == 1 else "join", "code": "KELP7"})
			s._on_lobby(l)
			await snap("room_%s_%s" % [id.to_lower(), "host" if host == 1 else "guest"], 0.5)
	Game.lobby = {}

func _weekly() -> void:
	var s := await open("leaderboard", {"back": "weekly", "board": "Weekly"})
	await wait(3.0)
	var solo := range(10).map(func(i: int) -> Dictionary: return {"rank": i + 1, "score": 1840 - i * 97, "floors": 52 - i * 4, "victory": i < 2, "players": [{"name": ["Marlow", "Grandpip", "Sixteen Letters.", "Looker"][i % 4], "class": MenuKit.CLASSES[i % 5]}]})
	s.show_board({"week": s.date(), "solo": solo, "party": [], "mine": solo[3]})
	await snap("board_weekly")
	await open("title")
	await wait(1.0)
	Ui.open(HostDialog.new())
	await snap("host_dialog", 0.5)
	Ui.close_all()
	await wait(0.2)

func _strip() -> void:
	for n in [2, 5, 10]:
		var v: Dictionary = _dress(Shot.fixture("r_map").view, "fernwild")
		var t := []
		for i in n:
			t.append(TWISTS[i % TWISTS.size()])
		v.merge({"twists": t, "mode": "Custom", "endless": true, "loop": 3, "score_pct": 145}, true)
		await _show(v)
		await snap("strip_%d" % n, 2.0)
	get_tree().current_scene._bar.show_rules()
	await snap("strip_open", 0.6)
	Ui.close_all()
	await wait(0.2)
	TtProfile.set_setting("hints_seen", Hints.ALL.keys())
	var f: Dictionary = _hero_fight(4)
	f.merge({"twists": TWISTS.slice(0, 4), "mode": "Custom", "endless": true, "loop": 2, "score_pct": 145}, true)
	await _show(f)
	await snap("strip_fight", 2.0)

## The longest pages of the real stories.
func _pages() -> void:
	var all := []
	for f: Array in [["story_mammoth_1", 1], ["story_seal_2", 2], ["story_dino_4", 4]]:
		var e := Game.content("events", f[0])
		var at := {"text": "You offer to go round. It would take about a fortnight. They say that it is quite all right.\n\n\"You are flat in the third line,\" says the oldest goose. \"Otherwise, very nice. Where did you get it?\"\n\nYou open your mouth to tell her, because you always know. You remember everybody who ever passed you a cup, and what the weather was, and whether they had one themselves. It is only polite. You go back along the song, to see who is at the other end. You go right back, to where there is nothing but wool and a smell of snow. The song is there already, and somebody is humming it, who is not you."}
		var n: int = f[1]
		var opts := []
		for i in (n if n < 4 else 1):
			opts.append({"label": "\"Do you know?\" you say.", "hint": "Geese keep things.", "enabled": true})
		var v := _event(["Looker"], {"id": f[0], "name": e.get("name", "The Third Line"), "text": at.text, "options": opts, "done": false, "chapter": n})
		await _show(v)
		get_tree().current_scene.room._finish()
		await snap("page_%d" % n, 0.8)

## The pictures of the second expansion for the README.
func _readme() -> void:
	var v := _hero_fight(3)
	var after: Dictionary = v.duplicate(true)
	after.room.combat.allies[0].statuses.remove_at(0)
	await _show(v)
	await wait(2.0)
	var events := [{"e": "status_changed", "unit": 1, "status": "rumble", "delta": 2, "now": 12}]
	for f: Dictionary in v.room.combat.enemies:
		events.append({"e": "damage", "from": 1, "to": f.id, "amount": 24, "blocked": 0, "attack": false})
	events.append({"e": "status_changed", "unit": 1, "status": "rumble", "delta": -12, "now": 0})
	Engine.time_scale = 0.12
	Game.inject(events, after)
	await wait(0.62)
	Engine.time_scale = 0.01
	await snap("avalanche", 0.0)
	Engine.time_scale = 1.0
	await wait(2.0)
	v = _hero_fight(4)
	v = _dress(v, "hollow_star", false)
	var c: Dictionary = v.room.combat
	c.tier = "Boss"
	c.encounter = "The First Morning"
	c.enemies = [c.enemies[0].merged({"sprite": "first_morning_risen", "name": "The First Morning", "hp": 188, "max_hp": 520, "block": 0}, true)]
	c.allies[1].statuses = []
	v.floor = 60
	await _show(v)
	await snap("first-morning", 2.5)
