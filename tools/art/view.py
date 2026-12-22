"""Preview helper: python3 view.py OUT.png [--anims] id id ... (or a group name)."""
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from creatures import load  # noqa: E402
from creatures.base import ANIMS, REG, render  # noqa: E402
from px import sheet  # noqa: E402

if __name__ == "__main__":
    load()
    a = sys.argv[1:]
    out = a.pop(0)
    anims = "--anims" in a
    a = [x for x in a if not x.startswith("--")]
    ids = [i for i in REG if i in a or REG[i]["group"] in a]
    ims, lab = [], []
    for i in ids:
        if anims:
            for n, k, _ in ANIMS + ([("cast", 2, 6)] if REG[i]["cast"] else []):
                for f in range(k):
                    ims.append(render(i, n, f).image())
                    lab.append(f"{i} {n}{f}")
        else:
            ims.append(render(i).image())
            lab.append(i)
    n = len(ims)
    mw = max(i.width for i in ims)
    cols = min(n, max(1, 1560 // (mw * 4 + 6)))
    sheet(ims, cols, 4, labels=lab).save(out)
