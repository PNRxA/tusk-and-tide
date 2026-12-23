class_name CardView
extends Control
## One card. `CardView.make(card)` is 78x108, `make(card, 2)` is 156x216 with larger text,
## `make(card, 1, true)` is the compact version: title and art only (78x61).
## Set `hover_preview` for the double-size preview with keyword help on hover.

signal pressed(view: CardView)
signal hover_changed(view: CardView, on: bool)

var card := {}
var k := 1
var compact := false
var hover_preview := false
var selected := false: set = set_selected
var hovered := false
## Halo colour; transparent for none.
var glow := Color.TRANSPARENT: set = set_glow

## The text does not fit, however tight; the large card has all of it.
var overflow := false
var _glow: NinePatchRect
var _root: Control
var _body: RichTextLabel
var _words := ""

static func make(c: Dictionary, scale_ := 1, compact_ := false) -> CardView:
	var v := CardView.new()
	v.k = scale_
	v.compact = compact_
	v.set_card(c)
	return v

## The card's back.
static func back() -> TextureRect:
	return Ui.icon(Assets.tex("cards/frames/back.png"))

func _init() -> void:
	mouse_entered.connect(_hover.bind(true))
	mouse_exited.connect(_hover.bind(false))
	focus_entered.connect(_focus.bind(true))
	focus_exited.connect(_focus.bind(false))
	focus_mode = FOCUS_NONE

func base_size() -> Vector2:
	return Vector2(78, 61 if compact else 108) * k

func set_card(c: Dictionary) -> void:
	card = c
	custom_minimum_size = base_size()
	size = base_size()
	pivot_offset = (base_size() / 2).round()
	if _root:
		_root.queue_free()
	_root = Control.new()
	_root.mouse_filter = MOUSE_FILTER_IGNORE
	_root.size = base_size()
	add_child(_root)
	move_child(_root, 0 if _glow == null else 1)
	_build()

func set_glow(c: Color) -> void:
	glow = c
	if _glow == null:
		if c.a == 0.0:
			return
		_glow = NinePatchRect.new()
		_glow.texture = Assets.tex("cards/frames/glow.png")
		for m in ["left", "top", "right", "bottom"]:
			_glow.set("patch_margin_" + m, 12)
		_glow.size = base_size() / k + Vector2(12, 12)
		_glow.scale = Vector2(k, k)
		_glow.mouse_filter = MOUSE_FILTER_IGNORE
		_glow.position = Vector2(-6, -6) * k
		add_child(_glow)
		move_child(_glow, 0)
	_glow.visible = c.a > 0.0
	_glow.modulate = c

func set_selected(on: bool) -> void:
	selected = on
	glow = Pal.GOLD if on else (Color(Pal.WHITE, 0.7) if has_focus() else Color.TRANSPARENT)

## Grey out (unplayable, sold...).
func set_dim(on: bool) -> void:
	_root.modulate = Color(0.62, 0.6, 0.7) if on else Color.WHITE

func _hover(on: bool) -> void:
	hovered = on
	hover_changed.emit(self, on)
	if hover_preview:
		if on:
			Audio.sfx("card_hover")
			Ui.preview(card, get_global_rect(), self)
		else:
			Ui.hide_preview(self)

## Chosen with the arrow keys or a gamepad: the same as pointing at it.
func _focus(on: bool) -> void:
	if not selected:
		glow = Color(Pal.WHITE, 0.7) if on else Color.TRANSPARENT
	_hover(on)

func _exit_tree() -> void:
	if hover_preview:
		Ui.hide_preview(self)

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		pressed.emit(self)

func _add(tex: Texture2D, pos: Vector2, size_: Vector2) -> TextureRect:
	var t := Ui.icon(tex, size_ * k)
	t.stretch_mode = TextureRect.STRETCH_SCALE
	t.position = pos * k
	_root.add_child(t)
	return t

func _text(s: String, style: String, color: Color, rect: Rect2, outline := 0) -> Label:
	var l := Ui.label(s, style, color, outline)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.mouse_filter = MOUSE_FILTER_IGNORE
	l.clip_text = true
	l.position = rect.position
	l.size = rect.size
	_root.add_child(l)
	return l

func _build() -> void:
	var pool := str(card.get("pool", "Neutral")).to_lower()
	var kind := str(card.get("kind", "Skill")).to_lower()
	if pool in ["status", "curse"]:
		kind = pool
	_add(Assets.card(card.get("id", "")), Vector2(6, 17), Vector2(66, 40))
	var fr := Assets.frame(pool, kind)
	if compact:
		var at := AtlasTexture.new()
		at.atlas = fr
		at.region = Rect2(0, 0, 78, 61)
		fr = at
	_add(fr, Vector2.ZERO, base_size() / k)
	if card.get("duo") != null:
		_duo()
	var up := int(card.get("upgrades", 0)) > 0
	var cost := int(card.get("cost", -2))
	var name_color := Pal.GREEN if up else Pal.WHITE
	var left := 20 if cost != -2 else 10
	# Kite's frame has a goggle lens in the corner: small names pass under it, big ones end before it.
	var lens := pool == "ptero"
	# Hilda's has the end of a scarf there.
	var right := 70 if (lens or pool == "mammoth") and k > 1 else 76
	# Long names get tighter spaces or a smaller font first, then a second line.
	var title: String = card.get("name", "?")
	var style := "small"
	if k > 1:
		style = "title"
		for s in ["title", "text", "small"]:
			style = s
			if Ui.font(s).get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.font_size(s)).x <= (right - 2 - left) * k:
				break
		if style == "small":
			right = 76
	if k == 1 and _name_width(title) > right - left and " " in title:
		_two_lines(title, name_color, left, 70 if lens else 76)
		title = ""
	var l := _text(title, style, name_color, Rect2(left * k, (4 if lens else 3) * k, (right - left) * k, 12 * k))
	if style == "small" and Ui.font("small").get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x > l.size.x:
		l.add_theme_font_override("font", Ui.tight_font())
	if l.get_theme_font("font").get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.font_size(style)).x > l.size.x:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		l.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	if cost != -2:
		_add(Assets.energy(pool), Vector2.ZERO, Vector2(19, 19))
		var base := int(card.get("base_cost", cost))
		var color := Pal.WHITE if cost == base else (Pal.GREEN if cost < base else Pal.RED_LIGHT)
		_text("X" if cost == -1 else str(cost), "title" if k == 1 else "huge", color, Rect2(k, 0, 20 * k, 18 * k), 2 * k).clip_text = false
	_add(Assets.tex("cards/frames/gem_%s.png" % str(card.get("rarity", "common")).to_lower()), Vector2(34, 15 if title == "" else 12), Vector2(11, 11))
	if "shiny" in card.get("tags", []):
		Glint.over(_root, Rect2(Vector2(8, 19) * k, Vector2(62, 34) * k), k)
	if compact:
		return
	var tags := [str(card.get("kind", ""))]
	for t in card.get("tags", []):
		tags.append(str(t).capitalize())
	var st := "small" if k == 1 else "text"
	# Drop the last tags when they do not fit; the full card lists them in its text.
	while tags.size() > 1 and Ui.font(st).get_string_size(" - ".join(tags), HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.font_size(st)).x > 64 * k:
		tags.pop_back()
	var line := " - ".join(tags)
	var w: float = Ui.font(st).get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.font_size(st)).x + 14 * k
	w = minf(76 * k, ceilf(w / (2.0 * k)) * 2 * k)
	var plate := NinePatchRect.new()
	plate.texture = Assets.tex("cards/frames/plate_%s.png" % kind)
	plate.patch_margin_left = 8
	plate.patch_margin_right = 8
	plate.size = Vector2(w / k, 10)
	plate.scale = Vector2(k, k)
	plate.position = Vector2(39 * k - w / 2, 53 * k)
	plate.mouse_filter = MOUSE_FILTER_IGNORE
	_root.add_child(plate)
	_text(line, st, Pal.WHITE, Rect2(plate.position.x, 53 * k, w, 10 * k))
	_write(card.get("text", ""))

## Other words on the same card, until the next `set_card`: what it would do to the enemy it is held over.
func show_text(text: String) -> void:
	if text != _words and not compact:
		_body.queue_free()
		_write(text)

func _write(text: String) -> void:
	_words = text
	overflow = false
	var st := "small" if k == 1 else "text"
	var r := Ui.rich("[center]%s[/center]" % text, st, Pal.TEXT)
	_body = r
	r.position = Vector2(5, 64) * k
	r.size = Vector2(68, 39) * k
	r.custom_minimum_size = r.size
	r.fit_content = false
	r.clip_contents = true
	r.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_root.add_child(r)
	_fit(r, st)

## Two paws at the corner of the picture.
func _duo() -> void:
	_add(Assets.tex("cards/frames/duo.png"), Vector2.ZERO, base_size() / k) if not compact else _add(Assets.tex("ui/duo_small.png"), Vector2(60, 42), Vector2(12, 12))

func _name_width(s: String) -> float:
	return Ui.tight_font().get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x

## The name band is as high as two lines of capitals, with the tails of the first in the row between them.
func _two_lines(title: String, color: Color, left: int, right: int) -> void:
	var words := title.split(" ")
	var best := 1
	var least := INF
	for i in range(1, words.size()):
		var a := _name_width(" ".join(words.slice(0, i)))
		var b := _name_width(" ".join(words.slice(i)))
		var cost := maxf(0.0, a - (right - left)) * 100.0 + maxf(0.0, b - (76 - left)) * 100.0 + maxf(a, b)
		if cost < least:
			least = cost
			best = i
	for i in 2:
		var s := " ".join(words.slice(0, best) if i == 0 else words.slice(best))
		var l := _text(s, "small", color, Rect2(left, 1 + i * 6, (right if i == 0 else 76) - left, 9))
		l.add_theme_font_override("font", Ui.tight_font())
		l.vertical_alignment = VERTICAL_ALIGNMENT_TOP
		if _name_width(s) > l.size.x:
			l.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS

## Tighten the lines until the text fits; if it still does not, show the start.
func _fit(r: RichTextLabel, st: String) -> void:
	if not r.is_inside_tree():
		await r.ready
	var h := r.size.y
	var steps := [1, 0, -1, -2, -3] if st == "small" else [1, 0, -1, -2, -3]
	for s in steps:
		r.add_theme_constant_override("line_separation", s)
		if r.get_content_height() <= h:
			return
	if st == "text":
		for f in ["normal_font", "bold_font", "italics_font"]:
			r.add_theme_font_override(f, Ui.font("small"))
			r.add_theme_font_size_override(f + "_size", 8)
		r.add_theme_constant_override("line_separation", 1)
		return
	# The wordiest: narrower spaces, and right up to the frame.
	for f in ["normal_font", "bold_font", "italics_font"]:
		r.add_theme_font_override(f, Ui.tight_font())
	r.position = Vector2(3, 63)
	# It may touch the ornaments in the corners there.
	r.add_theme_color_override("font_outline_color", Color(Pal.NIGHT, 0.9))
	r.add_theme_constant_override("outline_size", 2)
	r.size = Vector2(72, 41)
	r.custom_minimum_size = r.size
	for s in [-2, -3]:
		r.add_theme_constant_override("line_separation", s)
		if r.get_content_height() <= r.size.y - (6 if s == -2 else 0):
			return
	overflow = true
	r.vertical_alignment = VERTICAL_ALIGNMENT_TOP
