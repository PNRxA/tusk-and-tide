class_name RoomBase
extends Control
## Base of the room screens. The run screen calls `update_view(view)` with every new view and
## `on_events(events)` with what happened. Rooms override `_build` (first view) and `_refresh` (every
## view that changes something they show).

## Below the run screen's top bar and relics. Team-mates are listed at x < 96 from here down.
const TOP := 46

var view := {}
var room := {}
var _sig := ""
var _wait: PanelContainer
var _wait_sig := ""

func _init() -> void:
	set_anchors_preset(PRESET_FULL_RECT)

func update_view(v: Dictionary) -> void:
	var first := view.is_empty()
	view = v
	room = v.room
	if first:
		_build()
		_wait = chip(Vector2(8, 336), false)
	var s := signature()
	if s != _sig:
		_sig = s
		_refresh()
	_show_waiting()

func on_events(_events: Array) -> void:
	pass

func _build() -> void:
	pass

func _refresh() -> void:
	pass

## What `_refresh` draws; views that differ elsewhere do not rebuild the screen.
func signature() -> String:
	return JSON.stringify([room, me().get("gold", 0), me().get("hp", 0)])

func me() -> Dictionary:
	for p in view.get("players", []):
		if int(p.id) == int(view.me.id):
			return p
	return {}

func seat(id: int) -> int:
	for i in view.players.size():
		if int(view.players[i].id) == id:
			return i
	return 0

func i_am_done() -> bool:
	return bool(me().get("ready", false))

# ------------------------------------------------------------------ who is still busy

func busy(p: Dictionary) -> bool:
	return p.connected and not p.ready

func _show_waiting() -> void:
	var state := []
	for p in view.players:
		state.append([p.name, busy(p)])
	var s := JSON.stringify(state)
	if s == _wait_sig:
		return
	_wait_sig = s
	set_chip(_wait, "")
	if view.players.size() < 2 or has_meta("overlay"):
		return
	var them := []
	for p: Dictionary in view.players:
		if busy(p):
			them.append("you" if int(p.id) == int(view.me.id) else str(p.name))
	var text := ""
	if them.size() == 1:
		text = "Everyone is waiting for you" if them[0] == "you" else "Waiting for %s" % them[0]
	elif them.size() > 1:
		text = "Waiting for %s and %s" % [", ".join(them.slice(0, -1)), them[-1]]
	set_chip(_wait, text, Pal.GOLD if them == ["you"] else Pal.TEXT)

## A line of text on a small dark plate, centred on or starting at `at`. Empty = hidden.
func chip(at: Vector2, middle := true) -> PanelContainer:
	var p := Ui.panel("tooltip")
	p.position = at
	p.mouse_filter = MOUSE_FILTER_IGNORE
	p.set_meta("at", at)
	p.set_meta("middle", middle)
	p.add_child(Ui.label(""))
	p.hide()
	add_child(p)
	return p

func set_chip(p: PanelContainer, text: String, color := Pal.TEXT) -> void:
	var l: Label = p.get_child(0)
	l.text = text
	l.add_theme_color_override("font_color", color)
	p.visible = text != ""
	p.reset_size()
	if p.get_meta("middle"):
		p.position.x = roundf(p.get_meta("at").x - p.size.x / 2)

## The party's heroes standing around; `spots` are [feet, faces left]. Returns sprites by player id.
func stand(spots: Array) -> Dictionary:
	var out := {}
	var order: Array = view.players.duplicate()
	for i in mini(order.size(), spots.size()):
		var p: Dictionary = order[i]
		var u := UnitSprite.make(MenuKit.sprite(p))
		MenuKit.shadow(self, spots[i][0], 52)
		u.position = spots[i][0]
		if spots[i][1]:
			u.scale.x = -1
		u.set_ghost(not p.connected)
		add_child(u)
		if order.size() > 1:
			MenuKit.centered(self, p.name, spots[i][0] + Vector2(0, 3), "text", Pal.PLAYER[i % 4], 2)
		out[int(p.id)] = u
	return out

## The big "done here" button at the bottom right.
func done_button(text: String, act := Callable()) -> Button:
	var b := Ui.button(text, act if act.is_valid() else func() -> void: Client.proceed(), 110)
	b.theme_type_variation = "Primary"
	b.custom_minimum_size.y = 26
	b.position = Vector2(518, 326)
	b.size = b.custom_minimum_size
	return b

## After finishing: nothing to press, just the note who we wait for.
func set_done(b: Button, normal: String) -> void:
	var done := i_am_done()
	b.disabled = done
	b.text = "Waiting..." if done else normal
