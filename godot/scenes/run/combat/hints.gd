class_name Hints
extends Control
## First fights: a small note beside the thing it is about, one at a time, each only once ever (setting "hints_seen").
## They never hold the game up: playing on makes them go as well as "Got it" does.

const ALL := {
	"intent": ["What they are up to", "The mark over an enemy is its next move. A sword is an attack, the number its damage."],
	"card": ["Your cards", "Click a card, then whom it is for. It costs the energy in its corner."],
	"block": ["Block", "Soaks up damage before your HP does. It is gone again when your next turn starts."],
	"end_turn": ["Done for now", "Nothing left to play? End the turn. They act, then you draw a new hand."],
}
var fight: CombatScreen
var showing := ""
var _box: Control
var _wait := 1.2

static func seen() -> Array:
	var s: Variant = TtProfile.setting("hints_seen", [])
	return s if s is Array else []

static func all_seen() -> bool:
	var s := seen()
	return ALL.keys().all(func(k: String) -> bool: return k in s)

func _ready() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	set_process(not all_seen())

func _process(delta: float) -> void:
	if showing != "":
		return
	_wait -= delta
	if _wait > 0.0 or Ui.has_popup() or Router.busy or not fight.my_move():
		return
	_wait = 0.25
	var s := seen()
	for id: String in ALL:
		if not id in s and _due(id):
			_open(id)
			return

func _due(id: String) -> bool:
	match id:
		"intent": return _foe() != null
		"block": return fight.has_block() and "card" in seen()
		"end_turn": return not fight.can_play()
	return true

func _foe() -> UnitNode:
	for u: UnitNode in fight.units.values():
		if not u.hero and u.alive() and u.view.get("intent") != null:
			return u
	return null

## What the hint is about, on the screen, and on which side of it the note goes.
func _spot(id: String) -> Array:
	match id:
		"intent":
			var u := _foe()
			return [u.position + u.head() + Vector2(-16, -8), Vector2.LEFT] if u else [Vector2(320, 120), Vector2.UP]
		"block":
			var u: UnitNode = fight.units.get(fight.me)
			return [u.position + Vector2(34, -40) if u else Vector2(200, 180), Vector2.RIGHT]
		"end_turn": return [Vector2(594, 260), Vector2.UP]
	return [Vector2(311, 250), Vector2.UP]

func _open(id: String) -> void:
	showing = id
	var spot := _spot(id)
	_box = Control.new()
	_box.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_box)
	var p := Ui.panel("tooltip")
	_box.add_child(p)
	var v := MenuKit.vbox(3)
	p.add_child(v)
	v.add_child(Ui.label(ALL[id][0], "text", Pal.GOLD))
	v.add_child(MenuKit.para(ALL[id][1], 150))
	var b := Ui.button("Got it", done.bind(id))
	b.focus_mode = FOCUS_NONE
	b.size_flags_horizontal = SIZE_SHRINK_END
	v.add_child(b)
	var box := _box
	box.modulate.a = 0.0
	for i in 2:
		await get_tree().process_frame
		if not is_inside_tree() or not is_instance_valid(box) or box.is_queued_for_deletion():
			return
	p.reset_size()
	var side: Vector2 = spot[1]
	var at: Vector2 = spot[0] + side * 10.0 - p.size / 2 + side * p.size / 2
	p.position = at.clamp(Vector2(4, 30), Vector2(636, 354) - p.size).round()
	var tip := _Pointer.new()
	tip.position = (spot[0] as Vector2).round()
	tip.side = side
	_box.add_child(tip)
	create_tween().tween_property(box, "modulate:a", 1.0, 0.2)
	Audio.sfx("ui_hover")

## Read, or made needless by what the player did.
func done(id: String) -> void:
	var s := seen()
	if not id in s:
		TtProfile.set_setting("hints_seen", s + [id])
	if showing == id:
		showing = ""
		_wait = 0.6
		if is_instance_valid(_box):
			_box.queue_free()
	if all_seen():
		set_process(false)

func acted(what: String) -> void:
	match what:
		"card":
			if showing in ["intent", "card", "block"]:
				done(showing)
			if "intent" in seen():
				done("card")
		"end_turn":
			if showing != "":
				done(showing)
			done("end_turn")

class _Pointer extends Control:
	var side := Vector2.UP
	var _t := 0.0
	func _ready() -> void:
		mouse_filter = MOUSE_FILTER_IGNORE
	func _process(d: float) -> void:
		_t += d
		queue_redraw()
	## A small gold arrow head that nods at the thing.
	func _draw() -> void:
		var nod := 0.0 if Fx.reduced else roundf(1.5 + 1.5 * sin(_t * 6.0))
		var across := Vector2(side.y, side.x).abs()
		for dark in [true, false]:
			for i in 9 if dark else 6:
				var wide := i + (1 if dark else 0)
				var c := side * (nod + i + (0 if dark else 2))
				draw_rect(Rect2((c - across * wide).round(), across * (wide * 2 + 1) + side.abs()), Pal.INK if dark else Pal.GOLD)
