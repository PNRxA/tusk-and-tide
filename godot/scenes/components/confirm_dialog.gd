class_name ConfirmDialog
extends Modal
## Yes/no question. `closed` carries true for yes. Use `await Ui.confirm(...)`.

func build(title: String, text: String, yes: String, no: String) -> void:
	var t := Ui.label(title, "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	if text != "":
		var r := Ui.rich("[center]%s[/center]" % text)
		r.custom_minimum_size.x = 240
		body.add_child(r)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 10)
	var y := Ui.button(yes, func() -> void: close(true), 70)
	y.theme_type_variation = "Primary"
	if no != "":
		row.add_child(Ui.button(no, cancel, 70))
	row.add_child(y)
	body.add_child(row)
	y.ready.connect(y.grab_focus.call_deferred)
