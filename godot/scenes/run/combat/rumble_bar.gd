class_name RumbleBar
extends Control
## Hilda's Rumble: snow piling up in twelve notches under her HP. The last few glow and shake before it all comes down.

const FULL := 12
const H := 6
var now := 0
var _shown := 0.0
var _t := 0.0

static func make() -> RumbleBar:
	var b := RumbleBar.new()
	b.mouse_filter = MOUSE_FILTER_IGNORE
	b.hide()
	return b

func put(n: int) -> void:
	now = clampi(n, 0, FULL)
	visible = now > 0
	queue_redraw()

func _process(delta: float) -> void:
	if not visible:
		_shown = 0.0
		return
	_t += delta
	if now >= 9 or _shown != now:
		_shown = move_toward(_shown, now, delta * 14.0)
		queue_redraw()

func _draw() -> void:
	var w := FULL * 4 + 1
	var x0 := roundf((size.x - w) / 2.0)
	var near := now >= 9 and not Fx.reduced
	if near:
		x0 += roundf(sin(_t * 41.0) * (1.0 if now >= 11 else 0.6))
	draw_rect(Rect2(x0 - 1, 0, w + 2, H), Pal.INK)
	var glow := 0.5 + 0.5 * sin(_t * 9.0) if near else 0.0
	for i in FULL:
		var on := i < int(ceilf(_shown))
		var c := Color("2a3a66")
		if on:
			c = Color("9fd4ee").lerp(Color("ffffff"), float(i) / FULL)
			if now >= 9:
				c = c.lerp(Pal.GOLD, glow * 0.7)
		draw_rect(Rect2(x0 + 1 + i * 4, 1, 3, H - 2), c)
		if on:
			draw_rect(Rect2(x0 + 1 + i * 4, H - 2, 3, 1), Color("5f93c9"))
