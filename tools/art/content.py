"""Tolerant reader for the RON content: ids and the few fields art needs."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[2]
ASSETS = ROOT / "godot/assets"


def _split(text):
    """Yield top-level (...) items of a RON list."""
    out, depth, start, i, n = [], 0, None, 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            i += 1
            while i < n and text[i] != '"': i += 2 if text[i] == "\\" else 1
        elif text.startswith("//", i): i = text.find("\n", i); i = n if i < 0 else i
        elif ch in "([{":
            depth += 1
            if ch == "(" and depth == 2: start = i
        elif ch in ")]}":
            if ch == ")" and depth == 2 and start is not None: out.append(text[start:i + 1]); start = None
            depth -= 1
        i += 1
    return out


def _f(item, k):
    m = re.search(r"[(,\s]" + k + r'\s*:\s*(?:"((?:[^"\\]|\\.)*)"|([A-Za-z_]+(?:\([^)]*\))?|-?\d+))', item)
    return (m.group(1) if m.group(1) is not None else m.group(2)) if m else ""


def load(kind, *fields):
    r = []
    base = ROOT / "crates/core/content"
    for p in sorted((base / kind).glob("**/*.ron")) + [p for p in (base / f"{kind}.ron",) if p.exists()]:
        for it in _split(p.read_text()):
            d = {"file": p.stem, **{k: _f(it, k) for k in ("id", "name", "pool", "kind", "rarity", "cost", "icon") + fields}}
            a = re.search(r"\bart\s*:\s*\(([^)]*)\)", it)
            if a: d.update({k: _f("(" + a.group(1), k) for k in ("motif", "bg", "fx")})
            m = re.search(r'\bart\s*:\s*"([^"]*)"', it)
            if m: d["art"] = m.group(1)
            if d["id"]: r.append(d)
    return r


if __name__ == "__main__":
    for k in ("cards", "relics", "potions", "statuses", "events", "enemies"): print(k, len(load(k)))
