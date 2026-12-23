extends CanvasLayer
## Shared interface services: theme, labels, tooltips, toasts, pop-ups and the big card preview.
##
##   Ui.label("Hello", "title", Pal.GOLD)          styles: huge, title, text, small
##   Ui.tip(control, func(): return [{title, text, icon?, color?}])
##   Ui.toast("Gold!", "gold")                      kinds: info, good, bad, gold
##   if await Ui.confirm("Leave?", "The run is saved."): ...
##   Ui.show_cards("Deck", cards)                   view only
##   var picks = await Ui.pick_cards("Upgrade a card", cards, 1, 1, true)   indices, or null if cancelled
##   Ui.open(modal)                                 any Modal; Esc closes the newest

signal popup_changed

const FONT := {"small": ["body", 8], "text": ["text", 11], "title": ["display", 16], "huge": ["display", 32]}

var modals: Array[Modal] = []
var _fonts := {}
var _tips: TipLayer
var _toasts: VBoxContainer
var _preview: CardView
var _preview_owner: Object
var _boxes := {}
var _meta := {}
var _cursor_scale := 0

func _ready() -> void:
	layer = 50
	process_mode = PROCESS_MODE_ALWAYS
	for id in ["body", "text", "display"]:
		_fonts[id] = Assets.ROOT + "fonts/%s.ttf" % id
		_fonts[id] = load(_fonts[id]) if ResourceLoader.exists(_fonts[id]) else ThemeDB.fallback_font
	var f := FileAccess.open(Assets.ROOT + "ui/ui.json", FileAccess.READ)
	if f:
		var d: Variant = JSON.parse_string(f.get_as_text())
		if d is Dictionary:
			_meta = d.get("nine_patch", {})
	ThemeBuilder.fill(ThemeDB.get_project_theme())
	var top := CanvasLayer.new()
	top.layer = 70
	add_child(top)
	_tips = TipLayer.new()
	top.add_child(_tips)
	_toasts = VBoxContainer.new()
	_toasts.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_toasts.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_toasts.position.y = 30
	_toasts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toasts.alignment = BoxContainer.ALIGNMENT_BEGIN
	top.add_child(_toasts)
	get_tree().node_added.connect(_on_node_added)
	get_window().size_changed.connect(_cursors)
	_cursors()

## Pixel cursors, scaled like the rest of the picture.
func _cursors() -> void:
	var k := maxi(1, mini(get_window().size.x / 640, get_window().size.y / 360))
	if k == _cursor_scale:
		return
	_cursor_scale = k
	for c in [["cursor", Input.CURSOR_ARROW, Vector2(1, 1)], ["cursor_hand", Input.CURSOR_POINTING_HAND, Vector2(7, 1)]]:
		var t := Assets.ui(c[0])
		if t:
			var img := t.get_image()
			img.resize(img.get_width() * k, img.get_height() * k, Image.INTERPOLATE_NEAREST)
			Input.set_custom_mouse_cursor(ImageTexture.create_from_image(img), c[1], c[2] * k)

func _on_node_added(n: Node) -> void:
	if n is BaseButton and not n.has_meta("silent"):
		n.mouse_entered.connect(func() -> void:
			if not n.disabled: Audio.sfx("ui_hover"))
		n.pressed.connect(func() -> void: Audio.sfx("ui_click"))

func _exit_tree() -> void:
	for shape in [Input.CURSOR_ARROW, Input.CURSOR_POINTING_HAND]:
		Input.set_custom_mouse_cursor(null, shape)

# ------------------------------------------------------------------ look

func font(style: String) -> Font: return _fonts[FONT[style][0]]
## The small font with narrow spaces, for card titles.
func tight_font() -> Font:
	if not _fonts.has("tight"):
		var f := FontVariation.new()
		f.base_font = font("small")
		f.spacing_space = -1
		_fonts.tight = f
	return _fonts.tight
func font_size(style: String) -> int: return FONT[style][1]

func label(text: String, style := "text", color := Pal.TEXT, outline := 0) -> Label:
	var l := Label.new()
	l.text = text
	style_label(l, style, color, outline)
	return l

func style_label(l: Label, style: String, color := Pal.TEXT, outline := 0) -> void:
	l.add_theme_font_override("font", font(style))
	l.add_theme_font_size_override("font_size", font_size(style))
	l.add_theme_color_override("font_color", color)
	if outline > 0:
		l.add_theme_constant_override("outline_size", outline)
		l.add_theme_color_override("font_outline_color", Pal.INK)

## Text with [b] [up] [down] [kw=..] markup. Wraps to its width and grows downwards.
func rich(text: String, style := "text", color := Pal.TEXT) -> RichTextLabel:
	var r := RichTextLabel.new()
	r.bbcode_enabled = true
	r.fit_content = true
	r.scroll_active = false
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for k in ["normal_font", "bold_font", "italics_font"]:
		r.add_theme_font_override(k, font(style))
		r.add_theme_font_size_override(k + "_size", font_size(style))
	r.add_theme_color_override("default_color", color)
	r.add_theme_constant_override("line_separation", 0)
	r.text = bb(text)
	return r

## Converts the engine's card markup to plain BBCode.
func bb(text: String) -> String:
	for e in [["[up]", "[color=#9ccb4c]"], ["[/up]", "[/color]"], ["[down]", "[color=#f4844d]"], ["[/down]", "[/color]"],
			["[b]", "[color=#fffdec]"], ["[/b]", "[/color]"], ["[/kw]", "[/color]"]]:
		text = text.replace(e[0], e[1])
	return _re("\\[kw=[^\\]]*\\]").sub(text, "[color=#f4d069]", true)

## *Words with a stress* in a colour of their own.
func stressed(text: String, color: Color) -> String:
	return _re("\\*([^*\\n]+)\\*").sub(text, "[color=#%s]$1[/color]" % color.to_html(false), true)

## Without any markup.
func plain(text: String) -> String:
	return _re("\\*([^*\\n]+)\\*").sub(_re("\\[[^\\]]*\\]").sub(text, "", true), "$1", true)

var _regexes := {}
func _re(p: String) -> RegEx:
	if not _regexes.has(p):
		_regexes[p] = RegEx.create_from_string(p)
	return _regexes[p]

## 9-patch by name: panel, panel_dark, tooltip, button, button_hover, button_pressed, button_disabled, chip...
## Uses assets/ui/<name>.png when it exists, else a drawn one.
func box(id: String) -> StyleBox:
	if not _boxes.has(id):
		_boxes[id] = ThemeBuilder.box(id, _meta.get(ThemeBuilder.ALIAS.get(id, id), {}))
	return _boxes[id]

## The same, lit up.
func lit_box(id: String) -> StyleBox:
	var key := id + "*"
	if not _boxes.has(key):
		_boxes[key] = box(id).duplicate()
		_boxes[key].modulate_color = Color(1.7, 1.55, 1.75)
	return _boxes[key]

func panel(id := "panel") -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", box(id))
	return p

func button(text: String, on_press := Callable(), min_width := 0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size.x = min_width
	if on_press.is_valid():
		b.pressed.connect(on_press)
	return b

func icon(tex: Texture2D, size := Vector2.ZERO) -> TextureRect:
	var t := TextureRect.new()
	t.texture = tex
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.custom_minimum_size = size if size != Vector2.ZERO else tex.get_size()
	t.size = t.custom_minimum_size
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return t

# ------------------------------------------------------------------ tooltips

## `sections` is called when the pointer enters and returns an Array of {title, text, icon, color} or {card}.
func tip(c: Control, sections: Callable) -> void:
	c.mouse_entered.connect(func() -> void: show_tip(c.get_global_rect(), sections.call(), c))
	c.mouse_exited.connect(func() -> void: hide_tip(c))
	c.tree_exiting.connect(func() -> void: hide_tip(c))
	c.focus_entered.connect(func() -> void: show_tip(c.get_global_rect(), sections.call(), c))
	c.focus_exited.connect(func() -> void: hide_tip(c))

func show_tip(anchor: Rect2, sections: Array, who: Object = null) -> void:
	_tips.show_for(anchor, sections, who)

func hide_tip(who: Object = null) -> void:
	_tips.hide_for(who)

## Explanations for everything a card mentions.
func card_sections(card: Dictionary) -> Array:
	var out := []
	var ids := []
	for k in card.get("keywords", []):
		ids.append(str(k).to_lower())
	for m in _re("\\[kw=([^\\]]*)\\]").search_all(str(card.get("text", ""))):
		if not ids.has(m.get_string(1)):
			ids.append(m.get_string(1))
	for id: String in ids:
		if id.begins_with("card:"):
			var c := Game.thing("cards", id.substr(5))
			if not c.is_empty():
				out.append({"card": c})
			continue
		var h := Game.help(id)
		if h.text != "":
			out.append(h)
	if card.get("why") and not card.get("playable", true) and str(card.why) != "":
		out.append({"title": "Cannot play", "text": card.why, "color": Pal.RED_LIGHT})
	return out

## Double-size card with its keyword explanations next to `anchor`. Ignored by the mouse.
func preview(card: Dictionary, anchor: Rect2, who: Object, with_flavor := true) -> void:
	hide_preview()
	_preview_owner = who
	_preview = CardView.make(card, 2)
	_preview.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_tips.add_child(_preview)
	var s := Vector2(156, 216)
	var x := anchor.end.x + 6
	if x + s.x + 130 > 640 and anchor.position.x - s.x - 6 >= 0:
		x = anchor.position.x - s.x - 6
	_preview.position = Vector2(clampf(x, 4, 636 - s.x), clampf(anchor.get_center().y - s.y / 2, 4, 356 - s.y)).round()
	var tips := card_sections(card)
	if with_flavor and card.get("flavor"):
		tips.append({"title": "", "text": "[i]%s[/i]" % card.flavor, "color": Pal.DIM})
	_tips.show_for(Rect2(_preview.position, s), tips, who, [anchor])

func hide_preview(who: Object = null) -> void:
	if who and who != _preview_owner:
		return
	if is_instance_valid(_preview):
		_preview.queue_free()
		_preview = null
		_tips.hide_for(_preview_owner)
	_preview_owner = null

# ------------------------------------------------------------------ toasts

## Move the toasts sideways off the middle, for screens with something to read there. 0 = middle.
func shift_toasts(x: float) -> void:
	_toasts.offset_left = x
	_toasts.offset_right = x

func toast(text: String, kind := "info") -> void:
	for t in _toasts.get_children():
		if t.get_meta("text", "") == text:
			return
	while _toasts.get_child_count() >= 4:
		_toasts.get_child(0).free()
	var p := panel("tooltip")
	p.set_meta("text", text)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	p.add_child(label(text, "text", {"good": Pal.GREEN, "bad": Pal.RED_LIGHT, "gold": Pal.GOLD}.get(kind, Pal.TEXT)))
	_toasts.add_child(p)
	p.modulate.a = 0.0
	var tw := p.create_tween()
	tw.tween_property(p, "modulate:a", 1.0, 0.12)
	tw.tween_interval(2.2 + text.length() * 0.03)
	tw.tween_property(p, "modulate:a", 0.0, 0.3)
	tw.tween_callback(p.queue_free)

# ------------------------------------------------------------------ pop-ups

func open(m: Modal) -> Modal:
	hide_tip()
	hide_preview()
	modals.append(m)
	# A key must not press what lies behind. It gets the focus back afterwards.
	var owner_ := get_viewport().gui_get_focus_owner()
	var had := owner_.get_instance_id() if owner_ is BaseButton else 0
	if owner_:
		owner_.release_focus()
	add_child(m)
	m.closed.connect(func(_r: Variant) -> void:
		modals.erase(m)
		popup_changed.emit()
		if had != 0:
			_refocus.call_deferred(had))
	popup_changed.emit()
	return m

func _refocus(id: int) -> void:
	var c := instance_from_id(id) as BaseButton
	if c == null or not c.is_visible_in_tree() or c.disabled:
		return
	var now := get_viewport().gui_get_focus_owner()
	var on_top: bool = modals.is_empty() or modals.back().is_ancestor_of(c)
	if on_top and (now == null or now.is_queued_for_deletion()):
		c.grab_focus()

func has_popup() -> bool:
	return not modals.is_empty()

func close_all() -> void:
	hide_tip()
	hide_preview()
	for m: Modal in modals.duplicate():
		m.close(null)

func confirm(title: String, text := "", yes := "Yes", no := "No") -> bool:
	var m := ConfirmDialog.new()
	m.build(title, text, yes, no)
	open(m)
	return await m.closed == true

func show_cards(title: String, cards: Array, note := "") -> CardGrid:
	var g := CardGrid.new()
	g.build(title, cards, {"note": note})
	open(g)
	return g

## Returns the picked indices, or null when cancelled.
func pick_cards(title: String, cards: Array, least := 1, most := 1, can_cancel := false) -> Variant:
	var g := CardGrid.new()
	g.build(title, cards, {"min": least, "max": most, "cancel": can_cancel, "pick": true})
	open(g)
	return await g.closed

func _unhandled_input(e: InputEvent) -> void:
	if has_popup() and e.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		modals.back().cancel()
