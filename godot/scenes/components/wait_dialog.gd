class_name WaitDialog
extends Modal
## On the way back to a kept seat. Nothing else can be started meanwhile; Cancel ends the attempt.

func build(where: String) -> void:
	body.add_theme_constant_override("separation", 8)
	var t := Ui.label("Back to %s" % where, "title", Pal.GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.add_child(t)
	var l := Ui.label("Connecting...", "text", MenuKit.SOFT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.custom_minimum_size.x = 180
	body.add_child(l)
	var b := Ui.button("Cancel", cancel, 80)
	b.size_flags_horizontal = SIZE_SHRINK_CENTER
	body.add_child(b)
	b.ready.connect(b.grab_focus.call_deferred)

func cancel() -> void:
	if Client.is_online() or Router.busy:
		return	# there already
	Client.disconnect_from_server()
	super()
