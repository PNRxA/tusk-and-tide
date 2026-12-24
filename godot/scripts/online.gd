class_name Online
## Playing with friends anywhere, with a code (Lilypad, see "Online with a code" in docs/CLIENT_API.md): what the screens
## need to know of it, in one place, and the few pieces of interface that show it everywhere alike.

## Made-up answers for tests and pictures: `problem`, `host`, `join`. Empty: ask the real thing.
static var fake := {}

## Why there is no online play with a code; "" when there is.
static func problem() -> String:
	return fake.problem if fake.has("problem") else TtClient.online_problem()

static func available() -> bool:
	return problem() == ""

## {status, code, open, error, error_code, guests, max_guests} of the game we host, or {}.
static func host() -> Dictionary:
	return fake.host if fake.has("host") else Client.online_host()

## Who is connected to it: `guests` without the dead connections of friends who are back already, which linger for half a minute.
static func guests() -> Array:
	return host().get("guests", []).filter(func(g: Dictionary) -> bool: return int(g.get("player", 0)) > 0 or not _seated.has(str(g.id)))

## Connections that have had a seat. Net keeps this up.
static var _seated := {}
static func note_seats(info: Dictionary) -> void:
	if info.is_empty():
		_seated.clear()
	for g: Dictionary in info.get("guests", []):
		if int(g.get("player", 0)) > 0:
			_seated[str(g.id)] = true

static func is_hosting() -> bool:
	return not host().is_empty()

## Hosting, and not given up. A failure stays in `host()` for its reason, but the game is then where it was without it.
static func on_air() -> bool:
	return is_hosting() and host().get("status") != "failed"

## {status, code, route, ping} of a friend's game we are in, or {}.
static func guest() -> Dictionary:
	return fake.join if fake.has("join") else Client.online_join()

## The code friends need for the game we are in, ours or a friend's. "" when there is none.
static func code() -> String:
	return str(host().get("code", "")) if is_hosting() else str(guest().get("code", ""))

const HIDE := "Hide my IP address (slower)"
const HIDE_HOST := "Hides your friends' addresses too, by way of the online server."
const HIDE_JOIN := "Keeps your address from the host. Only the online server sees it."
const HIDE_ALL := "This host hides everyone's IP address."
const HIDDEN_ME := "The host can't see your internet address. Only the online server can."
const HIDDEN := "Players can't see each other's internet address. Everything goes by way of the online server, which is slower."

## The game we are in was put online so that nobody sees anybody's address, by us or by the friend who hosts it.
static func hides_all() -> bool:
	return bool((host() if is_hosting() else guest()).get("relay_only", false))

## Whether the next game we host will be so.
static func will_hide() -> bool:
	return TtClient.host_relay_only()

static func keep_hiding(on: bool) -> void:
	TtProfile.set_setting("online_host_relay_only", on)

## The box for it. Hosting and joining each remember their own.
static func hide_box(help: String) -> CheckBox:
	var c := CheckBox.new()
	c.text = HIDE
	c.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	Ui.tip(c, func() -> Array: return [{"title": "", "text": help}])
	return c

## "direct, 23 ms".
static func way(g: Dictionary) -> String:
	return "%s, %d ms" % ["IP hidden" if _hidden(g) else g.route, g.ping] if str(g.get("route", "")) != "" else "..."

## The same with a capital letter, to stand alone.
static func way_alone(g: Dictionary) -> String:
	var w := way(g)
	return w[0].to_upper() + w.substr(1)

## By the host for everybody, or by us for ourselves.
static func _hidden(g: Dictionary) -> bool:
	return g.get("relay_only", false) or g.get("hide", false)

## The game we are in goes by a code for friends and not by a room code: ours when online, or a friend's.
static func by_code() -> bool:
	return on_air() or (not guest().is_empty() and not Net.dedicated)

## Opens the dialog about our own game, or says why that cannot be.
## `before` clears the way, such as a menu that would be out of date afterwards.
static func host_button(text: String, width := 0, before := Callable()) -> Button:
	var b := Ui.button(text, func() -> void:
		if before.is_valid():
			before.call()
		Ui.open(OnlineDialog.new()), width)
	b.disabled = not available() and not is_hosting()
	Ui.tip(b, func() -> Array: return [{"title": "", "text": problem() if b.disabled else "Friends anywhere join with a code."}])
	return b

static func way_help(g: Dictionary) -> String:
	return HIDDEN if g.get("relay_only", false) else HIDDEN_ME if g.get("hide", false) else "Relayed: by way of the online server. Slower, but it always works." if g.get("route") == "relayed" else "Direct: straight from one computer to the other."

const WORDS := {"starting": "Going online...", "online": "Online", "retrying": "Trying again...", "failed": "Not online"}
## How our own game is doing, in a word or two.
static func word(h: Dictionary) -> String:
	return "Server needs an update" if cannot_hide(h) else WORDS.get(str(h.get("status", "failed")), "")

## We want everybody's address hidden, and the Lilypad server is too old for that. There is no code until it is renewed or we want it otherwise.
static func cannot_hide(h: Dictionary) -> bool:
	return h.get("error_code", "") == "online_server_cannot_hide"

static func color(status: String) -> Color:
	return {"online": Pal.GREEN, "retrying": Pal.GOLD, "failed": Pal.RED_LIGHT}.get(status, MenuKit.SOFT)

## The code out of whatever was pasted: "Join me! 7k3m-qx9d" is as good as the code alone.
static func code_in(text: String) -> String:
	return TtClient.find_online_code(text)

## A button that puts `what()` on the clipboard and says so in its place.
static func copy_button(what: Callable) -> Button:
	var b := Ui.button("Copy", Callable(), 62)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.pressed.connect(func() -> void:
		DisplayServer.clipboard_set(str(what.call()))
		b.text = "Copied"
		b.add_theme_color_override("font_color", Pal.GREEN)
		b.add_theme_color_override("font_hover_color", Pal.GREEN)
		b.add_theme_color_override("font_focus_color", Pal.GREEN)
		var t := b.create_tween()
		t.tween_interval(1.6)
		t.tween_callback(func() -> void:
			b.text = "Copy"
			for c in ["font_color", "font_hover_color", "font_focus_color"]:
				b.remove_theme_color_override(c)))
	return b
