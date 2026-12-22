"""Preview helper: python3 view.py OUT.png [--anims] [--key] id-or-group ..."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creatures import load  # noqa: E402
from creatures.base import REG, frames  # noqa: E402
from px import sheet  # noqa: E402

if __name__ == "__main__":
    load()
    a = sys.argv[1:]
    out = a.pop(0)
    full, key = "--anims" in a, "--key" in a       # every frame / just idle0, wind-up, strike
    ims, lab = [], []
    for i in [i for i in REG if i in a or REG[i]["group"] in a]:
        w, h, box, fr = frames(i)
        for n, v in fr.items():
            for f, im in enumerate(v):
                if full or (n, f) == ("idle", 0) or (key and (n, f) in (("attack", 0), ("attack", 1), ("cast", 1))):
                    ims.append(im)
                    lab.append(f"{i} {n}{f} {w}x{h}" if f + (n != "idle") else f"{i} {w}x{h}")
    sheet(ims, 1560, 4, labels=lab).save(out)
