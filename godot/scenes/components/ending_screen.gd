class_name EndingScreen
extends Modal
## The last chapter of a story: a picture, and under it the words, page by page, with nothing else about.
## `Ui.open(EndingScreen.new().with(room.ending))`. A press shows the rest of the page, the next one turns it.

## How far each picture can move up for the words without losing anything at its top.
const LIFT := {"dino": 84, "seal": 44, "hyrax": 60, "ptero": 18, "mammoth": 54, "morning": 80}

var _pages := []
var _at := -1
var _text: Teller
var _band: Panel
var _dots: Control
var _next: Button
var _skip: Button
var _after := {}
var _before := ""
var _air_before := []
var _pic: Control
var _intro: Tween
var _naming := false

func with(ending: Dictionary, again := false) -> EndingScreen:
	_after = ending
	_pages = ending.get("pages", [])
	cancellable = again
	name = "EndingScreen"
	(get_child(0) as ColorRect).color = Color.BLACK
	frame.get_parent().visible = false
	_pic = MenuKit.bg("ending_" + str(ending.id))
	_pic.modulate = Color.BLACK
	add_child(_pic)
	add_child(MenuKit.motes("motes", 14))
	_band = Panel.new()
	var box := StyleBoxFlat.new()
	box.bg_color = Color(Pal.NIGHT, 0.86)
	box.border_color = Pal.GOLD_DARK
	box.border_width_top = 1
	_band.add_theme_stylebox_override("panel", box)
	_band.position = Vector2(0, 244)
	_band.size = Vector2(640, 116)
	_band.mouse_filter = MOUSE_FILTER_IGNORE
	_band.modulate.a = 0.0
	add_child(_band)
	_text = Teller.make(560, Color("fff3d8"))
	_text.quiet = true
	_text.position = Vector2(40, 10)
	_text.told.connect(_refresh)
	_band.add_child(_text)
	_next = Ui.button("", _forward, 78)
	_next.theme_type_variation = "Primary"
	_next.position = Vector2(554, 334)
	add_child(_next)
	_skip = Ui.button("Skip", _finish, 50)
	_skip.position = Vector2(582, 6)
	_skip.modulate.a = 0.75
	add_child(_skip)
	_dots = Control.new()
	_dots.mouse_filter = MOUSE_FILTER_IGNORE
	_dots.draw.connect(func() -> void:
		for i in _pages.size():
			_dots.draw_rect(Rect2(i * 9 - _pages.size() * 9 / 2, 0, 5, 5), Pal.GOLD if i <= _at else Color("544857")))
	_dots.position = Vector2(320, 348)
	add_child(_dots)
	set_meta("first_focus", _next)
	return self

func _ready() -> void:
	modulate.a = 1.0
	_before = Audio.current
	_air_before = [Audio.air_id, Audio.air_gain]
	Audio.music("ending", 1.2)
	Audio.air("")
	for c: Control in [_next, _dots]:
		c.modulate.a = 0.0
	var late := 0.2 if Fx.reduced else 1.6
	_intro = create_tween()
	var t := _intro
	t.tween_property(_pic, "modulate", Color.WHITE, late)
	# A moment for the picture alone; a press ends it.
	if not Fx.reduced:
		t.tween_interval(1.4)
	t.tween_property(_band, "modulate:a", 1.0, 0.4)
	t.tween_callback(_begin)
	t.parallel().tween_property(_next, "modulate:a", 1.0, 0.2)
	t.parallel().tween_property(_dots, "modulate:a", 1.0, 0.2)

func _begin() -> void:
	if _at < 0 and not _naming:
		_forward()

## Enough of the picture: the first page, at once.
func _hurry() -> void:
	_intro.kill()
	_pic.modulate = Color.WHITE
	for c: Control in [_band, _next, _dots]:
		c.modulate.a = 1.0
	_begin()

func _forward() -> void:
	if _text.writing:
		_text.finish()
		return
	if _at + 1 >= _pages.size():
		_finish()
		return
	_at += 1
	if _at > 0:
		Audio.sfx("page_turn")
	_text.tell(_pages[_at])
	# The band is as tall as the page; the picture keeps what is left.
	var high := maxf(74.0, Ui.font("text").get_multiline_string_size(Ui.plain(_pages[_at]), HORIZONTAL_ALIGNMENT_LEFT, 560, 11).y + 44.0)
	_band.position.y = 360 - ceilf(high)
	_band.size.y = ceilf(high)
	_next.position = Vector2(554, 334)
	# Faces stay above the words. What this bares at the bottom is behind the band.
	var up := -minf(LIFT.get(str(_after.id), 0), ceilf(high) - 4)
	if Fx.reduced:
		_pic.position.y = up
	else:
		create_tween().tween_property(_pic, "position:y", up, 0.7).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_refresh()

func _refresh() -> void:
	_next.text = "Next" if _at + 1 < _pages.size() else "The end"
	_dots.queue_redraw()

func _input(e: InputEvent) -> void:
	if _done or Ui.modals.is_empty() or Ui.modals[-1] != self or _naming:
		return
	var press: bool = e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT
	if press and _skip.get_global_rect().has_point(e.position):
		return
	if press or e.is_action_pressed("ui_accept") and not _skip.has_focus():
		get_viewport().set_input_as_handled()
		if _at < 0:
			_hurry()
		else:
			_forward()

func _finish() -> void:
	if _done or _naming:
		return
	_intro.kill()
	var title := str(_after.get("title", ""))
	if title != "" and not cancellable:
		await _name_it(title)
	close(true)

## However it ends, the music of the place under it comes back.
func close(result: Variant) -> void:
	if not _done and _before != "" and Audio.current == "ending":
		Audio.music(_before, 0.8)
		Audio.air(_air_before[0], _air_before[1])
	super(result)

## The hero is called something else from now on.
func _name_it(title: String) -> void:
	for c: Control in [_band, _next, _skip, _dots]:
		c.hide()
	_naming = true
	var shade := ColorRect.new()
	shade.color = Color(Pal.NIGHT, 0.8)
	shade.position = Vector2(0, 244)
	shade.size = Vector2(640, 104)
	add_child(shade)
	var class_ := str(_after.id).capitalize()
	Audio.sfx("chapter_done")
	MenuKit.centered(self, "From now on, they'll call you", Vector2(320, 252), "text", Pal.TEXT, 2)
	MenuKit.centered(self, "%s, %s" % [MenuKit.hero(class_).name, title], Vector2(320, 270), "huge", Pal.GOLD, 6, 640)
	MenuKit.centered(self, "New alternate colors unlocked on the character select screen.", Vector2(320, 318), "text", Pal.TEXT, 2, 600)
	Fx.burst(self, Vector2(320, 286), [Pal.GOLD, Pal.WHITE, Pal.TEAL], {"count": 40, "speed": 120.0})
	await get_tree().create_timer(1.0 if Fx.reduced else 3.4).timeout
