class_name NameDialog
extends Modal
## Asks for the player's name. `closed` carries the name.

var _edit: LineEdit

func _init() -> void:
	super()
	cancellable = false
	body.add_theme_constant_override("separation", 7)
	var t := Ui.label("What do they call you?", "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	body.add_child(MenuKit.para("Other climbers see this name. You can change it later in Settings.", 220, "text", Pal.DIM))
	_edit = LineEdit.new()
	_edit.max_length = 16
	_edit.placeholder_text = "Your name"
	_edit.text = TtProfile.player_name()
	_edit.text_submitted.connect(func(_t: String) -> void: _done_typing())
	body.add_child(_edit)
	var ok := Ui.button("That is me", _done_typing, 90)
	ok.theme_type_variation = "Primary"
	ok.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.add_child(ok)
	_edit.ready.connect(_edit.grab_focus.call_deferred)

func _done_typing() -> void:
	if TtProfile.set_player_name(_edit.text if _edit.text.strip_edges() != "" else "Climber") == "":
		TtProfile.set_player_name("Climber")
	close(TtProfile.player_name())
