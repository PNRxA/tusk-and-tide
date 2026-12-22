class_name DuoMark
extends Node2D
## Two friends slap paws over a card for both of them. `DuoMark.at(fx, pos, "Seal", "Hyrax")`.

static func at(parent: Node, pos: Vector2, one: String, two: String) -> void:
	var d := DuoMark.new()
	d.position = pos.round()
	d.z_index = 32
	parent.add_child(d)
	d._play(one, two)

func _play(one: String, two: String) -> void:
	Audio.sfx("duo")
	var sides := [[one, -1.0], [two, 1.0]]
	var all := create_tween()
	var out := 6.0 if Fx.reduced else 46.0
	for s: Array in sides:
		var i := Ui.icon(Assets.tex("ui/emblem_%s.png" % MenuKit.hero(s[0]).id), Vector2(24, 24))
		i.position = Vector2(s[1] * out - 12, -12)
		i.modulate.a = 0.0
		add_child(i)
		var t := i.create_tween()
		t.tween_property(i, "modulate:a", 1.0, 0.08)
		t.parallel().tween_property(i, "position:x", s[1] * 11.0 - 12.0, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
		t.tween_property(i, "position:x", s[1] * 15.0 - 12.0, 0.12).set_ease(Tween.EASE_OUT)
		t.tween_interval(0.4)
		t.tween_property(i, "modulate:a", 0.0, 0.18)
	all.tween_interval(0.27)
	all.tween_callback(func() -> void:
		Fx.burst(self, Vector2.ZERO, [Pal.WHITE, Pal.of_class(one), Pal.of_class(two), Pal.GOLD], {"count": 30, "speed": 110.0, "gravity": 90.0, "life": 0.7})
		Fx.shake(2.0))
	all.tween_interval(0.8)
	all.tween_callback(queue_free)
