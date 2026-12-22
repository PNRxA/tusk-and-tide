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
	for m in ["lobby", "profile", "compendium", "join", "board", "bond", "acts", "map", "party", "tips", "hints", "dive", "names"]:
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
