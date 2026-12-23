"""The gang's common hand: five heroes, knighted out of the kitchen drawer. They look young; they are not children.

A very big round head (about half the height) turned three-quarters to the viewer, both eyes large, dark and wet,
a soft blush, a small round body, and heroic gear from about the house, worn with total seriousness.
Figures are drawn in a 64x64 frame, facing LEFT, feet at y=64; the head sits at about x 8..50, y 12..49.

    head(c, "steel", tex=fur(.2, 1, 2), tuft=2, tdir=(2, 1))      # the round head
    eyes(c, p)                                                   # both eyes; knows blink, hurt, soft and laugh
    blush(c)                                                     # the near cheek
    soften(c, "steel")                                           # inner contours of one material become quiet folds
"""
from .base import *
from .base import _sh

HEAD = [(8, 33), (11, 21), (22, 13), (36, 13), (47, 21), (50, 34), (43, 45), (28, 49), (14, 45)]
BODY = [(13, 48), (22, 38), (40, 36), (53, 46), (54, 57), (46, 63), (22, 63.4), (12, 58)]

# (near eye, far eye); the far one is drawn 18 pixels further left
EYES = {
    "open": (["...kkkk...", ".kkkkkkkk.", ".kwwwkkkk.", "kkwwwkkkkk", "kkwwwkkkkk", "kkkkkkkkkk", "kkkkkkknnk", ".kkwkknuk.", ".kkkknuuk.", "...kkkk..."],
             ["..kkk.", ".kkkkk", "kwwkkk", "kwwkkk", "kkkkkk", "kkkknk", ".kknuk", "..kkk."]),
    "blink": (["", "", "", "", "", "kk......kk", ".kkk..kkk.", "...kkkk..."],
              ["", "", "", "", "kk..kk", ".kkkk."]),
    "hurt": (["", "", "......kkk.", "...kkk....", ".kkk......", ".kkk......", "...kkk....", "......kkk."],
             ["", "", ".kk...", "...kk.", "....kk", "...kk.", ".kk..."]),
    "laugh": (["", "", "", "...kkkk...", ".kkk..kkk.", "kk......kk", "k........k"],
              ["", "", "", ".kkkk.", "kk..kk", "k....k"]),
    "soft": (["...kkkk...", ".kkkkkkkk.", ".kwwwkkkk.", "kkwwwkkkkk", "kkwwwkkwkk", "kkkkkkkkkk", "kkkkkknnnk", ".kwwknuuk.", ".kwknuUuk.", "...kkkk..."],
             ["..kkk.", ".kkkkk", "kwwkkk", "kwwkkk", "kkkkkk", "kwknnk", ".knuUk", "..kkk."]),
}


def look(p):
    """Which pair of eyes a pose wants."""
    if p.mood == "laugh" or (p.mood and p.blink):
        return "laugh"
    if p.hurt:
        return "hurt"
    return "blink" if p.blink else p.mood or "open"


def eyes(c, p=None, y=25, near=26, far=8, kind=None):
    """Both eyes; (near, y) and (far, y) are their top-left corners. kind overrides what the pose asks for."""
    a, b = EYES[kind or look(p)]
    c.stamp(near, y, a)
    c.stamp(far, y, b)


def blush(c, x=38, y=38, lev=5):
    c.part(ell(x, y, 3, 1.8), "pink", flat=lev, line=None, shadow=0)


def head(c, ramp, pts=HEAD, **kw):
    return c.part(blob(pts), ramp, **kw)


def soften(c, ramp, lev=1):
    """Inner contour lines of one material become quiet folds."""
    m = c.ramp >= 0
    q = m & _sh(m, 1, 0) & _sh(m, -1, 0) & _sh(m, 0, 1) & _sh(m, 0, -1) & (c.ramp == RID[ramp]) & (c.lev == 0) & ~c.fix
    c.lev[q] = lev


def fan(c, pts, ramp, ribs=(), **kw):
    """A flipper that widens to a scalloped edge, with toe lines."""
    m = c.part(blob(pts), ramp, **kw)
    for a, b in ribs:
        c.line([a, b], ramp, 1, over=True)
    return m
