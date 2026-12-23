class_name HitMark
extends PanelContainer
## What the card in hand would do to the enemy it is held over: "9", "4x3", "15+6", beside that enemy.
## It stands over the intent. Where there is no room (tall bosses, a crowd) it goes to a corner of the target marks instead,
## and never on anybody's name, bar, statuses or intent, nor behind the card.

## The bars at the top of the screen end here.
const TOP := 46.0

var fight: CombatScreen
var _unit := -1
var _hits := []
var _row: HBoxContainer
var _place := 0

func _init() -> void:
	var plate: StyleBox = Ui.box("chip").duplicate()
	plate.content_margin_top = 0
	plate.content_margin_bottom = 0
	add_theme_stylebox_override("panel", plate)
	mouse_filter = MOUSE_FILTER_IGNORE
	visible = false
	_row = HBoxContainer.new()
	_row.add_theme_constant_override("separation", 1)
	_row.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_row)

## `hits` as in `card.aimed`; none hides it.
func put(unit: int, hits: Array) -> void:
	if unit == _unit and hits == _hits:
		return
	_unit = unit
	_hits = hits
	for c in _row.get_children():
		_row.remove_child(c)
		c.queue_free()
	for h: Dictionary in hits:
		if _row.get_child_count() > 0:
			_word("+", Pal.TEXT)
		_word(str(h.damage) + ("x%d" % h.times if int(h.times) > 1 else ""), Pal.WHITE if h.damage == h.base else (Pal.GREEN if h.damage > h.base else Pal.RED_LIGHT))
	reset_size()
	_place = 0
	_follow()

func text() -> String:
	return "".join(_row.get_children().map(func(l: Label) -> String: return l.text)) if visible else ""

func _word(s: String, color: Color) -> void:
	var l := Ui.label(s, "title", color)
	l.mouse_filter = MOUSE_FILTER_IGNORE
	_row.add_child(l)

func _process(_d: float) -> void:
	if _unit >= 0:
		_follow()

func _follow() -> void:
	var u: UnitNode = fight.units.get(_unit)
	visible = u != null and not u.gone and not _hits.is_empty()
	if not visible:
		return
	var spots := _spots(u)
	# Stay where it is for as long as that is a good place.
	for k in spots.size():
		var i := (_place + k) % spots.size()
		if _free(Rect2(spots[i], size)):
			_place = i
			position = spots[i]
			return
	position = spots[_place]

func _spots(u: UnitNode) -> Array[Vector2]:
	var r := u.rect()
	var mid := u.position.x - size.x / 2
	var all: Array[Vector2] = [Vector2(mid, u.crown() - size.y - 3), Vector2(r.end.x + 3 - size.x, r.position.y - 1), Vector2(r.position.x - 3, r.position.y - 1),
		Vector2(mid, r.position.y + 2), Vector2(mid, r.get_center().y - size.y / 2)]
	for i in all.size():
		all[i] = Vector2(clampf(all[i].x, 2, 638 - size.x), all[i].y).round()
	return all

func _free(r: Rect2) -> bool:
	if r.position.y < TOP or r.intersects(fight.held_rect()):
		return false
	for u: UnitNode in fight.units.values():
		if not u.gone and u.space().slice(1).any(func(s: Rect2) -> bool: return s.intersects(r)):
			return false
	return true
