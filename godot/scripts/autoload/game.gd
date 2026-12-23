extends Node
## What the rest of the interface talks to: the connection, the newest view and the content lookups.
## Commands go straight to `Game.client` (see docs/CLIENT_API.md).

## Every `game_updated`, in order. `view` is already stored in `Game.view`.
signal updated(events: Array, view: Dictionary)
signal lobby_changed(lobby: Dictionary)

var client: TtClient
var view := {}
var lobby := {}
## Keep the run screen from replacing the current screen (tests with recorded views).
var offline_view := false
## Where the party stood on the map last time it was drawn: [act, node]. For the map only.
var map_token := [0, -1]
var _names := {}
var _was_lost := false
var _removed := false

func _ready() -> void:
	client = Client
	client.game_updated.connect(_on_game)
	client.lobby_updated.connect(_on_lobby)
	client.left.connect(_on_left)
	client.error.connect(_on_error)
	client.disconnected.connect(_on_disconnected)
	client.reconnecting.connect(func(attempt: int, _delay: float, _why: String) -> void:
		if attempt == 1:
			_was_lost = true)	# Net shows the notice
	client.connected.connect(func(_id: int, resumed: bool) -> void:
		if resumed and _was_lost:
			Ui.toast("Welcome back.", "good")
		_was_lost = false)
	client.achievement_unlocked.connect(func(a: Dictionary) -> void:
		# It is known before the blow that earned it has landed on screen.
		await get_tree().process_frame
		while Router.current == "run" and get_tree().current_scene and get_tree().current_scene.get("_pumping"):
			await get_tree().process_frame
		if view.get("room", {}).get("t", "") == "over":
			return	# the last screen lists them
		Audio.sfx("reward")
		Ui.toast("Achievement: %s" % a.name, "gold"))

func _on_game(events: Array, v: Dictionary) -> void:
	view = v
	lobby = {}
	if Router.current != "run":
		Router.go("run")
	updated.emit(events, v)

func _on_lobby(l: Dictionary) -> void:
	lobby = l
	lobby_changed.emit(l)

## On the last screen of a run, which stays whatever becomes of the room and the connection.
func at_results() -> bool:
	return Router.current == "run" and view.get("room", {}).get("t", "") == "over"

## The room is gone, or no longer ours. Only leaving on purpose needs no words.
func _on_left(reason: String) -> void:
	if at_results():
		return
	view = {}
	lobby = {}
	if reason == "requested" or not Router.current in ["run", "lobby"]:
		return
	client.disconnect_from_server()
	if not _removed:	# that was said already
		Ui.toast("The room was closed." if reason == "closed" else "Your seat in that room is gone.", "bad")
	_removed = false
	Router.go("title")

func _on_error(code: String, message: String) -> void:
	# A friend who closes their game is not a server that comes back. What it is follows in a moment.
	if code == "server_restarting" and str(client.server_url()).begins_with(Net.LILYPAD) and not Net.dedicated:
		return
	if code in Net.CODE_STAYS:
		return	# Net asks what to do about it
	_removed = code == "removed"
	Audio.sfx("ui_error")
	if not Net.joining:
		Ui.toast(message, "bad")

func _on_disconnected(code: String, reason: String) -> void:
	if Net.quiet or Net.joining:
		return	# the screen that asked stays and says so
	if at_results():
		lobby = {}
		Ui.toast(reason if reason != "" else "Disconnected.")
		return
	view = {}
	lobby = {}
	if not code.begins_with("online_"):	# Net asks whether to try again
		Ui.toast(reason if reason != "" else "Disconnected.", "bad")
	Router.go("title")

## Feed a view without a server (tests, previews).
func inject(events: Array, v: Dictionary) -> void:
	_on_game(events, v)

func my_id() -> int:
	return int(view.me.id) if view.has("me") else -1

## PlayerSummary by id, or {}.
func player(id: int) -> Dictionary:
	for p in view.get("players", []):
		if int(p.id) == id:
			return p
	return {}

func is_me(id: int) -> bool:
	return id == my_id()

# -------------------------------------------------------------- content lookups

## A compendium entry (see TtContent in docs/CLIENT_API.md), or {}. Sections: cards, relics, potions, enemies, statuses, keywords, events.
func content(section: String, id: String) -> Dictionary:
	var key := section + ":" + id
	if not _names.has(key):
		_names[key] = TtContent.find(section, id)
	return _names[key]

## The CardView / RelicView / PotionView / status entry behind an id, or {}.
func thing(section: String, id: String) -> Dictionary:
	var e := content(section, id)
	return e.get({"cards": "base", "relics": "relic", "potions": "potion"}.get(section, ""), e)

## Display name for a content id, e.g. name_of("relics", "warm_stone").
func name_of(section: String, id: String) -> String:
	return str(thing(section, id).get("name", id.capitalize()))

## Help for a [kw=id] link: {title, text, icon}. Ids are statuses, rules keywords or "card:<id>".
func help(id: String) -> Dictionary:
	if id.begins_with("card:"):
		var c := thing("cards", id.substr(5))
		return {"title": c.get("name", id.substr(5).capitalize()), "text": c.get("text", ""), "color": Pal.of_rarity(c.get("rarity", ""))}
	var s := content("statuses", id)
	if s.is_empty():
		s = content("keywords", id)
	var pic := Assets.find("statuses/%s.png" % id)
	return {"title": s.get("name", id.capitalize()), "text": str(s.get("text", "")), "icon": pic if pic else Assets.find("keywords/%s.png" % id)}
