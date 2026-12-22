#!/usr/bin/env python3
"""Regenerate every art asset under godot/assets. Deterministic.

    python3 tools/art/build.py             everything
    python3 tools/art/build.py sprites bg  only those steps

Any other module in this folder that defines build(out_dir) is picked up as an extra step.
"""
import importlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "godot", "assets"))


def one_sprite(cid):
    from PIL import Image
    from creatures import load
    from creatures.base import anims_of, frames
    load()
    w, h, box, fr = frames(cid)
    fps = {n: f for n, _, f in anims_of(cid)}
    im = Image.new("RGBA", (w * max(len(v) for v in fr.values()), h * len(fr)))
    meta = {}
    for r, (n, v) in enumerate(fr.items()):
        meta[n] = {"row": r, "frames": len(v), "fps": fps[n]}
        for k, f in enumerate(v):
            im.paste(f, (k * w, r * h))
    im.save(os.path.join(OUT, "sprites", cid + ".png"), optimize=True)
    return cid, {"w": w, "h": h, "box": box, "anims": meta}


def sprites(pool):
    from creatures import load
    from creatures.base import REG
    load()
    os.makedirs(os.path.join(OUT, "sprites"), exist_ok=True)
    data = dict(pool.map(one_sprite, list(REG)))
    with open(os.path.join(OUT, "sprites", "sprites.json"), "w") as f:
        f.write("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in data.items()) + "\n}\n")
    print(len(data), "sprites")


def one_bg(n):
    import backgrounds
    backgrounds.BGS[n]().image().convert("RGB").save(os.path.join(OUT, "bg", n + ".png"), optimize=True)
    return n


def bg(pool):
    import backgrounds
    os.makedirs(os.path.join(OUT, "bg"), exist_ok=True)
    print(len(list(pool.map(one_bg, list(backgrounds.BGS)))), "backgrounds")


OWN = {"palette", "px", "view", "build", "backgrounds"}


def main():
    want = set(sys.argv[1:])
    with ProcessPoolExecutor() as pool:
        for name, fn in (("sprites", sprites), ("bg", bg)):
            if not want or name in want:
                fn(pool)
    for f in sorted(os.listdir(HERE)):
        n = f[:-3]
        if not f.endswith(".py") or n in OWN or (want and n not in want):
            continue
        with open(os.path.join(HERE, f)) as fh:
            if "\ndef build(" not in fh.read():
                continue
        print("step", n)
        importlib.import_module(n).build(OUT)


if __name__ == "__main__":
    main()
