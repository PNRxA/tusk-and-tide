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
var _names := {}

func _ready() -> void:
	client = Client
	client.game_updated.connect(_on_game)
	client.lobby_updated.connect(_on_lobby)
	client.left.connect(func() -> void: view = {}; lobby = {})
	client.error.connect(_on_error)
	client.disconnected.connect(_on_disconnected)
	client.reconnecting.connect(func(attempt: int, _delay: float, _why: String) -> void:
		if attempt == 1: Ui.toast("Connection lost. Reconnecting...", "bad"))
	client.connected.connect(func(_id: int, resumed: bool) -> void:
		if resumed: Ui.toast("Welcome back.", "good"))
	client.achievement_unlocked.connect(func(a: Dictionary) -> void:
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

func _on_error(_code: String, message: String) -> void:
	Audio.sfx("ui_error")
	Ui.toast(message, "bad")

func _on_disconnected(_code: String, reason: String) -> void:
	view = {}
	lobby = {}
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

## Calls a TtContent function that takes an id; {} when it does not exist or knows nothing.
func content(fn: String, id: String) -> Dictionary:
	var key := fn + ":" + id
	if not _names.has(key):
		var r: Variant = null
		if ClassDB.class_has_method("TtContent", fn):
			r = ClassDB.class_call_static("TtContent", fn, id)
		_names[key] = r if r is Dictionary else {}
	return _names[key]

## Display name for a content id, e.g. name_of("relic", "warm_stone").
func name_of(kind: String, id: String) -> String:
	return str(content(kind, id).get("name", id.capitalize()))

## Help for a [kw=id] link: {title, text}. Ids are statuses, rules keywords or "card:<id>".
func help(id: String) -> Dictionary:
	if id.begins_with("card:"):
		var c := content("card", id.substr(5))
		return {"title": c.get("name", id.substr(5).capitalize()), "text": c.get("text", "")}
	var s := content("status", id)
	if s.is_empty():
		s = content("keyword", id)
	var t := str(s.get("text", s.get("description", "")))
	return {"title": s.get("name", id.capitalize()), "text": t, "icon": Assets.find("statuses/%s.png" % id)}
