extends Node
## Replays recorded or fabricated events over a fixture and saves a frame every so often.
##   godot --path godot res://tests/fx_shots.tscn -- --fixture=coop --events=enemy --out=/tmp/fx [--every=0.15] [--count=12]

const Shot := preload("res://tests/shot.gd")

const EVENTS := {
	"enemy": [
		{"e": "turn_started", "side": "enemies", "turn": 2},
		{"e": "enemy_move", "unit": 10, "name": "Trundle", "intent": "Attack"},
		{"e": "damage", "from": 10, "to": 1, "amount": 4, "blocked": 9, "attack": true}, {"e": "block_broken", "unit": 1},
		{"e": "damage", "from": 10, "to": 2, "amount": 18, "blocked": 0, "attack": true},
		{"e": "damage", "from": 10, "to": 3, "amount": 0, "blocked": 4, "attack": true},
		{"e": "status_changed", "unit": 1, "status": "weary", "delta": 2, "now": 2},
		{"e": "enemy_move", "unit": 11, "name": "Hide in Ferns", "intent": "Buff"},
		{"e": "status_changed", "unit": 11, "status": "might", "delta": 2, "now": 2},
		{"e": "healed", "unit": 11, "amount": 8},
	],
	"party": [
		{"e": "card_played", "player": 2, "unit": 2, "target": 10, "card": {"uid": 900, "id": "wet_mackerel", "name": "Wet Mackerel", "pool": "Seal", "kind": "Attack", "rarity": "Common", "upgrades": 0, "cost": 1, "base_cost": 1, "text": "", "keywords": [], "targeting": "Enemy", "playable": true, "glow": false, "tags": []}},
		{"e": "damage", "from": 2, "to": 10, "amount": 0, "blocked": 12, "attack": true}, {"e": "block_broken", "unit": 10},
		{"e": "damage", "from": 2, "to": 10, "amount": 31, "blocked": 0, "attack": true},
		{"e": "status_changed", "unit": 10, "status": "chill", "delta": 3, "now": 3},
		{"e": "potion_used", "player": 3, "id": "missing", "target": null},
		{"e": "block_gained", "unit": 3, "amount": 12},
		{"e": "damage", "from": 1, "to": 11, "amount": 33, "blocked": 0, "attack": true}, {"e": "died", "unit": 11},
		{"e": "card_added", "player": 1, "id": "daze", "pile": "Discard"},
	],
	"intro": [{"e": "combat_started", "encounter": "Grandfather Mud", "tier": "Boss"}, {"e": "turn_started", "side": "players", "turn": 1}],
	"phase": [{"e": "phase_changed", "unit": 10, "sprite": "terror_bird", "name": "Something Else Entirely"}],
	"social": [],
}

func _ready() -> void:
	var opt := {}
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		opt[kv[0]] = kv[1] if kv.size() > 1 else "1"
	get_tree().current_scene = null
	var f: Dictionary = Shot.fixture(opt.fixture)
	Game.view = f.view
	var intro: bool = opt.events == "intro"
	Router.go.call_deferred("run", {}, true)
	await Router.changed
	if intro:
		# Start the fight afresh so that the intro plays.
		get_tree().current_scene.room_type = ""
	else:
		await get_tree().create_timer(1.0).timeout
	Game.inject(EVENTS[opt.events], f.view)
	if opt.events == "social":
		Game.client.emote.emit(2, "laugh")
		Game.client.emote.emit(1, "attack")
		Game.client.ping.emit(3, 10, -1)
		Game.client.chat.emit(2, "Marlow", "I shall take the tall one. Honour demands it.")
		Game.client.chat.emit(3, "Pip", "technically we are all quite tall [lol]")
		Game.client.turn_timer.emit([1], 20)
	for i in int(opt.get("count", "12")):
		await get_tree().create_timer(float(opt.get("every", "0.15"))).timeout
		await Shot.save(self, "%s_%02d.png" % [opt.out, i])
	get_tree().quit()
