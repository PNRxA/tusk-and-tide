class_name CombatScreen
extends Control
## A fight. The run shell feeds it: `peek` at once with the newest view (my hand, energy, buttons),
## `play` in order with every batch of events (animations; afterwards the stage equals that view).

signal relic_fired(player: int, id: String)

const GROUND := 226.0
const BG_SHIFT := -24.0
const ORB := Vector2(12, 256)
const DRAW := Vector2(20, 336)
const DISCARD := Vector2(618, 336)
const EXHAUST := Vector2(590, 336)
const SHOW_AT := Vector2(311, 150)
const STATUS_SFX := {"venom": "venom", "chill": "chill", "burning": "burn", "stunned": "stun", "gust": "gust", "altitude": "gust", "fair_wind": "gust",
	"wool": "knit", "rumble": "stomp"}

## Batches still waiting; raises the animation speed.
var backlog := 0
var units := {}
var cv := {}
var me := 0

var _stage: Node2D
var _units: Node2D
var _fx: Node2D
var _bg: TextureRect
var _hud: Control
var _flights: Control
var _hand: Hand
var _arrow: AimArrow
var _mark: HitMark
var _orb: TextureRect
var _energy: Label
var _piles := {}
var _end: TextureButton
var _end_label: Label
var _note: Label
var _flying := {}
var _fresh := true
var _latest := {}
## Batches with a turn change that are not played yet: until then my hand stays as it is.
var _deferred := 0
var _turned := false
var _enemy_phase := false
var _potion := {}
var _enemy_moves := 0
var _hover: UnitNode
var _timer_text := ""
var _timer_end := 0
var _order := []
var _hints: Hints
var _ribbon: Control
var _voices: Voices

func _ready() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	_stage = Node2D.new()
	add_child(_stage)
	Fx.shaker = _stage
	_bg = TextureRect.new()
	_bg.position = Vector2(-8, BG_SHIFT - 8)
	_bg.mouse_filter = MOUSE_FILTER_IGNORE
	_stage.add_child(_bg)
	_units = Node2D.new()
	_stage.add_child(_units)
	_fx = Node2D.new()
	_fx.z_index = 20
	_stage.add_child(_fx)
	_hud = Control.new()
	_hud.set_anchors_preset(PRESET_FULL_RECT)
	_hud.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_hud)
	var shade := TextureRect.new()
	shade.texture = _shade()
	shade.position = Vector2(0, 240)
	shade.mouse_filter = MOUSE_FILTER_IGNORE
	_hud.add_child(shade)
	_orb = Ui.icon(Assets.tex("ui/orb_neutral.png"))
	_orb.position = ORB
	_orb.mouse_filter = MOUSE_FILTER_STOP
	Ui.tip(_orb, func() -> Array: return [{"title": "Energy", "text": "Spent to play cards. Refills every turn.", "color": Pal.GOLD}])
	_hud.add_child(_orb)
	_energy = Ui.label("", "title", Pal.WHITE, 4)
	_energy.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_energy.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_energy.size = Vector2(42, 40)
	_energy.mouse_filter = MOUSE_FILTER_IGNORE
	_orb.add_child(_energy)
	_pile("draw", DRAW, "ui/draw_pile.png", "Draw Pile", "Sorted by name, not in order. [D]")
	_pile("discard", DISCARD, "ui/discard_pile.png", "Discard Pile", "Shuffled into the draw pile when that runs out. [F]")
	_pile("exhaust", EXHAUST, "ui/exhaust_pile.png", "Exhausted", "Out of the fight. [X]")
	_end = TextureButton.new()
	_end.texture_normal = Assets.tex("ui/end_turn_normal.png")
	_end.texture_hover = Assets.tex("ui/end_turn_hover.png")
	_end.texture_pressed = Assets.tex("ui/end_turn_pressed.png")
	_end.texture_disabled = Assets.tex("ui/end_turn_disabled.png")
	_end.position = Vector2(554, 262)
	_end.focus_mode = FOCUS_NONE
	_end.pressed.connect(_toggle_ready)
	Client.reconnecting.connect(_on_reconnecting)
	Ui.tip(_end, _end_help)
	_hud.add_child(_end)
	_end_label = Ui.label("End Turn", "text", Pal.WHITE, 3)
	_end_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_end_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_end_label.size = Vector2(80, 28)
	_end_label.mouse_filter = MOUSE_FILTER_IGNORE
	_end.add_child(_end_label)
	_note = Ui.label("", "small", Pal.GOLD, 2)
	_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_note.position = Vector2(534, 293)
	_note.size = Vector2(120, 10)
	_note.mouse_filter = MOUSE_FILTER_IGNORE
	_hud.add_child(_note)
	_flights = Control.new()
	_flights.set_anchors_preset(PRESET_FULL_RECT)
	_flights.mouse_filter = MOUSE_FILTER_IGNORE
	_hud.add_child(_flights)
	_hints = Hints.new()
	_hints.fight = self
	_hud.add_child(_hints)
	_hand = Hand.new()
	_hand.fight = self
	_hud.add_child(_hand)
	_hand.play.connect(func(card: Dictionary, target: int) -> void:
		_hints.acted("card")
		Game.client.play_card(card.uid, target))
	_arrow = AimArrow.new()
	_arrow.z_index = 30
	_arrow.visible = false
	_hud.add_child(_arrow)
	_mark = HitMark.new()
	_mark.fight = self
	_mark.z_index = 31
	_hud.add_child(_mark)
	_voices = Voices.new()
	add_child(_voices)
	Game.client.error.connect(_on_error)

func _exit_tree() -> void:
	if _hover:
		Ui.hide_tip(_hover)

func _shade() -> Texture2D:
	var img := Image.create(640, 120, false, Image.FORMAT_RGBA8)
	var bayer := [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
	for y in 120:
		var a := clampf((y - 6) / 78.0, 0.0, 1.0) * 0.86
		for x in 640:
			var level := floorf(a * 6.0 + float(bayer[(y % 4) * 4 + x % 4]) / 16.0) / 6.0
			img.set_pixel(x, y, Color(Pal.NIGHT, minf(level, 0.86)))
	return ImageTexture.create_from_image(img)

func _pile(id: String, at: Vector2, tex: String, title: String, text: String) -> void:
	var b := TextureButton.new()
	b.texture_normal = Assets.tex(tex)
	b.position = at - Vector2(10, 10)
	b.focus_mode = FOCUS_NONE
	b.pivot_offset = Vector2(10, 10)
	b.pressed.connect(show_pile.bind(id))
	Ui.tip(b, func() -> Array: return [{"title": title, "text": text}])
	_hud.add_child(b)
	var l := Ui.label("0", "text", Pal.WHITE, 3)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.position = Vector2(-10, 13)
	l.size = Vector2(40, 12)
	l.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(l)
	_piles[id] = [b, l, title]

# ------------------------------------------------------------------ state

func update_view(view: Dictionary) -> void:
	if view.room.t != "combat":
		return
	var first := cv.is_empty()
	cv = view.room.combat
	me = cv.me
	if first:
		_latest = cv
		_bg.texture = _background(view)
		var a := Ambient.new()
		a.setup(Regions.of(view))
		_stage.add_child(a)
		var mine: Dictionary = Game.player(Game.my_id())
		_orb.texture = Assets.tex("ui/orb_%s.png" % str(mine.get("class", "neutral")).to_lower())
	_sync_units(cv, not first)
	if _deferred == 0:
		_sync_mine()

func _background(view: Dictionary) -> Texture2D:
	var src := Assets.bg(Regions.bg(Regions.of(view), view.room.combat.tier == "Boss"))
	# Extend by a border so the shake never shows an edge.
	var img := src.get_image()
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGB8)
	var big := Image.create(656, 376, false, Image.FORMAT_RGB8)
	for off: Vector2i in [Vector2i(0, 0), Vector2i(16, 0), Vector2i(0, 16), Vector2i(16, 16)]:
		big.blit_rect(img, Rect2i(0, 0, 640, 360), off)
	big.blit_rect(img, Rect2i(0, 0, 640, 360), Vector2i(8, 8))
	return ImageTexture.create_from_image(big)

func _seat(player: Variant) -> int:
	var ps: Array = Game.view.get("players", [])
	for i in ps.size():
		if player != null and ps[i].id == player:
			return i
	return -1

func _add_unit(v: Dictionary) -> UnitNode:
	var u := UnitNode.make(v, _seat(v.get("player")), Game.view.get("players", []).size() > 1)
	units[v.id] = u
	_units.add_child(u)
	u.hovered.connect(_on_unit_hover)
	u.hit.gui_input.connect(_on_unit_input.bind(u))
	return u

func _sync_units(c: Dictionary, animated: bool) -> void:
	var seen := {}
	_order = []
	for v: Dictionary in c.allies + c.enemies:
		seen[v.id] = true
		_order.append(v.id)
		var u: UnitNode = units.get(v.id)
		if u == null:
			u = _add_unit(v)
			if animated:
				u.sprite.appear()
		else:
			u.sync(v)
		u.set_ready(v.ready)
	for id: int in units.keys():
		if not seen.has(id):
			if not units[id].gone:
				units[id].die(false)
			units.erase(id)
	_layout(animated)

## Heroes right-aligned towards the middle with me in front, enemies spread over the right side.
func _layout(animated: bool) -> void:
	var heroes: Array[UnitNode] = []
	var foes: Array[UnitNode] = []
	for id: int in _order:
		if units.has(id):
			(heroes if units[id].hero else foes).append(units[id])
	heroes.sort_custom(func(a: UnitNode, b: UnitNode) -> bool: return a.id == me and b.id != me)
	var n := heroes.size()
	for i in n:
		var gap: float = [0.0, 0.0, 84.0, 72.0, 62.0][mini(n, 4)]
		var front: float = [150.0, 150.0, 190.0, 218.0, 232.0][mini(n, 4)]
		heroes[i].place(Vector2(front - i * gap, GROUND - (i % 2) * 7), animated)
		heroes[i].z_index = 1 if i % 2 == 0 else 0
	var total := 0.0
	for u in foes:
		total += maxf(u.sprite.bounds.size.x, 52.0)
	var left := 312.0 if n < 3 else 326.0
	var room := 630.0 - left - total
	var space := clampf(room / (foes.size() + 1), -40.0, 26.0)
	var used := total + space * (foes.size() - 1)
	var x := (left + 630.0) / 2.0 - used / 2.0 + (16.0 if used < 180 else 0.0)
	for i in foes.size():
		var w := maxf(foes[i].sprite.bounds.size.x, 52.0)
		foes[i].place(Vector2(x + w / 2.0, GROUND - (i % 2) * 5), animated)
		x += w + space

## The newest view, before its animations: keeps my own cards responsive.
func peek(events: Array, view: Dictionary) -> void:
	if view.room.t != "combat":
		_hand.set_locked(true)
		_end.disabled = true
		return
	_latest = view.room.combat
	# The first hand is there from the start: do not take it away again while the fight opens.
	var opening := _opens(events)
	for e: Dictionary in events:
		if e.e == "card_played" and Game.is_me(e.player):
			_hand.answered(e.card.uid)
		if e.e == "turn_started" and not opening:
			_deferred += 1
			_hand.set_locked(true)
			_refresh_buttons()
			return
	if _deferred == 0:
		_sync_mine()

func _opens(events: Array) -> bool:
	return events.any(func(e: Dictionary) -> bool: return e.e == "combat_started")

func _sync_mine() -> void:
	var burnt := {}
	for c: Dictionary in _latest.exhaust:
		burnt[c.uid] = true
	_hand.set_locked(_latest.side != "players" or _i_am_ready() or _i_am_down() or _cut_off())
	_hand.sync(_latest.hand, burnt)
	var full: bool = int(_latest.energy) > 0
	_energy.text = "%d/%d" % [_latest.energy, _latest.max_energy]
	_orb.self_modulate = Color.WHITE if full else Color(0.6, 0.58, 0.68)
	for id: String in _piles:
		var count: int = _latest[id].size()
		_piles[id][1].text = str(count)
		_piles[id][0].visible = id != "exhaust" or count > 0
	_refresh_buttons()

## Without a server nothing can be played; the state that follows the reconnection unlocks everything.
func _cut_off() -> bool:
	return Client.state() == "reconnecting"

func _on_reconnecting(_attempt: int, _delay: float, _why: String) -> void:
	_take_back()
	if not _latest.is_empty():
		_sync_mine()

## The server never got (or refused) what I just played: those cards leave the stage and return to the hand.
func _take_back() -> void:
	_hand.forgive()
	for uid: int in _flying.keys():
		if not _flying[uid].get_meta("acked", false):
			_flying[uid].queue_free()
			_flying.erase(uid)

func _mine() -> Dictionary:
	for a: Dictionary in _latest.get("allies", []):
		if a.id == _latest.me:
			return a
	return {}

func _i_am_ready() -> bool:
	return _mine().get("ready", false)

func _i_am_down() -> bool:
	return not _mine().get("alive", false)

## I am down and nobody who still stands is here: the fight waits for me to let it go on.
func _left_alone() -> bool:
	return int(_latest.get("me", 0)) != 0 and _i_am_down() and not _latest.get("allies", []).any(func(a: Dictionary) -> bool:
		return a.alive and a.get("player") != null and Game.player(a.player).get("connected", false))

func _refresh_buttons() -> void:
	var living := 0
	var done := 0
	for a: Dictionary in _latest.get("allies", []):
		if a.alive:
			living += 1
			done += int(a.ready)
	var players_turn: bool = _latest.get("side", "") == "players" and _deferred == 0
	var ready_ := _i_am_ready()
	_end.disabled = not players_turn or (_i_am_down() and not _left_alone()) or _cut_off()
	_end.texture_normal = Assets.tex("ui/end_turn_ready.png" if ready_ else "ui/end_turn_normal.png")
	var text := "End Turn"
	if not players_turn:
		text = "Enemy Turn" if _enemy_phase else "End Turn"
	elif int(_latest.me) == 0:
		text = "Watching"
	elif _i_am_down():
		text = "Go On" if _left_alone() else "Down"
	elif ready_:
		text = "Ready %d/%d" % [done, living]
	_end_label.text = text
	_note.text = ""
	if players_turn and int(_latest.me) == 0:
		_note.text = "Joining next turn"
	elif players_turn and living > 1 and not ready_ and done > 0:
		_note.text = "%d of %d ready" % [done, living]

## For the hints: it is up to me, and the cards are on the table.
func my_move() -> bool:
	return not _latest.is_empty() and not _end.disabled and not _i_am_ready() and not _i_am_down() and _flying.is_empty()

## A ribbon ("Your Turn") is on the stage.
func announcing() -> bool:
	return is_instance_valid(_ribbon) and not _ribbon.is_queued_for_deletion()

func can_play() -> bool:
	return _hand.any_playable()

func has_block() -> bool:
	return int(_mine().get("block", 0)) > 0 or _latest.hand.any(func(c: Dictionary) -> bool: return "[kw=block]" in str(c.text))

func _end_help() -> Array:
	if _left_alone():
		return [{"title": "Go On", "text": "Nobody else is here. Let the enemies act without waiting for the others. [E]"}]
	if _i_am_ready():
		return [{"title": "Waiting for the others", "text": "Click to take your turn back. [E]"}]
	return [{"title": "End Turn", "text": "The enemies act once everybody is ready. [E]"}]

func _toggle_ready() -> void:
	if _end.disabled:
		return
	_hand.cancel()
	Ui.hide_tip(_end)
	_hints.acted("end_turn")
	Game.client.end_turn(not _i_am_ready())

func _on_error(_code: String, _message: String) -> void:
	_take_back()
	if _deferred == 0 and not _latest.is_empty():
		_sync_mine()

func turn_timer(waiting_for: Array, seconds: int) -> void:
	_timer_text = ""
	if waiting_for.is_empty():
		_refresh_buttons()
		return
	var names := waiting_for.map(func(id: int) -> String: return "you" if Game.is_me(id) else str(Game.player(id).get("name", "?")))
	_timer_text = "Waiting for " + ", ".join(names)
	_timer_end = Time.get_ticks_msec() + seconds * 1000

func _process(_d: float) -> void:
	if _timer_text != "":
		_note.text = "%s: %ds" % [_timer_text, maxi(0, ceili((_timer_end - Time.get_ticks_msec()) / 1000.0))]
	# Nudge when there is nothing left to do.
	var nudge: bool = not _end.disabled and not _i_am_ready() and not _hand.any_playable() and _flying.is_empty()
	_end.self_modulate = Color.WHITE.lerp(Color(1.35, 1.25, 1.0), absf(sin(Time.get_ticks_msec() / 350.0))) if nudge and not Fx.reduced else Color.WHITE

# ------------------------------------------------------------------ input and targeting

func show_pile(id: String) -> void:
	_hand.cancel()
	Ui.show_cards(_piles[id][2], _latest[id], "Sorted by name, not in the order you will draw them." if id == "draw" else "")

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouse or Ui.has_popup() or not e.is_pressed() or e.is_echo():
		return
	if e.is_action_pressed("end_turn"):
		_toggle_ready()
	elif e.is_action_pressed("draw_pile"):
		show_pile("draw")
	elif e.is_action_pressed("discard_pile"):
		show_pile("discard")
	elif e.is_action_pressed("exhaust_pile"):
		show_pile("exhaust")
	elif Net.hit(e, "ui_cancel") and aiming_potion():
		_potion = {}
		end_aim()
	elif aiming_potion() and (Net.hit(e, "ui_left") or Net.hit(e, "ui_right")):
		_step_potion(-1 if Net.hit(e, "ui_left") else 1)
	elif aiming_potion() and Net.hit(e, "ui_accept"):
		if _potion.get("at", -1) < 0:
			_step_potion(1)
		Game.client.use_potion(_potion.slot, _potion.at)
		_potion = {}
		end_aim()
	else:
		return
	get_viewport().set_input_as_handled()

func _step_potion(d: int) -> void:
	var ids := targets(_potion.targeting)
	if ids.is_empty():
		return
	_potion.at = ids[posmod(ids.find(_potion.get("at", -1)) + d, ids.size())] if _potion.get("at", -1) >= 0 else ids[0]
	show_aim(_potion.from, unit_center(_potion.at), _potion.at)
	mark_targets(_potion.targeting, _potion.at)

func targets(kind: String) -> Array:
	var out := []
	for u: UnitNode in units.values():
		if u.alive() and ((kind == "Enemy" and not u.hero) or (kind == "Ally" and u.hero and u.id != me) or (kind == "Player" and u.hero)):
			out.append(u)
	out.sort_custom(func(a: UnitNode, b: UnitNode) -> bool: return a.home.x < b.home.x)
	return out.map(func(u: UnitNode) -> int: return u.id)

func unit_at(p: Vector2, kind: String) -> int:
	var best := -1
	var near := INF
	for id: int in targets(kind):
		var r: Rect2 = units[id].rect().grow_individual(5, 22, 5, 26)
		var d: float = absf(r.get_center().x - p.x)
		if r.has_point(p) and d < near:
			near = d
			best = id
	return best

## Aiming next to a target still counts, and with a single target there is nothing to aim at.
func unit_near(p: Vector2, kind: String) -> int:
	var ids := targets(kind)
	if ids.size() == 1:
		return ids[0]
	ids = ids.filter(func(id: int) -> bool: return absf(units[id].rect().get_center().x - p.x) < 44.0)
	ids.sort_custom(func(a: int, b: int) -> bool: return absf(units[a].position.x - p.x) < absf(units[b].position.x - p.x))
	return -1 if ids.is_empty() else ids[0]

func unit_center(id: int) -> Vector2:
	return units[id].rect().get_center() if units.has(id) else Vector2(320, 150)

func mark_targets(kind: String, picked: int) -> void:
	var ids := targets(kind)
	for u: UnitNode in units.values():
		u.set_target(ids.has(u.id), u.id == picked)

func show_aim(from: Vector2, to: Vector2, target: int) -> void:
	_arrow.aim(from, to, target >= 0)

## What the card in hand would do to this enemy; no `hits` for none.
func show_hits(target: int, hits: Array) -> void:
	_mark.put(target, hits)

func held_rect() -> Rect2:
	return Rect2(_hand.held.position, Hand.CARD) if _hand.held else Rect2()

func end_aim() -> void:
	_arrow.visible = false
	_mark.put(-1, [])
	for u: UnitNode in units.values():
		u.set_target(false)

func aiming_potion() -> bool:
	return not _potion.is_empty()

## Pick a target for a potion from the top bar.
func aim_potion(slot: int, potion: Dictionary, from: Vector2) -> void:
	_hand.cancel()
	_potion = {"slot": slot, "targeting": potion.targeting, "from": from}
	mark_targets(potion.targeting, -1)

func _input(e: InputEvent) -> void:
	if not aiming_potion() or Ui.has_popup():
		return
	if e is InputEventMouse:
		var t := unit_at(e.position, _potion.targeting)
		show_aim(_potion.from, e.position, t)
		mark_targets(_potion.targeting, t)
		if e is InputEventMouseButton and e.pressed:
			get_viewport().set_input_as_handled()
			if e.button_index == MOUSE_BUTTON_LEFT and t >= 0:
				Game.client.use_potion(_potion.slot, t)
			_potion = {}
			end_aim()

func _on_unit_hover(u: UnitNode, on: bool) -> void:
	if not on:
		u.set_hover(false)
		if _hover == u:
			_hover = null
		Ui.hide_tip(u)
	elif _hand.held == null and not aiming_potion():
		_hover = u
		u.set_hover(true)
		Ui.show_tip(u.rect(), u.sections(), u)

func _on_unit_input(e: InputEvent, u: UnitNode) -> void:
	if e is InputEventMouseButton and e.pressed and (e.button_index == MOUSE_BUTTON_MIDDLE or (e.button_index == MOUSE_BUTTON_LEFT and e.alt_pressed)):
		Game.client.ping_unit(u.id)

## A short note above the hand.
func say(text: String) -> void:
	Fx.float_text(_hud, Vector2(311, 240), text, Pal.RED_LIGHT, "word")

# ------------------------------------------------------------------ social

func show_ping(player: int, unit: int) -> void:
	var u: UnitNode = units.get(unit)
	if u == null:
		return
	Audio.sfx("ping")
	var c: Color = Pal.PLAYER[maxi(0, _seat(player)) % 4]
	var i := Ui.icon(Assets.tex("ui/ping.png"))
	i.position = u.position + u.head() + Vector2(-8, -34)
	i.z_index = 45
	_fx.add_child(i)
	var name_ := Ui.label(str(Game.player(player).get("name", "")), "small", c.lightened(0.3), 2)
	i.add_child(name_)
	name_.position = Vector2(roundf(8 - name_.get_minimum_size().x / 2), -10)
	u.sprite.flash(c, 0.4)
	var t := i.create_tween()
	for k in 4:
		t.tween_property(i, "position:y", i.position.y + 8, 0.16).set_ease(Tween.EASE_IN)
		t.tween_property(i, "position:y", i.position.y, 0.2).set_ease(Tween.EASE_OUT)
	t.tween_property(i, "modulate:a", 0.0, 0.25)
	t.tween_callback(i.queue_free)

## Where a speech bubble for this player goes, or INF.
func bubble_at(player: int) -> Vector2:
	for u: UnitNode in units.values():
		if u.hero and u.view.player == player:
			return u.position + u.head() + Vector2(0, -12)
	return Vector2.INF

# ------------------------------------------------------------------ card flights

func draw_pos() -> Vector2:
	return DRAW

func _adopt(v: CardView) -> void:
	v.get_parent().remove_child(v)
	_flights.add_child(v)
	v.visible = true
	v.glow = Color.TRANSPARENT
	v.set_dim(false)

## I just played this: hold it up until the server says where it goes.
func fly_played(v: CardView) -> void:
	_adopt(v)
	_flying[v.card.uid] = v
	v.set_meta("born", Time.get_ticks_msec())
	Audio.sfx("card_play")
	v.create_tween().tween_property(v, "position", SHOW_AT - Hand.CARD / 2, 0.14).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)

func send_off(v: CardView, to: String) -> void:
	if v.get_parent() != _flights:
		_adopt(v)
	var hold := 0.0
	if v.has_meta("born"):
		hold = maxf(0.0, 0.3 - (Time.get_ticks_msec() - int(v.get_meta("born"))) / 1000.0)
	var t := v.create_tween()
	t.tween_interval(hold)
	match to:
		"Exhaust":
			t.tween_callback(func() -> void:
				Audio.sfx("card_exhaust")
				Fx.burst(_flights, v.position + v.size / 2, [Pal.GOLD, Pal.EMBER, Color("7c2324"), Pal.INK], {"count": 40, "box": Vector2(36, 50), "gravity": -90.0, "speed": 40.0, "life": 0.8}))
			t.tween_property(v, "modulate", Color(1.6, 0.7, 0.3), 0.12)
			t.tween_property(v, "modulate", Color(0.3, 0.1, 0.1, 0.0), 0.3)
		"Power":
			var u: UnitNode = units.get(me)
			var at := u.position + u.chest() if u else Vector2(150, 180)
			t.tween_property(v, "scale", Vector2(0.1, 0.1), 0.25).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
			t.parallel().tween_property(v, "position", at - v.size / 2, 0.25).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
			t.tween_callback(func() -> void: Fx.burst(_fx, at, [Pal.WHITE, Pal.GOLD, Pal.EMBER], {"count": 24}))
		_:
			var pile: String = to.to_lower() if _piles.has(to.to_lower()) else "discard"
			var at: Vector2 = {"draw": DRAW, "discard": DISCARD, "exhaust": EXHAUST}[pile]
			var side := (at.x - v.position.x) * 0.5
			t.tween_callback(Audio.sfx.bind("card_discard"))
			t.tween_property(v, "position:x", at.x - 39, 0.26).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)
			t.parallel().tween_property(v, "position:y", at.y - 54, 0.26).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_BACK if absf(side) > 60 else Tween.TRANS_QUAD)
			t.parallel().tween_property(v, "scale", Vector2(0.2, 0.2), 0.26).set_ease(Tween.EASE_IN)
			t.tween_callback(_bump.bind(pile))
	t.tween_callback(v.queue_free)

func _bump(pile: String) -> void:
	var b: Control = _piles[pile][0]
	if Fx.reduced:
		return
	b.scale = Vector2(1.5, 1.5)
	b.create_tween().tween_property(b, "scale", Vector2.ONE, 0.15)

# ------------------------------------------------------------------ animation queue

func speed() -> float:
	return (1.0 + 0.45 * backlog) * (1.6 if TtProfile.setting("fast_mode", false) else 1.0)

func _wait(t: float) -> void:
	if t > 0.0:
		await get_tree().create_timer(t / speed()).timeout

func play(events: Array, view: Dictionary) -> void:
	var ongoing: bool = view.room.t == "combat"
	var target_cv: Dictionary = view.room.combat if ongoing else cv
	_enemy_moves = 0
	_turned = false
	var opening := _opens(events)
	for i in events.size():
		if not is_inside_tree():
			return
		_turned = _turned or (events[i].e == "turn_started" and not opening)
		await _event(events[i], events[i + 1] if i + 1 < events.size() else {}, target_cv, view)
	if not is_inside_tree():
		return
	_fresh = false
	for uid: int in _flying.keys():
		if _flying[uid].get_meta("acked", false):
			var v: CardView = _flying[uid]
			_flying.erase(uid)
			send_off(v, "Power")
	if _turned:
		_turned = false
		_deferred = maxi(0, _deferred - 1)
	if ongoing:
		update_view(view)

func _my_card(e: Dictionary) -> bool:
	return Game.is_me(e.player)

func _event(e: Dictionary, next: Dictionary, c: Dictionary, view: Dictionary) -> void:
	var u: UnitNode = units.get(e.get("unit", -1)) if e.get("unit") != null else null
	match e.e:
		"combat_started":
			if c.tier == "Boss":
				await _boss_intro(c)
			else:
				_banner(e.encounter, Pal.GOLD if c.tier == "Elite" else Pal.WHITE)
				# From one fight into the next, the old stage hears of it as well.
				if _fresh:
					_voices.greet(c.enemies.map(func(v: Dictionary) -> String: return v.sprite))
				await _wait(0.7)
		"turn_started":
			_enemy_phase = e.side != "players"
			_refresh_buttons()
			if not _enemy_phase:
				await _wait(0.25)
				for a: Dictionary in c.allies:
					if units.has(a.id):
						units[a.id].set_block(a.block)
				Audio.sfx("turn_start")
				if not _fresh:
					_banner("Your Turn", Pal.WHITE)
				await _wait(0.2)
			else:
				# What is not retained is discarded now.
				var kept := {}
				for x: Dictionary in c.hand:
					if "Retain" in x.keywords:
						kept[x.uid] = true
				_hand.drop_all_but(kept)
				_banner("Enemy Turn", Pal.RED_LIGHT)
				Audio.sfx("turn_end")
				await _wait(0.5)
		"card_played": await _card_played(e, u)
		"cards_drawn":
			# My new hand is here: let me plan while the rest plays out.
			if _my_card(e) and _turned and _deferred == 1 and view.room.t == "combat":
				_deferred = 0
				_turned = false
				_sync_mine()
		"card_moved":
			if _my_card(e):
				if _flying.has(e.card):
					var v: CardView = _flying[e.card]
					_flying.erase(e.card)
					send_off(v, e.to)
				elif e.to == "Hand" and _deferred == 0 and not _turned:
					Audio.sfx("remember", -4.0)
				elif e.to != "Hand" and _deferred > 0:
					# Outside a turn change the hand is already the newest, and may hold this card again.
					_hand.remove(e.card, e.to == "Exhaust")
					await _wait(0.03)
		"card_added":
			if "shiny" in Game.thing("cards", e.id).get("tags", []):
				for h: UnitNode in units.values():
					if h.hero and h.view.player == e.player:
						_glitter(h)
			if e.pile != "Hand" and _my_card(e):
				_show_added(e)
				await _wait(0.12)
		"shuffled":
			if _my_card(e):
				Audio.sfx("shuffle")
				for k in 6:
					var b := CardView.back()
					b.scale = Vector2(0.2, 0.2)
					b.position = DISCARD - Vector2(8, 11)
					_flights.add_child(b)
					var t := b.create_tween()
					t.tween_interval(k * 0.03)
					t.tween_property(b, "position", DRAW - Vector2(8, 11), 0.3).set_trans(Tween.TRANS_QUAD)
					t.tween_callback(b.queue_free)
		"enemy_move":
			if u:
				if _enemy_moves > 0:
					await _wait(0.3)
				_enemy_moves += 1
				Fx.float_text(_fx, u.position + u.head() + Vector2(0, -26), e.name, Pal.TEXT, "word")
				u.hide_intent()
				if backlog == 0:
					_voices.act(u.view.sprite)
				await _wait(0.12)
				if str(e.intent).begins_with("Attack"):
					await u.lunge(speed(), 26.0)
				else:
					await u.cast(speed())
		"damage": await _damage(e, next)
		"block_gained":
			if u:
				if not _fresh:
					u.set_block(u.block + int(e.amount))
				Audio.sfx("block_gain")
				Fx.float_text(_fx, u.position + u.chest() + Vector2(0, -8), "+%d" % e.amount, Pal.BLUE_LIGHT)
				Fx.burst(_fx, u.position + u.chest(), [Pal.WHITE, Pal.BLUE_LIGHT, Pal.BLUE], {"count": 12, "gravity": -60.0, "speed": 60.0, "box": Vector2(18, 20)})
				await _wait(0.0 if next.get("e") == "block_gained" else 0.14)
		"block_broken":
			if u:
				u.set_block(0)
				Audio.sfx("block_break")
				Fx.burst(_fx, u.position + u.chest(), [Pal.WHITE, Pal.BLUE_LIGHT, Pal.BLUE, Pal.BLUE_DARK], {"count": 26, "speed": 140.0})
		"healed":
			if u and int(e.amount) > 0:
				if not _fresh:
					u.set_hp(u.hp + int(e.amount))
				Audio.sfx("heal")
				Fx.float_text(_fx, u.position + u.chest(), "+%d" % e.amount, Pal.GREEN)
				Fx.burst(_fx, u.position + u.chest() + Vector2(0, 14), [Pal.WHITE, Pal.GREEN, Pal.GREEN_DARK], {"count": 14, "gravity": -110.0, "speed": 26.0, "life": 0.8, "box": Vector2(20, 12)})
				await _wait(0.12)
		"status_changed": await _status(e, u, c)
		"popup":
			if u:
				_word(u, e.text, Pal.GOLD)
				if e.text in ["Stunned", "Frozen"]:
					Audio.sfx("stun")
				await _wait(0.2)
		"died":
			if u and not u.hero and not u.gone:
				var boss: bool = c.tier == "Boss" and int(u.view.max_hp) >= 100
				Audio.sfx("boss_die" if boss else "enemy_die")
				if not boss:
					_voices.die(u.view.sprite)
				if boss:
					Fx.flash(Pal.WHITE, 0.7, 0.5)
				units.erase(u.id)
				u.die(boss)
				await _wait(1.6 if boss else 0.22)
		"player_downed":
			for h: UnitNode in units.values():
				if h.hero and h.view.player == e.player:
					h.show_down(true)
					Fx.shake(6.0)
					Fx.float_text(_fx, h.position + h.head(), "Down!", Pal.RED_LIGHT, "num")
					Audio.sfx("enemy_die", 0.0, 0.7)
			await _wait(0.4)
		"summoned":
			for v: Dictionary in c.enemies:
				if v.id == e.unit and not units.has(v.id):
					_order.append(v.id)
					var s := _add_unit(v)
					_layout(true)
					s.position = s.home
					s.sprite.appear()
					Audio.sfx("summon")
					_voices.arrive(v.sprite)
					Fx.burst(_fx, s.position + s.chest(), [Pal.WHITE, Pal.VIOLET, Color("40265f")], {"count": 24, "box": Vector2(20, 20)})
					await _wait(0.3)
		"phase_changed":
			if u:
				u.hide_intent()
				Audio.sfx("thunder")
				for k in 5:
					u.sprite.flash(Pal.WHITE, 0.14)
					Fx.shake(3.0 + k)
					Fx.burst(_fx, u.position + u.sprite.bounds.get_center(), [Pal.WHITE, Pal.GOLD, Pal.VIOLET], {"count": 20, "speed": 150.0, "box": u.sprite.bounds.size * 0.3})
					await _wait(0.16)
				Fx.flash(Pal.WHITE, 0.9, 0.6)
				u.set_form(e.sprite, e.name)
				_voices.roar(e.sprite)
				_layout(true)
				Fx.shake(9.0)
				u.sprite.flash(Pal.WHITE, 0.7)
				_banner(e.name, Pal.GOLD)
				await _wait(1.0)
		"fled":
			if u and not u.gone:
				units.erase(u.id)
				Audio.sfx("footsteps", 6.0)
				u.flee()
				await _wait(0.4)
		"potion_used": await _potion_used(e)
		"relic_triggered": relic_fired.emit(e.player, e.id)
		"gold_changed":
			for h: UnitNode in units.values():
				if h.hero and h.view.player == e.player:
					Audio.sfx("coin")
					Fx.float_text(_fx, h.position + h.head(), "%+d gold" % e.delta, Pal.GOLD, "word")
		"combat_won":
			_hand.set_locked(true)
			_hand.drop_all_but({})
			await _wait(0.45)
			_banner("Victory", Pal.GOLD)
			await _wait(0.8)

func _card_played(e: Dictionary, u: UnitNode) -> void:
	var card: Dictionary = e.card
	var mine: bool = Game.is_me(e.player)
	if mine:
		var v: CardView = _flying.get(card.uid)
		if v == null:
			_hand.remove_for_play(card.uid)
			v = _flying.get(card.uid)
		if v == null:
			v = CardView.make(card)
			v.mouse_filter = MOUSE_FILTER_IGNORE
			_flights.add_child(v)
			v.position = SHOW_AT - Hand.CARD / 2
			v.set_meta("born", Time.get_ticks_msec())
			_flying[card.uid] = v
		v.set_meta("acked", true)
	elif u:
		_show_ally_card(card, u, units.get(e.target) if e.get("target") != null else null)
	if u == null:
		return
	var tags: Array = card.get("tags", [])
	if "shiny" in tags:
		_glitter(u)
	if card.get("duo") != null:
		DuoMark.at(_fx, u.position + u.head() + Vector2(0, -6), str(card.pool), str(card.duo))
	if "memory" in tags:
		Audio.sfx("remember")
		Fx.burst(_fx, u.position + u.chest(), [Color("fff3d8"), Pal.GOLD, Color("cd99e6")], {"count": 12, "speed": 34.0, "gravity": -50.0, "life": 0.9, "box": Vector2(22, 26)})
	if "stomp" in tags:
		await u.stomp(speed(), int(card.get("cost", 1)))
		for f: int in targets("Enemy"):
			units[f].hop()
	elif "dive" in tags:
		Audio.sfx("dive")
		var foes := targets("Enemy")
		var to := Vector2.INF
		if e.get("target") != null and units.has(e.target) and not units[e.target].hero:
			to = units[e.target].position
		elif card.kind == "Attack" and not foes.is_empty():
			# Right into the middle of them.
			to = units[foes[(foes.size() - 1) / 2]].position
		await u.dive(speed(), to)
	elif card.kind == "Attack":
		await u.lunge(speed())
	else:
		if card.kind == "Power":
			Audio.sfx(MenuKit.bark(u.view.sprite), -4.0)
		await u.cast(speed())

func _glitter(u: UnitNode) -> void:
	Audio.sfx("shiny")
	Fx.burst(_fx, u.position + u.chest(), [Pal.WHITE, Pal.GOLD, Pal.WHITE, Pal.TEAL], {"count": 12, "speed": 60.0, "gravity": 40.0, "life": 0.7, "box": Vector2(18, 24), "size": 1.0})

## What a team-mate just played, small, above their head.
func _show_ally_card(card: Dictionary, u: UnitNode, target: UnitNode) -> void:
	Audio.sfx("card_play", -4.0)
	var v := CardView.make(card, 1, true)
	v.mouse_filter = MOUSE_FILTER_IGNORE
	v.z_index = 10
	_fx.add_child(v)
	var at := (u.position + u.head() + Vector2(-39, -76)).round()
	for other in _fx.get_children():
		if other is CardView and other != v and absf(other.position.x - at.x) < 60:
			at.x += 14
			at.y -= 8
	v.position = Vector2(clampf(at.x, 2, 558), maxf(at.y, 46))
	v.glow = Pal.PLAYER[maxi(u.seat, 0) % 4]
	v.scale = Vector2(0.4, 0.4)
	var t := v.create_tween()
	t.tween_property(v, "scale", Vector2.ONE, 0.1)
	t.tween_interval(1.1)
	t.tween_property(v, "modulate:a", 0.0, 0.2)
	t.tween_callback(v.queue_free)
	if target and target != u:
		target.set_target(true, true)
		get_tree().create_timer(0.45).timeout.connect(func() -> void:
			if is_instance_valid(target): target.set_target(false))

func _show_added(e: Dictionary) -> void:
	var card := Game.thing("cards", e.id)
	if card.is_empty():
		return
	var v := CardView.make(card)
	v.mouse_filter = MOUSE_FILTER_IGNORE
	_flights.add_child(v)
	v.position = Vector2(311 - 39 + randi_range(-60, 60), 96)
	v.scale = Vector2(0.3, 0.3)
	Audio.sfx("debuff" if card.pool in ["Status", "Curse"] else "card_draw")
	var t := v.create_tween()
	t.tween_property(v, "scale", Vector2.ONE, 0.12)
	t.tween_interval(0.5)
	t.tween_callback(send_off.bind(v, e.pile))

func _damage(e: Dictionary, next: Dictionary) -> void:
	var u: UnitNode = units.get(e.to)
	if u == null:
		return
	var from: UnitNode = units.get(e.from) if e.get("from") != null else null
	var amount: int = e.amount
	var blocked: int = e.blocked
	var at := u.position + u.chest()
	if not _fresh:
		u.set_block(u.block - blocked)
		u.set_hp(u.hp - amount)
	if e.attack:
		if from and from.hero and Pal.base(from.view.sprite) != "dino":
			Slash.at(_fx, at, "slash", Pal.CLASS.get(Pal.base(from.view.sprite), Pal.WHITE), 1.0 + minf(amount, 30) / 40.0)
		elif from:
			Slash.at(_fx, at, "claw", Pal.RED_LIGHT, 0.9 + minf(amount, 30) / 45.0)
	else:
		Slash.at(_fx, at, "impact", Pal.RED_LIGHT, 0.6)
	if amount > 0:
		u.recoil(amount)
		Audio.sfx("hit_heavy" if amount >= 12 else "hit_light")
		var big := amount >= 7
		Fx.float_text(_fx, at + Vector2(randf_range(-8, 8), -10), str(amount), (Pal.RED_LIGHT if u.hero else Pal.WHITE) if amount < 25 else Pal.GOLD, "big" if big else "num")
		Fx.burst(_fx, at, [Pal.WHITE, Pal.GOLD, Pal.RED], {"count": 8 + mini(amount, 24), "speed": 80.0 + amount * 2.0})
		if e.attack or u.hero:
			Fx.shake(clampf(1.0 + amount * 0.22, 1.5, 8.0))
		if u.id == me:
			Fx.flash(Pal.RED, clampf(0.1 + amount * 0.012, 0.12, 0.4), 0.25)
	elif blocked > 0:
		Audio.sfx("hit_blocked")
		u.sprite.flash(Pal.BLUE_LIGHT)
		Fx.shake(1.5)
		_word(u, "Blocked", Pal.BLUE_LIGHT)
		Fx.burst(_fx, at, [Pal.WHITE, Pal.BLUE_LIGHT, Pal.BLUE], {"count": 14, "speed": 110.0})
	else:
		Fx.float_text(_fx, at + Vector2(0, -10), "0", Pal.DIM)
	if next.get("e") == "damage" and next.to != e.to and next.get("from") == e.get("from"):
		await _wait(0.03)
	elif next.get("e") == "damage":
		await _wait(0.16)
	elif next.get("e") in ["block_broken", "died"]:
		pass
	else:
		await _wait(0.2)

## A word over a unit. Words that come close together stack instead of covering each other.
func _word(u: UnitNode, text: String, color: Color) -> Label:
	var now := Time.get_ticks_msec()
	var last: Array = u.get_meta("words", [0, 0])
	var n: int = (int(last[1]) + 1) % 5 if now - int(last[0]) < 800 else 0
	u.set_meta("words", [now, n])
	# Over enemies they stack downwards, clear of the intent.
	var at := Vector2(0, 16 - n * 13) if u.hero else Vector2(0, 22 + n * 13)
	return Fx.float_text(_fx, u.position + u.head() + at, text, color, "word", Vector2(0, -16))

func _status(e: Dictionary, u: UnitNode, c: Dictionary) -> void:
	if u == null:
		return
	var s := u.status_view(e.status)
	for v: Dictionary in c.allies + c.enemies:
		if v.id == u.id:
			for x: Dictionary in v.statuses:
				if x.id == e.status:
					s = x
	if s.is_empty():
		var d := Game.content("statuses", e.status)
		s = {"id": e.status, "name": d.get("name", e.status.capitalize()), "kind": d.get("kind", "Buff"), "text": d.get("text", ""), "show_amount": true}
	s = s.duplicate()
	s.amount = e.now
	if not _fresh:
		u.change_status(s)
	var good: bool = (s.kind == "Buff") == (int(e.delta) > 0)
	if int(e.delta) == 0 or (int(e.delta) < 0 and s.kind == "Debuff") or (int(e.now) == 0 and int(e.delta) < 0):
		return
	# The last bit of snow: see `breaking`.
	var breaks: bool = e.status == "rumble" and int(e.now) >= RumbleBar.FULL
	if not breaks:
		Audio.sfx(STATUS_SFX.get(e.status, "buff" if good else "debuff"), -6.0 if e.status == "rumble" else 0.0)
	if e.status == "wool":
		Fx.burst(_fx, u.position + u.chest(), [Color("85deb1"), Color("3c8f87"), Color("fff3d8")], {"count": 12, "speed": 40.0, "gravity": 30.0, "box": Vector2(16, 18), "life": 0.7})
	var color := Pal.GREEN if good else Pal.VIOLET
	var l := _word(u, ("%+d %s" % [e.delta, s.name]) if s.get("show_amount", true) else str(s.name), color)
	var i := Ui.icon(Assets.status(e.status), Vector2(12, 12))
	i.position = Vector2(-14, 0)
	l.add_child(i)
	if breaks:
		await _avalanche(u)
		return
	await _wait(0.13)

## The whole mountain comes down; the damage that follows lands as the snow passes over them.
func _avalanche(u: UnitNode) -> void:
	await _wait(0.12)
	Avalanche.over(_fx, u.position.x + 24.0, 640.0, GROUND)
	_word(u, "Avalanche!", Pal.WHITE)
	u.sprite.play("cast")
	await _wait(Avalanche.HIT)

func _potion_used(e: Dictionary) -> void:
	Audio.sfx("potion")
	for h: UnitNode in units.values():
		if h.hero and h.view.player == e.player:
			var i := Ui.icon(Assets.potion(e.id), Vector2(16, 16))
			i.position = h.position + h.head() + Vector2(-8, -22)
			_fx.add_child(i)
			var t := i.create_tween()
			t.tween_property(i, "position:y", i.position.y - 10, 0.35).set_ease(Tween.EASE_OUT)
			t.tween_property(i, "modulate:a", 0.0, 0.2)
			t.tween_callback(i.queue_free)
			Fx.burst(_fx, i.position + Vector2(8, 8), [Pal.WHITE, Pal.PINK, Pal.VIOLET], {"count": 18})
			await h.cast(speed())

# ------------------------------------------------------------------ banners

func _banner(text: String, color: Color) -> void:
	var p := NinePatchRect.new()
	p.texture = Assets.tex("ui/ribbon.png")
	p.patch_margin_left = 13
	p.patch_margin_right = 13
	p.patch_margin_top = 4
	p.patch_margin_bottom = 6
	p.mouse_filter = MOUSE_FILTER_IGNORE
	var l := Ui.label(text, "title", color, 4)
	var w := l.get_minimum_size().x
	p.size = Vector2(maxf(120.0, ceilf(w / 2.0) * 2.0 + 56.0), 26)
	l.size = Vector2(p.size.x, 21)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	p.add_child(l)
	p.position = Vector2(320 - p.size.x / 2, 62)
	p.modulate.a = 0.0
	_ribbon = p
	_hud.add_child(p)
	var home := p.position.x
	if not Fx.reduced:
		p.position.x = home - 60
	var t := p.create_tween()
	t.tween_property(p, "modulate:a", 1.0, 0.1)
	t.parallel().tween_property(p, "position:x", home, 0.18).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	t.tween_interval(0.75 / speed())
	t.tween_property(p, "modulate:a", 0.0, 0.2)
	if not Fx.reduced:
		t.parallel().tween_property(p, "position:x", home + 40, 0.2)
	t.tween_callback(p.queue_free)

func _boss_intro(c: Dictionary) -> void:
	var boss: Dictionary = {}
	for v: Dictionary in c.enemies:
		if boss.is_empty() or int(v.max_hp) > int(boss.max_hp):
			boss = v
	if boss.is_empty():
		return
	var u: UnitNode = units[boss.id]
	var bars := Control.new()
	bars.set_anchors_preset(PRESET_FULL_RECT)
	bars.mouse_filter = MOUSE_FILTER_IGNORE
	bars.z_index = 60
	_hud.add_child(bars)
	var top := ColorRect.new()
	top.color = Pal.NIGHT
	top.size = Vector2(640, 70)
	top.position = Vector2(0, -70)
	bars.add_child(top)
	var low := ColorRect.new()
	low.color = Pal.NIGHT
	low.size = Vector2(640, 122)
	low.position = Vector2(0, 360)
	bars.add_child(low)
	var title := Ui.label(boss.name, "huge", Pal.GOLD, 6)
	title.position = Vector2(-300, 254)
	bars.add_child(title)
	var lore := Ui.rich(str(Game.content("enemies", boss.sprite).get("lore", c.encounter)), "text", Pal.TEXT)
	lore.position = Vector2(30, 294)
	lore.size = Vector2(560, 40)
	lore.modulate.a = 0.0
	bars.add_child(lore)
	u.sprite.flash(Pal.INK, 1.1)
	Audio.sfx("thunder")
	Fx.shake(7.0)
	Fx.flash(Pal.WHITE, 0.6, 0.4)
	var t := create_tween()
	t.tween_property(top, "position:y", -20.0, 0.25).set_ease(Tween.EASE_OUT)
	t.parallel().tween_property(low, "position:y", 242.0, 0.25).set_ease(Tween.EASE_OUT)
	t.parallel().tween_property(title, "position:x", 28.0, 0.35).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_BACK)
	t.parallel().tween_property(lore, "modulate:a", 1.0, 0.3).set_delay(0.3)
	t.tween_interval(1.5)
	t.tween_property(bars, "modulate:a", 0.0, 0.25)
	t.tween_callback(bars.queue_free)
	await _wait(0.9)
	if is_instance_valid(u):
		u.sprite.play("attack")
		if _fresh:
			_voices.roar(boss.sprite)
		Fx.shake(5.0)
	await _wait(1.2)
