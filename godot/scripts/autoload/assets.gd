extends Node
## Looks up art and audio by content id (docs/DESIGN.md, "Asset paths"). Missing files never crash:
## every texture lookup falls back to that folder's `missing.png`, then to a generated placeholder.

const ROOT := "res://assets/"

var _cache := {}
var _takes := {}
var _sheets := {}
var _placeholder: Texture2D

func _ready() -> void:
	var img := Image.create(16, 16, false, Image.FORMAT_RGBA8)
	img.fill(Color("40265f"))
	for i in 16:
		img.set_pixel(i, i, Color("cd99e6"))
		img.set_pixel(15 - i, i, Color("cd99e6"))
	_placeholder = ImageTexture.create_from_image(img)
	var f := FileAccess.open(ROOT + "sprites/sprites.json", FileAccess.READ)
	if f:
		var d: Variant = JSON.parse_string(f.get_as_text())
		if d is Dictionary:
			_sheets = d

func has(path: String) -> bool:
	return ResourceLoader.exists(ROOT + path)

## Any texture below assets/, or null.
func find(path: String) -> Texture2D:
	if not _cache.has(path):
		_cache[path] = load(ROOT + path) if has(path) else null
	return _cache[path]

## Any texture below assets/, with fallback. Never null.
func tex(path: String) -> Texture2D:
	var t := find(path)
	if t == null:
		t = find(path.get_base_dir() + "/missing.png")
	return t if t else _placeholder

func card(id: String) -> Texture2D: return tex("cards/%s.png" % id)
func relic(id: String) -> Texture2D: return tex("relics/%s.png" % id)
func potion(id: String) -> Texture2D: return tex("potions/%s.png" % id)
func status(id: String) -> Texture2D: return tex("statuses/%s.png" % id)
## `kind`: "AttackBuff" or "attack_buff".
func intent(kind: String) -> Texture2D: return tex("intents/%s.png" % kind.to_snake_case())
func map_icon(kind: String) -> Texture2D: return tex("map/%s.png" % kind)
func event_art(id: String) -> Texture2D: return tex("events/%s.png" % id)
## A rule of a run or a toll; a plain sign until it has its own picture.
func modifier(id: String, toll := false) -> Texture2D:
	return _first(["modifiers/%s.png" % id, "ui/toll.png" if toll or id.begins_with("toll_") else "ui/custom.png"])
func loadout(id: String) -> Texture2D: return _first(["loadouts/%s.png" % id, "ui/loadout.png"])
## Null when not drawn yet.
func ui(id: String) -> Texture2D: return find("ui/%s.png" % id)

func frame(pool: String, kind: String) -> Texture2D:
	return _first(["cards/frames/%s_%s.png" % [pool, kind], "cards/frames/neutral_%s.png" % kind, "cards/frames/neutral_skill.png"])

func energy(pool: String) -> Texture2D:
	return _first(["cards/frames/energy_%s.png" % pool, "cards/frames/energy.png"])

## Background by name ("act2_boss"), falling back to the act and then act1.
func bg(id: String) -> Texture2D:
	return _first(["bg/%s.png" % id, "bg/%s.png" % id.trim_suffix("_boss"), "bg/act1.png"])

func _first(paths: Array) -> Texture2D:
	for p in paths:
		var t := find(p)
		if t:
			return t
	return _placeholder

## Sprite sheet description {w, h, box, anims, tex}, or {} when there is none.
func sheet(id: String) -> Dictionary:
	if not _sheets.has(id) or not has("sprites/%s.png" % id):
		return {}
	var s: Dictionary = _sheets[id]
	if not s.has("tex"):
		s.tex = tex("sprites/%s.png" % id)
	return s

func music(id: String) -> AudioStream: return _audio("audio/music/%s.ogg" % id)
func sfx(id: String) -> AudioStream: return _audio("audio/sfx/%s.ogg" % id)
## All takes of a sound: `id.ogg`, `id_2.ogg`, `id_3.ogg` and so on.
func sfx_takes(id: String) -> Array:
	if not _takes.has(id):
		var all := []
		var next := sfx(id)
		while next:
			all.append(next)
			next = sfx("%s_%d" % [id, all.size() + 1])
		_takes[id] = all
	return _takes[id]
func voice(id: String) -> AudioStream: return _audio("audio/voice/%s.ogg" % id)
func air(id: String) -> AudioStream: return _audio("audio/air/%s.ogg" % id)

func _audio(path: String) -> AudioStream:
	if not _cache.has(path):
		_cache[path] = load(ROOT + path) if has(path) else null
	return _cache[path]
