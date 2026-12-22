class_name Teller
extends RichTextLabel
## Text that writes itself. `tell(text)` starts, `finish()` shows the rest at once; `told` when it is all there.
## `quiet` is for stories: slower, and it draws breath between sentences.

signal told

const SPEED := {"slow": 35.0, "normal": 75.0, "fast": 160.0, "instant": 0.0}
var writing := false
## Words said with a stress, *like these*.
var stress := Color("9c3a2a")
var quiet := false
var _plain := ""
var _at := 0.0
var _hold := 0.0

static func make(width: float, color := Color("35203a")) -> Teller:
	var t := Teller.new()
	t.bbcode_enabled = true
	t.fit_content = true
	t.scroll_active = false
	t.mouse_filter = MOUSE_FILTER_IGNORE
	t.add_theme_color_override("default_color", color)
	if color.get_luminance() > 0.5:
		t.stress = Pal.GOLD
	for f in ["normal_font", "bold_font", "italics_font"]:
		t.add_theme_font_override(f, Ui.font("text"))
	for f in ["normal_font_size", "bold_font_size", "italics_font_size"]:
		t.add_theme_font_size_override(f, 11)
	t.custom_minimum_size.x = width
	return t

## Markup of the story writers. Between paragraphs half a line is enough; books are small.
func dress(what: String) -> String:
	return Ui.stressed(Ui.bb(what), stress).replace("\n\n", "\n[font_size=3]\n[/font_size]")

func tell(what: String) -> void:
	text = dress(what)
	_plain = get_parsed_text()
	_at = 0.0
	_hold = 0.0
	writing = true
	if _rate() <= 0.0 or Fx.reduced:
		finish()
		return
	visible_characters = 0

func finish() -> void:
	var was := writing
	writing = false
	visible_characters = -1
	if was:
		told.emit()

func _rate() -> float:
	var r: float = SPEED.get(str(TtProfile.setting("text_speed", "normal")), 75.0)
	return r * 0.62 if quiet else r

func _process(delta: float) -> void:
	if not writing:
		return
	if _hold > 0.0:
		_hold -= delta
		return
	var from := int(_at)
	_at = minf(_at + delta * _rate(), _plain.length())
	for i in range(from, int(_at)):
		var pause := _breath(i)
		if pause > 0.0:
			_at = i + 1
			_hold = pause
			break
	visible_characters = int(_at)
	if int(_at) >= _plain.length():
		finish()
		return
	var box := get_parent() as ScrollContainer
	if box and box.get_v_scroll_bar().max_value > box.size.y:
		var line := get_character_line(maxi(0, visible_characters))
		box.scroll_vertical = int(get_line_offset(line) - box.size.y + 28)

func _breath(i: int) -> float:
	if not quiet or i + 1 >= _plain.length():
		return 0.0
	var k := 75.0 / maxf(20.0, _rate() / 0.62)
	if _plain[i] == "\n" and _plain[i + 1] != "\n":
		return 0.55 * k
	return 0.22 * k if _plain[i] in [".", "?", "!"] and _plain[i + 1] in [" ", "\""] else 0.0
