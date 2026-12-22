class_name Regions
## The parts of the mountain (`GameView.region`): how each looks and sounds. Art that is missing falls back to the act's own.

const ALL := {
	"fernwild": {"act": 1, "name": "Fernwild", "bg": "act1", "music": "act1", "air": "leaves", "paper": Color.WHITE,
		"line": "It begins, as these things do, with a slope."},
	"saltmarsh": {"act": 1, "name": "The Saltmarsh", "bg": "saltmarsh", "music": "saltmarsh", "air": "seeds", "paper": Color(0.86, 0.93, 0.84),
		"line": "Mind the tide. It minds you."},
	"frostbite": {"act": 2, "name": "Frostbite Shelf", "bg": "act2", "music": "act2", "air": "snow", "paper": Color(0.92, 0.95, 1.0),
		"line": "The trees stop. The wind does not."},
	"trench": {"act": 2, "name": "The Sunless Trench", "bg": "trench", "music": "trench", "air": "bubbles", "paper": Color(0.66, 0.82, 0.9),
		"line": "Up the mountain, by way of down."},
	"emberpeak": {"act": 3, "name": "Emberpeak", "bg": "act3", "music": "act3", "air": "embers", "paper": Color(1.0, 0.91, 0.85),
		"line": "The mountain is awake, and would like a word."},
	"boneyard": {"act": 3, "name": "The Boneyard", "bg": "boneyard", "music": "boneyard", "air": "sand", "paper": Color(1.0, 0.95, 0.8),
		"line": "Everyone here has been dead for ages. It has not slowed them down."},
	"long_night": {"act": 4, "name": "The Crater", "bg": "act4", "music": "act4", "air": "stars", "paper": Color(0.86, 0.82, 0.96),
		"line": "There is no more mountain. Only sky, and what fell out of it."},
	"hollow_star": {"act": 4, "name": "The Hollow Star", "bg": "hollow_star", "music": "hollow_star", "boss_music": "morning_boss", "air": "wishes", "paper": Color(0.97, 0.88, 0.95),
		"line": "Somebody left the light on. Go in.",
		"dawn": "It was never falling. It was carrying the next morning, and all it needed was somebody to get the door."},
}
const HOME := ["fernwild", "frostbite", "emberpeak", "long_night"]

## The region id of a view; views from before there were regions only know their act.
static func of(view: Dictionary) -> String:
	var r := str(view.get("region", ""))
	return r if ALL.has(r) else home(int(view.get("act", 1)))

static func home(act: int) -> String:
	return HOME[clampi(act, 1, 4) - 1]

static func info(id: String) -> Dictionary:
	return ALL.get(id, ALL.fernwild)

## Name for `Assets.bg` and `MenuKit.bg`.
static func bg(id: String, boss := false) -> String:
	var r := info(id)
	var n: String = r.bg if Assets.has("bg/%s.png" % r.bg) else "act%d" % r.act
	return n + "_boss" if boss else n

static func music(id: String) -> String:
	var r := info(id)
	return r.music if Assets.music(r.music) else "act%d" % r.act

## What plays while its boss fights.
static func boss_music(id: String) -> String:
	var r := info(id)
	var own := str(r.get("boss_music", ""))
	return own if own != "" and Assets.music(own) else ("final_boss" if int(r.act) == 4 else "boss")

## What is said once the mountain is climbed.
static func dawn(id: String) -> String:
	return info(id).get("dawn", "The Long Night is over. The star goes out like a candle, and somewhere below, birds.")

## Position on the way up, for sorting.
static func order(id: String) -> int:
	var i := ALL.keys().find(id)
	return i if i >= 0 else ALL.size()
