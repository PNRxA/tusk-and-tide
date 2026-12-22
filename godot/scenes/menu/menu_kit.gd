class_name MenuKit
## Parts shared by the menu screens and rooms: backdrops, headers, hero facts, small layout helpers.

const CLASSES := ["Dino", "Seal", "Hyrax", "Ptero", "Mammoth"]
const HEROES := {
	"Dino": {"id": "dino", "name": "Rexa", "title": "the Last Rex", "quote": "Small arms. Big plans.", "bark": "roar_dino",
		"lore": "Everyone she knew looked up at the falling star. Rexa has been looking for the way up to it ever since, and has a word or two ready.",
		"ways": [["Fury", "Rage that builds with every wound, given or taken."], ["Apex", "Fewer, heavier bites, each harder than the last."], ["Hatchery", "Keep the eggs warm. Meet the family."]],
		"relic": "amber_heart", "easy": 1, "tough": 5},
	"Seal": {"id": "seal", "name": "Marlow", "title": "Knight of the Floe", "quote": "Honour. Duty. Herring.", "bark": "bark_seal",
		"lore": "Sworn to a kingdom that has mostly melted, Marlow keeps the oath, the helm, and a strict lunch hour.",
		"ways": [["Tides", "Shift between High and Low Tide and be paid for good timing."], ["Frost", "Pile on Chill until they stop moving."], ["Shoal", "A cloak full of herring, for every occasion."]],
		"relic": "old_buoy", "easy": 2, "tough": 4},
	"Hyrax": {"id": "hyrax", "name": "Pip", "title": "of the Thousand Cousins", "quote": "Technically, an elephant.", "bark": "bark_hyrax",
		"lore": "Small, round and related to elephants, which Pip will mention. A thousand cousins are right behind. Do not ask where they sleep.",
		"ways": [["Colony", "Gather cousins. They bite when you are done."], ["Bask", "Save up sunshine, then spend it all at once."], ["Venom", "Many small nips that keep on hurting."]],
		"relic": "warm_stone", "easy": 3, "tough": 3},
	"Ptero": {"id": "ptero", "name": "Kite", "title": "Not Technically a Dinosaur", "quote": "There's a chart.", "bark": "ptero_cry",
		"lore": "A pterosaur is a whole different branch, as Kite will explain, uninvited. The scarf is real silk. The satchel is full of other people's spoons.",
		"ways": [["Altitude", "Climb out of reach, then dive and spend it all."], ["Gale", "Draw, drop and draw again until the wind does the work."], ["Magpie", "Shiny things. Hoard them, throw them, give them away."]],
		"relic": "brass_goggles", "easy": 3, "tough": 2},
	"Mammoth": {"id": "mammoth", "name": "Hilda", "title": "the Little Cousin", "quote": "Oh, I do beg your pardon.", "bark": "mammoth_trumpet",
		"lore": "She was the small one, in her family. Enormous, shy and beautifully brought up, she knits her own hats and remembers everyone's birthday.",
		"ways": [["Avalanche", "Heavy steps make the mountain rumble, until it comes down."], ["Wool", "Knit your Block, and it stays from turn to turn."], ["Memory", "Bring cards back. Keepsakes grow each time."]],
		"relic": "grandmothers_bell", "easy": 2, "tough": 5},
}
## The ways to climb. `line` for whoever chooses, `bg` is a piece of a picture and where it starts.
const MODES := {
	"Standard": {"name": "Climb", "icon": "climb", "line": "Four acts, one star. The climb as it was meant to be.", "bg": "title", "at": Vector2(356, 24)},
	"Daily": {"name": "Daily Climb", "icon": "daily", "line": "One mountain a day, the same for everybody, with three odd rules.", "bg": "act3", "at": Vector2(362, 38)},
	"Weekly": {"name": "Weekly Climb", "icon": "weekly", "line": "Three rules for a whole week. Try as often as you like: the best climb counts.", "bg": "boneyard", "at": Vector2(506, 58)},
	"Custom": {"name": "Custom Climb", "icon": "custom", "line": "Your own rules, as kind or as cruel as you please.", "bg": "shop", "at": Vector2(150, 96)},
	"Endless": {"name": "Endless Climb", "icon": "endless", "line": "Behind the summit there is another mountain. See how far you get.", "bg": "loop", "at": Vector2(266, 130)},
}
## Quiet text on top of pictures.
const SOFT := Color("dcc6a0")
const EASY := {1: "Straightforward", 2: "Some planning", 3: "Many moving parts"}
const EXTINCTION := [
	"The climb as it was meant to be.",
	"More elites block the way.",
	"Ordinary enemies hit harder.",
	"Elites hit harder.",
	"Bosses hit harder.",
	"You heal less between acts.",
	"You begin the climb wounded.",
	"Ordinary enemies have more HP.",
	"Elites have more HP.",
	"Bosses have more HP.",
	"You begin with a curse.",
	"You have one less potion slot.",
	"Card rewards are upgraded less often.",
	"Enemies carry less Gold.",
	"You have less max HP.",
	"Two bosses guard the end of act 3.",
]

static func hero(class_: String) -> Dictionary:
	return HEROES.get(class_, HEROES.Dino)

## The cry of a hero, by class or sprite id.
static func bark(id: String) -> String:
	for c: String in HEROES:
		if HEROES[c].id == Pal.base(id):
			return HEROES[c].bark
	return "buff"

static func mode(id: Variant) -> Dictionary:
	return MODES.get(str(id), MODES.Standard)

## ", daily" and the like for lists of games; empty for an ordinary climb.
static func mode_note(g: Dictionary) -> String:
	var id := str(g.get("mode", "Daily" if g.get("daily", false) else "Standard"))
	return "" if id == "Standard" else mode(id).name

## Sprite of a hero in the colours they wear: `who` is a player with `class` and `alt`.
static func sprite(who: Dictionary) -> String:
	var id: String = hero(str(who.get("class", ""))).id
	return id + "_alt" if who.get("alt", false) and not Assets.sheet(id + "_alt").is_empty() else id

## "3 days", "5 hours": how long until `unix`.
static func until(unix: int) -> String:
	var left := maxi(0, unix - int(Time.get_unix_time_from_system()))
	for e in [[86400, "day"], [3600, "hour"], [60, "minute"]]:
		if left >= e[0]:
			var n: int = left / e[0]
			return "%d %s%s" % [n, e[1], "" if n == 1 else "s"]
	return "a moment"

static func head(class_: String, size := Vector2.ZERO) -> TextureRect:
	return Ui.icon(Assets.tex("ui/head_%s.png" % class_.to_lower()), size)

static func bg(id: String, dim := 0.0) -> Control:
	var c := Control.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var t := Ui.icon(Assets.bg(id), Vector2(640, 360))
	c.add_child(t)
	if dim > 0.0:
		var r := ColorRect.new()
		r.color = Color(Pal.NIGHT, dim)
		r.set_anchors_preset(Control.PRESET_FULL_RECT)
		r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		c.add_child(r)
	return c

## Slow pixels in the air. `kind`: embers, motes, snow, bubbles.
static func motes(kind := "motes", amount := 26) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	var look: Dictionary = {
		"motes": {"colors": ["fff2a000", "fff2a0", "fcbb41", "fcbb4100"], "g": Vector2(0, -3), "v": 7.0, "life": 6.0},
		"embers": {"colors": ["fff2a0", "fcbb41", "f27e2a", "c7452200"], "g": Vector2(4, -14), "v": 12.0, "life": 4.0},
		"snow": {"colors": ["dbf6fa00", "dbf6fa", "dbf6fa", "8bd4f100"], "g": Vector2(-3, 10), "v": 8.0, "life": 9.0},
	}[kind]
	p.amount = maxi(1, amount / (3 if Fx.reduced else 1))
	p.lifetime = look.life
	p.preprocess = look.life
	p.position = Vector2(320, 190)
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(330, 180)
	p.direction = Vector2(1, -0.4)
	p.spread = 180.0
	p.initial_velocity_min = look.v * 0.3
	p.initial_velocity_max = look.v
	p.gravity = look.g
	p.scale_amount_min = 1.0
	p.scale_amount_max = 2.0
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.25, 0.7, 1.0])
	g.colors = PackedColorArray(look.colors.map(func(s: String) -> Color: return Color(s)))
	p.color_ramp = g
	return p

## Title bar with a way back. Returns the bar; add extras to it with `add_child`.
static func header(title: String, back: Callable) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.position = Vector2(8, 6)
	row.size = Vector2(624, 24)
	row.add_theme_constant_override("separation", 10)
	var b := Ui.button("Back", back, 48)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(b)
	var l := Ui.label(title, "title", Pal.GOLD, 4)
	row.add_child(l)
	return row

static func gap() -> Control:
	var c := Control.new()
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c

static func vbox(sep := 4) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	return v

static func hbox(sep := 4) -> HBoxContainer:
	var v := HBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	return v

## A label that wraps at `width`.
static func para(text: String, width: float, style := "text", color := Pal.TEXT) -> Label:
	var l := Ui.label(text, style, color)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = width
	return l

static func clear(n: Node) -> void:
	for c in n.get_children():
		n.remove_child(c)
		c.queue_free()

## Row of filled and empty pips.
static func pips(n: int, of: int, color: Color) -> Control:
	var h := hbox(2)
	for i in of:
		var r := ColorRect.new()
		r.custom_minimum_size = Vector2(6, 6)
		r.color = color if i < n else Color("382f41")
		r.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(r)
	return h

static func scroll(size: Vector2) -> ScrollContainer:
	var s := ScrollContainer.new()
	s.custom_minimum_size = size
	s.size = size
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.follow_focus = true
	return s

## Slide and fade a control in; `order` staggers a list.
static func enter(c: CanvasItem, order := 0, from := Vector2(0, 8)) -> void:
	c.modulate.a = 0.0
	var t := c.create_tween().set_parallel()
	t.tween_property(c, "modulate:a", 1.0, 0.16).set_delay(order * 0.045)
	if not Fx.reduced and not (c.get_parent() is Container):
		var p: Vector2 = c.get("position")
		c.set("position", p + from)
		t.tween_property(c, "position", p, 0.24).set_delay(order * 0.045).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)

## A label centred on `at.x` with its top at `at.y`, added to `into`.
static func centered(into: Node, text: String, at: Vector2, style := "text", color := Pal.TEXT, outline := 0, width := 320.0) -> Label:
	var l := Ui.label(text, style, color, outline)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.position = Vector2(at.x - width / 2.0, at.y).round()
	l.size.x = width
	into.add_child(l)
	return l

## A clickable plaque in the dark panel style with a gold frame when toggled on.
static func plaque(size: Vector2, act: Callable) -> Button:
	var b := Ui.button("", act)
	b.toggle_mode = true
	b.custom_minimum_size = size
	b.size = size
	b.add_theme_stylebox_override("normal", Ui.box("panel_dark"))
	b.add_theme_stylebox_override("hover", hot())
	b.add_theme_stylebox_override("pressed", Ui.box("panel"))
	b.add_theme_stylebox_override("hover_pressed", Ui.box("panel"))
	return b

## A soft pixel shadow for something standing at `at`.
static func shadow(into: Node, at: Vector2, width: int) -> void:
	var img := Image.create(width, maxi(4, width / 6), false, Image.FORMAT_RGBA8)
	var c := Vector2(img.get_size()) / 2.0
	for y in img.get_height():
		for x in width:
			if ((Vector2(x + 0.5, y + 0.5) - c) / c).length() < 1.0:
				img.set_pixel(x, y, Color(Pal.NIGHT, 0.45))
	var t := Ui.icon(ImageTexture.create_from_image(img))
	t.position = (at - c).round()
	into.add_child(t)

## A tab button that stays readable while it is the chosen one.
static func tab(text: String, act: Callable, width: int) -> Button:
	var b := Ui.button(text, act, width)
	b.toggle_mode = true
	b.theme_type_variation = "Tab"
	for c in ["font_pressed_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(c, Pal.WHITE)
	return b

## The dark panel, lit up: for hovered plaques.
static func hot() -> StyleBox:
	return Ui.lit_box("panel_dark")

## Arrow keys and gamepads walk `items` as the grid they are laid out in, and from its last row to `down`, one of the buttons below.
## Godot's own guess would rather take a wide button nearby than the next big card.
## Left and right lead along these, from the first to the last.
static func chain(row: Array[Control]) -> void:
	for i in row.size():
		if not is_instance_valid(row[i]) or not row[i].is_inside_tree():
			return
		row[i].focus_neighbor_left = row[i].get_path_to(row[maxi(i - 1, 0)])
		row[i].focus_neighbor_right = row[i].get_path_to(row[mini(i + 1, row.size() - 1)])

static func wire(items: Array[Control], cols: int, foot: Array[Control], down: Control) -> void:
	var n := items.size()
	for i in n:
		var c := items[i]
		c.focus_neighbor_left = c.get_path_to(items[i - 1] if i % cols > 0 else c)
		c.focus_neighbor_right = c.get_path_to(items[i + 1] if i % cols < cols - 1 and i + 1 < n else c)
		c.focus_neighbor_top = c.get_path_to(items[i - cols] if i >= cols else c)
		if i / cols < (n - 1) / cols:
			c.focus_neighbor_bottom = c.get_path_to(items[mini(i + cols, n - 1)])
		else:
			c.focus_neighbor_bottom = c.get_path_to(down)
		c.focus_entered.connect(func() -> void:
			for b in foot:
				b.focus_neighbor_top = b.get_path_to(c))
	for k in foot.size():
		var b := foot[k]
		b.focus_neighbor_left = b.get_path_to(foot[maxi(k - 1, 0)])
		b.focus_neighbor_right = b.get_path_to(foot[mini(k + 1, foot.size() - 1)])
		if n > 0:
			b.focus_neighbor_top = b.get_path_to(items[n - 1])
