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
    for kind, size in (("cards", (66, 40)), ("relics", (16, 16)), ("potions", (16, 16)), ("statuses", (12, 12)), ("events", (240, 135))):
        ids = load(kind); n[kind] = len(ids)
        if not ids: bad.append(f"no {kind} content found")
        for d in ids: need(f"{kind}/{d['id']}.png", size)
        if kind == "cards":
            for d in ids: need(f"cards/frames/{d['pool'].lower()}_{d['kind'].lower()}.png", (78, 108)); need(f"cards/frames/gem_{d['rarity'].lower()}.png"); need(f"cards/frames/plate_{d['kind'].lower()}.png")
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
    print("checked", ", ".join(f"{v} {k}" for k, v in n.items()))
    for b in dict.fromkeys(bad): print("  ", b)
    return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
