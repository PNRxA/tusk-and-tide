extends "res://tests/regress_modes.gd"
## Playing with friends anywhere, with a code: every state and every error, made up through `Online.fake`.
## `--like=online` runs only these. The real thing is tried with two or three tours, see docs/UI.md.

const CODE := "7K3M-QX9D"
const OFF := "Online play is not set up in this build."
## Lilypad's own sentences, by the code they come with.
const SENTENCES := {
	"online_no_such_code": "No game with that code is online. Check the code, and that your friend's game is still open.",
	"online_host_full": "That game is full.",
	"online_not_open": "That game is not letting anybody new in at the moment.",
	"online_kicked": "The host removed you from the game.",
	"online_host_gone": "The host has closed the game or lost their connection.",
	"online_version": "Your friend's game has a different version (8). Both of you need the same one.",
	"online_server_cannot_hide": "The online server needs an update before it can hide everyone's IP address, so nobody can join yet.",
	"online_wrong_game": "That code belongs to a different game.",
	"online_timeout": "The host could not be reached. Try again in a moment.",
	"online_unreachable": "The online server can't be reached. Check your internet connection and try again.",
	"online_not_trusted": "The online server is not the one this game expects. Update the game or check the server address.",
	"online_server_full": "The online server is full right now. Try again later.",
	"online_too_many": "Too many attempts. Wait a minute and try again.",
	"online_wrong_party": "That game is not the one it says it is. Ask your friend for the code again.",
	"online_failed": "Something went wrong on this computer: address already in use (os error 98)"}

func hosting(status: String, guests := 0, code := CODE, error := "") -> Dictionary:
	var g := []
	for i in guests:
		g.append({"id": "g%d" % i, "route": "relayed" if i == 1 else "direct", "ping": 23 + 100 * i})
	return {"status": status, "code": code, "error": error, "error_code": "", "open": true, "guests": g, "max_guests": 3}

func news(h: Dictionary) -> void:
	Online.fake.host = h
	Client.online_host_changed.emit(h)
	await wait(0.2)

func clean() -> void:
	Online.fake = {}
	Net.code = ""
	Net.dedicated = false
	await title()

## The pop-up on top, as whatever it should be.
func top() -> Modal:
	return Ui.modals.back() if Ui.has_popup() else null

# ------------------------------------------------------------------ not set up

## Without a Lilypad server the options are there, grey, and say why. All else works.
func test_online_off() -> void:
	TtProfile.set_setting("server", "")
	Online.fake = {"problem": OFF}
	await title()
	await press("Play Together")
	await wait(0.5)
	check(not _enabled(scene(), "Join with Code") and _enabled(scene(), "Host Game") and _enabled(scene(), "Join a Game"), "only the code is off")
	check(OFF in labels(scene()), "and it says why: " + labels(scene()))
	inside(scene(), "the menu")
	await shoot("online_off_menu")
	await press("Host Game")
	await wait(0.3)
	var h := top() as HostDialog
	check(h._way == "lan" and not h._ok.disabled, "hosting starts with the same network")
	await press("With a code")
	check(h._ok.disabled and h._note.text == OFF and h._set.visible, "a code is not possible, and why")
	inside(h, "the host dialog")
	await shoot("online_off_host")
	await press("Cancel")
	Client.start_local(true)
	Client.create_room("Dino")
	await until(func() -> bool: return not Game.lobby.is_empty(), "a room")
	await to("lobby", {"mode": "host"})
	var b: Button = scene().find_child("HostOnline", true, false)
	check(b != null and b.disabled, "the lobby has it, grey")
	b.grab_focus()
	await wait(0.2)
	check(OFF in _all_text(Ui._tips), "with the reason for whoever stops there: " + _all_text(Ui._tips))
	await shoot("online_off_lobby")
	await clean()
	TtClient.forget_local_save()
	_done = true

# ------------------------------------------------------------------ joining

func test_online_typing() -> void:
	for e in [["7k3m qx9d", "7K3M QX9D"], ["Come and join me: 7k3m-qx9d!", CODE], [" 7K3MQX9D\n", "7K3MQX9D"], ["my game is up, code 7K3M-QX9D", CODE], ["", ""],
			["Come and join me: r-7k3m-qx9d!", "COME AND JOIN ME: R-7K3M-QX9D!"], ["r7k3mqx9d", "R7K3MQX9D"]]:
		check(Online.code_in(e[0]) == e[1], "%s is read as %s" % e + ", not " + Online.code_in(e[0]))
	Online.fake = {"problem": ""}
	await title()
	await press("Play Together")
	await wait(0.4)
	await press("Join with Code")
	await wait(0.3)
	var d := top() as CodeDialog
	check(d != null and d._code.has_focus() and d._go.disabled, "ready to type")
	for ch in "7k3m":
		var k := InputEventKey.new()
		k.unicode = ch.unicode_at(0)
		k.pressed = true
		Input.parse_input_event(k)
		await get_tree().process_frame
	await wait(0.1)
	check(d._code.text == "7K3M" and not d._go.disabled, "typed small, shown large: " + d._code.text)
	DisplayServer.clipboard_set("Come and join me: 7k3m-qx9d")
	await press("Paste")
	check(d._code.text == CODE and d._go.has_focus(), "pasted, and ready to go: " + d._code.text)
	await wait(0.1)
	await shoot("online_code")
	inside(d, "the code dialog")
	await press("Cancel")
	check(not Ui.has_popup(), "closed")
	await clean()
	_done = true

## Every reason is shown as it came, in the dialog, and the code stays for another try.
func test_online_refusals() -> void:
	Online.fake = {"problem": ""}
	await title()
	var d: CodeDialog = Ui.open(CodeDialog.new().with(CODE))
	await wait(0.2)
	for why: String in SENTENCES:
		await press("Join")
		check(d._wait.is_visible_in_tree() and not d._go.is_visible_in_tree() and d._back.has_focus(), "connecting, and a way to cancel")
		await wait(0.05)
		if why == "online_no_such_code":
			inside(d, "connecting")
			await shoot("online_connecting")
		Client.disconnected.emit(why, SENTENCES[why])
		await wait(0.2)
		check(top() == d and d._note.is_visible_in_tree() and d._note.text == SENTENCES[why], "%s: %s" % [why, d._note.text])
		check(Router.current == "title" and toasts() == "", "nothing else says it, too: " + toasts())
		check(not d._go.disabled and d._code.text == CODE and not Net.joining, "ready for another try")
		inside(d, why)
		if why in ["online_no_such_code", "online_not_trusted"]:
			await shoot(why)
	# A host whose Lilypad does not let ours in any more.
	const UPDATE := "Your friend's game is newer than yours. Update your game to join."
	await press("Join")
	Client.disconnected.emit("online_version", UPDATE)
	await wait(0.2)
	check(d._note.text == UPDATE, "what to do: " + d._note.text)
	inside(d, "an update")
	await shoot("online_update")
	await press("Join")
	Client.error.emit("online_bad_code", "That is not a valid code. Codes look like 7K3M-QX9D.")
	await wait(0.2)
	check(d._note.text.begins_with("That is not a valid code") and d._state == "typing" and toasts() == "", "typed wrong")
	await press("Join")
	await key(KEY_ESCAPE)
	check(top() == d and d._state == "typing" and d._entry.is_visible_in_tree(), "Esc cancels the attempt, not the dialog")
	await key(KEY_ESCAPE)	# out of the field
	await key(KEY_ESCAPE)
	check(not Ui.has_popup(), "and then the dialog")
	await clean()
	_done = true

func test_online_joined() -> void:
	Online.fake = {"problem": "", "join": {"status": "connected", "code": CODE, "route": "relayed", "ping": 1234}}
	await title()
	var d: CodeDialog = Ui.open(CodeDialog.new().with(CODE))
	await wait(0.2)
	await Shot.click(self, d._heads.Seal.get_global_rect().get_center())
	check(TtProfile.setting("last_class", "") == "Seal", "somebody chosen")
	await press("Join")
	var l: Dictionary = Shot.fixture("r_lobby").view.duplicate(true)
	l.merge({"mode": "Custom", "modifiers": [TWISTS[0]], "endless": false, "score_pct": 110, "extinction": 0, "code": "FERNY"}, true)
	Game._on_lobby(l)
	await until(at("lobby"), "the lobby")
	await wait(0.5)
	check(not Ui.has_popup() and not Net.joining, "no dialog left")
	var s := scene()
	check(CODE in labels(s) and not "FERNY" in labels(s) and "relayed, 1234 ms" in labels(s), "one code, and how: " + labels(s._head))
	inside(s, "a guest's lobby")
	await shoot("online_guest_lobby")
	await clean()
	_done = true

## A code that leads to a server: its rooms, a room code, or a room of one's own.
func test_online_rooms() -> void:
	Online.fake = {"problem": ""}
	await title()
	var d: CodeDialog = Ui.open(CodeDialog.new().with(CODE, true))
	await wait(0.3)
	check(d._state == "connecting", "it starts by itself")
	var r := {"code": "FERNY", "host": "Sixteen Letters.", "players": 2, "max_players": 4, "act": 2, "floor": 21, "extinction": 3, "started": true, "mode": "Custom"}
	Client.online_rooms.emit([r, r.merged({"code": "KELPY", "started": false, "mode": "Standard"}, true), r.merged({"code": "TUSKY", "players": 4}, true)])
	await wait(0.3)
	check(d._state == "rooms" and d._list.get_child_count() == 3 and d._list.get_child(2).disabled and d._list.get_child(0).has_focus(), "the rooms")
	inside(d, "the rooms")
	await shoot("online_rooms")
	await Shot.click(self, d._list.get_child(0).get_global_rect().get_center())
	await wait(0.2)
	check(errors == ["offline"] or d._state == "asking", "asked for: %s" % [errors])
	if d._state == "asking":
		Client.error.emit("room_full", "That room is full.")
	await wait(0.2)
	check(d._state == "rooms" and top() == d, "refused, so the list again: " + d._note.text)
	Client.rooms.emit([])
	await wait(0.2)
	check(d._list.get_child_count() == 0, "gone")
	await press("Cancel")
	check(d._state == "typing", "back to the code")
	await clean()
	_done = true

# ------------------------------------------------------------------ hosting

func test_online_hosting() -> void:
	Online.fake = {"problem": "", "host": hosting("starting", 0, "")}
	await title()
	var d: OnlineDialog = Ui.open(OnlineDialog.new())
	await wait(0.2)
	check("Going online" in labels(d) and not d._copy.visible and d._stop.visible, "on its way")
	inside(d, "starting")
	await shoot("online_starting")
	await news(hosting("online"))
	check(CODE in labels(d) and d._copy.is_visible_in_tree() and "Join with Code" in labels(d), "the code")
	DisplayServer.clipboard_set("")
	await press("Copy")
	check(DisplayServer.clipboard_get() == CODE and d._copy.text == "Copied", "copied, and says so")
	await wait(1.9)
	check(d._copy.text == "Copy", "for a moment")
	# Two came by code, one is away, and somebody is just coming in.
	Game.lobby = {"players": [["Marla", "Seal", true], ["Sixteen Letters.", "Hyrax", true], ["Wwwwwwwwwwwwwwww", "Mammoth", false]].map(func(p: Array) -> Dictionary: return {"id": 105 if p[1] == "Seal" else 116 if p[1] == "Hyrax" else 120, "name": p[0], "class": p[1], "connected": p[2]})}
	var full := hosting("online", 2)
	full.guests[0].player = 105
	full.guests[1].player = 116
	await news(full)
	check(d._list.get_child_count() == 3 and "Marla" in labels(d) and "relayed, 123 ms" in labels(d), "the friends: " + labels(d))
	Game.lobby.players[1].id = 117
	await wait(0.7)
	check(d._list.get_child_count() == 4 and "Without a seat" in labels(d) and "Away" in labels(d) and "is full" in labels(d), "news of a seat: " + labels(d))
	Game.lobby.players[1].id = 116
	await wait(0.7)
	# Marla's game crashed and is back: the old connection stays in the list for a while.
	var twice := full.duplicate(true)
	twice.guests.append(twice.guests[0].duplicate())
	twice.guests[0].player = 0
	twice.guests[2].id = "g9"
	await news(twice)
	check(d._list.get_child_count() == 3 and not "Without a seat" in labels(d) and "Marla" in labels(d), "nobody twice: " + labels(d))
	await news(full)
	inside(d, "a full house")
	await shoot("online_guests")
	await news(full.merged({"status": "retrying", "error": SENTENCES.online_unreachable}, true))
	inside(d, "a full house, trying again")
	await shoot("online_guests_retrying")
	await news(full)
	var h := full.duplicate(true)
	h.guests[1].merge({"route": "direct", "ping": 7}, true)
	Online.fake.host = h
	await wait(0.8)
	check("direct, 7 ms" in labels(d), "a better way is seen without news")
	await press("Remove")
	await wait(0.2)
	check(top() is RemoveDialog and "Remove Marla?" in labels(top()) and "come back with the code" in labels(top()), "asked first")
	inside(top(), "how to remove")
	await shoot("online_remove")
	await press("Cancel")
	# The door.
	check(d._open.button_pressed and d._open.is_visible_in_tree(), "open")
	h.open = false
	await news(h)
	check(not d._open.button_pressed and "Nobody can join now" in labels(d), "closed")
	inside(d, "closed")
	await shoot("online_closed")
	for why: String in Net.CODE_STAYS:
		h.open = true
		await news(h)
		Client.error.emit(why, "The online server is too old to give out a new code. They can come back with the old one. Close the game to newcomers to keep them out.")
		await wait(0.3)
		check(top() is ConfirmDialog and "They can come back" in _all_text(top()) and toasts() == "", "the code stays: " + toasts())
		await shoot("online_code_stays")
		await press("Leave open")
	Game.lobby = {}
	await news(hosting("retrying", 1, CODE, SENTENCES.online_unreachable))
	check(SENTENCES.online_unreachable in labels(d) and "Trying again..." in labels(d) and "stays good" in labels(d), "trying again")
	inside(d, "retrying")
	await shoot("online_retrying")
	await news(hosting("retrying", 0, "", SENTENCES.online_unreachable))
	check(not d._copy.visible and not "stays good" in labels(d) and d._lan.visible, "there never was a code")
	for why in ["online_not_trusted", "online_too_many", "online_failed"]:
		await news(hosting("failed", 0, "", SENTENCES[why]))
		check(SENTENCES[why] in labels(d) and d._again.is_visible_in_tree() and d._lan.is_visible_in_tree() and "same network" in labels(d), "given up, and what is left: " + why)
		inside(d, why)
	await shoot("online_failed")
	await clean()
	_done = true

## In a lobby there is one code, whatever is going on, and it fits.
func test_online_lobby() -> void:
	Online.fake = {"problem": "", "host": hosting("online", 2)}
	await title()
	var l: Dictionary = Shot.fixture("r_lobby").view.duplicate(true)
	l.merge({"mode": "Custom", "modifiers": [TWISTS[0]], "endless": true, "score_pct": 110, "extinction": 0, "code": "FERNY"}, true)
	Game._on_lobby(l)
	var s := await to("lobby", {"mode": "host"})
	check(CODE in labels(s) and not "FERNY" in labels(s) and not "Room code" in labels(s), "only this code")
	inside(s, "the host's lobby")
	await shoot("online_lobby")
	for h: Dictionary in [hosting("starting", 0, ""), hosting("retrying", 1, CODE, SENTENCES.online_unreachable)]:
		await news(h)
		check(Online.WORDS[h.status] in labels(s) and (CODE in labels(s)) == (h.code != ""), h.status)
		inside(s, h.status)
		await shoot("online_lobby_" + h.status)
	await news(hosting("failed", 0, "", SENTENCES.online_not_trusted))
	check(top() is OnlineDialog and SENTENCES.online_not_trusted in labels(top()), "giving up is said at once")
	await clean()
	_done = true

# ------------------------------------------------------------------ in a run

func test_online_run() -> void:
	Online.fake = {"problem": "", "host": hosting("online", 1)}
	var v := room(["Me", "Other", "Third", "Fourth"], {})
	v.merge({"mode": "Custom", "loop": 2, "endless": true, "twists": TWISTS, "code": "FERNY"}, true)
	await show(v)
	var bar: TopBar = scene()._bar
	check(bar._code.is_visible_in_tree() and bar._code.text == CODE, "the code is at the top")
	inside(bar, "the bar")
	await shoot("online_run")
	scene().room._finish()	# the first press belongs to the page
	DisplayServer.clipboard_set("")
	await Shot.click(self, bar._code.get_global_rect().get_center())
	await wait(0.1)
	check(DisplayServer.clipboard_get() == CODE, "to copy")
	await news(hosting("retrying", 1, CODE, SENTENCES.online_unreachable))
	check(SENTENCES.online_unreachable in toasts(), "trouble is told: " + toasts())
	Online.fake.host = {}
	var party: PartyDialog = Ui.open(PartyDialog.new())
	await wait(0.3)
	check(party._list.get_child_count() == 3 and "Fourth" in labels(party) and "Same network" in labels(party) and not "Me" in labels(party._list).split(" "), "the others: " + labels(party._list))
	inside(party, "the party")
	await shoot("online_party")
	Ui.close_all()
	# As a guest.
	Online.fake = {"problem": "", "join": {"status": "connected", "code": CODE, "route": "direct", "ping": 23}}
	bar.update_view(Game.view)
	check(bar._code.text == CODE and "Direct, 23 Ms" in str(bar._code_help()) or "irect, 23 ms" in str(bar._code_help()), "a guest sees the same: %s" % [bar._code_help()])
	await key(KEY_ESCAPE)
	await wait(0.3)
	check(top() != null and CODE in labels(top()) and "direct, 23 ms" in labels(top()) and not "FERNY" in labels(top()), "in the menu, too")
	inside(top(), "a guest's menu")
	await shoot("online_guest_menu")
	await key(KEY_ESCAPE)
	# On a server the room code counts.
	Net.dedicated = true
	bar.update_view(Game.view)
	check(bar._code.text == "FERNY", "a server has rooms")
	Net.dedicated = false
	# And then the host goes home.
	Online.fake = {"problem": ""}
	Net.code = CODE
	Client.disconnected.emit("online_host_gone", SENTENCES.online_host_gone)
	await until(func() -> bool: return Router.current == "title" and top() is ConfirmDialog, "the end")
	await wait(0.4)
	check(SENTENCES.online_host_gone in _all_text(top()) and not SENTENCES.online_host_gone in toasts(), "said once, in Lilypad's words: " + toasts())
	await shoot("online_ended")
	await press("Try again")
	await wait(0.4)
	check(top() is CodeDialog and top()._state == "connecting" and top()._code.text == CODE, "the same code again")
	await clean()
	# Sent away: that is that.
	Net.code = CODE
	TtProfile.set_setting("seat", {"url": "lilypad:" + CODE, "code": "FERNY", "class": "Dino", "act": 1, "floor": 5})
	Client.server_url_changed.emit("lilypad:NEW1-CODE")
	check(Net.code == "NEW1-CODE" and Net.name_of(Net.seat()) == "NEW1-CODE", "another code to come back with")
	Client.disconnected.emit("online_kicked", SENTENCES.online_kicked)
	await wait(0.4)
	check(SENTENCES.online_kicked in _all_text(top()) and not "Try again" in labels(top()) and Net.seat().is_empty(), "no way back offered")
	await shoot("online_kicked")
	await clean()
	Net.code = CODE
	TtProfile.set_setting("seat", {"url": "lilypad:" + CODE, "code": "FERNY", "class": "Dino", "act": 1, "floor": 5})
	Client.disconnected.emit("online_wrong_party", SENTENCES.online_wrong_party)
	await until(func() -> bool: return top() is ConfirmDialog, "the end")
	await wait(0.3)
	check(SENTENCES.online_wrong_party in _all_text(top()) and "is safe" in _all_text(top()) and not "Try again" in labels(top()) and not Net.seat().is_empty(), "a stranger's code: " + _all_text(top()))
	await shoot("online_wrong_party")
	TtProfile.set_setting("seat", {})
	await clean()
	# Pointless with another version.
	Net.code = CODE
	Client.disconnected.emit("online_version", SENTENCES.online_version)
	await until(func() -> bool: return top() is ConfirmDialog, "the end")
	check(not _enabled(top(), "Try again"), "no use in trying")
	await clean()
	_done = true

func _buttons() -> String:
	return " | ".join(top().find_children("*", "Button", true, false).map(func(b: Button) -> String: return b.text))

func _all_text(root: Node) -> String:
	return labels(root) + " ".join(root.find_children("*", "RichTextLabel", true, false).map(func(r: RichTextLabel) -> String: return r.get_parsed_text()))

## The menu of one's own run opens the dialog, by gamepad only.
func test_online_run_menu() -> void:
	TtClient.forget_local_save()
	await title()
	Client.play_solo("Dino", 0, "REGRESS")
	await until(at("run"), "the run")
	await wait(1.0)
	Online.fake = {"problem": "", "host": hosting("online", 0)}
	scene()._bar.update_view(Game.view)
	check(scene()._bar._code.is_visible_in_tree(), "even alone")
	await pad(JOY_BUTTON_START)
	await wait(0.3)
	check(CODE in labels(top()) and not "Open to Friends" in _buttons(), "code yes, network no")
	inside(top(), "the menu")
	await shoot("online_menu")
	await push(top(), "Friends Online")
	await wait(0.3)
	check(top() is OnlineDialog, "the dialog")
	Online.fake = {"problem": OFF}
	Ui.close_all()
	await wait(0.2)
	scene().show_menu()
	await wait(0.2)
	check(top().find_children("*", "Button", true, false).any(func(b: Button) -> bool: return b.text == "Friends Online" and b.disabled) and "Open to Friends" in _buttons(), "grey without a server")
	await clean()
	TtClient.forget_local_save()
	_done = true

# ------------------------------------------------------------------ the rest

func test_online_by_pad() -> void:
	Online.fake = {"problem": ""}
	await title()
	await push(scene(), "Play Together")
	await push(scene(), "Join with Code")
	var d := top() as CodeDialog
	check(d != null, "the dialog")
	DisplayServer.clipboard_set("7k3m-qx9d")
	await push(d, "Paste")
	check(d._code.text == CODE and d._go.has_focus(), "pasted")
	await walk(d._heads.Hyrax, "Pip")
	await pad(JOY_BUTTON_A)
	check(d._class == "Hyrax", "chosen")
	await push(d, "Join")
	check(d._state == "connecting", "off")
	await pad(JOY_BUTTON_A)
	check(d._state == "typing", "Cancel is where the thumb is")
	await clean()
	_done = true

func test_online_settings() -> void:
	await title()
	var had: Variant = TtProfile.setting("lilypad_server", "")
	Ui.open(SettingsDialog.new())
	await wait(0.2)
	await press("Online")
	await wait(0.2)
	var d := top() as SettingsDialog
	check(d._lily.is_visible_in_tree() and d._lily.secret, "masked")
	d._lily.text = " nonsense here:x "
	d._lily.text_changed.emit(d._lily.text)
	check(TtProfile.setting("lilypad_server", "") == "nonsense here:x" and d._lily_says.text == (TtClient.online_problem() if TtClient.online_problem() != "" else "Brings friends together who play with a code.") and (TtClient.online_problem() != "") == (OS.get_environment("LILYPAD_SERVER") == ""), "kept, and what is wrong with it: " + d._lily_says.text)
	check(d.find_children("*", "CheckBox", true, false).filter(func(b: CheckBox) -> bool: return b.is_visible_in_tree()).is_empty(), "hiding is chosen where it matters")
	inside(d, "the settings")
	await wait(0.1)
	await shoot("online_settings")
	TtProfile.set_setting("lilypad_server", had)
	await clean()
	_done = true

## Nobody sees anybody's address: chosen when hosting, remembered, and said wherever the code is.
func test_online_relay() -> void:
	TtProfile.set_setting("online_host_relay_only", false)
	TtProfile.set_setting("online_join_relay_only", false)
	Online.fake = {"problem": "", "host": hosting("online", 2, CODE).merged({"relay_only": true})}
	await title()
	var h: HostDialog = Ui.open(HostDialog.new())
	await wait(0.2)
	check(h._hide.is_visible_in_tree() and not h._hide.button_pressed and Online.HIDE_HOST in labels(h), "offered, and off")
	inside(h, "hosting with a code")
	for way in ["Same network", "Game server"]:
		await press(way)
		check(not h._hide.is_visible_in_tree() and not Online.HIDE_HOST in labels(h) and h._public.is_visible_in_tree(), "not for: " + way)
		inside(h, way)
	await press("With a code")
	await press(Online.HIDE)
	check(h._hide.button_pressed and h._hide.is_visible_in_tree(), "on")
	await press("Same network")
	await press("With a code")
	check(h._hide.button_pressed, "and still on")
	await press("Cancel")
	check(not Online.will_hide(), "nothing is remembered when it was only looked at")
	# By gamepad, and then for real.
	h = Ui.open(HostDialog.new())
	await wait(0.2)
	await walk(h._hide, "the choice")
	await pad(JOY_BUTTON_A)
	check(h._hide.button_pressed, "chosen by gamepad")
	h._go()
	await wait(0.2)
	if Ui.has_popup():
		await press("Host")
	await wait(0.2)
	check(TtProfile.setting("online_host_relay_only", false) == true and Online.will_hide() and TtProfile.setting("online_join_relay_only", false) == false, "remembered for hosting only")
	h = Ui.open(HostDialog.new())
	await wait(0.2)
	check(h._hide.button_pressed, "the next time it is on")
	await press("Cancel")
	TtProfile.set_setting("online_host_relay_only", false)
	# The code, wherever it is shown.
	var l: Dictionary = Shot.fixture("r_lobby").view.duplicate(true)
	l.merge({"mode": "Custom", "modifiers": [TWISTS[0]], "endless": true, "score_pct": 110, "extinction": 0, "code": "FERNY"}, true)
	Game._on_lobby(l)
	var s := await to("lobby", {"mode": "host"})
	check(CODE in labels(s) and "IP hidden" in labels(s._head), "in the lobby: " + labels(s._head))
	inside(s, "the lobby")
	await shoot("online_relay_lobby")
	DisplayServer.clipboard_set("")
	await press("Copy")
	check(DisplayServer.clipboard_get() == CODE, "copied: " + DisplayServer.clipboard_get())
	await news(hosting("retrying", 2, CODE, SENTENCES.online_unreachable).merged({"relay_only": true}))
	inside(s, "the lobby, trying again")
	await shoot("online_relay_retrying")
	var seated := hosting("online", 1, CODE).merged({"relay_only": true})
	seated.guests[0].merge({"player": int(l.players[1].id), "route": "relayed"}, true)
	await news(seated)
	Game.lobby = l.merged({"players": l.players.slice(0, 2)}, true)
	var d: OnlineDialog = Ui.open(OnlineDialog.new())
	await wait(0.2)
	check(d._hide.button_pressed and d._hide.is_visible_in_tree() and CODE in labels(d) and Online.HIDE_HOST in labels(d), "in its window: " + labels(d))
	inside(d, "its window")
	await shoot("online_relay_window")
	await Shot.click(self, d._hide.get_global_rect().get_center())
	await wait(0.2)
	check(top() is ConfirmDialog and "cut off" in _all_text(top()), "asked first, as it cuts off the friends")
	await press("Leave it")
	check(d._hide.button_pressed and top() == d, "left as it was")
	Ui.close_all()
	# A guest.
	Online.fake = {"problem": "", "join": {"status": "connected", "code": CODE, "route": "relayed", "ping": 1234, "relay_only": true}}
	s = await to("lobby", {"mode": "join"})
	check(CODE in labels(s) and "IP hidden, 1234 ms" in labels(s), "a guest knows: " + labels(s._head))
	inside(s, "a guest's lobby")
	await shoot("online_relay_guest")
	var v := room(["Me", "Other", "Third", "Fourth"], {})
	v.merge({"mode": "Custom", "loop": 2, "endless": true, "twists": TWISTS, "code": "FERNY"}, true)
	await show(v)
	var bar: TopBar = scene()._bar
	check(bar._code.text == CODE, "the code is at the top")
	inside(bar, "the bar")
	await shoot("online_relay_run")
	await key(KEY_ESCAPE)
	await wait(0.3)
	check(CODE in labels(top()) and "IP hidden" in labels(top()), "and in the menu: " + labels(top()))
	inside(top(), "the menu")
	# And coming back.
	TtProfile.set_setting("seat", {"url": "lilypad:" + CODE, "code": "FERNY", "class": "Dino", "act": 1, "floor": 5})
	await clean()
	check(Net.name_of(Net.seat()) == CODE and _enabled(scene(), "Rejoin " + CODE), "by the code")
	inside(scene(), "the title")
	await shoot("online_relay_title")
	TtProfile.set_setting("seat", {})
	await clean()
	TtClient.forget_local_save()
	_done = true

## The Lilypad server is too old to hide anybody. That is said, there is no code, and the box is the way out.
func test_online_cannot_hide() -> void:
	TtProfile.set_setting("online_host_relay_only", true)
	var no := hosting("retrying", 0, "", SENTENCES.online_server_cannot_hide).merged({"relay_only": true, "error_code": "online_server_cannot_hide"}, true)
	Online.fake = {"problem": "", "host": hosting("starting", 0, "").merged({"relay_only": true})}
	var l: Dictionary = Shot.fixture("r_lobby").view.duplicate(true)
	l.merge({"mode": "Custom", "modifiers": [TWISTS[0]], "extinction": 0, "code": "FERNY"}, true)
	Game._on_lobby(l)
	var s := await to("lobby", {"mode": "host"})
	await news(no)
	var d := top() as OnlineDialog
	check(d != null and SENTENCES.online_server_cannot_hide in labels(d) and "Server needs an update" in labels(d) and "untick the box" in labels(d), "it opens by itself: " + labels(top() if top() != null else s))
	check(d._hide.button_pressed and not d._hide.disabled and not d._copy.visible, "still hidden, and no code")
	inside(d, "its window")
	await shoot("hide_server_window")
	await press("Done")
	check("Server needs an update" in labels(s._head) and not "IP hidden" in labels(s._head), "in the lobby: " + labels(s._head))
	inside(s, "the lobby")
	await shoot("hide_server_lobby")
	await news(no.merged({"open": false}, true))
	check(not Ui.has_popup() and Online.will_hide(), "once is enough, and nothing has changed")
	await press("Friends")
	await wait(0.2)
	await press(Online.HIDE)
	check(top() is OnlineDialog and not Online.will_hide(), "no question, as nobody is here")
	await clean()
	TtClient.forget_local_save()
	_done = true

## A guest hides their own address, whatever they chose for hosting, and a game is joined again as it was joined before.
func test_online_hide_join() -> void:
	const KEY := "online_join_relay_only"
	for k in [KEY, "online_host_relay_only"]:
		TtProfile.set_setting(k, false)
	TtProfile.set_setting("seat", {})
	Online.fake = {"problem": ""}
	await title()
	var d: CodeDialog = Ui.open(CodeDialog.new())
	await wait(0.2)
	check(d._hide.is_visible_in_tree() and not d._hide.button_pressed and not d._hide.disabled and Online.HIDE_JOIN in labels(d), "offered, and off")
	inside(d, "joining")
	await shoot("hide_join_off")
	await walk(d._hide, "the choice")
	await pad(JOY_BUTTON_A)
	check(d._hide.button_pressed, "chosen by gamepad")
	inside(d, "joining, hidden")
	await shoot("hide_join_on")
	await press("Cancel")
	check(not TtProfile.setting(KEY, false), "nothing is remembered when it was only looked at")
	# A host that hides everybody decides for us. That is known on the way there.
	d = Ui.open(CodeDialog.new().with(CODE))
	await wait(0.2)
	await press("Join")
	check(d._state == "connecting" and d._hide.disabled and not d._hide.button_pressed and Online.HIDE_JOIN in labels(d), "not known yet")
	Online.fake.join = {"status": "connecting", "code": CODE, "route": "", "ping": 0, "relay_only": true, "hide": false}
	await wait(0.2)
	check(d._hide.button_pressed and d._hide.disabled and Online.HIDE_ALL in labels(d) and not Online.HIDE_JOIN in labels(d), "locked: " + labels(d))
	inside(d, "a host that hides everyone")
	await shoot("hide_join_locked")
	check(Net.hide == 0 and not TtProfile.setting(KEY, false), "no choice of ours")
	Online.fake.erase("join")
	d.cancel()
	check(not d._hide.disabled and not d._hide.button_pressed, "free again")
	await press(Online.HIDE)
	await press("Join")
	check(d._state == "connecting" and d._hide.disabled and Net.hide == 1 and TtProfile.setting(KEY, false) and not Online.will_hide(), "remembered, for joining only")
	d.cancel()
	Ui.close_all()
	# A game that was joined otherwise is tried again as it was, and the next one is not.
	d = Ui.open(CodeDialog.new().with(CODE, false, 0))
	await wait(0.2)
	check(not d._hide.button_pressed, "as that game was joined")
	await press("Join")
	check(Net.hide == 0 and TtProfile.setting(KEY, false), "the choice for others stays")
	d.cancel()
	Ui.close_all()
	Net.code = CODE
	Net.hide = 0
	Client.disconnected.emit("online_unreachable", SENTENCES.online_unreachable)
	await wait(0.4)
	await press("Try again")
	await wait(0.2)
	check(top() is CodeDialog and not top()._hiding and Net.hide == 0, "Try again")
	(top() as CodeDialog).cancel()
	Ui.close_all()
	check(Net._hide_of({"hide": false}) == 0 and Net._hide_of({"hide": true}) == 1 and Net._hide_of({}) == -1, "an old seat does not say")
	# In the game, only our own line says so.
	Online.fake = {"problem": "", "join": {"status": "connected", "code": CODE, "route": "relayed", "ping": 1234, "relay_only": false, "hide": true}}
	Game._on_lobby(Shot.fixture("r_lobby").view.duplicate(true))
	var s := await to("lobby", {"mode": "join"})
	check("IP hidden, 1234 ms" in labels(s) and Online.way_help(Online.guest()) == Online.HIDDEN_ME and not Online.hides_all(), "in the lobby: " + labels(s._head))
	inside(s, "the lobby")
	TtProfile.set_setting(KEY, false)
	await clean()
	_done = true

## The same with a Lilypad server: joined hidden, and so again and again, although the box says otherwise by now.
func test_online_hide_join_real() -> void:
	if OS.get_environment("LILYPAD_SERVER") == "":
		print("  no LILYPAD_SERVER, not tried")
		_done = true
		return
	const KEY := "online_join_relay_only"
	Online.fake = {}
	TtClient.forget_local_save()
	for k in [KEY, "online_host_relay_only"]:
		TtProfile.set_setting(k, false)
	TtProfile.set_setting("seat", {})
	var friend := TtClient.new()
	add_child(friend)
	await title()
	friend.start_local()
	friend.create_room("Seal")
	await until(func() -> bool: return friend.room_code() != "", "a friend's room")
	friend.host_online()
	await until(func() -> bool: return friend.online_host().get("status") == "online", "their code")
	var code: String = friend.online_host().code
	Ui.open(CodeDialog.new().with(code))
	await wait(0.2)
	await press(Online.HIDE)
	await press("Join")
	await until(at("lobby"), "their lobby")
	await wait(1.5)
	var hidden := func() -> bool: return Online.guest().hide and Online.guest().route == "relayed" and not Online.hides_all() and friend.online_host().guests[0].route == "relayed"
	check(code.length() == 9 and hidden.call() and "IP hidden, " in labels(scene()), "hidden: %s %s" % [Online.guest(), labels(scene()._head)])
	await shoot("hide_join_lobby")
	check(Net.seat().get("hide") == true and TtProfile.setting(KEY, false), "kept with the seat")
	TtProfile.set_setting(KEY, false)
	await title()
	await wait(0.2)
	await press("Rejoin " + code)
	await until(at("lobby"), "the lobby again")
	await wait(1.5)
	check(hidden.call() and Net.hide == 1 and Net.seat().hide == true, "again: %s" % Online.guest())
	friend.new_online_code()
	await until(func() -> bool: return Net.code != code and Net.code != "", "news of another code")
	check(Net.seat().hide == true and str(Net.seat().url) == "lilypad:" + Net.code and Net.code.length() == 9, "with the new code")
	# An old seat goes by the box.
	await title()
	var old := Net.seat().duplicate()
	old.erase("hide")
	TtProfile.set_setting("seat", old)
	await clean()
	await press("Rejoin " + Net.name_of(old))
	await until(at("lobby"), "the lobby once more")
	check(Online.guest().hide == false and Net.seat().get("hide") == false, "not hidden: %s" % Online.guest())
	# And hosting has its own choice.
	TtProfile.set_setting(KEY, true)
	await title()
	TtProfile.set_setting("seat", {})
	await done_hosting(friend)
	TtClient.forget_local_save()
	Client.start_local()
	await until(func() -> bool: return Client.is_online(), "our own server")
	Client.create_room("Dino")
	await until(func() -> bool: return Client.room_code() != "", "a room")
	Client.host_online()
	await until(func() -> bool: return Online.host().get("status") == "online", "our code")
	check(Online.code().length() == 9 and not Online.hides_all(), "without the mark: " + Online.code())
	TtProfile.set_setting(KEY, false)
	await clean()
	TtClient.forget_local_save()
	_done = true

## Hiding everybody with a Lilypad server, both ways round.
func test_online_relay_real() -> void:
	if OS.get_environment("LILYPAD_SERVER") == "":
		print("  no LILYPAD_SERVER, not tried")
		_done = true
		return
	Online.fake = {}
	TtClient.forget_local_save()
	for k in ["online_host_relay_only", "online_join_relay_only"]:
		TtProfile.set_setting(k, false)
	TtProfile.set_setting("seat", {})
	var friend := TtClient.new()
	add_child(friend)
	var heard := []
	friend.disconnected.connect(func(c: String, _m: String) -> void: heard.append(c))
	await title()
	await press("Play Together")
	await wait(0.4)
	await press("Host Game")
	await wait(0.4)
	await shoot("relay_host_off")
	await press(Online.HIDE)
	await wait(0.2)
	await shoot("relay_host_on")
	await press("Same network")
	await wait(0.2)
	await shoot("relay_host_network")
	await press("With a code")
	await press("Open the room")
	await until(at("lobby"), "the lobby")
	await until(func() -> bool: return Online.host().get("status") == "online", "a code")
	var code := Online.code()
	check(code.length() == 9 and Online.hides_all() and not Client.is_lan() and Client.lan_info().is_empty(), "a code, and nothing on the network: " + code)
	friend.join_online(code.to_lower().replace("-", ""), "Seal", "Marlowe")
	await until(func() -> bool: return Game.lobby.get("players", []).size() == 2 and Online.host().guests.size() == 1, "the friend")
	await wait(1.5)
	check(friend.online_join().relay_only and not friend.online_join().hide and friend.online_join().route == "relayed" and Online.host().guests[0].route == "relayed", "by the relay: %s" % friend.online_join())
	check(code in labels(scene()) and "IP hidden" in labels(scene()._head), "in the lobby: " + labels(scene()._head))
	await shoot("relay_lobby")
	await press("Friends")
	await wait(0.6)
	await shoot("relay_friends")
	# Changed on the way: a new start, and the friend needs the new code.
	heard.clear()
	await Shot.click(self, (top() as OnlineDialog)._hide.get_global_rect().get_center())
	await wait(0.2)
	await shoot("relay_change")
	await press("Change it")
	await until(func() -> bool: return Online.host().get("status") == "online" and Online.code() != code and heard.size() == 1, "another code")
	check(Online.code().length() == 9 and not Online.hides_all() and not Online.will_hide() and heard == ["online_host_gone"], "an ordinary one: " + Online.code())
	await wait(0.2)
	check(not (top() as OnlineDialog)._hide.button_pressed and Online.code() in labels(top()), "on screen, too: " + labels(top()))
	await press(Online.HIDE)
	await until(func() -> bool: return Online.host().get("status") == "online" and Online.hides_all(), "and back, without a question")
	check(Online.code().length() == 9 and Online.will_hide(), "remembered")
	await title()
	TtClient.forget_local_save()
	# The friend hosts, and the choice is the same for this copy of the game.
	friend.start_local()
	friend.create_room("Seal")
	await until(func() -> bool: return friend.room_code() != "", "a friend's room")
	friend.host_online()
	await until(func() -> bool: return friend.online_host().get("status") == "online", "their code")
	code = friend.online_host().code
	Ui.open(CodeDialog.new())
	await wait(0.2)
	for ch in code.to_lower():
		var k := InputEventKey.new()
		k.unicode = ch.unicode_at(0)
		k.pressed = true
		Input.parse_input_event(k)
		await get_tree().process_frame
		await get_tree().process_frame
		check(Client.state() == "offline" and top()._state == "typing", "nothing happens before Join")
	await wait(0.1)
	check(top()._code.text == code, "typed: " + top()._code.text)
	check(not top()._hide.button_pressed and not top()._hide.disabled, "ours to choose, for all we know")
	await press("Join")
	await until(func() -> bool: return Online.hides_all(), "word from the server")
	await get_tree().process_frame
	await get_tree().process_frame
	check(top() is CodeDialog and top()._hide.button_pressed and top()._hide.disabled and Online.HIDE_ALL in labels(top()), "no choice there")
	await shoot("relay_join")
	await until(at("lobby"), "their lobby")
	await wait(1.0)
	check(not TtProfile.setting("online_join_relay_only", false) and Net.hide == 0 and Net.seat().get("hide") == false, "nor one to remember")
	check(Online.hides_all() and Online.guest().route == "relayed" and code in labels(scene()) and Net.seat().get("url") == "lilypad:" + code, "in there: " + labels(scene()._head))
	await shoot("relay_guest")
	await title()
	await wait(0.2)
	await press("Rejoin " + code)
	await until(at("lobby"), "the lobby again")
	check(Online.hides_all() and Online.code() == code, "and back the same way")
	friend.new_online_code()
	await until(func() -> bool: return Net.code != code and Net.code != "", "news of another code")
	check(Net.code.length() == 9 and str(Net.seat().url) == "lilypad:" + Net.code and Online.hides_all(), "hidden as well: " + Net.code)
	await title()
	TtProfile.set_setting("seat", {})
	await done_hosting(friend)
	# A climb on another day.
	Client.play_solo("Dino", 0, "REGRESS")
	await until(at("run"), "the run")
	await wait(1.0)
	await title()
	Client.start_local()
	await until(at("run"), "the saved run")
	await wait(1.0)
	await key(KEY_ESCAPE)
	await press("Friends Online")
	await until(func() -> bool: return Online.host().get("status") == "online", "a code in a run")
	await wait(0.3)
	check(Online.hides_all() and scene()._bar._code.text == Online.code(), "still hidden")
	await shoot("relay_run")
	TtProfile.set_setting("online_host_relay_only", false)
	await clean()
	TtClient.forget_local_save()
	_done = true

## The real thing, if there is a Lilypad server to try it with (LILYPAD_SERVER). The friend is a second client in here.
func test_online_real() -> void:
	if OS.get_environment("LILYPAD_SERVER") == "":
		print("  no LILYPAD_SERVER, not tried")
		_done = true
		return
	Online.fake = {}
	TtClient.forget_local_save()
	TtProfile.set_setting("seat", {})
	var friend := TtClient.new()
	add_child(friend)
	# We host, and keep our address to ourselves.
	TtProfile.set_setting("online_host_relay_only", true)
	await title()
	await press("Play Together")
	await wait(0.4)
	await press("Host Game")
	await wait(0.3)
	check((top() as HostDialog)._way == "code", "a code comes first")
	await press("Open the room")
	await until(at("lobby"), "the lobby")
	await until(func() -> bool: return Online.host().get("status") == "online", "a code")
	await wait(0.3)
	var code := Online.code()
	check(code.length() == 9 and Online.hides_all() and code in labels(scene()) and not Client.room_code() in labels(scene()), "and only this code: " + labels(scene()._head))
	await shoot("online_real_alone")
	friend.join_online(code, "Seal", "Marlowe")
	await until(func() -> bool: return Game.lobby.get("players", []).size() == 2 and Online.host().guests.size() == 1, "the friend")
	await wait(0.4)
	await shoot("online_real_lobby")
	var x: Button = scene().find_child("Remove1", true, false)
	check(x != null and scene().find_child("Remove0", true, false) == null, "a friend can be sent away, I cannot")
	await Shot.click(self, x.get_global_rect().get_center())
	await wait(0.2)
	var heard := []
	friend.disconnected.connect(func(c: String, m: String) -> void: heard.append([c, m]))
	await press("Remove")
	await until(func() -> bool: return Game.lobby.players.size() == 1 and not heard.is_empty(), "them to be gone")
	print("  heard: ", heard)
	check(heard[0][0] == "online_kicked", "they are told: %s" % [heard])
	friend.join_online(code, "Seal", "Marlowe")
	await until(func() -> bool: return Game.lobby.players.size() == 2, "them to come back")
	# The header is made anew when the connection has its seat, also in the middle of a click.
	await until(func() -> bool: return Online.host().guests.any(func(g: Dictionary) -> bool: return g.player != 0), "their connection")
	await wait(0.4)
	await press("Friends")
	await wait(1.0)
	check("Marlowe" in labels(top()) and "relayed, " in labels(top()), "by name: " + labels(top()))
	await shoot("online_real_friends")
	TtProfile.set_setting("online_host_relay_only", false)
	await press("Stop hosting")
	await wait(0.3)
	await press("Stop")
	await until(func() -> bool: return friend.state() == "offline", "the friend to be cut off")
	await wait(0.4)
	check(not Online.is_hosting() and Router.current == "lobby" and Client.is_online(), "the lobby stays")
	# Offered again, from the lobby.
	var b: Button = scene().find_child("HostOnline", true, false)
	check(b != null and not b.disabled, "online again")
	await Shot.click(self, b.get_global_rect().get_center())
	await until(func() -> bool: return Online.host().get("status") == "online", "another code")
	check(Online.code() != code, "a new one")
	await wait(0.2)
	await press("Stop hosting")
	await wait(0.3)
	# In a run, out to the network when hosting is over.
	await title()
	TtClient.forget_local_save()
	# The friend hosts.
	friend.start_local()
	friend.create_room("Seal")
	await until(func() -> bool: return friend.room_code() != "", "a friend's room")
	friend.host_online()
	await until(func() -> bool: return friend.online_host().get("status") == "online", "their code")
	await press("Play Together")
	await wait(0.4)
	await press("Join with Code")
	await wait(0.3)
	var d := top() as CodeDialog
	d._code.text = "7K3M-QX9"
	d._refresh()
	await press("Join")
	await until(func() -> bool: return d._state == "typing", "an answer")
	await wait(0.1)
	check(d._note.text.begins_with("That is not a valid code"), "typed wrong: " + d._note.text)
	d._code.text = "7K3M-QX9D"
	await press("Join")
	await until(func() -> bool: return d._state == "typing", "an answer")
	await wait(0.1)
	check(d._note.text == SENTENCES.online_no_such_code, "nobody there: " + d._note.text)
	await shoot("online_real_wrong")
	code = friend.online_host().code
	d._code.text = code.to_lower().replace("-", " ")
	await press("Join")
	await until(at("lobby"), "the friend's lobby")
	await wait(1.5)
	check(code in labels(scene()) and not friend.room_code() in labels(scene()) and " ms" in labels(scene()), "in there: " + labels(scene()._head))
	check(Net.seat().get("url") == "lilypad:" + code and Net.name_of(Net.seat()) == code, "the seat goes by the code")
	await shoot("online_real_guest")
	# Out and back in.
	await title()
	await press("Rejoin " + code)
	await until(at("lobby"), "the lobby again")
	await wait(0.5)
	friend.stop_hosting_online()
	await until(func() -> bool: return Router.current == "title" and top() is ConfirmDialog, "the end")
	await wait(0.4)
	check(SENTENCES.online_host_gone in _all_text(top()) and not "127.0.0.1" in _all_text(top()) + toasts(), "why: " + _all_text(top()) + toasts())
	await press("Try again")
	await until(func() -> bool: return top() is CodeDialog and top()._state == "typing" and top()._note.text == SENTENCES.online_no_such_code, "the same code, which is gone")
	await wait(0.2)
	# Sent away, as told by the game itself; the old code is no good then.
	friend.host_online()
	await until(func() -> bool: return friend.online_host().get("status") == "online", "another code of theirs")
	d = top() as CodeDialog
	d._code.text = friend.online_host().code
	d._refresh()
	await press("Join")
	await until(at("lobby"), "the lobby")
	await until(func() -> bool: return friend.online_host().guests.size() == 1 and int(friend.online_host().guests[0].player) > 0, "me at their place")
	code = friend.online_host().code
	friend.new_online_code()
	await until(func() -> bool: return Net.code != code and Net.code != "", "news of another code")
	await wait(0.6)
	check(Net.code in labels(scene()) and not code in labels(scene()) and Net.name_of(Net.seat()) == Net.code, "the new one is on screen: " + labels(scene()._head))
	friend.remove_online_guest(friend.online_host().guests[0].id, true)
	await until(func() -> bool: return at("title").call() and top() is ConfirmDialog, "the title")
	await wait(0.4)
	print("  sent away: ", toasts(), " / ", _all_text(top()))
	check(SENTENCES.online_kicked in _all_text(top()) and not "Try again" in labels(top()) and Net.seat().is_empty() and not "taken you out" in toasts(), "said once, no way back")
	await shoot("online_real_kicked")
	Ui.close_all()
	# A closed door.
	await until(func() -> bool: return friend.online_host().get("status") == "online", "their newest code")
	friend.set_online_open(false)
	await wait(0.5)
	Ui.open(CodeDialog.new().with(friend.online_host().code, true))
	await until(func() -> bool: return top()._state == "typing" and top()._note.text != CodeDialog.HELP, "an answer")
	await wait(0.1)
	print("  closed: ", top()._note.text)
	check(top()._note.text == SENTENCES.online_not_open, "closed: " + top()._note.text)
	friend.stop_hosting_online()
	await wait(0.2)
	# The seat goes while we are away; the code is still good.
	friend.host_online()
	await until(func() -> bool: return friend.online_host().get("status") == "online", "a code")
	Ui.open(CodeDialog.new().with(friend.online_host().code, true))
	await until(at("lobby"), "the lobby")
	await until(func() -> bool: return friend.lobby().get("players", []).size() == 2, "a seat")
	await wait(0.5)
	var me := Client.player_id()
	await title()
	await until(func() -> bool: return friend.lobby().players.any(func(p: Dictionary) -> bool: return int(p.id) == me and not p.connected), "me being away")
	friend.remove_player(me)
	await until(func() -> bool: return friend.lobby().players.size() == 1, "no seat")
	await press("Rejoin " + str(friend.online_host().code))
	await until(func() -> bool: return top() is ConfirmDialog, "an answer")
	await wait(0.3)
	check("still open" in _all_text(top()) and not "closed" in toasts(), "the truth: " + _all_text(top()))
	await shoot("online_real_no_seat")
	await press("Join")
	await wait(0.3)
	check(top() is CodeDialog and top()._code.text == friend.online_host().code, "with the same code")
	await press("Join")
	await until(at("lobby"), "the lobby, as somebody new")
	await title()
	friend.stop_hosting_online()
	await wait(0.3)
	Ui.open(CodeDialog.new())
	await wait(0.2)
	# The host leaves for good.
	friend.host_online()
	await until(func() -> bool: return friend.online_host().get("status") == "online", "a third code")
	d = top() as CodeDialog
	d._code.text = friend.online_host().code
	d._refresh()
	await press("Join")
	await until(at("lobby"), "the lobby")
	await wait(0.5)
	friend.disconnect_from_server()
	await until(func() -> bool: return at("title").call() and (Ui.has_popup() or toasts() != ""), "word of it")
	await wait(0.5)
	print("  the host left: ", toasts(), " / ", _all_text(top()) if top() else "-")
	check(not "restarting" in toasts() and SENTENCES.online_host_gone in _all_text(top()) and Client.state() == "offline", "and nothing else")
	await shoot("online_real_left")
	# Hosting in a run, then the network instead.
	Ui.close_all()
	await done_hosting(friend)
	Client.play_solo("Dino", 0, "REGRESS")
	await until(at("run"), "the run")
	await wait(1.0)
	await key(KEY_ESCAPE)
	await press("Friends Online")
	await until(func() -> bool: return Online.host().get("status") == "online", "a code in a run")
	await wait(0.3)
	check(scene()._bar._code.text == Online.code() and scene()._bar._code.is_visible_in_tree(), "at the top")
	(top() as OnlineDialog)._to_lan()
	await until(func() -> bool: return Client.is_lan() and Client.is_online(), "the network")
	await wait(1.0)
	check(Router.current == "run" and not Online.is_hosting() and scene()._bar._code.text == str(Game.view.code), "on the network, by room code: " + toasts())
	await clean()
	TtClient.forget_local_save()
	_done = true

## With `--down`: LILYPAD_SERVER is set, but nobody answers there.
func test_online_down() -> void:
	if not opt.has("down"):
		_done = true
		return
	await title()
	Client.play_solo("Dino", 0, "REGRESS")
	await until(at("run"), "the run")
	await wait(1.0)
	await key(KEY_ESCAPE)
	await press("Friends Online")
	var t := Time.get_ticks_msec()
	await until(func() -> bool: return Online.host().get("error", "") != "", "a reason")
	await wait(0.2)
	print("  hosting, after %d ms: %s" % [Time.get_ticks_msec() - t, Online.host()])
	check(str(Online.host().error) in labels(top()), "on screen")
	await shoot("online_down_host")
	await press("Stop hosting")
	await clean()
	TtClient.forget_local_save()
	Ui.open(CodeDialog.new().with(CODE, true))
	await wait(0.1)
	t = Time.get_ticks_msec()
	while (top() as CodeDialog)._state != "typing" and Time.get_ticks_msec() - t < 40000:
		await wait(0.1)
	await wait(0.2)
	print("  joining, after %d ms: %s" % [Time.get_ticks_msec() - t, (top() as CodeDialog)._note.text])
	await shoot("online_down_join")
	await clean()
	_done = true

## With `--old`: LILYPAD_SERVER is a 0.1.0, which cannot change a code, and hides nobody.
func test_online_old_server() -> void:
	if not opt.has("old"):
		_done = true
		return
	Online.fake = {}
	TtClient.forget_local_save()
	var friend := TtClient.new()
	add_child(friend)
	await title()
	Client.play_solo("Dino", 0, "REGRESS")
	await until(at("run"), "the run")
	await wait(1.0)
	await key(KEY_ESCAPE)
	TtProfile.set_setting("online_host_relay_only", true)
	await press("Friends Online")
	await until(func() -> bool: return Online.cannot_hide(Online.host()), "a refusal")
	await wait(4.0)
	check(Online.code() == "" and Online.hides_all() and SENTENCES.online_server_cannot_hide in labels(top()), "no code: " + labels(top()))
	await shoot("online_old_server_hide")
	await press(Online.HIDE)
	check(not Online.will_hide(), "without hiding, as we said so")
	await until(func() -> bool: return Online.host().get("status") == "online", "a code")
	var code := Online.code()
	friend.join_online(code, "Seal", "Marlowe")
	await until(func() -> bool: return Game.view.players.size() == 2 and Online.host().guests.size() == 1 and int(Online.host().guests[0].player) > 0, "the friend")
	await wait(0.7)
	await press("Remove")
	await wait(0.3)
	await press("Keep out")
	await until(func() -> bool: return top() is ConfirmDialog, "word that the code stays")
	await wait(0.3)
	print("  old server: ", _all_text(top()), " / ", toasts())
	check(friend.state() == "offline" and Online.code() == code, "gone, same code")
	await shoot("online_old_server")
	await press("Close to new guests")
	await until(func() -> bool: return not Online.host().open, "the door")
	await wait(0.2)
	check("Nobody can join now" in labels(top()) and not (top() as OnlineDialog)._open.button_pressed, "closed: " + labels(top()))
	var heard := []
	friend.disconnected.connect(func(c: String, _m: String) -> void: heard.append(c))
	friend.join_online(code, "Seal", "Marlowe")
	await until(func() -> bool: return not heard.is_empty(), "an answer")
	check(heard == ["online_not_open"], "kept out: %s" % [heard])
	friend.queue_free()
	Client.stop_hosting_online()
	await clean()
	TtClient.forget_local_save()
	_done = true

# ------------------------------------------------------------------ what a review found

## A lobby of our own on this computer, for real, with made-up news about being online.
func own_room(lan := false) -> Node:
	TtClient.forget_local_save()
	await title()
	Client.start_local(lan)
	Client.create_room("Dino")
	await until(func() -> bool: return not Game.lobby.is_empty(), "a room")
	Router.go("lobby", {"mode": "host", "lan": lan, "online": not lan}, true)
	await until(at("lobby"), "the lobby")
	await wait(0.3)
	return scene()

## While we are on the way back to a seat nothing else can be started, and the answer to something else is not ours.
func test_online_rejoin_waits() -> void:
	Online.fake = {"problem": ""}
	var seat := {"url": "ws://127.0.0.1:9", "code": "FERNY", "class": "Seal", "act": 2, "floor": 21}
	var mute := TCPServer.new()	# takes the call and never says a word
	mute.listen(0, "127.0.0.1")
	seat.url = "ws://127.0.0.1:%d" % mute.get_local_port()
	TtProfile.set_setting("seat", seat)
	await title()
	await press("Rejoin FERNY")
	await wait(0.9)
	check(top() is WaitDialog and "Back to FERNY" in labels(top()) and not Net._bar.visible, "one notice, in the way of the menu")
	inside(top(), "the notice")
	await shoot("online_rejoining")
	await press("Cancel")
	await wait(0.3)
	check(top() == null and Client.state() == "offline" and not Net.seat().is_empty() and _enabled(scene(), "Rejoin FERNY"), "cancelled, the seat stays")
	# However another game gets started, it lives.
	await press("Rejoin FERNY")
	await wait(0.3)
	Client.start_local()
	Client.create_room("Dino")
	await until(func() -> bool: return not Game.lobby.is_empty(), "a room of our own")
	await wait(0.5)
	check(Client.is_online() and Client.is_local() and Net.seat().get("code") == "FERNY" and not "closed" in toasts() and not top() is WaitDialog, "left in peace: " + toasts())
	mute.stop()
	TtProfile.set_setting("seat", {})
	await clean()
	TtClient.forget_local_save()
	_done = true

## A seat on the game server has nothing to do with a game on this computer.
func test_online_host_with_seat() -> void:
	Online.fake = {"problem": "", "host": hosting("online")}
	TtProfile.set_setting("seat", {"url": Net.server(), "code": "FERNY", "class": "Seal", "act": 2, "floor": 21})
	await title()
	Net.visit("lobby", {"mode": "host", "online": true})
	await wait(0.2)
	check(not Ui.has_popup(), "no question")
	await until(func() -> bool: return Router.current == "lobby" and not Game.lobby.is_empty(), "the room")
	check(Client.is_local() and Net.seat().get("code") == "FERNY", "and the seat is kept")
	TtProfile.set_setting("seat", {})
	await clean()
	TtClient.forget_local_save()
	_done = true

## The host is the first to leave after a run. The others go on reading.
func test_online_results_stay() -> void:
	Online.fake = {"problem": "", "join": {"status": "connected", "code": CODE, "route": "direct", "ping": 23}}
	Net.code = CODE
	await show(Shot.fixture("r_over").view.duplicate(true))
	await wait(0.5)
	check(Game.at_results(), "the last screen")
	Online.fake.join = {}
	Client.disconnected.emit("online_host_gone", SENTENCES.online_host_gone)
	await wait(1.0)
	check(Router.current == "run" and not Ui.has_popup() and not Game.view.is_empty(), "still there")
	check(SENTENCES.online_host_gone in toasts() and not _enabled(scene(), "Climb Again") and _enabled(scene(), "Back to Title"), "told, and nobody to climb with: " + toasts())
	await shoot("online_results")
	# With the party in the lobby again it is an end like any other.
	Router.current = "lobby"
	check(not Game.at_results(), "only on that screen")
	Router.current = "run"
	await clean()
	_done = true

## The menu of a run never shows a code that is not the one.
func test_online_menu_fresh() -> void:
	TtClient.forget_local_save()
	await title()
	Client.play_solo("Dino", 0, "REGRESS")
	await until(at("run"), "the run")
	await wait(1.0)
	Online.fake = {"problem": "", "host": {}}
	await key(KEY_ESCAPE)
	await wait(0.2)
	await news(hosting("online"))
	check(Ui.modals.size() == 1 and CODE in labels(top()) and not "Open to Friends" in _buttons(), "online in the meantime")
	await press("Friends Online")
	await wait(0.2)
	check(Ui.modals.size() == 1 and top() is OnlineDialog, "nothing old behind the dialog")
	await press("Done")
	await wait(0.2)
	await key(KEY_ESCAPE)
	await wait(0.2)
	await news(hosting("online", 0, "NEW1-CODE"))
	check("NEW1-CODE" in labels(top()) and not CODE in labels(top()), "another code")
	await news({})
	check(not "NEW1-CODE" in labels(top()) and "Open to Friends" in _buttons(), "and none")
	# Given up is not online.
	await news(hosting("failed", 0, "", SENTENCES.online_failed))
	check("Open to Friends" in _buttons(), "the network is left")
	Ui.close_all()
	check(not scene()._bar._code.visible, "no code at the top that leads nowhere")
	await clean()
	TtClient.forget_local_save()
	_done = true

## Without online or network play a room code leads nowhere; with the network it is there whatever became of going online.
func test_online_room_code() -> void:
	Online.fake = {"problem": "", "host": hosting("online")}
	var s := await own_room()
	var code := str(Client.room_code())
	await news({})
	check(not code in labels(s) and not "Room code" in labels(s), "no code after hosting: " + labels(s._head))
	var b: Button = s.find_child("HostOnline", true, false)
	check(b != null and b.is_visible_in_tree(), "but a way back")
	inside(s, "after hosting")
	await shoot("online_lobby_stopped")
	s = await own_room(true)
	code = str(Client.room_code())
	check("Room code" in labels(s) and code in labels(s), "on the network: " + labels(s._head))
	await news(hosting("failed", 0, "", SENTENCES.online_not_trusted))
	check(top() is OnlineDialog, "the reason")
	Ui.close_all()
	await wait(0.2)
	check("Address" in labels(s) and code in labels(s) and not "Not online" in labels(s), "address and code stay: " + labels(s._head))
	await shoot("online_lobby_lan_failed")
	# Whoever is here by the same network needs no code, so a new one keeps nobody out.
	Online.fake.host = hosting("online", 1)
	Online.fake.host.guests[0].player = 105
	check(PartyDialog._has_code({"id": 105, "connected": true}) and PartyDialog._has_code({"guest": "g0"}) and PartyDialog._has_code({"id": 7, "connected": false}) and not PartyDialog._has_code({"id": 8, "connected": true}), "keep out whom")
	await clean()
	TtClient.forget_local_save()
	_done = true

## A server's code with a seat kept there: the room comes back at once, and it is still a server.
func test_online_seat_on_server() -> void:
	Online.fake = {"problem": ""}
	TtProfile.set_setting("seat", {"url": "", "code": "FERNY", "class": "Dino", "act": 0, "floor": 0, "rooms": true})
	await title()
	Net.dedicated = false
	var d: CodeDialog = Ui.open(CodeDialog.new())
	await wait(0.2)
	# What _join does once the call has gone out; there is no address in here.
	check(d._on_server(), "known as a server")
	TtProfile.set_setting("seat", {"url": "", "code": "FERNY", "class": "Dino", "act": 0, "floor": 0, "rooms": false})
	check(not d._on_server(), "a friend is none")
	TtProfile.set_setting("seat", {})
	await clean()
	_done = true

## The end can come while the screen changes. It is told all the same, and no Cancel gets in between.
func test_online_end_in_between() -> void:
	Online.fake = {}
	for how in ["joined", "elsewhere"]:
		await title()
		Net.code = CODE
		if how == "joined":
			Online.fake = {"problem": ""}
			var d: CodeDialog = Ui.open(CodeDialog.new().with(CODE))
			await wait(0.2)
			d._turn("connecting")
			var l: Dictionary = Shot.fixture("r_lobby").view.duplicate(true)
			Game._on_lobby(l)
			check(Router.busy and not Net.joining, "on the way in")
			d.cancel()
			check(d._state == "done", "too late to cancel")
		else:
			Router.go("compendium")
		await get_tree().process_frame
		Client.disconnected.emit("online_host_gone", SENTENCES.online_host_gone)
		await until(func() -> bool: return at("title").call() and Ui.has_popup(), "word of it")
		await wait(0.8)
		check(Router.current == "title" and top() is ConfirmDialog and SENTENCES.online_host_gone in _all_text(top()), "it stays on screen: " + how)
		Ui.close_all()
	await clean()
	_done = true

## Everything in the hosting dialog is in reach without a mouse, and stays so while news come in.
func test_online_dialog_focus() -> void:
	Online.fake = {"problem": "", "host": hosting("failed", 0, "", SENTENCES.online_not_trusted)}
	await title()
	for h: Dictionary in [hosting("failed", 0, "", SENTENCES.online_not_trusted), hosting("starting", 0, ""), hosting("online")]:
		Online.fake.host = h
		var d: OnlineDialog = Ui.open(OnlineDialog.new())
		await wait(0.2)
		await pad(JOY_BUTTON_DPAD_DOWN)
		var f := get_viewport().gui_get_focus_owner()
		check(f == (d._again if h.status == "failed" else d._stop if h.status == "starting" else d._copy), "%s: %s" % [h.status, f])
		Ui.close_all()
		await wait(0.1)
	# A row that has not changed is left alone.
	Game.lobby = {"players": [{"id": 105, "name": "Bo", "class": "Seal", "connected": true}]}
	var two := hosting("online", 1)
	two.guests[0].player = 105
	Online.fake.host = two
	var o: OnlineDialog = Ui.open(OnlineDialog.new())
	await wait(0.2)
	var b := button(o._list, "Remove")
	b.grab_focus()
	two = two.duplicate(true)
	two.open = false
	await news(two)
	check(is_instance_valid(b) and b.has_focus(), "the focus stays")
	Ui.close_all()
	Game.lobby = {}
	# The button that opens a dialog cannot be pressed again behind it, and has the focus back afterwards.
	Online.fake.host = hosting("online")
	var m := Modal.new()
	var opens := Online.host_button("Friends Online")
	m.body.add_child(opens)
	Ui.open(m)
	await wait(0.2)
	opens.grab_focus()
	await pad(JOY_BUTTON_A)
	await wait(0.2)
	check(top() is OnlineDialog and Ui.modals.size() == 2 and not opens.has_focus(), "opened")
	await pad(JOY_BUTTON_A)
	await wait(0.2)
	check(Ui.modals.size() == 2, "once")
	await pad(JOY_BUTTON_B)
	await wait(0.2)
	check(Ui.modals.size() == 1 and opens.has_focus(), "and back")
	await clean()
	_done = true

## With `--server-code=CODE --server=ADDRESS`: a real server that also goes by a code.
func test_online_server() -> void:
	if not opt.has("server-code"):
		_done = true
		return
	Online.fake = {}
	TtProfile.set_setting("seat", {})
	var friend := TtClient.new()
	add_child(friend)
	friend.connect_to(opt.server)
	friend.create_room_with("Seal", {"mode": "Standard", "public": true})
	await until(func() -> bool: return friend.room_code() != "", "a public room")
	await title()
	Ui.open(CodeDialog.new().with(str(opt["server-code"]), true))
	await until(func() -> bool: return top()._state == "rooms", "the rooms")
	await wait(0.5)
	print("  rooms: ", labels(top()._list), " / ", top()._note.text)
	check(top()._list.get_child_count() == 1 and Net.dedicated, "one room")
	inside(top(), "the rooms")
	await shoot("online_server_rooms")
	await Shot.click(self, top()._list.get_child(0).get_global_rect().get_center())
	await until(at("lobby"), "their lobby")
	await wait(1.2)
	check(friend.room_code() in labels(scene()) and not str(opt["server-code"]) in labels(scene()), "by room code: " + labels(scene()._head))
	await shoot("online_server_lobby")
	# Away with the seat kept, and back through the same code: straight in, and still a server.
	await title()
	check(Net.seat().get("rooms", false), "remembered as a server")
	Ui.open(CodeDialog.new().with(str(opt["server-code"]), true))
	await until(at("lobby"), "the lobby again")
	await wait(0.6)
	check(Net.dedicated and friend.room_code() in labels(scene()) and not str(opt["server-code"]) in labels(scene()), "still by room code: " + labels(scene()._head))
	await Net.leave()
	await until(at("title"), "the title")
	# A room of our own there.
	Ui.open(CodeDialog.new().with(str(opt["server-code"]), true))
	await until(func() -> bool: return top()._state == "rooms", "the rooms")
	await press("Open a room")
	await until(at("lobby"), "a room of our own")
	await wait(0.5)
	check(str(Client.room_code()) in labels(scene()) and _enabled(scene(), "Public"), "ours to show: " + labels(scene()._head))
	await shoot("online_server_own")
	await Net.leave()
	friend.queue_free()
	await clean()
	_done = true

func test_online_seat() -> void:
	TtProfile.set_setting("seat", {"url": "lilypad:" + CODE, "code": "FERNY", "class": "Seal", "act": 2, "floor": 21})
	await title()
	check("Rejoin " + CODE in " ".join(scene().find_children("*", "Button", true, false).map(func(b: Button) -> String: return b.text)), "named after the code")
	inside(scene(), "the title")
	await shoot("online_seat")
	Net.code = CODE
	Client.disconnected.emit("online_no_such_code", SENTENCES.online_no_such_code)
	await wait(0.6)
	check(Net.seat().is_empty(), "a dead code keeps no seat")
	await clean()
	_done = true
