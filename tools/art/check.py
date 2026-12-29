"""Verify every content id has its art at the right size. Exit 1 when anything is missing."""
import json, re, sys
from PIL import Image
from content import load, ASSETS, ROOT

bad = []


def need(path, size=None):
    p = ASSETS / path
    if not p.exists(): bad.append(f"missing {path}"); return
    im = Image.open(p)
    if size and im.size != size: bad.append(f"{path} is {im.size[0]}x{im.size[1]}, want {size[0]}x{size[1]}")
    if im.mode == "RGBA" and im.getbbox() is None: bad.append(f"{path} is blank")


def snake(s): return re.sub(r"(?<!^)(?=[A-Z])", "_", s).lower()


def enum(file, name):
    m = re.search(r"pub enum " + name + r"\s*\{(.*?)\}", (ROOT / "crates/core/src" / file).read_text(), re.S)
    return [snake(v) for v in re.findall(r"\b([A-Z]\w*)", re.sub(r"//.*", "", m.group(1)))] if m else bad.append(f"enum {name} not found in {file}") or []


def main():
    n = {}
    for kind, size in (("cards", (66, 40)), ("relics", (16, 16)), ("potions", (16, 16)), ("statuses", (12, 12)), ("events", (240, 135)), ("modifiers", (16, 16)), ("loadouts", (16, 16))):
        ids = load(kind); n[kind] = len(ids)
        if not ids: bad.append(f"no {kind} content found")
        for d in ids: need(f"{kind}/{d['id']}.png", size)
        if kind == "cards":
            for d in ids: need(f"cards/frames/{d['pool'].lower()}_{d['kind'].lower()}.png", (78, 108)); need(f"cards/frames/gem_{d['rarity'].lower()}.png"); need(f"cards/frames/plate_{d['kind'].lower()}.png")
    classes = enum("schema.rs", "Class")
    for c in classes:
        need(f"ui/head_{c}.png", (16, 16)); need(f"ui/emblem_{c}.png", (24, 24)); need(f"ui/orb_{c}.png", (40, 40)); need(f"cards/frames/energy_{c}.png", (19, 19)); need(f"sprites/{c}.png"); need(f"sprites/{c}_alt.png")
        for k in ("attack", "skill", "power"): need(f"cards/frames/{c}_{k}.png", (78, 108))
        for k in range(1, 5): need(f"events/story_{c}_{k}.png", (240, 135))
    councils = [d["id"] for d in load("events") if d["id"].startswith("council_")]; n["councils"] = len(councils)
    if not councils: bad.append("no council found among the events")
    for i in ("climb", "daily", "weekly", "custom", "endless", "loadout", "journal", "keepsake", "council", "vote", "secret", "toll", "rest_here", "duo"): need(f"ui/{i}.png", (16, 16))
    need("cards/frames/duo.png", (78, 108)); need("keywords/duo.png", (12, 12))
    for p in sorted((ROOT / "crates/core/content/encounters").glob("*.ron")):
        for bs in re.findall(r'tier:\s*Boss,\s*enemies:\s*\[([^\]]*)\]', p.read_text()):
            bs = re.findall(r"\w+", bs)
            if not any((ASSETS / f"map/boss_{b}.png").exists() for b in bs): bad.append(f"no medallion map/boss_*.png for {' + '.join(bs)}")
    for i in enum("schema.rs", "Intent"): need(f"intents/{i}.png", (16, 16))
    for i in enum("protocol.rs", "NodeKind"): need(f"map/{i}.png", (16, 16))
    for i in ("wave", "thanks", "help", "attack", "defend", "laugh", "sad", "wow"): need(f"emotes/{i}.png")
    for f in ("body", "text", "display"):
        if not (ASSETS / f"fonts/{f}.ttf").exists(): bad.append(f"missing fonts/{f}.ttf")
    if (ASSETS / "ui/ui.json").exists():
        for k in json.loads((ASSETS / "ui/ui.json").read_text()).get("nine_patch", {}): need(f"ui/{k}.png")
    else: bad.append("missing ui/ui.json")
    for d in load("enemies", "sprite"): need(f"sprites/{d.get('sprite') or d['id']}.png")
    # Godot marks an import it could not finish; a fresh clone would then show the placeholder.
    for ext in ("png", "ttf", "ogg"):
        for p in ASSETS.rglob(f"*.{ext}"):
            f = p.with_name(p.name + ".import")
            if not f.exists(): bad.append(f"{p.relative_to(ASSETS)} was never imported (run: godot --headless --path godot --import)")
            elif "valid=false" in f.read_text(): bad.append(f"{p.relative_to(ASSETS)} has a failed import: delete its line valid=false and import again")
    scripts = "\n".join(p.read_text() for p in (ROOT / "godot").rglob("*.gd"))
    for kind in ("sfx", "music"):
        for i in set(re.findall(rf'Audio\.{kind}(?:\.bind)?\("(\w+)"', scripts)):
            if not (ASSETS / f"audio/{kind}/{i}.ogg").exists(): bad.append(f"missing audio/{kind}/{i}.ogg")
    # Rooms and regions name their music in tables. Further takes of an effect are counted from _2 without a gap.
    rooms = re.search(r"const MUSIC := \{(.*?)\}", (ROOT / "godot/scenes/run/run.gd").read_text(), re.S).group(1)
    named = re.findall(r': "(\w+)"', rooms) + re.findall(r'"music": "(\w+)"', (ROOT / "godot/scripts/regions.gd").read_text())
    for i in sorted(set(named)):
        if not (ASSETS / f"audio/music/{i}.ogg").exists(): bad.append(f"missing audio/music/{i}.ogg")
    for f in sorted((ASSETS / "audio/sfx").glob("*_[0-9].ogg")):
        i, take = f.stem.rsplit("_", 1)
        before = i if take == "2" else f"{i}_{int(take) - 1}"
        if take in "01" or not f.with_name(f"{before}.ogg").exists(): bad.append(f"audio/sfx/{f.name} has no {before}.ogg before it")
    # Every enemy has a family of voices with two takes, every region its background sound and boss theme.
    table = re.search(r"const FAMILY := \{(.*?)\n\}", (ROOT / "godot/scripts/voices.gd").read_text(), re.S).group(1)
    voiced = set()
    for family, ids in re.findall(r'"(\w+)": \[(.*?)\]', table, re.S):
        voiced |= set(re.findall(r'"(\w+)"', ids))
        for t in "ab":
            if not (ASSETS / f"audio/voice/enemy_{family}_{t}.ogg").exists(): bad.append(f"missing audio/voice/enemy_{family}_{t}.ogg")
    for d in load("enemies", "sprite"):
        if d["id"] not in voiced: bad.append(f"{d['id']} has no family in godot/scripts/voices.gd")
    regions = (ROOT / "godot/scripts/regions.gd").read_text()
    for r in re.findall(r'^\t"(\w+)": \{"act"', regions, re.M):
        if not (ASSETS / f"audio/air/air_{r}.ogg").exists(): bad.append(f"missing audio/air/air_{r}.ogg")
    for i in re.findall(r'"boss_music": "(\w+)"', regions):
        if not (ASSETS / f"audio/music/{i}.ogg").exists(): bad.append(f"missing audio/music/{i}.ogg")
    print("checked", ", ".join(f"{v} {k}" for k, v in n.items()))
    for b in dict.fromkeys(bad): print("  ", b)
    return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
