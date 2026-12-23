"""The gang close up, for card pictures: the figures of creatures/heroes*.py at fight size, cropped to a face.

    im, x, y = portrait("dino", right=True, mood="laugh", at=(20, 31))   # x, y: where the point (20, 31) of the figure went

A figure is drawn in a 64x64 frame facing left; its near eye is about (31, 30), its chin at y 49, the brim of its hat at y 14.
"""
from functools import lru_cache

from creatures import load
from creatures.base import PAD, REG, TOP, Pose
from px import Canvas

EYES = (21, 30)          # between the eyes


@lru_cache(None)
def portrait(cid, right=True, anim="idle", i=0, mood="", bare=False, empty=True, nod=0., rot=0., shear=0., at=EYES, s=0., pose="", scale=1.):
    """RGBA image of a hero and where the point `at` lies in it. rot leans the whole figure forward, s swings what dangles.
    scale shrinks the shapes; hand-placed pixels such as the eyes keep their size."""
    load()
    r = REG[cid]
    W, H = r["w"], r["h"]
    c = Canvas(W, H, flip=right)
    p = Pose(anim, i)
    p.alt, p.mood, p.bare, p.empty, p.nod, p.pose = r["alt"], mood, bare, empty, nod, pose
    p.s = s if s else p.s
    with c.at(dx=PAD, dy=TOP, cx=32, cy=64, rot=-rot, shear=shear, sx=scale):
        r["fn"](c, p)
        x, y = c.tf([(at[0] + .5, at[1] + .5)])[0]
    c.finish()
    return c.image(), int(x), int(y)
