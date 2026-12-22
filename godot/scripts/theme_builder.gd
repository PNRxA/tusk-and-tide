class_name ThemeBuilder
## Fills the project theme from assets/ui (when present) and the fonts, so all scenes share one look.

## Drawn stand-ins: fill, light edge, dark edge, outline.
const DRAWN := {
	"panel": ["171536", "7467c4", "443c8c", "0b0a1e"], "panel_dark": ["0b0a1e", "443c8c", "28245a", "0b0a1e"],
	"tooltip": ["17121f", "a66735", "6b3b36", "0b0a1e"],
	"button": ["28245a", "7467c4", "171536", "0b0a1e"], "button_hover": ["443c8c", "b9aef0", "28245a", "0b0a1e"],
	"button_pressed": ["171536", "28245a", "443c8c", "0b0a1e"], "button_disabled": ["241d2e", "382f41", "17121f", "0b0a1e"],
	"button_primary": ["a66735", "f4d069", "6b3b36", "35203a"], "button_primary_hover": ["d89d43", "fdf4b8", "a66735", "35203a"],
	"button_primary_pressed": ["6b3b36", "a66735", "6b3b36", "35203a"],
	"chip": ["171536", "28245a", "0b0a1e", "0b0a1e"], "input": ["0b0a1e", "171536", "443c8c", "0b0a1e"],
	"focus": ["00000000", "f4d069", "f4d069", "00000000"], "slot": ["0b0a1e", "171536", "28245a", "0b0a1e"],
	"scroll": ["0b0a1e", "0b0a1e", "171536", "0b0a1e"], "scroll_grabber": ["443c8c", "7467c4", "28245a", "0b0a1e"],
}
## Content margins: left, top, right, bottom.
const PAD := {"panel": [10, 9, 10, 9], "panel_dark": [8, 7, 8, 7], "tooltip": [6, 4, 6, 4], "chip": [5, 2, 5, 2], "slot": [2, 2, 2, 2],
	"panel_wood": [12, 12, 12, 12], "panel_parchment": [11, 10, 11, 10], "tab": [8, 4, 8, 3], "tab_active": [8, 4, 8, 3], "ribbon": [16, 1, 16, 6],
	"slider_track": [3, 4, 3, 4], "slider_fill": [3, 4, 3, 4], "bar_frame": [2, 2, 2, 2], "focus": [2, 2, 2, 2],
	"input": [6, 3, 6, 3], "scroll": [3, 3, 3, 3], "scroll_grabber": [3, 3, 3, 3]}

## Style name -> file in assets/ui.
const ALIAS := {"panel": "panel_stone", "button": "button_normal", "button_primary": "button_primary_normal", "scroll": "scroll_track", "focus": "select"}

static func box(id: String, meta: Dictionary) -> StyleBox:
	var pad: Array = PAD.get(id, [9, 3, 9, 5])
	if id.ends_with("_pressed"):
		pad = [9, 4, 9, 4]
	var s := StyleBoxTexture.new()
	var t := Assets.ui(ALIAS.get(id, id))
	var m: Variant = [meta.get("left", 5), meta.get("top", 5), meta.get("right", 5), meta.get("bottom", 5)]
	if t == null:
		var d: Array = DRAWN.get(id, DRAWN.panel)
		t = _draw(Color(d[0]), Color(d[1]), Color(d[2]), Color(d[3]))
		m = [4, 4, 4, 4]
	s.texture = t
	for i in 4:
		s.set_texture_margin([SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM][i], float(m[i]))
		s.set_content_margin([SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM][i], float(pad[i]))
	return s

static func _draw(fill: Color, light: Color, dark: Color, line: Color) -> Texture2D:
	var n := 12
	var im := Image.create(n, n, false, Image.FORMAT_RGBA8)
	for y in n:
		for x in n:
			var e := mini(mini(x, y), mini(n - 1 - x, n - 1 - y))
			var corner := (mini(x, n - 1 - x) + mini(y, n - 1 - y))
			var c := fill
			if corner < 1:
				c = Color(0, 0, 0, 0)
			elif e == 0 or corner < 2:
				c = line
			elif e == 1 or corner < 4:
				c = light if x + y < n - 1 or y == 1 else dark
			im.set_pixel(x, y, c)
	return ImageTexture.create_from_image(im)

static func fill(t: Theme) -> void:
	t.default_font = Ui.font("text")
	t.default_font_size = Ui.font_size("text")
	for c in ["Label", "RichTextLabel", "LineEdit", "Button", "CheckBox", "OptionButton", "PopupMenu"]:
		t.set_color("font_color", c, Pal.TEXT)
	t.set_color("default_color", "RichTextLabel", Pal.TEXT)
	t.set_constant("line_separation", "RichTextLabel", 0)
	t.set_constant("line_spacing", "Label", 0)
	for c in ["Button", "OptionButton"]:
		t.set_stylebox("normal", c, Ui.box("button"))
		t.set_stylebox("hover", c, Ui.box("button_hover"))
		t.set_stylebox("pressed", c, Ui.box("button_pressed"))
		t.set_stylebox("hover_pressed", c, Ui.box("button_pressed"))
		t.set_stylebox("disabled", c, Ui.box("button_disabled"))
		t.set_stylebox("focus", c, Ui.box("focus"))
		t.set_color("font_hover_color", c, Pal.WHITE)
		t.set_color("font_focus_color", c, Pal.WHITE)
		t.set_color("font_pressed_color", c, Pal.GOLD)
		t.set_color("font_disabled_color", c, Color("786a75"))
	for v in ["Primary", "Blue", "Red", "Green"]:
		t.set_type_variation(v, "Button")
		for st in ["normal", "hover", "pressed", "disabled"]:
			t.set_stylebox(st, v, Ui.box("button_%s_%s" % [v.to_lower(), st]))
		t.set_stylebox("hover_pressed", v, Ui.box("button_%s_pressed" % v.to_lower()))
		for c in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color"]:
			t.set_color(c, v, Pal.WHITE)
	t.set_type_variation("Tab", "Button")
	for st in ["normal", "hover", "disabled"]:
		t.set_stylebox(st, "Tab", Ui.box("tab"))
	for st in ["pressed", "hover_pressed"]:
		t.set_stylebox(st, "Tab", Ui.box("tab_active"))
	for v in ["Button", "Primary", "Blue", "Red", "Green", "Tab"]:
		t.set_constant("outline_size", v, 2)
		t.set_color("font_outline_color", v, Color("35203a"))
	t.set_type_variation("Flat", "Button")
	for s in ["normal", "hover", "pressed", "hover_pressed", "disabled"]:
		var e := StyleBoxEmpty.new()
		e.set_content_margin_all(2)
		t.set_stylebox(s, "Flat", e)
	t.set_color("font_hover_color", "Flat", Pal.GOLD)
	t.set_stylebox("panel", "PanelContainer", Ui.box("panel"))
	t.set_stylebox("panel", "Panel", Ui.box("panel"))
	t.set_stylebox("panel", "PopupMenu", Ui.box("tooltip"))
	t.set_stylebox("normal", "LineEdit", Ui.box("input"))
	t.set_stylebox("focus", "LineEdit", Ui.box("focus"))
	t.set_color("font_placeholder_color", "LineEdit", Color("6b6173"))
	t.set_color("caret_color", "LineEdit", Pal.GOLD)
	t.set_constant("separation", "HBoxContainer", 4)
	t.set_constant("separation", "VBoxContainer", 4)
	for c in ["VScrollBar", "HScrollBar"]:
		t.set_stylebox("scroll", c, Ui.box("scroll"))
		for g in ["grabber", "grabber_highlight", "grabber_pressed"]:
			t.set_stylebox(g, c, Ui.box("scroll_grabber"))
	for c in ["CheckBox", "CheckButton"]:
		for st in ["normal", "hover", "pressed", "hover_pressed", "disabled"]:
			var e := StyleBoxEmpty.new()
			e.set_content_margin_all(2)
			t.set_stylebox(st, c, e)
		t.set_stylebox("focus", c, Ui.box("focus"))
		t.set_color("font_hover_color", c, Pal.WHITE)
		t.set_color("font_pressed_color", c, Pal.TEXT)
		t.set_color("font_focus_color", c, Pal.WHITE)
		if Assets.ui("check_on"):
			t.set_icon("checked", c, Assets.ui("check_on"))
			t.set_icon("unchecked", c, Assets.ui("check_off"))
	t.set_stylebox("slider", "HSlider", Ui.box("slider_track"))
	t.set_stylebox("grabber_area", "HSlider", Ui.box("slider_fill"))
	t.set_stylebox("grabber_area_highlight", "HSlider", Ui.box("slider_fill"))
	if Assets.ui("slider_grabber"):
		for g in ["grabber", "grabber_highlight", "grabber_disabled"]:
			t.set_icon(g, "HSlider", Assets.ui("slider_grabber"))
