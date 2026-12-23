class_name RemoveDialog
extends Modal
## Send somebody away? `closed` carries "remove", "keep_out" (with a new code) or null.

func build(who: String, by_code: bool) -> void:
	var t := Ui.label("Remove %s?" % (who if who != "" else "this guest"), "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	var said := "Their seat is gone for good, and all they carried with it."
	if by_code:
		said += "\n\nRemove: they can come back with the code, as somebody new.\nKeep out: you get a new code, and the old one stops working."
	body.add_child(MenuKit.para(said, 300))
	var row := MenuKit.hbox(8)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	var no := Ui.button("Cancel", cancel, 70)
	row.add_child(no)
	if by_code:
		row.add_child(Ui.button("Keep out", close.bind("keep_out"), 80))
	var yes := Ui.button("Remove", close.bind("remove"), 70)
	yes.theme_type_variation = "Red"
	row.add_child(yes)
	body.add_child(row)
	no.ready.connect(no.grab_focus.call_deferred)
