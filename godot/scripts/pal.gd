class_name Pal
## Colours of the master palette (tools/art/palette.py) used by the interface.

const INK := Color("17121f")
const NIGHT := Color("0b0a1e")
const PANEL := Color("171536")
const PANEL2 := Color("28245a")
const EDGE := Color("443c8c")
const TEXT := Color("f3e7c6")
const WHITE := Color("fffdec")
const DIM := Color("988d95")
const GOLD := Color("f4d069")
const GOLD_DARK := Color("a66735")
const RED := Color("dc4a3a")
const RED_LIGHT := Color("f4844d")
const RED_DARK := Color("681a2c")
const GREEN := Color("9ccb4c")
const GREEN_DARK := Color("2b6e41")
const BLUE := Color("4a9fe0")
const BLUE_LIGHT := Color("8bd4f1")
const BLUE_DARK := Color("22397a")
const VIOLET := Color("cd99e6")
const TEAL := Color("85deb1")
const PINK := Color("f79f97")
const EMBER := Color("f27e2a")

## By seat: map votes, pings, cursors.
const PLAYER := [Color("f27e2a"), Color("4a9fe0"), Color("55a045"), Color("e4627f")]

const CLASS := {"dino": Color("f4844d"), "seal": Color("8bd4f1"), "hyrax": Color("f4d069"), "ptero": Color("ea88b4"), "mammoth": Color("5fd0bc")}
## Rules of a run: harder, easier, just strange.
const PURPLE := Color("cd99e6")
const FEEL := {"Harder": Color("f4844d"), "Easier": Color("9ccb4c"), "Strange": Color("cd99e6")}
const RARITY := {"starter": Color("988d95"), "common": Color("dcc6a0"), "uncommon": Color("85deb1"), "rare": Color("f4d069"),
	"boss": Color("f4844d"), "shop": Color("f79f97"), "event": Color("cd99e6"), "special": Color("fcbb41")}

## "Dino" or "dino" -> its colour.
## The hero behind a sprite id: other clothes, same animal.
static func base(id: Variant) -> String:
	return str(id).to_lower().trim_suffix("_alt")

static func of_class(c: Variant) -> Color:
	return CLASS.get(base(c), TEXT)

static func of_rarity(r: Variant) -> Color:
	return RARITY.get(str(r).to_lower(), TEXT)
