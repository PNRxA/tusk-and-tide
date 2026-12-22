class_name JoinDialog
extends Modal
## Room code entry, online or at an address on the same network. `closed` carries the lobby screen's arguments.

var _code: LineEdit
var _addr: LineEdit
var _where: OptionButton
var _ok: Button

func _init() -> void:
	super()
	body.add_theme_constant_override("separation", 7)
	var t := Ui.label("Join with a code", "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	_code = LineEdit.new()
	_code.max_length = 6
	_code.placeholder_text = "CODE"
	_code.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_code.custom_minimum_size = Vector2(200, 44)
	_code.add_theme_font_override("font", Ui.font("huge"))
	_code.add_theme_font_size_override("font_size", 32)
	_code.add_theme_color_override("font_color", Pal.GOLD)
	_code.text_changed.connect(_typed)
	_code.text_submitted.connect(func(_t: String) -> void: _go())
	body.add_child(_code)
	var row := MenuKit.hbox(6)
	row.add_child(Ui.label("Where"))
	_where = OptionButton.new()
	_where.add_item("Online")
	_where.add_item("Same network")
	_where.size_flags_horizontal = SIZE_EXPAND_FILL
	_where.item_selected.connect(func(_i: int) -> void: _refresh())
	row.add_child(_where)
	body.add_child(row)
	_addr = LineEdit.new()
	_addr.placeholder_text = "Host's address, like 192.168.1.5"
	_addr.text = str(TtProfile.setting("lan_address", ""))
	_addr.text_changed.connect(func(_t: String) -> void: _refresh())
	body.add_child(_addr)
	body.add_child(MenuKit.para("You can join at any time, even in the middle of a fight.", 200, "text", Pal.DIM))
	var foot := MenuKit.hbox(8)
	foot.alignment = BoxContainer.ALIGNMENT_CENTER
	foot.add_child(Ui.button("Cancel", cancel, 70))
	_ok = Ui.button("Next", _go, 70)
	_ok.theme_type_variation = "Primary"
	foot.add_child(_ok)
	body.add_child(foot)
	_code.ready.connect(_code.grab_focus.call_deferred)
	_refresh()

func _typed(t: String) -> void:
	var at := _code.caret_column
	_code.text = t.to_upper().strip_edges()
	_code.caret_column = at
	_refresh()

func _refresh() -> void:
	_addr.visible = _where.selected == 1
	_ok.disabled = _code.text.length() < 4 or (_addr.visible and _addr.text.strip_edges() == "")

func _go() -> void:
	if _ok.disabled:
		return
	var a := ""
	if _addr.visible:
		a = _addr.text.strip_edges()
		TtProfile.set_setting("lan_address", a)
	close({"mode": "join", "code": _code.text, "address": a})
