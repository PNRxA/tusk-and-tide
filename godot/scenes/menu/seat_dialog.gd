class_name SeatDialog
extends Modal
## Going somewhere else while a seat is kept on that server. `closed` carries "rejoin", "leave" or null.

func build(seat: Dictionary) -> void:
	var t := Ui.label("You still have a seat", "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	body.add_theme_constant_override("separation", 7)
	var where := "act %d, floor %d" % [seat.act, seat.floor] if int(seat.act) > 0 else "in the lobby"
	var r := Ui.rich("[center]Room [color=#f4d069]%s[/color] keeps a place for %s, %s. Going anywhere else on this server gives it up.[/center]" % [
		TtClient.escape_bbcode(Net.name_of(seat)), MenuKit.hero(str(seat["class"])).name, where])
	r.custom_minimum_size.x = 270
	body.add_child(r)
	var row := MenuKit.hbox(8)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_child(Ui.button("Cancel", cancel, 70))
	var out := Ui.button("Give it up", func() -> void: close("leave"), 80)
	out.theme_type_variation = "Red"
	row.add_child(out)
	var back := Ui.button("Rejoin", func() -> void: close("rejoin"), 80)
	back.theme_type_variation = "Primary"
	row.add_child(back)
	body.add_child(row)
	back.ready.connect(back.grab_focus.call_deferred)
