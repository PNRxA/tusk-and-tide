class_name Journal
extends Modal
## The five stories as far as they are told: chapters on the left page, the words on the right one.
## `Ui.open(Journal.new().with("Seal"))`; "Morning" is the page they share.

const BIG := Vector2(616, 304)
const INK := Color("35203a")
const FAINT := Color("a08360")
var _tabs := {}
var _book: StoryBook
var _who := ""
var _at := 0
var _page := 0
var _rows: Array[Button] = []
var _scroll: ScrollContainer

func with(class_ := "Dino") -> Journal:
	(get_child(0) as ColorRect).color.a = 0.86
	frame.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
	body.add_theme_constant_override("separation", 3)
	var top := MenuKit.hbox(4)
	body.add_child(top)
	for c: String in MenuKit.CLASSES:
		var b := MenuKit.tab(MenuKit.hero(c).name, show_story.bind(c), 74)
		b.icon = Assets.tex("ui/head_%s.png" % MenuKit.hero(c).id)
		_tabs[c] = b
		top.add_child(b)
	var m := MenuKit.tab("Morning", show_story.bind("Morning"), 74)
	_tabs.Morning = m
	top.add_child(m)
	top.add_child(MenuKit.gap())
	top.add_child(Ui.button("Close", cancel, 60))
	_book = StoryBook.make(Vector2.ZERO, BIG)
	body.add_child(_book)
	show_story(class_ if _tabs.has(class_) else "Dino")
	set_meta("first_focus", _tabs[_who])
	return self

func show_story(who: String) -> void:
	if _who != "" and who != _who:
		_book.turn()
	_who = who
	for k: String in _tabs:
		_tabs[k].set_pressed_no_signal(k == who)
	_rows.clear()
	MenuKit.clear(_book.left)
	MenuKit.clear(_book.right)
	if who == "Morning":
		_morning()
		return
	var s: Dictionary = TtProfile.story(who)
	var all: Array = TtProfile.journal(who)
	var v := MenuKit.vbox(2)
	v.position = Vector2(6, 2)
	v.size = _book.left.size - Vector2(10, 4)
	_book.left.add_child(v)
	var top := MenuKit.hbox(6)
	top.add_child(Ui.label(str(s.get("name", MenuKit.hero(who).name)), "title", Color("7c2324")))
	top.add_child(MenuKit.gap())
	var st := StoryBook.stars(int(s.get("chapter", 0)))
	st.size_flags_vertical = SIZE_SHRINK_CENTER
	top.add_child(st)
	v.add_child(top)
	var title := str(s.get("title", ""))
	v.add_child(Ui.label("%s, %s" % [MenuKit.hero(who).name, title if title != "" else MenuKit.hero(who).title], "text", Color("8a6440")))
	var line := ColorRect.new()
	line.color = Color("cdac7e")
	line.custom_minimum_size.y = 1
	v.add_child(line)
	for i in all.size():
		var b := _row(all[i], i, int(s.get("chapter", 0)))
		_rows.append(b)
		v.add_child(b)
	var last := clampi(int(s.get("chapter", 0)) - 1, 0, maxi(0, all.size() - 1))
	if all.is_empty() or int(s.get("chapter", 0)) == 0:
		_say("Nothing is written here yet.\n\nNow and then a meeting on the mountain is meant for %s alone. It turns up where the road bends anyway, two of them at most in one climb, and it does not matter how the climb ends." % MenuKit.hero(who).name)
	else:
		show_chapter(last)

func _row(c: Dictionary, i: int, told: int) -> Button:
	var b := Button.new()
	b.theme_type_variation = "Flat"
	b.toggle_mode = true
	b.custom_minimum_size = Vector2(_book.left.size.x - 10, 45)
	b.disabled = not c.done
	b.focus_mode = FOCUS_ALL if c.done else FOCUS_NONE
	var hot := StyleBoxFlat.new()
	hot.bg_color = Color("e2c693")
	for st in ["hover", "focus", "pressed", "hover_pressed"]:
		b.add_theme_stylebox_override(st, hot)
	b.pressed.connect(show_chapter.bind(i))
	var h := MenuKit.hbox(7)
	h.set_anchors_preset(PRESET_FULL_RECT)
	h.offset_left = 5
	h.mouse_filter = MOUSE_FILTER_IGNORE
	b.add_child(h)
	var n := Ui.label(str(i + 1), "title", Color("7c2324") if c.done else Color("cdac7e"))
	n.custom_minimum_size.x = 12
	n.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(n)
	var v := MenuKit.vbox(-1)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.mouse_filter = MOUSE_FILTER_IGNORE
	h.add_child(v)
	v.add_child(Ui.label(c.name if c.done else ("Still to come" if i == told else "..."), "text", INK if c.done else FAINT))
	var more: String = c.summary if c.done else ("Reach the summit with %s." % MenuKit.hero(_who).name if i == told and i == 4 else "")
	if more != "":
		var p := MenuKit.para(Ui.plain(more), _book.left.size.x - 44, "text", Color("8a6440"))
		p.add_theme_constant_override("line_spacing", -1)
		v.add_child(p)
	return b

func show_chapter(i: int) -> void:
	var all: Array = TtProfile.journal(_who)
	if i >= all.size() or not all[i].done:
		return
	_at = i
	for k in _rows.size():
		_rows[k].set_pressed_no_signal(k == i)
	var c: Dictionary = all[i]
	if i == 4:
		_ending(c)
	else:
		_say("\n\n".join(c.pages), c.name, Assets.event_art("story_%s_%d" % [MenuKit.hero(_who).id, i + 1]) if Assets.has("events/story_%s_%d.png" % [MenuKit.hero(_who).id, i + 1]) else null)

func _say(text: String, title := "", pic: Texture2D = null) -> void:
	MenuKit.clear(_book.right)
	_scroll = MenuKit.scroll(_book.right.size - Vector2(6, 4))
	_scroll.position = Vector2(5, 2)
	_scroll.focus_mode = FOCUS_ALL
	_scroll.gui_input.connect(_read_on)
	_book.right.add_child(_scroll)
	var v := MenuKit.vbox(6)
	_scroll.add_child(v)
	var w := _book.right.size.x - 22
	if pic:
		var hold := Control.new()
		hold.custom_minimum_size = Vector2(w, 137)
		var rim := ColorRect.new()
		rim.color = INK
		rim.size = Vector2(242, 137)
		rim.position.x = roundf((w - 242) / 2)
		hold.add_child(rim)
		var i := Ui.icon(pic, Vector2(240, 135))
		i.position = rim.position + Vector2(1, 1)
		hold.add_child(i)
		v.add_child(hold)
	if title != "":
		v.add_child(MenuKit.para(title, w, "title", Color("7c2324")))
	var t := Teller.make(w)
	t.text = t.dress(text)
	v.add_child(t)

## Arrows and Page keys read on; at either end they go on to whatever is next to the page.
func _read_on(e: InputEvent) -> void:
	var step := 0
	for a: Array in [["ui_down", 30], ["ui_up", -30], ["ui_page_down", 200], ["ui_page_up", -200]]:
		if e.is_action_pressed(a[0], true):
			step = a[1]
	var was := _scroll.scroll_vertical
	_scroll.scroll_vertical += step
	if _scroll.scroll_vertical != was:
		_scroll.accept_event()

## The last chapter is a picture; here is a small one, and the way back into it.
func _ending(c: Dictionary) -> void:
	var id: String = MenuKit.hero(_who).id
	_print(id, c.name, c.summary, func() -> void: Ui.open(EndingScreen.new().with({"id": id, "name": c.name, "title": TtProfile.story(_who).title, "pages": c.pages}, true)))

func _print(id: String, name_: String, text: String, act: Callable) -> void:
	MenuKit.clear(_book.right)
	var v := MenuKit.vbox(7)
	v.position = Vector2(7, 6)
	v.size.x = _book.right.size.x - 12
	_book.right.add_child(v)
	var hold := Control.new()
	hold.custom_minimum_size = Vector2(276, 160)
	hold.clip_contents = true
	var rim := ColorRect.new()
	rim.color = INK
	rim.size = Vector2(276, 160)
	hold.add_child(rim)
	var win := Control.new()
	win.clip_contents = true
	win.position = Vector2(2, 2)
	win.size = Vector2(272, 156)
	var i := Ui.icon(Assets.bg("ending_" + id))
	i.position = Vector2(-184, -110) if id != "ptero" else Vector2(-340, -190)
	i.modulate = Color.WHITE if act.is_valid() else Color(0.09, 0.08, 0.2)
	win.add_child(i)
	hold.add_child(win)
	v.add_child(hold)
	v.add_child(MenuKit.para(name_, 270, "title", Color("7c2324")))
	v.add_child(MenuKit.para(Ui.plain(text), 270, "text", INK))
	if not act.is_valid():
		return
	var b := Ui.button("See it again", act, 110)
	b.size_flags_horizontal = SIZE_SHRINK_CENTER
	v.add_child(b)

func _morning() -> void:
	var m: Dictionary = TtProfile.morning()
	var v := MenuKit.vbox(6)
	v.position = Vector2(6, 2)
	_book.left.add_child(v)
	var w := _book.left.size.x - 14
	v.add_child(Ui.label(str(m.get("name", "Morning")) if m.open else "One more page", "title", Color("7c2324")))
	v.add_child(MenuKit.para("Five stories, and one morning after." if m.open else "This one belongs to all five of them. It is written once every story has been told to its end.", w, "text", INK))
	for c: String in MenuKit.CLASSES:
		var s: Dictionary = TtProfile.story(c)
		var h := MenuKit.hbox(8)
		var f := MenuKit.head(c, Vector2(32, 32))
		f.modulate = Color.WHITE if int(s.chapter) >= 5 else Color(0.45, 0.36, 0.4, 0.75)
		h.add_child(f)
		var t := MenuKit.vbox(2)
		t.alignment = BoxContainer.ALIGNMENT_CENTER
		t.add_child(Ui.label(MenuKit.hero(c).name, "text", INK if int(s.chapter) >= 5 else FAINT))
		t.add_child(StoryBook.stars(int(s.chapter)))
		h.add_child(t)
		v.add_child(h)
	if m.open:
		_print("morning", str(m.name), "Nobody planned it.", func() -> void: _see_morning())
	else:
		_print("morning", "Not yet", "%d of 5 stories are told." % int(m.get("told", 0)), Callable())

func _see_morning() -> void:
	var m: Dictionary = TtProfile.morning()
	Ui.open(EndingScreen.new().with({"id": "morning", "name": m.name, "title": "", "pages": m.pages}, true))
	TtProfile.set_morning_seen()
